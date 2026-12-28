"""The base of the Yule Vale: a gingerbread house in a snowy yard, all of it on one large biscuit."""

from __future__ import annotations

import math
from collections.abc import Sequence
from random import Random

from .. import svg
from ..color import Ramp, lighten, mix
from ..images import base_image
from ..outline import inset_outline, polar, seeded_random, star_points
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .bases_parts import (BASE_CENTER, INK, WORLD, dots, dripping_outline,
                          ground_shadow, inner_shadow, placed, ring_segment, sentry_pads, window_light)

GINGER, ICING, CHOCOLATE, GOLD = palette.GINGERBREAD, palette.ICING, palette.CHOCOLATE, palette.GOLD
VALLEY = palette.REGIONS[0]
SNOW = Ramp("#c3cfdd", "#e6ebee", VALLEY.rim)
SNOW_SHADOW = mix(VALLEY.cliff, "#3a4a78", 0.35)
WALK = mix(GINGER.light, SNOW.mid, 0.45)
SEAM = mix(GINGER.shadow, CHOCOLATE.mid, 0.6)

# The main roof has its ridge along X, the wing its ridge along Y.
MAIN_RIDGE, WING_RIDGE = 45.6, 46.0
WING_TOP = 51.0
ROOF = ((30.5, 30.5), (77.5, 30.5), (77.5, 62), (57.5, 62), (57.5, 77.8), (34.5, 77.8), (34.5, 62), (30.5, 62))


def yule_vale_base() -> str:
    defs = UnitDefs(WORLD, "base0")
    yard = biscuit_board(defs) + snowy_yard(defs) + house_light(defs) + pads(defs)
    around_house = sled(defs, (26.4, 71.8), 16) + christmas_tree(defs, (67.6, 71.6)) + presents(defs)
    return base_image(yard + gingerbread_house(defs) + around_house, defs.markup)


# Yard

def scalloped_square(half: float, corner: float, scallop_count: int) -> str:
    """A square with round corners and one even row of bulges all around, like a butter biscuit."""
    straight, arc = 2 * (half - corner), math.pi / 2 * corner
    perimeter = 4 * (straight + arc)
    points = []
    for index in range(scallop_count):
        side, rest = divmod(perimeter * (index + 0.5) / scallop_count, straight + arc)
        place = (-half + corner + rest, -half)
        if rest > straight:
            turn = math.degrees((rest - straight) / corner)
            place = polar(corner, turn - 90, (half - corner, -half + corner))
        points.append(polar(math.hypot(*place), math.degrees(math.atan2(place[1], place[0])) + 90 * side))
    radius = svg.number(perimeter / scallop_count / 2 * 1.12)
    return f"M{svg.numbers(points[-1])}" + "".join(
        f"A{radius} {radius} 0 0 1 {svg.numbers(point)}" for point in points) + "Z"


def biscuit_board(defs: UnitDefs) -> str:
    board = defs.shape("board", svg.path(scalloped_square(47, 12.5, 28), None, 1))
    crust = defs.linear("crust", (-48, -48), (48, 48), ((0, GINGER.light), (0.4, GINGER.mid), (1, GINGER.shadow)))
    return svg.group(ground_shadow(board, 3.8, "#000", 0.5)
                     + svg.use(board, fill=GINGER.light, **ink_line(INK, 0.9))
                     + svg.use(board, svg.scale(0.988), fill=crust), svg.translate(*BASE_CENTER))


def around_pads(random_source: Random, reach: float, spread: float) -> str:
    """A closed soft line around the yard, `reach` outside the middles of the corner pads."""
    points = []
    for center_x, center_y, first in ((90, 18, -90), (90, 90, 0), (18, 90, 90), (18, 18, 180)):
        along_x, along_y = polar(1, first + 180)
        for turn in (0, 45, 90):
            distance = reach + random_source.uniform(-spread, spread) / 2
            points.append(polar(distance, first + turn, (center_x, center_y)))
        for step in (17, 36, 55):
            edge = polar(reach + random_source.uniform(-spread, spread), first + 90, (center_x, center_y))
            points.append((edge[0] + along_x * step, edge[1] + along_y * step))
    return svg.smooth_path(points)


