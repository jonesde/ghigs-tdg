"""Ground of the Sunscorch Coast, from the tidal flat up to baked clay. Every texture is transparent
marks on the fill of its surface. The painters take the unit name for their ids and that fill."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import DETAIL_SIZE
from ..outline import polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from . import palette
from .ground_brushes import (FULL_TURN, GOLDEN_TURN, INK, BrushMarks, Painter, cell_mosaic, edge_band,
                             finished_texture, grass_blades, level_area, ripple_lines, smooth_noise,
                             soft_wash, texture_distance, texture_parts, visible_runs)
from .ground_sunscorch_props import (agave_rosette, broken_fossil, compass_grass, cracked_boulder,
                                     driftwood_angle, fan_shells, fossil_pair, fossil_slab, gull_tracks,
                                     pebble_sundial, sand_dollars, seaweed_strand, spiral_shell, starfish)

TONE_PAINTS = ("#fff0cc", "#4a2418")


def tidal_flat(unit: str, fill: str) -> str:
    """Sunscorch path: wet sand at low water, with long wavy ripples. Three tide pools have been left
    behind."""
    source, defs, texture = texture_parts(unit, "h")
    light, dark = mix(fill, "#cfc8ac", 0.44), mix(fill, "#060d12", 0.6)
    wash = soft_wash(defs, source, ((dark, 0.26), (light, 0.11)), 12, (24, 44), 42)
    # Middle, half the length, direction, relative breadth, and shape. They lie in different rows and
    # columns of tiles, a little off the middle, where no terrace throws its shadow on them.
    pools = (((56, 57), 15.5, -10, 1, "a"), ((130, 129), 11, 22, 1.2, "q"),
             ((21, 165), 10.5, -34, 0.76, "i"))
    puddles = ((93, 20), (165, 93))
    bend, fine_bend, calm = (smooth_noise(source, counts) for counts in ((1, 2), (3,), (2, 3)))
    ridges = BrushMarks()
    waters = [pool[:2] for pool in pools] + [(puddle, 5) for puddle in puddles]

    def strength(point_x: float, point_y: float) -> float:
        gaps = [(texture_distance((point_x, point_y), center) - half_length - 6) / 14
                for center, half_length in waters]
        return min(calm(point_x, point_y) + 0.4, *gaps)

    for line in ripple_lines(lambda *place: bend(*place) + 0.25 * fine_bend(*place), 4, 20, 12.1):
        for points, strengths in visible_runs(line, strength, source.choice((4, 5, 6))):
            if len(points) > 3:
                ridges.outline(tapered_stroke(points, [2 * min(1, 1.8 * share) for share in strengths]))
    ridge_shape = defs.shape("ridges", svg.path(ridges.path_data, None))
    water = ""
    for index, (center, half_length, *form) in enumerate(pools):
        pool = defs.shape(f"pool{index}", tide_pool(defs, index, fill, half_length, *form))
        for place in repeated_places(center, half_length + 9):
            water += svg.use(pool, svg.translate(*place))
        if index:
            water += svg.use(pool, svg.translate(*puddles[index - 1]) + "scale(.54 .5)")
    return finished_texture(
        texture, defs, wash,
        svg.use(ridge_shape, svg.translate(0.4, 0.8), fill=dark, opacity=0.6),
        svg.use(ridge_shape, fill=light, opacity=0.38),
        shell_flecks(source, texture.scatter(source, 12, 18), fill), water)


SHORE_POINTS = 30


def tide_pool(defs: UnitDefs, index: int, fill: str, half_length: float, turn: float, breadth: float,
              variant: str) -> str:
    """Still water in a hollow around the origin, deep in the middle, with a paler shelf of sand along
    the south-east. The bank throws a shadow on it, and foam clings to the opposite shore. `variant`
    chooses the shape."""
    source = seeded_random("tide pool", variant)
    side = source.choice((-1, 1))
    hollows = [(polar(half_length * along, turn, polar(half_length * side * across, turn + 90)),
                half_length * breadth * size * source.uniform(0.92, 1.08))
               for along, across, size in ((-0.66, 0.16, 0.27), (-0.3, -0.08, 0.4), (0.08, 0.16, 0.27),
                                           (0.4, -0.12, 0.36), (0.78, 0.1, 0.2))]
    ripple_phase = source.uniform(0, FULL_TURN)

    def depth(point: Point) -> float:
        across = math.sin(math.radians(turn)) * point[0] - math.cos(math.radians(turn)) * point[1]
        hollow = sum(math.exp(-(math.dist(point, center) / size) ** 2) for center, size in hollows)
        return hollow * (1 + 0.3 * math.sin(across * 1.3 + ripple_phase))

    def shore(level: float, first: int = 0, count: int = SHORE_POINTS) -> list[Point]:
        """Where the ground lies at this level, all round or along a part of the shore."""
        points = []
        for step in range(first, first + count):
            reach, degrees = 0.0, turn + 360 * step / SHORE_POINTS
            while depth(polar(reach, degrees)) > level:
                reach += 0.05
            points.append(polar(reach, degrees))
        return points

    water = defs.radial(f"water{index}", (0, 0.1 * half_length), half_length, (
        (0, "#2b5c62"), (0.55, "#234c55"), (1, "#1d404a")))
    basin = defs.shape(f"basin{index}", svg.path(svg.smooth_path(shore(0.4)), None))
    damp = "".join(svg.path(svg.smooth_path(shore(level)[::2]), mix(fill, "#050b10", 0.6), opacity=0.22)
                   for level in (0.04, 0.14))
    south_east = round((45 - turn) / 360 * SHORE_POINTS)
    foam = "".join(svg.smooth_path(tapered_stroke(shore(0.36, south_east + first, len(widths)), widths))
                   for first, widths in ((-9, (0.1, 0.7, 0.5, 0.1)), (-4, (0.1, 0.9, 0.6, 1, 0.1)),
                                         (3, (0.1, 0.8, 0.1)), (7, (0.1, 0.6, 0.1))))
    glint = [polar(half_length * reach, turn + degrees)
             for reach, degrees in ((0.5, 186), (0.32, 192), (0.14, 212))]
    return (damp + svg.use(basin, svg.translate(0.4, 0.6), fill=mix(fill, "#c9c9ac", 0.45))
            + svg.use(basin, fill="#0f313b")
            + svg.use(basin, svg.translate(0.4, 0.6) + svg.scale(0.94), fill="#365d5e")
            + svg.use(basin, svg.translate(-0.05 * half_length, -0.05 * half_length) + svg.scale(0.88),
                      fill=water)
            + svg.path(foam, mix(fill, "#eef6ee", 0.7), opacity=0.55)
            + svg.path(svg.smooth_path(tapered_stroke(glint, [0.1, 0.8, 0.1])), "#dff0ee", opacity=0.4))


def shell_flecks(source: random.Random, places: Sequence[Point], fill: str) -> str:
    """Splinters of shell in twos and threes."""
    flecks, shade = BrushMarks(), BrushMarks()
    for center in places:
        for _fleck in range(source.choice((1, 1, 2, 3))):
            place = polar(source.uniform(0, 3.4), source.uniform(0, 360), center)
            length, degrees = source.uniform(0.2, 1.1), source.uniform(0, 180)
            shade.line((place[0] + 0.3, place[1] + 0.4), length, degrees)
            flecks.line(place, length, degrees)
    return (shade.drawn(mix(fill, INK, 0.5), 0.8, 0.3)
            + flecks.drawn(mix(fill, palette.IVORY.light, 0.6), 0.7, 0.75))


def beach_sand(unit: str, fill: str) -> str:
    """Sunscorch terrain 1: pale shell sand with soft ripples. The last waves have left their scalloped
    lines of foam, and somebody has swung a pair of compasses in the sand."""
    source, defs, texture = texture_parts(unit, "b")
    light, dark = mix(fill, "#fffaf0", 0.62), mix(fill, "#7d5630", 0.5)
    wash = soft_wash(defs, source, ((light, 0.2), (dark, 0.13)), 12, (24, 44), 40)
    foam, damp = BrushMarks(), (BrushMarks(), BrushMarks())
    tide_marks = []
    for start, heading, lobe_count in (((12, 32), 8, 5), ((92, 92), -14, 4), ((8, 146), 4, 3)):
        for lobe in range(lobe_count):
            length, degrees = source.uniform(16, 32), heading + source.uniform(-14, 14)
            sag = length * source.uniform(0.3, 0.42)
            foam.leaf(start, length, degrees, source.uniform(0.45, 0.85), sag)
            if lobe % 2:
                foam.leaf(polar(3.4, degrees - 76, start), length * 0.7, degrees, 0.3, sag * 0.7)
            for marks, share in zip(damp, (0.3, 0.6)):
                marks.leaf(start, length, degrees, sag * share, sag * (1 - share))
            tide_marks.append(polar(length / 2, degrees, start))
            start = polar(length, degrees, start)
    occupied = [*tide_marks, (ARC_CENTER[0] + 24, ARC_CENTER[1]), (ARC_CENTER[0], ARC_CENTER[1] + 24)]
    bend, fine_bend, calm = (smooth_noise(source, counts) for counts in ((1, 2), (3, 4), (2, 3)))
    ripples = BrushMarks()

    def strength(point_x: float, point_y: float) -> float:
        gap = min(texture_distance((point_x, point_y), mark) for mark in occupied)
        return min(calm(point_x, point_y) + 0.35, (gap - 15) / 14)

    for line in ripple_lines(lambda *place: 0.9 * bend(*place) + 0.3 * fine_bend(*place), -4, 23, 12.3):
        for points, strengths in visible_runs(line, strength, source.choice((4, 6, 8))):
            if len(points) > 3:
                ripples.outline(tapered_stroke(points, [2 * min(1, 1.6 * share) for share in strengths]))
    ripple_shape = defs.shape("ripples", svg.path(ripples.path_data, None))
    return finished_texture(
        texture, defs, wash, *(marks.filled(dark, 0.1) for marks in damp), compass_arc(light, dark),
        svg.use(ripple_shape, svg.translate(0.5, 0.9), fill=dark, opacity=0.3),
        svg.use(ripple_shape, fill=light, opacity=0.42),
        foam.filled("#fffaf0", 0.75),
        shell_flecks(source, texture.scatter(source, 10, 30) + tide_marks, fill))


ARC_CENTER = (102, 116)


def compass_arc(light: str, dark: str) -> str:
    """A groove in the sand with marks like those of a protractor, and the hole of the needle."""
    radius = 38
    first, last = polar(radius, -8, ARC_CENTER), polar(radius, 98, ARC_CENTER)
    groove = (f"M{svg.numbers(first, 1)}A{radius} {radius} 0 0 1 {svg.numbers(last, 1)}"
              f"M{svg.numbers(ARC_CENTER)}h.1")
    for step in range(11):
        groove += svg.polygon_path([polar(radius - reach, 9 * step, ARC_CENTER)
                                    for reach in (1.6, 5.6 if step % 5 == 0 else 3.6)], closed=False)
    return (svg.path(groove, "none", stroke=light, stroke_width=0.8, opacity=0.45,
                     transform=svg.translate(0.5, 0.6))
            + svg.path(groove, "none", stroke=dark, stroke_width=0.7, opacity=0.45))


def dune_field(unit: str, fill: str) -> str:
    """Sunscorch terrain 2: low dunes across the north-west wind. Behind each crest the sand falls into
    soft shade, and wind ripples climb toward it. Marram grass holds the sand in a few places."""
    source, defs, texture = texture_parts(unit, "c")
    light, dark = mix(fill, "#ffeec4", 0.5), mix(fill, "#5a2a18", 0.45)
    wash = soft_wash(defs, source, ((dark, 0.14), (light, 0.17)), 13, (24, 44), 38)
    shades, crests, ripples = (BrushMarks(), BrushMarks(), BrushMarks()), BrushMarks(), BrushMarks()
    for index, center in enumerate(texture.scatter(source, 9, 50)):
        length = (84, 46, 66, 34)[index % 4] * source.uniform(0.9, 1.1)
        heading = source.uniform(-52, -8)
        bow, phase = source.uniform(0.02, 0.16) * length, source.uniform(0, FULL_TURN)

        def along_crest(share: float, upwind: float) -> Point:
            """`share` runs from -1 at one end of the dune to 1 at the other."""
            across = 0.04 * length * math.sin(3 * share + phase) - bow * (1 - share * share) - upwind
            return polar(across, heading + 90, polar(share * length / 2, heading, center))

        crest = [along_crest(share, 0) for share in (-1, -0.55, 0, 0.55, 1)]
        deepest = (5 + 0.13 * length) * source.uniform(0.85, 1.1)
        fall = [0, 0.74 * deepest, deepest, 0.7 * deepest, 0]
        for marks, share in zip(shades, (1, 0.62, 0.3)):
            marks.outline(edge_band(crest, [width * share for width in fall]))
        crests.outline(edge_band(crest, [0, 1, 1.4, 1, 0], -1))
        for row in range(1, round(length / 15)):
            first = source.uniform(-0.8, 0)
            start, end = (along_crest(share, 5 * row)
                          for share in (first, first + source.uniform(0.4, 0.8)))
            ripple_length = math.dist(start, end)
            degrees = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
            ripples.leaf(start, ripple_length, degrees, 0.9, -0.09 * ripple_length)
    return finished_texture(
        texture, defs, wash, *(marks.filled(dark, 0.16) for marks in shades),
        crests.filled(light, 0.65), ripples.filled(light, 0.28),
        marram_tufts(source, defs, texture, fill))


def marram_tufts(source: random.Random, defs: UnitDefs, texture: SeamlessTexture, fill: str) -> str:
    """One to three tufts of very different size at each place."""
    paints = Ramp(mix(fill, "#3f4420", 0.7), mix(fill, "#7f8442", 0.72), mix(fill, "#d9d692", 0.7))
    tufts = [grass_blades(source, defs, f"t{index}", 24, 8, paints, 45) for index in range(2)]
    drawn, count = "", 0
    for center in texture.scatter(source, 6, 52):
        turn = source.uniform(0, 360)
        for member in range(source.choice((1, 2, 3))):
            size = (1.1, 0.72, 0.5)[member] * source.uniform(0.85, 1.1)
            place = polar(0 if member == 0 else source.uniform(7, 10), turn + 110 * member, center)
            for copy in repeated_places(place, 10 * size):
                spot, shape = (round(copy[0]), round(copy[1])), svg.scale(round(size, 1))
                drawn += (svg.use(tufts[count % 2], svg.translate(spot[0] + 0.8, spot[1] + 1.1) + shape,
                                  opacity=0.25) if member == 0 else "")
                drawn += svg.use(tufts[count % 2], svg.translate(*spot) + shape)
            count += 1
    return drawn


def sandstone_benches(unit: str, fill: str) -> str:
    """Sunscorch terrain 3: bare sandstone that the sea has worn into broad rounded benches. Spray has
    eaten groups of small pits into it."""
    source, defs, texture = texture_parts(unit, "i")
    light, dark = mix(fill, "#ffd2ae", 0.5), mix(fill, "#3a1410", 0.55)
    wash = soft_wash(defs, source, ((dark, 0.13), (light, 0.16)), 12, (24, 44), 40)
    waves = [(waves_x, waves_y, source.uniform(0, FULL_TURN), height)
             for waves_x, waves_y, height in ((1, 1, 1), (-1, 2, 0.9), (2, 1, 0.6), (0, 3, 0.3),
                                              (3, -1, 0.3))]

    def relief(point_x: float, point_y: float) -> float:
        turn_x, turn_y = FULL_TURN * point_x / DETAIL_SIZE, FULL_TURN * point_y / DETAIL_SIZE
        return sum(height * math.sin(waves_x * turn_x + waves_y * turn_y + phase)
                   for waves_x, waves_y, phase, height in waves)

    benches = ""
    for index in range(4):
        bench = defs.shape(f"bench{index}", svg.path(level_area(relief, 0.74 * index - 1.2, 12), None))
        benches += (svg.use(bench, svg.translate(2, 2.7), fill=dark, opacity=0.08)
                    + svg.use(bench, svg.translate(1.2, 1.6), fill=dark, opacity=0.13)
                    + svg.use(bench, svg.translate(0.5, 0.7), fill=dark, opacity=0.36)
                    + svg.use(bench, fill=mix(fill, light, 0.05 * index))
                    # Layers of the stone that show beside the edge.
                    + svg.use(bench, svg.translate(-1.8, -2.4), fill="none", stroke=light,
                              stroke_width=0.5, opacity=0.3))
    return finished_texture(texture, defs, benches, wash,
                            spray_pits(source, defs, texture, light, dark))


def spray_pits(source: random.Random, defs: UnitDefs, texture: SeamlessTexture, light: str,
               dark: str) -> str:
    """Round hollows in groups, small ones around larger ones. The far wall of each is lit."""
    sizes = {1.1: BrushMarks(), 1.9: BrushMarks(), 3: BrushMarks()}
    for center in texture.scatter(source, 6, 56):
        for index in range(source.randrange(5, 12)):
            place = polar(3.4 * math.sqrt(index) * source.uniform(0.7, 1.4), 360 * GOLDEN_TURN * index,
                          center)
            marks = sizes[3 if index == 0 else source.choice((1.1, 1.1, 1.9))]
            marks.line(place, source.uniform(0.1, 0.9), source.uniform(0, 180))
    pits = defs.shape("pits", "".join(svg.path(marks.path_data, "none", stroke_width=width)
                                      for width, marks in sizes.items()))
    return (svg.use(pits, svg.translate(0.35, 0.5), stroke=light, opacity=0.45)
            + svg.use(pits, stroke=dark, opacity=0.45))


def baked_clay(unit: str, fill: str) -> str:
    """Sunscorch terrain 4: baked clay that has cracked into plates of every size. A few of them are
    regular hexagons, as they are where clay dries evenly."""
    source, defs, texture = texture_parts(unit, "f")
    light, dark = mix(fill, "#f0b090", 0.42), mix(fill, "#1a070c", 0.62)
    wash = soft_wash(defs, source, ((dark, 0.2), (light, 0.2)), 13, (22, 42), 38)
    centers, sizes = [], []
    hexagons = (((44, 46), 26), ((136, 84), 19), ((66, 140), 22))
    for middle, spacing in hexagons:
        turn = source.uniform(0, 60)
        centers += [middle, *(polar(spacing, turn + 60 * corner, middle) for corner in range(6))]
    crowding = smooth_noise(source, (2, 3))
    for _attempt in range(3000):
        center = source.uniform(0, DETAIL_SIZE), source.uniform(0, DETAIL_SIZE)
        room = 18 + 8 * crowding(*center)
        if all(texture_distance(center, other) > max(9, room) for other in centers):
            centers.append(center)
    cracks = {0.6: BrushMarks(), 1.2: BrushMarks()}
    paler, darker = BrushMarks(), BrushMarks()
    regular = range(0, 7 * len(hexagons), 7)
    bends: dict[tuple[int, int], tuple[float, float]] = {}
    for index, corners in cell_mosaic(texture, centers):
        outline = []
        for (corner, behind), (after, _next) in zip(corners, [*corners[1:], corners[0]]):
            key, is_drawn = (min(index, behind), max(index, behind)), index > behind
            along, sideways = bends.setdefault(key, (
                source.uniform(0.35, 0.65),
                0 if index in regular or behind in regular else source.uniform(-0.07, 0.07)))
            if is_drawn:
                # The neighbor walks along the same edge in the opposite direction.
                along, sideways = 1 - along, -sideways
            across = after[0] - corner[0], after[1] - corner[1]
            middle = (corner[0] + across[0] * along - across[1] * sideways,
                      corner[1] + across[1] * along + across[0] * sideways)
            outline += [corner, middle]
            if not is_drawn:
                is_wide = crowding(*corner) + source.uniform(-0.7, 0.7) > 0
                cracks[1.2 if is_wide else 0.6].outline([corner, middle, after], False, False)
        tone = source.random()
        if index in regular or tone < 0.1 or tone > 0.88:
            (paler if index in regular or tone < 0.1 else darker).outline(outline, smooth=False)
    network = defs.shape("cracks", "".join(svg.path(marks.path_data, "none", stroke_width=width)
                                           for width, marks in cracks.items()))
    return finished_texture(
        texture, defs, wash, paler.filled(light, 0.16), darker.filled(dark, 0.15),
        svg.use(network, svg.translate(0.6, 0.8), stroke=light, opacity=0.3),
        svg.use(network, stroke=dark, opacity=0.55))


# Surface: its texture, and the props that appear on its free tiles.
SUNSCORCH_COAST: dict[str, tuple[Painter, dict[str, Painter]]] = {
    "path": (tidal_flat, {"tracks": gull_tracks, "seaweed": seaweed_strand, "fans": fan_shells}),
    "terrain1": (beach_sand, {"spiral": spiral_shell, "starfish": starfish, "fans": fan_shells,
                              "dollars": sand_dollars}),
    "terrain2": (dune_field, {"grass": compass_grass, "starfish": starfish, "spiral": spiral_shell,
                              "angle": driftwood_angle, "fans": fan_shells}),
    "terrain3": (sandstone_benches, {"agave": agave_rosette, "fossil": fossil_slab,
                                     "grass": compass_grass, "broken-fossil": broken_fossil,
                                     "boulder": cracked_boulder}),
    "terrain4": (baked_clay, {"sundial": pebble_sundial, "agave": agave_rosette,
                              "boulder": cracked_boulder, "fossil-pair": fossil_pair}),
}
