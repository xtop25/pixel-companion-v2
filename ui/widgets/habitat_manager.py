"""
Pixel Companion V2 — Habitat Manager Widget
===========================================
UI page inside MainWindow for managing Aquarium, Room, and Garden zones.
"""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from habitat.habitat_data import HabitatData


class HabitatCard(QFrame):
    """Card representing one habitat zone with controls."""

    toggle_visibility = Signal(str, bool)
    change_bg = Signal(str, str)
    add_item = Signal(str)
    opacity_changed = Signal(str, float)

    def __init__(self, habitat: HabitatData, parent=None) -> None:
        super().__init__(parent)
        self.habitat = habitat
        self.setProperty("card", True)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        top = QHBoxLayout()
        icon = {"AQUARIUM": "🐠", "ROOM": "🛋️", "GARDEN": "🌻"}.get(
            habitat.habitat_type.upper(), "🌿"
        )
        title = QLabel(f"{icon}  {habitat.name}  ({habitat.habitat_type.capitalize()})")
        title.setStyleSheet("font-weight: bold; font-size: 15px; background: transparent;")
        top.addWidget(title)
        top.addStretch()

        self.toggle_btn = QPushButton("Hide Zone" if habitat.is_visible else "Show Zone")
        self.toggle_btn.setProperty("secondary", not habitat.is_visible)
        self.toggle_btn.clicked.connect(self._on_toggle)
        top.addWidget(self.toggle_btn)
        layout.addLayout(top)

        controls = QHBoxLayout()
        bg_btn = QPushButton("🎨 Background")
        bg_btn.setProperty("secondary", True)
        bg_btn.clicked.connect(self._on_bg)
        controls.addWidget(bg_btn)

        add_btn = QPushButton("➕ Add Decor")
        add_btn.setProperty("secondary", True)
        add_btn.clicked.connect(lambda: self.add_item.emit(self.habitat.id))
        controls.addWidget(add_btn)

        controls.addWidget(QLabel("Opacity:"))
        op_slider = QSlider(Qt.Horizontal)
        op_slider.setRange(35, 100)
        op_slider.setValue(int(habitat.opacity * 100))
        op_slider.setFixedWidth(110)
        op_slider.valueChanged.connect(
            lambda v: self.opacity_changed.emit(self.habitat.id, v / 100.0)
        )
        controls.addWidget(op_slider)
        controls.addStretch()
        layout.addLayout(controls)

    def _on_toggle(self) -> None:
        new_vis = not self.habitat.is_visible
        self.habitat.is_visible = new_vis
        self.toggle_btn.setText("Hide Zone" if new_vis else "Show Zone")
        self.toggle_visibility.emit(self.habitat.id, new_vis)

    def _on_bg(self) -> None:
        c = QColorDialog.getColor(QColor(self.habitat.background_color), self, "Zone Color")
        if c.isValid():
            self.habitat.background_color = c.name()
            self.change_bg.emit(self.habitat.id, c.name())


class HabitatManagerWidget(QWidget):
    """Manages all habitat zones."""

    toggle_zone = Signal(str, bool)
    zone_bg_changed = Signal(str, str)
    zone_add_decor = Signal(str)
    zone_opacity_changed = Signal(str, float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(20, 20, 20, 20)
        self._layout.setSpacing(12)

        header = QLabel("🌿 Habitat Zones")
        header.setProperty("heading", True)
        self._layout.addWidget(header)

        sub = QLabel(
            "Toggle desktop zones (Aquarium, Room, Garden). "
            "Drag zones to move, drag bottom-right corner to resize, right-click a zone to decorate."
        )
        sub.setProperty("subheading", True)
        sub.setWordWrap(True)
        self._layout.addWidget(sub)

        self._cards_container = QVBoxLayout()
        self._cards_container.setSpacing(10)
        self._layout.addLayout(self._cards_container)
        self._layout.addStretch()

    def populate(self, habitats: Dict[str, HabitatData]) -> None:
        while self._cards_container.count():
            item = self._cards_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for hid, hdata in habitats.items():
            card = HabitatCard(hdata)
            card.toggle_visibility.connect(self.toggle_zone.emit)
            card.change_bg.connect(self.zone_bg_changed.emit)
            card.add_item.connect(self.zone_add_decor.emit)
            card.opacity_changed.connect(self.zone_opacity_changed.emit)
            self._cards_container.addWidget(card)
