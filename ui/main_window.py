"""
Pixel Companion V2 — Main application window.

The hub UI that lets the user browse their pets, open the editor,
control their companions, and change settings.  It is styled as a cosy
pixel-game interface.
"""

from PySide6.QtCore import Qt, Signal, QSize, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QIcon
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QScrollArea, QFrame,
    QGridLayout, QTabWidget, QSizePolicy, QSpacerItem,
)

from ui.theme import get_main_stylesheet


class PetCard(QFrame):
    """A clickable card in the pet gallery showing a pet preview."""
    clicked = Signal(str)   # pet_id

    def __init__(self, pet_data, sprite_preview: QPixmap = None, parent=None):
        super().__init__(parent)
        self.pet_id = pet_data.id
        self.setProperty("card", True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(160, 190)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(6)

        # Preview image
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setFixedSize(100, 100)
        if sprite_preview:
            scaled = sprite_preview.scaled(96, 96, Qt.KeepAspectRatio, Qt.FastTransformation)
            self.preview_label.setPixmap(scaled)
        else:
            self.preview_label.setText("🐾")
            self.preview_label.setStyleSheet("font-size: 48px;")
        layout.addWidget(self.preview_label)

        # Name
        name_label = QLabel(pet_data.name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setStyleSheet("font-weight: bold; font-size: 14px; background: transparent;")
        layout.addWidget(name_label)

        # Type badge
        type_label = QLabel(pet_data.pet_type.capitalize())
        type_label.setAlignment(Qt.AlignCenter)
        type_label.setStyleSheet(
            "font-size: 11px; color: #b8a8c8; background: transparent;"
        )
        layout.addWidget(type_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.pet_id)
        super().mousePressEvent(event)


class GalleryPage(QWidget):
    """Pet gallery — grid of pet cards + 'Add New' button."""
    pet_selected = Signal(str)
    add_pet_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header
        header = QLabel("🏠 My Companions")
        header.setProperty("heading", True)
        layout.addWidget(header)

        sub = QLabel("Choose a companion to customise, or add a new one.")
        sub.setProperty("subheading", True)
        layout.addWidget(sub)
        layout.addSpacing(12)

        # Scrollable grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(12)
        scroll.setWidget(self.grid_widget)
        layout.addWidget(scroll, 1)

        # Add button
        add_btn = QPushButton("＋  Add New Companion")
        add_btn.setFixedHeight(44)
        add_btn.clicked.connect(self.add_pet_requested.emit)
        layout.addWidget(add_btn)

    def populate(self, pets_list, sprite_previews: dict = None):
        """Fill the grid with PetCards."""
        # Clear existing
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        cols = 3
        for i, pet_data in enumerate(pets_list):
            preview = (sprite_previews or {}).get(pet_data.id)
            card = PetCard(pet_data, preview)
            card.clicked.connect(self.pet_selected.emit)
            self.grid_layout.addWidget(card, i // cols, i % cols)

        # Stretch at end
        self.grid_layout.setRowStretch(len(pets_list) // cols + 1, 1)


class SettingsPage(QWidget):
    """Application settings page."""
    settings_changed = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("⚙️ Settings")
        header.setProperty("heading", True)
        layout.addWidget(header)
        layout.addSpacing(12)

        # Settings will be populated dynamically
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # -- General tab --
        general = QWidget()
        gl = QVBoxLayout(general)
        gl.setSpacing(10)
        gl.setContentsMargins(16, 16, 16, 16)

        from PySide6.QtWidgets import QCheckBox, QComboBox, QSlider, QFormLayout
        form = QFormLayout()

        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Low", "Medium", "High"])
        self.quality_combo.setCurrentText("Medium")
        form.addRow("Animation quality:", self.quality_combo)

        self.intensity_combo = QComboBox()
        self.intensity_combo.addItems(["Calm", "Normal", "Lively"])
        self.intensity_combo.setCurrentText("Normal")
        form.addRow("Activity intensity:", self.intensity_combo)

        self.show_speech = QCheckBox("Show speech bubbles")
        self.show_speech.setChecked(True)
        form.addRow(self.show_speech)

        self.power_save = QCheckBox("Power saving mode")
        form.addRow(self.power_save)

        self.on_top = QCheckBox("Always on top")
        self.on_top.setChecked(True)
        form.addRow(self.on_top)

        self.auto_start = QCheckBox("Start with Windows")
        form.addRow(self.auto_start)

        self.multi_mon = QCheckBox("Multi-monitor support")
        self.multi_mon.setChecked(True)
        form.addRow(self.multi_mon)

        gl.addLayout(form)
        gl.addStretch()
        self.tabs.addTab(general, "General")

        self.quality_combo.currentTextChanged.connect(self._emit_settings)
        self.intensity_combo.currentTextChanged.connect(self._emit_settings)
        self.show_speech.toggled.connect(self._emit_settings)
        self.power_save.toggled.connect(self._emit_settings)
        self.on_top.toggled.connect(self._emit_settings)
        self.auto_start.toggled.connect(self._emit_settings)
        self.multi_mon.toggled.connect(self._emit_settings)

        # -- About tab --
        about = QWidget()
        al = QVBoxLayout(about)
        al.setAlignment(Qt.AlignCenter)
        title = QLabel("Pixel Companion V2")
        title.setProperty("heading", True)
        title.setAlignment(Qt.AlignCenter)
        al.addWidget(title)
        ver = QLabel("Version 2.0.0")
        ver.setProperty("subheading", True)
        ver.setAlignment(Qt.AlignCenter)
        al.addWidget(ver)
        al.addSpacing(20)
        desc = QLabel("A cosy desktop pet that lives on your screen.\nMade with 💛 and pixels.")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        al.addWidget(desc)
        al.addStretch()
        self.tabs.addTab(about, "About")

    def _emit_settings(self, *_args) -> None:
        self.settings_changed.emit(self.values())

    def load_values(self, cfg: dict) -> None:
        widgets = (
            self.quality_combo, self.intensity_combo, self.show_speech,
            self.power_save, self.on_top, self.auto_start, self.multi_mon,
        )
        for w in widgets:
            w.blockSignals(True)
        q = str(cfg.get("quality_level", "medium")).capitalize()
        if q in ("Low", "Medium", "High"):
            self.quality_combo.setCurrentText(q)
        inten = str(cfg.get("activity_intensity", "normal")).capitalize()
        if inten in ("Calm", "Normal", "Lively"):
            self.intensity_combo.setCurrentText(inten)
        self.show_speech.setChecked(bool(cfg.get("show_speech", True)))
        self.power_save.setChecked(bool(cfg.get("power_saving", False)))
        self.on_top.setChecked(bool(cfg.get("always_on_top", True)))
        self.auto_start.setChecked(bool(cfg.get("autostart", False)))
        self.multi_mon.setChecked(bool(cfg.get("multi_monitor", True)))
        for w in widgets:
            w.blockSignals(False)

    def values(self) -> dict:
        return {
            "quality_level": self.quality_combo.currentText().lower(),
            "activity_intensity": self.intensity_combo.currentText().lower(),
            "show_speech": self.show_speech.isChecked(),
            "power_saving": self.power_save.isChecked(),
            "always_on_top": self.on_top.isChecked(),
            "autostart": self.auto_start.isChecked(),
            "multi_monitor": self.multi_mon.isChecked(),
        }


class MainWindow(QMainWindow):
    """
    The primary hub window for Pixel Companion V2.
    Contains: Gallery · Editor · Settings · Control Panel
    """

    # Signals out to the application controller
    pet_selected = Signal(str)       # pet_id
    add_pet = Signal()
    open_editor = Signal(str)        # pet_id
    settings_changed = Signal(dict)
    quit_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pixel Companion V2")
        self.setMinimumSize(780, 520)
        self.resize(820, 580)
        self.setStyleSheet(get_main_stylesheet())

        # Central stacked widget
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Navigation bar
        nav = QFrame()
        nav.setFixedHeight(52)
        nav.setStyleSheet(
            "QFrame { background-color: #3a3048; border-bottom: 1px solid #6a5a7a; }"
        )
        nav_layout = QHBoxLayout(nav)
        nav_layout.setContentsMargins(16, 0, 16, 0)
        nav_layout.setSpacing(6)

        logo = QLabel("🐾 Pixel Companion")
        logo.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #f4a742; background: transparent;"
        )
        nav_layout.addWidget(logo)
        nav_layout.addStretch()

        self._nav_buttons = {}
        for label, page_key in [
            ("🏠 Gallery", "gallery"),
            ("🎨 Editor", "editor"),
            ("⚙️ Settings", "settings"),
        ]:
            btn = QPushButton(label)
            btn.setProperty("secondary", True)
            btn.setFixedHeight(36)
            btn.clicked.connect(lambda checked, k=page_key: self._navigate(k))
            nav_layout.addWidget(btn)
            self._nav_buttons[page_key] = btn

        root.addWidget(nav)

        # Stacked pages
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        # -- Gallery page --
        self.gallery_page = GalleryPage()
        self.gallery_page.pet_selected.connect(self.pet_selected.emit)
        self.gallery_page.add_pet_requested.connect(self.add_pet.emit)
        self.stack.addWidget(self.gallery_page)

        # -- Editor page --
        from ui.widgets.pet_editor import PetEditorWidget
        from ui.widgets.pet_control_panel import PetControlPanel

        self.editor_page = PetEditorWidget()
        self.stack.addWidget(self.editor_page)

        # -- Settings page --
        self.settings_page = SettingsPage()
        self.settings_page.settings_changed.connect(self.settings_changed.emit)
        self.stack.addWidget(self.settings_page)

        # Bottom control panel for active pet
        self.control_panel = PetControlPanel()
        root.addWidget(self.control_panel)

        # Default page
        self._navigate("gallery")

    def _navigate(self, page_key: str):
        mapping = {
            "gallery": 0,
            "editor": 1,
            "settings": 2,
        }
        idx = mapping.get(page_key, 0)
        self.stack.setCurrentIndex(idx)

        # Highlight active nav button
        for key, btn in self._nav_buttons.items():
            if key == page_key:
                btn.setStyleSheet(
                    "background-color: #f4a742; color: #2b2230; border: none;"
                )
            else:
                btn.setStyleSheet("")

    def refresh_gallery(self, pets_list, sprite_previews=None):
        self.gallery_page.populate(pets_list, sprite_previews)

    def closeEvent(self, event):
        # Don't quit — just hide to tray
        event.ignore()
        self.hide()
