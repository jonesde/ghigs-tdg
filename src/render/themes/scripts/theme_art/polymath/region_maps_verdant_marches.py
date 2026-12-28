"""Region map of the Verdant Marches: fields in a loose multiplication grid. Orchards stand in rows and
columns like products, a still river widens to a pond, and a loam road that leads from marker to
marker crosses it on a stone bridge."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, mix
from ..images import map_image
from ..outline import inset_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs, painted_shadow
from ..svg import Point
from . import palette
from .region_maps_shared import (Route, crown_shape, light_and_shade, placed, quiet,
                                 soft_spots, spline_path, sunken_area)

REGION = palette.REGIONS[0]
SHADE = "#0e1f1a"
SUN = "#eef0a8"

COLUMNS = (-30, 150, 335, 505, 690, 860, 962, 1130)
ROWS = (-30, 112, 214, 330, 366, 474, 592, 730)

# Column and row where a field starts and ends, and what grows on it.
FIELDS = (
    (0, 0, 1, 2, "meadow"), (1, 0, 2, 2, "wheat"), (2, 0, 4, 1, "mown"), (2, 1, 4, 2, "clover"),
    (4, 0, 5, 2, "meadow"), (5, 0, 7, 2, "mown"),
    (0, 2, 1, 3, "wheat"), (1, 2, 3, 3, "mown"), (3, 2, 4, 3, "wheat"), (4, 2, 6, 3, "loam"),
    (6, 2, 7, 4, "clover"), (6, 4, 7, 6, "wheat"),
    (0, 4, 1, 7, "mown"), (1, 4, 3, 5, "clover"), (3, 4, 6, 5, "meadow"),
    (1, 5, 2, 6, "wheat"), (2, 5, 4, 6, "clover"), (4, 5, 6, 7, "meadow"),
    (1, 6, 3, 7, "loam"), (3, 6, 4, 7, "mown"), (6, 6, 7, 7, "clover"),
)


def field_corner(column: int, row: int) -> Point:
    source = seeded_random("verdant-corner", column, row)
    return COLUMNS[column] + source.uniform(-13, 13), ROWS[row] + source.uniform(-9, 9)


def crop_paints(defs: UnitDefs) -> dict[str, str]:
    """Rows of crops as repeating stripes: how far one repeat goes, and its colors from the lit side to
    the furrow."""
    grass, tall, heath, deep = (quiet(fill, SHADE, 0.24) for fill in REGION.terrain)
    crops = {
        "meadow": ((17, 6), grass, mix(grass, tall, 0.32)),
        "mown": ((-4.5, 15), mix(tall, grass, 0.4), mix(tall, heath, 0.25)),
        "wheat": ((1, 4), mix(grass, "#b89a4c", 0.55), mix(grass, "#9a8440", 0.58)),
        "clover": ((3.5, -1.5), mix(heath, tall, 0.4), mix(heath, tall, 0.12)),
        "loam": ((-0.75, 4.5), mix(heath, "#80663e", 0.62), mix(heath, "#69532f", 0.72)),
    }
    paints = {}
    for name, (repeat, light, dark) in crops.items():
        paints[name] = defs.linear(name, (0, 0), repeat, (
            (0.4, light), (0.75, dark)), spread="reflect")
    return paints


def fields(defs: UnitDefs) -> str:
    """All fields of one crop are one path. Its thick stroke in the same paint rounds the corners."""
    corner_radius = 6
    paints, outlines = crop_paints(defs), dict.fromkeys(crop_paints(defs), "")
    for first_column, first_row, last_column, last_row, crop in FIELDS:
        corners = [field_corner(first_column, first_row), field_corner(last_column, first_row),
                   field_corner(last_column, last_row), field_corner(first_column, last_row)]
        outlines[crop] += svg.polygon_path(inset_outline(corners, 3.4 + corner_radius))
    borders = crops = ""
    for crop, outline in outlines.items():
        shape = defs.shape(crop + "-fields", svg.path(outline, None))
        borders += svg.use(shape)
        crops += svg.use(shape, fill=paints[crop], stroke=paints[crop])
    border_paint = quiet(REGION.terrain[3], SHADE, 0.35)
    return (svg.group(borders, None, fill=border_paint, stroke=border_paint,
                      stroke_width=2 * corner_radius + 3)
            + svg.group(crops, None, stroke_width=2 * corner_radius))


def hedges(defs: UnitDefs, shadow: str, paints: Ramp) -> str:
    """Bushes along the field borders: dotted lines with uneven gaps, one over the other."""
    lines = (((1, 0), (1, 1), (1, 2)), ((2, 1), (3, 1), (4, 1)), ((4, 0), (4, 1), (4, 2)),
             ((5, 0), (5, 1), (5, 2)), ((3, 2), (3, 3)), ((4, 2), (4, 3)), ((6, 4), (7, 4)),
             ((2, 5), (2, 6)), ((4, 5), (4, 6), (4, 7)), ((1, 6), (2, 6), (3, 6)), ((6, 6), (7, 6)))
    data = "".join(svg.polygon_path([field_corner(*corner) for corner in line], closed=False)
                   for line in lines)
    bushes = "0 7 0 9 0 5 0 12 0 8 0 6 0 7 0 15 0 6"
    line = defs.shape("hedge", svg.path(data, "none", stroke_dasharray=bushes))
    return (svg.use(line, "translate(2.4 3.2)", stroke=shadow, stroke_width=9, opacity=0.4)
            + svg.use(line, stroke=paints.shadow, stroke_width=9)
            + svg.use(line, "translate(-.7 -.9)", stroke=paints.mid, stroke_width=6)
            + svg.use(line, "translate(-1.6 -2)", stroke=paints.light, stroke_width=2.6))


# The river widens to a pond and leaves the map under the road.
RIVER_MIDDLE = ((-40, 338), (50, 344), (130, 366), (215, 352), (300, 336), (385, 344), (470, 364),
                (560, 356), (640, 334), (720, 336), (775, 340), (815, 340), (850, 338), (885, 340), (930, 342),
                (1000, 344), (1060, 338), (1140, 348))
RIVER_WIDTHS = (34, 32, 26, 30, 25, 29, 24, 30, 24, 28, 62, 92, 88, 52, 24, 26, 23, 26)
BRIDGE = (950, 343)


def river(defs: UnitDefs, bank: str) -> str:
    water = defs.linear("water", (0, 300), (60, 390), ((0, "#1a4a52"), (0.5, "#2d6a70"), (1, "#205058")))
    flow = ("M-9 343Q60 347 130 369M160 361T300 333M318 340Q400 340 450 362M500 358Q590 354 628 336"
            "M650 340Q700 330 760 342M806 326Q850 306 884 332M798 354Q846 374 888 350M826 340Q850 330 868 342"
            "M990 342Q1040 344 1090 338")
    lilies = "M800 316h.1M810 310h.1M808 322h.1M864 364h.1M852 370h.1M872 354h.1M392 334h.1M402 331h.1"
    content = (svg.path(flow, "none", stroke="#bfe6dc", stroke_width=1.4, opacity=0.4)
               + svg.path(lilies, "none", stroke="#0a2a26", stroke_width=7.4, opacity=0.6,
                          transform="translate(1 1.4)")
               + svg.path(lilies, "none", stroke="#6ba05a", stroke_width=6.6))
    outline = spline_path(tapered_stroke(RIVER_MIDDLE, RIVER_WIDTHS))
    drawn = sunken_area(defs, "river", outline, water, "#c2d08c", "#0a2320", 5, content)
    return (svg.use(defs.prefix + "river", stroke=bank, fill=bank, stroke_width=11) + drawn + rowing_boat())


def rowing_boat() -> str:
    hull = "M-15 0C-11-6 6-7 15 0 6 7-11 6-15 0z"
    return svg.group(
        svg.path(hull, "#04100e", opacity=0.45, transform="translate(-1 5)")
        + svg.path(hull, "#a88658", stroke="#1a1510", stroke_width=1.4)
        + svg.path("M-11.5 0C-8-3.6 5-4.2 11 0 5 4.2-8 3.6-11.5 0z", "#3c2e1f")
        + svg.path("M-5-3.7v7.4M3-4v8", "none", stroke="#c9ad7c", stroke_width=2.2),
        "translate(836 350) rotate(24)")


def yard_distance(point_x: float, point_y: float) -> float:
    """How far a place is from the rounded yard of the farm."""
    beyond = [max(abs(value - middle) - reach, 0)
              for value, middle, reach in ((point_x, 830, 62), (point_y, 612, 34))]
    return math.hypot(*beyond) - 14


def road(defs: UnitDefs, route: Route) -> str:
    source = seeded_random("verdant-road")
    ways = route.ways(source, 6)
    lane = [(812 - 0.06 * (step - 460), step) for step in range(462, 600, 6)]
    outline = route.area(source, ways, (
        yard_distance, lambda *place: min(math.dist(place, sample) for sample in lane) - 8))
    loam = mix(REGION.path, "#a07c50", 0.07)
    ruts = defs.shape("ruts", svg.path("".join(svg.smooth_path(way, closed=False) for way in ways),
                                       "none", 0))
    pebbles = ""
    for _pebble in range(40):
        start, end = source.choice(list(zip(route.main, route.main[1:])))
        share, side = source.uniform(0.25, 0.75), source.choice((-10, 10))
        pebbles += (f"M{round(start[0] + (end[0] - start[0]) * share + source.uniform(-4, 4))} "
                    f"{round(start[1] + (end[1] - start[1]) * share + side + source.uniform(-4, 4))}h.1")
    floor = (svg.use(ruts, stroke="#a88a5e", stroke_width=20, opacity=0.2)
             + svg.use(ruts, stroke=loam, stroke_width=9)
             + svg.rect(764, 574, 132, 76, "#7a6340", 12, opacity=0.6)
             + svg.path(pebbles, "none", stroke="#a08c6c", stroke_width=2.4, opacity=0.6))
    drawn = sunken_area(defs, "road", outline, loam, mix(REGION.rim, SHADE, 0.12), "#1c150c", 3, floor)
    edge = defs.prefix + "road"
    tufts = ((mix(REGION.terrain[3], SHADE, 0.15), 6.5, "0 7 0 6 0 41 0 8 0 63"),
             (mix(REGION.terrain[1], SHADE, 0.12), 4.6, "0 5 0 57 0 4 0 6 0 88"))
    return drawn + "".join(
        svg.use(edge, fill="none", stroke=paint, stroke_width=width, stroke_dasharray=gaps)
        for paint, width, gaps in tufts)


def bridge(defs: UnitDefs) -> str:
    """A short stone bridge: a deck of slabs across the way, and a wall along each side."""
    deck = svg.group(
        svg.path("M-26-27H26V27H-26Z", "#04100e", opacity=0.45, transform="translate(7 9)")
        + svg.path("M-24-25L-30-33M24-25L30-33M-24 25L-30 33M24 25L30 33", "none", stroke="#1c2420",
                   stroke_width=9.6)
        + svg.path("M-24-25L-30-33M24-25L30-33M-24 25L-30 33M24 25L30 33", "none", stroke="#8d9488",
                   stroke_width=6.6)
        + svg.rect(-26, -27, 52, 54, "#666555", 2, stroke="#1c2420", stroke_width=2)
        + svg.path("M-20-16H20M-20-5H20M-20 6H20M-20 17H20M-6-27V-16M8-16V-5M-9-5V6M5 6V17M-7 17V27", "none",
                   stroke="#3f4036", stroke_width=1.3)
        + svg.path("M-19-14.6H20M-19-3.6H20M-19 7.4H20M-19 18.4H20", "none", stroke="#8f8d78", opacity=0.7))
    wall = defs.shape("wall", (
        svg.rect(2, -24, 8, 54, "#04100e", 2, opacity=0.4)
        + svg.rect(-4.5, -28, 9, 56, "#949b8e", 2, stroke="#1c2420", stroke_width=1.6)
        + svg.path("M-4-15H4M-4-1H4M-4 13H4", "none", stroke="#4a534c", stroke_width=1.2)
        + svg.path("M-3-26V26", "none", stroke="#d3d7c6", stroke_width=1.5)))
    return svg.group(deck + svg.use(wall, "translate(-25)") + svg.use(wall, "translate(25)"),
                     svg.translate(*BRIDGE))


def crop_circle(defs: UnitDefs) -> str:
    """A circle, a triangle in it and three discs that somebody has pressed into the grass overnight."""
    figure = defs.shape("figure", (
        svg.circle(0, 0, 25, "none") + svg.polygon([polar(25, turn) for turn in (-90, 30, 150)], "none")
        + svg.path("".join(f"M{svg.numbers(polar(34, turn))}h.1" for turn in (-30, 90, 210)),
                   None, stroke_width=11)))
    return (svg.use(figure, "translate(324 270)", stroke="#16341f", stroke_width=5.6, opacity=0.4)
            + svg.use(figure, "translate(325 272)", stroke="#a3bd70", stroke_width=5, opacity=0.62))


def farmstead(defs: UnitDefs) -> str:
    """A barn, a thatched shed and a silo in a fenced yard, with three round bales."""
    tile, straw = quiet("#c25a3e", SHADE, 0.12), quiet("#c8a552", SHADE, 0.14)

    def roof(center: Point, size: Point, paint: str, turn: float, seam_count: int) -> str:
        """Two slopes along a ridge. The slope toward the light is the bright one."""
        length, width = size
        left, top = -length / 2, -width / 2
        seams = "".join(f"M{svg.number(left + length * index / seam_count)} {svg.number(top)}v{width}"
                        for index in range(1, seam_count))
        return svg.group(
            svg.rect(left, top, length, width, darken(paint, 0.4), 1, stroke=darken(paint, 0.78),
                     stroke_width=2.4)
            + svg.rect(left, top if turn < 45 else 0, length, width / 2, mix(paint, "#ffe6ac", 0.14))
            + svg.path(seams, "none", stroke=darken(paint, 0.6), opacity=0.55)
            + svg.line(left, 0, -left, 0, mix(paint, "#fff0c8", 0.55), 2.2),
            svg.translate(*center) + svg.rotate(turn))

    def cast(center: Point, size: Point, height: float) -> str:
        return painted_shadow(svg.polygon_path([
            (center[0] + side_x * size[0] / 2, center[1] + side_y * size[1] / 2)
            for side_x, side_y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), height, 0.45)

    silo = svg.path("".join(f"M876 634L{svg.numbers(polar(13.5, turn, (876, 634)), 1)}"
                            for turn in range(0, 360, 45)), "none", stroke="#4c5a5c", stroke_width=1.1)
    silo_paint = defs.lit_dome("silo", Ramp("#66757a", "#a8b2b2", "#e2e6dc"), (876, 634), 14)
    bale = defs.shape("bale", (
        svg.circle(2.6, 3.4, 7.5, "#0a0a06", opacity=0.45)
        + svg.circle(0, 0, 7.5, "#d0ab58", stroke="#4a3816", stroke_width=1.5)
        + svg.path("M0 0Q3-2 3 1T-2 3T-4-2T2-4.6T5 1", "none", stroke="#8a6a2c", stroke_width=1.1)))
    fence = defs.shape("fence", svg.path("M800 562H770Q752 562 752 580V646Q752 663 770 663H892Q908 663 908"
                                         " 646V580Q908 562 892 562H824", "none"))
    return (svg.use(fence, "translate(2 3)", stroke="#04100e", stroke_width=2.4, opacity=0.5)
            + svg.use(fence, stroke="#b59a6c", stroke_width=1.8)
            + svg.use(fence, stroke="#d8c08e", stroke_width=4.4, stroke_dasharray="0 14.4")
            + cast((794, 626), (62, 42), 14) + roof((794, 626), (62, 42), tile, 0, 8)
            + cast((872, 592), (26, 38), 11) + roof((872, 592), (38, 26), straw, 90, 6)
            + svg.circle(884, 645, 14, "#04100e", opacity=0.45)
            + svg.circle(876, 634, 14, silo_paint, stroke="#1c2628", stroke_width=1.8) + silo
            + svg.circle(876, 634, 3, "#5c6c70")
            + svg.use(bale, "translate(842 650)") + svg.use(bale, "translate(846 632)")
            + svg.use(bale, "translate(772 588)"))


def orchard(defs: UnitDefs, tree: str, name: str, origin: Point, counts: tuple[int, int], gap: float,
            slant: float) -> str:
    """`counts` columns times rows of equal trees."""
    columns, rows = counts
    line = defs.shape(name, "".join(placed(tree, (gap * index, slant * index), gap / 27)
                                    for index in range(columns)))
    return "".join(svg.use(line, svg.translate(origin[0] - slant * index, origin[1] + gap * index))
                   for index in range(rows))


def woods(source: random.Random, trees: Sequence[str], route: Route) -> str:
    """Loose groups of trees at the edges of the map."""
    markup = ""
    for center, count, reach in (((1062, 60), 11, 58), ((1068, 640), 11, 50), ((14, 545), 6, 34),
                                 ((476, 668), 4, 40), ((1062, 270), 4, 30)):
        members: list[Point] = []
        for _attempt in range(count * 30):
            place = (round(center[0] + source.gauss(0, reach * 0.55)),
                     round(center[1] + source.gauss(0, reach * 0.5)))
            if len(members) < count and route.distance(*place) > 62 and all(
                    abs(place[0] - other[0]) + abs(place[1] - other[1]) > 18 for other in members):
                members.append(place)
        markup += "".join(svg.use(trees[index % len(trees)], svg.translate(*place))
                          for index, place in enumerate(sorted(members, key=lambda place: place[1])))
    return markup


def verdant_marches() -> str:
    defs, source, route = UnitDefs("polymath", "map0"), seeded_random("map0"), Route(0)
    leaves = Ramp(*(quiet(color, SHADE, 0.12) for color in ("#1f4a30", "#356a3a", "#7fae58")))
    blossom = Ramp(*(quiet(color, SHADE, 0.14) for color in ("#2c5232", "#5b8446", "#b9d27a")))
    crowns = [crown_shape(source, defs, name, leaves, "#04100e", 7) for name in ("oak", "elm")]
    trees = [defs.shape(f"tree{index}", placed(crowns[index % 2], (0, 0), size))
             for index, size in enumerate((1.6, 1.2, 1.4, 1.65, 1.1))]
    fruit_tree = crown_shape(source, defs, "fruit", blossom, "#04100e", 6)
    content = (
        svg.rect(0, 0, 1100, 700, quiet(REGION.terrain[2], SHADE, 0.3)) + fields(defs) + crop_circle(defs)
        + hedges(defs, "#04100e", leaves) + river(defs, quiet(REGION.terrain[3], SHADE, 0.15))
        + road(defs, route) + bridge(defs) + farmstead(defs)
        + orchard(defs, fruit_tree, "row-of-three", (196, 26), (4, 2), 27, 1)
        + orchard(defs, fruit_tree, "row-of-four", (550, 26), (4, 3), 25, -1)
        + orchard(defs, fruit_tree, "row-of-six", (216, 620), (6, 3), 26, 1)
        + woods(source, trees, route)
        + soft_spots(defs, "clouds", "#04100e", 0.3, ((610, 130, 210, 80, -14), (300, 590, 240, 90, -10),
                                                      (1010, 420, 150, 110, 20)))
        + light_and_shade(defs, SUN, "#050f10", 0.09, 0.3))
    return map_image(content, defs.markup)