def snowy_yard(defs: UnitDefs) -> str:
    """Thick icing for snow. The round of the sentries is swept down to the biscuit."""
    random_source = seeded_random(WORLD, "base0", "snow")
    snow = defs.shape("snow", svg.path(around_pads(random_source, 10.8, 0.8), None, 1))
    light = defs.linear("snow-light", (10, 10), (98, 98),
                        ((0, SNOW.light), (0.6, SNOW.mid), (1, mix(SNOW.mid, SNOW.shadow, 0.6))))
    ground = (svg.use(snow, "translate(.8 1)", fill=SEAM, stroke=SEAM, opacity=0.5)
              + svg.use(snow, fill=SNOW.shadow, stroke=mix(SNOW.shadow, SNOW_SHADOW, 0.35), stroke_width=1)
              + svg.use(snow, "translate(-.35 -.45)", fill=light))
    walk = defs.shape("walk", svg.path(around_pads(random_source, 0, 2), None, 1))
    layers = ((mix(SNOW.shadow, SNOW_SHADOW, 0.4), 8.2, "translate(-.2 -.3)", None),
              (WALK, 7.5, "translate(.2 .3)", None),
              (mix(WALK, GINGER.mid, 0.4), 2.2, "translate(-1.4 1.6)", "1 4.6"),
              (mix(WALK, GINGER.mid, 0.4), 2.2, "translate(1.8 -1.4)", "0 3 1 4.2"))
    swept = "".join(svg.use(walk, shift, stroke=paint, stroke_width=width, stroke_dasharray=dashes)
                    for paint, width, shift, dashes in layers)
    return ground + svg.group(swept, None, fill="none")


def pads(defs: UnitDefs) -> str:
    """Iced biscuits with a baked rim and a piped snowflake."""
    pale = mix(ICING.mid, GINGER.light, 0.62)
    arm = "M0 0V-5.4M-1.6-4.6L0-3 1.6-4.6"
    flake = defs.shape("flake", svg.path(arm, None) + svg.path(arm, None, transform="rotate(60)")
                       + svg.path(arm, None, transform="rotate(120)"))
    piped = svg.circle(0, 0, 7.3, None) + svg.use(flake) + svg.use(flake, "rotate(180)")
    return sentry_pads(defs, Ramp(mix(GINGER.shadow, CHOCOLATE.mid, 0.3), GINGER.shadow, GINGER.mid),
                       (mix(pale, ICING.mid, 0.4), pale), SNOW_SHADOW,
                       svg.group(piped, None, fill="none", stroke=ICING.light, stroke_width=0.9, opacity=0.6))


# House

def house_light(defs: UnitDefs) -> str:
    outline = icing_outline(defs)
    patch = window_light(defs)
    windows = ((43, 31, 180), (66, 31, 180), (31, 38, 90), (77, 38, -90), (41, 78, 0))
    return ground_shadow(outline, 7.5, SNOW_SHADOW, 0.6) + "".join(
        svg.use(patch, svg.translate(left, top) + svg.rotate(degrees)) for left, top, degrees in windows)


def icing_outline(defs: UnitDefs) -> str:
    drops = dripping_outline(ROOF, 5.9, (0.7, 1.6), seeded_random(WORLD, "base0", "icing"))
    return defs.shape("icing", svg.path(drops, None, 1))


