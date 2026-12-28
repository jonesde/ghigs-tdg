"""The map of the Sunspice Coast at dusk. The road follows the beach past a spice town that is
decked out for Christmas, and climbs the headland between olive groves to the lighthouse."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, mix
from ..images import map_image
from ..outline import polar, regular_polygon, seeded_random, star_points
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from . import palette
from .ground_textures import Field, leaf_blade, periodic_noise
from .region_maps_parts import (LAMP, WORLD, HousePaint, Land, RoadPaint, clipped_outline,
                                facing_tone, light_string, night_air, on_land, peppermint_swirl,
                                planted, rectangle, road_network, soft_spot, spot, swept_outline,
                                terrace, turned, window_glow)

WIDTH, HEIGHT = 1100, 700
SAND = Ramp("#8a6946", "#a27d50", "#b99362")
EARTH, ROCK, CRAG = "#844b2f", "#713c2c", "#8e503a"
MEADOWS = ("#5a6337", "#66703f", "#727b48")
SHADOW, INK = "#2a1518", "#24130f"
SHORE_ROAD = RoadPaint("#d3b27e", SHADOW, "#2c1c16", "#463026", "#614735")
PLASTER = Ramp("#a07850", "#cda878", "#ecd2a2")
TERRACOTTA = Ramp("#7e3a28", "#b45a3a", "#d98455")
ICING = "#f3e4c8"
RED, GREEN, GOLD = "#b8413a", "#3f7a52", palette.GOLD
LEAF = Ramp("#24371f", "#465c2f", "#7c8c4b")
SAFFRON, PAPRIKA, LAVENDER = "#cb8f35", "#ab472f", "#836fa3"
SHALLOW, FOAM = "#3f8f8c", "#e6ead0"

# The shore from the west along the beach, around the headland to the north.
COAST = [(-50, 662), (90, 678), (190, 660), (290, 662), (380, 680), (470, 650), (560, 646),
         (660, 674), (760, 640), (840, 634), (930, 664), (1000, 636), (1040, 560), (1066, 470),
         (1040, 385), (1062, 300), (1092, 220), (1078, 120), (1066, 40), (1020, -10), (980, -50)]
MESA_FOOT = [(-70, -70), (262, -70), (270, 6), (240, 50), (208, 46), (198, 34), (192, 56),
             (180, 100), (130, 126), (104, 110), (96, 92), (88, 118), (64, 156), (8, 170),
             (-70, 160)]
MESA_TOP = [(-70, -70), (150, -70), (166, -20), (150, 22), (112, 28), (92, 16), (84, 44), (30, 66),
            (-70, 58)]
LIGHTHOUSE = (1012, 66)
PLAZA = (436, 440)
WINDMILL = (560, 176)


def sunspice_coast_map() -> str:
    defs = UnitDefs(WORLD, "map1")
    nodes = region_node_positions(WORLDS[WORLD], 1)
    places = list(nodes.values())
    road = [(-30, 600), *(nodes["level", level] for level in range(1, 13)), (962, 112), (998, 78)]
    spurs = [[nodes["level", level], nodes["progressive", level]] for level in (1, 5, 9, 12)]
    town_lane = [nodes["level", 4], (500, 536), PLAZA, (330, 466), nodes["progressive", 1]]
    lines = [(road, 27), *((line, 18) for line in (*spurs, town_lane))]
    inside, clip = clipped_outline(defs, "land", svg.smooth_path(COAST, False) + "L-60-60L-60 662Z")
    content = (sea(defs, inside) + land(defs, places, inside, clip) + footpaths(defs)
               + fields(defs) + olive_groves(defs)
               + spot(soft_spot(defs, "warm", "#ffb850", 0.5), PLAZA, 230, 150)
               + road_network(defs, seeded_random(WORLD, "map1", "road"), lines, places, SHORE_ROAD)
               + harbor(defs) + windmill(defs) + town(defs) + palms(defs) + lighthouse(defs)
               + night_air(defs, WIDTH, HEIGHT))
    return map_image(content, defs.markup)


# Sea and land

def sea(defs: UnitDefs, shore: str) -> str:
    """Deep water that gets lighter over the sand, with two lines of foam along the beach. `shore`
    is the outline of the land, which later covers the inner half of these lines."""
    water = defs.linear("water", (900, 600), (1000, 720), ((0, "#2b6a74"), (1, "#183f50")))
    return (svg.rect(0, 0, WIDTH, HEIGHT, water)
            + svg.use(shore, stroke=SHALLOW, stroke_width=70, opacity=0.35)
            + svg.use(shore, stroke=FOAM, stroke_width=20, opacity=0.3)
            + svg.use(shore, stroke=FOAM, stroke_width=11, opacity=0.6,
                      stroke_dasharray="46 9 70 14 22 8"))


def slope_height(nodes: list[Point]) -> Field:
    """0 on the beach and higher inland, a little more to the west. Every level marker lies on low
    ground."""
    source = seeded_random(WORLD, "map1", "height")
    swell = periodic_noise(source, 1200, 1.6, 4)

    def height(left: float, top: float) -> float:
        inland = max(0.0, (560 - top) / 330) * 0.62 - left / 9000
        clearing = max(math.exp(-(math.dist((left, top), node) / 70) ** 2) for node in nodes)
        return inland + 0.09 * swell(left, top) - 0.25 * clearing

    return height


def cliff(defs: UnitDefs, name: str, outline: list[Point], fill: str, rim: str,
          drop: float) -> str:
    """One bed of the red rock: its top with a light edge, and bands of strata on the drop below."""
    shape = defs.shape(name, svg.path(svg.smooth_path(outline, tension=0.7), None, 0))
    return ("".join(svg.use(shape, svg.translate(*(part * share * drop
                                                   for part in SHADOW_DIRECTION)), fill=color)
                    for share, color in ((1, "#3c1a18"), (0.7, "#7a3f2b"), (0.45, "#54271e")))
            + svg.use(shape, fill=fill, stroke=rim, stroke_width=1.6))


def mesa(defs: UnitDefs) -> str:
    """A red table mountain with gullies in its edge, on red ground that fades into the grass."""
    return (spot(soft_spot(defs, "scree", "#8a4a30", 0.85), (90, 50), 260, 190, 24)
            + cliff(defs, "rock", MESA_FOOT, ROCK, "#b06a4a", 17)
            + cliff(defs, "crag", MESA_TOP, CRAG, "#d08a62", 15))


def land(defs: UnitDefs, nodes: list[Point], inside: str, clip: str) -> str:
    ground = Land(WIDTH, HEIGHT, slope_height(nodes))
    crest = defs.shape("dune", svg.path("M724 536Q780 496 850 494T948 470Q890 502 846 506T724 536Z"
                                        "M536 540Q580 516 616 514T668 504Q630 526 600 526T536 540Z",
                                        None, 0))
    dunes = (svg.use(crest, "translate(3 8)", fill="#5e4026", opacity=0.22)
             + svg.use(crest, fill="#e0bf88", opacity=0.6))
    base = defs.linear("sand", (300, 260), (520, 700), ((0, SAND.shadow), (0.45, SAND.mid),
                                                        (1, SAND.light)))
    steps = on_land(terrace(defs, "earth", ground.above(0.16), EARTH, "#d08a54", SHADOW, 5)
                    + "".join(terrace(defs, f"t{index}", ground.above(level, 16), color, "#b3b56c",
                                      "#2f3420", 6)
                              for index, (level, color) in enumerate(
                                  zip((0.4, 0.57, 0.79), MEADOWS))))
    return (svg.use(inside, stroke="#5c4030", stroke_width=7) + svg.use(inside, fill=base)
            + svg.group(steps + mesa(defs) + dunes, None, clip_path=clip))


def footpaths(defs: UnitDefs) -> str:
    """A path that winds from the town up to the mill and on to the fields and the headland."""
    way = defs.shape("way", svg.path(
        "M436 400Q430 330 490 310T560 230 552 190M556 238Q460 262 384 232M560 160Q550 100 516 86"
        "M136 384Q220 392 330 466M566 214Q680 180 760 96T900 40L980 60", "none", 0))
    return (svg.use(way, stroke="#4a3a20", stroke_width=9, opacity=0.45)
            + svg.use(way, "translate(.8 1)", stroke="#a98a56", stroke_width=5.4, opacity=0.8))


# Growing things

def fields(defs: UnitDefs) -> str:
    """Saffron, paprika and lavender in soft furrows that bend with the slope."""
    source = seeded_random(WORLD, "map1", "furrows")
    furrows = "".join(svg.smooth_path([
        (source.uniform(1, 6), row), (52, row - 13), (108, row - 13),
        (source.uniform(160, 165), row + 5)], False) for row in range(1, 78, 9))
    outline = [(0, -6), (52, -19), (110, -18), (166, -2), (172, 40), (164, 82), (108, 69), (52, 67),
               (4, 80), (-4, 38)]
    furrow = defs.shape("furrow", svg.path(furrows, "none", 0))
    field = defs.shape("field", (
        svg.path(svg.smooth_path(outline, tension=0.8), None, 0, stroke="#3f3a22", stroke_width=5,
                 stroke_opacity=0.6)
        + svg.use(furrow, stroke="#3a1f1e", stroke_width=3.6, opacity=0.4)
        + svg.use(furrow, "translate(0-3.6)", stroke="#ffe3b0", stroke_width=2.6, opacity=0.24)))
    return "".join(svg.use(field, svg.translate(*place) + svg.rotate(degrees)
                           + svg.scale(*size), fill=color)
                   for color, place, degrees, size in (
                       (LAVENDER, (34, 308), -8, (0.95, 1)), (SAFFRON, (372, 160), -7, (-1, 0.88)),
                       (PAPRIKA, (350, 46), -5, (1.05, 0.9))))


def olive_groves(defs: UnitDefs) -> str:
    """Loose rows of olive trees that stand along the terraces."""
    source = seeded_random(WORLD, "map1", "olive")
    lobes = [polar(source.uniform(6, 7.4), 360 / 7 * index + source.uniform(-9, 9))
             for index in range(7)]
    crown = defs.shape("crown", svg.path("".join(
        f"M{svg.numbers(lobe)}h.1" for lobe in [(0, 0), *lobes]), None, 1))
    tree = defs.shape("olive", "".join(
        svg.use(crown, turn, stroke=color, stroke_width=9, opacity=opacity)
        for turn, color, opacity in (("translate(5 6.6)", SHADOW, 0.45), (None, LEAF.shadow, None),
                                     ("translate(-1-1.4)scale(.8)", LEAF.mid, None),
                                     ("translate(-2.6-3.4)scale(.42)", LEAF.light, 0.75))))
    large = ((640, 330), (712, 322), (686, 250), (756, 216), (744, 160), (612, 92), (404, 158),
             (980, 366))
    small = ((676, 338), (742, 302), (650, 246), (780, 140), (642, 74), (182, 256), (860, 330),
             (1008, 392))
    return planted(source, [tree], [*((place, 13) for place in large),
                                    *((place, 10) for place in small)], (1, 1.3))


def palms(defs: UnitDefs) -> str:
    """Date palms along the beach and in the town. The large one on the plaza carries a star."""
    source = seeded_random(WORLD, "map1", "palm")
    fronds = "".join(leaf_blade((0, 0), source.uniform(8.6, 10.6), 40 * index
                                + source.uniform(-9, 9), 3.2, 24) for index in range(9))
    frond = defs.shape("fronds", svg.path(fronds, None, 1))
    palm = defs.shape("palm", svg.use(frond, "translate(4 5.4)", fill=SHADOW, opacity=0.5)
                      + svg.use(frond, fill=mix(LEAF.shadow, LEAF.mid, 0.6))
                      + svg.use(frond, "scale(.8)rotate(-5)", fill=LEAF.light, opacity=0.6))
    places = ((38, 648, 1.7), (160, 642, 1.7), (306, 638, 1.5), (596, 632, 1.7), (866, 616, 1.5),
              (994, 604, 1.7))
    lantern = svg.use(star_lantern(defs), "scale(1.5)")
    return ("".join(svg.use(palm, svg.translate(left, top) + svg.scale(size))
                    for left, top, size in places)
            + svg.group(svg.use(palm, "scale(2.2)") + lantern, svg.translate(*PLAZA)))


# Harbor

def harbor(defs: UnitDefs) -> str:
    """A pier with rowing boats and bulbs along its posts."""
    boat = defs.shape("boat", svg.path("M-12 0Q-4-5.5 5-4.4T13 0Q12 3.2 5 4.4T-12 0Z", "#a65a3a",
                                       stroke=INK, stroke_width=1.4)
                      + svg.path("M-8 0Q-2-3 5-2.6T10 0Q9 2 5 2.6T-8 0Z", "#4a2c20")
                      + svg.path("M0-3v6", None, stroke="#c4935f", stroke_width=2))
    pier = (svg.path("M4 5V56", None, stroke=SHADOW, stroke_width=13, opacity=0.5)
            + svg.rect(-6.5, 0, 13, 58, "#9a7248", 1, stroke=INK, stroke_width=1.2)
            + svg.path("M0 3V58", None, stroke="#5a3d28", stroke_width=12, stroke_linecap="butt",
                       stroke_dasharray="1 4")
            + svg.path("M-6.5 6V58M6.5 6V58", None, stroke=ICING, stroke_width=3.4,
                       stroke_dasharray="0 12"))
    return (svg.group(pier, "translate(464 644)rotate(4)")
            + svg.use(boat, "translate(444 676)rotate(80)")
            + svg.use(boat, "translate(484 682)rotate(98)"))


# Buildings

def star_lantern(defs: UnitDefs) -> str:
    """The id of a paper star with a light in it."""
    return defs.shape("star", spot(defs.prefix + "warm", (0, 0), 20)
                      + svg.polygon(star_points((0, 0), 7, 3.2, 5, -90), GOLD.light, 1,
                                    stroke=GOLD.shadow, stroke_width=1))


def spokes(radius: float, color: str) -> str:
    """Eight ribs of a round roof: the dashes of one wide ring."""
    gap = math.pi * radius / 8 - 1
    return svg.circle(0, 0, radius / 2, "none", stroke=color, stroke_width=radius,
                      stroke_dasharray=f"1 {svg.number(gap)}", stroke_linecap="butt")


def windmill(defs: UnitDefs) -> str:
    """A round white mill. Its four sails of lattice and striped cloth lie across the roof."""
    corners = [(0, 0), (0, -48), (12, -48), (12, -14), (0, -14)]
    frame = defs.shape("frame", svg.path("".join(
        svg.polygon_path(turned(corners, (0, 0), 24 + 90 * index)) for index in range(4)), None, 1,
        stroke_width=2.6))
    canvas = defs.shape("canvas", svg.path("".join(
        svg.polygon_path(turned([(6, -47), (6, -15)], (0, 0), 24 + 90 * index), False)
        for index in range(4)), None, 1, stroke_width=9))
    return svg.group(
        svg.path("M-13 10L13-10L49 38 23 58Z", SHADOW, 0, opacity=0.45)
        + svg.use(frame, "translate(13 17)", fill=SHADOW, stroke=SHADOW, opacity=0.4)
        + svg.circle(0, 0, 21, PLASTER.light, stroke=INK, stroke_width=1.4)
        + svg.circle(0, 0, 16, "#a8503a", stroke=ICING, stroke_width=2)
        + svg.use(frame, fill=INK, stroke=INK)
        + svg.group(svg.use(canvas, stroke=ICING)
                    + svg.use(canvas, stroke=RED, stroke_dasharray="6.4"), None,
                    stroke_linecap="butt")
        + svg.circle(0, 0, 4.6, GOLD.mid, stroke=INK, stroke_width=1.2), svg.translate(*WINDMILL))


def house_base(defs: UnitDefs, size: float, degrees: float, height: float) -> str:
    """The shadow of a house of 52 by 38 units and the light from its windows."""
    light = window_glow(defs)
    glow = defs.shape("glow", svg.use(light, "translate(-11 19)")
                      + svg.use(light, "translate(11 19)")
                      + svg.use(light, "rotate(-90)translate(0 26)"))
    outline = turned(rectangle(26 * size, 19 * size), (0, 0), degrees)
    return (svg.polygon(swept_outline(outline, height), SHADOW, 0, opacity=0.5)
            + svg.use(glow, svg.rotate(degrees) + svg.scale(size)))


def hip_roof(defs: UnitDefs, name: str, degrees: float) -> str:
    """The id of a terracotta roof of 48 by 34 units with cream eaves and light ridges, shaded for a
    house that is turned by about `degrees`."""
    corners, ridge = rectangle(24, 17), [(-9, 0), (9, 0)]
    slopes = ((90, [corners[2], corners[3], ridge[0], ridge[1]]),
              (0, [corners[1], corners[2], ridge[1]]), (180, [corners[3], corners[0], ridge[0]]))
    eaves = defs.shape("eaves", svg.rect(-24, -17, 48, 34, None, stroke=INK, stroke_width=6)
                       + svg.rect(-24, -17, 48, 34, None, stroke=ICING, stroke_width=3))
    courses = defs.shape("courses", (
        svg.path("M-19-12H19V12H-19ZM-14-6.5H14V6.5H-14Z", "none", stroke="#6b2c20",
                 stroke_width=0.9, opacity=0.5)
        + svg.path("M-24-17L-9 0H9L24-17M-24 17L-9 0M24 17L9 0", "none", stroke="#eab588",
                   stroke_width=1.7)))
    far_slope = svg.use(eaves, fill=facing_tone(TERRACOTTA, degrees - 90, 1.2))
    return defs.shape(name, far_slope + "".join(
        svg.polygon(slope, facing_tone(TERRACOTTA, degrees + facing, 1.2), 0)
        for facing, slope in slopes) + svg.use(courses))


def tiled_house(defs: UnitDefs, name: str, roof: str, size: float, degrees: float) -> str:
    """The id of a house under a `hip_roof`, with its shadow and the light from its windows."""
    return defs.shape(name, house_base(defs, size, degrees, 16)
                      + svg.use(roof, svg.rotate(degrees) + svg.scale(size)))


def domed_house(defs: UnitDefs, name: str, size: float, degrees: float) -> str:
    """The id of a cream house with a flat roof behind a low wall, and a smooth dome on it."""
    paint = defs.radial("cream", (0, 0), 14, ((0, "#fff3d6"), (0.5, "#ecd0a0"), (1, "#a87a52")),
                        (-5, -6))
    roof = defs.shape("roof", (
        svg.rect(-24, -17, 48, 34, None, stroke=INK, stroke_width=6)
        + svg.rect(-24, -17, 48, 34, "#c19a6b", stroke=PLASTER.light, stroke_width=3.4)
        + svg.path("M-22 15V-15H22V-10H-17V15Z", "#8a6544")))
    dome = defs.shape("dome", (
        svg.circle(4.5, 6, 14, SHADOW, opacity=0.45)
        + svg.circle(0, 0, 14.4, paint, stroke="#6d4a34", stroke_width=1)
        + svg.group(spokes(13, "#8a5c3c"), None, opacity=0.4) + svg.circle(0, 0, 2, GOLD.mid)))
    return defs.shape(name, house_base(defs, size, degrees, 14) + svg.group(
        svg.use(roof, svg.rotate(degrees)) + svg.use(dome), svg.scale(size)))


def awning(defs: UnitDefs) -> str:
    """The id of a striped cloth roof of 34 by 22 units. It takes the color of its stripes from
    svg.use."""
    cloth = defs.shape("cloth", svg.path("M-17 0H17", None, stroke_width=22,
                                         stroke_linecap="butt"))
    return defs.shape("awning", (
        svg.use(cloth, "translate(5 7)", stroke=SHADOW, opacity=0.5)
        + svg.rect(-17, -11, 34, 22, ICING, 2, stroke=INK, stroke_width=1.4)
        + svg.use(cloth, stroke_dasharray="5 4.7")
        + svg.rect(-17, 0, 34, 11, SHADOW, stroke="none", opacity=0.22)))


def town(defs: UnitDefs) -> str:
    """Nine houses in a loose ring around the plaza, two market stalls, and one string of bulbs that
    hangs from post to post around the open square."""
    along, across = hip_roof(defs, "along", 0), hip_roof(defs, "across", 76)
    houses = [tiled_house(defs, "h0", along, 1.2, 9), tiled_house(defs, "h1", along, 1, -18),
              tiled_house(defs, "h2", across, 0.9, 76)]
    domed = domed_house(defs, "h3", 1.1, -8)
    places = ((0, 366, 350), (1, 300, 392), (2, 556, 396), (0, 338, 532), (1, 420, 546))
    domes = ((488, 344, None), (556, 470, None), (250, 430, 0.78), (272, 516, 0.78))
    cloth = awning(defs)
    ring = svg.polygon_path(regular_polygon(PLAZA, 63, 8, 22.5))
    return (svg.circle(*PLAZA, 47, INK) + svg.circle(*PLAZA, 45, "#a67c50")
            + svg.circle(*PLAZA, 40, "none", stroke="#d3ab78", stroke_width=7,
                         stroke_dasharray="8 2.5", stroke_linecap="butt")
            + svg.polygon(star_points(PLAZA, 34, 17, 8, -90), "#d3ab78", 0)
            + "".join(svg.use(houses[kind], svg.translate(left, top)) for kind, left, top in places)
            + "".join(svg.use(domed, svg.translate(left, top) + (svg.scale(size) if size else ""))
                      for left, top, size in domes)
            + "".join(svg.use(cloth, svg.translate(left, top) + svg.rotate(degrees), stroke=color)
                      for color, left, top, degrees in (
                          (RED, 352, 406, -30), (GREEN, 382, 498, 30)))
            + light_string(defs, "strings", ring, 9.6, 4.6, (RED, LAMP, "#7fcf94"), INK, 0))


def lighthouse(defs: UnitDefs) -> str:
    """A tower striped like a candy cane, seen from its tip: the stripes wind up to the gallery and
    the lamp, whose two beams sweep over land and sea. The keeper lives beside it."""
    beam = defs.linear("beam", (0, 0), (330, 0), ((0, "#fff2c0", 0.55), (0.3, "#fff2c0", 0.2),
                                                  (1, "#fff2c0", 0)))
    ray = defs.shape("ray", svg.path("M0-3L330-42V42L0 3Z", beam))
    paint = HousePaint(PLASTER, PLASTER, INK, SHADOW, "#c9b08c")
    tower = (svg.path("M-18 14L18-14L75 62Q66 84 39 90Z", SHADOW, 0, opacity=0.45)
             + svg.use(peppermint_swirl(defs, paint, RED, ICING), "scale(.64)")
             + svg.circle(0, 0, 13, "#e9d8b8", stroke=INK, stroke_width=1.4)
             + svg.circle(0, 0, 7.4, "#ffc95c", stroke=INK, stroke_width=1.6)
             + svg.circle(0, 0, 4, "#fffbe6"))
    return (svg.use(defs.prefix + "h3", "translate(948 40)scale(.7)")
            + svg.group(tower + svg.use(ray, "rotate(170)") + svg.use(ray, "rotate(-10)")
                        + spot(defs.prefix + "warm", (0, 0), 50), svg.translate(*LIGHTHOUSE)))
