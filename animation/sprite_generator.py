"""
Pixel Companion V2 — High-Craft Unified Pixel-Art Sprite Generator
===================================================================
Generates crisp, cohesive 32x32 pixel-art sprites for 10 companion species:
  CAT, FISH, BUNNY, DOG, SLIME, BIRD, FOX, FROG, PENGUIN, DRAGON

Every animal has a unified, gap-free silhouette (no floating heads!),
consistent dark 1px outline, expressive multi-frame animations, and
charming indie-game proportions.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap


class PixelCanvas:
    """Crisp 32x32 pixel buffer with ASCII stamp & unified outline."""

    SIZE = 32

    def __init__(self) -> None:
        self.grid: List[List[Optional[str]]] = [
            [None] * self.SIZE for _ in range(self.SIZE)
        ]

    def px(self, x: int, y: int, color: Optional[str]) -> None:
        if 0 <= x < self.SIZE and 0 <= y < self.SIZE and color is not None:
            self.grid[y][x] = color

    def rect(self, x: int, y: int, w: int, h: int, color: str) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, color)

    def stamp(self, ox: int, oy: int, rows: List[str], palette: Dict[str, str]) -> None:
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch not in (".", " "):
                    col = palette.get(ch)
                    if col:
                        self.px(ox + dx, oy + dy, col)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, color: str) -> None:
        x0 = max(0, int(math.floor(cx - rx)))
        x1 = min(self.SIZE - 1, int(math.ceil(cx + rx)))
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.SIZE - 1, int(math.ceil(cy + ry)))
        rx_sq = max(0.5, rx * rx)
        ry_sq = max(0.5, ry * ry)
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                dx = xx - cx
                dy = yy - cy
                if (dx * dx) / rx_sq + (dy * dy) / ry_sq <= 1.0:
                    self.grid[yy][xx] = color

    def add_outline(self, outline_color: str) -> None:
        """Add a consistent 1px 4-connected dark outline around all pixels."""
        to_outline: List[Tuple[int, int]] = []
        for y in range(self.SIZE):
            for x in range(self.SIZE):
                if self.grid[y][x] is None:
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if 0 <= nx < self.SIZE and 0 <= ny < self.SIZE:
                            if self.grid[ny][nx] is not None:
                                to_outline.append((x, y))
                                break
        for x, y in to_outline:
            self.grid[y][x] = outline_color

    def to_pixmap(self, target_size: int = 128) -> QPixmap:
        img = QImage(self.SIZE, self.SIZE, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        color_cache: Dict[str, int] = {}
        for y in range(self.SIZE):
            row = self.grid[y]
            for x in range(self.SIZE):
                c = row[x]
                if c is not None:
                    rgba = color_cache.get(c)
                    if rgba is None:
                        rgba = QColor(c).rgba()
                        color_cache[c] = rgba
                    img.setPixel(x, y, rgba)
        pm = QPixmap.fromImage(img)
        if target_size != self.SIZE:
            pm = pm.scaled(
                target_size,
                target_size,
                Qt.KeepAspectRatio,
                Qt.FastTransformation,
            )
        return pm


def _shade(hex_color: str, factor: float) -> str:
    c = QColor(hex_color)
    if factor < 1.0:
        c = c.darker(int(100 / max(0.1, factor)))
    else:
        c = c.lighter(int(100 * factor))
    return c.name()


def _guaranteed_dark_outline(hex_color: str) -> str:
    """Ensure every pet has a crisp, high-contrast dark outline."""
    c = QColor(hex_color)
    h, s, v, _ = c.getHsv()
    # Force low value so outline is always dark and consistent across all species
    out = QColor.fromHsv(max(0, h), min(255, max(40, s)), min(58, max(28, int(v * 0.35))))
    return out.name()


def _normalize_colors(colors: Dict[str, str]) -> Dict[str, str]:
    primary = colors.get("primary", "#F4A836")
    secondary = colors.get("secondary", _shade(primary, 1.25))
    outline = _guaranteed_dark_outline(colors.get("outline", primary))
    eye = colors.get("eye", colors.get("eye_color", "#201A24"))
    accent = colors.get("accent", "#D4762C")
    nose = colors.get("nose", "#F28C9E")
    return {
        "primary": primary,
        "secondary": secondary,
        "outline": outline,
        "eye": eye,
        "accent": accent,
        "nose": nose,
        "highlight": _shade(primary, 1.24),
        "shadow": _shade(primary, 0.78),
        "cheek": "#FF98AE",
        "white": "#FFFDF8",
        "tongue": "#FF6B8B",
        "P": primary,
        "S": secondary,
        "H": _shade(primary, 1.24),
        "D": _shade(primary, 0.78),
        "A": accent,
        "N": nose,
        "E": eye,
        "W": "#FFFDF8",
        "C": "#FF98AE",
        "O": outline,
    }


ALL_ANIMATION_STATES = [
    "idle", "idle_alt", "blink", "walk", "run", "sleep", "wake_up",
    "jump", "fall", "land", "happy", "sad", "curious", "scared",
    "petting", "eating", "playing", "grabbed", "dragged", "thrown", "dizzy",
]

FRAME_COUNTS: Dict[str, int] = {
    "idle": 4, "idle_alt": 4, "blink": 3, "walk": 6, "run": 6,
    "sleep": 4, "wake_up": 3, "jump": 4, "fall": 2, "land": 3,
    "happy": 4, "sad": 3, "curious": 3, "scared": 3, "petting": 4,
    "eating": 4, "playing": 4, "grabbed": 2, "dragged": 2, "thrown": 3, "dizzy": 4,
}


def get_accessory_anchor(pet_type: str, state: str = "idle", frame: int = 0) -> Dict[str, int]:
    return {"head_cx": 15, "hat_y": 8, "eye_y": 13, "neck_y": 18, "wing_x": 20, "wing_y": 16}


def _draw_eyes(
    c: PixelCanvas, lx: int, rx: int, y: int, state: str, frame: int, col: Dict[str, str]
) -> None:
    eye, white = col["eye"], col["white"]

    if state in ("sleep", "petting") or (state == "blink" and frame == 1) or (state == "wake_up" and frame == 0):
        c.rect(lx, y + 1, 2, 1, eye)
        c.rect(rx, y + 1, 2, 1, eye)
        return

    if state in ("happy", "playing") and frame % 2 == 1:
        c.px(lx, y + 1, eye); c.px(lx + 1, y, eye)
        c.px(rx, y + 1, eye); c.px(rx + 1, y, eye)
        return

    if state == "dizzy":
        if frame % 2 == 0:
            c.px(lx, y, eye); c.px(lx + 1, y + 1, eye)
            c.px(rx + 1, y, eye); c.px(rx, y + 1, eye)
        else:
            c.px(lx + 1, y, eye); c.px(lx, y + 1, eye)
            c.px(rx, y, eye); c.px(rx + 1, y + 1, eye)
        return

    if state in ("scared", "grabbed", "thrown"):
        c.rect(lx, y - 1, 2, 3, white); c.px(lx, y, eye)
        c.rect(rx, y - 1, 2, 3, white); c.px(rx, y, eye)
        return

    if state == "sad":
        c.rect(lx, y + 1, 2, 1, eye)
        c.rect(rx, y + 1, 2, 1, eye)
        if frame % 2 == 1:
            c.px(lx, y + 2, "#7FD4FF")
        return

    c.rect(lx, y, 2, 2, eye)
    c.rect(rx, y, 2, 2, eye)
    c.px(lx, y, white)
    c.px(rx, y, white)


def _draw_dizzy_stars(c: PixelCanvas, frame: int, cx: int, y: int) -> None:
    offsets = [(-5, 0), (0, -1), (5, 0), (0, 1)]
    for idx, color in ((frame % 4, "#FFD94A"), ((frame + 2) % 4, "#FFF29C")):
        ox, oy = offsets[idx]
        c.px(cx + ox, y + oy, color)
        c.px(cx + ox + 1, y + oy, color)


def _bounce_y(state: str, frame: int) -> int:
    if state in ("idle", "idle_alt"):
        return 1 if frame in (1, 2) else 0
    if state == "walk":
        return -1 if frame in (1, 4) else 0
    if state == "run":
        return -2 if frame in (1, 2, 4, 5) else 0
    if state == "jump":
        return [1, -2, -4, -3][frame % 4]
    if state == "fall":
        return -2 + (frame % 2)
    if state == "land":
        return 2
    if state in ("happy", "playing"):
        return -2 if frame % 2 == 1 else 0
    if state == "sleep":
        return 3
    if state in ("grabbed", "dragged"):
        return -1
    return 0


# ---------------------------------------------------------------------------
# Unified Animal Silhouettes (32x32, facing left, ZERO neck gaps!)
# ---------------------------------------------------------------------------

def _draw_cat(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Cute 3/4 side-profile kitty with pointy ears, plump body, 4 paws & S-tail."""
    if state == "sleep":
        c.stamp(7, 17, [
            ".NA......AN....",
            ".PPA....APP....",
            ".PPPPPPPPPP....",
            "PPPHHHHHHPPPPP.",
            "PPPPPPPPPPPPPPP",
            "PPSSPPPPPPPPPAA",
            ".PPPPPPPPPPPPP.",
            "..SSSSSSSSSSS..",
        ], col)
        c.rect(10, 21, 2, 1, col["eye"])
        c.rect(14, 21, 2, 1, col["eye"])
        return

    by = _bounce_y(state, frame)
    cy = 12 + by

    # Ears + round head + neck + quadruped torso (100% connected, facing left)
    c.stamp(6, cy, [
        "..NA.....AN.......",
        "..PPA...APP.......",
        "..PPPPPPPPP.......",
        ".PHHHAAAHHHP......",
        ".PPPPPPPPPPP......",
        ".PPPPPPPPPPPP.....",
        ".PPPPNPNPPPPP.....",
        "..PPPPPPPPPPPPP...",
        "...PPPPPPPPPPPPP..",
        "...PPPPSSSSPPPPP..",
        "...PPPPSSSSPPPPP..",
        "...PPPPPPPPPPPPP..",
    ], col)

    # 4 distinct animated paws
    step = [-1, 0, 1, 1, 0, -1][frame % 6] if state in ("walk", "run") else 0
    if state in ("grabbed", "fall", "thrown"):
        c.rect(9, cy + 12, 2, 3, col["secondary"])
        c.rect(12, cy + 12, 2, 3, col["primary"])
        c.rect(17, cy + 12, 2, 3, col["secondary"])
        c.rect(20, cy + 12, 2, 3, col["primary"])
    else:
        c.rect(9 + step, cy + 12, 2, 3, col["secondary"])
        c.rect(12 - step, cy + 12, 2, 3, col["primary"])
        c.rect(17 + step, cy + 12, 2, 3, col["secondary"])
        c.rect(20 - step, cy + 12, 2, 3, col["primary"])

    # Graceful S-curved tail on right
    tw = [0, -1, -1, 0, 1, 1][frame % 6]
    if state in ("scared", "grabbed"):
        c.stamp(22, cy + 4, ["AA", "PP", "PP", "PP", "PP", "PP"], col)
    else:
        c.px(22, cy + 9, col["primary"])
        c.px(23, cy + 8 + tw, col["primary"])
        c.px(24, cy + 7 + tw, col["primary"])
        c.px(25, cy + 6 + tw, col["primary"])
        c.px(25, cy + 5 + tw, col["accent"])
        c.px(24, cy + 4 + tw, col["accent"])

    # Cute rosy cheeks & eyes
    c.px(7, cy + 5, col["cheek"])
    c.px(15, cy + 5, col["cheek"])
    if state == "eating" and frame % 2 == 1:
        c.rect(11, cy + 6, 2, 2, col["tongue"])
    _draw_eyes(c, 8, 13, cy + 3, state, frame, col)
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 12, cy - 2)


