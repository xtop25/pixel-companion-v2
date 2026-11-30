"""
mouse_handler.py — Mouse interaction handler for Pixel Companion V2.

Handles grabbing, dragging, throwing, and hovering interactions between
the user's mouse and desktop pets.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import QPointF, Qt

if TYPE_CHECKING:
    from pet.pet_entity import PetEntity

# ---------------------------------------------------------------------------
# Tuning constants
# ---------------------------------------------------------------------------
THROW_MULTIPLIER: float = 2.5
MAX_VELOCITY: float = 2500.0
MOUSE_HISTORY_SIZE: int = 10
GRAB_RADIUS: float = 8.0  # extra px around sprite bounds for easier grabbing
ROTATION_SENSITIVITY: float = 0.15  # degrees per scroll-delta unit


class MouseHandler:
    """Handles all mouse interactions with pets on the desktop.

    The handler tracks a single pet at a time (the one being grabbed).
    It records recent mouse positions so that a convincing throw velocity
    can be computed when the user releases the pet.
    """

    def __init__(self) -> None:
        self.tracked_pet: Optional["PetEntity"] = None
        self.is_dragging: bool = False
        self.drag_start_pos: QPointF = QPointF(0.0, 0.0)
        # (position, timestamp) ring buffer – most-recent last
        self.mouse_history: list[tuple[QPointF, float]] = []
        self.scroll_rotation: float = 0.0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def on_mouse_press(
        self,
        pos: QPointF,
        button: Qt.MouseButton,
        pets: list["PetEntity"],
    ) -> Optional["PetEntity"]:
        """Handle a mouse press event.

        Returns the grabbed pet if a left-click hit one, else ``None``.
        Pets later in the list are considered "on top" and checked first.
        """
        if button != Qt.MouseButton.LeftButton:
            return None

        # Iterate in reverse so topmost pet wins
        for pet in reversed(pets):
            if self._hit_test(pos, pet):
                self.tracked_pet = pet
                self.is_dragging = True
                self.drag_start_pos = QPointF(pos)
                self.scroll_rotation = 0.0
                self.mouse_history.clear()
                self._record_position(pos)

                # Notify the pet that it was grabbed
                if hasattr(pet, "on_grabbed"):
                    pet.on_grabbed()

                return pet

        return None

    def on_mouse_move(self, pos: QPointF, buttons: Qt.MouseButtons) -> None:
        """Handle mouse move while (optionally) dragging a pet."""
        if not self.is_dragging or self.tracked_pet is None:
            return

        if not (buttons & Qt.MouseButton.LeftButton):
            # Button was released without us catching it – clean up
            self._finish_drag(pos)
            return

        self._record_position(pos)

        # Move the pet to follow cursor (centred on pet sprite)
        pet = self.tracked_pet
        half_w = getattr(pet, "width", 32) / 2.0
        half_h = getattr(pet, "height", 32) / 2.0
        pet.x = pos.x() - half_w
        pet.y = pos.y() - half_h

        # Lateral speed → rotation tilt
        if len(self.mouse_history) >= 2:
            prev_pos, prev_t = self.mouse_history[-2]
            dt = time.monotonic() - prev_t
            if dt > 0:
                lateral_speed = (pos.x() - prev_pos.x()) / dt
                # Smooth tilt proportional to lateral speed (clamped)
                target_rotation = max(-35.0, min(35.0, lateral_speed * 0.03))
                if hasattr(pet, "rotation"):
                    pet.rotation = pet.rotation * 0.6 + target_rotation * 0.4

    def on_mouse_release(self, pos: QPointF, button: Qt.MouseButton) -> None:
        """Handle mouse button release – throw the pet if dragging."""
        if button != Qt.MouseButton.LeftButton:
            return
        if not self.is_dragging:
            return
        self._finish_drag(pos)

    def on_wheel(self, delta: int) -> None:
        """Handle mouse-wheel scroll while holding a pet.

        Positive *delta* typically means scroll-up → rotate clockwise.
        """
        if not self.is_dragging or self.tracked_pet is None:
            return

        rotation_amount = delta * ROTATION_SENSITIVITY
        self.scroll_rotation += rotation_amount

        pet = self.tracked_pet
        if hasattr(pet, "rotation"):
            pet.rotation = self.scroll_rotation

    def get_throw_velocity(self) -> tuple[float, float]:
        """Compute throw velocity from recent mouse history.

        More-recent samples are weighted more heavily so short flicks
        feel snappy while long drags don't whip wildly.
        """
        if len(self.mouse_history) < 2:
            return (0.0, 0.0)

        vx_sum = 0.0
        vy_sum = 0.0
        weight_sum = 0.0
        n = len(self.mouse_history)

        for i in range(1, n):
            p1, t1 = self.mouse_history[i - 1]
            p2, t2 = self.mouse_history[i]
            dt = t2 - t1
            if dt <= 0:
                continue

            # Weight rises linearly – latest sample has highest weight
            weight = (i / n) ** 2
            vx_sum += weight * (p2.x() - p1.x()) / dt
            vy_sum += weight * (p2.y() - p1.y()) / dt
            weight_sum += weight

        if weight_sum == 0:
            return (0.0, 0.0)

        vx = (vx_sum / weight_sum) * THROW_MULTIPLIER
        vy = (vy_sum / weight_sum) * THROW_MULTIPLIER

        # Clamp magnitude
        speed = (vx * vx + vy * vy) ** 0.5
        if speed > MAX_VELOCITY:
            scale = MAX_VELOCITY / speed
            vx *= scale
            vy *= scale

        return (vx, vy)

    def is_hovering_pet(
        self, pos: QPointF, pets: list["PetEntity"]
    ) -> Optional["PetEntity"]:
        """Return the topmost pet under *pos*, or ``None``."""
        for pet in reversed(pets):
            if self._hit_test(pos, pet):
                return pet
        return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _hit_test(self, pos: QPointF, pet: "PetEntity") -> bool:
        """Return True if *pos* is inside *pet*'s padded bounding box."""
        px = getattr(pet, "x", 0.0)
        py = getattr(pet, "y", 0.0)
        pw = getattr(pet, "width", 32)
        ph = getattr(pet, "height", 32)

        return (
            (px - GRAB_RADIUS) <= pos.x() <= (px + pw + GRAB_RADIUS)
            and (py - GRAB_RADIUS) <= pos.y() <= (py + ph + GRAB_RADIUS)
        )

    def _record_position(self, pos: QPointF) -> None:
        """Add a (position, timestamp) entry to the history ring buffer."""
        self.mouse_history.append((QPointF(pos), time.monotonic()))
        if len(self.mouse_history) > MOUSE_HISTORY_SIZE:
            self.mouse_history.pop(0)

    def _finish_drag(self, pos: QPointF) -> None:
        """End the current drag, apply throw velocity, clean up state."""
        self._record_position(pos)

        pet = self.tracked_pet
        if pet is not None:
            vx, vy = self.get_throw_velocity()

            # Apply velocity to pet physics
            if hasattr(pet, "velocity_x"):
                pet.velocity_x = vx
            if hasattr(pet, "velocity_y"):
                pet.velocity_y = vy

            # Carry over scroll rotation as angular velocity
            if hasattr(pet, "angular_velocity"):
                pet.angular_velocity = self.scroll_rotation * 2.0

            # Notify the pet it was released / thrown
            if hasattr(pet, "on_released"):
                pet.on_released()

        self.tracked_pet = None
        self.is_dragging = False
        self.mouse_history.clear()
        self.scroll_rotation = 0.0
