"""
Pixel Companion V2 - Settings Manager
=======================================
Thread-safe singleton that owns application and per-pet configuration.
Persists to JSON with atomic writes (write-tmp-then-rename).
"""

from __future__ import annotations

import json
import logging
import shutil
import tempfile
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.constants import (
    APP_DIR,
    CONFIG_FILE,
    PETS_FILE,
    SAVES_DIR,
    DEFAULT_PET_SIZE,
    HabitatType,
    Mood,
    Personality,
    PetType,
    QualityLevel,
)

logger = logging.getLogger(__name__)


# ─── Default Schemas ───────────────────────────────────────────────────────────

DEFAULT_SETTINGS: Dict[str, Any] = {
    "active_pet_index": 0,
    "ui_theme": "dark",
    "quality_level": QualityLevel.MEDIUM.value,
    "activity_intensity": "normal",
    "show_speech": True,
    "power_saving": False,
    "autostart": False,
    "multi_monitor": True,
    "volume": 0.7,
    "hotkeys": {
        "toggle_visibility": "Ctrl+Shift+P",
        "menu": "Ctrl+Shift+M",
        "grab": "",   # mouse-based, no default hotkey
    },
    "habitats": {
        HabitatType.ROOM.value: {"unlocked": True},
        HabitatType.GARDEN.value: {"unlocked": False},
        HabitatType.AQUARIUM.value: {"unlocked": False},
    },
    "active_habitat": HabitatType.ROOM.value,
}

DEFAULT_PET_DATA: Dict[str, Any] = {
    "name": "Whiskers",
    "type": PetType.CAT.value,
    "size": DEFAULT_PET_SIZE,
    "position": {"x": 400, "y": 300},
    "personality": Personality.PLAYFUL.value,
    "mood": Mood.NEUTRAL.value,
    "colors": {},  # empty → engine falls back to palette defaults
    "accessories": [],
    "needs": {
        "hunger": 80.0,
        "happiness": 80.0,
        "energy": 80.0,
        "hygiene": 80.0,
    },
}


# ─── Helpers ───────────────────────────────────────────────────────────────────

