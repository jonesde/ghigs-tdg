"""Rules a fragment has to meet before the writer accepts it.

Every function returns a list of problems, so one run names all of them. What needs pixels
(coverage, contrast as drawn, silhouettes) is measured by tmp/art-tools/measure.py instead.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterator
from typing import Any

from .budgets import (DECORATION_KILOBYTES, DETAIL_KILOBYTES, FRAME_KILOBYTES, SHARES, TONE_KILOBYTES,
                      UNIT_DEFS_KILOBYTES, share_problems, size_problems)
from .color import contrast_ratio, hex_channels, relative_luminance
from .frames import ATTACK_FRAME_COUNT, FIRE_STATES, WALK_FRAME_COUNT
from .images import (BASE_BOX, DETAIL_BOX, DETAIL_SIZE, EFFECT_DRAW_SIZE, MAP_BOX, MENU_BOX, MOUNT_BOX,
                     PEN, TONE_BOX, TONE_SIZE, TURRET_BOX, UNIT_BOX)
from .ink_bounds import corner_reach, frame_ink_box, frame_ink_reach, ink_shapes
from .worlds import (BUILDINGS, CACHE_STATES, REGION_COUNT, SPAWN_STATES, SURFACES,
                     TOWERS_WITHOUT_SHOT, TOWERS_WITHOUT_TURRET, World, enemy_draw_sizes,
                     flying_heights, id_prefix, palette_of)

TURRET_REACH = 16.0
GROUND_ENEMY_WIDTH = 34.0
# Coordinates carry two decimals, and a frame's extent adds up several of them.
INK_SLACK = 0.05
# GroundDecorationLayer.ts moves a prop by up to 4 units in its 36-unit cell, and leaves room for this
# reach toward the corners, which are cut off where they face the path.
PROP_SIDE_REACH = 14.0
PROP_CORNER_REACH = 13.2

MINIMUM_ENEMY_CONTRAST = 3.0
MINIMUM_TERRAIN_STEP = 0.06
# Dark enough for enemies to stand out, light enough for a shadow to stay visible.
PATH_LUMINANCE_RANGE = (0.030, 0.040)

# Everything that ink_bounds measures, and what it may leave out.
DRAWING_TAGS = {"svg", "g", "defs", "use", "path", "circle", "ellipse", "rect", "line", "polygon",
                "polyline", "linearGradient", "radialGradient", "stop", "clipPath", "mask", "pattern"}
BANNED_ATTRIBUTES = {"style", "class", "filter"}
# These reach further than half the stroke width, which is how ink_bounds measures a stroke.
FAR_REACHING_PENS = {("stroke-linejoin", "miter"), ("stroke-linecap", "square")}
PAINT_ATTRIBUTES = ("fill", "stroke", "stop-color")
GRADIENT_TAGS = {"linearGradient", "radialGradient"}
REFERENCE = re.compile(r"url\(#([^)]+)\)|href=['\"]#([^'\"]+)")
IDENTIFIER = re.compile(r""" id=['"]([^'"]+)""")
EXTERNAL_REFERENCE = re.compile(r"url\((?!#)|href=['\"](?!#)")
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b")
# Fields of a tower or enemy that no record carries.
KEPT_UNIT_FIELDS = ("name", "icon", "shape")
REGION_COLORS = ("cliff", "rim", "track", "void")

SECTION_FIELDS = {
    "towers": {"towers"}, "enemies": {"enemies"}, "ground": {"regions"}, "sites": {"sites", "spawns"},
    "bases": {"regions"}, "effects": {"effects"}, "region_maps": {"regions"}, "menu": {"menuBackground"},
}
REGION_FIELD_OF_SECTION = {"ground": "ground", "bases": "base", "region_maps": "mapImage"}