def _draw_fox(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Clean, cute pixel fox facing left with dark socks & bushy white-tipped tail."""
    if state == "sleep":
        c.stamp(7, 21, [
            ".AA.......AA....",
            ".PPA.....APP....",
            ".PPPPPPPPPPP....",
            "OPPHHHHHHPPPPSS.",
            ".PPPPPPPPPPPSSS.",
            "..SSSSSSSSSSSS..",
        ], col)
        c.rect(10, 24, 2, 1, col["eye"])
        c.rect(14, 24, 2, 1, col["eye"])
        return

    by = _bounce_y(state, frame)
    cy = 13 + by

    # Clean solid orange fox head & body (NO weird white chest patches!), white ONLY on tail tip
    c.stamp(5, cy, [
        "...AA.....AA.......",
        "...PPA...APP.......",
        "...PPPPPPPPP.......",
        "..PHHHHHHHHHP......",
        "..PPPPPPPPPPP......",
        "OPPPPPPPPPPPPP.....",
        ".PPPPPPPPPPPPP.....",
        "..PPPPPPPPPPPPP....",
        "..PPPPPPPPPPPPPP...",
        "...PPPPPPPPPPPPP...",
        "...PPPPPPPPPPPPP...",
    ], col)

    # 4 dark-socked fox paws
    step = [-1, 0, 1, 1, 0, -1][frame % 6] if state in ("walk", "run") else 0
    c.rect(9 + step, cy + 11, 2, 3, col["accent"])
    c.rect(12 - step, cy + 11, 2, 3, col["accent"])
    c.rect(17 + step, cy + 11, 2, 3, col["accent"])
    c.rect(20 - step, cy + 11, 2, 3, col["accent"])

    # Big fluffy white-tipped tail
    tw = [0, -1, -1, 0, 1, 1][frame % 6]
    c.stamp(21, cy + 5 + tw, [
        "...SSS",
        "..SSSS",
        ".PPSSS",
        "PPPPP.",
        "PPPP..",
        "PP....",
    ], col)

    _draw_eyes(c, 8, 12, cy + 3, state, frame, col)
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 12, cy - 2)


def _draw_dog(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Unmistakable floppy-eared puppy facing left with snout, collar & wagging tail."""
    if state == "sleep":
        c.stamp(7, 22, [
            "..PPPPPPPPP....",
            ".APPHHHHHHPA...",
            "AAPPPPPPPPPAA..",
            "OPSSPPPPPPPPPP.",
            "..SSSSSSSSSSS..",
        ], col)
        c.rect(10, 24, 2, 1, col["eye"])
        c.rect(14, 24, 2, 1, col["eye"])
        return

    by = _bounce_y(state, frame)
    cy = 15 + by
    ear_up = -1 if state in ("happy", "curious", "scared") else 0

    # Puppy head with snout to the left + body + red/coral collar (bottom at y = 27)
    c.stamp(5, cy, [
        "...PPPPPPPPP.......",
        "..PHHHHHHHHHP......",
        "..PPPPPPPPPPP......",
        "OSSSPPPPPPPPPP.....",
        ".SSSPPPPPPPPPP.....",
        "...AAAPPPPPPPPPP...",
        "...PPPPPPPPPPPPP...",
        "...SSPPPPPPPPPPP...",
        "...PPPPPPPPPPPPP...",
    ], col)
    # Dark puppy nose on left tip of snout
    c.px(5, cy + 3, col["outline"])

    # Distinct floppy puppy ears hanging down on sides of head
    c.rect(15, cy + 1 + ear_up, 2, 4, col["accent"])
    c.rect(16, cy + 2 + ear_up, 1, 3, col["accent"])

    # 4 sturdy paws
    step = [-1, 0, 1, 1, 0, -1][frame % 6] if state in ("walk", "run") else 0
    c.rect(9 + step, cy + 9, 2, 3, col["secondary"])
    c.rect(12 - step, cy + 9, 2, 3, col["primary"])
    c.rect(17 + step, cy + 9, 2, 3, col["secondary"])
    c.rect(20 - step, cy + 9, 2, 3, col["primary"])

    # Wagging puppy tail
    wag = [-1, 0, 1, 0][frame % 4]
    c.stamp(21, cy + 4 + wag, [
        ".PP",
        "PP.",
        "P..",
    ], col)

    # Happy pink tongue
    if state in ("happy", "playing", "petting", "run", "idle_alt") and (frame % 2 == 0 or state != "idle_alt"):
        c.rect(7, cy + 5, 2, 2, col["tongue"])

    _draw_eyes(c, 9, 13, cy + 2, state, frame, col)
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 12, cy - 3)


