"""The three worlds, their data files, and the unit facts the art depends on."""

from __future__ import annotations

import importlib
import json
import re
import subprocess
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

PACKAGE_FOLDER = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_FOLDER.parents[4]
DATA_FOLDER = PROJECT_ROOT / "src" / "render" / "themes" / "data"
PREVIEW_FOLDER = PROJECT_ROOT / "tmp" / "art"

# The last commit with the art that this package replaces. Previews show it as the old side.
OLD_ART_COMMIT = "5bb0e69"

SECTIONS = ("towers", "enemies", "ground", "sites", "bases", "effects", "region_maps", "menu")
SURFACES = ("path", "terrain1", "terrain2", "terrain3", "terrain4")
BUILDINGS = ("armory", "magazine", "beacon", "foundry", "clocktower", "aviary")
CACHE_STATES = ("sealed", "unlocked", "broken")
SPAWN_STATES = ("closed", "open", "transition")
REGION_COUNT = 3

# The wall never aims, and lightning is drawn as a bolt.
TOWERS_WITHOUT_TURRET = ("sturdyWall",)
TOWERS_WITHOUT_SHOT = ("sturdyWall", "lightning")


class World(NamedTuple):
    folder: str
    theme_id: str
    label: str
    theme_file: str
    menu_file: str


WORLDS = {
    world.folder: world
    for world in (
        World("polymath", "default", "Polymath", "default-map-theme.json", "default-menu.json"),
        World("aftermath", "the-aftermath", "Aftermath", "the-aftermath.json", "the-aftermath-menu.json"),
        World("chrithmath", "chrithmath", "Chrithmath", "chrithmath.json", "chrithmath-menu.json"),
    )
}


class RegionPalette(NamedTuple):
    """`terrain` runs from height 1 to height 4."""

    name: str
    path: str
    terrain: tuple[str, str, str, str]
    cliff: str
    rim: str
    track: str
    void: str

    def fill(self, surface: str) -> str:
        return self.path if surface == "path" else self.terrain[SURFACES.index(surface) - 1]


def id_prefix(world_folder: str, unit: str) -> str:
    """What every id of a unit starts with. A texture repeats its ids a hundred times, so the world is
    one letter and ground units are shortened: `p-g0t2-` is terrain 2 in region 0 of Polymath."""
    short_unit = re.sub(r"^ground(\d)-(p|t)(?:ath|errain)", r"g\1\2", unit)
    return f"{world_folder[0]}-{short_unit}-"


def section_module(world: World, section: str) -> ModuleType:
    return importlib.import_module(f"theme_art.{world.folder}.{section}")


def palette_of(world: World) -> ModuleType:
    return importlib.import_module(f"theme_art.{world.folder}.palette")


@cache
def old_theme(world: World) -> dict:
    """The theme as OLD_ART_COMMIT has it, read from git without touching the working tree."""
    data_path = (DATA_FOLDER / world.theme_file).relative_to(PROJECT_ROOT).as_posix()
    shown = subprocess.run(["git", "show", f"{OLD_ART_COMMIT}:{data_path}"], cwd=PROJECT_ROOT,
                           capture_output=True, check=True, timeout=30)
    return json.loads(shown.stdout.decode("utf-8"))


def region_node_positions(world: World, region_id: int) -> dict[tuple[str, int], tuple[float, float]]:
    """Where the map screen puts its level markers. The nodes live only in the theme file and do
    not move, so a region map is drawn around them."""
    theme = json.loads((DATA_FOLDER / world.theme_file).read_text(encoding="utf-8"))
    nodes = theme["regions"][region_id]["mapLayout"]["nodes"]
    return {(node["kind"], node["level"]): (node["x"], node["y"]) for node in nodes}


def tower_names() -> tuple[str, ...]:
    """The towers of the game. Every world has a color for each of them."""
    return tuple(palette_of(next(iter(WORLDS.values()))).TOWER_COLORS)


@cache
def enemy_draw_sizes() -> dict[str, float]:
    """World units each enemy is drawn at. The renderer owns the table, so it is read from there."""
    source_path = PROJECT_ROOT / "src" / "render" / "enemyDrawSize.ts"
    table = re.search(r"enemyDrawSizes[^{]*\{([^}]*)\}", source_path.read_text(encoding="utf-8"))
    if not table:
        raise ValueError(f"{source_path}: no enemyDrawSizes table found")
    return {name: float(size) for name, size in re.findall(r"(\w+):\s*([\d.]+)", table[1])}


@cache
def flying_heights() -> dict[str, float]:
    """Height of the enemies that fly. It only moves their shadow, and it lifts the lane width
    limit."""
    pack_path = PROJECT_ROOT / "src" / "content" / "data" / "enemies.json"
    enemy_types = json.loads(pack_path.read_text(encoding="utf-8"))["types"]
    heights = {name: stats["flyingHeight"] for name, stats in enemy_types.items()}
    return {name: height for name, height in heights.items() if height > 0}
