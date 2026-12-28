"""Region map of the Sunscorch Coast: an atoll. A way of wet sand runs around the lagoon,
the sea lies outside in lines of equal depth, and an opening in the reef parts the last level from the
first."""

from __future__ import annotations

import math

from .. import svg
from ..color import mix
from ..images import map_image
from ..outline import irregular_outline, polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .region_maps_shared import (MAP_HEIGHT, Relief, Route, area_above, light_and_shade, nearest_distance,
                                 placed, quiet, soft_spots, spline_path, standing_rock,
                                 wavy_noise)

REGION = palette.REGIONS[1]
SHADE = "#101a21"
SUN = "#ffe2ac"
SHADOW = "#050d12"

LAGOON_CENTER, LAGOON_REACH = (550, 360), (390, 240)
# The opening of the reef between the last level and the first.
OPENING = ((60, 436), (180, 424), (330, 400))
DEEP_SEA, OPEN_SEA, SHELF, SHALLOWS = "#164653", "#1b5663", "#27757a", "#4a9f97"


def ring_place(degrees: float, reach: float) -> Point:
    """A place on the atoll: `reach` 1 is the line of the levels, less is toward the lagoon."""
    unit_x, unit_y = polar(reach, degrees)
    return LAGOON_CENTER[0] + LAGOON_REACH[0] * unit_x, LAGOON_CENTER[1] + LAGOON_REACH[1] * unit_y


def shore_distance(route: Route):
    """How far a place lies inside the shore line. It is negative in the water."""
    noise, wide_noise = (wavy_noise(seeded_random("shore", length), length) for length in (85, 210))
    ring_line = [ring_place(degrees, 1) for degrees in range(0, 360, 3)]
    # Three branches lie so close to the edge of the map that their islets have to be small.
    islets = [(place, min(56, place[0] + 2, place[1] - 3, MAP_HEIGHT - place[1] + 6))
              for _level, place in route.branches]

    def inside(point_x: float, point_y: float) -> float:
        place = point_x, point_y
        shares = [70 - min(math.dist(place, sample) for sample in ring_line)]
        shares += [radius - math.dist(place, islet) for islet, radius in islets]
        shares += [31 - nearest_distance(place, pair) for pair in route.branches]
        highest = max(shares)
        merged = highest + 6 * math.log(sum(math.exp((share - highest) / 6) for share in shares))
        opening = nearest_distance(place, OPENING) - 13
        at_islet = min(math.dist(place, islet) for islet, _radius in islets) < 75
        rough = 0.15 if at_islet else 1
        return min(merged + rough * (5 * noise(*place) + 6 * wide_noise(*place)), max(opening, -34))

    return inside


# Patches of the reef: reach from the middle of the lagoon, first angle, length in degrees, and half width.
REEF_PATCHES = ((0.85, 188, 27, 15), (0.85, 226, 10, 9), (0.85, 244, 33, 13), (0.85, 292, 14, 10),
                (0.85, 318, 26, 16), (0.85, 353, 9, 8), (0.85, 12, 32, 13), (0.85, 56, 13, 15),
                (0.85, 82, 30, 12), (0.85, 124, 12, 9), (0.85, 145, 27, 15), (0.52, 192, 40, 11), (0.55, 252, 20, 14),
                (0.5, 300, 46, 12), (0.55, 10, 24, 14), (0.52, 122, 34, 11))


def swell(defs: UnitDefs) -> str:
    """Rows of sine waves over the open sea, broken by gaps."""
    line = defs.shape("swell", svg.path("M-60 0q30-13 60 0" + "t60 0" * 22, "none"))
    rows = defs.shape("rows", "".join(
        svg.use(line, svg.translate(-(index * 37 % 120), 27 * index), stroke_dashoffset=index * 97 % 400)
        for index in range(5)))
    sea = "".join(svg.use(rows, svg.translate(60 - 23 * index, 10 + 135 * index)) for index in range(6))
    return svg.group(sea, None, stroke="#8fd0cc", stroke_width=1.5, opacity=0.24,
                     stroke_dasharray="150 46 60 90 210 70")


