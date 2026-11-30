"""
Pixel Companion V2 — Cozy pixel-game themed stylesheet for PySide6.

The palette is warm and inviting, using earthy tones, rounded corners
(where the toolkit allows), and consistent spacing.  Every widget class
used in the application is covered here so the UI never looks like a
default grey Qt window.
"""

# ---------------------------------------------------------------------------
# Colour tokens
# ---------------------------------------------------------------------------
BG_DARK      = "#2b2230"
BG_MEDIUM    = "#3d3347"
BG_LIGHT     = "#4e4460"
BG_CARD      = "#3a3048"
SURFACE      = "#564b66"
TEXT_PRIMARY  = "#f0e8d8"
TEXT_SECONDARY = "#b8a8c8"
ACCENT        = "#f4a742"
ACCENT_HOVER  = "#ffbe5c"
ACCENT_PRESS  = "#d98c30"
POSITIVE      = "#7acc7a"
NEGATIVE      = "#e06060"
BORDER        = "#6a5a7a"
BORDER_LIGHT  = "#8070a0"
SCROLLBAR_BG  = "#3a3048"
SCROLLBAR_FG  = "#6a5a7a"

# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------
_FONT_FAMILY = "'Segoe UI', 'Consolas', sans-serif"

def get_main_stylesheet() -> str:
    """Return the full application-level QSS string."""
    return f"""
/* ---- Global ---- */
QWidget {{
    background-color: {BG_DARK};
    color: {TEXT_PRIMARY};
    font-family: {_FONT_FAMILY};
    font-size: 13px;
}}

/* ---- Buttons ---- */
QPushButton {{
    background-color: {ACCENT};
    color: {BG_DARK};
    border: none;
    border-radius: 6px;
    padding: 8px 18px;
    font-weight: bold;
    font-size: 13px;
    min-height: 28px;
}}
QPushButton:hover {{
    background-color: {ACCENT_HOVER};
}}
QPushButton:pressed {{
    background-color: {ACCENT_PRESS};
}}
QPushButton:disabled {{
    background-color: {SURFACE};
    color: {TEXT_SECONDARY};
}}

QPushButton[secondary="true"] {{
    background-color: {BG_LIGHT};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER};
}}
QPushButton[secondary="true"]:hover {{
    background-color: {SURFACE};
    border-color: {BORDER_LIGHT};
}}

QPushButton[danger="true"] {{
    background-color: {NEGATIVE};
    color: #ffffff;
}}
QPushButton[danger="true"]:hover {{
    background-color: #ee7070;
}}

/* ---- Line edits / Spin boxes ---- */
QLineEdit, QSpinBox, QDoubleSpinBox {{
    background-color: {BG_MEDIUM};
    border: 1px solid {BORDER};
    border-radius: 5px;
    padding: 6px 10px;
    color: {TEXT_PRIMARY};
    selection-background-color: {ACCENT};
    selection-color: {BG_DARK};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {ACCENT};
}}

/* ---- Combo box ---- */
QComboBox {{
    background-color: {BG_MEDIUM};
    border: 1px solid {BORDER};
    border-radius: 5px;
    padding: 6px 10px;
    color: {TEXT_PRIMARY};
    min-height: 24px;
}}
QComboBox:hover {{
    border-color: {BORDER_LIGHT};
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border: none;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_MEDIUM};
    border: 1px solid {BORDER};
    color: {TEXT_PRIMARY};
    selection-background-color: {ACCENT};
    selection-color: {BG_DARK};
    padding: 4px;
}}

/* ---- Slider ---- */
QSlider::groove:horizontal {{
    border: none;
    height: 6px;
    background: {BG_MEDIUM};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {ACCENT};
    border: none;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT_HOVER};
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 3px;
}}

/* ---- Labels ---- */
QLabel {{
    background: transparent;
    color: {TEXT_PRIMARY};
}}
QLabel[heading="true"] {{
    font-size: 18px;
    font-weight: bold;
    color: {ACCENT};
    padding-bottom: 4px;
}}
QLabel[subheading="true"] {{
    font-size: 14px;
    color: {TEXT_SECONDARY};
}}

/* ---- Group box ---- */
QGroupBox {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    margin-top: 16px;
    padding: 16px 12px 12px 12px;
    font-weight: bold;
    color: {ACCENT};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
}}

/* ---- Tabs ---- */
QTabWidget::pane {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 6px;
    top: -1px;
}}
QTabBar::tab {{
    background: {BG_MEDIUM};
    color: {TEXT_SECONDARY};
    padding: 8px 20px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    border: 1px solid {BORDER};
    border-bottom: none;
}}
QTabBar::tab:selected {{
    background: {BG_CARD};
    color: {ACCENT};
    border-color: {BORDER_LIGHT};
}}
QTabBar::tab:hover:!selected {{
    background: {BG_LIGHT};
    color: {TEXT_PRIMARY};
}}

/* ---- Scroll area ---- */
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background: {SCROLLBAR_BG};
    width: 10px;
    margin: 0;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {SCROLLBAR_FG};
    min-height: 30px;
    border-radius: 5px;
}}
QScrollBar::handle:vertical:hover {{
    background: {BORDER_LIGHT};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: {SCROLLBAR_BG};
    height: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:horizontal {{
    background: {SCROLLBAR_FG};
    min-width: 30px;
    border-radius: 5px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {BORDER_LIGHT};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ---- Check box ---- */
QCheckBox {{
    spacing: 8px;
    color: {TEXT_PRIMARY};
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {BORDER};
    border-radius: 4px;
    background: {BG_MEDIUM};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
}}

/* ---- Menus ---- */
QMenu {{
    background-color: {BG_MEDIUM};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 4px;
    color: {TEXT_PRIMARY};
}}
QMenu::item {{
    padding: 6px 24px;
    border-radius: 4px;
}}
QMenu::item:selected {{
    background-color: {ACCENT};
    color: {BG_DARK};
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER};
    margin: 4px 8px;
}}

/* ---- Tool tip ---- */
QToolTip {{
    background-color: {BG_MEDIUM};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 4px 8px;
}}

/* ---- Progress bar ---- */
QProgressBar {{
    background-color: {BG_MEDIUM};
    border: 1px solid {BORDER};
    border-radius: 4px;
    height: 12px;
    text-align: center;
    color: {TEXT_PRIMARY};
    font-size: 10px;
}}
QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: 3px;
}}

/* ---- Dialog ---- */
QDialog {{
    background-color: {BG_DARK};
}}

/* ---- Frame ---- */
QFrame[card="true"] {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 12px;
}}
"""


def get_pet_window_stylesheet() -> str:
    """Stylesheet for the transparent pet overlay window (minimal)."""
    return """
QWidget {
    background: transparent;
}
QMenu {
    background-color: #3d3347;
    border: 1px solid #6a5a7a;
    border-radius: 6px;
    padding: 4px;
    color: #f0e8d8;
}
QMenu::item {
    padding: 6px 24px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #f4a742;
    color: #2b2230;
}
QMenu::separator {
    height: 1px;
    background: #6a5a7a;
    margin: 4px 8px;
}
"""
