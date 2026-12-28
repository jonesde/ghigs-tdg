"""Tabletop Christmas village: gingerbread, icing, chocolate, tin plate and candy."""

from __future__ import annotations

from ..color import Ramp
from ..worlds import RegionPalette

# On the lanes this ink has almost no contrast, so every unit also carries a thin light edge
# line directly inside it.
INK = "#2a1c16"

GINGERBREAD = Ramp("#a8622f", "#c8804a", "#e6ad74")
ICING = Ramp("#cdbfae", "#f0e6d6", "#fffaf0")
CHOCOLATE = Ramp("#2c1d17", "#3a2820", "#5e4334")
TIN = Ramp("#5c7080", "#a9bccb", "#dbe6ee")
PEPPERMINT = Ramp("#a8443f", "#e05a4e", "#f08a7c")
MINT_ICE = Ramp("#6fae9c", "#a8dccc", "#e2f6ee")
WOOD = Ramp("#7a5c34", "#b08850", "#d0a870")
FIR = Ramp("#2f5240", "#4c8060", "#86b494")

# One gold spot per unit.
GOLD = Ramp("#9c6a1e", "#e0b040", "#f8dc8c")

# Tower mounts: dark chocolate with a piped icing edge.
MOUNT_PLATE = "#3a2820"
MOUNT_EDGE = "#f0e6d6"

# Buildings, caches and the drop stand on flagstone, never on the towers' chocolate or icing.
FLAGSTONE = Ramp("#7d7264", "#a89a88", "#cabfaf")

# The badge both healers carry.
HEALING_DISC = "#3a2820"
HEALING_CROSS = "#fffaf0"

TOWER_COLORS = {
    "basic": "#c8804a",
    "ice": "#e87a7a",
    "sniper": "#b0a08c",
    "cannon": "#d8c8a8",
    "lightning": "#f0c0d0",
    "railgun": "#e8e8f0",
    "sturdyWall": "#a08050",
    "shotgunTank": "#e0a040",
}

ENEMY_COLORS = {
    "minion": "#a9bccb",
    "runner": "#f0bc48",
    "tank": "#b8875a",
    "shielded": "#8fd0e8",
    "healer": "#f0a0c4",
    "boss": "#e05a4e",
    "flyer": "#efe6c8",
    "jet": "#c08ae0",
    "aegis": "#b6cf62",
    "mender": "#7ec8a8",
    "skyhold": "#88a6ee",
    "broodwing": "#d8924a",
}

REGIONS = (
    RegionPalette("The Yule Vale", "#3a323a", ("#f1f3ee", "#c0d0c5", "#83a68f", "#476c57"),
                  cliff="#5b4236", rim="#fbfaf4", track="#413941", void="#17151c"),
    RegionPalette("The Sunspice Coast", "#3f3026", ("#edd9ab", "#cf9f56", "#8a8f4e", "#7f4a30"),
                  cliff="#6a3b26", rim="#f7e8c4", track="#49382c", void="#12262c"),
    RegionPalette("The Icon Snows", "#28325a", ("#cddaf3", "#93abdc", "#5a76b6", "#354f8e"),
                  cliff="#26365f", rim="#e6edfb", track="#2f3963", void="#0c1024"),
)
