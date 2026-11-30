"""
habitat_data.py — Data classes for habitat configuration.

Each habitat describes a contained environment (aquarium, room, garden)
where pets can live.  Decoration items are layered inside the habitat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DecorationItem:
    """A single decorative element placed inside a habitat."""

    id: str
    item_type: str  # "plant", "rock", "toy", "furniture", "bubble_source", etc.
    x: float
    y: float
    width: float
    height: float
    color: str = "#4a7a4a"
    layer: int = 0  # 0 = background, 1 = midground, 2 = foreground

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialise to a JSON-compatible dict."""
        return {
            "id": self.id,
            "item_type": self.item_type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "color": self.color,
            "layer": self.layer,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DecorationItem":
        """Reconstruct from a dict (inverse of *to_dict*)."""
        return cls(
            id=data["id"],
            item_type=data["item_type"],
            x=float(data["x"]),
            y=float(data["y"]),
            width=float(data["width"]),
            height=float(data["height"]),
            color=data.get("color", "#4a7a4a"),
            layer=int(data.get("layer", 0)),
        )


@dataclass
class HabitatData:
    """Full description of one habitat instance."""

    id: str
    name: str
    habitat_type: str  # "AQUARIUM", "ROOM", "GARDEN"
    x: float = 100.0
    y: float = 100.0
    width: float = 400.0
    height: float = 350.0
    background_color: str = "#87CEEB"
    decorations: list[DecorationItem] = field(default_factory=list)
    is_visible: bool = True
    opacity: float = 0.85

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialise to a JSON-compatible dict."""
        return {
            "id": self.id,
            "name": self.name,
            "habitat_type": self.habitat_type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "background_color": self.background_color,
            "decorations": [d.to_dict() for d in self.decorations],
            "is_visible": self.is_visible,
            "opacity": self.opacity,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HabitatData":
        """Reconstruct from a dict (inverse of *to_dict*)."""
        decorations = [
            DecorationItem.from_dict(d) for d in data.get("decorations", [])
        ]
        return cls(
            id=data["id"],
            name=data["name"],
            habitat_type=data["habitat_type"],
            x=float(data.get("x", 100.0)),
            y=float(data.get("y", 100.0)),
            width=float(data.get("width", 400.0)),
            height=float(data.get("height", 350.0)),
            background_color=data.get("background_color", "#87CEEB"),
            decorations=decorations,
            is_visible=data.get("is_visible", True),
            opacity=float(data.get("opacity", 0.85)),
        )

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def add_decoration(self, item: DecorationItem) -> None:
        """Append a decoration and keep the list sorted by layer."""
        self.decorations.append(item)
        self.decorations.sort(key=lambda d: d.layer)

    def remove_decoration(self, item_id: str) -> bool:
        """Remove decoration by id; returns True if found."""
        for i, d in enumerate(self.decorations):
            if d.id == item_id:
                self.decorations.pop(i)
                return True
        return False

    def decorations_by_layer(self, layer: int) -> list[DecorationItem]:
        """Return decorations filtered to a specific layer."""
        return [d for d in self.decorations if d.layer == layer]


# ---------------------------------------------------------------------------
# Factory helpers for default habitats
# ---------------------------------------------------------------------------

def create_default_aquarium(habitat_id: str = "aquarium_1") -> HabitatData:
    """Pre-populated aquarium with plants, rocks, and bubble source."""
    return HabitatData(
        id=habitat_id,
        name="Cozy Aquarium",
        habitat_type="AQUARIUM",
        x=150.0,
        y=100.0,
        width=420.0,
        height=320.0,
        background_color="#1a5276",
        decorations=[
            DecorationItem("aq_sand", "sand", 0, 270, 420, 50, "#d4b896", 0),
            DecorationItem("aq_rock1", "rock", 50, 255, 30, 20, "#7a7a7a", 0),
            DecorationItem("aq_rock2", "rock", 320, 260, 24, 16, "#8a8070", 0),
            DecorationItem("aq_rock3", "rock", 180, 262, 18, 14, "#6a6a6a", 0),
            DecorationItem("aq_plant1", "plant", 30, 200, 20, 70, "#2d8a4e", 1),
            DecorationItem("aq_plant2", "plant", 370, 210, 18, 60, "#3a9a5a", 1),
            DecorationItem("aq_plant3", "plant", 200, 220, 14, 50, "#258040", 1),
            DecorationItem("aq_bubbles", "bubble_source", 90, 250, 10, 10, "#aaddff", 1),
            DecorationItem("aq_pebble1", "pebble", 130, 275, 8, 6, "#b0a090", 0),
            DecorationItem("aq_pebble2", "pebble", 260, 278, 6, 5, "#a09888", 0),
            DecorationItem("aq_coral", "coral", 280, 240, 28, 30, "#e06050", 1),
        ],
        opacity=0.90,
    )


def create_default_room(habitat_id: str = "room_1") -> HabitatData:
    """Pre-populated cozy room habitat."""
    return HabitatData(
        id=habitat_id,
        name="Cozy Room",
        habitat_type="ROOM",
        x=200.0,
        y=120.0,
        width=440.0,
        height=360.0,
        background_color="#f5e6d0",
        decorations=[
            DecorationItem("rm_floor", "wood_floor", 0, 280, 440, 80, "#c09460", 0),
            DecorationItem("rm_wall", "wall", 0, 0, 440, 280, "#f5e6d0", 0),
            DecorationItem("rm_window", "window", 180, 40, 80, 100, "#aaddff", 0),
            DecorationItem("rm_curtain_l", "curtain", 165, 30, 20, 120, "#cc6666", 0),
            DecorationItem("rm_curtain_r", "curtain", 255, 30, 20, 120, "#cc6666", 0),
            DecorationItem("rm_bed", "pet_bed", 40, 250, 70, 35, "#aa6688", 1),
            DecorationItem("rm_bowl_food", "food_bowl", 320, 265, 24, 16, "#c0c0c0", 1),
            DecorationItem("rm_bowl_water", "water_bowl", 355, 265, 24, 16, "#8080cc", 1),
            DecorationItem("rm_ball", "toy", 250, 268, 14, 14, "#ee4444", 1),
            DecorationItem("rm_rug", "rug", 150, 290, 120, 50, "#cc9966", 0),
        ],
        opacity=0.88,
    )


def create_default_garden(habitat_id: str = "garden_1") -> HabitatData:
    """Pre-populated garden habitat."""
    return HabitatData(
        id=habitat_id,
        name="Sunny Garden",
        habitat_type="GARDEN",
        x=180.0,
        y=80.0,
        width=460.0,
        height=380.0,
        background_color="#87CEEB",
        decorations=[
            DecorationItem("gd_grass", "grass", 0, 260, 460, 120, "#5a9a3a", 0),
            DecorationItem("gd_fence_l", "fence", 0, 220, 15, 60, "#b08850", 0),
            DecorationItem("gd_fence_r", "fence", 445, 220, 15, 60, "#b08850", 0),
            DecorationItem("gd_fence_b", "fence", 0, 270, 460, 12, "#b08850", 0),
            DecorationItem("gd_flower1", "flower", 60, 250, 12, 20, "#ee5588", 1),
            DecorationItem("gd_flower2", "flower", 140, 245, 12, 24, "#eeaa33", 1),
            DecorationItem("gd_flower3", "flower", 350, 248, 12, 22, "#aa55ee", 1),
            DecorationItem("gd_flower4", "flower", 400, 252, 10, 18, "#ee5555", 1),
            DecorationItem("gd_bush1", "bush", 20, 240, 50, 30, "#3a7a2a", 1),
            DecorationItem("gd_bush2", "bush", 390, 242, 45, 28, "#4a8a3a", 1),
            DecorationItem("gd_cloud1", "cloud", 80, 30, 60, 25, "#f0f0f0", 0),
            DecorationItem("gd_cloud2", "cloud", 300, 50, 50, 20, "#e8e8e8", 0),
            DecorationItem("gd_path", "path", 190, 270, 80, 110, "#c8b080", 0),
        ],
        opacity=0.85,
    )
