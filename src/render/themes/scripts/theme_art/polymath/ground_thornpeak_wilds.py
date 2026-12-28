"""Ground of the Thornpeak Wilds, from the scree in the valleys up to the crags. Every texture is
transparent marks on the fill of its surface. The painters take the unit name for their ids and that
fill."""

from __future__ import annotations

import math
import random

from .. import svg
from ..color import mix
from ..images import DETAIL_SIZE
from ..outline import polar, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from .ground_brushes import (FULL_TURN, GOLDEN_TURN, BrushMarks, Painter, cell_mosaic,
                             finished_texture, level_area, light_share, raised, scattered_uses,
                             shard_outline, smooth_noise, soft_wash, texture_distance, texture_parts)
from .ground_thornpeak_props import (bramble_arcs, dead_bush, integral_root, lichen_crust,
                                     mountain_thistle, raven_feather, slate_shards, stone_pile)

TONE_PAINTS = ("#eef2ff", "#150f2c")


def scree(unit: str, fill: str) -> str:
    """Thornpeak path: flat shards of slate that have slid into drifts on brown earth, and trodden
    grit between them."""
    source, defs, texture = texture_parts(unit, "c")
    slate = mix(fill, "#8b8fa0", 0.22)
    light, dark = mix(fill, "#c8c6cc", 0.3), mix(fill, "#08060c", 0.6)
    wash = soft_wash(defs, source, ((dark, 0.24), (light, 0.07)), 12, (22, 42), 40)
    drift = smooth_noise(source, (3, 4, 5))
    shards, shaded, pale, grit = (BrushMarks() for _layer in range(4))
    placed: list[tuple[Point, float]] = []
    for center in texture.scatter(source, 380, 4.8):
        crowd = drift(*center) + source.uniform(-0.4, 0.3)
        size = 0.8 + 4.6 * source.random() ** 2.2
        if crowd < 0.15 or any(texture_distance(center, other) < 0.92 * (size + other_size)
                               for other, other_size in placed):
            if source.random() < 0.35:
                grit.line(center, source.uniform(0.2, 0.9), source.uniform(0, 180))
            continue
        placed.append((center, size))
        outline = shard_outline(source, center, size)
        shards.outline(outline, smooth=False, margin=1)
        tone = source.random()
        if tone < 0.35 or tone > 0.88:
            (shaded if tone < 0.35 else pale).outline(outline, smooth=False, margin=1)
    slabs = defs.shape("shards", svg.path(shards.path_data, None))
    return finished_texture(
        texture, defs, wash, grit.drawn(light, 0.9, 0.3),
        raised(slabs, slate, light, dark, 1, 0.75, 0.75), shaded.filled(mix(slate, dark, 0.4), 0.6),
        pale.filled("#a8a4a4", 0.32))


def contour_limestone(unit: str, fill: str) -> str:
    """Thornpeak terrain 1: weathered limestone that looks like its own map. Thin contour lines run
    around the heights, every fourth one stronger."""
    source, defs, texture = texture_parts(unit, "a")
    light, dark = mix(fill, "#fff8e8", 0.5), mix(fill, "#5a4028", 0.62)
    waves = [(waves_x, waves_y, source.uniform(0, FULL_TURN), strength)
             for waves_x, waves_y, strength in ((1, 1, 1), (-1, 2, 0.9), (2, 1, 0.7), (1, -3, 0.4),
                                                (3, 2, 0.25))]

    def relief(point_x: float, point_y: float) -> float:
        turn_x, turn_y = FULL_TURN * point_x / DETAIL_SIZE, FULL_TURN * point_y / DETAIL_SIZE
        return sum(strength * math.sin(waves_x * turn_x + waves_y * turn_y + phase)
                   for waves_x, waves_y, phase, strength in waves)

    layers = ""
    for index in range(7):
        area = defs.shape(f"level{index}", svg.path(level_area(relief, 0.6 * index - 1.8, 12), None))
        is_strong = index % 4 == 3
        layers += (svg.use(area, svg.translate(1.2, 1.6), fill=dark, opacity=0.1)
                   + svg.use(area, fill=mix(mix(fill, dark, 0.09), mix(fill, light, 0.26), index / 6),
                             stroke=mix(fill, dark, 0.58 if is_strong else 0.36),
                             stroke_width=0.9 if is_strong else 0.45))
    wash = soft_wash(defs, source, ((light, 0.13), (dark, 0.1)), 10, (28, 46), 44)
    return finished_texture(texture, defs, layers, wash, hairline_cracks(source, texture, light, dark, 3))


PLATE_HALF_LENGTH = 11


