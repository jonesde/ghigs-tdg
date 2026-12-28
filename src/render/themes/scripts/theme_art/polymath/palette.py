"""Drafting table: slate, ivory scale rule, steel, brass and colored glass."""

from __future__ import annotations

from ..color import Ramp, darken, lighten
from ..worlds import RegionPalette

INK = "#171b20"

SLATE = Ramp("#1e252b", "#2b333a", "#46525b")
SLATE_RIM = "#c3c6bb"
IVORY = Ramp("#9b8f74", "#d9cdae", "#f1e8d0")
STEEL = Ramp("#4a545c", "#8a969e", "#c4cdd2")
BRASS = Ramp("#7a5a26", "#b98f40", "#e8cd84")
COPPER = Ramp("#8a5a38", "#c98a5c", "#eab08a")
WALNUT = Ramp("#3f2e20", "#5f4630", "#8a6a4a")

# The nose mark at +X on ground enemies, and the hot core of every discharge.
CHALK = "#fff6e0"

# Buildings, caches and the drop stand on this apron, never on the towers' slate.
LIMESTONE = Ramp("#8f9288", "#c3c6bb", "#dfe1d8")

# Dark disc under the healing plus of Healer and Mender.
HEALING_DISC = "#1e252b"

TOWER_COLORS = {
    "basic": "#8fbc8f",
    "ice": "#9be7ff",
    "sniper": "#ffd84d",
    "cannon": "#ff8a4d",
    "lightning": "#8fb4ff",
    "railgun": "#c98aff",
    "sturdyWall": "#b08968",
    "shotgunTank": "#eab08a",
}

ENEMY_COLORS = {
    "minion": "#f06c7a",
    "runner": "#ffd84d",
    "tank": "#93a4b4",
    "shielded": "#5fd0ff",
    "healer": "#5fff8a",
    "boss": "#c98aff",
    "flyer": "#b8e0f0",
    "jet": "#ff7a3c",
    "aegis": "#8ea2ff",
    "mender": "#66d9a5",
    "skyhold": "#4d9be8",
    "broodwing": "#e8a13c",
}

BUILDING_COLORS = {
    "armory": "#e07040",
    "magazine": "#d0a040",
    "beacon": "#70a0e0",
    "foundry": "#d05050",
    "clocktower": "#b070e0",
    "aviary": "#40c0a0",
}

REGIONS = (
    RegionPalette("Verdant Marches", "#3f321f", ("#749e58", "#5c8b4a", "#42723e", "#29502d"),
                  cliff="#33281a", rim="#a9c88c", track="#4a3c2a", void="#12180f"),
    RegionPalette("Sunscorch Coast", "#24363c", ("#cbb27e", "#b18a50", "#995f49", "#6f3f38"),
                  cliff="#41271e", rim="#e0c998", track="#2e4046", void="#0f181c"),
    RegionPalette("Thornpeak Wilds", "#3b3433", ("#a89e8c", "#74819a", "#67734f", "#48465f"),
                  cliff="#292630", rim="#c3c2c0", track="#463e3c", void="#131118"),
)


class FacetColors:
    """Shades of one solid by facet height. Top and main facets together cover at least 60% of
    it, and the edge line runs all round directly inside the ink."""

    def __init__(self, color: str) -> None:
        self.main = color
        self.top = lighten(color, 0.2)
        self.outer = darken(color, 0.15)
        self.rear = darken(color, 0.25)
        self.edge = lighten(color, 0.4)
