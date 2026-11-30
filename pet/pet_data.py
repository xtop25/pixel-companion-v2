"""
pet/pet_data.py - Data classes for pet information.

Defines the core data structures that describe a pet's state,
appearance, personality, and needs. All classes support full
JSON-compatible serialization and deserialization.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Any
import uuid
from datetime import datetime


@dataclass
class PetNeeds:
    """Tracks a pet's basic needs. Values range 0-100.
    
    Higher values are better:
      - 100 hunger = completely full
      - 100 energy = fully rested
      - 100 happiness = very happy
    
    Decay rates are per-minute and intentionally very slow
    so the pet is a pleasant companion, not a chore.
    """
    hunger: float = 80.0
    energy: float = 90.0
    happiness: float = 75.0

    # Decay rates (units per minute)
    hunger_decay: float = 0.3
    energy_decay: float = 0.2
    happiness_decay: float = 0.15

    # --- helpers ---------------------------------------------------------- #

    def clamp_all(self) -> None:
        """Clamp every need value into [0, 100]."""
        self.hunger = max(0.0, min(100.0, self.hunger))
        self.energy = max(0.0, min(100.0, self.energy))
        self.happiness = max(0.0, min(100.0, self.happiness))

    @property
    def overall_mood(self) -> float:
        """Weighted average of all needs (0-100)."""
        return self.hunger * 0.3 + self.energy * 0.3 + self.happiness * 0.4

    @property
    def is_hungry(self) -> bool:
        return self.hunger < 30.0

    @property
    def is_tired(self) -> bool:
        return self.energy < 20.0

    @property
    def is_unhappy(self) -> bool:
        return self.happiness < 25.0

    # --- serialization ---------------------------------------------------- #

    def to_dict(self) -> Dict[str, float]:
        return {
            "hunger": round(self.hunger, 2),
            "energy": round(self.energy, 2),
            "happiness": round(self.happiness, 2),
            "hunger_decay": self.hunger_decay,
            "energy_decay": self.energy_decay,
            "happiness_decay": self.happiness_decay,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PetNeeds":
        return cls(
            hunger=float(data.get("hunger", 80.0)),
            energy=float(data.get("energy", 90.0)),
            happiness=float(data.get("happiness", 75.0)),
            hunger_decay=float(data.get("hunger_decay", 0.3)),
            energy_decay=float(data.get("energy_decay", 0.2)),
            happiness_decay=float(data.get("happiness_decay", 0.15)),
        )


@dataclass
class PetAppearance:
    """Visual configuration for a pet sprite.
    
    Colors are stored as hex strings (#RRGGBB).
    ``size`` is the display size in logical pixels (the sprite is
    rendered at this resolution).
    """
    primary_color: str = "#e9a15b"
    secondary_color: str = "#c4813e"
    eye_color: str = "#302a2a"
    accent_color: str = "#d9828b"
    outline_color: str = "#5a4030"
    size: int = 128
    accessories: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primary_color": self.primary_color,
            "secondary_color": self.secondary_color,
            "eye_color": self.eye_color,
            "accent_color": self.accent_color,
            "outline_color": self.outline_color,
            "size": self.size,
            "accessories": list(self.accessories),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PetAppearance":
        return cls(
            primary_color=str(data.get("primary_color", "#e9a15b")),
            secondary_color=str(data.get("secondary_color", "#c4813e")),
            eye_color=str(data.get("eye_color", "#302a2a")),
            accent_color=str(data.get("accent_color", "#d9828b")),
            outline_color=str(data.get("outline_color", "#5a4030")),
            size=int(data.get("size", 128)),
            accessories=list(data.get("accessories", [])),
        )


@dataclass
class PetPersonality:
    """Personality profile that influences AI behaviour decisions.
    
    ``type`` is one of: LAZY, PLAYFUL, CURIOUS, SHY, ENERGETIC.
    The numeric fields tweak the behaviour engine's probabilities
    and timings.
    """
    type: str = "PLAYFUL"
    walk_speed: float = 60.0        # pixels / second
    run_speed: float = 150.0        # pixels / second
    idle_duration_range: Tuple[float, float] = (3.0, 8.0)   # seconds
    walk_duration_range: Tuple[float, float] = (2.0, 5.0)   # seconds
    sleep_chance: float = 0.05      # probability per decision cycle
    curiosity: float = 0.5          # 0-1, affects cursor following
    playfulness: float = 0.7        # 0-1, affects random fun actions

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "walk_speed": self.walk_speed,
            "run_speed": self.run_speed,
            "idle_duration_range": list(self.idle_duration_range),
            "walk_duration_range": list(self.walk_duration_range),
            "sleep_chance": self.sleep_chance,
            "curiosity": self.curiosity,
            "playfulness": self.playfulness,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "PetPersonality":
        if isinstance(data, str):
            return cls.for_type(data.upper())
        idle_range = data.get("idle_duration_range", [3.0, 8.0])
        walk_range = data.get("walk_duration_range", [2.0, 5.0])
        return cls(
            type=str(data.get("type", "PLAYFUL")),
            walk_speed=float(data.get("walk_speed", 60.0)),
            run_speed=float(data.get("run_speed", 150.0)),
            idle_duration_range=(float(idle_range[0]), float(idle_range[1])),
            walk_duration_range=(float(walk_range[0]), float(walk_range[1])),
            sleep_chance=float(data.get("sleep_chance", 0.05)),
            curiosity=float(data.get("curiosity", 0.5)),
            playfulness=float(data.get("playfulness", 0.7)),
        )

    # ----- presets -------------------------------------------------------- #

    @classmethod
    def for_type(cls, personality_type: str) -> "PetPersonality":
        """Return a preset personality profile for the given type string."""
        presets: Dict[str, Dict[str, Any]] = {
            "LAZY": dict(
                walk_speed=40.0, run_speed=90.0,
                idle_duration_range=(5.0, 15.0),
                walk_duration_range=(1.0, 3.0),
                sleep_chance=0.15, curiosity=0.2, playfulness=0.2,
            ),
            "PLAYFUL": dict(
                walk_speed=65.0, run_speed=160.0,
                idle_duration_range=(2.0, 5.0),
                walk_duration_range=(2.0, 5.0),
                sleep_chance=0.03, curiosity=0.5, playfulness=0.85,
            ),
            "CURIOUS": dict(
                walk_speed=55.0, run_speed=130.0,
                idle_duration_range=(2.5, 6.0),
                walk_duration_range=(3.0, 7.0),
                sleep_chance=0.04, curiosity=0.9, playfulness=0.5,
            ),
            "SHY": dict(
                walk_speed=45.0, run_speed=170.0,
                idle_duration_range=(4.0, 10.0),
                walk_duration_range=(1.5, 4.0),
                sleep_chance=0.08, curiosity=0.3, playfulness=0.3,
            ),
            "ENERGETIC": dict(
                walk_speed=80.0, run_speed=200.0,
                idle_duration_range=(1.0, 3.0),
                walk_duration_range=(2.0, 6.0),
                sleep_chance=0.02, curiosity=0.6, playfulness=0.9,
            ),
        }
        key = personality_type.upper()
        params = presets.get(key, presets["PLAYFUL"])
        return cls(type=key, **params)


@dataclass
class PetData:
    """Complete data record for a single pet.
    
    This is the authoritative source of truth that gets persisted
    to disk.  Runtime-only state (physics velocity, current
    animation frame, etc.) lives elsewhere.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Mochi"
    pet_type: str = "CAT"  # CAT, FISH, BUNNY, DOG, SLIME, BIRD
    appearance: PetAppearance = field(default_factory=PetAppearance)
    personality: PetPersonality = field(default_factory=PetPersonality)
    needs: PetNeeds = field(default_factory=PetNeeds)
    position_x: float = 200.0
    position_y: float = 500.0
    habitat_id: Optional[str] = None
    created_at: str = ""

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    # --- serialization ---------------------------------------------------- #

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the entire pet record to a JSON-compatible dict."""
        return {
            "id": self.id,
            "name": self.name,
            "pet_type": self.pet_type,
            "appearance": self.appearance.to_dict(),
            "personality": self.personality.to_dict(),
            "needs": self.needs.to_dict(),
            "position_x": round(self.position_x, 2),
            "position_y": round(self.position_y, 2),
            "habitat_id": self.habitat_id,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PetData":
        """Deserialize a pet record from a dict (e.g. loaded from JSON)."""
        appearance_data = data.get("appearance", {})
        personality_data = data.get("personality", {})
        needs_data = data.get("needs", {})

        if not appearance_data and isinstance(data.get("colors"), dict):
            cols = data["colors"]
            appearance_data = {
                "primary_color": cols.get("primary", "#e9a15b"),
                "secondary_color": cols.get("secondary", "#c4813e"),
                "eye_color": cols.get("eye", "#302a2a"),
                "accent_color": cols.get("accent", "#d9828b"),
                "outline_color": cols.get("outline", "#5a4030"),
                "size": data.get("size", 128),
                "accessories": data.get("accessories", []),
            }

        ptype = str(data.get("pet_type") or data.get("type") or "CAT").upper()
        pos_x = data.get("position_x", (data.get("position") or {}).get("x", 200.0))
        pos_y = data.get("position_y", (data.get("position") or {}).get("y", 500.0))

        return cls(
            id=str(data.get("id", str(uuid.uuid4()))),
            name=str(data.get("name", "Mochi")),
            pet_type=ptype,
            appearance=PetAppearance.from_dict(appearance_data) if isinstance(appearance_data, dict) and appearance_data else PetAppearance(),
            personality=PetPersonality.from_dict(personality_data) if personality_data else PetPersonality(),
            needs=PetNeeds.from_dict(needs_data) if isinstance(needs_data, dict) and needs_data else PetNeeds(),
            position_x=float(pos_x),
            position_y=float(pos_y),
            habitat_id=data.get("habitat_id"),
            created_at=str(data.get("created_at", "")),
        )

    # --- convenience ------------------------------------------------------ #

    def reset_needs(self) -> None:
        """Reset all needs to comfortable defaults."""
        self.needs.hunger = 80.0
        self.needs.energy = 90.0
        self.needs.happiness = 75.0

    def __repr__(self) -> str:
        return (
            f"PetData(name={self.name!r}, type={self.pet_type!r}, "
            f"mood={self.needs.overall_mood:.0f})"
        )
