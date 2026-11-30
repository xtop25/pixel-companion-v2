"""
Pixel Companion V2 — Habitat Renderer
=====================================
Pixel-art renderer for Aquarium, Room, and Garden environments
and all interactive/decorative items inside them.
"""

from __future__ import annotations

import math
from typing import Dict

from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen

from habitat.habitat_data import DecorationItem, HabitatData


def _px_rect(p: QPainter, x: float, y: float, w: float, h: float, color: str | QColor) -> None:
    p.fillRect(QRect(int(x), int(y), max(1, int(w)), max(1, int(h))), QColor(color))


class HabitatRenderer:
    """Stateless pixel-art renderer for habitat backgrounds and decorations."""

    @classmethod
    def render(cls, painter: QPainter, habitat: HabitatData, frame: int) -> None:
        htype = (habitat.habitat_type or "ROOM").upper()
        if htype == "AQUARIUM":
            cls.render_aquarium(painter, habitat, frame)
        elif htype == "GARDEN":
            cls.render_garden(painter, habitat, frame)
        else:
            cls.render_room(painter, habitat, frame)

    @classmethod
    def render_aquarium(cls, p: QPainter, h: HabitatData, frame: int) -> None:
        w, ht = int(h.width), int(h.height)
        bg = QColor(h.background_color or "#1a5276")
        grad = QLinearGradient(0, 0, 0, ht)
        grad.setColorAt(0.0, bg.lighter(135))
        grad.setColorAt(0.7, bg)
        grad.setColorAt(1.0, bg.darker(140))
        p.fillRect(0, 0, w, ht, grad)

        # Animated water surface ripples at top
        ripple_color = QColor(190, 235, 255, 140)
        for rx in range(0, w, 16):
            ry = 6 + int(math.sin(frame * 0.15 + rx * 0.1) * 2)
            _px_rect(p, rx, ry, 10, 3, ripple_color)

        # Light rays
        ray_col = QColor(200, 245, 255, 22)
        for i in range(3):
            rx = int(w * (0.2 + i * 0.3))
            _px_rect(p, rx, 10, 18, ht - 40, ray_col)

        # Decorations sorted by layer
        for item in sorted(h.decorations, key=lambda d: d.layer):
            cls.render_decoration(p, item, frame, h)

        # Glass tank frame
        p.setPen(QPen(QColor(180, 230, 255, 180), 4))
        p.setBrush(Qt.NoBrush)
        p.drawRect(2, 2, w - 4, ht - 4)

    @classmethod
    def render_room(cls, p: QPainter, h: HabitatData, frame: int) -> None:
        w, ht = int(h.width), int(h.height)
        bg = QColor(h.background_color or "#f5e6d0")
        p.fillRect(0, 0, w, ht, bg)

        # Baseboard trim
        floor_y = int(ht * 0.78)
        _px_rect(p, 0, floor_y - 6, w, 6, "#8c6239")

        # Decorations sorted by layer
        for item in sorted(h.decorations, key=lambda d: d.layer):
            cls.render_decoration(p, item, frame, h)

        # Cozy wooden frame
        p.setPen(QPen(QColor("#6d4c32"), 4))
        p.setBrush(Qt.NoBrush)
        p.drawRect(2, 2, w - 4, ht - 4)

    @classmethod
    def render_garden(cls, p: QPainter, h: HabitatData, frame: int) -> None:
        w, ht = int(h.width), int(h.height)
        bg = QColor(h.background_color or "#87CEEB")
        grad = QLinearGradient(0, 0, 0, ht)
        grad.setColorAt(0.0, bg.lighter(115))
        grad.setColorAt(0.7, bg)
        grad.setColorAt(1.0, "#b8e6b8")
        p.fillRect(0, 0, w, ht, grad)

        # Pixel sun in top-right corner
        _px_rect(p, w - 46, 14, 24, 24, "#FFE066")
        _px_rect(p, w - 42, 18, 16, 16, "#FFF3A1")

        # Decorations sorted by layer
        for item in sorted(h.decorations, key=lambda d: d.layer):
            cls.render_decoration(p, item, frame, h)

        # Animated pixel butterfly
        bx = int((w * 0.5) + math.sin(frame * 0.06) * (w * 0.28))
        by = int((ht * 0.45) + math.cos(frame * 0.11) * 24)
        wing_h = 4 if (frame // 3) % 2 == 0 else 2
        _px_rect(p, bx - 3, by, 3, wing_h, "#FF85B3")
        _px_rect(p, bx + 1, by, 3, wing_h, "#FF85B3")
        _px_rect(p, bx, by, 1, 4, "#332233")

        # Garden border
        p.setPen(QPen(QColor("#4a7a3a"), 4))
        p.setBrush(Qt.NoBrush)
        p.drawRect(2, 2, w - 4, ht - 4)

    @classmethod
    def render_decoration(
        cls, p: QPainter, item: DecorationItem, frame: int, habitat: HabitatData
    ) -> None:
        t = item.item_type.lower()
        x, y, w, h = item.x, item.y, item.width, item.height
        col = QColor(item.color)
        dark = col.darker(140)
        light = col.lighter(130)

        if t == "sand":
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x, y, w, 6, light)
            for sx in range(int(x) + 12, int(x + w) - 12, 28):
                _px_rect(p, sx, y + 12, 4, 4, dark)

        elif t == "rock":
            _px_rect(p, x + 4, y, w - 8, h, col)
            _px_rect(p, x, y + 4, w, h - 4, col)
            _px_rect(p, x + 4, y + 2, w - 12, 4, light)
            _px_rect(p, x + 2, y + h - 4, w - 4, 4, dark)

        elif t == "pebble":
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x + 1, y + 1, max(2, w // 2), 2, light)

        elif t == "plant":
            sway = int(math.sin(frame * 0.12 + x * 0.05) * 3)
            seg_h = max(6, int(h // 6))
            for i in range(6):
                sy = y + h - (i + 1) * seg_h
                sx = x + (sway * i // 5)
                c = light if i % 2 == 0 else col
                _px_rect(p, sx + 4, sy, max(6, w - 8), seg_h, c)
                _px_rect(p, sx, sy + 2, 4, seg_h - 2, dark)

        elif t == "coral":
            _px_rect(p, x + w * 0.35, y + h * 0.3, w * 0.3, h * 0.7, col)
            _px_rect(p, x, y + h * 0.1, w * 0.35, h * 0.5, light)
            _px_rect(p, x + w * 0.65, y, w * 0.35, h * 0.6, col)

        elif t == "bubble_source":
            _px_rect(p, x - 4, y + 4, 16, 8, "#556677")
            for i in range(4):
                by = y - ((frame * 3 + i * 48) % max(40, int(y)))
                bx = x + math.sin(frame * 0.15 + i) * 6
                _px_rect(p, bx, by, 5, 5, QColor(210, 245, 255, 190))
                _px_rect(p, bx + 1, by + 1, 2, 2, "#ffffff")

        elif t == "wood_floor":
            _px_rect(p, x, y, w, h, col)
            for py in range(int(y), int(y + h), 16):
                _px_rect(p, x, py, w, 2, dark)
            for px in range(int(x) + 20, int(x + w), 48):
                _px_rect(p, px, y, 2, h, dark)

        elif t == "wall":
            _px_rect(p, x, y, w, h, col)
            for px in range(int(x), int(x + w), 32):
                _px_rect(p, px, y, 2, h, QColor(0, 0, 0, 12))

        elif t == "window":
            _px_rect(p, x - 4, y - 4, w + 8, h + 8, "#8c6239")
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x + w // 2 - 2, y, 4, h, "#8c6239")
            _px_rect(p, x, y + h // 2 - 2, w, 4, "#8c6239")
            _px_rect(p, x + 6, y + 6, 12, 4, "#ffffff")

        elif t == "curtain":
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x + 4, y, 4, h, dark)

        elif t == "pet_bed":
            _px_rect(p, x, y + 8, w, h - 8, dark)
            _px_rect(p, x + 4, y + 4, w - 8, h - 8, col)
            _px_rect(p, x + 10, y + 8, w - 20, h - 16, light)

        elif t in ("food_bowl", "water_bowl"):
            _px_rect(p, x, y + 4, w, h - 4, col)
            _px_rect(p, x + 2, y + 2, w - 4, 4, light)
            fill = "#c87832" if t == "food_bowl" else "#55aaff"
            _px_rect(p, x + 4, y + 4, w - 8, 4, fill)

        elif t == "toy":
            _px_rect(p, x + 2, y, w - 4, h, col)
            _px_rect(p, x, y + 2, w, h - 4, col)
            _px_rect(p, x + 3, y + 3, 4, 4, light)

        elif t == "rug":
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x + 6, y + 6, w - 12, h - 12, light)
            _px_rect(p, x + 12, y + 12, w - 24, h - 24, dark)

        elif t == "grass":
            _px_rect(p, x, y, w, h, col)
            _px_rect(p, x, y, w, 6, light)
            for gx in range(int(x) + 8, int(x + w) - 8, 18):
                _px_rect(p, gx, y - 4, 3, 6, light)
                _px_rect(p, gx + 5, y - 2, 2, 4, col)

        elif t == "fence":
            if w > h:
                _px_rect(p, x, y, w, h, col)
            else:
                _px_rect(p, x, y, w, h, col)
                _px_rect(p, x + 2, y - 4, w - 4, 4, light)

        elif t == "flower":
            sway = int(math.sin(frame * 0.1 + x * 0.05) * 2)
            _px_rect(p, x + 4, y + 8, 3, h - 8, "#3a8a3a")
            _px_rect(p, x + sway, y, 11, 10, col)
            _px_rect(p, x + 3 + sway, y + 3, 5, 4, "#FFE066")

        elif t == "bush":
            _px_rect(p, x + 6, y, w - 12, h, col)
            _px_rect(p, x, y + 6, w, h - 6, col)
            _px_rect(p, x + 8, y + 4, w - 20, 6, light)

        elif t == "cloud":
            cx = (x + frame * 0.25) % max(100, habitat.width)
            _px_rect(p, cx, y + 6, w, h - 6, col)
            _px_rect(p, cx + 8, y, w - 16, h, col)

        elif t == "path":
            _px_rect(p, x, y, w, h, col)
            for py in range(int(y) + 8, int(y + h) - 8, 22):
                _px_rect(p, x + 8, py, w - 16, 12, light)