def lagoon(defs: UnitDefs, palm: str) -> str:
    """Coral heads that have grown together to lobed patches, in two loose ovals around a bar of sand."""
    source = seeded_random("reef")
    deep = defs.radial("deep", (0, 0), 1, ((0, "#1b6470"), (0.6, "#1b5b68", 0.9), (1, SHELF, 0)))
    outlines = polyps = warm = ""
    for reach, first, length, breadth in REEF_PATCHES:
        count = max(round(length * reach / 3.6), 4)
        sides: tuple[list[Point], list[Point]] = [], []
        for index in range(count + 1):
            share = index / count
            turn = math.radians(first + length * share)
            swelling = breadth * (0.4 + 0.75 * math.sin(math.pi * share))
            for side, direction in zip(sides, (1, -1)):
                # Deep and shallow points in turn give the edge its lobes.
                out = direction * swelling * source.uniform(1.2, 2) * (1 if index % 2 else 0.35)
                side.append((550 + (280 * reach + out) * math.cos(turn),
                             360 + (158 * reach + out) * math.sin(turn)))
            if 0 < index < count:
                for _polyp in range(1 + index % 2):
                    out = swelling * source.uniform(-0.75, 0.75)
                    around = turn + source.uniform(-0.03, 0.03)
                    polyp = "M" + svg.numbers((550 + (280 * reach + out) * math.cos(around),
                                               360 + (158 * reach + out) * math.sin(around)), 0) + "h.1"
                    if index % 5 == 2:
                        warm += polyp
                    else:
                        polyps += polyp
        outlines += spline_path([*sides[0], *reversed(sides[1])])
    reef = defs.prefix + "reef"
    inside = defs.clip("reef-edge", svg.path(outlines, None, 0, id=reef))
    bar = defs.shape("bar", svg.path(spline_path(
        irregular_outline(seeded_random("bar"), LAGOON_CENTER, 44, 25, 8, 0.2)), None, 0))
    return (svg.circle(0, 0, 1, deep, transform="translate(550 360)scale(300 172)")
            + svg.use(reef, fill=SHELF, stroke=SHELF, stroke_width=20, opacity=0.6)
            + svg.use(reef, "translate(4 5.4)", fill="#0c3a47", opacity=0.55)
            + svg.use(reef, fill="#2b7476")
            + svg.group("".join(svg.use(reef, stroke_width=width) for width in (18, 11, 5)), None,
                        fill="none", stroke="#8fd0b4", opacity=0.75, stroke_opacity=0.4, clip_path=inside)
            + svg.path(polyps, "none", stroke="#6dbba4", stroke_width=3.6)
            + svg.path(warm, "none", stroke="#d99682", stroke_width=5)
            + svg.use(bar, fill=SHALLOWS, stroke=SHALLOWS, stroke_width=22, opacity=0.7)
            + svg.use(bar, stroke="#d8ead2", stroke_width=5, opacity=0.6)
            + svg.use(bar, fill=quiet(REGION.terrain[0], SHADE, 0.08)) + placed(palm, (546, 356), 1.6))


def palm_shape(defs: UnitDefs) -> str:
    """A palm from above: arched fronds in all directions, each half in the light."""
    source = seeded_random("palm-crown")
    fronds = ribs = ""
    for index in range(8):
        degrees = 45 * index + source.uniform(-8, 8)
        length = source.uniform(9, 11.5)
        tip = polar(length, degrees + 9)
        first, second = polar(length * 0.55, degrees - 19), polar(length * 0.55, degrees + 31)
        fronds += f"M0 0Q{svg.numbers((*first, *tip))}Q{svg.numbers((*second, 0, 0))}Z"
        ribs += f"M0 0Q{svg.numbers((*polar(length * 0.55, degrees + 3), *tip))}"
    crown = defs.shape("fronds", svg.path(fronds, None))
    return defs.shape("palm", (
        svg.use(crown, "translate(5 6.8)", fill=SHADOW, opacity=0.42)
        + svg.use(crown, fill="#4f8a4c", stroke="#193a2a", stroke_width=1.3)
        + svg.path(ribs, "none", stroke="#a9cc72", stroke_width=1)
        + svg.circle(0, 0, 1.7, "#a37a4c")))