def slate_outcrops(unit: str, fill: str) -> str:
    """Thornpeak terrain 2: quiet slate. Here and there a layer breaks out of the ground, one to three
    flat plates over each other like fallen cards, and no two groups lie the same way."""
    source, defs, texture = texture_parts(unit, "a")
    light, dark = mix(fill, "#eef4ff", 0.34), mix(fill, "#141a34", 0.5)
    wash = soft_wash(defs, source, ((dark, 0.15), (light, 0.15)), 12, (22, 42), 40)
    plates = [slate_plate(source, defs, f"p{index}", light, dark) for index in range(5)]
    bodies = [mix(fill, light, share) for share in (0.05, 0.16, 0.26)] + [mix(fill, dark, 0.1)]
    chips, drawn, count = BrushMarks(), "", 0
    for index, center in enumerate(texture.scatter(source, 13, 40)):
        lean = (-62, -20, 14, -40, -4)[index % 5] + source.uniform(-9, 9)
        size = (1.2, 0.6, 0.95, 0.42)[index % 4] * source.uniform(0.85, 1.15)
        for member in range((3, 2, 1, 2)[index % 4]):
            place = polar(member * 15 * size, lean + source.uniform(-24, 24), center)
            turn = svg.rotate(round(lean + source.uniform(-16, 16))) + svg.scale(round(size, 2))
            for copy_x, copy_y in repeated_places(place, 14 * size):
                drawn += svg.use(plates[count % 5], svg.translate(round(copy_x), round(copy_y)) + turn,
                                 fill=bodies[count % 4])
            size *= source.uniform(0.6, 0.85)
            count += 1
        for _chip in range(source.randrange(4)):
            place = polar(source.uniform(9, 20), source.uniform(0, 360), center)
            chips.outline(shard_outline(source, place, source.uniform(0.7, 2)), smooth=False)
    chip_shape = defs.shape("chips", svg.path(chips.path_data, None))
    return finished_texture(
        texture, defs, wash, hairline_cracks(source, texture, light, dark, 9),
        raised(chip_shape, mix(fill, light, 0.25), light, dark, 0.7, 0.4, 0.4), drawn)


def hairline_cracks(source: random.Random, texture: SeamlessTexture, light: str, dark: str,
                    count: int) -> str:
    """Thin broken lines that wander over bare rock, each with a lit far edge."""
    cracks, edges = BrushMarks(), BrushMarks()
    for center in texture.scatter(source, count, 40):
        heading, line = source.uniform(-80, 40), [center]
        for _step in range(source.choice((3, 4, 6))):
            line.append(polar(source.uniform(4, 9), heading + source.uniform(-32, 32), line[-1]))
        cracks.outline(tapered_stroke(line, [0.1, *[0.7] * (len(line) - 2), 0.1]), smooth=False)
        edges.outline([(point_x + 0.5, point_y + 0.7) for point_x, point_y in line], False, False)
    return edges.drawn(light, 0.4, 0.4) + cracks.filled(dark, 0.55)


def slate_plate(source: random.Random, defs: UnitDefs, name: str, light: str, dark: str) -> str:
    """A flat plate with broken ends, whose fill is that of the svg.use. Two sides are lit as long as
    it is not turned by more than a right angle."""
    length = PLATE_HALF_LENGTH * source.uniform(0.7, 1)
    upper = [(-length + source.uniform(-1, 1), source.uniform(1, 3.2)),
             (-length + source.uniform(-1, 1.4), source.uniform(-1.6, 0)),
             (-length * source.uniform(0.55, 0.9), -source.uniform(3, 5)),
             (length * source.uniform(-0.2, 0.3), -source.uniform(3.8, 5.6)),
             (length * source.uniform(0.7, 1), -source.uniform(2.6, 5))]
    lower = [(length * source.uniform(0.85, 1.1), source.uniform(-1, 1)),
             (length * source.uniform(0.6, 1), source.uniform(2, 4.6)),
             (length * source.uniform(-0.3, 0.3), source.uniform(4, 5.6))]
    outline = svg.polygon_path([*upper, *lower])
    return defs.shape(name, (
        svg.path(outline, dark, opacity=0.3, transform=svg.translate(0.3, 1.1))
        + svg.path(outline, None) + svg.polyline(upper, light, 0.6, opacity=0.45)
        + svg.polyline([upper[-1], *lower, upper[0]], dark, 0.5, opacity=0.35)))