# Needed and optional fields of each kind of record. A misspelled field would drop its art silently.
TOWER_FIELDS = ({"color", "mount", "animation"}, {"defs", "shot"})
ENEMY_FIELDS = ({"color", "walking", "attack"}, {"defs"})
GROUND_FIELDS = ({"surfaces", "tone", *REGION_COLORS}, set())
SURFACE_FIELDS = ({"fill", "detail", "decorations"}, set())
SITE_FIELDS = (set(), {"buildings", "caches", "supplyDrop"})
EFFECT_FIELDS = ({"chips", "death"}, {"defs"})


def fragment_problems(world: World, section: str, fragment: dict[str, Any]) -> list[str]:
    foreign = set(fragment) - SECTION_FIELDS[section]
    if foreign:
        return [f"{section} may not write {', '.join(sorted(foreign))}"]
    if not fragment:
        return [f"{section}: build() returned nothing, None means that there is no art yet"]
    checks = {
        "towers": _tower_problems, "enemies": _enemy_problems, "ground": _ground_problems,
        "sites": _site_problems, "bases": _base_problems, "effects": _effect_problems,
        "region_maps": _region_map_problems, "menu": _menu_problems,
    }
    if section in REGION_FIELD_OF_SECTION:
        problems = list(_region_problems(section, fragment["regions"]))
        if problems:
            return problems
    return list(checks[section](world, fragment))


def _field_problems(label: str, record: dict[str, Any], fields: tuple[set[str], set[str]]) -> list[str]:
    needed, optional = fields
    problems = [f"{label}: has no {field}" for field in sorted(needed - set(record))]
    unknown = sorted(set(record) - needed - optional)
    return problems + [f"{label}: {field} is not a field of it" for field in unknown]


def _region_problems(section: str, records: list[dict[str, Any]]) -> Iterator[str]:
    region_ids = [record.get("id") for record in records]
    for region_id in region_ids:
        if region_id not in range(REGION_COUNT):
            yield f"{section}: there is no region {region_id}"
        elif region_ids.count(region_id) > 1:
            yield f"{section}: region {region_id} is there {region_ids.count(region_id)} times"
    for record in records:
        yield from _field_problems(f"{section} region {record.get('id')}", record,
                                   ({"id", REGION_FIELD_OF_SECTION[section]}, set()))


def palette_problems(world: World) -> list[str]:
    """Contrast the colors promise before anything is drawn."""
    palette = palette_of(world)
    problems = []
    if len(palette.REGIONS) != REGION_COUNT:
        problems.append(f"{world.folder} palette: needs {REGION_COUNT} regions")
    ground_enemies = {name: color for name, color in palette.ENEMY_COLORS.items()
                      if name not in flying_heights()}
    for region in palette.REGIONS:
        path_luminance = relative_luminance(region.path)
        if not PATH_LUMINANCE_RANGE[0] <= path_luminance <= PATH_LUMINANCE_RANGE[1]:
            problems.append(f"{region.name}: path luminance {path_luminance:.3f} is outside "
                            f"{PATH_LUMINANCE_RANGE[0]} to {PATH_LUMINANCE_RANGE[1]}")
        levels = [relative_luminance(fill) for fill in region.terrain]
        for height, (lower, higher) in enumerate(zip(levels, levels[1:]), start=1):
            if lower - higher < MINIMUM_TERRAIN_STEP:
                problems.append(f"{region.name}: terrain{height + 1} is only {lower - higher:.3f} "
                                f"darker than terrain{height}")
        if not path_luminance < relative_luminance(region.track) < levels[-1]:
            problems.append(f"{region.name}: the track must lie between the path and terrain4")
        for surface_name, surface_color in (("path", region.path), ("track", region.track)):
            for enemy_id, enemy_color in ground_enemies.items():
                contrast = contrast_ratio(enemy_color, surface_color)
                if contrast < MINIMUM_ENEMY_CONTRAST:
                    problems.append(f"{region.name}: {enemy_id} {enemy_color} reaches only "
                                    f"{contrast:.2f}:1 on the {surface_name}")
    return problems