def shingle_rows(defs: UnitDefs, is_lit: bool) -> str:
    """The id of five rows of round biscuit tiles. The slope falls toward +Y and has its eave at y = 0."""
    tile, tile_count = 5.4, 11
    arcs = "".join(f"a2.7 2.3 0 0 0 {tile} 0" for _tile in range(tile_count))
    left = svg.number(-tile * tile_count / 2)
    scales = defs.shape("scales", svg.path(f"M{left} -6v5{arcs}v-5Z", None))
    course = defs.shape("course", svg.use(scales, "translate(.25 .95)", fill=SEAM) + svg.use(scales))
    lip = defs.shape("lip", svg.path(f"M{left} -1.5{arcs}", "none", stroke=lighten(GINGER.light, 0.25),
                                     stroke_width=0.55))
    near, far, shares = ((GINGER.mid, GINGER.light, (0.65, 0.95, 0.6, 1, 0.8)) if is_lit
                         else (mix(GINGER.shadow, CHOCOLATE.light, 0.3), GINGER.mid, (0.15, 0.35, 0.1, 0.4, 0.3)))
    rows = ""
    for index, share in enumerate(shares):
        place = svg.translate(tile / 2 * (index % 2), -0.4 - index * 3.9)
        rows += svg.use(course, place, fill=mix(near, far, share)) + (svg.use(lip, place) if is_lit else "")
    return defs.shape("lit-rows" if is_lit else "shaded-rows", rows)


def slope(defs: UnitDefs, name: str, corners: Sequence[Point], eave: Point, downhill: float) -> str:
    """The tiles inside `corners`. `eave` is a point on the lower edge."""
    clip = defs.clip(name, svg.polygon(corners, None))
    rows = shingle_rows(defs, is_lit=name in ("north", "west"))
    return svg.group(svg.use(rows, svg.translate(*eave) + svg.rotate(downhill - 90)), None, clip_path=clip)


def gingerbread_house(defs: UnitDefs) -> str:
    icing_edge = icing_outline(defs)
    glaze = defs.linear("glaze", (30, 30), (80, 80), (
        (0, "#fff"), (0.4, ICING.mid), (1, mix(ICING.shadow, CHOCOLATE.light, 0.12))))
    border = (svg.use(icing_edge, fill=ICING.shadow, **ink_line(INK, 1))
              + svg.use(icing_edge, "translate(-.35 -.4)", fill=glaze))
    inner = inset_outline(ROOF, 1.1)
    clip = defs.clip("tiles", svg.polygon(inner, None))
    west, east, south = 30, 78, 80
    valley = [(WING_RIDGE - 12, WING_TOP + 12), (WING_RIDGE, WING_TOP), (WING_RIDGE + 12, WING_TOP + 12)]
    ridge_ends = [(west, MAIN_RIDGE), (east, MAIN_RIDGE)]
    slopes = (slope(defs, "north", [(west, 28), (east, 28), *reversed(ridge_ends)], (54, 32), -90)
              + slope(defs, "south", [*ridge_ends, (east, 63), *reversed(valley), (west, 63)], (54, 61), 90)
              + slope(defs, "west", [valley[1], valley[0], (34, south), (WING_RIDGE, south)], (35.6, 66), 180)
              + slope(defs, "east", [valley[1], valley[2], (58, south), (WING_RIDGE, south)], (56.4, 66), 0))
    gutter = svg.polyline(valley, SEAM, 1)
    roof = svg.group(slopes + gutter, None, clip_path=clip) + inner_shadow(inner, 1.2, clip)
    return (border + roof + candy_ridge(defs) + candy_chimney(defs, (67.2, 36.6))
            + gold_star(defs, (WING_RIDGE, MAIN_RIDGE), 7.2))


