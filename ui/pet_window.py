"""
Pixel Companion V2 — Desktop Pet Window.

This is the transparent overlay window that renders the pet on the desktop.
It handles painting, mouse events, and forwards them to the interaction layer.
"""

import math
import time
from typing import Optional

from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QRect, QRectF, Signal
from PySide6.QtGui import QPainter, QCursor, QScreen
from PySide6.QtWidgets import QWidget, QMenu, QApplication

from ui.theme import get_pet_window_stylesheet


class PetDesktopWindow(QWidget):
    """Transparent overlay window where a single pet lives on the desktop."""

    pet_right_clicked = Signal(QPoint)   # global position
    pet_double_clicked = Signal()
    request_settings = Signal()
    request_hide = Signal()
    request_quit = Signal()
    request_spawn_toy = Signal(str)      # "ball", "yarn", "treat"
    request_laser_toggle = Signal()
    request_party = Signal()

    def __init__(self, pet_entity, mouse_handler, parent=None):
        super().__init__(parent)
        self.pet = pet_entity
        self.mouse_handler = mouse_handler

        # Window setup — frameless, transparent, always-on-top
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setStyleSheet(get_pet_window_stylesheet())

        # Size — slightly larger than pet so effects & speech bubbles have room
        pet_size = self.pet.data.appearance.size
        margin = 52
        self.widget_size = pet_size + margin * 2
        self.resize(self.widget_size, self.widget_size)
        self.pet_margin = margin

        # Position from pet data
        self.move(
            int(self.pet.data.position_x - margin),
            int(self.pet.data.position_y - margin),
        )

        # Rendering timer
        self._target_fps = 30
        self._frame_timer = QTimer(self)
        self._frame_timer.timeout.connect(self._tick)
        self._last_time = time.perf_counter()
        self._frame_timer.start(1000 // self._target_fps)

        # Interaction state
        self._is_grabbed = False
        self._grab_offset = QPointF()
        self._cursor_global = QPointF()

        # Idle optimisation & anti-flicker tracking
        self._idle_ticks = 0
        self._idle_threshold = 60  # frames of inactivity before slowing down
        self._last_visual_key = None

    # ------------------------------------------------------------------
    # Game loop
    # ------------------------------------------------------------------
    def _tick(self):
        now = time.perf_counter()
        dt = min(now - self._last_time, 0.1)   # cap at 100ms
        self._last_time = now

        cursor_pos = QCursor.pos()
        self._cursor_global = QPointF(cursor_pos)

        # Update pet entity (behavior → physics → animation)
        self.pet.update(
            dt,
            (cursor_pos.x(), cursor_pos.y()),
        )

        # Sync widget position to physics body ONLY when coordinates actually change
        # (avoids Windows WM_WINDOWPOSCHANGED / cursor flicker on static pets)
        body = self.pet.physics_body
        margin = self.pet_margin
        wx = int(body.position.x - margin)
        wy = int(body.position.y - margin)
        if wx != self.x() or wy != self.y():
            self.move(wx, wy)

        # Adaptive FPS
        if self.pet.is_idle():
            self._idle_ticks += 1
            if self._idle_ticks > self._idle_threshold and self._target_fps > 12:
                self._set_fps(12)
        else:
            self._idle_ticks = 0
            if self._target_fps < 30:
                self._set_fps(30)

        anim = self.pet.animation_engine
        has_particles = bool(self.pet.effects_manager.particles)
        vkey = (anim.current_state, anim.current_frame, anim.is_flipped, round(body.rotation, 2))
        if has_particles or vkey != self._last_visual_key:
            self._last_visual_key = vkey
            self.update()

    def _set_fps(self, fps: int):
        self._target_fps = fps
        self._frame_timer.setInterval(1000 // fps)

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)  # pixel art!

        margin = self.pet_margin
        pet_size = self.pet.data.appearance.size

        # Shadow
        shadow_w = int(pet_size * 0.6)
        shadow_h = max(4, int(pet_size * 0.08))
        sx = margin + (pet_size - shadow_w) // 2
        sy = margin + pet_size - shadow_h // 2
        from PySide6.QtGui import QColor, QBrush
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(0, 0, 0, 30)))
        p.drawEllipse(sx, sy, shadow_w, shadow_h)

        # Render pet sprite + effects
        self.pet.render(p, margin, margin)

        p.end()

    # ------------------------------------------------------------------
    # Mouse events
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            gp = event.globalPosition()
            self._is_grabbed = True
            self._grab_offset = gp - QPointF(self.pos())
            self.pet.grab((gp.x(), gp.y()))
            self.mouse_handler.on_mouse_press(gp, Qt.LeftButton, [self.pet])
            self._set_fps(60)  # high fps while grabbed
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self._is_grabbed and (event.buttons() & Qt.LeftButton):
            gp = event.globalPosition()
            self.mouse_handler.on_mouse_move(gp, event.buttons())
            self.pet.drag((gp.x(), gp.y()))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._is_grabbed:
            gp = event.globalPosition()
            self._is_grabbed = False
            self.mouse_handler._record_position(gp)
            vx, vy = self.mouse_handler.get_throw_velocity()
            self.mouse_handler.on_mouse_release(gp, event.button())
            self.pet.release((vx, vy))

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.pet.pet()  # petting interaction
            self.pet_double_clicked.emit()

    def wheelEvent(self, event):
        if self._is_grabbed:
            delta = event.angleDelta().y()
            self.mouse_handler.on_wheel(delta)
            # Rotate pet smoothly while held (clamped to +-pi)
            step = math.radians(delta * 0.12)
            new_rot = self.pet.physics_body.rotation + step
            self.pet.physics_body.rotation = max(-math.pi, min(math.pi, new_rot))
            self.pet.physics_body.angular_velocity = step * 8.0

    def sync_size_from_pet(self):
        """Resize overlay window when pet size changes in editor."""
        pet_size = self.pet.data.appearance.size
        self.widget_size = pet_size + self.pet_margin * 2
        self.resize(self.widget_size, self.widget_size)
        self.update()

    # ------------------------------------------------------------------
    # Context menu
    # ------------------------------------------------------------------
    def _show_context_menu(self, pos: QPoint):
        menu = QMenu(self)
        name = self.pet.data.name
        lv = 1 + (self.pet.friendship_xp // 50)
        title = menu.addAction(f"🐾 {name}  (Lv.{lv})")
        title.setEnabled(False)
        menu.addSeparator()

        pet_action = menu.addAction("💛 Pet / Stroke")
        feed_action = menu.addAction("🍕 Feed Snack")
        trick_action = menu.addAction("✨ Do a Trick!")
        sleep_action = menu.addAction("💤 Sleep / Wake Up")
        menu.addSeparator()

        ball_action = menu.addAction("⚽ Toss Ball")
        yarn_action = menu.addAction("🧶 Toss Yarn")
        treat_action = menu.addAction("🍪 Drop Treat")
        laser_action = menu.addAction("🔴 Toggle Laser Pointer")
        party_action = menu.addAction("🎉 Confetti Party!")
        follow_action = menu.addAction("🧲 Follow Cursor")
        follow_action.setCheckable(True)
        follow_action.setChecked(self.pet._follow_cursor)

        menu.addSeparator()
        settings_action = menu.addAction("⚙️ Open Hub / Customize")
        hide_action = menu.addAction("👁 Hide")
        menu.addSeparator()
        quit_action = menu.addAction("❌ Quit")

        chosen = menu.exec(pos)
        if chosen == pet_action:
            self.pet.pet()
        elif chosen == feed_action:
            self.pet.feed()
        elif chosen == trick_action:
            self.pet.do_trick()
        elif chosen == sleep_action:
            self.pet.toggle_sleep()
        elif chosen == ball_action:
            self.request_spawn_toy.emit("ball")
        elif chosen == yarn_action:
            self.request_spawn_toy.emit("yarn")
        elif chosen == treat_action:
            self.request_spawn_toy.emit("treat")
        elif chosen == laser_action:
            self.request_laser_toggle.emit()
        elif chosen == party_action:
            self.request_party.emit()
        elif chosen == follow_action:
            self.pet.toggle_follow_cursor()
        elif chosen == settings_action:
            self.request_settings.emit()
        elif chosen == hide_action:
            self.request_hide.emit()
        elif chosen == quit_action:
            self.request_quit.emit()

    # ------------------------------------------------------------------
    # Visibility helpers
    # ------------------------------------------------------------------
    def show_pet(self):
        self.show()
        self.raise_()
        self._frame_timer.start(1000 // self._target_fps)
        self._last_time = time.perf_counter()

    def hide_pet(self):
        self._frame_timer.stop()
        self.hide()

    def set_quality(self, level: str):
        """Adjust rendering quality: 'low', 'medium', 'high'."""
        fps_map = {"low": 15, "medium": 24, "high": 30}
        base = fps_map.get(level, 24)
        self._target_fps = base
        self._frame_timer.setInterval(1000 // base)