def image_problems(label: str, image: str, view_box: str, id_prefix: str, defs: str = "",
                   kilobyte_limit: float | None = None) -> list[str]:
    problems = []
    opening = f'<svg viewBox="{view_box}"'
    if not image.startswith(opening) or image.count("<svg") != 1 or not image.endswith("</svg>"):
        problems.append(f"{label}: must be one <svg> with viewBox {view_box}")
    if "stroke=" in image and PEN not in image:
        problems.append(f"{label}: strokes need the round pen that the wrappers in images.py set")
    if kilobyte_limit:
        problems += size_problems(label, image, kilobyte_limit)
    return problems + _markup_problems(label, image, defs, id_prefix)


def _markup_problems(label: str, markup: str, defs: str, id_prefix: str) -> list[str]:
    problems = []
    try:
        root = ElementTree.fromstring(f"<svg><defs>{defs}</defs>{markup}</svg>")
    except ElementTree.ParseError as parse_error:
        return [f"{label}: not well-formed, {parse_error}"]
    foreign_tags = sorted({node.tag for node in root.iter()} - DRAWING_TAGS)
    if foreign_tags:
        named = ", ".join(f"<{tag}>" for tag in foreign_tags)
        problems.append(f"{label}: {named} is not allowed in a picture")
    if EXTERNAL_REFERENCE.search(markup + defs):
        problems.append(f"{label}: refers to something outside the picture")
    for node in root.iter():
        for name, value in node.items():
            if name in BANNED_ATTRIBUTES or name.startswith("on"):
                problems.append(f"{label}: the attribute {name}={value!r} is not allowed in a picture")
            elif (name, value) in FAR_REACHING_PENS:
                problems.append(f"{label}: {name} {value} reaches further than it is measured, keep it round")
    identifiers = [node.get("id", "") for node in root.iter() if node.get("id")]
    for identifier in sorted({name for name in identifiers if identifiers.count(name) > 1}):
        problems.append(f"{label}: id {identifier} is defined twice")
    for identifier in identifiers:
        if not identifier.startswith(id_prefix):
            problems.append(f"{label}: id {identifier} must start with {id_prefix}")
    references = {first or second for first, second in REFERENCE.findall(markup + defs)}
    for missing in sorted(references - set(identifiers)):
        problems.append(f"{label}: refers to #{missing}, which the unit does not define")
    for node in root.iter():
        if node.tag in GRADIENT_TAGS:
            gradient_text = ElementTree.tostring(node, encoding="unicode")
            if "currentColor" in gradient_text or "var(" in gradient_text:
                problems.append(f"{label}: gradient {node.get('id')} needs literal colors")
    if not problems:
        try:
            ink_shapes(markup, defs)
        except ValueError as reason:
            problems.append(f"{label}: cannot be measured, {reason}")
    return problems


def _defs_problems(label: str, record: dict[str, Any], images: list[str]) -> Iterator[str]:
    yield from _repeated_id_problems(label, images)
    defs = record.get("defs", "")
    if not defs:
        return
    yield from size_problems(f"{label} defs", defs, UNIT_DEFS_KILOBYTES)
    used = {first or second for first, second in REFERENCE.findall("".join(images) + defs)}
    for identifier in IDENTIFIER.findall(defs):
        if identifier not in used:
            yield f"{label}: {identifier} is defined but never used"


def _repeated_id_problems(label: str, images: list[str]) -> Iterator[str]:
    """The SVG renderer has all pictures of a unit on the page at once. When two of them give one id to
    different things, both show the first one."""
    first_content: dict[str, str] = {}
    repeated = set()
    for image in images:
        try:
            root = ElementTree.fromstring(image)
        except ElementTree.ParseError:
            continue
        for node in root.iter():
            identifier = node.get("id")
            if identifier:
                content = ElementTree.tostring(node, encoding="unicode")
                if first_content.setdefault(identifier, content) != content:
                    repeated.add(identifier)
    yield from (f"{label}: id {identifier} stands for different things in two pictures"
                for identifier in sorted(repeated))