def candy_ridge(defs: UnitDefs) -> str:
    """Pearls of icing with a large candy after every third, counted from the star on each of the three ridges."""
    pearls, candies = [], {palette.PEPPERMINT.mid: [], palette.FIR.mid: []}
    for degrees, reach in ((180, 14), (0, 30), (90, 30)):
        for distance, paint in ((8.2, None), (12, palette.PEPPERMINT.mid), (15.8, None), (18.4, None), (21, None),
                                (24.8, palette.FIR.mid), (28.6, None)):
            if distance < reach:
                (candies[paint] if paint else pearls).append(polar(distance, degrees, (WING_RIDGE, MAIN_RIDGE)))
    ridge = defs.shape("ridge", svg.path(dots(pearls), None))
    base = svg.path(f"M33 {MAIN_RIDGE}H75.4M{WING_RIDGE} 53V74.6", None, stroke=INK, stroke_width=2.4,
                    transform="translate(.7 1)", opacity=0.45)
    beads = "".join(svg.use(ridge, shift, stroke=paint, stroke_width=width) for paint, width, shift in (
        (INK, 4, None), (mix(ICING.shadow, CHOCOLATE.light, 0.3), 2.9, None),
        (ICING.light, 2, "translate(-.25 -.35)")))
    drop = defs.shape("drop", svg.circle(0, 0, 2.3, None, **ink_line(INK, 0.7))
                      + svg.circle(-0.7, -0.8, 0.65, "#fff", opacity=0.75))
    return base + beads + "".join(svg.group(placed(drop, places), None, fill=paint)
                                  for paint, places in candies.items())


def candy_chimney(defs: UnitDefs, center: Point) -> str:
    """From straight above: a ring of red and white sugar around the dark flue."""
    red = palette.PEPPERMINT
    shaft = defs.shape("chimney", svg.circle(*center, 5.4, None))
    stripes = "".join(ring_segment(center, 2.9, 5.4, 60 * index, 60 * index + 30, 24) for index in range(6))
    return (ground_shadow(shaft, 2.2, INK, 0.5) + svg.use(shaft, fill=ICING.light, **ink_line(INK, 0.8))
            + svg.path(stripes, red.mid, 1)
            + svg.path(ring_segment(center, 2.9, 5.4, -40, 140), CHOCOLATE.mid, opacity=0.28)
            + svg.circle(*center, 2.9, CHOCOLATE.shadow, stroke=INK, stroke_width=0.6)
            + svg.path(ring_segment(center, 1.9, 2.6, 0, 100), CHOCOLATE.light))


def gold_star(defs: UnitDefs, center: Point, radius: float) -> str:
    """A thick star that lies over the ridge. Every point has a side in the light and one in the shade."""
    points = star_points(center, radius, radius * 0.47, 5, -90)
    outline = defs.shape("star", svg.polygon(points, None))
    tones = (GOLD.light, mix(GOLD.mid, GOLD.light, 0.45), GOLD.mid, mix(GOLD.mid, GOLD.shadow, 0.65))
    facets = {tone: "" for tone in tones}
    for index, point in enumerate(points):
        following = points[(index + 1) % len(points)]
        middle = math.degrees(math.atan2(point[1] + following[1] - 2 * center[1],
                                         point[0] + following[0] - 2 * center[0]))
        side = 72 if index % 2 == 0 else -72
        shade = (1 + math.cos(math.radians(middle + side - 53))) / 2
        facets[tones[min(3, int(shade * 4))]] += svg.polygon_path([center, point, following])
    return (ground_shadow(outline, 1.8, INK, 0.7) + svg.use(outline, fill=GOLD.mid, **ink_line(INK, 1))
            + "".join(svg.path(path_data, tone, 1) for tone, path_data in facets.items() if path_data))


# In the yard

