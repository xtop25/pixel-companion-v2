"""
Pixel Companion V2 — Animation Engine
=====================================
State machine, frame-accumulator playback, smooth transitions,
directional flipping, rotation support, and accessory overlay rendering.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap, QTransform

from animation.sprite_generator import SpriteGenerator
from core.constants import ANIMATION_FPS


# State transition rules: (from_state, to_state) -> optional intermediate state
TRANSITION_BRIDGE: Dict[tuple[str, str], str] = {
    ("sleep", "idle"): "wake_up",
    ("sleep", "walk"): "wake_up",
    ("sleep", "run"): "wake_up",
    ("fall", "idle"): "land",
    ("thrown", "idle"): "land",
}

# States that play once and then return to idle (unless overridden)
NON_LOOPING_STATES = {
    "blink",
    "wake_up",
    "land",
    "jump",
    "eating",
    "eat",
    "petting",
    "petted",
}

# Per-state FPS multipliers for expressive timing
STATE_SPEED_FACTOR: Dict[str, float] = {
    "idle": 0.55,
    "idle_alt": 0.65,
    "blink": 1.2,
    "walk": 1.0,
    "run": 1.45,
    "sleep": 0.35,
    "wake_up": 0.8,
    "jump": 1.2,
    "fall": 0.8,
    "land": 1.1,
    "happy": 1.1,
    "sad": 0.6,
    "curious": 0.8,
    "scared": 1.4,
    "petting": 1.0,
    "eating": 1.0,
    "playing": 1.25,
    "grabbed": 0.9,
    "dragged": 1.0,
    "thrown": 1.3,
    "dizzy": 1.1,
}


class AnimationEngine:
    """Frame-accurate sprite animation engine with state transitions."""

    def __init__(
        self,
        pet_type: str = "CAT",
        appearance: Any = None,
        base_fps: int = ANIMATION_FPS,
    ) -> None:
        self.pet_type: str = pet_type
        self.appearance: Any = appearance
        self.base_fps: float = float(base_fps)

        self.current_state: str = "idle"
        self._queued_state: Optional[str] = None
        self.current_frame: int = 0
        self.frame_timer: float = 0.0
        self.speed_multiplier: float = 1.0
        self.is_flipped: bool = False
        self.is_playing: bool = True
        self.rotation_deg: float = 0.0
        self._on_complete: Optional[Callable[[], None]] = None

        self.sprites: Dict[str, List[QPixmap]] = {}
        self._flipped_cache: Dict[tuple[str, int], QPixmap] = {}

        if appearance is not None:
            self.rebuild_sprites()

    # ------------------------------------------------------------------
    # Sprite management
    # ------------------------------------------------------------------

    def _extract_colors(self, appearance: Any) -> Dict[str, str]:
        if isinstance(appearance, dict):
            return dict(appearance)
        return {
            "primary": getattr(appearance, "primary_color", "#F4A836"),
            "secondary": getattr(appearance, "secondary_color", "#FCEABB"),
            "eye": getattr(appearance, "eye_color", "#302A2A"),
            "accent": getattr(appearance, "accent_color", "#D9828B"),
            "outline": getattr(appearance, "outline_color", "#3A2514"),
        }

    def rebuild_sprites(self) -> None:
        colors = self._extract_colors(self.appearance)
        size = int(getattr(self.appearance, "size", 128) or 128)
        self.sprites = SpriteGenerator.generate_pet_sprites(
            self.pet_type, colors, size=size
        )
        self._flipped_cache.clear()

    def update_appearance(self, appearance: Any) -> None:
        self.appearance = appearance
        self.rebuild_sprites()

    def set_pet_type(self, pet_type: str) -> None:
        self.pet_type = pet_type
        self.rebuild_sprites()

    def set_sprites(self, sprites_dict: Dict[str, List[QPixmap]]) -> None:
        self.sprites = sprites_dict
        self._flipped_cache.clear()

    # ------------------------------------------------------------------
    # Playback & state control
    # ------------------------------------------------------------------

    def set_state(self, new_state: str, flip: bool = False) -> None:
        self.is_flipped = flip
        normalized = self._normalize_state(new_state)
        if normalized == self.current_state:
            return

        bridge = TRANSITION_BRIDGE.get((self.current_state, normalized))
        if bridge and bridge in self.sprites:
            self.current_state = bridge
            self._queued_state = normalized
        else:
            self.current_state = normalized
            self._queued_state = None

        self.current_frame = 0
        self.frame_timer = 0.0

    def play(
        self,
        state: str,
        loop: bool = True,
        on_complete: Optional[Callable[[], None]] = None,
    ) -> None:
        self._on_complete = on_complete
        self._queued_state = None if loop else "idle"
        self.set_state(state, self.is_flipped)
        self.is_playing = True

    def transition_to(self, new_state: str) -> None:
        self.set_state(new_state, self.is_flipped)

    def set_direction(self, facing_right: bool) -> None:
        # Base sprites face left; flip horizontally to face right
        self.is_flipped = facing_right

    def set_speed(self, multiplier: float) -> None:
        self.speed_multiplier = max(0.2, min(3.0, multiplier))

    def pause(self) -> None:
        self.is_playing = False

    def resume(self) -> None:
        self.is_playing = True

    def _normalize_state(self, state: str) -> str:
        s = str(state).lower().strip()
        if s in ("walk_left", "walk_right"):
            return "walk"
        if s in ("run_left", "run_right"):
            return "run"
        if s in self.sprites:
            return s
        return "idle"

    # ------------------------------------------------------------------
    # Update & Render
    # ------------------------------------------------------------------

    def update(self, dt: float) -> Optional[QPixmap]:
        if not self.sprites:
            return None

        frames = self.sprites.get(self.current_state) or self.sprites.get("idle")
        if not frames:
            return None

        if self.is_playing and len(frames) > 1:
            factor = STATE_SPEED_FACTOR.get(self.current_state, 1.0)
            fps = self.base_fps * factor * self.speed_multiplier
            frame_duration = 1.0 / max(1.0, fps)

            self.frame_timer += dt
            while self.frame_timer >= frame_duration:
                self.frame_timer -= frame_duration
                self.current_frame += 1
                if self.current_frame >= len(frames):
                    if self._queued_state is not None:
                        next_st = self._queued_state
                        self._queued_state = None
                        self.current_state = next_st
                        self.current_frame = 0
                        frames = self.sprites.get(next_st, frames)
                    elif self.current_state in NON_LOOPING_STATES:
                        if self._on_complete:
                            cb = self._on_complete
                            self._on_complete = None
                            cb()
                        self.current_state = "idle"
                        self.current_frame = 0
                        frames = self.sprites.get("idle", frames)
                    else:
                        self.current_frame = 0

        return self.get_current_frame()

    def get_current_frame(self) -> Optional[QPixmap]:
        if not self.sprites:
            return None
        frames = self.sprites.get(self.current_state) or self.sprites.get("idle")
        if not frames:
            return None
        idx = self.current_frame % len(frames)
        pm = frames[idx]
        if not self.is_flipped:
            return pm

        key = (self.current_state, idx)
        flipped = self._flipped_cache.get(key)
        if flipped is None:
            flipped = pm.transformed(QTransform().scale(-1, 1))
            self._flipped_cache[key] = flipped
        return flipped

    def render(
        self,
        painter: QPainter,
        x: int,
        y: int,
        rotation_deg: Optional[float] = None,
    ) -> None:
        pm = self.get_current_frame()
        if pm is None:
            return

        rot = self.rotation_deg if rotation_deg is None else rotation_deg
        w = pm.width()
        h = pm.height()

        painter.save()
        if abs(rot) > 0.2:
            cx = x + w / 2.0
            cy = y + h / 2.0
            painter.translate(cx, cy)
            painter.rotate(rot)
            painter.drawPixmap(int(-w / 2.0), int(-h / 2.0), pm)
            self._render_accessories(painter, int(-w / 2.0), int(-h / 2.0), w)
        else:
            painter.drawPixmap(x, y, pm)
            self._render_accessories(painter, x, y, w)
        painter.restore()

    def _render_accessories(self, painter: QPainter, x: int, y: int, size: int) -> None:
        # Accessories removed per user feedback for clean pixel-art silhouettes.
        return
