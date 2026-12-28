"""Rules a fragment has to meet before the writer accepts it.

Every function returns a list of problems, so one run names all of them. What needs pixels
(coverage, contrast as drawn, silhouettes) is measured by tmp/art-tools/measure.py instead.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterator
from typing import Any

from .color import contrast_ratio, hex_channels, relative_luminance
from .frames import ATTACK_FRAME_COUNT, FIRE_STATES, WALK_FRAME_COUNT
from .images import (BASE_BOX, DETAIL_BOX, DETAIL_SIZE, EFFECT_DRAW_SIZE, MAP_BOX, MENU_BOX, MOUNT_BOX,
                     TONE_BOX, TONE_SIZE, TURRET_BOX, UNIT_BOX)
from .ink_bounds import frame_ink_box, frame_ink_reach, ink_shapes
from .worlds import (BUILDINGS, CACHE_STATES, REGION_COUNT, SPAWN_STATES, SURFACES,
                     TOWERS_WITHOUT_SHOT, TOWERS_WITHOUT_TURRET, World, enemy_draw_sizes,
                     flying_heights, palette_of)

KILOBYTE = 1024
FRAME_BYTE_LIMIT = 3 * KILOBYTE
TEXTURE_BYTE_LIMIT = 20 * KILOBYTE
SITE_BYTE_LIMIT = 6 * KILOBYTE
THEME_FILE_BYTE_LIMIT = 900 * KILOBYTE
# The renderer copies the defs into every frame, so they get a budget as well.
DEFS_BYTE_LIMIT = 6 * KILOBYTE

TURRET_REACH = 16.0
GROUND_ENEMY_WIDTH = 34.0
# Coordinates carry two decimals, and a frame's extent adds up several of them.
INK_SLACK = 0.05

MINIMUM_ENEMY_CONTRAST = 3.0
MINIMUM_TERRAIN_STEP = 0.06
# Dark enough for enemies to stand out, light enough for a shadow to stay visible.
PATH_LUMINANCE_RANGE = (0.030, 0.040)

BANNED_TAGS = {"filter", "text", "tspan", "textPath", "image", "foreignObject", "script", "style",
               "animate", "animateTransform", "animateMotion", "set"}
GRADIENT_TAGS = {"linearGradient", "radialGradient"}
REFERENCE = re.compile(r'url\(#([^)]+)\)|href="#([^"]+)"')
EXTERNAL_REFERENCE = re.compile(r'url\((?!#)|href="(?!#)')
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b")
# Fields of a tower or enemy that no record carries.
KEPT_UNIT_FIELDS = ("name", "icon", "shape")
REGION_COLORS = ("cliff", "rim", "track", "void")

SECTION_FIELDS = {
    "towers": {"towers"}, "enemies": {"enemies"}, "ground": {"regions"}, "sites": {"sites", "spawns"},
    "bases": {"regions"}, "effects": {"effects"}, "region_maps": {"regions"}, "menu": {"menuBackground"},
}
REGION_FIELD_OF_SECTION = {"ground": "ground", "bases": "base", "region_maps": "mapImage"}


def fragment_problems(world: World, section: str, fragment: dict[str, Any]) -> list[str]:
    foreign = set(fragment) - SECTION_FIELDS[section]
    if foreign:
        return [f"{section} may not write {', '.join(sorted(foreign))}"]
    checks = {
        "towers": _tower_problems, "enemies": _enemy_problems, "ground": _ground_problems,
        "sites": _site_problems, "bases": _base_problems, "effects": _effect_problems,
        "region_maps": _region_map_problems, "menu": _menu_problems,
    }
    return list(checks[section](world, fragment))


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
                   byte_limit: int | None = None) -> list[str]:
    problems = []
    if not image.startswith(f'<svg viewBox="{view_box}"') or not image.endswith("</svg>"):
        problems.append(f"{label}: must be one <svg> with viewBox {view_box}")
    if "stroke=" in image and 'stroke-linejoin="round" stroke-linecap="round"' not in image:
        problems.append(f"{label}: strokes need the round pen that the wrappers in images.py set")
    if byte_limit and len(image.encode()) > byte_limit:
        problems.append(f"{label}: {len(image.encode())} bytes, the limit is {byte_limit}")
    return problems + _markup_problems(label, image, defs, id_prefix)


def _markup_problems(label: str, markup: str, defs: str, id_prefix: str) -> list[str]:
    problems = []
    try:
        root = ElementTree.fromstring(f"<svg><defs>{defs}</defs>{markup}</svg>")
    except ElementTree.ParseError as parse_error:
        return [f"{label}: not well-formed, {parse_error}"]
    banned = sorted({node.tag for node in root.iter()} & BANNED_TAGS)
    if banned:
        problems.append(f"{label}: uses banned {', '.join(f'<{tag}>' for tag in banned)}")
    if EXTERNAL_REFERENCE.search(markup + defs):
        problems.append(f"{label}: refers to something outside the picture")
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
    return problems


def _defs_problems(label: str, record: dict[str, Any], images: list[str]) -> Iterator[str]:
    defs = record.get("defs", "")
    if not defs:
        return
    if len(defs.encode()) > DEFS_BYTE_LIMIT:
        yield f"{label}: defs take {len(defs.encode())} bytes, the limit is {DEFS_BYTE_LIMIT}"
    used = {first or second for first, second in REFERENCE.findall("".join(images) + defs)}
    for identifier in re.findall(r' id="([^"]+)"', defs):
        if identifier not in used:
            yield f"{label}: {identifier} is defined but never used"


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


def _color_problems(label: str, record: dict[str, Any], images: list[str]) -> Iterator[str]:
    """The minimap, the bars and the shot glow use the declared color, so it has to be a paint of
    the picture it belongs to."""
    color = record.get("color")
    if not color:
        yield f"{label}: has no color"
        return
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


def _frame_images(clip: dict[str, Any]) -> list[str]:
    return [frame["image"] for frame in clip["frames"]]


def _tower_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for tower_id, record in fragment["towers"].items():
        label, prefix = f"{world.folder} {tower_id}", f"{world.folder}-{tower_id}-"
        defs = record.get("defs", "")
        yield from _file_owned_problems(label, record)
        if tower_id not in palette_of(world).TOWER_COLORS:
            yield f"{label}: no such tower"
            continue
        images = [record["mount"]] if record.get("mount") else []
        if not images:
            yield f"{label}: has no mount"
        else:
            yield from image_problems(f"{label} mount", images[0], MOUNT_BOX, prefix, defs,
                                      FRAME_BYTE_LIMIT)
            yield from _box_problems(f"{label} mount", images[0], defs, (0, 0, 36, 36))
        if (record["animation"] is None) != (tower_id in TOWERS_WITHOUT_TURRET):
            yield f"{label}: only {', '.join(TOWERS_WITHOUT_TURRET)} has animation null"
        rotating = []
        if record["animation"]:
            frames = _frame_images(record["animation"])
            if len(frames) != len(FIRE_STATES):
                yield f"{label}: needs {len(FIRE_STATES)} turret frames, has {len(frames)}"
            rotating += [(f"turret {index}", frame) for index, frame in enumerate(frames)]
        if ("shot" in record) == (tower_id in TOWERS_WITHOUT_SHOT):
            yield f"{label}: {'draws no shot' if 'shot' in record else 'has no shot'}"
        if "shot" in record:
            rotating.append(("shot", record["shot"]))
        for name, image in rotating:
            found = image_problems(f"{label} {name}", image, TURRET_BOX, prefix, defs, FRAME_BYTE_LIMIT)
            yield from found or _reach_problems(f"{label} {name}", image, defs)
        images += [image for _name, image in rotating]
        yield from _defs_problems(label, record, images)
        yield from _color_problems(label, record, images)


def _enemy_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for enemy_id, record in fragment["enemies"].items():
        label, prefix = f"{world.folder} {enemy_id}", f"{world.folder}-{enemy_id}-"
        defs = record.get("defs", "")
        yield from _file_owned_problems(label, record)
        if enemy_id not in enemy_draw_sizes():
            yield f"{label}: no such enemy"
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
                found = image_problems(name, image, UNIT_BOX, prefix, defs, FRAME_BYTE_LIMIT)
                yield from found or _box_problems(name, image, defs, (-1, -1, 1, 1), half_size)
                if not found and enemy_id not in flying_heights():
                    box = frame_ink_box(image, defs)
                    width = (box[3] - box[1]) * half_size
                    if width > GROUND_ENEMY_WIDTH + INK_SLACK:
                        yield (f"{name}: {width:.1f} units across, a lane leaves room for "
                               f"{GROUND_ENEMY_WIDTH:g}")
        yield from _defs_problems(label, record, images)
        yield from _color_problems(label, record, images)


def _region_records(world: World, section: str,
                    fragment: dict[str, Any]) -> Iterator[tuple[int, str, Any]]:
    field = REGION_FIELD_OF_SECTION[section]
    names = [region.name for region in palette_of(world).REGIONS]
    for record in fragment["regions"]:
        if set(record) != {"id", field}:
            raise ValueError(f"{section} regions carry id and {field}, not {sorted(record)}")
        yield record["id"], names[record["id"]], record[field]


def _ground_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, ground in _region_records(world, "ground", fragment):
        if tuple(ground["surfaces"]) != SURFACES:
            yield f"{region_name}: surfaces must be {', '.join(SURFACES)} in this order"
            continue
        colors = {surface: record["fill"] for surface, record in ground["surfaces"].items()}
        colors.update({name: ground[name] for name in REGION_COLORS})
        for name, color in colors.items():
            if not re.fullmatch(r"#[0-9a-f]{6}", color):
                yield f"{region_name}: {name} {color!r} is not a lower-case #rrggbb color"
        identifiers: list[str] = []
        textures = [("tone", "tone", ground["tone"], TONE_BOX, TONE_SIZE, TEXTURE_BYTE_LIMIT)]
        for surface, record in ground["surfaces"].items():
            textures.append((surface, f"{surface} detail", record["detail"], DETAIL_BOX, DETAIL_SIZE,
                             TEXTURE_BYTE_LIMIT))
            textures += [(surface, f"{surface} decoration {index}", image, MOUNT_BOX, 0, FRAME_BYTE_LIMIT)
                         for index, image in enumerate(record["decorations"])]
        for surface, name, image, view_box, repeat_size, byte_limit in textures:
            if not image:
                continue
            label, prefix = f"{region_name} {name}", f"{world.folder}-ground{region_id}-{surface}-"
            identifiers += re.findall(r' id="([^"]+)"', image)
            found = image_problems(label, image, view_box, prefix, byte_limit=byte_limit)
            yield from found
            if repeat_size and not found:
                yield from opposite_edge_problems(label, image, repeat_size)
            elif not found:
                yield from _box_problems(label, image, "", (0, 0, 36, 36))
        for identifier in sorted({name for name in identifiers if identifiers.count(name) > 1}):
            yield f"{region_name}: id {identifier} is used by two pictures"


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
        found = image_problems(label, image, MOUNT_BOX, f"{world.folder}-{unit}-",
                               byte_limit=SITE_BYTE_LIMIT)
        yield from found or _box_problems(label, image, "", (0, 0, 36, 36))


def _base_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, image in _region_records(world, "bases", fragment):
        label = f"{region_name} base"
        found = image_problems(label, image, BASE_BOX, f"{world.folder}-base{region_id}-")
        yield from found or _box_problems(label, image, "", (0, 0, 108, 108))


def _effect_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    effects = fragment["effects"]
    label, prefix, defs = f"{world.folder} effects", f"{world.folder}-effects-", effects.get("defs", "")
    if "duration" not in effects["death"]:
        yield f"{label}: the death clip needs a duration"
    pictures = [(f"chip {index}", image) for index, image in enumerate(effects["chips"])]
    for name, image in pictures:
        for color in HEX_COLOR.findall(image):
            channels = hex_channels(color)
            if max(channels) - min(channels) > 16:
                yield f"{label} {name}: {color} is not white or gray, and the renderer tints the chip"
    pictures += [(f"death {index}", image) for index, image in enumerate(_frame_images(effects["death"]))]
    for name, image in pictures:
        found = image_problems(f"{label} {name}", image, UNIT_BOX, prefix, defs, FRAME_BYTE_LIMIT)
        yield from found or _box_problems(f"{label} {name}", image, defs, (-1, -1, 1, 1),
                                          EFFECT_DRAW_SIZE / 2)
    yield from _defs_problems(label, effects, [image for _name, image in pictures])


def _region_map_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    for region_id, region_name, image in _region_records(world, "region_maps", fragment):
        yield from image_problems(f"{region_name} map", image, MAP_BOX, f"{world.folder}-map{region_id}-")


def _menu_problems(world: World, fragment: dict[str, Any]) -> Iterator[str]:
    image = fragment["menuBackground"]
    yield from image_problems(f"{world.folder} menu", image, MENU_BOX, f"{world.folder}-menu-")
    if 'preserveAspectRatio="xMidYMid slice"' not in image:
        yield f"{world.folder} menu: must cover the screen, use menu_image"
