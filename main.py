"""
Pixel Companion V2 — Main Application Entry Point
=================================================
Orchestrates desktop pets, physics, interactive toys/treats,
hub UI, tray icon, global hotkey, and automatic persistence.
"""

from __future__ import annotations

import math
import random
import sys
import uuid
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from assets.asset_manager import AssetManager
from core.constants import APP_NAME
from core.windows_integration import GlobalHotkeyFilter, set_windows_autostart
from customization.color_palette import ColorPalette
from interaction.desktop_toy import DesktopToyWindow, LaserDotWindow
from interaction.mouse_handler import MouseHandler
from pet.pet_data import PetAppearance, PetData, PetPersonality
from pet.pet_entity import PetEntity
from settings.config import SettingsManager
from ui.main_window import MainWindow
from ui.pet_window import PetDesktopWindow


class PixelCompanionApp:
    """Top-level controller for Pixel Companion V2."""

    ALL_SPECIES = ["CAT", "FISH", "BUNNY", "DOG", "SLIME", "BIRD", "FROG", "PENGUIN", "DRAGON"]

    def __init__(self, qt_app: QApplication) -> None:
        self.qt_app = qt_app
        self.settings = SettingsManager.instance()
        self.settings.load()
        self.assets = AssetManager()
        self.mouse_handler = MouseHandler()

        self.pets: Dict[str, PetEntity] = {}
        self.pet_windows: Dict[str, PetDesktopWindow] = {}
        self.toys: List[DesktopToyWindow] = []
        self.laser_dot = LaserDotWindow()
        self.laser_active: bool = False
        self.active_pet_id: Optional[str] = None
        self.pets_visible: bool = True

        self._load_state()
        self._build_main_window()
        self._build_tray()
        self._setup_hotkey()
        self._setup_timers()

    # ------------------------------------------------------------------
    # State loading & saving
    # ------------------------------------------------------------------

    def _load_state(self) -> None:
        raw_pets = self.settings.pets
        if not raw_pets:
            default_pet = PetData(name="Mochi", pet_type="CAT", position_x=240.0, position_y=400.0)
            self.settings.add_pet(default_pet.to_dict())
            raw_pets = [default_pet.to_dict()]

        for pd_dict in raw_pets:
            pdata = PetData.from_dict(pd_dict)
            if pdata.pet_type.upper() == "FOX":
                pdata.pet_type = "CAT"
            self._spawn_pet(pdata)

        if self.pets:
            self.active_pet_id = next(iter(self.pets))

    def _spawn_pet(self, pdata: PetData) -> PetEntity:
        entity = PetEntity(pdata)
        entity.set_screen_bounds(multi_monitor=bool(self.settings.get("multi_monitor", True)))
        entity.set_activity_intensity(str(self.settings.get("activity_intensity", "normal")))
        entity.effects_manager.speech_enabled = bool(self.settings.get("show_speech", True))
        win = PetDesktopWindow(entity, self.mouse_handler)
        win.set_quality(str(self.settings.get("quality_level", "medium")))
        win.request_settings.connect(self.open_hub)
        win.request_hide.connect(self.toggle_pets_visibility)
        win.request_quit.connect(self.quit_app)
        win.request_spawn_toy.connect(self.spawn_toy)
        win.request_laser_toggle.connect(self.toggle_laser_pointer)
        win.request_party.connect(self.trigger_party)
        self._apply_always_on_top(win)
        win.show_pet()

        self.pets[pdata.id] = entity
        self.pet_windows[pdata.id] = win
        return entity

    def _save_all(self) -> None:
        pets_dicts = [ent.save_state() for ent in self.pets.values()]
        self.settings._pets = pets_dicts
        self.settings.save()

    # ------------------------------------------------------------------
    # Hub MainWindow
    # ------------------------------------------------------------------

    def _build_main_window(self) -> None:
        self.main_window = MainWindow()
        self.main_window.pet_selected.connect(self._on_select_pet)
        self.main_window.add_pet.connect(self._on_add_pet)
        self.main_window.settings_changed.connect(self._on_settings_changed)
        self.main_window.editor_page.pet_updated.connect(self._on_pet_edited)

        cp = self.main_window.control_panel
        cp.pet_clicked.connect(lambda: self._act_active("pet"))
        cp.feed_clicked.connect(lambda: self._act_active("feed"))
        cp.trick_clicked.connect(lambda: self._act_active("trick"))
        cp.ball_clicked.connect(lambda: self.spawn_toy("ball"))
        cp.treat_clicked.connect(lambda: self.spawn_toy("treat"))
        cp.laser_clicked.connect(self.toggle_laser_pointer)
        cp.party_clicked.connect(self.trigger_party)
        cp.sleep_clicked.connect(lambda: self._act_active("sleep"))
        cp.follow_clicked.connect(lambda: self._act_active("follow"))
        cp.toggle_visible_clicked.connect(self.toggle_pets_visibility)
        cp.pomodoro_started.connect(self._on_pomo_started)
        cp.pomodoro_finished.connect(self._on_pomo_finished)

        self.main_window.settings_page.load_values({
            "quality_level": self.settings.get("quality_level", "medium"),
            "activity_intensity": self.settings.get("activity_intensity", "normal"),
            "show_speech": self.settings.get("show_speech", True),
            "power_saving": self.settings.get("power_saving", False),
            "always_on_top": self.settings.get("always_on_top", True),
            "autostart": self.settings.get("autostart", False),
            "multi_monitor": self.settings.get("multi_monitor", True),
        })

        self._refresh_gallery()
        if self.active_pet_id and self.active_pet_id in self.pets:
            self.main_window.editor_page.load_pet(self.pets[self.active_pet_id].data)

    def _refresh_gallery(self) -> None:
        pets_data = [e.data for e in self.pets.values()]
        previews = {}
        for p in pets_data:
            cols = {
                "primary": p.appearance.primary_color,
                "secondary": p.appearance.secondary_color,
                "eye": p.appearance.eye_color,
                "accent": p.appearance.accent_color,
                "outline": p.appearance.outline_color,
            }
            previews[p.id] = self.assets.get_pet_preview(p.pet_type, cols, size=96)
        self.main_window.refresh_gallery(pets_data, previews)

    # ------------------------------------------------------------------
    # Tray & Hotkey
    # ------------------------------------------------------------------

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.qt_app)
        self.tray.setIcon(self.assets.get_tray_icon("cat"))
        self.tray.setToolTip(f"{APP_NAME} V2 (Ctrl+Alt+P to Show/Hide)")

        menu = QMenu()
        open_act = menu.addAction("🏠 Open Companion Hub")
        open_act.triggered.connect(self.open_hub)
        toggle_act = menu.addAction("👁 Show / Hide Pets  (Ctrl+Alt+P)")
        toggle_act.triggered.connect(self.toggle_pets_visibility)
        menu.addSeparator()
        pet_act = menu.addAction("💛 Pet Active")
        pet_act.triggered.connect(lambda: self._act_active("pet"))
        trick_act = menu.addAction("✨ Do a Trick!")
        trick_act.triggered.connect(lambda: self._act_active("trick"))
        ball_act = menu.addAction("⚽ Toss Ball")
        ball_act.triggered.connect(lambda: self.spawn_toy("ball"))
        treat_act = menu.addAction("🍪 Drop Treat")
        treat_act.triggered.connect(lambda: self.spawn_toy("treat"))
        laser_act = menu.addAction("🔴 Laser Pointer")
        laser_act.triggered.connect(self.toggle_laser_pointer)
        party_act = menu.addAction("🎉 Confetti Party!")
        party_act.triggered.connect(self.trigger_party)
        menu.addSeparator()
        quit_act = menu.addAction("❌ Quit")
        quit_act.triggered.connect(self.quit_app)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.open_hub() if reason == QSystemTrayIcon.DoubleClick else None
        )
        self.tray.show()

    def _setup_hotkey(self) -> None:
        self._hotkey = GlobalHotkeyFilter(self.toggle_pets_visibility)
        if self._hotkey.register():
            self.qt_app.installNativeEventFilter(self._hotkey)

    def _setup_timers(self) -> None:
        self._save_timer = QTimer(self.qt_app)
        self._save_timer.timeout.connect(self._save_all)
        self._save_timer.start(15000)

        self._status_timer = QTimer(self.qt_app)
        self._status_timer.timeout.connect(self._update_status_ui)
        self._status_timer.start(1000)

        # Toy / treat interaction check (5 Hz — ultra lightweight)
        self._toy_timer = QTimer(self.qt_app)
        self._toy_timer.timeout.connect(self._update_toys)
        self._toy_timer.start(200)

    # ------------------------------------------------------------------
    # Desktop Toys & Pet Interaction
    # ------------------------------------------------------------------

    def spawn_toy(self, kind: str = "ball") -> None:
        if len(self.toys) >= 5:
            old = self.toys.pop(0)
            old.close_toy()

        start_x = float(random.randint(250, 750))
        start_y = 140.0
        vx = random.choice([-1, 1]) * random.uniform(180, 320)
        vy = random.uniform(-220, -80)
        toy = DesktopToyWindow(kind=kind, x=start_x, y=start_y, vx=vx, vy=vy)
        toy.consumed.connect(self._on_toy_consumed)
        toy.show()
        self.toys.append(toy)

    def _on_toy_consumed(self, toy: DesktopToyWindow) -> None:
        if toy in self.toys:
            self.toys.remove(toy)
        toy.deleteLater()

    def toggle_laser_pointer(self) -> None:
        self.laser_active = not self.laser_active
        if self.laser_active:
            self.laser_dot.start()
            for ent in self.pets.values():
                ent.say("ooh! 🔴")
        else:
            self.laser_dot.stop()
            for ent in self.pets.values():
                ent.set_seek_target(None)

    def trigger_party(self) -> None:
        for ent in self.pets.values():
            ent.celebrate()
        self._update_status_ui()

    def _on_pomo_started(self, mode: str) -> None:
        if self.active_pet_id and self.active_pet_id in self.pets:
            msg = "focus time! 💪" if mode == "focus" else "break time! ☕"
            self.pets[self.active_pet_id].say(msg, duration=3.0)

    def _on_pomo_finished(self, mode: str) -> None:
        self.trigger_party()
        if self.active_pet_id and self.active_pet_id in self.pets:
            msg = "great work! 🎉" if mode == "focus" else "ready again! 🍅"
            self.pets[self.active_pet_id].say(msg, duration=3.5)

    def _update_toys(self) -> None:
        # 1. Laser pointer mode overrides toy chasing
        if self.laser_active:
            cpos = QCursor.pos()
            lx, ly = float(cpos.x()), float(cpos.y())
            for ent in self.pets.values():
                if not ent._is_grabbed:
                    ent.set_seek_target((lx, ly))
        elif not self.toys:
            for ent in self.pets.values():
                ent.set_seek_target(None)
        else:
            primary_toy = self.toys[0]
            tx, ty = primary_toy.center
            for ent in self.pets.values():
                if ent._is_grabbed:
                    continue
                cx = ent.x + ent.width / 2.0
                cy = ent.y + ent.height / 2.0
                dist = math.hypot(tx - cx, ty - cy)
                if dist < (ent.width * 0.45):
                    if primary_toy.kind == "treat":
                        ent.feed()
                        ent.set_seek_target(None)
                        primary_toy.close_toy()
                        break
                    else:
                        # Bat the ball/yarn into the air!
                        kick_dir = 1.0 if tx >= cx else -1.0
                        primary_toy.kick(kick_dir * random.uniform(260, 420), random.uniform(-450, -280))
                        ent.play()
                else:
                    ent.set_seek_target((tx, ty))

        # 2. Pet-to-pet social interactions when nearby
        pet_list = list(self.pets.values())
        for i in range(len(pet_list)):
            a = pet_list[i]
            if a._is_grabbed or a._social_cooldown > 0:
                continue
            for j in range(i + 1, len(pet_list)):
                b = pet_list[j]
                if b._is_grabbed or b._social_cooldown > 0:
                    continue
                ax = a.x + a.width / 2.0
                ay = a.y + a.height / 2.0
                bx = b.x + b.width / 2.0
                by = b.y + b.height / 2.0
                if math.hypot(ax - bx, ay - by) < 110.0:
                    a._social_cooldown = 28.0
                    b._social_cooldown = 28.0
                    a.say(random.choice(["hi fren! ♥", "boop!", "henlo!"]))
                    b.say(random.choice(["yay! ♪", "fren! ♥", "*snuggle*"]))
                    a.effects_manager.spawn_effect("hearts", ax, a.y - 8)
                    b.effects_manager.spawn_effect("hearts", bx, b.y - 8)
                    a.data.needs.happiness = min(100.0, a.data.needs.happiness + 5.0)
                    b.data.needs.happiness = min(100.0, b.data.needs.happiness + 5.0)
                    a._add_xp(5)
                    b._add_xp(5)
                    break

    # ------------------------------------------------------------------
    # Slots & Actions
    # ------------------------------------------------------------------

    def open_hub(self) -> None:
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()

    def toggle_pets_visibility(self) -> None:
        self.pets_visible = not self.pets_visible
        for win in self.pet_windows.values():
            if self.pets_visible:
                win.show_pet()
            else:
                win.hide_pet()

    def _act_active(self, action: str) -> None:
        if not self.active_pet_id or self.active_pet_id not in self.pets:
            return
        ent = self.pets[self.active_pet_id]
        if action == "pet":
            ent.pet()
        elif action == "feed":
            ent.feed()
        elif action == "trick":
            ent.do_trick()
        elif action == "sleep":
            ent.toggle_sleep()
        elif action == "follow":
            ent.toggle_follow_cursor()
        self._update_status_ui()

    def _update_status_ui(self) -> None:
        if not self.active_pet_id or self.active_pet_id not in self.pets:
            return
        ent = self.pets[self.active_pet_id]
        d = ent.data
        self.main_window.control_panel.update_status(
            d.name, d.needs.hunger, d.needs.energy, d.needs.happiness, ent.friendship_xp
        )

    def _on_select_pet(self, pet_id: str) -> None:
        if pet_id in self.pets:
            self.active_pet_id = pet_id
            self.main_window.editor_page.load_pet(self.pets[pet_id].data)
            self.main_window._navigate("editor")
            self._update_status_ui()

    def _on_add_pet(self) -> None:
        existing_types = {e.data.pet_type.upper() for e in self.pets.values()}
        choices = [t for t in self.ALL_SPECIES if t not in existing_types] or self.ALL_SPECIES
        species = random.choice(choices)
        names = {
            "CAT": "Luna", "FISH": "Bubbles", "BUNNY": "Clover", "DOG": "Biscuit",
            "SLIME": "Jelly", "BIRD": "Pip", "FROG": "Ribbit",
            "PENGUIN": "Pebble", "DRAGON": "Ember",
        }
        pal = ColorPalette.get_default_palette(species)
        pdata = PetData(
            id=str(uuid.uuid4()),
            name=names.get(species, "Buddy"),
            pet_type=species,
            appearance=PetAppearance(
                primary_color=pal.get("primary", "#e9a15b"),
                secondary_color=pal.get("secondary", "#c4813e"),
                outline_color=pal.get("outline", "#5a4030"),
                accent_color=pal.get("accent", "#d9828b"),
                eye_color=pal.get("eye", "#302a2a"),
                size=128,
            ),
            personality=PetPersonality(type="PLAYFUL"),
            position_x=float(random.randint(180, 550)),
            position_y=320.0,
        )
        self._spawn_pet(pdata)
        self.active_pet_id = pdata.id
        self._refresh_gallery()
        self.main_window.editor_page.load_pet(pdata)
        self.main_window._navigate("editor")
        self._save_all()

    def _on_pet_edited(self, pdata: PetData) -> None:
        ent = self.pets.get(pdata.id)
        if not ent:
            return
        ent.animation_engine.set_pet_type(pdata.pet_type)
        ent.set_appearance(pdata.appearance)
        ent._configure_species_physics()
        win = self.pet_windows.get(pdata.id)
        if win:
            win.sync_size_from_pet()
        self._refresh_gallery()
        self._save_all()

    def _on_settings_changed(self, cfg: dict) -> None:
        for k, v in cfg.items():
            self.settings.set(k, v)
        self.settings.save()

        q = "low" if cfg.get("power_saving") else cfg.get("quality_level", "medium")
        multi = bool(cfg.get("multi_monitor", True))
        intensity = str(cfg.get("activity_intensity", "normal"))
        speech_on = bool(cfg.get("show_speech", True))
        for pid, win in self.pet_windows.items():
            win.set_quality(q)
            self._apply_always_on_top(win)
            ent = self.pets[pid]
            ent.set_screen_bounds(multi_monitor=multi)
            ent.set_activity_intensity(intensity)
            ent.effects_manager.speech_enabled = speech_on
            if not speech_on:
                ent.effects_manager.particles = [
                    p for p in ent.effects_manager.particles if p.kind != "speech"
                ]

        set_windows_autostart(bool(cfg.get("autostart", False)))

    def _apply_always_on_top(self, win: PetDesktopWindow) -> None:
        on_top = bool(self.settings.get("always_on_top", True))
        was_vis = win.isVisible()
        flags = Qt.FramelessWindowHint | Qt.Tool
        if on_top:
            flags |= Qt.WindowStaysOnTopHint
        win.setWindowFlags(flags)
        win.setAttribute(Qt.WA_TranslucentBackground)
        if was_vis:
            win.show()

    def quit_app(self) -> None:
        self.laser_dot.stop()
        for toy in list(self.toys):
            toy.close_toy()
        self._save_all()
        self._hotkey.unregister()
        self.tray.hide()
        self.qt_app.quit()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Pixel Companion V2")
    app.setQuitOnLastWindowClosed(False)

    controller = PixelCompanionApp(app)
    app.aboutToQuit.connect(controller._save_all)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