def _box_problems(label: str, image: str, defs: str, limits: tuple[float, float, float, float],
                  world_units_per_unit: float = 1) -> list[str]:
    try:
        box = frame_ink_box(image, defs)
    except ValueError as reason:
        return [f"{label}: {reason}"]
    overrun = max(limits[0] - box[0], limits[1] - box[1], box[2] - limits[2], box[3] - limits[3])
    overrun *= world_units_per_unit
    if overrun > INK_SLACK:
        return [f"{label}: ink leaves the box by {overrun:.2f} units"]
    return []


def _reach_problems(label: str, image: str, defs: str) -> list[str]:
    reach = frame_ink_reach(image, defs)
    if reach > TURRET_REACH + INK_SLACK:
        return [f"{label}: ink reaches {reach:.2f} units from the center, the limit is {TURRET_REACH:g}"]
    return []


def _color_problems(label: str, record: dict[str, Any], images: list[str],
                    palette_color: str) -> Iterator[str]:
    """The minimap, the bars and the shot glow use the declared color, so it has to be a paint of
    the picture it belongs to. The contrast rules are checked on the palette, so it has to agree."""
    color = record["color"]
    if color != palette_color:
        yield f"{label}: color {color} is {palette_color} in the palette"
    painted = HEX_COLOR.findall(record.get("defs", "") + "".join(images))
    if hex_channels(color) not in {hex_channels(paint) for paint in painted if len(paint) in (4, 7)}:
        yield f"{label}: declared color {color} is not painted in its own art"


def _file_owned_problems(label: str, record: dict[str, Any]) -> Iterator[str]:
    for field in KEPT_UNIT_FIELDS:
        if field in record:
            yield f"{label}: {field} belongs to the theme file, leave it out"
    for clip in ("animation", "walking", "attack"):
        if record.get(clip) and "duration" in record[clip]:
            yield f"{label}: the {clip} duration belongs to the theme file, leave it out"


def _without_file_owned(record: dict[str, Any]) -> dict[str, Any]:
    return {field: value for field, value in record.items() if field not in KEPT_UNIT_FIELDS}


def _frame_images(clip: dict[str, Any]) -> list[str]:
    return [frame["image"] for frame in clip["frames"]]


def _tower_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for tower_id, record in fragment["towers"].items():
        label, prefix = f"{world.folder} {tower_id}", id_prefix(world.folder, tower_id)
        defs = record.get("defs", "")
        yield from share_problems(label, "towers", record)
        yield from _file_owned_problems(label, record)
        if tower_id not in palette_of(world).TOWER_COLORS:
            yield f"{label}: no such tower"
            continue
        field_problems = _field_problems(label, _without_file_owned(record), TOWER_FIELDS)
        if field_problems:
            yield from field_problems
            continue
        images = [record["mount"]]
        found = image_problems(f"{label} mount", images[0], MOUNT_BOX, prefix, defs, FRAME_KILOBYTES)
        yield from found or _box_problems(f"{label} mount", images[0], defs, (0, 0, 36, 36))
        if (record["animation"] is None) != (tower_id in TOWERS_WITHOUT_TURRET):
            yield f"{label}: only {', '.join(TOWERS_WITHOUT_TURRET)} has animation null"
        rotating = []
        if record["animation"]:
            frames = _frame_images(record["animation"])
            if len(frames) != len(FIRE_STATES):
                yield f"{label}: needs {len(FIRE_STATES)} turret frames, has {len(frames)}"
            elif frames[0] == frames[1]:
                yield f"{label}: the turret looks the same at rest and in the discharge"
            rotating += [(f"turret {index}", frame) for index, frame in enumerate(frames)]
        if ("shot" in record) == (tower_id in TOWERS_WITHOUT_SHOT):
            yield f"{label}: {'draws no shot' if 'shot' in record else 'has no shot'}"
        if "shot" in record:
            rotating.append(("shot", record["shot"]))
        for name, image in rotating:
            found = image_problems(f"{label} {name}", image, TURRET_BOX, prefix, defs, FRAME_KILOBYTES)
            yield from found or _reach_problems(f"{label} {name}", image, defs)
        images += [image for _name, image in rotating]
        yield from _defs_problems(label, record, images)
        yield from _color_problems(label, record, images, palette_of(world).TOWER_COLORS[tower_id])