def _draw_bunny(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Super cute round chibi bunny with soft curved ears, tiny nose & neat paws."""
    hop = 0
    if state in ("walk", "run", "playing", "happy"):
        hop = [0, -2, -4, -2, 0, 0][frame % 6]
    elif state == "jump":
        hop = [1, -3, -5, -3][frame % 4]
    elif state == "fall":
        hop = -2
    elif state == "land":
        hop = 2
    elif state == "idle":
        hop = 1 if frame == 2 else 0
    elif state == "sleep":
        hop = 3

    ear_flop = 2 if state in ("sad", "sleep") else (1 if hop < -2 else 0)
    twitch = 1 if (state == "idle_alt" and frame == 2) else 0
    cy = 16 + hop

    # Soft rounded bunny ears
    c.stamp(11, cy - 5 + ear_flop, [
        ".P.",
        "PAP",
        "PAP",
        "PAP",
        "PPP",
    ], col)
    c.stamp(17, cy - 5 + ear_flop + twitch, [
        ".P.",
        "PAP",
        "PAP",
        "PAP",
        "PPP",
    ], col)

    # Clean, symmetric, round chibi bunny head + plump body + little cotton tail
    c.stamp(9, cy, [
        "..PPPPPPPPP...",
        ".PHHHHHHHHHP..",
        ".PPPPPPPPPPP..",
        ".PPPPPNPPPPP..",
        "..PPPPPPPPP...",
        "..PPSSSSSPP...",
        ".PPPSSSSSPPPW.",
        ".PPPSSSSSPPPWW",
        "..PPPPPPPPP.W.",
    ], col)

    # Neat little rounded paws at bottom (not giant blocks!)
    step = [-1, 0, 1, 0, -1, 0][frame % 6] if state in ("walk", "run") else 0
    c.rect(11 + step, cy + 9, 3, 2, col["secondary"])
    c.rect(17 - step, cy + 9, 3, 2, col["secondary"])

    c.px(11, cy + 3, col["cheek"])
    c.px(19, cy + 3, col["cheek"])
    bunny_col = dict(col)
    bunny_col["eye"] = "#241E28"
    _draw_eyes(c, 12, 17, cy + 1, state, frame, bunny_col)
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 15, cy - 6)


def _draw_bird(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Clean, cute round songbird with beak, crest, and flapping wings."""
    by = _bounce_y(state, frame)
    cy = 16 + by

    # Unified bird silhouette (crest + round body + tail)
    c.stamp(8, cy - 2, [
        ".....HH........",
        "....PPPP.......",
        "..PPPPPPPP.....",
        ".PHHHHHHHHP....",
        "PPPPPPPPPPPP...",
        "SSPPPPPPPPPPAA.",
        "SSSSPPPPPPPPAA.",
        ".SSPPPPPPPPPP..",
        "..PPPPPPPPPP...",
        "...PPPPPPPP....",
    ], col)

    # Crisp golden-orange beak on the left (2px)
    c.rect(6, cy + 2, 2, 2, "#FFB830")
    if state == "eating" and frame % 2 == 1:
        c.rect(6, cy + 4, 2, 1, "#E08820")

    # Animated wing
    flying = state in ("jump", "fall", "thrown", "happy", "playing", "grabbed", "scared")
    if flying and frame % 2 == 0:
        c.stamp(13, cy - 1, [".HH.", "HHHH", "AAAA"], col)
    else:
        c.stamp(13, cy + 3, ["HHHH", "HAAA", ".AA."], col)

    # Feet (tucked in flight)
    if not flying and state != "sleep":
        step = [-1, 0, 1, 0, -1, 0][frame % 6] if state in ("walk", "run") else 0
        c.rect(11 + step, cy + 8, 1, 2, "#FFB830")
        c.rect(10 + step, cy + 10, 2, 1, "#FFB830")
        c.rect(15 - step, cy + 8, 1, 2, "#FFB830")
        c.rect(14 - step, cy + 10, 2, 1, "#FFB830")

    _draw_eyes(c, 9, 13, cy + 1, state, frame, col)
    c.px(8, cy + 4, col["cheek"])
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 13, cy - 4)


