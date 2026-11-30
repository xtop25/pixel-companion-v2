"""
Pixel Companion V2 - Application Constants
============================================
Central repository for all application-wide constants, enums, color palettes,
and configuration defaults.
"""

from __future__ import annotations

from enum import Enum, auto
from pathlib import Path
from typing import Dict, Any


# ─── Application Identity ─────────────────────────────────────────────────────

APP_NAME: str = "Pixel Companion"
APP_VERSION: str = "2.0.0"
APP_DIR: Path = Path.home() / ".pixel_companion_v2"
CONFIG_FILE: Path = APP_DIR / "config.json"
PETS_FILE: Path = APP_DIR / "pets.json"
SAVES_DIR: Path = APP_DIR / "saves"


# ─── Rendering ─────────────────────────────────────────────────────────────────

DEFAULT_PET_SIZE: int = 128
MIN_PET_SIZE: int = 64
MAX_PET_SIZE: int = 256

ANIMATION_FPS: int = 12
IDLE_FPS: int = 6
PHYSICS_FPS: int = 60

# Derived tick intervals (seconds)
ANIMATION_TICK: float = 1.0 / ANIMATION_FPS
IDLE_TICK: float = 1.0 / IDLE_FPS
PHYSICS_TICK: float = 1.0 / PHYSICS_FPS


# ─── Physics ───────────────────────────────────────────────────────────────────

GRAVITY: float = 980.0           # pixels / s²
BOUNCE_DAMPING: float = 0.6      # velocity retained after bounce (0-1)
FRICTION: float = 0.95           # horizontal velocity multiplier per frame
ROTATION_DAMPING: float = 0.92   # angular velocity multiplier per frame
MAX_VELOCITY: float = 2000.0     # hard clamp on speed (px/s)
THROW_MULTIPLIER: float = 1.8    # amplifies throw velocity for satisfying feel
SNAP_BACK_SPEED: float = 5.0     # speed at which pet rotates back to upright (rad/s)
GROUND_THRESHOLD: float = 2.0    # pixels from bottom to be considered grounded
VELOCITY_HISTORY_SIZE: int = 5   # mouse positions kept for throw calculation


# ─── Screen ────────────────────────────────────────────────────────────────────

SCREEN_MARGIN_TOP: int = 0
SCREEN_MARGIN_BOTTOM: int = 40   # taskbar clearance
SCREEN_MARGIN_LEFT: int = 0
SCREEN_MARGIN_RIGHT: int = 0


# ─── Enums ─────────────────────────────────────────────────────────────────────

class PetType(str, Enum):
    """Available pet species."""
    CAT = "cat"
    FISH = "fish"
    BUNNY = "bunny"
    DOG = "dog"
    SLIME = "slime"
    BIRD = "bird"
    FOX = "fox"
    FROG = "frog"
    PENGUIN = "penguin"
    DRAGON = "dragon"


class Personality(str, Enum):
    """Personality archetypes that influence behaviour weights."""
    LAZY = "lazy"
    PLAYFUL = "playful"
    CURIOUS = "curious"
    SHY = "shy"
    ENERGETIC = "energetic"


class Mood(str, Enum):
    """Current emotional state of a pet."""
    HAPPY = "happy"
    SAD = "sad"
    HUNGRY = "hungry"
    TIRED = "tired"
    EXCITED = "excited"
    NEUTRAL = "neutral"


class AnimationState(str, Enum):
    """All animation states a pet can be in."""
    IDLE = "idle"
    IDLE_BLINK = "idle_blink"
    IDLE_LOOK = "idle_look"
    WALK_LEFT = "walk_left"
    WALK_RIGHT = "walk_right"
    RUN_LEFT = "run_left"
    RUN_RIGHT = "run_right"
    SIT = "sit"
    SLEEP = "sleep"
    EAT = "eat"
    PLAY = "play"
    JUMP = "jump"
    FALL = "fall"
    LAND = "land"
    GRABBED = "grabbed"
    THROWN = "thrown"
    BOUNCE = "bounce"
    PETTED = "petted"
    HAPPY = "happy"
    SAD = "sad"


class HabitatType(str, Enum):
    """Habitat / environment types for the pet world."""
    AQUARIUM = "aquarium"
    ROOM = "room"
    GARDEN = "garden"


# ─── Color Palettes ───────────────────────────────────────────────────────────
# Each palette maps semantic roles to hex colour strings.