def heather_moor(unit: str, fill: str) -> str:
    """Thornpeak terrain 3: a moor of moss. Heather grows in drifts of small tufts, with a single plant
    here and there, and mountain grass stands in groups between them."""
    source, defs, texture = texture_parts(unit, "h")
    light, dark = mix(fill, "#d0dc98", 0.45), mix(fill, "#131c1c", 0.5)
    wash = soft_wash(defs, source, ((dark, 0.2), (light, 0.17)), 13, (18, 38), 38)
    clumps = [grass_clump(source, defs, f"clump{index}", fill, light, dark) for index in range(3)]
    heather = [heather_tuft(source, defs, f"heather{index}", fill) for index in range(4)]
    growth, moss = smooth_noise(source, (1, 2, 3)), BrushMarks()
    heather_places, grass_places = [], []
    for center in texture.scatter(source, 190, 8):
        height = growth(*center)
        if height < -0.55 or height < 0 and source.random() < 0.09:
            heather_places.append(center)
        elif height > 0.1 and source.random() < 0.2:
            grass_places.append(center)
        elif source.random() < 0.4:
            moss.line(center, source.uniform(0.4, 1.6), source.uniform(0, 180))
            moss.line(polar(source.uniform(2, 3), source.uniform(0, 360), center), 0.3, 0)
    return finished_texture(
        texture, defs, wash, moss.drawn(light, 1.3, 0.25),
        scattered_uses(source, grass_places, clumps, 9, (0.5, 1.1)),
        scattered_uses(source, sorted(heather_places, key=lambda place: place[1]), heather, 6,
                       (0.65, 1.3), (-30, 30)))


def heather_tuft(source: random.Random, defs: UnitDefs, name: str, fill: str) -> str:
    """Short twigs that spread from one root, with a lilac flower at the end of most of them."""
    twigs, dim_flowers, bright_flowers = "", "", ""
    for index in range(22):
        degrees, reach = 360 * GOLDEN_TURN * index, 5 * math.sqrt((index + 1.5) / 23)
        tip = polar(reach * source.uniform(0.75, 1.15), degrees + source.uniform(-16, 16))
        if index % 2:
            twigs += svg.polygon_path([(share * tip[0], share * tip[1]) for share in (0.2, 1.12)], False)
        if light_share(degrees) + source.uniform(-0.5, 0.5) > 0:
            bright_flowers += f"M{svg.numbers(tip, 1)}h.1"
        else:
            dim_flowers += f"M{svg.numbers(tip, 1)}h.1"
    return defs.shape(name, (
        svg.path(twigs, "none", stroke=mix(fill, "#2e3a26", 0.5), stroke_width=0.9)
        + svg.path(dim_flowers, "none", stroke=mix(fill, "#8f5fb2", 0.86), stroke_width=1.25)
        + svg.path(bright_flowers, "none", stroke=mix(fill, "#cb9be2", 0.92), stroke_width=1.2)))


def grass_clump(source: random.Random, defs: UnitDefs, name: str, fill: str, light: str,
                dark: str) -> str:
    """Tapered blades from one root in all directions, the bright ones toward the light."""
    middle, layers = (DETAIL_SIZE / 2, DETAIL_SIZE / 2), [BrushMarks() for _layer in range(3)]
    for blade in range(16):
        degrees = 360 * GOLDEN_TURN * blade + source.uniform(-12, 12)
        length, tone = source.uniform(2.2, 6.4), light_share(degrees) + source.uniform(-0.4, 0.4)
        layers[0 if tone < -0.2 else 1 if tone < 0.4 else 2].leaf(
            polar(0.3, degrees, middle), length, degrees, 0.62, source.uniform(-1.1, 1.1))
    return defs.shape(name, svg.group(
        "".join(svg.path(marks.path_data, paint, opacity=0.7)
                for marks, paint in zip(layers, (dark, mix(fill, light, 0.45), light))),
        svg.translate(-middle[0], -middle[1])))