def boulders(defs: UnitDefs) -> str:
    """Flat sandstone boulders. From above one sees their tops, which only slope at the rim."""
    clay, wine = REGION.terrain[2:]
    paints = [mix(wine, SHADOW, 0.2), mix(clay, SHADOW, 0.25), mix(clay, SHADOW, 0.04), 
              mix(clay, SUN, 0.16), mix(clay, SUN, 0.32), mix(clay, SUN, 0.5)]
    rocks, ink = [], mix(wine, SHADOW, 0.45)
    kinds = ((46, 27, 10), (31, 26, 8), (24, 15, 7), (13, 11, 6))
    for kind, (reach_x, reach_y, corner_count) in enumerate(kinds):
        source, relief = seeded_random("boulder", kind), Relief(paints)
        foot = irregular_outline(source, (0, 0), reach_x, reach_y, corner_count, 0.3)
        top = [tuple(value * share for value in corner)
               for corner in foot for share in (source.uniform(0.74, 0.88),)]
        for index in range(corner_count):
            after = (index + 1) % corner_count
            relief.add((*foot[index], 0), (*foot[after], 0), (*top[after], 5), (*top[index], 5))
        # The faces of the top meet in a low peak.
        peak = reach_x * source.uniform(-0.2, 0.2), -reach_y * 0.15, 5 + 0.3 * reach_y
        cuts = [0, *sorted(source.sample(range(2, corner_count - 1), 2 if kind > 1 else 3)), corner_count]
        for first, last in zip(cuts, cuts[1:]):
            relief.add(peak, *((*top[index % corner_count], 5) for index in range(first, last + 1)))
        cleft = [peak[:2], *(polar(reach_y * share, turn, peak[:2])
                             for share, turn in ((0.4, 70), (0.75, 40)))]
        crack = svg.path(svg.polygon_path(cleft, closed=False), "none", 0, stroke=ink, stroke_width=1.2,
                         opacity=0.7)
        rocks.append(standing_rock(defs, f"boulder{kind}", foot, relief.markup + crack, ink,
                                   13 if kind < 2 else 8))
    return "".join(
        svg.use(rocks[kind], svg.translate(*(round(value) for value in ring_place(degrees, reach))))
        for degrees, reach, kind in (
            (200, 1.2, 1), (232, 1.2, 0), (241, 1.2, 3), (252, 0.83, 2), (288, 1.23, 2), (293, 1.24, 3),
            (341, 1.2, 1), (13, 0.82, 2), (8, 0.8, 3), (70, 0.82, 3), (106, 1.24, 0), (114, 1.24, 3),
            (139, 1.2, 2)))


def tide_pools(defs: UnitDefs, route: Route) -> str:
    """Water that the tide left on the way, always beside its middle."""
    outline = irregular_outline(seeded_random("pool"), (0, 0), 12, 6, 7, 0.3)
    water = defs.shape("pool", svg.path(spline_path(outline), None))
    pool = defs.shape("tide-pool", (
        svg.use(water, stroke="#9fb8a8", stroke_width=2.6, opacity=0.6) + svg.use(water, fill="#2c8186")
        + svg.path("M-6-1q4-3 8-1", "none", stroke="#c6eee2", stroke_width=1.3, opacity=0.8)))
    markup = ""
    for index, (start, end) in enumerate(zip(route.main, route.main[1:])):
        turn = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
        share = 0.4 + 0.07 * (index % 4)
        middle = polar(6 if index % 2 else -7, turn + 90,
                       tuple(round(start[axis] + (end[axis] - start[axis]) * share) for axis in (0, 1)))
        markup += svg.use(pool, svg.translate(*middle) + svg.rotate(round(turn)))
    return markup


def wave_paint(defs: UnitDefs, name: str, color: str, opacity: float, turn: float) -> str:
    """Sine waves in rows, which the wind draws in dry sand and the tide in wet."""
    wave = svg.path("M-2 6Q10 0 22 6T46 6T70 6M-14 17Q-2 11 10 17T34 17T58 17", "none", stroke=color,
                    stroke_width=1.6, opacity=opacity)
    identifier = defs.prefix + name + "-waves"
    defs.shape(name, svg.element("pattern", {
        "id": identifier, "width": 48, "height": 22, "patternUnits": "userSpaceOnUse",
        "patternTransform": svg.rotate(turn)}, wave))
    return f"url(#{identifier})"


def outrigger() -> str:
    """A small boat with one outrigger and the trace it draws in the lagoon."""
    hull = "M-17 0C-9-3.8 8-3.8 17 0 8 3.8-9 3.8-17 0z"
    return svg.group(
        svg.path("M-20 0Q-42-2-66-10M-20 1Q-40 5-62 3", "none", stroke="#d0efe4", stroke_width=1.4,
                 opacity=0.35)
        + svg.path(hull + "M-10 9H11", SHADOW, stroke=SHADOW, stroke_width=2, opacity=0.4,
                   transform="translate(5 1)")
        + svg.path("M-5 0V10M5 0V10", "none", stroke="#8d7048", stroke_width=1.5)
        + svg.path("M-10 10H11", "none", stroke="#d0ab6c", stroke_width=2.6)
        + svg.path(hull, "#b98a52", stroke="#1a1510", stroke_width=1.3)
        + svg.path("M-11 0C-6-2 6-2 11 0 6 2-6 2-11 0z", "#3c2c1c"),
        "translate(610 432)rotate(-14)scale(1.5)")


