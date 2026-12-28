"""Scavenger wasteland: galvanized steel, copper, rust, scrap wood, canvas and bone."""

from __future__ import annotations

from ..color import Ramp
from ..worlds import RegionPalette

INK = "#1a120e"

STEEL = Ramp("#2b2e33", "#6b747c", "#a9aeb2")
STEEL_HIGHLIGHT = "#d5dbe0"
COPPER = Ramp("#6a3d18", "#b87333", "#e2a86a")
RUST = Ramp("#5a2c1a", "#91502f", "#c98255")
SCRAP_WOOD = Ramp("#3a2a1c", "#6a4e38", "#a68462")
CANVAS = Ramp("#7d5a3e", "#b08968", "#dcc09a")
BONE = Ramp("#9a8560", "#cbb98f", "#efe3c6")

# The one accent all units share.
HAZARD = "#e2c044"

# Tower mounts: a dark plate with a worn bone edge 1.2 units wide.
MOUNT_PLATE = "#2b2e33"
MOUNT_EDGE = "#cbb98f"
MOUNT_EDGE_WIDTH = 1.2

# Buildings, caches and the drop stand on a cracked slab, never on the towers' dark plate.
CONCRETE = Ramp("#857f74", "#b9b2a5", "#d6d0c4")

# The badge both healers carry.
HEALING_DISC = "#2b2420"
HEALING_CROSS = "#efe3c6"

TOWER_COLORS = {
    "basic": "#b87333",
    "ice": "#55ccff",
    "sniper": "#888",
    "cannon": "#d4a24c",
    "lightning": "#ff0",
    "railgun": "#44ddaa",
    "sturdyWall": "#b08968",
    "shotgunTank": "#c08552",
}

ENEMY_COLORS = {
    "minion": "#a9bf45",
    "runner": "#45b56a",
    "tank": "#a9794c",
    "shielded": "#99aabb",
    "healer": "#c98ab8",
    "boss": "#cc6600",
    "flyer": "#c4b45a",
    "jet": "#e8604a",
    "aegis": "#6fd0e6",
    "mender": "#cdbba4",
    "skyhold": "#6fc2a6",
    "broodwing": "#ee9a3a",
}

REGIONS = (
    RegionPalette("Rustbloom Wastes", "#3a302b", ("#d2b18e", "#b0875f", "#91603f", "#6a4431"),
                  cliff="#4a2a1c", rim="#e6c9a8", track="#42362f", void="#120d0a"),
    RegionPalette("Sand and Regret", "#393229", ("#e0cba2", "#c4a876", "#96905f", "#686b45"),
                  cliff="#5a4a32", rim="#efe0bf", track="#3f372d", void="#14110b"),
    RegionPalette("Ashen Highs", "#343435", ("#c9c5bf", "#a19d97", "#7a7671", "#54524f"),
                  cliff="#333130", rim="#dedad4", track="#393939", void="#0f0f10"),
)
