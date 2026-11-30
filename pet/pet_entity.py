"""
pet/pet_entity.py - Main Pet entity that ties together data, behaviour,
animation, physics, and effects into a single cohesive game object.

This is the primary object that the application's main loop interacts
with.  It owns the update-render lifecycle and exposes a clean API for
player interactions (grab, drag, release, pet, feed).
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QRect, QRectF, QPointF
from PySide6.QtGui import QPainter

from core.windows_integration import get_foreground_window_rect
from pet.pet_data import PetData, PetAppearance
from pet.behavior import PetBehavior, BehaviorState
from animation.engine import AnimationEngine
from physics.engine import PhysicsBody, PhysicsEngine, Vector2
from animation.effects import EffectsManager


SPECIES_SPEECH: Dict[str, List[str]] = {
    "CAT": ["meow~", "purr~ ♥", "nya!", "nap time?", "*stretch*"],
    "DOG": ["woof!", "arf! ♥", "ball?!", "good boy!", "*wag*"],
    "BUNNY": ["hop hop!", "*sniff*", "carrot?", "boing~", "*wiggle*"],
    "FISH": ["blub blub", "o_o", "*swim*", "bubbles~", "bloop!"],
    "BIRD": ["chirp!", "tweet~ ♪", "flap!", "sky!", "peep!"],
    "SLIME": ["boing!", "bloop~", "*jiggle*", "squish!", "bouncing!"],
    "FROG": ["ribbit!", "croak~", "*boing*", "fly?", "keroppi~"],
    "PENGUIN": ["noot noot!", "*waddle*", "fish?", "brrr~", "slide!"],
    "DRAGON": ["rawr! 🔥", "*puff*", "shiny!", "roar~", "hoard!"],
}


class PetEntity:
    """High-level entity that composes data, AI, physics, animation,
    and particle effects into one updatable/renderable object.

    **Update loop order** (each tick):

    1. Behaviour AI decides desired actions (direction, speed, anim).
    2. Actions are applied to the physics body.
    3. Physics integrates forces (gravity, velocity, collisions).
    4. Animation state is synchronised with physics/behaviour.
    5. Effects (particles, emotes) are updated.

    The entity intentionally does **not** own the window or Qt widget —
    that responsibility belongs to the presentation layer.
    """

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #

    def __init__(
        self,
        data: PetData,
        screen_width: int = 1920,
        screen_height: int = 1080,
    ) -> None:
        # Core data
        self.data: PetData = data

        # Sub-systems
        self.behavior: PetBehavior = PetBehavior(data)
        self.animation_engine: AnimationEngine = AnimationEngine(
            pet_type=data.pet_type,
            appearance=data.appearance,
        )
        self.physics_body: PhysicsBody = PhysicsBody(
            position=Vector2(data.position_x, data.position_y),
            width=int(data.appearance.size),
            height=int(data.appearance.size),
        )
        self.physics_engine: PhysicsEngine = PhysicsEngine(
            self.physics_body, multi_monitor=True, pet_id=data.id
        )
        self.effects_manager: EffectsManager = EffectsManager()

        # State flags
        self.is_active: bool = True
        self._is_grabbed: bool = False
        self._grab_offset: Tuple[float, float] = (0.0, 0.0)
        self._last_drag_positions: List[Tuple[float, float]] = []
        self._drag_velocity: Tuple[float, float] = (0.0, 0.0)

        # Previous physics grounded state for land detection
        self._was_grounded: bool = True

        # Animation override timer (e.g. forced land anim after throw)
        self._anim_override: Optional[str] = None
        self._anim_override_timer: float = 0.0

        # Species-specific movement state
        self._swim_phase: float = 0.0
        self._swim_target_vy: float = 0.0
        self._flight_timer: float = 4.0
        self._is_flying: bool = data.pet_type.upper() in ("FISH", "BIRD", "DRAGON")
        self._follow_cursor: bool = False
        self._seek_target: Optional[Tuple[float, float]] = None
        self.friendship_xp: int = 0

        # Speech, autonomous events, social & window perching
        self._speech_cooldown: float = random.uniform(12.0, 24.0)
        self._random_event_timer: float = random.uniform(28.0, 52.0)
        self._social_cooldown: float = 0.0
        self._window_perching_enabled: bool = True
        self._perched_on_window: bool = False
        self._window_rect: Optional[Tuple[int, int, int, int]] = None
        self._window_check_timer: float = 0.0
        self._activity_intensity: float = 0.75

        self._configure_species_physics()

    def set_activity_intensity(self, level: str) -> None:
        """Scale movement, animation speed, and random events ('calm', 'normal', 'lively')."""
        lvl = str(level).lower().strip()
        intensity_map = {"calm": 0.45, "normal": 0.75, "lively": 1.15}
        anim_map = {"calm": 0.65, "normal": 0.9, "lively": 1.25}
        self._activity_intensity = intensity_map.get(lvl, 0.75)
        self.animation_engine.set_speed(anim_map.get(lvl, 0.9))

    def _configure_species_physics(self) -> None:
        """Apply species-specific gravity, bounce, and fluid drag."""
        sp = self.data.pet_type.upper()
        body = self.physics_body
        if sp == "FISH":
            body.gravity_scale = 0.0
            body.air_drag = 0.96
            body.bounciness = 0.75
            self._is_flying = True
        elif sp in ("BIRD", "DRAGON"):
            body.gravity_scale = 0.0 if self._is_flying else 1.0
            body.air_drag = 0.96 if self._is_flying else 1.0
            body.bounciness = 0.55
        elif sp == "SLIME":
            body.gravity_scale = 1.0
            body.air_drag = 1.0
            body.bounciness = 0.85
            self._is_flying = False
        elif sp == "FROG":
            body.gravity_scale = 1.0
            body.air_drag = 1.0
            body.bounciness = 0.65
            self._is_flying = False
        else:
            body.gravity_scale = 1.0
            body.air_drag = 1.0
            body.bounciness = 0.6
            self._is_flying = False

    # ------------------------------------------------------------------ #
    # Main update
    # ------------------------------------------------------------------ #

    def update(self, dt: float, cursor_pos: Optional[Tuple[float, float]] = None) -> None:
        """Advance the pet by *dt* seconds.

        Parameters
        ----------
        dt : float
            Time elapsed since last tick (seconds).  Typically 1/60.
        cursor_pos : tuple[float, float] | None
            Current mouse cursor position in screen coordinates, or
            ``None`` if unknown / off-screen.
        """
        if not self.is_active:
            return

        # Clamp dt to avoid physics explosions on lag spikes
        dt = min(dt, 0.1)

        pet_pos = (self.physics_body.x, self.physics_body.y)

        # ---- 1. Behaviour AI ---- #
        actions = self.behavior.update(dt, cursor_pos, self._is_grabbed, pet_pos)

        # ---- 2. Apply movement to physics ---- #
        sp = self.data.pet_type.upper()
        is_sleeping = self.behavior.state == BehaviorState.SLEEPING
        if not self._is_grabbed:
            if is_sleeping:
                # Sleeping pets stay completely still!
                self.physics_body.velocity_x = 0.0
                if sp in ("FISH", "BIRD", "DRAGON"):
                    self.physics_body.velocity_y = 0.0
                    self.physics_body.gravity_scale = 0.0 if sp == "FISH" else 1.0
                    self._is_flying = sp == "FISH"
            else:
                move_dir: float = actions.get("move_direction", 0.0)
                move_speed: float = actions.get("move_speed", 0.0) * self._activity_intensity

                # Optional target seeking (desktop toy / treat / follow cursor)
                if self._seek_target is not None:
                    tx, ty = self._seek_target
                    cx = self.physics_body.x + self.data.appearance.size / 2
                    cy = self.physics_body.y + self.data.appearance.size / 2
                    dx = tx - cx
                    dy = ty - cy
                    dist = math.hypot(dx, dy)
                    if dist > 20.0:
                        move_dir = 1.0 if dx > 0 else -1.0
                        move_speed = self.data.personality.run_speed * self._activity_intensity
                        actions["flip"] = dx > 0
                        actions["animation_state"] = "run"
                        if sp in ("FISH", "BIRD", "DRAGON"):
                            self.physics_body.velocity_y = (dy / dist) * move_speed * 0.85
                    else:
                        self._seek_target = None

                elif self._follow_cursor and cursor_pos is not None:
                    cx = self.physics_body.x + self.data.appearance.size / 2
                    cy = self.physics_body.y + self.data.appearance.size / 2
                    dx = cursor_pos[0] - cx
                    dy = cursor_pos[1] - cy
                    dist = math.hypot(dx, dy)
                    if dist > 48.0:
                        move_dir = 1.0 if dx > 0 else -1.0
                        move_speed = self.data.personality.run_speed * 0.9 * self._activity_intensity
                        actions["flip"] = dx > 0
                        actions["animation_state"] = "run"
                        if sp in ("FISH", "BIRD", "DRAGON"):
                            self.physics_body.velocity_y = (dy / dist) * move_speed * 0.8

                # Species-unique aerial / aquatic / bouncy movement
                if sp == "FISH":
                    self._swim_phase += dt * 1.8 * self._activity_intensity
                    self.physics_body.gravity_scale = 0.0
                    if abs(move_dir) > 0.05:
                        self.physics_body.velocity_x = move_dir * move_speed
                    if self._seek_target is None and not self._follow_cursor:
                        self.physics_body.velocity_y += math.sin(self._swim_phase) * 75.0 * self._activity_intensity * dt

                elif sp in ("BIRD", "DRAGON"):
                    self._flight_timer -= dt * self._activity_intensity
                    if self._flight_timer <= 0:
                        self._is_flying = not self._is_flying
                        self._flight_timer = 5.5 if self._is_flying else 4.5
                        self.physics_body.gravity_scale = 0.0 if self._is_flying else 1.0
                        self.physics_body.air_drag = 0.96 if self._is_flying else 1.0
                        if self._is_flying and self.physics_body.is_grounded:
                            self.physics_body.velocity_y = -220.0
                    if self._is_flying:
                        self._swim_phase += dt * 2.4 * self._activity_intensity
                        if abs(move_dir) > 0.05:
                            self.physics_body.velocity_x = move_dir * move_speed * 1.15
                        if self._seek_target is None and not self._follow_cursor:
                            self.physics_body.velocity_y += math.sin(self._swim_phase) * 110.0 * self._activity_intensity * dt
                    elif self.physics_body.is_grounded:
                        self.physics_body.velocity_x = move_dir * move_speed

                elif sp == "SLIME":
                    if self.physics_body.is_grounded:
                        self.physics_body.velocity_x = move_dir * move_speed
                        if abs(move_dir) > 0.1 and abs(self.physics_body.velocity_y) < 5.0:
                            self.physics_body.velocity_y = -220.0 * max(0.7, self._activity_intensity)
                            self.physics_body.is_grounded = False

                elif sp == "FROG":
                    if self.physics_body.is_grounded:
                        self.physics_body.velocity_x = move_dir * move_speed * 1.15
                        if abs(move_dir) > 0.1 and abs(self.physics_body.velocity_y) < 5.0:
                            self.physics_body.velocity_y = -320.0 * max(0.7, self._activity_intensity)
                            self.physics_body.is_grounded = False

                elif sp == "BUNNY":
                    if self.physics_body.is_grounded:
                        self.physics_body.velocity_x = move_dir * move_speed
                        if abs(move_dir) > 0.1 and abs(self.physics_body.velocity_y) < 5.0:
                            self.physics_body.velocity_y = -160.0 * max(0.7, self._activity_intensity)
                            self.physics_body.is_grounded = False

                else:
                    if self.physics_body.is_grounded:
                        self.physics_body.velocity_x = move_dir * move_speed

        # ---- 3. Physics integration ---- #
        if self._is_grabbed:
            self._perched_on_window = False
            self.physics_body.velocity_x = self._drag_velocity[0]
            self.physics_body.velocity_y = self._drag_velocity[1]
            self.physics_engine.update(dt)
        else:
            self.physics_engine.update(dt)

        # ---- 3b. Window perching (sit on top of active Windows apps) ---- #
        self._window_check_timer -= dt
        if self._window_check_timer <= 0.0:
            self._window_check_timer = 0.25
            if self._window_perching_enabled and sp != "FISH":
                self._window_rect = get_foreground_window_rect()
            else:
                self._window_rect = None

        if (
            not self._is_grabbed
            and self._window_perching_enabled
            and self._window_rect is not None
            and sp != "FISH"
            and not self._is_flying
        ):
            wl, wt, wr, _wb = self._window_rect
            pcx = self.physics_body.x + self.data.appearance.size / 2.0
            pbot = self.physics_body.y + self.data.appearance.size
            if self.physics_body.velocity_y < -20.0:
                self._perched_on_window = False
            elif wl <= pcx <= wr:
                if self._perched_on_window and abs(pbot - wt) <= 18.0:
                    self.physics_body.y = float(wt - self.data.appearance.size)
                    self.physics_body.velocity_y = 0.0
                    self.physics_body.is_grounded = True
                    self.physics_body.velocity_x *= self.physics_body.friction
                elif self.physics_body.velocity_y >= 0.0 and (wt - 8.0) <= pbot <= (wt + 22.0):
                    self.physics_body.y = float(wt - self.data.appearance.size)
                    self.physics_body.velocity_y = 0.0
                    self.physics_body.is_grounded = True
                    self._perched_on_window = True
                else:
                    self._perched_on_window = False
            else:
                self._perched_on_window = False
        else:
            self._perched_on_window = False

        # ---- landing detection ---- #
        is_grounded_now = self.physics_body.is_grounded
        if is_grounded_now and not self._was_grounded:
            # Just landed
            impact = abs(self.physics_body.velocity_y)
            self.behavior.on_landed(impact)
            if impact > 100:
                self.effects_manager.spawn_effect(
                    "dust",
                    self.physics_body.x + self.data.appearance.size / 2,
                    self.physics_body.y + self.data.appearance.size,
                )
            self._anim_override = "land"
            self._anim_override_timer = 0.4
        self._was_grounded = is_grounded_now

        # ---- 4. Resolve animation state ---- #
        anim_state = self._resolve_anim_state(actions)
        flip = actions.get("flip", False)
        self.animation_engine.set_state(anim_state, flip)
        self.animation_engine.update(dt)

        # Tick anim override timer
        if self._anim_override_timer > 0:
            self._anim_override_timer -= dt
            if self._anim_override_timer <= 0:
                self._anim_override = None

        # ---- 5. Effects ---- #
        effect_names: List[str] = actions.get("effects", [])
        center_x = self.physics_body.x + self.data.appearance.size / 2
        top_y = self.physics_body.y
        bottom_y = self.physics_body.y + self.data.appearance.size

        for eff in effect_names:
            if eff == "hearts":
                self.effects_manager.spawn_effect("hearts", center_x, top_y - 10)
            elif eff == "zzz":
                self.effects_manager.spawn_effect("zzz", center_x + 20, top_y - 5)
            elif eff == "dust":
                self.effects_manager.spawn_effect("dust", center_x, bottom_y)
            elif eff == "munch":
                self.effects_manager.spawn_effect("munch", center_x, top_y + self.data.appearance.size * 0.6)

        emote = actions.get("emote")
        if emote is not None:
            self.effects_manager.spawn_emote(emote, center_x, top_y - 20)

        self.effects_manager.update(dt)

        # ---- 6. Autonomous speech & mood thought bubbles ---- #
        if self._social_cooldown > 0:
            self._social_cooldown -= dt

        self._speech_cooldown -= dt
        if (
            self._speech_cooldown <= 0.0
            and not self._is_grabbed
            and self.behavior.state != BehaviorState.SLEEPING
        ):
            self._speech_cooldown = random.uniform(28.0, 52.0)
            if self.data.needs.hunger < 25.0:
                self.say("🍖 hungry~")
            elif self.data.needs.energy < 20.0:
                self.say("💤 sleepy...")
            elif self.data.needs.happiness > 85.0 and random.random() < 0.35:
                self.say("♥")
            else:
                phrases = SPECIES_SPEECH.get(sp, ["..."])
                self.say(random.choice(phrases))

        # ---- 7. Random autonomous events ---- #
        self._random_event_timer -= dt
        if (
            self._random_event_timer <= 0.0
            and not self._is_grabbed
            and self.behavior.state in (BehaviorState.IDLE, BehaviorState.WANDERING)
        ):
            self._random_event_timer = random.uniform(35.0, 70.0)
            evt = random.choice(["backflip", "butterfly", "zoomies", "cozy"])
            if evt == "backflip":
                self.do_trick()
                self.say("ta-da! ✨")
            elif evt == "butterfly":
                self.effects_manager.spawn_effect("stars", center_x, top_y)
                self.effects_manager.spawn_effect("music_notes", center_x, top_y - 12)
                self.say("ooh! 🦋")
                if self.physics_body.is_grounded:
                    self.physics_body.velocity_y = -210.0
                    self.physics_body.is_grounded = False
            elif evt == "zoomies":
                self.physics_body.velocity_x = random.choice([-1.0, 1.0]) * 380.0
                self.effects_manager.spawn_effect("dust", center_x, bottom_y)
                self.say("ZOOM! 💨")
            else:
                self.behavior.state = BehaviorState.RESTING
                self.behavior.state_timer = 5.0
                self.say("cozy~")

        # ---- Sync position back to data ---- #
        self.data.position_x = self.physics_body.x
        self.data.position_y = self.physics_body.y

    # ------------------------------------------------------------------ #
    # Rendering
    # ------------------------------------------------------------------ #

    def render(self, painter: QPainter, offset_x: int = 0, offset_y: int = 0) -> None:
        """Draw the pet's current frame and active effects."""
        if not self.is_active:
            return

        rot_deg = math.degrees(self.physics_body.rotation)
        self.animation_engine.render(
            painter,
            offset_x,
            offset_y,
            rotation_deg=rot_deg,
        )

        # Draw effects relative to widget coordinates
        rel_x = offset_x - int(self.physics_body.x)
        rel_y = offset_y - int(self.physics_body.y)
        self.effects_manager.render(painter, rel_x, rel_y)

    # ------------------------------------------------------------------ #
    # Interaction API
    # ------------------------------------------------------------------ #

    def grab(self, pos: Tuple[float, float]) -> None:
        """Start holding the pet.  *pos* is the click position."""
        self._is_grabbed = True
        self._grab_offset = (
            pos[0] - self.physics_body.x,
            pos[1] - self.physics_body.y,
        )
        self._last_drag_positions = [pos]
        self._drag_velocity = (0.0, 0.0)
        self.physics_body.is_grabbed = True
        self.physics_body.is_grounded = False
        self.behavior.on_grabbed()

    def drag(self, pos: Tuple[float, float]) -> None:
        """Update position while being held."""
        if not self._is_grabbed:
            return

        new_x = pos[0] - self._grab_offset[0]
        new_y = pos[1] - self._grab_offset[1]
        dx = new_x - self.physics_body.x
        self.physics_body.x = new_x
        self.physics_body.y = new_y

        # Subtle tilt from horizontal drag movement (clamped)
        target_rot = max(-0.26, min(0.26, dx * 0.02))
        self.physics_body.rotation = self.physics_body.rotation * 0.75 + target_rot * 0.25

        # Track recent positions for release-velocity calculation
        self._last_drag_positions.append(pos)
        if len(self._last_drag_positions) > 5:
            self._last_drag_positions.pop(0)

        # Estimate velocity from last few positions
        if len(self._last_drag_positions) >= 2:
            p1 = self._last_drag_positions[-2]
            p2 = self._last_drag_positions[-1]
            scale = 60.0
            self._drag_velocity = (
                (p2[0] - p1[0]) * scale,
                (p2[1] - p1[1]) * scale,
            )

    def release(self, throw_velocity: Optional[Tuple[float, float]] = None) -> None:
        """Let go of the pet, applying any throw velocity."""
        if not self._is_grabbed:
            return

        self._is_grabbed = False
        self.physics_body.is_grabbed = False

        vx, vy = throw_velocity if throw_velocity is not None else self._drag_velocity
        speed = math.hypot(vx, vy)

        # Gentle placement if released slowly near ground
        if speed < 60.0:
            vx = 0.0
            vy = min(vy, 40.0)
            self.physics_body.rotation = 0.0
            self.physics_body.angular_velocity = 0.0

        self.physics_body.velocity_x = vx
        self.physics_body.velocity_y = vy
        self.physics_body.is_grounded = False

        if speed > 900.0:
            self._anim_override = "dizzy"
            self._anim_override_timer = 1.4
            self.effects_manager.spawn_effect(
                "stars",
                self.physics_body.x + self.data.appearance.size / 2,
                self.physics_body.y - 10,
            )
            self.say(random.choice(["woaaah!", "dizzy~ @.@"]))

        self.behavior.on_released(speed)
        self._last_drag_positions.clear()
        self._drag_velocity = (0.0, 0.0)

    def say(self, text: str, duration: float = 2.6) -> None:
        """Show a speech bubble above the pet."""
        cx = self.physics_body.x + self.data.appearance.size / 2
        self.effects_manager.spawn_speech(text, cx, self.physics_body.y - 6, duration=duration)

    def _add_xp(self, amount: int) -> None:
        """Grant friendship XP and celebrate level-ups with confetti."""
        old_lv = 1 + (self.friendship_xp // 50)
        self.friendship_xp += amount
        new_lv = 1 + (self.friendship_xp // 50)
        if new_lv > old_lv:
            cx = self.physics_body.x + self.data.appearance.size / 2
            self.effects_manager.spawn_effect("confetti", cx, self.physics_body.y)
            self.say(f"LEVEL UP! Lv.{new_lv} ★", duration=3.0)

    def celebrate(self) -> None:
        """Throw a mini confetti party!"""
        if self._is_grabbed:
            return
        self.do_trick()
        cx = self.physics_body.x + self.data.appearance.size / 2
        self.effects_manager.spawn_effect("confetti", cx, self.physics_body.y)
        self.say("PARTY! 🎉", duration=2.4)

    def play(self) -> None:
        """Play interaction."""
        if self._is_grabbed:
            return
        self.data.needs.happiness = min(100.0, self.data.needs.happiness + 12.0)
        self._add_xp(10)
        self._anim_override = "playing"
        self._anim_override_timer = 1.8
        center_x = self.physics_body.x + self.data.appearance.size / 2
        top_y = self.physics_body.y
        self.effects_manager.spawn_effect("music_notes", center_x, top_y - 10)
        self.say(random.choice(["whee!", "play! ♪", "fun!"]))

    def do_trick(self) -> None:
        """Perform an acrobatic flip / jump trick with sparkles."""
        if self._is_grabbed:
            return
        self.physics_body.velocity_y = -440.0
        self.physics_body.angular_velocity = 11.0
        self.physics_body.is_grounded = False
        self._perched_on_window = False
        self.data.needs.happiness = min(100.0, self.data.needs.happiness + 15.0)
        self._add_xp(15)
        self._anim_override = "happy"
        self._anim_override_timer = 1.4
        cx = self.physics_body.x + self.data.appearance.size / 2
        self.effects_manager.spawn_effect("stars", cx, self.physics_body.y)
        self.effects_manager.spawn_effect("confetti", cx, self.physics_body.y)
        self.say(random.choice(["wheee! ✨", "ta-da! ★", "look!"]))

    def toggle_sleep(self) -> None:
        """Put the pet to sleep or wake it up."""
        if self.behavior.state == BehaviorState.SLEEPING:
            self.behavior.state = BehaviorState.IDLE
            self.behavior.state_timer = 3.0
            self._anim_override = "wake_up"
            self._anim_override_timer = 0.6
            self.say("*yawn~*")
        else:
            self.behavior.state = BehaviorState.SLEEPING
            self.behavior.state_timer = 25.0
            self.physics_body.velocity_x = 0.0
            if self.data.pet_type.upper() == "FISH":
                self.physics_body.velocity_y = 0.0
            cx = self.physics_body.x + self.data.appearance.size / 2
            self.effects_manager.spawn_effect("zzz", cx + 14, self.physics_body.y)
            self.say("zzZ...")

    def toggle_follow_cursor(self) -> bool:
        """Toggle cursor-following mode and return the new state."""
        self._follow_cursor = not self._follow_cursor
        self.say("following! 🧲" if self._follow_cursor else "free~")
        return self._follow_cursor

    def set_seek_target(self, target: Optional[Tuple[float, float]]) -> None:
        """Direct pet toward a desktop toy or treat."""
        self._seek_target = target

    def is_idle(self) -> bool:
        """Return True when the pet is calmly resting/idle on the ground."""
        return (
            not self._is_grabbed
            and self.physics_body.is_grounded
            and abs(self.physics_body.velocity_x) < 1.0
            and abs(self.physics_body.velocity_y) < 1.0
            and self.behavior.state in (BehaviorState.IDLE, BehaviorState.SLEEPING, BehaviorState.RESTING)
        )

    def pet(self) -> None:
        """Petting interaction (double-click / hold-click)."""
        if self._is_grabbed:
            return
        self.behavior.on_petted()
        self._add_xp(5)
        center_x = self.physics_body.x + self.data.appearance.size / 2
        top_y = self.physics_body.y
        self.effects_manager.spawn_effect("hearts", center_x, top_y - 10)
        sp = self.data.pet_type.upper()
        phrases = SPECIES_SPEECH.get(sp, ["yay! ♥"])
        self.say(random.choice([phrases[0], "♥ love!", "happy~"]))

    def feed(self) -> None:
        """Feeding interaction."""
        if self._is_grabbed:
            return
        self.behavior.on_fed()
        self._add_xp(5)
        center_x = self.physics_body.x + self.data.appearance.size / 2
        top_y = self.physics_body.y
        self.effects_manager.spawn_effect("munch", center_x, top_y + self.data.appearance.size * 0.6)
        self.say(random.choice(["yum! ~", "mmm ♥", "tasty!"]))

    # ------------------------------------------------------------------ #
    # Appearance / configuration
    # ------------------------------------------------------------------ #

    def set_appearance(self, appearance: PetAppearance) -> None:
        """Replace the pet's visual configuration and rebuild sprites."""
        self.data.appearance = appearance
        self.animation_engine.update_appearance(appearance)
        self.physics_body.width = int(appearance.size)
        self.physics_body.height = int(appearance.size)

    def set_screen_bounds(self, width: int = 0, height: int = 0, multi_monitor: bool = True) -> None:
        """Refresh physics screen bounds (multi-monitor aware)."""
        self.physics_engine._multi_monitor = multi_monitor
        self.physics_engine.refresh_bounds()

    # ------------------------------------------------------------------ #
    # Bounds & Physics property proxies
    # ------------------------------------------------------------------ #

    @property
    def x(self) -> float:
        return self.physics_body.x

    @x.setter
    def x(self, value: float) -> None:
        self.physics_body.x = value

    @property
    def y(self) -> float:
        return self.physics_body.y

    @y.setter
    def y(self, value: float) -> None:
        self.physics_body.y = value

    @property
    def width(self) -> int:
        return self.physics_body.width

    @property
    def height(self) -> int:
        return self.physics_body.height

    @property
    def rotation(self) -> float:
        return self.physics_body.rotation

    @rotation.setter
    def rotation(self, value: float) -> None:
        self.physics_body.rotation = value

    def get_bounds(self) -> QRect:
        """Return the pet's current bounding rectangle."""
        size = self.data.appearance.size
        return QRect(
            int(self.physics_body.x),
            int(self.physics_body.y),
            size,
            size,
        )

    def contains_point(self, x: float, y: float) -> bool:
        """Check whether a screen point is inside the pet's bounds."""
        bounds = self.get_bounds()
        return bounds.contains(int(x), int(y))

    # ------------------------------------------------------------------ #
    # Serialization
    # ------------------------------------------------------------------ #

    def save_state(self) -> Dict[str, Any]:
        """Persist the pet's data to a JSON-ready dict.

        Runtime-only state (physics velocity, current animation frame)
        is intentionally **not** saved — it will be re-initialised on
        load.
        """
        self.data.position_x = self.physics_body.x
        self.data.position_y = self.physics_body.y
        return self.data.to_dict()

    def load_state(self, state: Dict[str, Any]) -> None:
        """Restore a pet from a previously saved dict."""
        self.data = PetData.from_dict(state)
        self.behavior = PetBehavior(self.data)
        self.animation_engine = AnimationEngine(
            pet_type=self.data.pet_type,
            appearance=self.data.appearance,
        )
        self.physics_body.x = self.data.position_x
        self.physics_body.y = self.data.position_y
        self.physics_body.width = float(self.data.appearance.size)
        self.physics_body.height = float(self.data.appearance.size)
        self.physics_body.velocity_x = 0.0
        self.physics_body.velocity_y = 0.0
        self.effects_manager.clear()
        self.is_active = True

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _resolve_anim_state(self, actions: Dict[str, Any]) -> str:
        """Determine the final animation state string, reconciling
        behaviour desires with physics reality."""

        # Animation override always wins (e.g. landing)
        if self._anim_override is not None:
            return self._anim_override

        # Grabbed / thrown have physics priority
        if self._is_grabbed:
            return "grabbed"

        if self.behavior.state == BehaviorState.THROWN:
            return "thrown"

        sp = self.data.pet_type.upper()
        # Swimming fish & flying bird/dragon play active motion animations in mid-air
        if not self.physics_body.is_grounded and not self._is_grabbed:
            if sp == "FISH":
                return "playing" if abs(self.physics_body.velocity_x) > 40 else "idle"
            if sp in ("BIRD", "DRAGON") and self._is_flying:
                return "playing"
            if self.physics_body.velocity_y < -40:
                return "jump"
            return "fall"

        # On the ground — use whatever the behaviour AI asked for
        desired: str = actions.get("animation_state", "idle")

        # If behaviour says walk but physics is barely moving, show idle
        if desired in ("walk", "run"):
            if abs(self.physics_body.velocity_x) < 5.0:
                return "idle"

        return desired

    def __repr__(self) -> str:
        return (
            f"PetEntity({self.data.name!r}, state={self.behavior.state.name}, "
            f"pos=({self.physics_body.x:.0f}, {self.physics_body.y:.0f}))"
        )
