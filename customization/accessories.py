"""
Pixel Companion V2 — Pixel-Art Accessories System
=================================================
Uses per-species and per-animation-frame anchor points from
SpriteGenerator so hats, glasses, bows, collars, and wings sit snugly
on each creature's head/eyes/neck without floating.
"""

from __future__ import annotations

from typing import Dict

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QPainter

from animation.sprite_generator import get_accessory_anchor


ACCESSORIES: Dict[str, Dict[str, str]] = {
    "tiny_crown": {"name": "Tiny Crown", "category": "hat", "icon": "👑"},
    "red_bow": {"name": "Red Bow", "category": "bow", "icon": "🎀"},
    "glasses": {"name": "Round Glasses", "category": "glasses", "icon": "👓"},
    "top_hat": {"name": "Top Hat", "category": "hat", "icon": "🎩"},
    "flower": {"name": "Daisy Flower", "category": "head", "icon": "🌼"},
    "bandana": {"name": "Cozy Bandana", "category": "collar", "icon": "🧣"},
    "angel_wings": {"name": "Angel Wings", "category": "wings", "icon": "🪽"},
    "devil_horns": {"name": "Devil Horns", "category": "hat", "icon": "😈"},
    "party_hat": {"name": "Party Hat", "category": "hat", "icon": "🥳"},
    "star_clip": {"name": "Star Clip", "category": "head", "icon": "⭐"},
}


class AccessoryRenderer:
    """Draws pixel-art accessories anchored to the pet's live pose."""

    @staticmethod
    def render(
        painter: QPainter,
        accessory_id: str,
        x: int,
        y: int,
        size: int,
        flipped: bool = False,
        pet_type: str = "CAT",
        state: str = "idle",
        frame: int = 0,
    ) -> None:
        if accessory_id not in ACCESSORIES:
            return

        u = max(1.0, size / 32.0)
        anc = get_accessory_anchor(pet_type, state, frame)
        cx = anc["head_cx"]
        hat_y = anc["hat_y"]
        eye_y = anc["eye_y"]
        neck_y = anc["neck_y"]
        wx = anc["wing_x"]
        wy = anc["wing_y"]

        def px(gx: float, gy: float, gw: float, gh: float, color: str) -> None:
            rx = (32 - gx - gw) if flipped else gx
            painter.fillRect(
                QRect(int(x + rx * u), int(y + gy * u), max(1, int(gw * u)), max(1, int(gh * u))),
                QColor(color),
            )

        if accessory_id == "tiny_crown":
            # Sits directly on hat_y
            px(cx - 4, hat_y - 2, 8, 2, "#E8A820")
            px(cx - 4, hat_y - 4, 2, 2, "#FFD94A")
            px(cx - 1, hat_y - 5, 2, 3, "#FFD94A")
            px(cx + 2, hat_y - 4, 2, 2, "#FFD94A")
            px(cx - 1, hat_y - 2, 2, 1, "#E84060")

        elif accessory_id == "top_hat":
            px(cx - 5, hat_y - 1, 10, 1, "#1E1B24")
            px(cx - 3, hat_y - 5, 6, 4, "#2E2938")
            px(cx - 3, hat_y - 2, 6, 1, "#D84050")

        elif accessory_id == "party_hat":
            px(cx - 3, hat_y - 1, 6, 1, "#4499EE")
            px(cx - 2, hat_y - 3, 4, 2, "#FF66AA")
            px(cx - 1, hat_y - 5, 2, 2, "#55CC88")
            px(cx - 1, hat_y - 6, 2, 1, "#FFD94A")

        elif accessory_id == "devil_horns":
            px(cx - 5, hat_y - 2, 2, 2, "#D83038")
            px(cx - 6, hat_y - 3, 2, 2, "#FF5058")
            px(cx + 3, hat_y - 2, 2, 2, "#D83038")
            px(cx + 4, hat_y - 3, 2, 2, "#FF5058")

        elif accessory_id == "red_bow":
            bx = cx + 2
            by = hat_y - 1
            px(bx - 2, by, 2, 2, "#E8384F")
            px(bx + 2, by, 2, 2, "#E8384F")
            px(bx, by, 2, 2, "#B82035")
            px(bx - 1, by + 2, 1, 1, "#E8384F")
            px(bx + 2, by + 2, 1, 1, "#E8384F")

        elif accessory_id == "flower":
            fx = cx + 2
            fy = hat_y - 2
            px(fx, fy + 1, 4, 2, "#FFF6D6")
            px(fx + 1, fy, 2, 4, "#FFF6D6")
            px(fx + 1, fy + 1, 2, 2, "#FFB830")

        elif accessory_id == "star_clip":
            sx = cx + 2
            sy = hat_y
            px(sx, sy + 1, 3, 1, "#FFD94A")
            px(sx + 1, sy, 1, 3, "#FFD94A")

        elif accessory_id == "glasses":
            px(cx - 5, eye_y - 1, 4, 3, "#2A2430")
            px(cx + 1, eye_y - 1, 4, 3, "#2A2430")
            px(cx - 4, eye_y, 2, 1, "#90D8FF")
            px(cx + 2, eye_y, 2, 1, "#90D8FF")
            px(cx - 1, eye_y, 2, 1, "#2A2430")

        elif accessory_id == "bandana":
            px(cx - 4, neck_y, 8, 2, "#E04848")
            px(cx - 2, neck_y + 2, 4, 1, "#C03030")
            px(cx - 1, neck_y + 3, 2, 1, "#C03030")

        elif accessory_id == "angel_wings":
            px(wx, wy - 2, 4, 2, "#FFFFFF")
            px(wx + 1, wy, 4, 2, "#E6F0FF")
            px(wx, wy + 2, 3, 2, "#FFFFFF")