def tidal_way(defs: UnitDefs, route: Route) -> str:
    """Wet sand that the tide has just left: dark, with fine ripples and puddles, and foam at its edge."""
    source = seeded_random("map1")
    ways = route.ways(source, 5)
    wet = mix(REGION.path, "#553820", 0.65)
    track = defs.shape("track", svg.path(
        "".join(svg.smooth_path(line, closed=False) for line in ways), "none", 0))
    edge = defs.prefix + "way"
    waves = wave_paint(defs, "tide", "#d8c39a", 0.1, 8)
    ground = defs.clip("way-floor", svg.path(route.area(source, ways, spacing=30), None, 0, id=edge))
    return (
        svg.use(edge, fill="none", stroke="#7d5f3c", stroke_width=17, opacity=0.5)
        + svg.use(edge, "translate(1.4 1)", fill="#f6efd9", stroke="#f6efd9", stroke_width=2.6)
        + svg.use(edge, "translate(-1.6 .6)", fill="#f6efd9", stroke="#f6efd9", stroke_width=1.6)
        + svg.use(edge, fill=wet)
        + svg.group(svg.use(track, stroke="#a08c6c", stroke_width=15, opacity=0.09)
                    + svg.rect(0, 0, 1100, 700, waves) + tide_pools(defs, route)
                    + svg.use(edge, "translate(-1 -1.4)", fill="none", stroke="#1d1a17", stroke_width=9,
                              opacity=0.35), None, clip_path=ground)
        + svg.use(edge, "translate(1.5 3)", fill="none", stroke="#f6efd9", stroke_width=1.4, opacity=0.5,
                  stroke_dasharray="60 30 24 90 110 50")
        + svg.use(edge, fill="none", stroke="#f6efd9", stroke_width=5, opacity=0.8,
                  stroke_dasharray="0 71 0 6 0 118 0 7 0 5 0 83"))


def sunscorch_coast() -> str:
    defs, route = UnitDefs("polymath", "map1"), Route(1)
    inside, patches = shore_distance(route), wavy_noise(seeded_random("clay"), 230)
    shelf = defs.shape("shelf", svg.path(area_above(inside, -46, 84, 9), None, 0))
    beach = defs.prefix + "beach"
    dry_land = defs.clip("land", svg.path(area_above(inside, 0, 32, 9), None, 0, id=beach))
    clay, inner_clay = (
        defs.shape(name, svg.path(area_above(
            lambda *place: min(inside(*place) - 17, 34 * patches(*place) + 4), level, 36, 9), None, 0))
        for name, level in (("clay", 0), ("inner-clay", 11)))
    palm = palm_shape(defs)
    sizes = {size: defs.shape(f"palm{index}", placed(palm, (0, 0), size))
             for index, size in enumerate((1.2, 1.4, 1.6))}
    palms = "".join(
        svg.use(sizes[size], svg.translate(*(round(value) for value in ring_place(degrees, reach))))
        for degrees, reach, size in (
            (208, 0.8, 1.6), (212, 0.77, 1.2), (216, 0.8, 1.4), (270, 1.25, 1.6), (274, 1.26, 1.2),
            (302, 0.81, 1.6), (307, 0.83, 1.2), (326, 1.2, 1.6), (330, 1.23, 1.2), (28, 1.21, 1.6),
            (33, 1.2, 1.2), (76, 1.24, 1.6), (80, 1.26, 1.2), (120, 0.8, 1.6),
            (125, 0.82, 1.2), (161, 0.8, 1.4)))
    content = (
        svg.rect(0, 0, 1100, 700, DEEP_SEA)
        + soft_spots(defs, "swelling", OPEN_SEA, 1, ((300, 80, 380, 150, -8), (820, 620, 360, 170, -8)))
        + swell(defs)
        + svg.use(shelf, fill=OPEN_SEA, stroke=OPEN_SEA, stroke_width=44, opacity=0.6)
        + svg.use(shelf, fill=SHELF) + lagoon(defs, palm)
        + svg.use(beach, stroke=SHALLOWS, stroke_width=36, opacity=0.85)
        + svg.use(beach, stroke="#e2f2dc", stroke_width=6, opacity=0.6)
        + svg.use(beach, fill="#c39a5c")
        + svg.use(beach, fill=wave_paint(defs, "wind", "#ffe9bd", 0.24, -16))
        + svg.group(svg.use(beach, fill="none", stroke=SUN, stroke_width=18.4, opacity=0.6)
                    + svg.use(beach, fill="none", stroke=quiet(REGION.terrain[1], SHADE, 0.14),
                              stroke_width=15),
                    None, clip_path=dry_land)
        + svg.use(clay, "translate(9 12)", fill=SHADOW, opacity=0.22)
        + svg.use(clay, "translate(3.6 4.8)", fill="#6b3428")
        + svg.use(clay, "translate(-1.6 -2)", fill="#f2b78f")
        + svg.use(clay, fill="#ae634a") + svg.use(inner_clay, fill="#b96d51")
        + tidal_way(defs, route) + boulders(defs) + palms + outrigger()
        + light_and_shade(defs, SUN, "#040b10", 0.1, 0.3))
    return map_image(content, defs.markup)
