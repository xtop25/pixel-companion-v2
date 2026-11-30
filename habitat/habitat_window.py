"""
Pixel Companion V2 — Interactive Habitat Window
===============================================
Frameless translucent window representing an Aquarium, Room, or Garden zone.
Supports dragging, edge/corner resizing, adding/removing decorations,
changing background color, and hosting pets inside the zone.
"""

from __future__ import annotations

import random
import uuid
from typing import Optional

from PySide6.QtCore import Qt, QPoint, QRect, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QColorDialog, QMenu, QWidget

from habitat.habitat_data import DecorationItem, HabitatData
from habitat.habitat_renderer import HabitatRenderer


class HabitatWindow(QWidget):
    """Desktop habitat zone window (Aquarium / Room / Garden)."""

    habitat_changed = Signal(object)   # emits HabitatData
    habitat_closed = Signal(str)       # emits habitat id

    RESIZE_MARGIN = 12
    MIN_W = 240
    MIN_H = 180

    def __init__(self, habitat_data: HabitatData, parent=None) -> None:
        super().__init__(parent)
        self.habitat: HabitatData = habitat_data
        self._frame: int = 0
        self._drag_pos: Optional[QPoint] = None
        self._resizing: bool = False
        self._resize_origin: Optional[QPoint] = None
        self._orig_size: tuple[int, int] = (int(habitat_data.width), int(habitat_data.height))

        self.setWindowTitle(f"Habitat — {habitat_data.name}")
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self.setGeometry(
            int(habitat_data.x),
            int(habitat_data.y),
            int(habitat_data.width),
            int(habitat_data.height),
        )
        self.setWindowOpacity(max(0.3, min(1.0, habitat_data.opacity)))

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(100)  # 10 FPS — lightweight background animation

    def _tick(self) -> None:
        self._frame += 1
        self.update()

    def set_habitat_data(self, data: HabitatData) -> None:
        self.habitat = data
        self.setGeometry(int(data.x), int(data.y), int(data.width), int(data.height))
        self.setWindowOpacity(max(0.3, min(1.0, data.opacity)))
        self.update()

    def get_inner_bounds(self) -> QRect:
        """Return screen-space bounds where a pet inside this habitat can move."""
        g = self.geometry()
        return QRect(g.x() + 8, g.y() + 12, g.width() - 16, g.height() - 24)

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        HabitatRenderer.render(p, self.habitat, self._frame)

        # Subtle resize grip in bottom-right corner
        w, h = self.width(), self.height()
        p.fillRect(w - 10, h - 4, 6, 2, QColor(255, 255, 255, 140))
        p.fillRect(w - 4, h - 10, 2, 6, QColor(255, 255, 255, 140))
        p.end()

    # ------------------------------------------------------------------
    # Mouse interaction (move, resize, context menu)
    # ------------------------------------------------------------------

    def _in_resize_corner(self, pos: QPoint) -> bool:
        return (
            pos.x() >= self.width() - self.RESIZE_MARGIN
            and pos.y() >= self.height() - self.RESIZE_MARGIN
        )

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            local = event.position().toPoint()
            if self._in_resize_corner(local):
                self._resizing = True
                self._resize_origin = event.globalPosition().toPoint()
                self._orig_size = (self.width(), self.height())
            else:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event) -> None:
        local = event.position().toPoint()
        if not self._resizing and not self._drag_pos:
            self.setCursor(
                Qt.SizeFDiagCursor if self._in_resize_corner(local) else Qt.OpenHandCursor
            )

        if self._resizing and self._resize_origin is not None:
            delta = event.globalPosition().toPoint() - self._resize_origin
            nw = max(self.MIN_W, self._orig_size[0] + delta.x())
            nh = max(self.MIN_H, self._orig_size[1] + delta.y())
            self.resize(nw, nh)
            self.habitat.width = float(nw)
            self.habitat.height = float(nh)
            self.update()
        elif self._drag_pos is not None:
            new_tl = event.globalPosition().toPoint() - self._drag_pos
            self.move(new_tl)
            self.habitat.x = float(new_tl.x())
            self.habitat.y = float(new_tl.y())

    def mouseReleaseEvent(self, event) -> None:
        if self._resizing or self._drag_pos is not None:
            self._resizing = False
            self._drag_pos = None
            self.habitat_changed.emit(self.habitat)

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        title = menu.addAction(f"🌿 {self.habitat.name}")
        title.setEnabled(False)
        menu.addSeparator()

        add_menu = menu.addMenu("➕ Add item")
        items_by_type = {
            "AQUARIUM": [("Seaweed", "plant", "#2d8a4e"), ("Rock", "rock", "#7a7a7a"), ("Coral", "coral", "#e06050"), ("Bubbler", "bubble_source", "#aaddff")],
            "ROOM": [("Toy Ball", "toy", "#ee4444"), ("Pet Bed", "pet_bed", "#aa6688"), ("Food Bowl", "food_bowl", "#c0c0c0")],
            "GARDEN": [("Flower", "flower", "#ee5588"), ("Bush", "bush", "#3a7a2a"), ("Cloud", "cloud", "#f0f0f0")],
        }
        options = items_by_type.get(self.habitat.habitat_type.upper(), items_by_type["ROOM"])
        action_map = {}
        for label, item_type, color in options:
            act = add_menu.addAction(label)
            action_map[act] = (item_type, color)

        remove_last = menu.addAction("🗑 Remove last item")
        bg_action = menu.addAction("🎨 Change background color")
        menu.addSeparator()
        hide_action = menu.addAction("👁 Hide zone")

        chosen = menu.exec(global_pos)
        if chosen in action_map:
            itype, col = action_map[chosen]
            self.add_decoration(itype, col)
        elif chosen == remove_last and self.habitat.decorations:
            self.habitat.decorations.pop()
            self.habitat_changed.emit(self.habitat)
            self.update()
        elif chosen == bg_action:
            c = QColorDialog.getColor(QColor(self.habitat.background_color), self, "Zone Background")
            if c.isValid():
                self.habitat.background_color = c.name()
                self.habitat_changed.emit(self.habitat)
                self.update()
        elif chosen == hide_action:
            self.habitat.is_visible = False
            self.hide()
            self.habitat_closed.emit(self.habitat.id)

    def add_decoration(self, item_type: str, color: str = "#4a7a4a") -> None:
        w = max(80, int(self.habitat.width))
        h = max(80, int(self.habitat.height))
        rx = float(random.randint(24, max(30, w - 60)))
        ry = float(random.randint(int(h * 0.55), max(int(h * 0.6), h - 50)))
        if item_type == "cloud":
            ry = float(random.randint(15, 60))
        item = DecorationItem(
            id=f"dec_{uuid.uuid4().hex[:6]}",
            item_type=item_type,
            x=rx,
            y=ry,
            width=28.0 if item_type not in ("pet_bed",) else 64.0,
            height=28.0 if item_type not in ("plant",) else 55.0,
            color=color,
            layer=1,
        )
        self.habitat.decorations.append(item)
        self.habitat_changed.emit(self.habitat)
        self.update()

    def show_zone(self) -> None:
        self.habitat.is_visible = True
        self.show()
        self._timer.start(100)

    def hide_zone(self) -> None:
        self.habitat.is_visible = False
        self._timer.stop()
        self.hide()