def christmas_tree(defs: UnitDefs, center: Point) -> str:
    """Three tiers of pointed boughs with snow on the outer tips, glass balls and a star."""
    fir = palette.FIR
    random_source = seeded_random(WORLD, "base0", "tree")
    deep = mix(fir.shadow, INK, 0.5)
    tiers = frost = ""
    for level, (radius, tip_count, turn, paint) in enumerate((
            (9.2, 10, 4, mix(fir.shadow, INK, 0.12)), (6.9, 8, 22, mix(fir.shadow, fir.mid, 0.75)),
            (4.6, 6, 0, mix(fir.mid, fir.light, 0.35)))):
        points = []
        for index in range(tip_count):
            degrees = turn + 360 * index / tip_count
            reach = radius * random_source.uniform(0.94, 1.02)
            points += [polar(reach, degrees), polar(radius * 0.66, degrees + 180 / tip_count)]
            if level < 2:
                outer, inner = (svg.numbers(polar(reach - depth, degrees), 1) for depth in (0.7, 1.5))
                frost += f"M{outer}L{inner}"
        shape = defs.shape(f"tier{level}", svg.polygon(points, None, 1))
        if level == 0:
            tiers += ground_shadow(shape, 5.5, SNOW_SHADOW, 0.6) + svg.use(shape, fill=paint, **ink_line(INK, 0.8))
        else:
            tiers += svg.use(shape, "translate(.7 .9)", fill=deep) + svg.use(shape, fill=paint)
    snow = svg.path(frost, None, 1, stroke=SNOW.light, stroke_width=0.9)
    places = [polar(5.7, 72 * index + 40) for index in range(5)]
    balls = "".join(svg.path(dots(chosen), None, stroke=paint, stroke_width=width) for chosen, paint, width in (
        (places, INK, 3.2), (places[::2], palette.PEPPERMINT.mid, 2.1), (places[1::2], GOLD.mid, 2.1)))
    star = svg.polygon(star_points((0, 0), 3, 1.4, 5, -90), GOLD.light, **ink_line(INK, 0.7))
    return svg.group(tiers + snow + balls + star, svg.translate(*center))


def presents(defs: UnitDefs) -> str:
    """Two wrapped boxes in the snow, each with its ribbon and bow."""
    loops = defs.shape("loops", svg.path("M0 0C-2.4-1.8-2.4 1.8 0 0S2.4 1.8 0 0Z", None, stroke=INK,
                                         stroke_width=0.35))
    present = defs.shape("present", svg.path("M-3-3H3V3H-3Z", SNOW_SHADOW, opacity=0.6, transform="translate(1 1.3)")
                         + svg.path("M-3-3H3V3H-3Z", None, **ink_line(INK, 0.65))
                         + svg.path("M-3 3V-3H3L2.2-2.2H-2.2V2.2Z", "#fff", opacity=0.35)
                         + svg.path("M0-3V3M-3 0H3", None, stroke=ICING.light, stroke_width=1.1)
                         + svg.use(loops, "rotate(45)", fill=ICING.light)
                         + svg.use(loops, "rotate(-45)", fill=ICING.light))
    return (svg.use(present, "translate(80.8 70.4) rotate(12)", fill=palette.PEPPERMINT.mid)
            + svg.use(present, "translate(77.4 79.2) rotate(-16) scale(.8)", fill=palette.MINT_ICE.shadow))


def sled(defs: UnitDefs, center: Point, degrees: float) -> str:
    """Three slats across two long runners that curl up and meet in front."""
    wood, red = palette.WOOD, palette.PEPPERMINT
    runners = defs.shape("runners", svg.path(
        "M-3.4 7V-3.6C-3.4-8.4 3.4-8.4 3.4-3.6V7M-3.4-1.4H3.4M-3.4 4.6H3.4", "none"))
    slats = defs.shape("slats", svg.path("M-1.9-3V6.4M0-3.6V6.4M1.9-3V6.4", None))
    return svg.group(
        svg.use(runners, "translate(.9 1.2)", stroke=SNOW_SHADOW, stroke_width=1.6, opacity=0.6)
        + svg.use(runners, stroke=INK, stroke_width=2.4) + svg.use(runners, stroke=red.mid, stroke_width=1.2)
        + svg.use(slats, stroke=INK, stroke_width=2.4) + svg.use(slats, stroke=wood.light, stroke_width=1.3),
        svg.translate(*center) + svg.rotate(degrees))