def _enemy_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for enemy_id, record in fragment["enemies"].items():
        label, prefix = f"{world.folder} {enemy_id}", id_prefix(world.folder, enemy_id)
        defs = record.get("defs", "")
        yield from share_problems(label, "enemies", record)
        yield from _file_owned_problems(label, record)
        if enemy_id not in enemy_draw_sizes():
            yield f"{label}: no such enemy"
            continue
        field_problems = _field_problems(label, _without_file_owned(record), ENEMY_FIELDS)
        if field_problems:
            yield from field_problems
            continue
        images = []
        half_size = enemy_draw_sizes()[enemy_id] / 2
        for clip, frame_count in (("walking", WALK_FRAME_COUNT), ("attack", ATTACK_FRAME_COUNT)):
            frames = _frame_images(record[clip])
            images += frames
            if len(frames) != frame_count:
                yield f"{label}: needs {frame_count} {clip} frames, has {len(frames)}"
            if len(set(frames)) != len(frames):
                yield f"{label}: {clip} repeats a frame, {len(set(frames))} of {len(frames)} differ"
            for index, image in enumerate(frames):
                name = f"{label} {clip} {index}"
                found = image_problems(name, image, UNIT_BOX, prefix, defs, FRAME_KILOBYTES)
                yield from found or _box_problems(name, image, defs, (-1, -1, 1, 1), half_size)
                if not found and enemy_id not in flying_heights():
                    box = frame_ink_box(image, defs)
                    width = (box[3] - box[1]) * half_size
                    if width > GROUND_ENEMY_WIDTH + INK_SLACK:
                        yield (f"{name}: {width:.1f} units across, a lane leaves room for "
                               f"{GROUND_ENEMY_WIDTH:g}")
        yield from _defs_problems(label, record, images)
        yield from _color_problems(label, record, images, palette_of(world).ENEMY_COLORS[enemy_id])


def _region_records(world: World, section: str,
                    fragment: dict[str, Any]) -> Iterator[tuple[int, str, Any]]:
    field = REGION_FIELD_OF_SECTION[section]
    names = [region.name for region in palette_of(world).REGIONS]
    for record in fragment["regions"]:
        yield record["id"], names[record["id"]], record[field]