PET_COLOR_PALETTES: Dict[PetType, Dict[str, str]] = {
    PetType.CAT: {
        "primary":     "#F4A836",   # warm orange fur
        "secondary":   "#FCEABB",   # cream belly / muzzle
        "eye":         "#4DB848",   # vivid green eyes
        "accent":      "#D4762C",   # darker stripes / ears
        "nose":        "#F28C9E",   # pink nose
        "outline":     "#3A2514",   # dark brown outline
    },
    PetType.FISH: {
        "primary":     "#42A5F5",   # bright blue scales
        "secondary":   "#90CAF9",   # lighter belly
        "eye":         "#1A1A2E",   # deep dark eye
        "accent":      "#FF7043",   # orange fin tips
        "nose":        "#42A5F5",   # (unused, matches body)
        "outline":     "#1A3A5C",   # navy outline
    },
    PetType.BUNNY: {
        "primary":     "#F5F5F5",   # soft white fur
        "secondary":   "#FFD0D0",   # pink inner ears / nose
        "eye":         "#E53935",   # ruby red eyes
        "accent":      "#E0E0E0",   # grey shadow tones
        "nose":        "#F48FB1",   # pink nose
        "outline":     "#6D4C41",   # warm brown outline
    },
    PetType.DOG: {
        "primary":     "#A1887F",   # brown fur
        "secondary":   "#EFEBE9",   # tan / cream belly
        "eye":         "#4E342E",   # deep brown eyes
        "accent":      "#6D4C41",   # darker ear tips / spots
        "nose":        "#212121",   # black nose
        "outline":     "#3E2723",   # very dark brown outline
    },
    PetType.SLIME: {
        "primary":     "#66BB6A",   # cheerful green
        "secondary":   "#A5D6A7",   # lighter highlight blob
        "eye":         "#1B5E20",   # deep green eyes
        "accent":      "#388E3C",   # mid-green drip details
        "nose":        "#66BB6A",   # (unused, matches body)
        "outline":     "#2E7D32",   # green outline
    },
    PetType.BIRD: {
        "primary":     "#FFF176",   # sunny yellow body
        "secondary":   "#FFF9C4",   # pale chest
        "eye":         "#212121",   # black bead eye
        "accent":      "#FF8A65",   # orange beak / feet
        "nose":        "#FF8A65",   # beak colour
        "outline":     "#5D4037",   # brown outline
    },
    PetType.FOX: {
        "primary":     "#E86A28",   # vivid fox orange
        "secondary":   "#FFF3E0",   # white cheeks & tail tip
        "eye":         "#2B1D16",   # dark eyes
        "accent":      "#4A2E20",   # dark ear tips & paws
        "nose":        "#1E1410",   # black nose
        "outline":     "#3D1E10",   # deep brown outline
    },
    PetType.FROG: {
        "primary":     "#5EC24E",   # fresh leaf green
        "secondary":   "#C8F2A0",   # pale belly
        "eye":         "#1B2A14",   # dark pupil
        "accent":      "#FF8A9E",   # rosy cheeks
        "nose":        "#3B8E32",   # nostrils
        "outline":     "#1F4E1C",   # forest green outline
    },
    PetType.PENGUIN: {
        "primary":     "#333B4D",   # slate navy back
        "secondary":   "#F4F7FA",   # snow white belly
        "eye":         "#151820",   # dark eyes
        "accent":      "#FFB338",   # golden beak & feet
        "nose":        "#FFB338",   # beak
        "outline":     "#1B202C",   # dark outline
    },
    PetType.DRAGON: {
        "primary":     "#8A4FFF",   # amethyst scales
        "secondary":   "#E2CCFF",   # pale belly plates
        "eye":         "#FFD54F",   # golden dragon eyes
        "accent":      "#FF6B6B",   # wing membrane & horns
        "nose":        "#6230CC",   # snout detail
        "outline":     "#2E175C",   # deep violet outline
    },
}


# ─── Default Needs Ranges ─────────────────────────────────────────────────────

NEED_MIN: float = 0.0
NEED_MAX: float = 100.0
NEED_DECAY_RATE: float = 0.5     # points per real-time minute
NEED_NAMES: tuple[str, ...] = ("hunger", "happiness", "energy", "hygiene")


# ─── Quality Presets ───────────────────────────────────────────────────────────

class QualityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

QUALITY_SETTINGS: Dict[QualityLevel, Dict[str, Any]] = {
    QualityLevel.LOW: {
        "animation_fps": 6,
        "physics_fps": 30,
        "particle_count": 0,
        "shadow_enabled": False,
    },
    QualityLevel.MEDIUM: {
        "animation_fps": 12,
        "physics_fps": 60,
        "particle_count": 20,
        "shadow_enabled": True,
    },
    QualityLevel.HIGH: {
        "animation_fps": 16,
        "physics_fps": 60,
        "particle_count": 50,
        "shadow_enabled": True,
    },
}
