"""
Pixel Companion V2 — Interactive Desktop Toys & Treats
=======================================================
Spawns pixel-art interactive toys (ball, yarn) or treats (cookie, fish_snack)
directly on the Windows desktop. Pets chase, bat, or eat them!
"""

from __future__ import annotations

import math
import time
from typing import Callable, Optional

from PySide6.QtCore import Qt, QPointF, QRect, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QPainter
from PySide6.QtWidgets import QWidget

from physics.engine import PhysicsBody, PhysicsEngine, Vector2


class DesktopToyWindow(QWidget):
    """A small translucent physics object on the desktop."""

    consumed = Signal(object)  # self

    def __init__(
        self,
        kind: str = "ball",
        x: float = 400.0,
        y: float = 150.0,
        vx: float = 220.0,
        vy: float = -180.0,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.kind = kind  # "ball", "yarn", "treat"
        self.size_px = 40
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.resize(self.size_px, self.size_px)

        self.body = PhysicsBody(
            position=Vector2(x, y),
            velocity=Vector2(vx, vy),
            bounciness=0.82 if kind != "treat" else 0.45,
            friction=0.985,
            width=self.size_px,
            height=self.size_px,
        )
        self.engine = PhysicsEngine(self.body, multi_monitor=True, pet_id=f"toy_{kind}")
        self._grabbed = False
        self._grab_offset = QPointF()
        self._last_pos = QPointF()
        self._last_t = time.perf_counter()
        self._lifetime = 25.0 if kind != "treat" else 30.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    @property
    def center(self) -> tuple[float, float]:
        return (self.body.x + self.size_px / 2.0, self.body.y + self.size_px / 2.0)

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(now - self._last_t, 0.05)
        self._last_t = now
        self._lifetime -= dt
        if self._lifetime <= 0:
            self.close_toy()
            return

        if not self._grabbed:
            self.engine.update(dt)
            self.move(int(self.body.x), int(self.body.y))
        self.update()

    def kick(self, vx: float, vy: float) -> None:
        self.body.velocity_x = vx
        self.body.velocity_y = vy
        self.body.is_grounded = False
        self._lifetime = max(self._lifetime, 12.0)

    def close_toy(self) -> None:
        self._timer.stop()
        self.hide()
        self.consumed.emit(self)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        u = 3  # 12x12 pixel grid scaled 3x -> 36x36 centered
        ox, oy = 2, 2

        def r(gx, gy, gw, gh, col):
            p.fillRect(QRect(ox + gx * u, oy + gy * u, gw * u, gh * u), QColor(col))

        if self.kind == "ball":
            r(3, 1, 6, 10, "#241E28")
            r(1, 3, 10, 6, "#241E28")
            r(2, 2, 8, 8, "#EE4B5A")
            r(3, 3, 4, 4, "#FF8A96")
            r(4, 2, 4, 8, "#FFF4E0")
            r(3, 3, 2, 2, "#FFFFFF")
        elif self.kind == "yarn":
            r(2, 2, 8, 8, "#4A90E2")
            r(3, 1, 6, 10, "#4A90E2")
            r(3, 3, 6, 2, "#7BB8FF")
            r(2, 6, 8, 1, "#2B62A8")
            r(9, 9, 3, 1, "#7BB8FF")
        else:  # treat / cookie
            r(2, 3, 8, 6, "#C88238")
            r(3, 2, 6, 8, "#D9984A")
            r(4, 4, 2, 2, "#5C3418")
            r(7, 5, 2, 2, "#5C3418")
            r(5, 7, 1, 1, "#5C3418")

        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._grabbed = True
            self.body.is_grabbed = True
            self._grab_offset = event.globalPosition() - QPointF(self.pos())
            self._last_pos = event.globalPosition()
        elif event.button() == Qt.RightButton:
            self.close_toy()

    def mouseMoveEvent(self, event) -> None:
        if self._grabbed:
            gp = event.globalPosition()
            new_tl = gp - self._grab_offset
            self.move(int(new_tl.x()), int(new_tl.y()))
            self.body.x = new_tl.x()
            self.body.y = new_tl.y()
            self.body.velocity_x = (gp.x() - self._last_pos.x()) * 45.0
            self.body.velocity_y = (gp.y() - self._last_pos.y()) * 45.0
            self._last_pos = gp

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._grabbed = False
            self.body.is_grabbed = False


class LaserDotWindow(QWidget):
    """Click-through glowing red laser dot that follows the cursor."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.resize(24, 24)
        self._pulse = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self._tick()
        self.show()
        self._timer.start(16)

    def stop(self) -> None:
        self._timer.stop()
        self.hide()

    def _tick(self) -> None:
        pos = QCursor.pos()
        self.move(pos.x() - 12, pos.y() - 12)
        self._pulse = (self._pulse + 0.25) % (math.pi * 2)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        glow_alpha = int(100 + 55 * math.sin(self._pulse))
        p.fillRect(QRect(4, 4, 16, 16), QColor(255, 40, 60, glow_alpha // 2))
        p.fillRect(QRect(7, 7, 10, 10), QColor(255, 50, 70, 210))
        p.fillRect(QRect(9, 9, 6, 6), QColor(255, 190, 200, 255))
        p.end()
