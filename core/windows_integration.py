"""
Pixel Companion V2 — Windows OS Integration
===========================================
Provides:
- Global hotkey registration via Win32 RegisterHotKey + QAbstractNativeEventFilter
  (zero-polling, instant Show/Hide toggle even when other apps have focus)
- Optional Windows startup registration via HKCU Run registry key
"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QAbstractNativeEventFilter

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_NOREPEAT = 0x4000
VK_P = 0x50
HOTKEY_ID = 0x5043  # 'PC'


class GlobalHotkeyFilter(QAbstractNativeEventFilter):
    """Listens for WM_HOTKEY messages on Windows without polling."""

    def __init__(self, callback: Callable[[], None]) -> None:
        super().__init__()
        self._callback = callback
        self._registered = False

    def register(self) -> bool:
        if sys.platform != "win32":
            return False
        try:
            ok = ctypes.windll.user32.RegisterHotKey(
                None, HOTKEY_ID, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_P
            )
            self._registered = bool(ok)
            return self._registered
        except Exception:
            return False

    def unregister(self) -> None:
        if sys.platform == "win32" and self._registered:
            try:
                ctypes.windll.user32.UnregisterHotKey(None, HOTKEY_ID)
            except Exception:
                pass
            self._registered = False

    def nativeEventFilter(self, eventType, message):
        if sys.platform == "win32" and eventType == b"windows_generic_MSG":
            try:
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    self._callback()
                    return True, 0
            except Exception:
                pass
        return False, 0


def get_foreground_window_rect(ignore_pid: Optional[int] = None) -> Optional[tuple[int, int, int, int]]:
    """Return (left, top, right, bottom) of the active foreground window on Windows,
    excluding our own process windows and minimized/fullscreen shells."""
    if sys.platform != "win32":
        return None
    try:
        import os
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return None

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == (ignore_pid or os.getpid()):
            return None

        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 220 or h < 140 or rect.top < 30:
            return None
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:
        return None


def set_windows_autostart(enabled: bool, app_name: str = "PixelCompanionV2") -> bool:
    """Enable or disable launching at Windows startup via HKCU Run."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                main_script = Path(__file__).resolve().parent.parent / "main.py"
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                exe = str(pythonw if pythonw.exists() else sys.executable)
                cmd = f'"{exe}" "{main_script}"'
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
