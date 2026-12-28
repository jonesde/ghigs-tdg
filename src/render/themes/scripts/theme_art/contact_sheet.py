"""Preview pages of one section: size sheets, rotation strips, frame strips, old next to new."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from .chrome import Page
from .images import DETAIL_SIZE, TONE_SIZE
from .outline import seeded_random
from .shading import SHADOW_DIRECTION, SHADOW_OPACITY
from .worlds import (REGION_COUNT, SURFACES, RegionPalette, World, enemy_draw_sizes, flying_heights,
                     old_theme, palette_of)

SHEET_SIZES = (24, 32, 60)
LARGE_SIZE = 160
HEADINGS = (0, 45, 90, 135, 180, 225, 270, 315)
UNITS_PER_SHEET = 4

TILE_UNITS = 36
TURRET_UNITS = 32.4
SENTRY_UNITS = 18
SITE_UNITS = 30
RESTING_HEADING = -45
# How TowerSpriteLayer.ts and EnemySpriteLayer.ts cast shadows.
MOUNT_SHADOW_DISTANCE = 2.5
TURRET_SHADOW_DISTANCE = 2.5
WALKER_SHADOW_DISTANCE = 2.2
FLYER_SHADOW_DISTANCE = 4
FLYER_SHADOW_DISTANCE_PER_HEIGHT = 2.2
FLYER_SHADOW_FADE_PER_HEIGHT = 0.09
FLYER_SHADOW_SPREAD_PER_HEIGHT = 0.025
SENTRY_CENTERS = (18, 54, 90)

# What the old renderer drew units and sites at.
OLD_UNIT_UNITS = 27
OLD_SITE_UNITS = 26
COMPARISON_SCALE = 3.2

# --color-gem is the one page variable the old Polymath art uses.
STYLE = """
:root{--color-gem:#9be7ff}
body{font:12px/16px sans-serif;color:#cdd3da}
.row{display:flex;align-items:center;gap:6px;margin:0 8px 6px}
.cell{position:relative;display:flex;align-items:center;justify-content:center;gap:4px;flex:none}
.cell{overflow:hidden}
.stack{position:relative;flex:none}
.stack>svg{position:absolute}
.name{flex:none;width:112px}
.dim{color:#8b949e}
h2{font:bold 13px/20px sans-serif;margin:6px 8px 2px}
svg{flex:none}
"""


class Subject(NamedTuple):
    """One thing on a sheet. `draw(pixels per world unit, heading)` gives its HTML, `extent` is
    the edge of its box in world units."""

    label: str
    name: str
    extent: float
    draw: Callable[[float, float], str]
    draw_old: Callable[[float], str]
    rotates: bool
    frames: tuple[tuple[str, str], ...] = ()


def section_pages(world: World, section: str, fragment: dict[str, Any], theme: dict[str, Any],
                  output_folder: Path) -> list[Page]:
    """`theme` is the whole theme with the fragment merged in, which supplies names and the
    turrets that stand on a base."""
    makers: dict[str, Callable[..., Iterator[Page]]] = {
        "towers": _unit_pages, "enemies": _unit_pages, "sites": _unit_pages, "ground": _ground_pages,
        "bases": _base_pages, "effects": _effect_pages, "region_maps": _map_pages, "menu": _menu_pages,
    }
    return list(makers[section](world, section, fragment, theme, output_folder))


def sized(image: str, width: float, height: float | None = None, defs: str = "", heading: float = 0,
          style: str = "") -> str:
    """The image at a pixel size, with the unit's shared defs put in front as normalize.ts does."""
    turn = f"transform:rotate({heading:g}deg);" if heading else ""
    opening, rest = image.split(">", 1)
    shared = f"<defs>{defs}</defs>" if defs else ""
    return (f'{opening} width="{width:g}" height="{width if height is None else height:g}" '
            f'style="{turn}{style}">{shared}{rest}')


def cast_shadow(image: str, pixels: float, scale: float, defs: str, heading: float, distance: float,
                opacity: float = SHADOW_OPACITY, spread: float = 1) -> str:
    """The black copy of a picture that spriteShadow.ts draws to the south-east of it."""
    offset_x, offset_y = (part * distance * scale - pixels * (spread - 1) / 2 for part in SHADOW_DIRECTION)
    style = f"left:{offset_x:.2f}px;top:{offset_y:.2f}px;filter:brightness(0) opacity({opacity:.3g})"
    return sized(image, pixels * spread, defs=defs, heading=heading, style=style)


def drawn_unit(image: str, pixels: float, defs: str, heading: float) -> str:
    return sized(image, pixels, defs=defs, heading=heading, style="left:0;top:0")


def stack(pixels: float, content: str) -> str:
    return f'<div class="stack" style="width:{pixels:g}px;height:{pixels:g}px">{content}</div>'


def mount_layers(record: dict[str, Any], scale: float) -> tuple[str, str]:
    """The shadow of a mount, and the mount."""
    defs, pixels = record.get("defs", ""), TILE_UNITS * scale
    return (stack(pixels, cast_shadow(record["mount"], pixels, scale, defs, 0, MOUNT_SHADOW_DISTANCE)),
            stack(pixels, drawn_unit(record["mount"], pixels, defs, 0)))


def turret_layers(record: dict[str, Any], scale: float, heading: float, frame_index: int = 0,
                  extent: float = TURRET_UNITS) -> tuple[str, str]:
    """The shadow of a turret, and the turret. The discharge casts the shadow of the settle frame, so
    neither a flash nor the fired shot shows in it."""
    defs, pixels = record.get("defs", ""), extent * scale
    frames = [frame["image"] for frame in record["animation"]["frames"]]
    distance = TURRET_SHADOW_DISTANCE * extent / TURRET_UNITS
    caster = frames[2 if frame_index == 1 and len(frames) > 2 else frame_index]
    return (stack(pixels, cast_shadow(caster, pixels, scale, defs, heading, distance)),
            stack(pixels, drawn_unit(frames[frame_index], pixels, defs, heading)))


def enemy_layers(enemy_id: str, record: dict[str, Any], scale: float, heading: float,
                 image: str) -> tuple[str, str]:
    """The shadow of an enemy, and the enemy. A higher flyer casts it further away, fainter and wider."""
    defs, pixels = record.get("defs", ""), enemy_draw_sizes()[enemy_id] * scale
    height, distance = flying_heights().get(enemy_id, 0), WALKER_SHADOW_DISTANCE
    if height:
        distance = FLYER_SHADOW_DISTANCE + FLYER_SHADOW_DISTANCE_PER_HEIGHT * height
    shadow = cast_shadow(image, pixels, scale, defs, heading, distance,
                         SHADOW_OPACITY * (1 - FLYER_SHADOW_FADE_PER_HEIGHT * height),
                         1 + FLYER_SHADOW_SPREAD_PER_HEIGHT * height)
    return stack(pixels, shadow), stack(pixels, drawn_unit(image, pixels, defs, heading))


def _overlaid(layers: tuple[str, str], inset: float = 0) -> str:
    return "".join(f'<div style="position:absolute;left:{inset:g}px;top:{inset:g}px">{layer}</div>'
                   for layer in layers)


def tower_tile(record: dict[str, Any], scale: float, heading: float = RESTING_HEADING,
               frame_index: int = 0) -> str:
    """Mount and turret on one tile with their shadows, at the renderer's proportions."""
    content = _overlaid(mount_layers(record, scale)) if "mount" in record else ""
    if record["animation"]:
        inset = (TILE_UNITS - TURRET_UNITS) / 2 * scale
        content += _overlaid(turret_layers(record, scale, heading, frame_index), inset)
    return stack(TILE_UNITS * scale, content)


def enemy_sprite(enemy_id: str, record: dict[str, Any], scale: float, heading: float = 0,
                 image: str | None = None) -> str:
    picture = image or record["walking"]["frames"][0]["image"]
    return stack(enemy_draw_sizes()[enemy_id] * scale,
                 _overlaid(enemy_layers(enemy_id, record, scale, heading, picture)))


def _subjects(world: World, section: str, fragment: dict[str, Any],
              theme: dict[str, Any]) -> Iterator[Subject]:
    old = old_theme(world)
    if section == "towers":
        for tower_id in fragment["towers"]:
            record = theme["towers"][tower_id]
            old_unit = old["towers"][tower_id]
            defs = record.get("defs", "")
            frames = [("mount", sized(record["mount"], 104, defs=defs))]
            clip = record["animation"]["frames"] if record["animation"] else []
            frames += [(name, sized(frame["image"], 104, defs=defs))
                       for name, frame in zip(("rest", "discharge", "settle"), clip)]
            frames += [("discharge on mount", tower_tile(record, 104 / TILE_UNITS, 0, 1))] if clip else []
            if "shot" in record:
                frames += [("shot", sized(record["shot"], 104, defs=defs)),
                           ("shot at 12 units", sized(record["shot"], 36, defs=defs))]
            yield Subject(record["name"], tower_id, TILE_UNITS,
                          lambda scale, heading, record=record: tower_tile(record, scale, heading),
                          lambda scale, unit=old_unit:
                          _old_unit(unit, "animation", scale, RESTING_HEADING),
                          bool(clip), tuple(frames))
    elif section == "enemies":
        for enemy_id in fragment["enemies"]:
            record = theme["enemies"][enemy_id]
            old_unit = old["enemies"][enemy_id]
            frames = [(f"{clip} {index}", sized(frame["image"], 84, defs=record.get("defs", "")))
                      for clip in ("walking", "attack")
                      for index, frame in enumerate(record[clip]["frames"])]
            yield Subject(record["name"], enemy_id, enemy_draw_sizes()[enemy_id],
                          lambda scale, heading, enemy_id=enemy_id, record=record:
                          enemy_sprite(enemy_id, record, scale, heading),
                          lambda scale, unit=old_unit: _old_unit(unit, "walking", scale), True,
                          tuple(frames))
    else:
        yield from _site_subjects(fragment, old)


def _old_unit(unit: dict[str, Any], clip: str, scale: float, heading: float = 0) -> str:
    """The old Polymath art paints with currentColor, which the renderer set to the unit color."""
    return sized(unit[clip]["frames"][0]["image"], OLD_UNIT_UNITS * scale, heading=heading,
                 style=f"color:{unit['color']}")


def _site_subjects(fragment: dict[str, Any], old: dict[str, Any]) -> Iterator[Subject]:
    sites, old_sites = fragment.get("sites", {}), old["sites"]
    pictures = [(f"{group} {name}", image, old_sites[group][name], SITE_UNITS, OLD_SITE_UNITS)
                for group in ("buildings", "caches") for name, image in sites.get(group, {}).items()]
    if "supplyDrop" in sites:
        pictures.append(("supply drop", sites["supplyDrop"], old_sites["supplyDrop"], SITE_UNITS,
                         OLD_SITE_UNITS))
    pictures += [(f"spawn {name}", image, old["spawns"][name], TILE_UNITS, TILE_UNITS)
                 for name, image in fragment.get("spawns", {}).items()]
    for label, image, old_image, extent, old_extent in pictures:
        yield Subject(label, "", extent,
                      lambda scale, _heading, image=image, extent=extent: sized(image, extent * scale),
                      lambda scale, image=old_image, extent=old_extent: sized(image, extent * scale),
                      False)


def _cell(content: str, fill: str, width: float, height: float) -> str:
    return (f'<div class="cell" style="background:{fill};width:{width:g}px;height:{height:g}px">'
            f"{content}</div>")


def _name(subject: Subject) -> str:
    return f'<div class="name"><b>{subject.label}</b><br><span class="dim">{subject.name}</span></div>'


def _chunks(items: Sequence[Any], size: int) -> Iterator[tuple[int, Sequence[Any]]]:
    for start in range(0, len(items), size):
        yield start // size + 1, items[start:start + size]


def _unit_pages(world: World, section: str, fragment: dict[str, Any], theme: dict[str, Any],
                output_folder: Path) -> Iterator[Page]:
    regions = palette_of(world).REGIONS
    subjects = list(_subjects(world, section, fragment, theme))
    for page_number, group in _chunks(subjects, UNITS_PER_SHEET):
        body = "".join(_size_row(subject, regions) for subject in group)
        yield Page(output_folder / f"sheet-{page_number}.png", 1180, 224 * len(group) + 8, body,
                   style=STYLE)
    rotating = [subject for subject in subjects if subject.rotates]
    for page_number, group in _chunks(rotating, 8):
        body = "".join(_rotation_row(subject, regions[index % REGION_COUNT])
                       for index, subject in enumerate(group))
        yield Page(output_folder / f"rotation-{page_number}.png", 1100, 104 * len(group) + 8, body,
                   style=STYLE)
    animated = [subject for subject in subjects if subject.frames]
    for page_number, group in _chunks(animated, 8):
        body = "".join(_frame_row(subject, regions[0]) for subject in group)
        yield Page(output_folder / f"frames-{page_number}.png", 1160, 132 * len(group) + 8, body,
                   style=STYLE)
    for page_number, group in _chunks(subjects, 8):
        size = (800, 174 * len(group) + 28)
        fills = [regions[index % REGION_COUNT] for index in range(len(group))]
        body = "".join(_comparison_row(subject, region) for subject, region in zip(group, fills))
        yield Page(output_folder / f"old-new-{page_number}.png", *size,
                   f"<h2>{world.label}, old left, new right, same zoom</h2>{body}", style=STYLE)
        # The same rows with the sides swapped at random, for a judge who must not know which
        # side is new. The page above is the key.
        swaps = [seeded_random("sides", world.folder, subject.label).random() < 0.5 for subject in group]
        body = "".join(_comparison_row(*row) for row in zip(group, fills, swaps))
        yield Page(output_folder / f"blind-{page_number}.png", *size, f"<h2>{world.label}</h2>{body}",
                   style=STYLE)


def _size_row(subject: Subject, regions: Sequence[RegionPalette]) -> str:
    large = LARGE_SIZE / subject.extent
    turned = subject.draw(large, RESTING_HEADING if subject.rotates else 0)
    cells = _cell(subject.draw(large, 0), regions[0].path, 196, 206)
    cells += _cell(turned, regions[1].terrain[1], 196, 206)
    grid = ""
    for region in regions:
        row = "".join(
            _cell("".join(subject.draw(size / subject.extent, 0) for size in reversed(SHEET_SIZES)),
                  region.fill(surface), 126, 66)
            for surface in SURFACES)
        grid += f'<div style="display:flex;gap:2px;margin-bottom:4px">{row}</div>'
    return f'<div class="row" style="height:218px">{_name(subject)}{cells}<div>{grid}</div></div>'


def _rotation_row(subject: Subject, region: RegionPalette) -> str:
    cells = ""
    for index, heading in enumerate(HEADINGS):
        pictures = "".join(subject.draw(size / subject.extent, heading) for size in (70, 24))
        cells += _cell(pictures, region.path if index % 2 else region.terrain[0], 118, 98)
    return f'<div class="row" style="gap:2px">{_name(subject)}{cells}</div>'


def _frame_row(subject: Subject, region: RegionPalette) -> str:
    cell_width = 88 if len(subject.frames) > 8 else 124
    cells = "".join(f"<div>{_cell(picture, region.path, cell_width, 108)}"
                    f'<span class="dim">{label}</span></div>' for label, picture in subject.frames)
    return f'<div class="row" style="gap:3px;height:126px">{_name(subject)}{cells}</div>'


def _comparison_row(subject: Subject, region: RegionPalette, swapped: bool = False) -> str:
    fill = region.path if subject.rotates and subject.extent != TILE_UNITS else region.terrain[1]
    heading = RESTING_HEADING if subject.extent == TILE_UNITS else 0
    cells = ""
    for scale, width in ((COMPARISON_SCALE, 200), (1, 90)):
        pair = [subject.draw_old(scale), subject.draw(scale, heading)]
        ordered = reversed(pair) if swapped else pair
        cells += "".join(_cell(picture, fill, width, 168) for picture in ordered)
    return f'<div class="row">{_name(subject)}{cells}</div>'


def _inner(image: str) -> str:
    return image.split(">", 1)[1].removesuffix("</svg>")


def _pattern(identifier: str, size: int, image: str) -> str:
    content = _inner(image) if image else ""
    return (f'<pattern id="{identifier}" patternUnits="userSpaceOnUse" width="{size}" height="{size}">'
            f"{content}</pattern>")


def _ground_defs(region_id: int, ground: dict[str, Any]) -> str:
    parts = [_pattern(f"{region_id}-{surface}", DETAIL_SIZE, record["detail"])
             for surface, record in ground["surfaces"].items()]
    return f'<defs>{"".join(parts)}{_pattern(f"{region_id}-tone", TONE_SIZE, ground["tone"])}</defs>'


def _ground_pages(world: World, _section: str, fragment: dict[str, Any], _theme: dict[str, Any],
                  output_folder: Path) -> Iterator[Page]:
    regions = palette_of(world).REGIONS
    for record in fragment["regions"]:
        region_id, ground = record["id"], record["ground"]
        heading = f"<h2>{regions[region_id].name}</h2>"
        yield Page(output_folder / f"region-{region_id}-surfaces.png", 1240, 540,
                   heading + _surface_row(region_id, ground), style=STYLE)
        decorations = "".join(
            _cell("".join(sized(image, size) for size in (120, 60, 30)), surface["fill"], 236, 126)
            for surface in ground["surfaces"].values() for image in surface["decorations"])
        if decorations:
            count = sum(len(surface["decorations"]) for surface in ground["surfaces"].values())
            height = 134 * ((count + 3) // 4) + 34
            yield Page(output_folder / f"region-{region_id}-decorations.png", 1000, height,
                       f'{heading}<div class="row" style="flex-wrap:wrap">{decorations}</div>',
                       style=STYLE)
        old_tiles = old_theme(world)["regions"][region_id]["tiles"]
        yield Page(output_folder / f"region-{region_id}-old-new.png", 1180, 480,
                   f"{heading}{_ground_comparison(region_id, ground, old_tiles)}", style=STYLE)


def _surface_rect(region_id: int, ground: dict[str, Any], surface: str, attributes: str) -> str:
    fill = ground["surfaces"][surface]["fill"]
    markup = f'<rect {attributes} fill="{fill}"/>'
    if ground["surfaces"][surface]["detail"]:
        markup += f'<rect {attributes} fill="url(#{region_id}-{surface})"/>'
    return markup


def _surface_row(region_id: int, ground: dict[str, Any]) -> str:
    """Upper row: the texture repeated twice each way. Lower row: the place where four copies
    meet, enlarged, which is where a cut mark shows."""
    rows, four_repeats = "", 'width="360" height="360"'
    for view_box in ("0 0 360 360", "140 140 80 80"):
        cells = "".join(
            f'<svg viewBox="{view_box}" width="236" height="236">'
            f"{_surface_rect(region_id, ground, surface, four_repeats)}</svg>"
            for surface in SURFACES)
        rows += f'<div class="row">{cells}</div>'
    definitions = _ground_defs(region_id, ground)
    return f'<svg width="0" height="0" style="position:absolute">{definitions}</svg>{rows}'


def _ground_comparison(region_id: int, ground: dict[str, Any], old_tiles: dict[str, Any]) -> str:
    placement = seeded_random("tiles", region_id)
    old_cells = new_cells = ""
    for row_index in range(6):
        for column_index in range(8):
            surface = SURFACES[min(4, abs(column_index - 1) if row_index < 5 else 0)]
            origin = f'x="{column_index * TILE_UNITS}" y="{row_index * TILE_UNITS}"'
            variants = old_tiles[surface]
            tile = placement.choice(variants if isinstance(variants, list) else [variants])
            quarter_turn = placement.randrange(4) * 90
            old_cells += (f'<svg {origin} width="36" height="36">'
                          f'<g transform="rotate({quarter_turn} 18 18)">{_inner(tile)}</g></svg>')
            new_cells += _surface_rect(region_id, ground, surface, f'{origin} width="36" height="36"')
    if ground["tone"]:
        new_cells += f'<rect width="288" height="216" fill="url(#{region_id}-tone)"/>'
    frame = '<svg viewBox="0 0 288 216" width="576" height="432">'
    return (f'<div class="row">{frame}{old_cells}</svg>'
            f"{frame}{_ground_defs(region_id, ground)}{new_cells}</svg></div>")


def _base_pages(world: World, _section: str, fragment: dict[str, Any], theme: dict[str, Any],
                output_folder: Path) -> Iterator[Page]:
    regions = palette_of(world).REGIONS
    for record in fragment["regions"]:
        region = regions[record["id"]]
        old_base = old_theme(world)["regions"][record["id"]]["base"]
        pictures = ((base_with_sentries(record["base"], theme["towers"], 4.5), 510),
                    (sized(record["base"], 324), 340), (sized(record["base"], 108), 124),
                    (sized(old_base, 324), 340))
        cells = "".join(_cell(picture, region.path, width, 510) for picture, width in pictures)
        body = (f"<h2>{region.name}: sentries on all pads, empty, small, old</h2>"
                f'<div class="row">{cells}</div>')
        yield Page(output_folder / f"region-{record['id']}.png", 1360, 550, body, style=STYLE)


def base_with_sentries(base_image: str, towers: dict[str, Any], scale: float) -> str:
    """Corner pads carry the basic turret, edge pads the sniper turret, as in the game. A turret that is
    not drawn yet is left out."""
    markup = sized(base_image, 108 * scale, style="left:0;top:0")
    for center_y in SENTRY_CENTERS:
        for center_x in SENTRY_CENTERS:
            on_corner = 54 not in (center_x, center_y)
            record = towers.get("basic" if on_corner else "sniper")
            if center_x == center_y == 54 or not record:
                continue
            layers = turret_layers(record, scale, RESTING_HEADING, extent=SENTRY_UNITS)
            left, top = ((center - SENTRY_UNITS / 2) * scale for center in (center_x, center_y))
            markup += f'<div style="position:absolute;left:{left:g}px;top:{top:g}px">{_overlaid(layers)}</div>'
    return stack(108 * scale, markup)


def _effect_pages(world: World, _section: str, fragment: dict[str, Any], _theme: dict[str, Any],
                  output_folder: Path) -> Iterator[Page]:
    effects, regions = fragment["effects"], palette_of(world).REGIONS
    defs = effects.get("defs", "")
    def at_sizes(image: str, sizes: tuple[int, ...]) -> str:
        return "".join(sized(image, size, defs=defs) for size in sizes)

    chips = "".join(_cell(at_sizes(chip, (96, 32, 10)), regions[0].path, 180, 110)
                    for chip in effects["chips"])
    rows = ""
    for fill in (regions[0].path, regions[1].terrain[0], regions[2].terrain[2]):
        frames = "".join(_cell(at_sizes(frame["image"], (100, 28)), fill, 142, 108)
                         for frame in effects["death"]["frames"])
        rows += f'<div class="row" style="gap:2px">{frames}</div>'
    yield Page(output_folder / "effects.png", 1200, 510,
               f'<h2>{world.label} chips and death</h2><div class="row">{chips}</div>{rows}', style=STYLE)


def _map_pages(world: World, _section: str, fragment: dict[str, Any], theme: dict[str, Any],
               output_folder: Path) -> Iterator[Page]:
    regions = palette_of(world).REGIONS
    for record in fragment["regions"]:
        region_id = record["id"]
        overlay = _map_overlay(theme["regions"][region_id]["mapLayout"])
        old_image = old_theme(world)["regions"][region_id]["mapImage"]
        with_nodes = record["mapImage"].removesuffix("</svg>") + overlay + "</svg>"
        yield Page(output_folder / f"region-{region_id}.png", 1100, 700,
                   sized(with_nodes, 1100, 700), style=STYLE)
        yield Page(output_folder / f"region-{region_id}-old-new.png", 1420, 480,
                   f"<h2>{regions[region_id].name}, old left, new right</h2>"
                   f'<div class="row">{sized(old_image, 700, 445)}'
                   f'{sized(record["mapImage"], 700, 445)}</div>', style=STYLE)


def _map_overlay(layout: dict[str, Any]) -> str:
    """The markers RegionMap.vue puts on top, so the art can be judged under them."""
    positions = {(node["kind"], node["level"]): (node["x"], node["y"]) for node in layout["nodes"]}
    markup = ""
    for connection in layout["connections"]:
        start, end = (positions[(node["kind"], node["level"])]
                      for node in (connection["from"], connection["to"]))
        markup += (f'<path d="M{start[0]} {start[1]}L{end[0]} {end[1]}" stroke="#fff" stroke-width="3" '
                   f'stroke-dasharray="8 6" opacity=".6"/>')
    for (kind, level), (center_x, center_y) in positions.items():
        radius = 22 if kind == "level" else 17
        markup += (f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="#1b2027" stroke="#fff" '
                   f'stroke-width="2"/><text x="{center_x}" y="{center_y + 5}" fill="#fff" '
                   f'text-anchor="middle" font-size="15">{level}</text>')
    return markup


def _menu_pages(world: World, _section: str, fragment: dict[str, Any], _theme: dict[str, Any],
                output_folder: Path) -> Iterator[Page]:
    image, old_image = fragment["menuBackground"], old_theme(world)["menuBackground"]
    yield Page(output_folder / "menu.png", 1600, 900, sized(image, 1600, 900), style=STYLE)
    yield Page(output_folder / "menu-old-new.png", 1420, 560,
               f"<h2>{world.label}, old left, new right, and the world cards</h2>"
               f'<div class="row">{sized(old_image, 700, 394)}{sized(image, 700, 394)}</div>'
               f'<div class="row">{sized(old_image, 340, 100)}'
               f'{sized(image, 340, 100)}</div>', style=STYLE)