def _ensure_dirs() -> None:
    """Create application directories if they don't exist."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    SAVES_DIR.mkdir(parents=True, exist_ok=True)


def _atomic_write_json(path: Path, data: Any) -> None:
    """Write *data* as JSON to *path* using an atomic rename."""
    _ensure_dirs()
    tmp_fd, tmp_path = tempfile.mkstemp(
        dir=path.parent, suffix=".tmp", prefix=path.stem
    )
    try:
        with open(tmp_fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
        # On Windows, target must not exist for os.rename; use shutil.move
        shutil.move(tmp_path, str(path))
    except Exception:
        # Clean up the temp file on failure
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _load_json(path: Path) -> Any:
    """Load and return parsed JSON from *path*, or ``None`` if missing."""
    if not path.is_file():
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ─── SettingsManager (Singleton) ───────────────────────────────────────────────

class SettingsManager:
    """Centralised settings store with auto-save.

    Obtain the singleton via ``SettingsManager.instance()``.

    >>> sm = SettingsManager.instance()
    >>> sm.get("volume")
    0.7
    >>> sm.set("volume", 0.5)
    """

    _instance: Optional["SettingsManager"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        # Guard against direct instantiation when singleton exists
        if SettingsManager._instance is not None:
            raise RuntimeError(
                "Use SettingsManager.instance() instead of direct construction."
            )
        self._settings: Dict[str, Any] = deepcopy(DEFAULT_SETTINGS)
        self._pets: List[Dict[str, Any]] = [deepcopy(DEFAULT_PET_DATA)]
        self._dirty: bool = False
        self._auto_save: bool = True

    # ── Singleton ──────────────────────────────────────────────────────────

    @classmethod
    def instance(cls) -> "SettingsManager":
        """Return (and lazily create) the singleton."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    obj = cls.__new__(cls)
                    obj._settings = deepcopy(DEFAULT_SETTINGS)
                    obj._pets = [deepcopy(DEFAULT_PET_DATA)]
                    obj._dirty = False
                    obj._auto_save = True
                    cls._instance = obj
        return cls._instance

    @classmethod
    def _reset(cls) -> None:
        """Reset singleton — **only for tests**."""
        cls._instance = None

    # ── Load / Save ────────────────────────────────────────────────────────

    def load(self) -> None:
        """Load settings and pet data from disk, applying defaults for
        any missing keys."""
        _ensure_dirs()

        # -- settings -------------------------------------------------------
        disk_settings = _load_json(CONFIG_FILE)
        if disk_settings is not None:
            merged = deepcopy(DEFAULT_SETTINGS)
            self._deep_merge(merged, disk_settings)
            self._settings = merged
            logger.info("Settings loaded from %s", CONFIG_FILE)
        else:
            self._settings = deepcopy(DEFAULT_SETTINGS)
            logger.info("No settings file found; using defaults.")

        # -- pets ------------------------------------------------------------
        disk_pets = _load_json(PETS_FILE)
        if disk_pets is not None and isinstance(disk_pets, list) and len(disk_pets) > 0:
            merged_pets: List[Dict[str, Any]] = []
            for raw_pet in disk_pets:
                pet = deepcopy(DEFAULT_PET_DATA)
                self._deep_merge(pet, raw_pet)
                merged_pets.append(pet)
            self._pets = merged_pets
            logger.info("Loaded %d pet(s) from %s", len(self._pets), PETS_FILE)
        else:
            self._pets = [deepcopy(DEFAULT_PET_DATA)]
            logger.info("No pets file found; using default pet.")

        self._dirty = False

    def save(self) -> None:
        """Persist current settings and pet data to disk."""
        try:
            _atomic_write_json(CONFIG_FILE, self._settings)
            _atomic_write_json(PETS_FILE, self._pets)
            self._dirty = False
            logger.debug("Settings saved.")
        except Exception:
            logger.exception("Failed to save settings.")

    def _maybe_auto_save(self) -> None:
        if self._auto_save and self._dirty:
            self.save()

    # ── Generic Accessors ──────────────────────────────────────────────────

    def get(self, key: str, default: Any = None) -> Any:
        """Return a setting value.  Supports dotted keys (e.g.
        ``"hotkeys.toggle_visibility"``)."""
        parts = key.split(".")
        node: Any = self._settings
        for part in parts:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def set(self, key: str, value: Any) -> None:
        """Set a setting value.  Supports dotted keys.  Auto-saves if
        enabled."""
        parts = key.split(".")
        node = self._settings
        for part in parts[:-1]:
            if part not in node or not isinstance(node[part], dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
        self._dirty = True
        self._maybe_auto_save()

    @property
    def all_settings(self) -> Dict[str, Any]:
        """Return a *deep copy* of the full settings dict."""
        return deepcopy(self._settings)

    # ── Pet Data ───────────────────────────────────────────────────────────

    @property
    def pets(self) -> List[Dict[str, Any]]:
        """Return a deep copy of the pets list."""
        return deepcopy(self._pets)

    @property
    def active_pet_index(self) -> int:
        idx = self._settings.get("active_pet_index", 0)
        return max(0, min(idx, len(self._pets) - 1))

    @active_pet_index.setter
    def active_pet_index(self, value: int) -> None:
        self._settings["active_pet_index"] = max(0, min(value, len(self._pets) - 1))
        self._dirty = True
        self._maybe_auto_save()

    def get_pet(self, index: int | None = None) -> Dict[str, Any]:
        """Return a deep copy of the pet at *index* (default: active pet)."""
        if index is None:
            index = self.active_pet_index
        index = max(0, min(index, len(self._pets) - 1))
        return deepcopy(self._pets[index])

    def set_pet(self, data: Dict[str, Any], index: int | None = None) -> None:
        """Replace pet data at *index* (default: active pet) and auto-save."""
        if index is None:
            index = self.active_pet_index
        index = max(0, min(index, len(self._pets) - 1))
        self._pets[index] = deepcopy(data)
        self._dirty = True
        self._maybe_auto_save()

    def update_pet(self, updates: Dict[str, Any], index: int | None = None) -> None:
        """Merge *updates* into the pet at *index* (default: active)."""
        if index is None:
            index = self.active_pet_index
        index = max(0, min(index, len(self._pets) - 1))
        self._deep_merge(self._pets[index], updates)
        self._dirty = True
        self._maybe_auto_save()

    def add_pet(self, data: Dict[str, Any] | None = None) -> int:
        """Append a new pet (defaults merged) and return its index."""
        pet = deepcopy(DEFAULT_PET_DATA)
        if data:
            self._deep_merge(pet, data)
        self._pets.append(pet)
        new_index = len(self._pets) - 1
        self._dirty = True
        self._maybe_auto_save()
        return new_index

    def remove_pet(self, index: int) -> bool:
        """Remove pet at *index*.  Returns ``False`` if only one pet remains
        (deletion disallowed) or index is out of range."""
        if len(self._pets) <= 1 or index < 0 or index >= len(self._pets):
            return False
        self._pets.pop(index)
        # Adjust active index if needed
        if self.active_pet_index >= len(self._pets):
            self._settings["active_pet_index"] = len(self._pets) - 1
        self._dirty = True
        self._maybe_auto_save()
        return True

    # ── Save Slots ─────────────────────────────────────────────────────────

    def save_to_slot(self, slot_name: str) -> Path:
        """Snapshot current state to a named save slot."""
        _ensure_dirs()
        slot_dir = SAVES_DIR / slot_name
        slot_dir.mkdir(parents=True, exist_ok=True)
        _atomic_write_json(slot_dir / "config.json", self._settings)
        _atomic_write_json(slot_dir / "pets.json", self._pets)
        logger.info("Saved to slot '%s'", slot_name)
        return slot_dir

    def load_from_slot(self, slot_name: str) -> bool:
        """Restore state from a named save slot.  Returns ``True`` on
        success."""
        slot_dir = SAVES_DIR / slot_name
        if not slot_dir.is_dir():
            logger.warning("Save slot '%s' not found.", slot_name)
            return False
        disk_settings = _load_json(slot_dir / "config.json")
        disk_pets = _load_json(slot_dir / "pets.json")
        if disk_settings is not None:
            merged = deepcopy(DEFAULT_SETTINGS)
            self._deep_merge(merged, disk_settings)
            self._settings = merged
        if disk_pets is not None and isinstance(disk_pets, list):
            self._pets = disk_pets
        self._dirty = True
        self._maybe_auto_save()
        logger.info("Loaded from slot '%s'", slot_name)
        return True

    def list_slots(self) -> List[str]:
        """Return names of available save slots."""
        _ensure_dirs()
        return sorted(
            d.name for d in SAVES_DIR.iterdir() if d.is_dir()
        )

    # ── Auto-Save Control ──────────────────────────────────────────────────

    @property
    def auto_save_enabled(self) -> bool:
        return self._auto_save

    @auto_save_enabled.setter
    def auto_save_enabled(self, value: bool) -> None:
        self._auto_save = value
        if value and self._dirty:
            self.save()

    # ── Internal Helpers ───────────────────────────────────────────────────

    @staticmethod
    def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> None:
        """Recursively merge *override* into *base* in-place."""
        for key, value in override.items():
            if (
                key in base
                and isinstance(base[key], dict)
                and isinstance(value, dict)
            ):
                SettingsManager._deep_merge(base[key], value)
            else:
                base[key] = deepcopy(value)

    def __repr__(self) -> str:
        return (
            f"<SettingsManager pets={len(self._pets)} "
            f"dirty={self._dirty} auto_save={self._auto_save}>"
        )
