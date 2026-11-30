"""
Pixel Companion V2 — Asset Manager
===================================
Centralized sprite & icon caching, preview generation, and memory management.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from PySide6.QtGui import QIcon, QPixmap

from animation.sprite_generator import SpriteGenerator


class AssetManager:
    """Singleton-style asset manager for cached pet sprites & tray icons."""

    _instance: Optional["AssetManager"] = None

    def __new__(cls) -> "AssetManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._preview_cache = {}
        return cls._instance

    def get_pet_sprites(
        self, pet_type: str, colors: Dict[str, str], size: int = 128
    ) -> Dict[str, List[QPixmap]]:
        return SpriteGenerator.generate_pet_sprites(pet_type, colors, size=size)

    def get_pet_preview(
        self, pet_type: str, colors: Dict[str, str], size: int = 96
    ) -> QPixmap:
        key = (pet_type.lower(), tuple(sorted((colors or {}).items())), size)
        if key not in self._preview_cache:
            sprites = self.get_pet_sprites(pet_type, colors, size=size)
            idle = sprites.get("idle", [])
            self._preview_cache[key] = idle[0] if idle else QPixmap(size, size)
        return self._preview_cache[key]

    def get_tray_icon(self, pet_type: str = "cat", colors: Optional[Dict[str, str]] = None) -> QIcon:
        pm = self.get_pet_preview(pet_type, colors or {}, size=64)
        return QIcon(pm)

    def clear_caches(self) -> None:
        self._preview_cache.clear()
        SpriteGenerator.clear_cache()
