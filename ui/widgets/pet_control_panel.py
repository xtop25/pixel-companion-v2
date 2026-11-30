"""
Pixel Companion V2 — Pet Control Panel Widget
=============================================
Displays active pet needs, friendship level & XP bar, interactive desktop
actions (pet, feed, trick, toss ball, drop treat, laser, party, sleep, follow),
and a built-in Pomodoro Focus Buddy timer.
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)


class PetControlPanel(QFrame):
    """Compact status, action & Pomodoro bar for the active companion."""

    pet_clicked = Signal()
    feed_clicked = Signal()
    trick_clicked = Signal()
    ball_clicked = Signal()
    treat_clicked = Signal()
    laser_clicked = Signal()
    party_clicked = Signal()
    sleep_clicked = Signal()
    follow_clicked = Signal()
    toggle_visible_clicked = Signal()
    pomodoro_started = Signal(str)   # "focus" or "break"
    pomodoro_finished = Signal(str)  # "focus" or "break"

    FOCUS_SECONDS = 25 * 60
    BREAK_SECONDS = 5 * 60

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("card", True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 8)
        outer.setSpacing(6)

        # Row 1: Name, Level, XP bar, Needs, and Pomodoro Buddy
        top = QHBoxLayout()
        top.setSpacing(10)
        self.name_label = QLabel("🐾 Mochi (Lv.1)")
        self.name_label.setStyleSheet("font-weight: bold; font-size: 13px; color: #f4a742;")
        top.addWidget(self.name_label)

        self.xp_bar = QProgressBar()
        self.xp_bar.setRange(0, 50)
        self.xp_bar.setValue(0)
        self.xp_bar.setFixedWidth(48)
        self.xp_bar.setFixedHeight(8)
        self.xp_bar.setTextVisible(False)
        self.xp_bar.setToolTip("Friendship XP to next level")
        self.xp_bar.setStyleSheet(
            "QProgressBar::chunk { background-color: #c084fc; border-radius: 3px; }"
        )
        top.addWidget(self.xp_bar)

        self.hunger_bar = self._make_bar("🍖", "#e89848")
        self.energy_bar = self._make_bar("⚡", "#66bbff")
        self.happy_bar = self._make_bar("💛", "#ff7799")
        for lbl, bar in (self.hunger_bar, self.energy_bar, self.happy_bar):
            row = QHBoxLayout()
            row.setSpacing(3)
            row.addWidget(lbl)
            row.addWidget(bar)
            top.addLayout(row)

        top.addStretch()

        # Pomodoro Buddy compact widget
        self._pomo_mode = "focus"
        self._pomo_secs = self.FOCUS_SECONDS
        self._pomo_running = False
        self._pomo_timer = QTimer(self)
        self._pomo_timer.timeout.connect(self._tick_pomo)

        self.pomo_label = QLabel("🍅 25:00")
        self.pomo_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #ff8a96;")
        top.addWidget(self.pomo_label)

        self.pomo_btn = QPushButton("▶")
        self.pomo_btn.setProperty("secondary", True)
        self.pomo_btn.setFixedSize(30, 24)
        self.pomo_btn.setStyleSheet("padding: 0px; min-width: 0px; font-size: 12px;")
        self.pomo_btn.setToolTip("Start / Pause Pomodoro Focus Buddy")
        self.pomo_btn.clicked.connect(self._toggle_pomo)
        top.addWidget(self.pomo_btn)

        self.pomo_reset = QPushButton("↻")
        self.pomo_reset.setProperty("secondary", True)
        self.pomo_reset.setFixedSize(30, 24)
        self.pomo_reset.setStyleSheet("padding: 0px; min-width: 0px; font-size: 13px;")
        self.pomo_reset.setToolTip("Reset Pomodoro Timer")
        self.pomo_reset.clicked.connect(self._reset_pomo)
        top.addWidget(self.pomo_reset)

        outer.addLayout(top)

        # Row 2: Rich interactive buttons
        btns = QHBoxLayout()
        btns.setSpacing(5)
        for text, sig in [
            ("💛 Pet", self.pet_clicked),
            ("🍕 Feed", self.feed_clicked),
            ("✨ Trick", self.trick_clicked),
            ("⚽ Ball", self.ball_clicked),
            ("🍪 Treat", self.treat_clicked),
            ("🔴 Laser", self.laser_clicked),
            ("🎉 Party", self.party_clicked),
            ("💤 Sleep", self.sleep_clicked),
            ("🧲 Follow", self.follow_clicked),
            ("👁 Hide", self.toggle_visible_clicked),
        ]:
            btn = QPushButton(text)
            btn.setProperty("secondary", True)
            btn.setFixedHeight(28)
            btn.clicked.connect(sig.emit)
            btns.addWidget(btn)
        outer.addLayout(btns)

    def _make_bar(self, icon: str, color: str):
        lbl = QLabel(icon)
        lbl.setStyleSheet("font-size: 12px; color: #b8a8c8;")
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(80)
        bar.setFixedWidth(56)
        bar.setFixedHeight(9)
        bar.setTextVisible(False)
        bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}"
        )
        return lbl, bar

    def _toggle_pomo(self) -> None:
        self._pomo_running = not self._pomo_running
        if self._pomo_running:
            self.pomo_btn.setText("⏸")
            self._pomo_timer.start(1000)
            self.pomodoro_started.emit(self._pomo_mode)
        else:
            self.pomo_btn.setText("▶")
            self._pomo_timer.stop()

    def _reset_pomo(self) -> None:
        self._pomo_running = False
        self._pomo_timer.stop()
        self.pomo_btn.setText("▶")
        self._pomo_mode = "focus"
        self._pomo_secs = self.FOCUS_SECONDS
        self._refresh_pomo_label()

    def _tick_pomo(self) -> None:
        self._pomo_secs -= 1
        if self._pomo_secs <= 0:
            finished_mode = self._pomo_mode
            self._pomo_mode = "break" if finished_mode == "focus" else "focus"
            self._pomo_secs = (
                self.BREAK_SECONDS if self._pomo_mode == "break" else self.FOCUS_SECONDS
            )
            self._pomo_running = False
            self._pomo_timer.stop()
            self.pomo_btn.setText("▶")
            self.pomodoro_finished.emit(finished_mode)
        self._refresh_pomo_label()

    def _refresh_pomo_label(self) -> None:
        mins, secs = divmod(max(0, self._pomo_secs), 60)
        icon = "🍅" if self._pomo_mode == "focus" else "☕"
        self.pomo_label.setText(f"{icon} {mins:02d}:{secs:02d}")

    def update_status(
        self, name: str, hunger: float, energy: float, happiness: float, xp: int = 0
    ) -> None:
        lv = 1 + (xp // 50)
        self.name_label.setText(f"🐾 {name} Lv.{lv}")
        self.xp_bar.setValue(xp % 50)
        self.xp_bar.setToolTip(f"Friendship XP: {xp % 50}/50 (Total {xp})")
        self.hunger_bar[1].setValue(int(hunger))
        self.energy_bar[1].setValue(int(energy))
        self.happy_bar[1].setValue(int(happiness))
