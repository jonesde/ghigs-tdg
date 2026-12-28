"""A game scene on a catalog map, with everything the section modules have drawn so far.

The ground and the places of the props come from the renderer itself, through scene_board.mjs. What is
not drawn yet is left out, and a region without ground art shows its plain fills.
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from collections import deque
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from .chrome import Page
from .contact_sheet import (SITE_UNITS, STYLE, TILE_UNITS, TURRET_UNITS, base_with_sentries, enemy_layers,
                            mount_layers, sized, turret_layers)
from .outline import Point, seeded_random
from .worlds import (DATA_FOLDER, PROJECT_ROOT, SURFACES, World, enemy_draw_sizes, flying_heights,
                     palette_of)
from .writer import build_surroundings

BOARD_SCRIPT = Path(__file__).resolve().parents[1] / "scene_board.mjs"
BUNDLE_FOLDER = PROJECT_ROOT / "tmp"
BOARD_TIMEOUT_SECONDS = 60

SECTION_COLUMNS, SECTION_ROWS = 15, 10
PIXELS_PER_UNIT = (1.25, 2.5, 5)

TOWER_COUNT = 12
# Groups of walkers with a free stretch behind each, where the ground of the lane shows.
WALKERS_PER_GROUP = 5
WALKER_GAP = 5
GROUP_GAP = 2 * TILE_UNITS
FLYER_COUNT = 5
UNPOWERED_STYLE = "opacity:.75;filter:saturate(.3)"

Cell = tuple[int, int]


class Section(NamedTuple):
    """The part of the map that is shown, in tiles."""

    left: int
    top: int
    columns: int
    rows: int

    def holds(self, cell: Cell) -> bool:
        return 0 <= cell[0] - self.left < self.columns and 0 <= cell[1] - self.top < self.rows


class Layer(NamedTuple):
    """HTML whose square of `extent` world units is centered on a point of the map."""

    center: Point
    extent: float
    draw_order: int
    markup: str


def scene_pages(world: World, region_id: int, output_folder: Path) -> list[Page]:
    art = build_surroundings(world, ("towers", "enemies", "ground", "sites", "bases"))
    ground = _region_field(art, "ground", region_id, "ground") or _plain_ground(world, region_id)
    board = _board(world, region_id, ground)
    section = Section(**board["section"])
    lane = _lane(board)
    towers = _tower_cells(board, section, art, region_id)
    sites = _site_cells(board, section, art, set(towers), region_id)
    taken = {*towers, *sites}
    ground_svg = board["markup"] + "".join(
        prop["markup"] for prop in board["props"] if (prop["column"], prop["row"]) not in taken)
    pages = []
    for scale in PIXELS_PER_UNIT:
        layers = [*_site_layers(sites, set(towers), scale),
                  *_marker_layers(board, art, region_id, scale),
                  *_unit_layers(board, art, lane, towers, section, scale)]
        width, height = (round(count * TILE_UNITS * scale) for count in (section.columns, section.rows))
        view_box = " ".join(str(count * TILE_UNITS) for count in section)
        body = (f'<svg viewBox="{view_box}" width="{width}" height="{height}" '
                f'style="position:absolute;left:0;top:0">{ground_svg}</svg>')
        for layer in sorted(layers, key=lambda layer: layer.draw_order):
            left, top = ((middle - layer.extent / 2 - start * TILE_UNITS) * scale
                         for middle, start in zip(layer.center, section))
            body += (f'<div style="position:absolute;left:{left:.2f}px;top:{top:.2f}px">'
                     f"{layer.markup}</div>")
        pages.append(Page(output_folder / f"region-{region_id}-at-{scale:g}.png", width, height, body,
                          ground["void"], STYLE))
    return pages


def _region_field(art: dict[str, Any], section: str, region_id: int, field: str) -> Any:
    records = art.get(section, {}).get("regions", [])
    return next((record[field] for record in records if record["id"] == region_id), None)


def _plain_ground(world: World, region_id: int) -> dict[str, Any]:
    region = palette_of(world).REGIONS[region_id]
    surfaces = {surface: {"fill": region.fill(surface), "detail": "", "decorations": []}
                for surface in SURFACES}
    return {"surfaces": surfaces, "tone": "", "cliff": region.cliff, "rim": region.rim,
            "track": region.track, "void": region.void}


def _board(world: World, region_id: int, ground: dict[str, Any]) -> dict[str, Any]:
    theme = json.loads((DATA_FOLDER / world.theme_file).read_text(encoding="utf-8"))
    request = {"regionId": region_id, "maps": theme.get("maps"), "ground": ground,
               "columns": SECTION_COLUMNS, "rows": SECTION_ROWS}
    # Inside the project, so that the bundle finds node_modules, and in a folder of its own, because
    # several artists may draw scenes at the same time.
    BUNDLE_FOLDER.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUNDLE_FOLDER, prefix="scene-board-") as folder:
        bundle_path = Path(folder) / "scene_board.mjs"
        _run(["npx", "esbuild", str(BOARD_SCRIPT), "--bundle", "--platform=node", "--format=esm",
              "--alias:@=./src", "--external:jsdom", "--log-level=error", f"--outfile={bundle_path}"])
        return json.loads(_run(["node", str(bundle_path)], json.dumps(request)))


def _run(command: list[str], text: str = "") -> str:
    finished = subprocess.run(command, input=text, cwd=PROJECT_ROOT, capture_output=True, text=True,
                              timeout=BOARD_TIMEOUT_SECONDS, check=False)
    if finished.returncode:
        raise RuntimeError(f"{command[0]} failed: {finished.stderr[-800:]}")
    return finished.stdout


def _center(cell: Cell) -> Point:
    return (cell[0] + 0.5) * TILE_UNITS, (cell[1] + 0.5) * TILE_UNITS


def _cells(board: dict[str, Any], tile_types: tuple[str, ...]) -> list[Cell]:
    return [(column, row) for row, tiles in enumerate(board["cells"])
            for column, tile in enumerate(tiles) if tile["type"] in tile_types]


def _neighbors(cell: Cell) -> list[Cell]:
    return [(cell[0] + 1, cell[1]), (cell[0], cell[1] + 1), (cell[0] - 1, cell[1]), (cell[0], cell[1] - 1)]


def _lane(board: dict[str, Any]) -> list[Point]:
    """Tile centers from the first spawn to the base along the shortest way."""
    walkable = set(_cells(board, ("path", "spawn", "base")))
    start, goal = ((place["x"], place["y"]) for place in (board["spawns"][0], board["base"]))
    came_from: dict[Cell, Cell | None] = {start: None}
    waiting = deque([start])
    while waiting and goal not in came_from:
        cell = waiting.popleft()
        for neighbor in _neighbors(cell):
            if neighbor in walkable and neighbor not in came_from:
                came_from[neighbor] = cell
                waiting.append(neighbor)
    route, step = [], goal if goal in came_from else None
    while step:
        route.append(_center(step))
        step = came_from[step]
    return route[::-1]


def _place_on(route: Sequence[Point], distance: float) -> Point:
    remaining = max(0.0, distance)
    for (start_x, start_y), (end_x, end_y) in zip(route, route[1:]):
        length = math.dist((start_x, start_y), (end_x, end_y))
        if remaining <= length:
            share = remaining / length
            return start_x + (end_x - start_x) * share, start_y + (end_y - start_y) * share
        remaining -= length
    return route[-1]


def _heading(start: Point, end: Point) -> float:
    return math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))


def _tower_cells(board: dict[str, Any], section: Section, art: dict[str, Any],
                 region_id: int) -> dict[Cell, tuple[str, dict[str, Any]]]:
    """Towers beside the lane, never two in a row, so the ground stays in view between them."""
    drawn = list(art.get("towers", {}).get("towers", {}).items())
    path_cells = set(_cells(board, ("path",)))
    free = [cell for cell in _cells(board, ("terrain",))
            if section.holds(cell) and path_cells.intersection(_neighbors(cell))]
    seeded_random("scene-towers", region_id).shuffle(free)
    placed: dict[Cell, tuple[str, dict[str, Any]]] = {}
    for cell in free:
        if drawn and len(placed) < TOWER_COUNT and not placed.keys() & set(_neighbors(cell)):
            placed[cell] = drawn[len(placed) % len(drawn)]
    return placed


def _site_cells(board: dict[str, Any], section: Section, art: dict[str, Any], towers: set[Cell],
                region_id: int) -> dict[Cell, tuple[str, str]]:
    """The group and the picture of each building, cache and drop. Every second building stands beside
    a tower and is powered, as long as there is room."""
    drawn = art.get("sites", {}).get("sites", {})
    pictures = [(group, image) for group in ("buildings", "caches")
                for image in drawn.get(group, {}).values()]
    pictures += [("supplyDrop", drawn["supplyDrop"])] if "supplyDrop" in drawn else []
    if len(drawn.get("buildings", {})) == 1:
        pictures *= 2
    free = [cell for cell in _cells(board, ("terrain",)) if section.holds(cell) and cell not in towers]
    seeded_random("scene-sites", region_id).shuffle(free)
    placed: dict[Cell, tuple[str, str]] = {}
    for index, picture in enumerate(pictures):
        wanted = [cell for cell in free if _is_powered(cell, towers) == (index % 2 == 0)] or free
        if wanted:
            placed[wanted[0]] = picture
            free.remove(wanted[0])
    return placed


def _is_powered(cell: Cell, towers: set[Cell]) -> bool:
    return any(max(abs(cell[0] - column), abs(cell[1] - row)) == 1 for column, row in towers)


def _site_layers(sites: dict[Cell, tuple[str, str]], towers: set[Cell], scale: float) -> Iterator[Layer]:
    for cell, (group, image) in sites.items():
        is_unpowered = group == "buildings" and not _is_powered(cell, towers)
        yield Layer(_center(cell), SITE_UNITS, 0,
                    sized(image, SITE_UNITS * scale, style=UNPOWERED_STYLE if is_unpowered else ""))


def _marker_layers(board: dict[str, Any], art: dict[str, Any], region_id: int,
                   scale: float) -> Iterator[Layer]:
    spawn_art = art.get("sites", {}).get("spawns", {}).get("open")
    if spawn_art:
        for spawn in board["spawns"]:
            yield Layer(_center((spawn["x"], spawn["y"])), TILE_UNITS, 0,
                        sized(spawn_art, TILE_UNITS * scale))
    base_art = _region_field(art, "bases", region_id, "base")
    if base_art:
        markup = base_with_sentries(base_art, art.get("towers", {}).get("towers", {}), scale)
        yield Layer(_center((board["base"]["x"], board["base"]["y"])), 3 * TILE_UNITS, 0, markup)


def _unit_layers(board: dict[str, Any], art: dict[str, Any], lane: list[Point],
                 towers: dict[Cell, tuple[str, dict[str, Any]]], section: Section,
                 scale: float) -> Iterator[Layer]:
    """In the draw order of PixiWorldRenderer.ts: mount shadows, walker shadows, mounts, turret shadows,
    turrets, flyer shadows, walkers, flyers."""
    enemies = art.get("enemies", {}).get("enemies", {})
    walkers = [enemy_id for enemy_id in enemies if enemy_id not in flying_heights()]
    flyers = [enemy_id for enemy_id in enemies if enemy_id in flying_heights()]
    lane_length = sum(math.dist(start, end) for start, end in zip(lane, lane[1:]))
    targets: list[Point] = []
    distance = 0.5 * TILE_UNITS
    # The last tiles before the base stay free, where the game would have removed them.
    while walkers and distance < lane_length - 2 * TILE_UNITS:
        index = len(targets)
        enemy_id, following_id = (walkers[number % len(walkers)] for number in (index, index + 1))
        position = _place_on(lane, distance)
        targets.append(position)
        heading = _heading(_place_on(lane, distance - 9), _place_on(lane, distance + 9))
        yield from _enemy_pair(enemies, enemy_id, position, heading, index, scale, 1, 6)
        sizes = enemy_draw_sizes()
        distance += (sizes[enemy_id] + sizes[following_id]) / 2 + WALKER_GAP
        distance += GROUP_GAP if index % WALKERS_PER_GROUP == WALKERS_PER_GROUP - 1 else 0
    first, last = lane[0], _center((board["base"]["x"], board["base"]["y"]))
    for index in range(FLYER_COUNT if flyers else 0):
        share = (index + 0.6) / (FLYER_COUNT + 0.6)
        side = (-1) ** index * 26
        position = (first[0] + (last[0] - first[0]) * share, first[1] + (last[1] - first[1]) * share + side)
        yield from _enemy_pair(enemies, flyers[index % len(flyers)], position, _heading(position, last),
                               3 * index, scale, 5, 7)
    for index, (cell, (_tower_id, record)) in enumerate(towers.items()):
        center = _center(cell)
        if "mount" in record:
            shadow, mount = mount_layers(record, scale)
            yield Layer(center, TILE_UNITS, 0, shadow)
            yield Layer(center, TILE_UNITS, 2, mount)
        if record["animation"]:
            target = min(targets, key=lambda place: math.dist(place, center), default=(0, 0))
            # Every third tower fires.
            frame_index = int(index % 3 == 1)
            shadow, turret = turret_layers(record, scale, _heading(center, target), frame_index)
            yield Layer(center, TURRET_UNITS, 3, shadow)
            yield Layer(center, TURRET_UNITS, 4, turret)


def _enemy_pair(enemies: dict[str, Any], enemy_id: str, position: Point, heading: float,
                frame_index: int, scale: float, shadow_order: int, order: int) -> Iterator[Layer]:
    record = enemies[enemy_id]
    frames = record["walking"]["frames"]
    shadow, sprite = enemy_layers(enemy_id, record, scale, heading,
                                  frames[frame_index % len(frames)]["image"])
    yield Layer(position, enemy_draw_sizes()[enemy_id], shadow_order, shadow)
    yield Layer(position, enemy_draw_sizes()[enemy_id], order, sprite)
