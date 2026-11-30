"""
Pixel Companion V2 — Visual Particle & Emote Effects System
===========================================================
Lightweight pixel-art particles rendered over pets:
hearts, stars, zzz, dust, munch/food crumbs, sparkle, sweat drop, music notes.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List

from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPolygon


@dataclass
class Particle:
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: str
    size: int = 4
    text: str = ""

    @property
    def alpha(self) -> int:
        ratio = max(0.0, min(1.0, self.life / max(0.01, self.max_life)))
        return int(255 * ratio)


class EffectsManager:
    """Manages and draws pixel-art particles and emotes above/around a pet."""

    MAX_PARTICLES = 40

    def __init__(self) -> None:
        self.particles: List[Particle] = []
        self.speech_enabled: bool = True

    def clear(self) -> None:
        self.particles.clear()

    def spawn_effect(self, kind: str, x: float, y: float) -> None:
        kind = kind.lower()
        if len(self.particles) >= self.MAX_PARTICLES:
            self.particles = self.particles[-(self.MAX_PARTICLES - 5):]

        if kind in ("hearts", "heart"):
            if sum(1 for p in self.particles if p.kind == "heart" and p.life > 0.75) >= 3:
                return
            for _ in range(2):
                self.particles.append(Particle(
                    kind="heart",
                    x=x + random.uniform(-16, 16),
                    y=y + random.uniform(-6, 6),
                    vx=random.uniform(-14, 14),
                    vy=random.uniform(-42, -24),
                    life=1.1,
                    max_life=1.1,
                    color="#FF6B8B",
                    size=4,
                ))
        elif kind in ("stars", "sparkle"):
            for _ in range(4):
                self.particles.append(Particle(
                    kind="star",
                    x=x + random.uniform(-18, 18),
                    y=y + random.uniform(-12, 12),
                    vx=random.uniform(-22, 22),
                    vy=random.uniform(-35, -15),
                    life=0.85,
                    max_life=0.85,
                    color="#FFD94A",
                    size=3,
                ))
        elif kind == "zzz":
            # Prevent 30-fps ZZZ smear: only spawn a new 'z' every ~0.75s
            if any(p.kind == "zzz" and p.life > 0.95 for p in self.particles):
                return
            self.particles.append(Particle(
                kind="zzz",
                x=x + random.uniform(-2, 6),
                y=y,
                vx=8.0,
                vy=-18.0,
                life=1.7,
                max_life=1.7,
                color="#A6C8FF",
                size=11,
                text="z",
            ))
        elif kind == "dust":
            for side in (-1, 1):
                self.particles.append(Particle(
                    kind="dust",
                    x=x + side * random.uniform(6, 16),
                    y=y - 4,
                    vx=side * random.uniform(18, 36),
                    vy=random.uniform(-18, -6),
                    life=0.45,
                    max_life=0.45,
                    color="#D8D0C8",
                    size=4,
                ))
        elif kind in ("munch", "food_crumbs"):
            for _ in range(5):
                self.particles.append(Particle(
                    kind="crumb",
                    x=x + random.uniform(-10, 10),
                    y=y,
                    vx=random.uniform(-35, 35),
                    vy=random.uniform(-45, -15),
                    life=0.65,
                    max_life=0.65,
                    color=random.choice(["#E8A048", "#F4D078", "#C87832"]),
                    size=3,
                ))
        elif kind == "music_notes":
            self.particles.append(Particle(
                kind="text",
                x=x + random.uniform(-10, 10),
                y=y,
                vx=random.uniform(-8, 12),
                vy=-26.0,
                life=1.2,
                max_life=1.2,
                color="#9AE6B4",
                size=11,
                text="♪",
            ))
        elif kind == "sweat_drop":
            self.particles.append(Particle(
                kind="drop",
                x=x + 14,
                y=y + 6,
                vx=4.0,
                vy=22.0,
                life=0.7,
                max_life=0.7,
                color="#7FD4FF",
                size=4,
            ))
        elif kind == "confetti":
            for _ in range(10):
                self.particles.append(Particle(
                    kind="crumb",
                    x=x + random.uniform(-24, 24),
                    y=y + random.uniform(-10, 10),
                    vx=random.uniform(-90, 90),
                    vy=random.uniform(-140, -40),
                    life=1.2,
                    max_life=1.2,
                    color=random.choice(["#FF6B8B", "#FFD94A", "#66BBFF", "#7ACC7A", "#C084FC"]),
                    size=4,
                ))

    def spawn_speech(self, text: str, x: float, y: float, duration: float = 4.2) -> None:
        """Show a cozy pixel speech bubble above the pet."""
        if not self.speech_enabled:
            return
        # Keep only one speech bubble at a time
        self.particles = [p for p in self.particles if p.kind != "speech"]
        self.particles.append(Particle(
            kind="speech",
            x=x,
            y=y,
            vx=0.0,
            vy=0.0,
            life=duration,
            max_life=duration,
            color="#FFFDF5",
            size=10,
            text=str(text),
        ))

    def spawn_emote(self, emote: str, x: float, y: float) -> None:
        self.particles.append(Particle(
            kind="text",
            x=x,
            y=y,
            vx=0.0,
            vy=-18.0,
            life=1.0,
            max_life=1.0,
            color="#FFF2A6",
            size=12,
            text=str(emote),
        ))

    def update(self, dt: float) -> None:
        alive: List[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.x += p.vx * dt
                p.y += p.vy * dt
                if p.kind == "crumb":
                    p.vy += 120.0 * dt
                alive.append(p)
        self.particles = alive

    def render(self, painter: QPainter, offset_x: int = 0, offset_y: int = 0) -> None:
        if not self.particles:
            return
        painter.save()
        for p in self.particles:
            col = QColor(p.color)
            col.setAlpha(p.alpha)
            px = int(p.x + offset_x)
            py = int(p.y + offset_y)

            if p.kind == "heart":
                s = max(2, p.size // 2)
                painter.fillRect(px - s, py, s, s, col)
                painter.fillRect(px + s, py, s, s, col)
                painter.fillRect(px - s, py + s, s * 3, s, col)
                painter.fillRect(px, py + s * 2, s, s, col)
            elif p.kind == "star":
                s = max(2, p.size)
                painter.fillRect(px, py - s, 2, s * 2 + 2, col)
                painter.fillRect(px - s, py, s * 2 + 2, 2, col)
            elif p.kind in ("dust", "crumb", "drop"):
                painter.fillRect(px, py, p.size, p.size, col)
            elif p.kind in ("zzz", "text"):
                painter.setPen(col)
                painter.setFont(QFont("Consolas", max(8, p.size), QFont.Bold))
                painter.drawText(QRect(px - 16, py - 12, 32, 24), Qt.AlignCenter, p.text)
            elif p.kind == "speech":
                elapsed = max(0.0, p.max_life - p.life)
                # 1. Smooth pop-in (0..0.18s) & smooth fade-out (last 0.35s)
                pop_t = min(1.0, elapsed / 0.18)
                # Ease-out back overshoot
                pop_offset = int((1.0 - pop_t) * 8)
                fade = min(1.0, p.life / 0.35) if p.life < 0.35 else 1.0
                alpha = int(255 * min(pop_t, fade))

                # 2. Gentle cozy float
                float_y = int(round(math.sin(elapsed * 3.2) * 1.5))

                # 3. Typewriter reveal over first 0.28s
                if elapsed < 0.28 and len(p.text) > 1:
                    vis_chars = max(1, int(len(p.text) * (elapsed / 0.28)))
                    shown_text = p.text[:vis_chars]
                else:
                    shown_text = p.text

                font = QFont("Segoe UI", 9, QFont.Bold)
                painter.setFont(font)
                fm = painter.fontMetrics()
                tw = max(48, min(186, fm.horizontalAdvance(p.text) + 22))
                th = 26
                bx = px - tw // 2
                by = py - th - 6 + pop_offset + float_y

                # Opaque cozy cream RPG parchment bubble with crisp pixel-stepped corners
                shadow = QColor(20, 14, 24, int(90 * min(pop_t, fade)))
                outer_c = QColor("#2A1F2D"); outer_c.setAlpha(alpha)
                inner_c = QColor("#E2B06E"); inner_c.setAlpha(alpha)
                fill_c = QColor("#FFF8E8"); fill_c.setAlpha(alpha)
                txt_col = QColor("#2A1F2D"); txt_col.setAlpha(alpha)

                # Soft drop shadow
                painter.fillRect(bx + 2, by + 2, tw - 2, th, shadow)

                # Outer dark 1px stepped pixel border
                painter.fillRect(bx + 2, by, tw - 4, th, outer_c)
                painter.fillRect(bx, by + 2, tw, th - 4, outer_c)

                # Inner warm highlight frame
                painter.fillRect(bx + 2, by + 1, tw - 4, th - 2, inner_c)
                painter.fillRect(bx + 1, by + 2, tw - 2, th - 4, inner_c)

                # Crisp cream fill
                painter.fillRect(bx + 3, by + 2, tw - 6, th - 4, fill_c)
                painter.fillRect(bx + 2, by + 3, tw - 4, th - 6, fill_c)

                # Outlined pixel-art speech pointer tail
                tx = px
                ty = by + th
                painter.fillRect(tx - 3, ty - 2, 6, 3, fill_c)
                painter.fillRect(tx - 4, ty, 1, 2, outer_c)
                painter.fillRect(tx + 3, ty, 1, 2, outer_c)
                painter.fillRect(tx - 3, ty + 1, 6, 2, fill_c)
                painter.fillRect(tx - 3, ty + 2, 1, 2, outer_c)
                painter.fillRect(tx + 2, ty + 2, 1, 2, outer_c)
                painter.fillRect(tx - 2, ty + 3, 4, 1, fill_c)
                painter.fillRect(tx - 2, ty + 4, 4, 1, outer_c)
                painter.fillRect(tx - 1, ty + 5, 2, 1, outer_c)

                painter.setPen(txt_col)
                painter.drawText(QRect(bx + 2, by, tw - 4, th), Qt.AlignCenter, shown_text)
        painter.restore()