def _ground_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, ground in _region_records(world, "ground", fragment):
        yield from share_problems(f"{region_name} ground", "ground", ground)
        field_problems = _field_problems(f"{region_name} ground", ground, GROUND_FIELDS)
        for surface, record in ground.get("surfaces", {}).items():
            field_problems += _field_problems(f"{region_name} {surface}", record, SURFACE_FIELDS)
        if field_problems:
            yield from field_problems
            continue
        if tuple(ground["surfaces"]) != SURFACES:
            yield f"{region_name}: surfaces must be {', '.join(SURFACES)} in this order"
            continue
        palette = palette_of(world).REGIONS[region_id]
        colors = {surface: (record["fill"], palette.fill(surface))
                  for surface, record in ground["surfaces"].items()}
        colors.update({name: (ground[name], getattr(palette, name)) for name in REGION_COLORS})
        for name, (color, palette_color) in colors.items():
            if not re.fullmatch(r"#[0-9a-f]{6}", color):
                yield f"{region_name}: {name} {color!r} is not a lower-case #rrggbb color"
            elif color != palette_color:
                yield f"{region_name}: {name} {color} is {palette_color} in the palette"
        identifiers: list[str] = []
        textures = [("tone", "tone", ground["tone"], TONE_BOX, TONE_SIZE, TONE_KILOBYTES)]
        for surface, record in ground["surfaces"].items():
            textures.append((surface, f"{surface} detail", record["detail"], DETAIL_BOX, DETAIL_SIZE,
                             DETAIL_KILOBYTES))
            textures += [(surface, f"{surface} decoration {index}", image, MOUNT_BOX, 0, DECORATION_KILOBYTES)
                         for index, image in enumerate(record["decorations"])]
        for surface, name, image, view_box, repeat_size, kilobyte_limit in textures:
            if not image:
                continue
            label = f"{region_name} {name}"
            prefix = id_prefix(world.folder, f"ground{region_id}-{surface}")
            identifiers += IDENTIFIER.findall(image)
            found = image_problems(label, image, view_box, prefix, kilobyte_limit=kilobyte_limit)
            yield from found
            if repeat_size and not found:
                yield from opposite_edge_problems(label, image, repeat_size)
            elif not found:
                yield from _prop_problems(label, image)
        for identifier in sorted({name for name in identifiers if identifiers.count(name) > 1}):
            yield f"{region_name}: id {identifier} is used by two pictures"


def _prop_problems(label: str, image: str) -> Iterator[str]:
    middle = 18
    if not ink_shapes(image):
        yield f"{label}: the picture has no measurable ink"
        return
    side_reach = max(abs(edge - middle) for edge in frame_ink_box(image))
    if side_reach > PROP_SIDE_REACH + INK_SLACK:
        yield (f"{label}: reaches {side_reach:.1f} units from the middle, {PROP_SIDE_REACH:g} are free when "
               "the renderer moves it in its cell")
    reach = corner_reach(image, (middle, middle))
    if reach > PROP_CORNER_REACH + INK_SLACK:
        yield (f"{label}: reaches {reach:.1f} units toward a corner, {PROP_CORNER_REACH:g} are free where the "
               "terrain is cut off")


def opposite_edge_problems(label: str, image: str, size: float) -> Iterator[str]:
    """Every shape cut by an edge needs its copy at the opposite edge. A shape as wide as the
    texture has to continue itself, which only a look at the preview can tell."""
    boxes = [shape.box for shape in ink_shapes(image)]
    for axis, edge_name in ((0, "vertical"), (1, "horizontal")):
        for box in boxes:
            low, high = box[axis], box[axis + 2]
            if high - low >= size:
                continue
            for edge, shift in ((0, size), (size, -size)):
                if not low < edge - INK_SLACK < edge + INK_SLACK < high:
                    continue
                target = tuple(value + (shift if index % 2 == axis else 0)
                               for index, value in enumerate(box))
                if not any(max(abs(own - wanted) for own, wanted in zip(other, target)) < 0.03
                           for other in boxes):
                    center = f"{(box[0] + box[2]) / 2:.0f} {(box[1] + box[3]) / 2:.0f}"
                    yield f"{label}: the shape around {center} is cut at the {edge_name} edge {edge:g}"


def _site_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    sites = fragment.get("sites", {})
    yield from _field_problems(f"{world.folder} sites", sites, SITE_FIELDS)
    pictures = [(f"site-{name}", image) for name, image in sites.get("buildings", {}).items()]
    pictures += [(f"cache-{name}", image) for name, image in sites.get("caches", {}).items()]
    pictures += [("supply-drop", sites["supplyDrop"])] if "supplyDrop" in sites else []
    pictures += [(f"spawn-{name}", image) for name, image in fragment.get("spawns", {}).items()]
    allowed = {*(f"site-{name}" for name in BUILDINGS), *(f"cache-{name}" for name in CACHE_STATES),
               "supply-drop", *(f"spawn-{name}" for name in SPAWN_STATES)}
    for unit, image in pictures:
        label = f"{world.folder} {unit}"
        if unit not in allowed:
            yield f"{label}: no such picture"
            continue
        share = SHARES["spawns" if unit.startswith("spawn-") else "sites"]
        found = image_problems(label, image, MOUNT_BOX, id_prefix(world.folder, unit),
                               kilobyte_limit=share.kilobytes)
        yield from found or _box_problems(label, image, "", (0, 0, 36, 36))