def crag_ridges(unit: str, fill: str) -> str:
    """Thornpeak terrain 4: crags from above. The rock rises to bent ridges. Its faces are bright toward
    the light and dark behind the ridge, and a dark line runs through every ravine. The highest tops
    are pale lilac."""
    source, defs, texture = texture_parts(unit, "c")
    light, dark = mix(fill, "#cfd4f6", 0.36), mix(fill, "#07050f", 0.55)
    wash = soft_wash(defs, source, ((dark, 0.2), (light, 0.14)), 14, (22, 42), 38)
    centers = texture.scatter(source, 120, 11)
    swell = smooth_noise(source, (2, 3))
    heights = [13 * (1 - abs(swell(*center))) + source.uniform(-2.2, 2.2) for center in centers]
    triangles: dict[tuple[int, ...], tuple[float, list[Point]]] = {}
    for own_index, corners in cell_mosaic(texture, centers):
        behind = [neighbor for _corner, neighbor in corners]
        for first, second in zip(behind, [*behind[1:], behind[0]]):
            key = tuple(sorted((own_index, first, second)))
            if len(set(key)) == 3 and key not in triangles:
                own = centers[own_index]
                triangle = [own, nearest_copy(centers[first], own), nearest_copy(centers[second], own)]
                triangles[key] = facet_light(triangle, [heights[index] for index in
                                                        (own_index, first, second)]), triangle
    faces = {(paint, step): BrushMarks() for paint in (light, dark) for step in range(3)}
    summits: list[int] = []
    for index in sorted(range(len(centers)), key=lambda index: -heights[index]):
        if len(summits) < 6 and all(texture_distance(centers[index], centers[other]) > 48
                                    for other in summits):
            summits.append(index)
    peaks = BrushMarks()
    neighbors: dict[tuple[int, int], list[tuple[int, ...]]] = {}
    for key, (slope, triangle) in triangles.items():
        face = light if slope > 0 else dark, min(2, int(abs(slope) * 3.4))
        faces[face].outline(triangle, smooth=False, margin=0)
        if slope > 0.08 and any(index in summits for index in key):
            peaks.outline(triangle, smooth=False, margin=0)
        for edge in ((key[0], key[1]), (key[1], key[2]), (key[0], key[2])):
            neighbors.setdefault(edge, []).append(key)
    ridges, ravines = BrushMarks(), BrushMarks()
    for (start_index, end_index), keys in neighbors.items():
        if len(keys) != 2 or not triangles[keys[0]][0] * triangles[keys[1]][0] < 0:
            continue
        lit_key, shaded_key = sorted(keys, key=lambda key: -triangles[key][0])
        if triangles[lit_key][0] - triangles[shaded_key][0] < 0.3:
            continue
        start = centers[start_index]
        lit_middle, shaded_middle = (
            nearest_copy([sum(axis) / 3 for axis in zip(*triangles[key][1])], start)
            for key in (lit_key, shaded_key))
        (ridges if sum(shaded_middle) > sum(lit_middle) else ravines).outline(
            [start, nearest_copy(centers[end_index], start)], smooth=False, closed=False)
    layers = [marks.filled(paint, (0.06, 0.13, 0.21)[step] * (1 if paint == light else 1.25))
              for (paint, step), marks in faces.items()]
    crumbs = BrushMarks()
    for center in texture.scatter(source, 16, 30):
        crumbs.outline(shard_outline(source, center, source.uniform(0.7, 1.9)), smooth=False)
    crumb_shape = defs.shape("crumbs", svg.path(crumbs.path_data, None))
    return finished_texture(
        texture, defs, wash, *layers, peaks.filled("#a9a4d2", 0.2), ridges.drawn(light, 0.6, 0.45),
        ravines.drawn(dark, 0.7, 0.42), hairline_cracks(source, texture, light, dark, 4),
        raised(crumb_shape, mix(fill, light, 0.4), light, dark, 0.7, 0.5, 0.6))


def facet_light(corners: list[Point], heights: list[float]) -> float:
    """How steeply a plane through three points falls toward the light in the north-west."""
    (first_x, first_y), (second_x, second_y) = ((corner[0] - corners[0][0], corner[1] - corners[0][1])
                                                for corner in corners[1:])
    first_rise, second_rise = (height - heights[0] for height in heights[1:])
    area = first_x * second_y - first_y * second_x
    if abs(area) < 1:
        return 0.0
    rise_x = (first_rise * second_y - second_rise * first_y) / area
    rise_y = (second_rise * first_x - first_rise * second_x) / area
    return (rise_x + rise_y) / math.sqrt(2)


def nearest_copy(point: Point, target: Point) -> Point:
    """The copy of a point in the repeated texture that lies closest to `target`."""
    return tuple(own + DETAIL_SIZE * round((wanted - own) / DETAIL_SIZE)
                 for own, wanted in zip(point, target))


# Surface: its texture, and the props that appear on its free tiles.
THORNPEAK_WILDS: dict[str, tuple[Painter, dict[str, Painter]]] = {
    "path": (scree, {"shards": slate_shards, "feather": raven_feather}),
    "terrain1": (contour_limestone, {"lichen": lichen_crust, "cairn": stone_pile,
                                     "thistle": mountain_thistle, "bush": dead_bush}),
    "terrain2": (slate_outcrops, {"bush": dead_bush, "bramble": bramble_arcs, "lichen": lichen_crust,
                                  "root": integral_root}),
    "terrain3": (heather_moor, {"thistle": mountain_thistle, "bramble": bramble_arcs,
                                "cairn": stone_pile, "root": integral_root}),
    "terrain4": (crag_ridges, {"cairn": stone_pile, "bush": dead_bush, "lichen": lichen_crust}),
}
