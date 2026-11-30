"""
color_palette.py — Colour palette presets for every pet species.

Each palette is a dict with keys: primary, secondary, outline, accent, eye.
The ``ColorPalette`` helper class provides look-up and custom palette creation.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# Default palette data  (pet_type → { preset_name → colour dict })
# ---------------------------------------------------------------------------

DEFAULT_PALETTES: dict[str, dict[str, dict[str, str]]] = {
    "CAT": {
        "Orange Tabby": {
            "primary": "#e9a15b",
            "secondary": "#c4813e",
            "outline": "#8a5a28",
            "accent": "#d9828b",
            "eye": "#302a2a",
        },
        "Black Cat": {
            "primary": "#3a3a3a",
            "secondary": "#2a2a2a",
            "outline": "#1a1a1a",
            "accent": "#d9828b",
            "eye": "#44aa44",
        },
        "White Cat": {
            "primary": "#f0ede8",
            "secondary": "#d8d4cf",
            "outline": "#a09890",
            "accent": "#d9828b",
            "eye": "#4488cc",
        },
        "Gray Cat": {
            "primary": "#8a8a8a",
            "secondary": "#707070",
            "outline": "#505050",
            "accent": "#d9828b",
            "eye": "#ddcc44",
        },
        "Calico": {
            "primary": "#e9a15b",
            "secondary": "#f0ede8",
            "outline": "#8a5a28",
            "accent": "#3a3a3a",
            "eye": "#44aa44",
        },
    },
    "FISH": {
        "Goldfish": {
            "primary": "#ff9933",
            "secondary": "#ffcc66",
            "outline": "#cc6600",
            "accent": "#ffee99",
            "eye": "#1a1a2a",
        },
        "Blue Tang": {
            "primary": "#3366cc",
            "secondary": "#4488ee",
            "outline": "#224488",
            "accent": "#ffdd44",
            "eye": "#1a1a2a",
        },
        "Clownfish": {
            "primary": "#ff6633",
            "secondary": "#ffffff",
            "outline": "#cc4411",
            "accent": "#ffaa33",
            "eye": "#1a1a2a",
        },
        "Betta": {
            "primary": "#8833cc",
            "secondary": "#aa55ee",
            "outline": "#6622aa",
            "accent": "#ff44aa",
            "eye": "#1a1a2a",
        },
    },
    "BUNNY": {
        "White Bunny": {
            "primary": "#f0ede8",
            "secondary": "#e0dcd8",
            "outline": "#a09890",
            "accent": "#ffaaaa",
            "eye": "#cc4466",
        },
        "Brown Bunny": {
            "primary": "#a0785a",
            "secondary": "#c09070",
            "outline": "#705030",
            "accent": "#ffaaaa",
            "eye": "#302a2a",
        },
        "Gray Bunny": {
            "primary": "#9090a0",
            "secondary": "#b0b0c0",
            "outline": "#606070",
            "accent": "#ffaaaa",
            "eye": "#302a2a",
        },
        "Black Bunny": {
            "primary": "#3a3a40",
            "secondary": "#4a4a50",
            "outline": "#2a2a2a",
            "accent": "#ffaaaa",
            "eye": "#aa3333",
        },
    },
    "DOG": {
        "Golden": {
            "primary": "#d4a84b",
            "secondary": "#c09030",
            "outline": "#8a6020",
            "accent": "#d9828b",
            "eye": "#302a2a",
        },
        "Dalmatian": {
            "primary": "#f0ede8",
            "secondary": "#3a3a3a",
            "outline": "#505050",
            "accent": "#d9828b",
            "eye": "#302a2a",
        },
        "Husky": {
            "primary": "#8a9aaa",
            "secondary": "#f0ede8",
            "outline": "#506070",
            "accent": "#d9828b",
            "eye": "#4488cc",
        },
        "Corgi": {
            "primary": "#e0a040",
            "secondary": "#f0ede8",
            "outline": "#a07020",
            "accent": "#d9828b",
            "eye": "#302a2a",
        },
    },
    "SLIME": {
        "Green Slime": {
            "primary": "#66cc66",
            "secondary": "#88ee88",
            "outline": "#338833",
            "accent": "#aaffaa",
            "eye": "#1a2a1a",
        },
        "Blue Slime": {
            "primary": "#6688ee",
            "secondary": "#88aaff",
            "outline": "#3355aa",
            "accent": "#aaccff",
            "eye": "#1a1a3a",
        },
        "Pink Slime": {
            "primary": "#ee88aa",
            "secondary": "#ffaacc",
            "outline": "#aa5577",
            "accent": "#ffccdd",
            "eye": "#3a1a2a",
        },
        "Gold Slime": {
            "primary": "#eecc44",
            "secondary": "#ffee88",
            "outline": "#aa8822",
            "accent": "#ffff99",
            "eye": "#3a2a1a",
        },
    },
    "BIRD": {
        "Blue Jay": {
            "primary": "#4488cc",
            "secondary": "#6699dd",
            "outline": "#2266aa",
            "accent": "#f0ede8",
            "eye": "#1a1a2a",
        },
        "Cardinal": {
            "primary": "#cc3333",
            "secondary": "#dd5555",
            "outline": "#882222",
            "accent": "#ffcc44",
            "eye": "#1a1a2a",
        },
        "Canary": {
            "primary": "#eecc44",
            "secondary": "#ffee88",
            "outline": "#aa8822",
            "accent": "#ffaa33",
            "eye": "#1a1a2a",
        },
        "Robin": {
            "primary": "#885544",
            "secondary": "#ee6633",
            "outline": "#553322",
            "accent": "#f0ede8",
            "eye": "#1a1a2a",
        },
    },
    "FOX": {
        "Red Fox": {
            "primary": "#e86a28",
            "secondary": "#fff3e0",
            "outline": "#4d2310",
            "accent": "#3a241a",
            "eye": "#221814",
        },
        "Arctic Fox": {
            "primary": "#f2f6fa",
            "secondary": "#d8e4f0",
            "outline": "#6e8299",
            "accent": "#9eb4cc",
            "eye": "#3a6ea5",
        },
        "Fennec": {
            "primary": "#f0c888",
            "secondary": "#fff6e0",
            "outline": "#8a6838",
            "accent": "#e09878",
            "eye": "#2c221c",
        },
    },
    "FROG": {
        "Leaf Frog": {
            "primary": "#5ec24e",
            "secondary": "#c8f2a0",
            "outline": "#1f4e1c",
            "accent": "#ff8a9e",
            "eye": "#162412",
        },
        "Blue Dart": {
            "primary": "#3888e8",
            "secondary": "#99d6ff",
            "outline": "#183c78",
            "accent": "#ffdd55",
            "eye": "#121828",
        },
        "Strawberry": {
            "primary": "#ee5566",
            "secondary": "#ffc2cc",
            "outline": "#7a1c28",
            "accent": "#ffaa44",
            "eye": "#221218",
        },
    },
    "PENGUIN": {
        "Emperor": {
            "primary": "#333b4d",
            "secondary": "#f4f7fa",
            "outline": "#1b202c",
            "accent": "#ffb338",
            "eye": "#151820",
        },
        "Blue Chick": {
            "primary": "#6888b8",
            "secondary": "#f0f4fa",
            "outline": "#304464",
            "accent": "#ffc04d",
            "eye": "#1a2030",
        },
    },
    "DRAGON": {
        "Amethyst": {
            "primary": "#8a4fff",
            "secondary": "#e2ccff",
            "outline": "#2e175c",
            "accent": "#ff6b6b",
            "eye": "#ffd54f",
        },
        "Emerald": {
            "primary": "#38b87c",
            "secondary": "#b8f2d0",
            "outline": "#164d34",
            "accent": "#ffb84d",
            "eye": "#ffe066",
        },
        "Crimson": {
            "primary": "#d84048",
            "secondary": "#ffd0b8",
            "outline": "#5e141a",
            "accent": "#ffaa33",
            "eye": "#fff078",
        },
    },
}


class ColorPalette:
    """Convenience wrapper around ``DEFAULT_PALETTES``."""

    @staticmethod
    def get_palettes(pet_type: str) -> dict[str, dict[str, str]]:
        """Return all preset palettes for *pet_type* (upper-case key).

        Returns an empty dict for unknown pet types.
        """
        return DEFAULT_PALETTES.get(pet_type.upper(), {})

    @staticmethod
    def get_default_palette(pet_type: str) -> dict[str, str]:
        """Return the first (default) palette for a pet type.

        Returns a generic grey palette if the type is unknown.
        """
        palettes = DEFAULT_PALETTES.get(pet_type.upper(), {})
        if palettes:
            first_key = next(iter(palettes))
            return dict(palettes[first_key])  # shallow copy
        # Fallback
        return {
            "primary": "#aaaaaa",
            "secondary": "#888888",
            "outline": "#555555",
            "accent": "#dd8888",
            "eye": "#222222",
        }

    @staticmethod
    def get_palette_by_name(pet_type: str, name: str) -> dict[str, str]:
        """Look up a specific named palette; falls back to default."""
        palettes = DEFAULT_PALETTES.get(pet_type.upper(), {})
        if name in palettes:
            return dict(palettes[name])
        return ColorPalette.get_default_palette(pet_type)

    @staticmethod
    def create_custom_palette(
        primary: str = "#aaaaaa",
        secondary: str = "#888888",
        outline: str = "#555555",
        accent: str = "#dd8888",
        eye: str = "#222222",
    ) -> dict[str, str]:
        """Build an arbitrary palette dict from explicit colours."""
        return {
            "primary": primary,
            "secondary": secondary,
            "outline": outline,
            "accent": accent,
            "eye": eye,
        }

    @staticmethod
    def list_pet_types() -> list[str]:
        """Return all supported pet type keys."""
        return list(DEFAULT_PALETTES.keys())

    @staticmethod
    def list_palette_names(pet_type: str) -> list[str]:
        """List available palette preset names for *pet_type*."""
        return list(DEFAULT_PALETTES.get(pet_type.upper(), {}).keys())
