"""Region map of the Thornpeak Wilds: two mountain ranges run from the top to the bottom between the columns
of the road. Moss and broken slate cover the valleys, and a ring of standing stones lies beside a tarn."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import mix
from ..images import map_image
from ..outline import irregular_outline, polar, seeded_random
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from . import palette
from .region_maps_shared import (MAP_HEIGHT, MAP_WIDTH, Relief, Route, area_above, light_and_shade,
                                 nearest_distance, quiet, soft_spots, spline_path, sunken_area, wavy_noise)

REGION = palette.REGIONS[2]
SHADE = "#15161c"
SUN = "#f0e6d2"
SHADOW = "#0b0a12"
LIMESTONE, SLATE, MOSS, CRAG = REGION.terrain
VALLEY = quiet(mix(MOSS, "#6f8a45", 0.35), SHADE, 0.2)
SCREE = "#8b8494"
TARN, STONE_RING = (1004, 446), (886, 404)

# A range from its upper to its lower end. Between the ends stand the summits: place, height, and how far
# the spurs reach to the left and to the right.
Summit = tuple[float, float, float, float, float]
RANGES: tuple[tuple[Point, tuple[Summit, ...], Point], ...] = (
    ((350, -60), ((338, -10, 70, 70, 74), (322, 72, 95, 74, 100), (362, 158, 60, 78, 58),
                  (330, 262, 118, 86, 98), (356, 350, 56, 70, 62), (322, 408, 44, 60, 60)), (330, 462)),
    ((330, 646), ((338, 690, 60, 90, 80),), (350, 760)),
    ((628, -50), ((622, 0, 60, 84, 90),), (618, 70)),
    ((610, 172), ((622, 214, 52, 56, 62), (600, 300, 92, 70, 92), (640, 384, 66, 92, 62),
                  (604, 482, 124, 78, 104), (634, 580, 62, 86, 72), (616, 660, 88, 84, 90)), (620, 760)),
    ((-30, 190), ((22, 262, 70, 70, 74), (-6, 372, 100, 70, 112), (34, 468, 54, 70, 62),
                  (8, 590, 96, 60, 108)), (0, 730)),
    ((1090, -60), ((1052, 20, 74, 84, 70), (1080, 120, 92, 82, 60), (1062, 214, 48, 60, 60)), (1090, 300)),
    ((1100, 520), ((1072, 580, 60, 62, 60), (1050, 668, 92, 96, 70)), (1070, 760)),
)


def nearest_range(point_x: float, point_y: float) -> float:
    return min(nearest_distance((point_x, point_y), (start, *(summit[:2] for summit in summits), end))
               for start, summits, end in RANGES)


class MountainRange:
    """One crooked crest over several summits. Spurs run down from every summit to both sides, with gullies
    between them."""

    def __init__(self, source: random.Random, start: Point, summits: Sequence[Summit], end: Point) -> None:
        self.facets: list[tuple[tuple[float, float, float], ...]] = []
        self.scree = ""
        self.crest = [(*start, 0.0)]
        for index, summit in enumerate(summits):
            if index:
                before = summits[index - 1]
                share = source.uniform(0.4, 0.6)
                self.crest.append((before[0] + (summit[0] - before[0]) * share + source.uniform(-15, 15),
                                   before[1] + (summit[1] - before[1]) * share,
                                   min(before[2], summit[2]) * source.uniform(0.62, 0.8)))
            self.crest.append(summit[:3])
        self.crest.append((*end, 0.0))
        left, right = (self._slope(source, [summit[side] for summit in summits], direction)
                       for side, direction in ((3, 1), (4, -1)))
        self.foot = [start, *left, end, *reversed(right)]

    def _slope(self, source: random.Random, reaches: Sequence[float], direction: int) -> list[Point]:
        """Adds the facets at one side of the crest and returns its foot."""
        feet, shoulders, outline = [], [], []
        for index in range(1, len(self.crest) - 1):
            place, before, after = self.crest[index], self.crest[index - 1], self.crest[index + 1]
            turn = math.degrees(math.atan2(after[1] - before[1], after[0] - before[0])) + 90 * direction
            is_spur = index % 2 == 1
            spot = (index - 1) // 2
            reach = reaches[spot] if is_spur else 0.62 * min(reaches[spot], reaches[spot + 1])
            turn += source.uniform(-16, 16)
            foot = polar(reach, turn, place[:2])
            bend = polar(reach * source.uniform(0.44, 0.58), turn + source.uniform(-16, 16), place[:2])
            feet.append(foot)
            if not is_spur:
                self.scree += svg.polygon_path([polar(-12, turn, foot), *(
                    polar(source.uniform(16, 30), turn + side, foot) for side in (-48, 0, 48))])
            shoulders.append((*bend, place[2] * (0.62 if is_spur else 0.3)))
        last = len(feet) - 1
        for index, (foot, shoulder) in enumerate(zip(feet, shoulders)):
            summit = self.crest[index + 1]
            outline.append(foot)
            if index < last:
                following, lower = self.crest[index + 2], shoulders[index + 1]
                if index % 2 == 0:
                    self.facets += [(summit, following, lower), (summit, lower, shoulder)]
                else:
                    self.facets += [(summit, following, shoulder), (following, lower, shoulder)]
                spur, gully = (index, index + 1) if index % 2 == 0 else (index + 1, index)
                share, out = source.uniform(0.4, 0.62), source.uniform(-5, 13)
                along = [feet[gully][axis] - feet[spur][axis] for axis in (0, 1)]
                middle = polar(out, math.degrees(math.atan2(foot[1] - summit[1], foot[0] - summit[0])),
                               tuple(feet[spur][axis] + along[axis] * share for axis in (0, 1)))
                self.facets += [(shoulders[spur], shoulders[gully], (*middle, 0)),
                                (shoulders[spur], (*middle, 0), (*feet[spur], 0)),
                                (shoulders[gully], (*feet[gully], 0), (*middle, 0))]
                outline.append(middle)
        for tip, index in ((self.crest[0], 0), (self.crest[-1], last)):
            self.facets += [(tip, self.crest[index + 1], shoulders[index]),
                            (tip, shoulders[index], (*feet[index], 0))]
        return outline

    def cast(self, share: float) -> str:
        """The shadow of the crest on the ground, as a path."""
        thrown = [(point_x + SHADOW_DIRECTION[0] * height * share,
                   point_y + SHADOW_DIRECTION[1] * height * share)
                  for point_x, point_y, height in self.crest]
        return svg.polygon_path([*(place[:2] for place in self.crest), *reversed(thrown)])


def mountains(defs: UnitDefs) -> str:
    ranges = [MountainRange(seeded_random("range", index), *parts) for index, parts in enumerate(RANGES)]
    relief = Relief([mix(CRAG, SHADOW, 0.5), mix(CRAG, SHADOW, 0.34), mix(CRAG, SHADOW, 0.14),
                     mix(CRAG, "#8d86a8", 0.3), mix(CRAG, "#8d86a8", 0.75), "#8f87aa", "#a199b8", "#b5adc4"])
    for each in ranges:
        for facet in each.facets:
            if any(-4 < corner[0] < MAP_WIDTH + 4 and -4 < corner[1] < MAP_HEIGHT + 4 for corner in facet):
                relief.add(*facet)
    foot = defs.prefix + "foot"
    rock = defs.clip("rock", svg.path(
        "".join(svg.polygon_path(each.foot) for each in ranges), None, 0, id=foot))
    crest = defs.shape("crest", svg.path("".join(
        svg.polygon_path([place[:2] for place in each.crest], closed=False) for each in ranges), "none", 0))
    cast = defs.shape("cast", svg.path("".join(each.cast(1.6) for each in ranges), None, 0))
    ink = mix(CRAG, SHADOW, 0.65)
    scree = "".join(
        svg.use(foot, svg.translate(*offset), stroke=paint, stroke_width=width, stroke_dasharray=gaps)
        for offset, paint, width, gaps in (
            ((9, 5), "#5d5766", 6, "0 11 0 17 0 48 0 9 0 71"),
            ((-9, -3), "#a8a0ae", 6, "0 13 0 8 0 61 0 19 0 37"), ((2, 9), "#a8a0ae", 4, "0 7 0 9 0 6 0 53"),
            ((-6, 6), "#5d5766", 4, "0 6 0 23 0 8 0 44")))
    return (
        svg.path("".join(each.scree for each in ranges), SCREE, 0, stroke=SCREE, stroke_width=9,
                 opacity=0.6)
        + svg.group(svg.use(foot, stroke=SCREE, stroke_width=14, opacity=0.5) + scree, None, fill="none")
        + svg.group("".join(svg.use(cast, stroke_width=width) for width in (30, 14, 1)), None,
                    fill=SHADOW, stroke=SHADOW, fill_opacity=0.17, stroke_opacity=0.17)
        + svg.use(foot, fill=mix(CRAG, SHADOW, 0.1), stroke=ink, stroke_width=3) + relief.markup
        + svg.group(svg.use(foot, stroke=SHADOW, stroke_width=44, opacity=0.13)
                    + svg.use(foot, stroke=SHADOW, stroke_width=20, opacity=0.1)
                    + svg.use(crest, stroke=SUN, stroke_width=26, opacity=0.1),
                    None, fill="none", clip_path=rock)
        + svg.use(crest, stroke="#d8d0dc", stroke_width=1.6, opacity=0.7))


# Outcrops of slate: center, half width and half height.
OUTCROPS = ((104, 34, 74, 24), (112, 318, 22, 74), (444, 30, 40, 24), (548, 316, 20, 64),
            (848, 52, 92, 30), (868, 292, 50, 40), (706, 236, 14, 50), (926, 520, 62, 26), (858, 676, 80, 20),
            (482, 676, 50, 18), (1024, 356, 44, 26))


def split_plate(source: random.Random, plate: list[Point], largest: float) -> list[list[Point]]:
    """Breaks a convex plate along crooked cuts until no piece is larger than its own random limit."""
    area = abs(sum(first[0] * second[1] - second[0] * first[1]
                   for first, second in zip(plate, [*plate[1:], plate[0]]))) / 2
    if area < largest * source.uniform(0.35, 1.3):
        return [plate]
    lengths = [math.dist(point, plate[(index + 1) % len(plate)]) for index, point in enumerate(plate)]
    first = lengths.index(max(lengths))
    second = (first + len(plate) // 2) % len(plate)
    cuts = []
    for side in sorted((first, second)):
        start, end, share = plate[side], plate[(side + 1) % len(plate)], source.uniform(0.3, 0.7)
        cuts.append((start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share))
    lower, upper = sorted((first, second))
    pieces = ([*plate[:lower + 1], cuts[0], cuts[1], *plate[upper + 1:]],
              [cuts[0], *plate[lower + 1:upper + 1], cuts[1]])
    return [part for piece in pieces for part in split_plate(source, piece, largest)]


def slate_plates(defs: UnitDefs) -> str:
    """Slate that frost has broken into plates of every size."""
    source, data = seeded_random("plates"), ""
    for center_x, center_y, reach_x, reach_y in OUTCROPS:
        outline = irregular_outline(source, (center_x, center_y), reach_x, reach_y, 7, 0.2)
        for piece in split_plate(source, outline, 1700):
            middle = [sum(point[axis] for point in piece) / len(piece) for axis in (0, 1)]
            drift = source.uniform(0, 5), source.uniform(0, 4)
            data += svg.polygon_path([tuple(
                middle[axis] + (point[axis] - middle[axis]) * 0.88 + drift[axis] for axis in (0, 1))
                for point in piece])
    plates = defs.shape("plates", svg.path(data, None, 0))
    return (svg.use(plates, "translate(2.4 3.2)", fill=SHADOW, opacity=0.5)
            + svg.use(plates, "translate(-.8 -1)", fill="#b8afb9")
            + svg.use(plates, fill=mix("#7d7584", SHADE, 0.05)))


def height_lines(defs: UnitDefs) -> str:
    bends = wavy_noise(seeded_random("height-lines"), 150)

    def height(point_x: float, point_y: float) -> float:
        return 14 * bends(point_x, point_y) - nearest_range(point_x, point_y)

    return svg.path("".join(area_above(height, level, 72, 11) for level in (-122, -100)), "none", 0,
                    stroke="#d8d0a8", stroke_width=1.3, opacity=0.36)


def grass(defs: UnitDefs) -> str:
    identifier = defs.prefix + "grass"
    defs.shape("tufts", svg.element("pattern", {
        "id": identifier, "width": 58, "height": 46, "patternUnits": "userSpaceOnUse",
        "patternTransform": "rotate(-14)"},
        svg.path("M6 9l2-5 2 5M37 7l2-4 2 4M22 29l2-5 2 5M50 36l1-4 2 4", "none", stroke="#a8bd74",
                 stroke_width=1.3, opacity=0.4)))
    return svg.rect(0, 0, MAP_WIDTH, MAP_HEIGHT, f"url(#{identifier})")


def tarn(defs: UnitDefs) -> str:
    """A mountain lake, and the ring of standing stones above its bank."""
    outline = spline_path(irregular_outline(seeded_random("tarn"), TARN, 50, 36, 10, 0.2))
    water = defs.linear("water", (960, 410), (1040, 480), ((0, "#1f4654"), (0.6, "#3f7482"), (1, "#2d5866")))
    ripples = svg.path("M978 440q16-8 34-2M986 454q20 6 40-3M1010 432q10-2 18 4", "none", stroke="#c6e2e2",
                       stroke_width=1.4, opacity=0.5)
    source, stones = seeded_random("stone-ring"), ""
    for index in range(8):
        if index == 3:
            continue
        turn = 45 * index + source.uniform(-6, 6)
        center, half = polar(38, turn, STONE_RING), (source.uniform(5, 7), source.uniform(9, 12))
        stones += svg.polygon_path([
            (center[0] + across * math.cos(math.radians(turn)) - down * math.sin(math.radians(turn)),
             center[1] + across * math.sin(math.radians(turn)) + down * math.cos(math.radians(turn)))
            for across, down in ((-half[0], -half[1]), (half[0], -half[1] * 0.8), (half[0] * 0.8, half[1]),
                                 (-half[0], half[1] * 0.8))])
    ring = defs.shape("stones", svg.path(stones, None))
    shadow = "".join(svg.use(ring, svg.translate(0.6 * height, 0.8 * height), opacity=0.2)
                     for height in (3, 6, 9, 12, 15))
    return (sunken_area(defs, "tarn", outline, water, mix(LIMESTONE, SUN, 0.4), SHADOW, 5, ripples)
            + svg.path("M803 432Q824 428 846 414", "none", stroke="#a3966f", stroke_width=7, opacity=0.4)
            + svg.circle(*STONE_RING, 48, "#a3a870", opacity=0.35)
            + svg.group(shadow, None, fill=SHADOW, stroke=SHADOW, stroke_width=2)
            + svg.use(ring, stroke="#2c2833", stroke_width=2)
            + svg.use(ring, "translate(-.6 -.8)", fill="#d3ccc0"))


def brambles(defs: UnitDefs) -> str:
    """Long thorn shoots that arch over the moss, with spikes on both sides."""
    stems = spikes = blossoms = ""
    for start, turn, length in (((262, 566), -50, 90), ((268, 560), -100, 74), ((110, 214), 20, 70),
                                ((104, 208), 95, 66),
                                ((838, 536), -40, 100), ((830, 530), -90, 66), ((1010, 250), -140, 70),
                                ((1004, 256), 160, 90)):
        middle = polar(length * 0.62, turn - 34, start)
        end = polar(length, turn, start)
        stems += f"M{svg.numbers(start, 0)}Q{svg.numbers((*middle, *end), 0)}"
        for share in (0.25, 0.5, 0.75):
            place = tuple((1 - share) ** 2 * start[axis] + 2 * share * (1 - share) * middle[axis]
                          + share ** 2 * end[axis] for axis in (0, 1))
            heading = turn - 40 + 75 * share
            for side in (-60, 60):
                spikes += f"M{svg.numbers(place, 0)}l{svg.numbers(polar(8, heading + side), 0)}"
            if share == 0.5:
                blossoms += f"M{svg.numbers(end, 0)}h.1M{svg.numbers(place, 0)}h.1"
    shoots = defs.shape("shoots", svg.path(stems, "none"))
    flowers = defs.shape("flowers", svg.path(blossoms, None))
    bush = defs.shape("bush", svg.use(shoots, stroke_width=4.4)
                      + svg.path(spikes, "none", stroke_width=1.8))
    return (svg.use(bush, "translate(4 5.4)", stroke=SHADOW, opacity=0.4) + svg.use(bush, stroke="#3a2030")
            + svg.use(shoots, "translate(-.6 -.8)", stroke="#96607a", stroke_width=1.5)
            + svg.use(flowers, stroke="#c265a4", stroke_width=7)
            + svg.use(flowers, stroke="#f2c0de", stroke_width=2.6))


def scree_road(defs: UnitDefs, route: Route) -> str:
    """The trodden way of dark scree, edged with loose stones."""
    source = seeded_random("map2")
    ways = route.ways(source, 6)
    earth = mix(REGION.path, "#a08a7c", 0.07)
    ruts = defs.shape("ruts", svg.path("".join(svg.smooth_path(line, closed=False) for line in ways),
                                       "none", 0))
    floor = (svg.use(ruts, stroke="#a08c7a", stroke_width=20, opacity=0.15)
             + svg.use(ruts, stroke=earth, stroke_width=9, opacity=0.8))
    drawn = sunken_area(defs, "way", route.area(source, ways, spacing=31), earth, "#a3a878", SHADOW, 2.4,
                        floor)
    edge, stones = defs.prefix + "way", "0 7 0 19 0 6 1 33 0 24"
    return (drawn + svg.use(edge, fill="none", stroke="#211d20", stroke_width=5.6, stroke_dasharray=stones)
            + svg.use(edge, "translate(-.5 -.7)", fill="none", stroke="#b0a596", stroke_width=3.6,
                      stroke_dasharray=stones))


def thornpeak_wilds() -> str:
    defs, route = UnitDefs("polymath", "map2"), Route(2)
    content = (
        svg.rect(0, 0, MAP_WIDTH, MAP_HEIGHT, VALLEY)
        + soft_spots(defs, "heath", "#8d8a5c", 0.5, ((440, 330, 90, 260, 6), (120, 260, 110, 200, 0),
                                                    (930, 330, 190, 150, 0), (760, 40, 260, 70, 0)))
        + grass(defs) + height_lines(defs) + slate_plates(defs) + scree_road(defs, route)
        + tarn(defs) + mountains(defs) + brambles(defs)
        + light_and_shade(defs, SUN, "#050508", 0.1, 0.3))
    return map_image(content, defs.markup)