def _base_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, image in _region_records(world, "bases", fragment):
        label = f"{region_name} base"
        found = image_problems(label, image, BASE_BOX, id_prefix(world.folder, f"base{region_id}"),
                               kilobyte_limit=SHARES["bases"].kilobytes)
        yield from found or _box_problems(label, image, "", (0, 0, 108, 108))


def _paints(image: str, defs: str) -> set[str]:
    """Every color a picture shows, also through the shared shapes and gradients it refers to."""
    try:
        root = ElementTree.fromstring(f"<svg><defs>{defs}</defs>{image}</svg>")
    except ElementTree.ParseError:
        return set()
    named = {node.get("id", ""): node for node in root.iter() if node.get("id")}
    paints: set[str] = set()
    waiting, seen = [root[-1]], set()
    while waiting:
        for node in waiting.pop().iter():
            paints.update(node.get(name, "none") for name in PAINT_ATTRIBUTES)
            text = " ".join(f"{name}='{value}'" for name, value in node.items())
            for first, second in REFERENCE.findall(text):
                identifier = first or second
                if identifier in named and identifier not in seen:
                    seen.add(identifier)
                    waiting.append(named[identifier])
    return {paint for paint in paints if paint != "none" and not paint.startswith("url(")}


def _effect_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    effects = fragment["effects"]
    label, prefix = f"{world.folder} effects", id_prefix(world.folder, "effects")
    defs = effects.get("defs", "")
    yield from share_problems(label, "effects", effects)
    field_problems = _field_problems(label, effects, EFFECT_FIELDS)
    if field_problems:
        yield from field_problems
        return
    if not effects["chips"]:
        yield f"{label}: needs at least one chip"
    if not effects["death"].get("duration") or not effects["death"].get("frames"):
        yield f"{label}: the death clip needs a duration and frames"
        return
    pictures = [(f"chip {index}", image) for index, image in enumerate(effects["chips"])]
    for name, image in pictures:
        for paint in sorted(_paints(image, defs)):
            channels = hex_channels(paint) if HEX_COLOR.fullmatch(paint) else None
            if channels is None or max(channels) - min(channels) > 16:
                yield (f"{label} {name}: {paint} is not a white or gray #rrggbb, and the renderer tints "
                       "the chip")
    pictures += [(f"death {index}", image) for index, image in enumerate(_frame_images(effects["death"]))]
    for name, image in pictures:
        found = image_problems(f"{label} {name}", image, UNIT_BOX, prefix, defs, FRAME_KILOBYTES)
        yield from found or _box_problems(f"{label} {name}", image, defs, (-1, -1, 1, 1),
                                          EFFECT_DRAW_SIZE / 2)
    yield from _defs_problems(label, effects, [image for _name, image in pictures])


def _region_map_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, image in _region_records(world, "region_maps", fragment):
        yield from image_problems(f"{region_name} map", image, MAP_BOX,
                                  id_prefix(world.folder, f"map{region_id}"),
                                  kilobyte_limit=SHARES["region_maps"].kilobytes)


def _menu_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    image = fragment["menuBackground"]
    yield from image_problems(f"{world.folder} menu", image, MENU_BOX, id_prefix(world.folder, "menu"),
                              kilobyte_limit=SHARES["menu"].kilobytes)
    if 'preserveAspectRatio="xMidYMid slice"' not in image:
        yield f"{world.folder} menu: must cover the screen, use menu_image"
