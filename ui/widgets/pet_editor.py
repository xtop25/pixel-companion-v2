"""
Pixel Companion V2 — Visual Pet Editor Widget
=============================================
Live-preview editor for pet name, species, colors, size,
accessories, personality, speed, and animation frequency.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from animation.engine import AnimationEngine
from customization.accessories import ACCESSORIES
from customization.color_palette import ColorPalette
from pet.pet_data import PetData


class LivePreviewCanvas(QFrame):
    """Animated live preview of the edited pet."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("card", True)
        self.setFixedSize(200, 200)
        self._engine: Optional[AnimationEngine] = None
        self._preview_state = "idle"
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def set_pet(self, pet_data: PetData) -> None:
        self._engine = AnimationEngine(pet_type=pet_data.pet_type, appearance=pet_data.appearance)
        self._engine.set_state(self._preview_state, False)
        self.update()

    def set_preview_state(self, state: str) -> None:
        self._preview_state = state
        if self._engine:
            self._engine.set_state(state, False)

    def _tick(self) -> None:
        if self._engine:
            self._engine.update(0.05)
            self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self._engine:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        pm = self._engine.get_current_frame()
        if pm:
            # Fit inside 160x160 centered
            target = min(160, max(64, pm.width()))
            x = (self.width() - target) // 2
            y = (self.height() - target) // 2
            if pm.width() != target:
                scaled = pm.scaled(target, target, Qt.KeepAspectRatio, Qt.FastTransformation)
                p.drawPixmap(x, y, scaled)
                self._engine._render_accessories(p, x, y, target)
            else:
                self._engine.render(p, x, y)
        p.end()


