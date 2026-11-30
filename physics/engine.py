"""
Pixel Companion V2 - Physics Engine
=====================================
Provides ``Vector2``, ``PhysicsBody``, and ``PhysicsEngine`` for realistic
grab-drag-throw-bounce desktop pet physics with multi-monitor support.
"""

from __future__ import annotations

import math
import time
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from core.constants import (
    BOUNCE_DAMPING,
    FRICTION,
    GRAVITY,
    GROUND_THRESHOLD,
    MAX_VELOCITY,
    ROTATION_DAMPING,
    SCREEN_MARGIN_BOTTOM,
    SCREEN_MARGIN_LEFT,
    SCREEN_MARGIN_RIGHT,
    SCREEN_MARGIN_TOP,
    SNAP_BACK_SPEED,
    THROW_MULTIPLIER,
    VELOCITY_HISTORY_SIZE,
)
from core.events import (
    PET_GRABBED,
    PET_LANDED,
    PET_RELEASED,
    PET_THROWN,
    global_event_bus,
)

logger = logging.getLogger(__name__)


# ─── Vector2 ──────────────────────────────────────────────────────────────────

class Vector2:
    """Minimal 2-D vector with the arithmetic operators physics code needs."""

    __slots__ = ("x", "y")

    def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
        self.x = x
        self.y = y

    # ── Factories ──────────────────────────────────────────────────────────

    @classmethod
    def zero(cls) -> "Vector2":
        return cls(0.0, 0.0)

    @classmethod
    def from_tuple(cls, t: Tuple[float, float]) -> "Vector2":
        return cls(t[0], t[1])

    # ── Arithmetic ─────────────────────────────────────────────────────────

    def __add__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x + other.x, self.y + other.y)

    def __iadd__(self, other: "Vector2") -> "Vector2":
        self.x += other.x
        self.y += other.y
        return self

    def __sub__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x - other.x, self.y - other.y)

    def __isub__(self, other: "Vector2") -> "Vector2":
        self.x -= other.x
        self.y -= other.y
        return self

    def __mul__(self, scalar: float) -> "Vector2":
        return Vector2(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> "Vector2":
        return self.__mul__(scalar)

    def __imul__(self, scalar: float) -> "Vector2":
        self.x *= scalar
        self.y *= scalar
        return self

    def __truediv__(self, scalar: float) -> "Vector2":
        return Vector2(self.x / scalar, self.y / scalar)

    def __neg__(self) -> "Vector2":
        return Vector2(-self.x, -self.y)

    # ── Queries ────────────────────────────────────────────────────────────

    @property
    def length(self) -> float:
        return math.hypot(self.x, self.y)

    @property
    def length_sq(self) -> float:
        return self.x * self.x + self.y * self.y

    def normalized(self) -> "Vector2":
        mag = self.length
        if mag < 1e-9:
            return Vector2.zero()
        return Vector2(self.x / mag, self.y / mag)

    def dot(self, other: "Vector2") -> float:
        return self.x * other.x + self.y * other.y

    def clamped(self, max_length: float) -> "Vector2":
        """Return a copy clamped to *max_length*."""
        sq = self.length_sq
        if sq <= max_length * max_length:
            return Vector2(self.x, self.y)
        mag = math.sqrt(sq)
        scale = max_length / mag
        return Vector2(self.x * scale, self.y * scale)

    def lerp(self, target: "Vector2", t: float) -> "Vector2":
        """Linear interpolation toward *target* by factor *t* ∈ [0, 1]."""
        return Vector2(
            self.x + (target.x - self.x) * t,
            self.y + (target.y - self.y) * t,
        )

    def copy(self) -> "Vector2":
        return Vector2(self.x, self.y)

    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    # ── Dunder ─────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"Vector2({self.x:.1f}, {self.y:.1f})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector2):
            return NotImplemented
        return math.isclose(self.x, other.x) and math.isclose(self.y, other.y)


# ─── PhysicsBody ───────────────────────────────────────────────────────────────

@dataclass
class PhysicsBody:
    """Movable body in the physics simulation."""

    position: Vector2 = field(default_factory=Vector2.zero)
    velocity: Vector2 = field(default_factory=Vector2.zero)
    acceleration: Vector2 = field(default_factory=Vector2.zero)

    rotation: float = 0.0           # radians, 0 = upright
    angular_velocity: float = 0.0   # rad / s

    mass: float = 1.0
    bounciness: float = BOUNCE_DAMPING
    friction: float = FRICTION
    gravity_scale: float = 1.0      # 0.0 for swimming/flying, 1.0 for ground pets
    air_drag: float = 1.0           # <1.0 for fluid/water resistance

    width: int = 128
    height: int = 128

    is_grounded: bool = False
    is_grabbed: bool = False

    # Convenience scalar properties for callers using x/y/velocity_x/velocity_y
    @property
    def x(self) -> float:
        return self.position.x

    @x.setter
    def x(self, value: float) -> None:
        self.position.x = value

    @property
    def y(self) -> float:
        return self.position.y

    @y.setter
    def y(self, value: float) -> None:
        self.position.y = value

    @property
    def velocity_x(self) -> float:
        return self.velocity.x

    @velocity_x.setter
    def velocity_x(self, value: float) -> None:
        self.velocity.x = value

    @property
    def velocity_y(self) -> float:
        return self.velocity.y

    @velocity_y.setter
    def velocity_y(self, value: float) -> None:
        self.velocity.y = value

    def apply_impulse(self, force: Vector2) -> None:
        """Apply an instantaneous impulse (mass-independent for game feel)."""
        self.velocity += force

    def kinetic_energy(self) -> float:
        return 0.5 * self.mass * self.velocity.length_sq


# ─── Screen Bounds ─────────────────────────────────────────────────────────────

@dataclass
class ScreenBounds:
    """Rectangular region the pet is confined to."""
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def get_screen_bounds(multi_monitor: bool = True) -> ScreenBounds:
    """Return the bounding rectangle for the available desktop area.

    When *multi_monitor* is ``True`` the virtual desktop spanning all monitors
    is used; otherwise only the primary monitor is considered.

    Uses PySide6's ``QApplication.screens()`` if available, with a sensible
    fallback.
    """
    try:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is None:
            raise RuntimeError("No QApplication")

        screens = app.screens()
        if not screens:
            raise RuntimeError("No screens detected")

        if multi_monitor:
            # Union of all screen geometries
            left = min(s.geometry().left() for s in screens)
            top = min(s.geometry().top() for s in screens)
            right = max(s.geometry().right() for s in screens)
            bottom = max(s.geometry().bottom() for s in screens)
        else:
            primary = app.primaryScreen()
            if primary is None:
                primary = screens[0]
            geo = primary.geometry()
            left, top = geo.left(), geo.top()
            right, bottom = geo.right(), geo.bottom()

    except Exception:
        # Fallback for headless / testing
        left, top = 0, 0
        right, bottom = 1920, 1080
        logger.debug("Using fallback screen bounds 1920×1080")

    return ScreenBounds(
        left=left + SCREEN_MARGIN_LEFT,
        top=top + SCREEN_MARGIN_TOP,
        right=right - SCREEN_MARGIN_RIGHT,
        bottom=bottom - SCREEN_MARGIN_BOTTOM,
    )


# ─── Velocity History Entry ───────────────────────────────────────────────────

@dataclass
class _VelocitySample:
    position: Vector2
    timestamp: float


# ─── PhysicsEngine ─────────────────────────────────────────────────────────────

class PhysicsEngine:
    """Tick-based physics simulation for a single pet body.

    Typical usage::

        engine = PhysicsEngine(body)
        # game loop
        engine.update(dt)
        # mouse events
        engine.grab(cursor_pos)
        engine.drag(cursor_pos)
        engine.release()
    """

    def __init__(
        self,
        body: PhysicsBody,
        multi_monitor: bool = True,
        pet_id: str = "",
    ) -> None:
        self.body = body
        self.pet_id = pet_id
        self._multi_monitor = multi_monitor
        self._bounds: ScreenBounds = get_screen_bounds(multi_monitor)

        # Grab / throw state
        self._grab_offset: Vector2 = Vector2.zero()
        self._velocity_history: List[_VelocitySample] = []
        self._was_grounded: bool = body.is_grounded

    # ── Main Update ────────────────────────────────────────────────────────

    def update(self, dt: float) -> None:
        """Advance the simulation by *dt* seconds."""
        if dt <= 0.0:
            return

        body = self.body

        if body.is_grabbed:
            # While grabbed the body is fully under cursor control.
            # We still update rotation from lateral angular velocity.
            body.rotation += body.angular_velocity * dt
            body.angular_velocity *= ROTATION_DAMPING
            return

        # 1. Apply gravity (scaled for swimming/flying species)
        body.velocity.y += GRAVITY * body.gravity_scale * dt

        # 2. Apply friction / fluid drag
        if body.is_grounded:
            body.velocity.x *= body.friction
        elif body.air_drag < 1.0:
            body.velocity.x *= body.air_drag
            body.velocity.y *= body.air_drag

        # 3. Integrate velocity
        body.position.x += body.velocity.x * dt
        body.position.y += body.velocity.y * dt

        # 4. Clamp velocity
        body.velocity = body.velocity.clamped(MAX_VELOCITY)

        # 5. Screen boundary collisions
        self._resolve_boundaries()

        # 6. Rotation physics
        self._update_rotation(dt)

    # ── Boundary Resolution ────────────────────────────────────────────────

    def refresh_bounds(self) -> None:
        """Re-query screen geometry (call after resolution / monitor
        changes)."""
        self._bounds = get_screen_bounds(self._multi_monitor)

    def _resolve_boundaries(self) -> None:
        body = self.body
        bounds = self._bounds

        landed = False

        # ── Bottom (ground) ────────────────────────────────────────────────
        ground_y = bounds.bottom - body.height
        if body.position.y >= ground_y:
            body.position.y = ground_y
            if body.velocity.y > 0:
                body.velocity.y = -body.velocity.y * body.bounciness
                # Kill tiny bounces
                if abs(body.velocity.y) < 30.0:
                    body.velocity.y = 0.0
                    landed = True
            body.is_grounded = True
        else:
            body.is_grounded = False

        # ── Top ────────────────────────────────────────────────────────────
        if body.position.y < bounds.top:
            body.position.y = bounds.top
            if body.velocity.y < 0:
                body.velocity.y = -body.velocity.y * body.bounciness

        # ── Left ───────────────────────────────────────────────────────────
        if body.position.x < bounds.left:
            body.position.x = bounds.left
            if body.velocity.x < 0:
                body.velocity.x = -body.velocity.x * body.bounciness
                body.angular_velocity *= -0.5  # spin reversal on wall hit

        # ── Right ──────────────────────────────────────────────────────────
        right_limit = bounds.right - body.width
        if body.position.x > right_limit:
            body.position.x = right_limit
            if body.velocity.x > 0:
                body.velocity.x = -body.velocity.x * body.bounciness
                body.angular_velocity *= -0.5

        # ── Landing event ──────────────────────────────────────────────────
        if landed and not self._was_grounded:
            global_event_bus.emit(PET_LANDED, pet_id=self.pet_id)

        self._was_grounded = body.is_grounded

    # ── Rotation ───────────────────────────────────────────────────────────

    def _update_rotation(self, dt: float) -> None:
        body = self.body

        if body.is_grounded:
            # Quickly snap back to upright on ground
            body.angular_velocity = 0.0
            if abs(body.rotation) > 0.02:
                factor = min(1.0, 14.0 * dt)
                body.rotation += (-body.rotation) * factor
            else:
                body.rotation = 0.0
        else:
            # Airborne: apply spin and gradually level out when spin slows
            body.angular_velocity *= ROTATION_DAMPING
            body.rotation += body.angular_velocity * dt
            if abs(body.angular_velocity) < 2.0:
                level_factor = min(1.0, 4.5 * dt)
                body.rotation += (-body.rotation) * level_factor
                if abs(body.rotation) < 0.02:
                    body.rotation = 0.0

        # Hard-clamp rotation
        max_rot = math.pi * 0.5  # +-90 deg
        if abs(body.angular_velocity) < 4.0:
            body.rotation = max(-max_rot, min(body.rotation, max_rot))

    # ── Grab / Drag / Release ──────────────────────────────────────────────

    def grab(self, cursor_position: Vector2) -> None:
        """Begin grabbing the pet at *cursor_position* (screen coords)."""
        body = self.body
        body.is_grabbed = True
        body.is_grounded = False
        body.velocity = Vector2.zero()
        body.angular_velocity = 0.0

        self._grab_offset = Vector2(
            body.position.x - cursor_position.x,
            body.position.y - cursor_position.y,
        )
        self._velocity_history.clear()
        self._record_position(cursor_position)

        global_event_bus.emit(PET_GRABBED, pet_id=self.pet_id)
        logger.debug("Grabbed at %s", cursor_position)

    def drag(self, cursor_position: Vector2) -> None:
        """Update the pet's position while grabbed."""
        if not self.body.is_grabbed:
            return

        self.body.position.x = cursor_position.x + self._grab_offset.x
        self.body.position.y = cursor_position.y + self._grab_offset.y

        self._record_position(cursor_position)

        # Derive angular velocity from horizontal movement for wobble effect
        if len(self._velocity_history) >= 2:
            prev = self._velocity_history[-2]
            curr = self._velocity_history[-1]
            dt = curr.timestamp - prev.timestamp
            if dt > 0:
                dx = curr.position.x - prev.position.x
                self.body.angular_velocity = dx * 0.005  # subtle wobble

    def release(self) -> None:
        """Release the pet, applying throw velocity."""
        if not self.body.is_grabbed:
            return

        self.body.is_grabbed = False
        throw_vel = self._get_throw_velocity()
        self.body.velocity = throw_vel

        # Apply angular velocity proportional to throw horizontal speed
        self.body.angular_velocity = throw_vel.x * 0.002

        is_throw = throw_vel.length > 50.0
        if is_throw:
            global_event_bus.emit(
                PET_THROWN, pet_id=self.pet_id,
                velocity=throw_vel.to_tuple(),
            )
            logger.debug("Thrown with velocity %s", throw_vel)
        else:
            global_event_bus.emit(PET_RELEASED, pet_id=self.pet_id)
            logger.debug("Released gently")

        self._velocity_history.clear()

    # ── Throw Velocity Calculation ─────────────────────────────────────────

    def _record_position(self, pos: Vector2) -> None:
        now = time.monotonic()
        self._velocity_history.append(_VelocitySample(pos.copy(), now))
        if len(self._velocity_history) > VELOCITY_HISTORY_SIZE:
            self._velocity_history.pop(0)

    def _get_throw_velocity(self) -> Vector2:
        """Calculate throw velocity from recent mouse movement history.

        Uses the displacement between the oldest and newest samples in the
        history buffer, divided by elapsed time, then scaled by
        ``THROW_MULTIPLIER`` for satisfying game-feel.
        """
        if len(self._velocity_history) < 2:
            return Vector2.zero()

        oldest = self._velocity_history[0]
        newest = self._velocity_history[-1]
        dt = newest.timestamp - oldest.timestamp

        if dt < 1e-6:
            return Vector2.zero()

        dx = newest.position.x - oldest.position.x
        dy = newest.position.y - oldest.position.y

        raw = Vector2(dx / dt, dy / dt)
        scaled = raw * THROW_MULTIPLIER

        return scaled.clamped(MAX_VELOCITY)

    # ── Convenience ────────────────────────────────────────────────────────

    def apply_impulse(self, force: Vector2) -> None:
        """Apply an external impulse to the body (e.g. poke, wind)."""
        self.body.apply_impulse(force)

    def set_position(self, x: float, y: float) -> None:
        """Teleport the body to an exact position."""
        self.body.position.x = x
        self.body.position.y = y

    def is_moving(self) -> bool:
        """Return ``True`` if the body has meaningful velocity."""
        return self.body.velocity.length > 5.0

    def __repr__(self) -> str:
        return (
            f"<PhysicsEngine pet_id={self.pet_id!r} "
            f"pos={self.body.position} vel={self.body.velocity} "
            f"grounded={self.body.is_grounded} grabbed={self.body.is_grabbed}>"
        )
