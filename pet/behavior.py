"""
pet/behavior.py - AI behaviour system for desktop pets.

Implements a lightweight finite-state-machine that selects animations,
movement directions, and effects based on the pet's needs, personality,
time of day, and player interactions.  The system is designed to feel
organic and non-intrusive — the pet seems alive without being demanding.
"""

from __future__ import annotations

import math
import random
from datetime import datetime
from enum import Enum, auto
from typing import Any, Dict, Optional, Tuple

from pet.pet_data import PetData, PetPersonality


# ──────────────────────────────────────────────────────────────────────────── #
# Behaviour states
# ──────────────────────────────────────────────────────────────────────────── #

class BehaviorState(Enum):
    """Every possible high-level state the pet can be in."""
    IDLE = auto()
    WANDERING = auto()
    SLEEPING = auto()
    PLAYING = auto()
    EATING = auto()
    CURIOUS = auto()
    FOLLOWING_CURSOR = auto()
    RESTING = auto()
    BEING_PETTED = auto()
    BEING_HELD = auto()
    THROWN = auto()
    RECOVERING = auto()


# Maps behaviour states → animation state name strings understood by the
# animation engine.
_STATE_TO_ANIM: Dict[BehaviorState, str] = {
    BehaviorState.IDLE:              "idle",
    BehaviorState.WANDERING:         "walk",
    BehaviorState.SLEEPING:          "sleep",
    BehaviorState.PLAYING:           "play",
    BehaviorState.EATING:            "eat",
    BehaviorState.CURIOUS:           "curious",
    BehaviorState.FOLLOWING_CURSOR:  "walk",
    BehaviorState.RESTING:           "rest",
    BehaviorState.BEING_PETTED:      "petted",
    BehaviorState.BEING_HELD:        "grabbed",
    BehaviorState.THROWN:            "fall",
    BehaviorState.RECOVERING:        "land",
}

# Idle sub-animations chosen at random during IDLE state
_IDLE_VARIANTS = ["idle", "idle_blink", "idle_look", "idle_stretch", "idle_yawn"]

# How long the pet stays in RECOVERING before transitioning
_RECOVER_DURATION = 0.6  # seconds

# Distance threshold (px) for cursor-awareness
_CURSOR_NEAR = 180.0
_CURSOR_FOLLOW = 100.0


# ──────────────────────────────────────────────────────────────────────────── #
# PetBehavior
# ──────────────────────────────────────────────────────────────────────────── #