def _draw_dragon(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Clean cute chibi dragon facing left: connected wing, horns, fang, claws, smooth belly."""
    by = _bounce_y(state, frame)
    cy = 12 + by

    # Connected bat-wing rising from shoulder (always attached, never floating)
    wing_up = state in ("jump", "fall", "thrown", "happy", "playing", "grabbed") and frame % 2 == 0
    if wing_up:
        c.stamp(15, cy - 3, [
            "..AAAA..",
            ".AADAAA.",
            "AAADDAA.",
            ".AAAAA..",
            "..AAA...",
        ], col)
    else:
        c.stamp(16, cy - 1, [
            ".AAAA...",
            "AADAAA..",
            "AAADD...",
            ".AAA....",
        ], col)

    # Horns + expressive snout + smooth body + dorsal spikes + arrow tail (NO random dots!)
    c.stamp(4, cy, [
        ".....AA...AA...........",
        "......AA..AA...........",
        ".....PPPPPPPPP.........",
        "....PHHHHHHHHHP........",
        ".PPPPPPPPPPPPPP........",
        "OPPPPPPPPPPPPPP........",
        "..PPPPPPPPPPPPPP..A....",
        "...PPPPPPPPPPPPP.......",
        "...PPDDDDDPPPPPPPP.A...",
        "....PDDDDDPPPPPPPPPPPP.",
        ".....PPPPPPPPPPPPPPPAA.",
        "......PPPPPPPPPPPPPAAA.",
    ], col)
    # Nostril + cute tiny white fang
    c.px(6, cy + 4, col["accent"])
    c.px(6, cy + 6, col["white"])

    # Sturdy dragon legs with cute accent claws (bottom at y = 27)
    step = [-1, 0, 1, 0, -1, 0][frame % 6] if state in ("walk", "run") else 0
    c.rect(10 + step, cy + 12, 3, 2, col["shadow"])
    c.px(9 + step, cy + 14, col["accent"])
    c.rect(10 + step, cy + 14, 2, 1, col["shadow"])

    c.rect(16 - step, cy + 12, 3, 2, col["shadow"])
    c.px(15 - step, cy + 14, col["accent"])
    c.rect(16 - step, cy + 14, 2, 1, col["shadow"])

    dragon_col = dict(col)
    dragon_col["eye"] = "#201828"
    _draw_eyes(c, 9, 13, cy + 3, state, frame, dragon_col)
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 13, cy - 3)


def _draw_frog(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    """Round, plump, cute sitting frog with neat bottom feet (NO weird side legs!)."""
    hop = 0
    if state in ("walk", "run", "jump", "playing", "happy"):
        hop = [0, -3, -5, -3, 0, 0][frame % 6]
    elif state == "fall":
        hop = -2
    elif state == "land":
        hop = 2
    elif state == "sleep":
        hop = 3

    cy = 15 + hop
    # Big cute bulging frog eyes on top
    c.stamp(10, cy - 2, [".PP.", "PWWP", "PPPP"], col)
    c.stamp(18, cy - 2, [".PP.", "PWWP", "PPPP"], col)
    _draw_eyes(c, 11, 19, cy - 1, state, frame, col)

    # Tall plump frog body with cream belly
    puff = 1 if (state in ("idle_alt", "happy", "eating") and frame % 2 == 1) else 0
    c.stamp(9, cy + 1, [
        "..PPPPPPPPPP..",
        ".PHHHHHHHHHHP.",
        "PPPPPPPPPPPPPP",
        "PPPSSSSSSSSPPP",
        "PPSSSSSSSSSSPP",
        "PPSSSSSSSSSSPP",
        "PPSSSSSSSSSSPP",
        ".PPSSSSSSSSPP.",
        "..PPPPPPPPPP..",
    ], col)
    if puff:
        c.rect(12, cy + 6, 8, 2, col["secondary"])

    # Rosy cheeks & cute wide frog smile
    c.px(10, cy + 3, col["cheek"])
    c.px(21, cy + 3, col["cheek"])
    c.rect(13, cy + 3, 6, 1, col["outline"])

    # Neat bottom frog feet tucked right under the body
    step = [-1, 0, 1, 0, -1, 0][frame % 6] if state in ("walk", "run") else 0
    if hop < -2 or state in ("fall", "thrown"):
        c.rect(11, cy + 10, 2, 3, col["primary"])
        c.rect(19, cy + 10, 2, 3, col["primary"])
    else:
        c.rect(10 + step, cy + 10, 3, 2, col["primary"])
        c.rect(19 - step, cy + 10, 3, 2, col["primary"])

    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 16, cy - 5)


def _draw_penguin(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    by = _bounce_y(state, frame)

    if state == "run":
        c.stamp(7, 17, [
            "...PPPPPPPPPP..",
            "..PHHHHHHHHHPP.",
            ".PPPPWWPPPPPPPP",
            ".PPPPPPPPPPPPPP",
            "NNPPPPSSSSSSSSS",
            ".PPPPSSSSSSSSSS",
            "..PPPPPPPPPPPP.",
        ], col)
        _draw_eyes(c, 10, 14, 19, state, frame, col)
        return

    cy = 15 + by
    c.stamp(9, cy, [
        "..PPPPPPPPPP..",
        ".PHHHHHHHHHHP.",
        "PPPPPPPPPPPPPP",
        "PPPSSSSSSSSPPP",
        "PPSSSSSSSSSSPP",
        "PPSSSSSSSSSSPP",
        "PPSSSSSSSSSSPP",
        "PPSSSSSSSSSSPP",
        "PPPSSSSSSSSPPP",
        ".PPPPPPPPPPPP.",
    ], col)

    flap = -1 if state in ("happy", "playing", "jump") and frame % 2 == 0 else 0
    c.rect(7, cy + 4 + flap, 2, 4, col["primary"])
    c.rect(23, cy + 4 + flap, 2, 4, col["primary"])

    c.rect(14, cy + 4, 3, 2, col["accent"])
    step = [-1, 0, 1, 0, -1, 0][frame % 6] if state == "walk" else 0
    c.rect(11 + step, cy + 10, 3, 2, col["accent"])
    c.rect(18 - step, cy + 10, 3, 2, col["accent"])

    _draw_eyes(c, 12, 18, cy + 2, state, frame, col)
    c.px(11, cy + 4, col["cheek"])
    c.px(19, cy + 4, col["cheek"])
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 15, cy - 3)


def _draw_fish(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    p, s, hl, acc = col["primary"], col["secondary"], col["highlight"], col["accent"]
    bob = [0, -1, -1, 0, 1, 1][frame % 6]
    if state in ("jump", "thrown"):
        bob = -3
    elif state == "sleep":
        bob = 2
    cy = 15 + bob

    tail_off = [-1, 0, 1, 0][frame % 4]
    c.rect(22, cy - 2 + tail_off, 3, 5, acc)
    c.rect(24, cy - 4 + tail_off, 3, 3, p)
    c.rect(24, cy + 2 + tail_off, 3, 3, p)

    c.rect(13, cy - 6, 5, 2, acc)
    c.rect(14, cy + 5, 4, 2, acc)

    c.ellipse(14, cy, 8, 5, p)
    c.ellipse(14, cy + 2, 6, 3, s)
    c.rect(10, cy - 4, 7, 1, hl)
    c.px(16, cy - 1, hl); c.px(18, cy, hl); c.px(16, cy + 1, hl)

    fin_y = cy + 1 + (1 if frame % 2 == 0 else 0)
    c.rect(13, fin_y, 3, 2, acc)

    if state in ("sleep", "petting") or (state == "blink" and frame == 1):
        c.rect(9, cy - 1, 2, 1, col["eye"])
    elif state == "dizzy":
        c.px(9, cy - 2, col["eye"]); c.px(10, cy - 1, col["eye"]); c.px(9, cy, col["eye"])
        _draw_dizzy_stars(c, frame, 14, cy - 9)
    else:
        c.rect(9, cy - 2, 3, 3, col["white"])
        c.rect(9, cy - 1, 2, 2, col["eye"])
        c.px(9, cy - 1, col["white"])

    if state in ("idle", "happy", "playing", "eating"):
        bx = 4 - (frame % 2)
        by = cy - 4 - (frame % 4) * 2
        if by > 2:
            c.rect(bx, by, 2, 2, "#B8ECFF")


def _draw_slime(c: PixelCanvas, state: str, frame: int, col: Dict[str, str]) -> None:
    p, s, hl = col["primary"], col["secondary"], col["highlight"]
    rx, ry, cy = 9.0, 7.0, 20

    if state == "idle":
        rx = [9.0, 9.5, 9.0, 8.5][frame % 4]
        ry = [7.0, 6.2, 7.0, 7.6][frame % 4]
        cy = 20 if ry >= 7.0 else 21
    elif state in ("walk", "run", "playing"):
        rx = [10.0, 8.0, 7.5, 8.5, 10.0, 9.0][frame % 6]
        ry = [5.5, 7.5, 8.0, 7.0, 5.5, 7.0][frame % 6]
        cy = [22, 18, 16, 18, 22, 20][frame % 6]
    elif state == "jump":
        rx, ry = [10.5, 7.0, 7.5, 8.5][frame % 4], [5.0, 9.0, 8.0, 7.0][frame % 4]
        cy = [22, 17, 14, 16][frame % 4]
    elif state == "fall":
        rx, ry, cy = 7.5, 8.5, 17
    elif state == "land":
        rx, ry, cy = 11.5, 4.5, 23
    elif state == "sleep":
        rx, ry, cy = 10.5, 5.0, 22
    elif state == "grabbed":
        rx, ry, cy = 7.0, 9.0, 17
    elif state == "sad":
        rx, ry, cy = 10.0, 5.5, 22
    elif state == "happy":
        rx = 9.5 if frame % 2 == 0 else 8.0
        ry = 6.5 if frame % 2 == 0 else 8.0
        cy = 20 if frame % 2 == 0 else 18

    c.ellipse(16, cy, rx, ry, p)
    c.ellipse(16, cy + 1, max(3.0, rx - 3), max(2.0, ry - 3), s)
    c.rect(12, int(cy - ry + 2), 3, 2, col["white"])
    c.px(11, int(cy - ry + 4), hl)

    ey = int(cy - 1)
    _draw_eyes(c, 12, 18, ey, state, frame, col)
    c.px(10, ey + 3, col["cheek"])
    c.px(21, ey + 3, col["cheek"])
    if state == "dizzy":
        _draw_dizzy_stars(c, frame, 16, int(cy - ry - 4))


_SPECIES_DRAWERS = {
    "cat": _draw_cat,
    "fish": _draw_fish,
    "bunny": _draw_bunny,
    "dog": _draw_dog,
    "slime": _draw_slime,
    "bird": _draw_bird,
    "frog": _draw_frog,
    "penguin": _draw_penguin,
    "dragon": _draw_dragon,
}


class SpriteGenerator:
    """Generates and caches sprite sheets for all 10 pet species."""

    _cache: Dict[Tuple[str, Tuple[Tuple[str, str], ...], int], Dict[str, List[QPixmap]]] = {}

    @classmethod
    def clear_cache(cls) -> None:
        cls._cache.clear()

    @classmethod
    def generate_pet_sprites(
        cls,
        pet_type: str,
        colors_dict: Dict[str, str],
        size: int = 128,
    ) -> Dict[str, List[QPixmap]]:
        species = pet_type.lower().strip()
        if species not in _SPECIES_DRAWERS:
            species = "cat"

        col = _normalize_colors(colors_dict or {})
        cache_key = (species, tuple(sorted(col.items())), int(size))
        if cache_key in cls._cache:
            return cls._cache[cache_key]

        drawer = _SPECIES_DRAWERS[species]
        sprites: Dict[str, List[QPixmap]] = {}

        for state in ALL_ANIMATION_STATES:
            count = FRAME_COUNTS.get(state, 4)
            frames: List[QPixmap] = []
            for f in range(count):
                canvas = PixelCanvas()
                drawer(canvas, state, f, col)
                canvas.add_outline(col["outline"])
                frames.append(canvas.to_pixmap(size))
            sprites[state] = frames

        sprites["idle_blink"] = sprites["blink"]
        sprites["idle_look"] = sprites["idle_alt"]
        sprites["eat"] = sprites["eating"]
        sprites["play"] = sprites["playing"]
        sprites["petted"] = sprites["petting"]
        sprites["pet_reaction"] = sprites["petting"]
        sprites["sit"] = [sprites["idle"][0], sprites["idle"][1]]
        sprites["bounce"] = sprites["land"]

        cls._cache[cache_key] = sprites
        return sprites

    generate_all_sprites = generate_pet_sprites