class PetEditorWidget(QWidget):
    """Full visual pet customisation editor with instant live updates."""

    pet_updated = Signal(object)  # emits PetData on every change

    PET_TYPES = ["CAT", "FISH", "BUNNY", "DOG", "SLIME", "BIRD", "FROG", "PENGUIN", "DRAGON"]
    PERSONALITIES = ["PLAYFUL", "LAZY", "CURIOUS", "SHY", "ENERGETIC"]
    PREVIEW_ANIMS = ["idle", "walk", "run", "happy", "sleep", "curious", "eating", "dizzy"]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._pet: Optional[PetData] = None
        self._blocking = False
        self._build_ui()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(20)

        # ---- Left column: Live preview + animation tester ----
        left = QVBoxLayout()
        left.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        self.preview = LivePreviewCanvas()
        left.addWidget(self.preview, 0, Qt.AlignCenter)

        anim_row = QHBoxLayout()
        anim_row.addWidget(QLabel("Preview:"))
        self.anim_combo = QComboBox()
        self.anim_combo.addItems(self.PREVIEW_ANIMS)
        self.anim_combo.currentTextChanged.connect(self.preview.set_preview_state)
        anim_row.addWidget(self.anim_combo)
        left.addLayout(anim_row)
        left.addStretch()
        root.addLayout(left)

        # ---- Right column: Scrollable settings ----
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        form_host = QWidget()
        form_layout = QVBoxLayout(form_host)
        form_layout.setSpacing(14)

        # 1. Identity group
        id_group = QGroupBox("Identity & Species")
        id_form = QFormLayout(id_group)
        self.name_edit = QLineEdit()
        self.name_edit.textChanged.connect(self._on_change)
        id_form.addRow("Name:", self.name_edit)

        self.type_combo = QComboBox()
        self.type_combo.addItems([t.capitalize() for t in self.PET_TYPES])
        self.type_combo.currentIndexChanged.connect(self._on_species_changed)
        id_form.addRow("Species:", self.type_combo)

        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(64, 256)
        self.size_slider.valueChanged.connect(self._on_change)
        self.size_val = QLabel("128 px")
        sz_row = QHBoxLayout()
        sz_row.addWidget(self.size_slider)
        sz_row.addWidget(self.size_val)
        id_form.addRow("Size:", sz_row)
        form_layout.addWidget(id_group)

        # 2. Colors group
        col_group = QGroupBox("Colors & Palette")
        col_layout = QVBoxLayout(col_group)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Preset:"))
        self.palette_combo = QComboBox()
        self.palette_combo.currentTextChanged.connect(self._on_palette_preset)
        preset_row.addWidget(self.palette_combo, 1)
        col_layout.addLayout(preset_row)

        btn_grid = QGridLayout()
        self._color_btns = {}
        for idx, (attr, label) in enumerate([
            ("primary_color", "Primary"),
            ("secondary_color", "Secondary"),
            ("accent_color", "Accent"),
            ("eye_color", "Eyes"),
        ]):
            btn = QPushButton(label)
            btn.setProperty("secondary", True)
            btn.clicked.connect(lambda checked=False, a=attr: self._pick_color(a))
            btn_grid.addWidget(btn, idx // 2, idx % 2)
            self._color_btns[attr] = btn
        col_layout.addLayout(btn_grid)
        form_layout.addWidget(col_group)

        # 3. Personality & Behavior group
        beh_group = QGroupBox("Personality & Behavior")
        beh_form = QFormLayout(beh_group)
        self.pers_combo = QComboBox()
        self.pers_combo.addItems([p.capitalize() for p in self.PERSONALITIES])
        self.pers_combo.currentIndexChanged.connect(self._on_change)
        beh_form.addRow("Character:", self.pers_combo)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(25, 160)
        self.speed_slider.valueChanged.connect(self._on_change)
        beh_form.addRow("Walk Speed:", self.speed_slider)

        self.curiosity_slider = QSlider(Qt.Horizontal)
        self.curiosity_slider.setRange(0, 100)
        self.curiosity_slider.valueChanged.connect(self._on_change)
        beh_form.addRow("Curiosity:", self.curiosity_slider)

        self.play_slider = QSlider(Qt.Horizontal)
        self.play_slider.setRange(0, 100)
        self.play_slider.valueChanged.connect(self._on_change)
        beh_form.addRow("Playfulness:", self.play_slider)

        form_layout.addWidget(beh_group)
        form_layout.addStretch()

        scroll.setWidget(form_host)
        root.addWidget(scroll, 1)

    def load_pet(self, pet_data: PetData) -> None:
        self._blocking = True
        self._pet = pet_data

        self.name_edit.setText(pet_data.name)
        ptype = pet_data.pet_type.upper()
        if ptype in self.PET_TYPES:
            self.type_combo.setCurrentIndex(self.PET_TYPES.index(ptype))

        self.size_slider.setValue(int(pet_data.appearance.size))
        self.size_val.setText(f"{pet_data.appearance.size} px")

        self._refresh_palettes(ptype)
        self._refresh_color_buttons()

        pers = pet_data.personality.type.upper()
        if pers in self.PERSONALITIES:
            self.pers_combo.setCurrentIndex(self.PERSONALITIES.index(pers))
        self.speed_slider.setValue(int(pet_data.personality.walk_speed))
        self.curiosity_slider.setValue(int(pet_data.personality.curiosity * 100))
        self.play_slider.setValue(int(pet_data.personality.playfulness * 100))

        self.preview.set_pet(pet_data)
        self._blocking = False

    def _refresh_palettes(self, pet_type: str) -> None:
        self.palette_combo.blockSignals(True)
        self.palette_combo.clear()
        palettes = ColorPalette.get_palettes(pet_type)
        self.palette_combo.addItem("Custom")
        self.palette_combo.addItems(list(palettes.keys()))
        self.palette_combo.blockSignals(False)

    def _refresh_color_buttons(self) -> None:
        if not self._pet:
            return
        app = self._pet.appearance
        for attr, btn in self._color_btns.items():
            hex_col = getattr(app, attr, "#e9a15b")
            btn.setStyleSheet(
                f"background-color: {hex_col}; color: #1b1520; border: 1px solid #8070a0;"
            )

    def _on_species_changed(self, idx: int) -> None:
        if self._blocking or not self._pet:
            return
        ptype = self.PET_TYPES[idx]
        self._pet.pet_type = ptype
        pal = ColorPalette.get_default_palette(ptype)
        self._pet.appearance.primary_color = pal.get("primary", "#e9a15b")
        self._pet.appearance.secondary_color = pal.get("secondary", "#c4813e")
        self._pet.appearance.outline_color = pal.get("outline", "#5a4030")
        self._pet.appearance.accent_color = pal.get("accent", "#d9828b")
        self._pet.appearance.eye_color = pal.get("eye", "#302a2a")
        self._refresh_palettes(ptype)
        self._refresh_color_buttons()
        self.preview.set_pet(self._pet)
        self.pet_updated.emit(self._pet)

    def _on_palette_preset(self, preset_name: str) -> None:
        if self._blocking or not self._pet or preset_name == "Custom":
            return
        palettes = ColorPalette.get_palettes(self._pet.pet_type)
        pal = palettes.get(preset_name)
        if not pal:
            return
        self._pet.appearance.primary_color = pal.get("primary", "#e9a15b")
        self._pet.appearance.secondary_color = pal.get("secondary", "#c4813e")
        self._pet.appearance.outline_color = pal.get("outline", "#5a4030")
        self._pet.appearance.accent_color = pal.get("accent", "#d9828b")
        self._pet.appearance.eye_color = pal.get("eye", "#302a2a")
        self._refresh_color_buttons()
        self.preview.set_pet(self._pet)
        self.pet_updated.emit(self._pet)

    def _pick_color(self, attr: str) -> None:
        if not self._pet:
            return
        current = QColor(getattr(self._pet.appearance, attr, "#e9a15b"))
        chosen = QColorDialog.getColor(current, self, "Choose Color")
        if chosen.isValid():
            setattr(self._pet.appearance, attr, chosen.name())
            self._refresh_color_buttons()
            self.preview.set_pet(self._pet)
            self.pet_updated.emit(self._pet)

    def _on_change(self) -> None:
        if self._blocking or not self._pet:
            return
        self._pet.name = self.name_edit.text().strip() or "Mochi"
        self._pet.appearance.size = self.size_slider.value()
        self.size_val.setText(f"{self._pet.appearance.size} px")
        self._pet.appearance.accessories = []
        self._pet.personality.type = self.PERSONALITIES[self.pers_combo.currentIndex()]
        self._pet.personality.walk_speed = float(self.speed_slider.value())
        self._pet.personality.run_speed = float(self.speed_slider.value() * 2.2)
        self._pet.personality.curiosity = self.curiosity_slider.value() / 100.0
        self._pet.personality.playfulness = self.play_slider.value() / 100.0

        self.preview.set_pet(self._pet)
        self.pet_updated.emit(self._pet)