class PetBehavior:
    """AI brain that decides what a pet should do each frame.

    Call :meth:`update` every tick.  It returns a *dict* of actions that
    the caller (PetEntity) should apply:

    .. code-block:: python

        {
            "move_direction": float,       # -1 left, 0 still, +1 right
            "move_speed": float,           # px/s (0 if standing still)
            "animation_state": str,        # e.g. "walk", "idle_blink"
            "flip": bool,                  # True → face left
            "effects": list[str],          # particle effects to spawn
            "emote": str | None,           # optional emote bubble key
        }
    """

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #

    def __init__(self, pet_data: PetData) -> None:
        self.pet_data: PetData = pet_data
        self._personality: PetPersonality = pet_data.personality

        # FSM state
        self.state: BehaviorState = BehaviorState.IDLE
        self.state_timer: float = 0.0          # seconds left in current state
        self.decision_cooldown: float = 0.0    # cooldown before next decision

        # Movement book-keeping
        self._move_direction: float = 0.0      # -1 / 0 / +1
        self._facing_left: bool = False
        self._current_speed: float = 0.0

        # Interaction flags (reset each frame by callers)
        self._is_grabbed: bool = False
        self._thrown_velocity: float = 0.0

        # Idle sub-animation tracking
        self._idle_variant: str = "idle"
        self._idle_variant_timer: float = 0.0

        # Emote cooldown (avoid spamming emotes)
        self._emote_cooldown: float = 0.0

        # Night-time detection cache
        self._night_mode: bool = self._check_night()
        self._night_check_timer: float = 0.0

        # Initialise first state
        self._enter_state(BehaviorState.IDLE)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def update(
        self,
        dt: float,
        cursor_pos: Optional[Tuple[float, float]],
        is_grabbed: bool,
        pet_position: Tuple[float, float],
    ) -> Dict[str, Any]:
        """Advance the behaviour by *dt* seconds and return an action dict."""

        # ----- periodic housekeeping ----- #
        self.update_needs(dt)
        self._tick_night_check(dt)
        if self._emote_cooldown > 0:
            self._emote_cooldown -= dt

        # ----- handle grab override ----- #
        if is_grabbed and self.state != BehaviorState.BEING_HELD:
            self.on_grabbed()
        elif not is_grabbed and self.state == BehaviorState.BEING_HELD:
            self.on_released(0.0)

        # ----- state timer ----- #
        effects: list[str] = []
        emote: Optional[str] = None

        if self.state not in (BehaviorState.BEING_HELD, BehaviorState.THROWN):
            self.state_timer -= dt
            self.decision_cooldown -= dt

            if self.state_timer <= 0:
                self.make_decision(cursor_pos, pet_position)

        # ----- per-state logic ----- #
        anim = self._resolve_animation()

        if self.state == BehaviorState.IDLE:
            self._move_direction = 0.0
            self._current_speed = 0.0
            self._tick_idle_variant(dt)
            anim = self._idle_variant

            # Look at cursor if near enough
            if cursor_pos is not None:
                dist = self._distance_to(pet_position, cursor_pos)
                if dist < _CURSOR_NEAR:
                    self._face_towards(cursor_pos, pet_position)

        elif self.state == BehaviorState.WANDERING:
            self._current_speed = self._personality.walk_speed

        elif self.state == BehaviorState.FOLLOWING_CURSOR:
            if cursor_pos is not None:
                dx = cursor_pos[0] - pet_position[0]
                dist = abs(dx)
                if dist > 20:
                    self._move_direction = 1.0 if dx > 0 else -1.0
                    self._facing_left = dx < 0
                    # Speed up a bit when cursor is far
                    t = min(dist / 300.0, 1.0)
                    self._current_speed = (
                        self._personality.walk_speed
                        + t * (self._personality.run_speed - self._personality.walk_speed)
                    )
                else:
                    self._move_direction = 0.0
                    self._current_speed = 0.0
                    anim = "idle"
            else:
                self._move_direction = 0.0
                self._current_speed = 0.0

        elif self.state == BehaviorState.SLEEPING:
            self._move_direction = 0.0
            self._current_speed = 0.0
            effects.append("zzz")

        elif self.state == BehaviorState.PLAYING:
            # Randomly change direction during play
            if random.random() < 0.02:
                self._move_direction = random.choice([-1.0, 1.0])
                self._facing_left = self._move_direction < 0
            self._current_speed = self._personality.run_speed * 0.7

        elif self.state == BehaviorState.EATING:
            self._move_direction = 0.0
            self._current_speed = 0.0
            effects.append("munch")

        elif self.state == BehaviorState.CURIOUS:
            self._move_direction = 0.0
            self._current_speed = 0.0
            if cursor_pos is not None:
                self._face_towards(cursor_pos, pet_position)

        elif self.state == BehaviorState.RESTING:
            self._move_direction = 0.0
            self._current_speed = 0.0

        elif self.state == BehaviorState.BEING_PETTED:
            self._move_direction = 0.0
            self._current_speed = 0.0
            effects.append("hearts")

        elif self.state == BehaviorState.BEING_HELD:
            self._move_direction = 0.0
            self._current_speed = 0.0

        elif self.state == BehaviorState.THROWN:
            self._move_direction = 0.0
            self._current_speed = 0.0

        elif self.state == BehaviorState.RECOVERING:
            self._move_direction = 0.0
            self._current_speed = 0.0
            effects.append("dust")

        # ----- emote bubbles driven by needs ----- #
        if self._emote_cooldown <= 0 and self.state not in (
            BehaviorState.SLEEPING,
            BehaviorState.BEING_HELD,
            BehaviorState.THROWN,
        ):
            emote = self._pick_need_emote()
            if emote is not None:
                self._emote_cooldown = random.uniform(25.0, 45.0)

        return {
            "move_direction": self._move_direction,
            "move_speed": self._current_speed,
            "animation_state": anim,
            "flip": not self._facing_left,
            "effects": effects,
            "emote": emote,
        }

    # ------------------------------------------------------------------ #
    # Decision engine
    # ------------------------------------------------------------------ #

    def make_decision(
        self,
        cursor_pos: Optional[Tuple[float, float]] = None,
        pet_position: Optional[Tuple[float, float]] = None,
    ) -> None:
        """Pick the next behaviour state based on needs, personality,
        randomness, cursor proximity, and time of day."""

        if self.decision_cooldown > 0:
            # Not time yet — just re-enter the current state briefly
            self._enter_state(self.state, duration_override=0.5)
            return

        needs = self.pet_data.needs
        p = self._personality
        roll = random.random()

        # ----- high-priority need-based decisions ----- #

        # Very tired → sleep
        if needs.is_tired and roll < 0.6:
            self._enter_state(BehaviorState.SLEEPING,
                              duration_override=random.uniform(8.0, 20.0))
            self.decision_cooldown = 1.0
            return

        # Very hungry → sad idle (we can't self-feed, just show sadness)
        if needs.is_hungry and roll < 0.3:
            self._idle_variant = "idle_look"
            self._enter_state(BehaviorState.IDLE,
                              duration_override=random.uniform(3.0, 6.0))
            self.decision_cooldown = 1.0
            return

        # ----- night-time bias ----- #
        sleep_chance = p.sleep_chance
        if self._night_mode:
            sleep_chance *= 3.0  # much more likely to nap at night

        # ----- personality-weighted probability table ----- #
        # Build a weighted list of (state, weight) then sample.
        candidates: list[Tuple[BehaviorState, float]] = []

        # Idle — always an option
        idle_weight = 1.0
        if p.type == "LAZY":
            idle_weight = 2.5
        elif p.type == "ENERGETIC":
            idle_weight = 0.4
        candidates.append((BehaviorState.IDLE, idle_weight))

        # Wander
        wander_weight = 1.0
        if p.type == "ENERGETIC":
            wander_weight = 2.0
        elif p.type == "SHY":
            wander_weight = 0.6
        candidates.append((BehaviorState.WANDERING, wander_weight))

        # Play
        play_weight = p.playfulness * 1.5
        if needs.happiness > 60:
            play_weight *= 1.3
        candidates.append((BehaviorState.PLAYING, play_weight))

        # Sleep
        candidates.append((BehaviorState.SLEEPING, sleep_chance * 10))

        # Rest (lighter than sleep)
        rest_weight = 0.3
        if needs.energy < 50:
            rest_weight = 1.0
        candidates.append((BehaviorState.RESTING, rest_weight))

        # Cursor-aware states
        if cursor_pos is not None and pet_position is not None:
            dist = self._distance_to(pet_position, cursor_pos)

            if dist < _CURSOR_NEAR:
                # Curious look
                curious_weight = p.curiosity * 1.5
                candidates.append((BehaviorState.CURIOUS, curious_weight))

                # Follow cursor
                if dist < _CURSOR_NEAR * 2:
                    follow_weight = p.curiosity * 1.2
                    if p.type == "SHY":
                        follow_weight *= 0.2
                    candidates.append((BehaviorState.FOLLOWING_CURSOR, follow_weight))

        # ----- weighted random selection ----- #
        total = sum(w for _, w in candidates)
        if total <= 0:
            self._enter_state(BehaviorState.IDLE)
            return

        pick = random.uniform(0, total)
        cumulative = 0.0
        chosen = BehaviorState.IDLE
        for state, weight in candidates:
            cumulative += weight
            if pick <= cumulative:
                chosen = state
                break

        self._enter_state(chosen)
        self.decision_cooldown = random.uniform(0.3, 1.0)

    # ------------------------------------------------------------------ #
    # Interaction callbacks
    # ------------------------------------------------------------------ #

    def on_petted(self) -> None:
        """Player double-clicked / stroked the pet."""
        self.pet_data.needs.happiness = min(100.0, self.pet_data.needs.happiness + 8.0)
        self._enter_state(BehaviorState.BEING_PETTED,
                          duration_override=random.uniform(2.0, 4.0))

    def on_fed(self) -> None:
        """Pet received food."""
        self.pet_data.needs.hunger = min(100.0, self.pet_data.needs.hunger + 25.0)
        self.pet_data.needs.happiness = min(100.0, self.pet_data.needs.happiness + 5.0)
        self._enter_state(BehaviorState.EATING,
                          duration_override=random.uniform(3.0, 5.0))

    def on_grabbed(self) -> None:
        """Player picked the pet up."""
        self._is_grabbed = True
        self._enter_state(BehaviorState.BEING_HELD)
        # Slight happiness hit — most pets don't love being grabbed
        if self._personality.type == "SHY":
            self.pet_data.needs.happiness = max(0.0, self.pet_data.needs.happiness - 3.0)

    def on_released(self, velocity: float = 0.0) -> None:
        """Player let go.  *velocity* is the release speed (px/s)."""
        self._is_grabbed = False
        self._thrown_velocity = velocity

        if abs(velocity) > 200.0:
            # Treat as a throw
            self._enter_state(BehaviorState.THROWN)
            self.pet_data.needs.happiness = max(
                0.0, self.pet_data.needs.happiness - 5.0
            )
        else:
            # Gentle release
            self._enter_state(BehaviorState.RECOVERING,
                              duration_override=_RECOVER_DURATION)

    def on_landed(self, impact_force: float) -> None:
        """Called by physics when the pet hits the ground after a throw."""
        if impact_force > 400.0:
            self.pet_data.needs.happiness = max(
                0.0, self.pet_data.needs.happiness - 8.0
            )
        self._enter_state(BehaviorState.RECOVERING,
                          duration_override=_RECOVER_DURATION + 0.2)

    # ------------------------------------------------------------------ #
    # Needs update
    # ------------------------------------------------------------------ #

    def update_needs(self, dt: float) -> None:
        """Slowly decay needs over time.  *dt* is in seconds."""
        needs = self.pet_data.needs
        per_second_factor = dt / 60.0  # decay rates are per minute

        needs.hunger -= needs.hunger_decay * per_second_factor
        needs.happiness -= needs.happiness_decay * per_second_factor

        # Energy regenerates while sleeping, decays otherwise
        if self.state == BehaviorState.SLEEPING:
            needs.energy += 0.8 * per_second_factor  # slow regen
        elif self.state == BehaviorState.RESTING:
            needs.energy += 0.3 * per_second_factor
        else:
            needs.energy -= needs.energy_decay * per_second_factor

        needs.clamp_all()

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _enter_state(
        self,
        new_state: BehaviorState,
        duration_override: Optional[float] = None,
    ) -> None:
        """Transition to *new_state* and set the state timer."""
        self.state = new_state

        if duration_override is not None:
            self.state_timer = duration_override
        else:
            self.state_timer = self._default_duration(new_state)

        # Reset per-state bookkeeping on enter
        if new_state == BehaviorState.WANDERING:
            self._move_direction = random.choice([-1.0, 1.0])
            self._facing_left = self._move_direction < 0
            self._current_speed = self._personality.walk_speed
        elif new_state == BehaviorState.PLAYING:
            self._move_direction = random.choice([-1.0, 1.0])
            self._facing_left = self._move_direction < 0
        elif new_state == BehaviorState.IDLE:
            self._pick_idle_variant()

    def _default_duration(self, state: BehaviorState) -> float:
        """Return a randomised duration (seconds) for the given state."""
        p = self._personality
        durations: Dict[BehaviorState, Tuple[float, float]] = {
            BehaviorState.IDLE:              p.idle_duration_range,
            BehaviorState.WANDERING:         p.walk_duration_range,
            BehaviorState.SLEEPING:          (10.0, 30.0),
            BehaviorState.PLAYING:           (2.0, 5.0),
            BehaviorState.EATING:            (3.0, 5.0),
            BehaviorState.CURIOUS:           (1.5, 4.0),
            BehaviorState.FOLLOWING_CURSOR:  (3.0, 8.0),
            BehaviorState.RESTING:           (4.0, 10.0),
            BehaviorState.BEING_PETTED:      (2.0, 4.0),
            BehaviorState.BEING_HELD:        (999.0, 999.0),
            BehaviorState.THROWN:            (999.0, 999.0),
            BehaviorState.RECOVERING:        (_RECOVER_DURATION, _RECOVER_DURATION),
        }
        lo, hi = durations.get(state, (3.0, 6.0))
        return random.uniform(lo, hi)

    def _resolve_animation(self) -> str:
        """Return the animation key string for the current state."""
        return _STATE_TO_ANIM.get(self.state, "idle")

    # ----- idle sub-animations ----- #

    def _pick_idle_variant(self) -> None:
        self._idle_variant = random.choice(_IDLE_VARIANTS)
        self._idle_variant_timer = random.uniform(2.0, 5.0)

    def _tick_idle_variant(self, dt: float) -> None:
        self._idle_variant_timer -= dt
        if self._idle_variant_timer <= 0:
            self._pick_idle_variant()

    # ----- cursor helpers ----- #

    @staticmethod
    def _distance_to(a: Tuple[float, float], b: Tuple[float, float]) -> float:
        dx = a[0] - b[0]
        dy = a[1] - b[1]
        return math.sqrt(dx * dx + dy * dy)

    def _face_towards(
        self,
        target: Tuple[float, float],
        origin: Tuple[float, float],
    ) -> None:
        dx = target[0] - origin[0]
        if abs(dx) > 5:
            self._facing_left = dx < 0

    # ----- emotes from needs ----- #

    def _pick_need_emote(self) -> Optional[str]:
        """Return an emote string if the pet's needs warrant one, else None."""
        needs = self.pet_data.needs
        if needs.hunger < 20 and random.random() < 0.08:
            return "hungry"
        if needs.energy < 15 and random.random() < 0.06:
            return "sleepy"
        if needs.happiness < 20 and random.random() < 0.05:
            return "sad"
        if needs.overall_mood > 85 and random.random() < 0.03:
            return "love"
        return None

    # ----- time of day ----- #

    def _tick_night_check(self, dt: float) -> None:
        self._night_check_timer -= dt
        if self._night_check_timer <= 0:
            self._night_mode = self._check_night()
            self._night_check_timer = 60.0  # re-check every minute

    @staticmethod
    def _check_night() -> bool:
        """Return True if the system clock says it's nighttime (22:00-06:00)."""
        hour = datetime.now().hour
        return hour >= 22 or hour < 6
