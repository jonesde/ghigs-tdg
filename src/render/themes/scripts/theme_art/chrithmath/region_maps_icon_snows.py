"""The map of the Icon Snows at night. The road arches around the shore of a frozen lake, and
causeways with lanterns lead over the ice to the monastery on its island."""

from __future__ import annotations

import math
from random import Random

from .. import svg
from ..color import Ramp
from ..images import map_image
from ..outline import polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from . import palette
from .ground_textures import brush_stroke, periodic_noise
from .region_maps_parts import (LAMP, WORLD, FirPaint, HousePaint, Land, RoadPaint,
                                clipped_outline, distance_to_line, drifts, fir_crown, grove,
                                night_air, on_land, parallel_line, planted, road_network, scattered,
                                small_chimney, small_house, small_slopes, soft_spot, spot,
                                swept_outline, terrace, turned)

WIDTH, HEIGHT = 1100, 700
SNOW = Ramp("#505d98", "#6775b4", "#828fcd")
CRUST = "#4e5d9c"
SHADOW, INK = "#0f1636", "#10142b"
SNOW_CAP = Ramp("#5a70b0", "#8ba0d8", "#c6d4f4")
ROOFS = Ramp("#1c2a5c", "#2d4283", "#4a63ab")
STONE = Ramp("#56618f", "#8d98c4", "#ccd5ee")
HOUSE = HousePaint(ROOFS, SNOW_CAP, INK, SHADOW, "#a9793f")
SPRUCE = FirPaint(Ramp("#16254f", "#284079", "#44609c"), Ramp("#5168a8", "#7489c4", "#a6b8e6"),
                  "#0b1230")
RING_ROAD = RoadPaint("#b0b8ea", SHADOW, "#171b3d", "#2d335c", "#3f4775")
GOLD = palette.GOLD

LAKE = [(212, 384), (206, 300), (244, 232), (318, 190), (424, 172), (548, 156), (676, 170),
        (790, 214), (880, 286),
        (918, 376), (890, 476), (838, 548), (740, 574), (664, 618), (540, 640), (420, 628),
        (330, 584), (252, 508)]
ISLAND = [(374, 356), (390, 296), (446, 262), (528, 254), (596, 278), (634, 326), (634, 388),
          (594, 440),
          (520, 462), (438, 450), (388, 414)]
CHURCH = (512, 356)
WALL = [(416, 312), (460, 282), (546, 278), (598, 310), (606, 380), (572, 428), (470, 436),
        (416, 402)]
# The marker each causeway starts at, and the side of the wall it leads to.
GATES = {5: 0, 9: 2, 12: 4, 1: 6}


def icon_snows_map() -> str:
    defs = UnitDefs(WORLD, "map2")
    nodes = region_node_positions(WORLDS[WORLD], 2)
    places = list(nodes.values())
    road = [(196, 730), *(nodes["level", level] for level in range(1, 13)), (752, 672), (742, 730)]
    spurs = [[nodes["level", level], nodes["progressive", level]] for level in GATES]
    ways = [causeway_line(nodes["progressive", level], side) for level, side in GATES.items()]
    content = (land(defs, road) + lake(defs) + skaters(defs) + island(defs)
               + causeways(defs, ways)
               + road_network(defs, seeded_random(WORLD, "map2", "road"),
                              [(road, 27), *((line, 18) for line in spurs)], places, RING_ROAD, 4)
               + monastery(defs) + lanterns(defs, ways)
               + woods(defs, places, road) + night_air(defs, WIDTH, HEIGHT))
    return map_image(content, defs.markup)


# Land and ice

def inside_lake(place: Point, margin: float = 0) -> bool:
    """Whether a place lies on the lake, or closer than `margin` to it."""
    crossings = 0
    for (left, top), (right, bottom) in zip(LAKE, [*LAKE[1:], LAKE[0]]):
        if (top > place[1]) != (bottom > place[1]):
            crossings += place[0] < left + (place[1] - top) / (bottom - top) * (right - left)
    return crossings % 2 == 1 or bool(margin) and distance_to_line(place, [*LAKE, LAKE[0]]) < margin


def land(defs: UnitDefs, road: list[Point]) -> str:
    """Snow that rises from the shore to the birch woods in the corners."""
    source = seeded_random(WORLD, "map2", "height")
    swell = periodic_noise(source, 1200, 2, 5)

    def height(left: float, top: float) -> float:
        corner = abs(left - 550) / 550 * abs(top - 350) / 350
        beside_road = math.exp(-(distance_to_line((left, top), road) / 60) ** 2)
        return corner + 0.07 * swell(left, top) - 0.4 * beside_road

    ground = Land(WIDTH, HEIGHT, height)
    base = defs.linear("snow", (150, 0), (950, 700), ((0, SNOW.light), (0.5, SNOW.mid),
                                                      (1, SNOW.shadow)))
    waves = drifts(defs, ("#c0d0f8", 0.5), ("#1c2a60", 0.4), (
        (110, 200, 90, -24), (560, 40, 130, 4), (1010, 210, -90, 24), (1040, 480, 60, 18),
        (330, 670, 120, 4)))
    return (svg.rect(0, 0, WIDTH, HEIGHT, base) + waves
            + on_land(terrace(defs, "crust", ground.above(0.42), CRUST, "#b4c6f4", SHADOW, 5)))


def lake(defs: UnitDefs) -> str:
    """Night-blue ice below a lip of snow: bands of moonlight, long cracks that run out thin, and
    snow that the wind has left along the shore."""
    source = seeded_random(WORLD, "map2", "ice", 3)
    outline, clip = clipped_outline(defs, "lake", svg.smooth_path(LAKE))
    ice = defs.radial("ice", (555, 390), 370, ((0, "#1b2c68"), (0.55, "#264085"),
                                               (1, "#4a6cb8")))
    cracks = ""
    for start, degrees in (((226, 330), 14), ((470, 160), 78), ((906, 330), 158),
                           ((760, 566), -118), ((350, 590), -40)):
        crack = [start]
        for step in range(5):
            degrees += source.uniform(-26, 26)
            crack.append(polar(source.uniform(28, 48), degrees, crack[-1]))
            if step in (1, 3):
                branch = degrees + source.choice((-1, 1)) * source.uniform(35, 65)
                cracks += svg.polygon_path(tapered_stroke(
                    [crack[-1], polar(source.uniform(20, 44), branch, crack[-1])], (1.6, 0.3)))
        cracks += svg.polygon_path(tapered_stroke(crack, (3, 2.6, 2.2, 1.8, 1.2, 0.4)))
    band = soft_spot(defs, "moonlight", "#9fbcf4", 0.34)
    blown = drifts(defs, ("#c0d0f8", 0.5), ("#1c2a60", 0.4), (
        (280, 380, 70, -62), (430, 200, 80, -8), (850, 320, -70, 50),
        (560, 610, 110, 2)))
    return (svg.use(outline, stroke="#a3b5e4", stroke_width=20) + svg.use(outline, fill=ice)
            + svg.group(spot(band, (370, 520), 210, 34, -34)
                        + spot(band, (740, 380), 270, 40, -34) + blown
                        + svg.path(cracks, "#bcd0fa", 0, opacity=0.8)
                        + svg.use(outline, "translate(3 4)", fill="none", stroke=SHADOW,
                                  stroke_width=14, opacity=0.55),
                        None, clip_path=clip))


def skaters(defs: UnitDefs) -> str:
    """Two skaters from above, arms out, on the loops that their skates have drawn."""
    loops = "M770 440C800 350 880 390 840 430S690 400 756 318M700 530Q750 470 770 530"
    arms = defs.shape("arms", svg.path("M-3-9Q3 0-3 9", "none"))
    figure = defs.shape("skater", (svg.use(arms, stroke=INK, stroke_width=6.4)
                                   + svg.use(arms, stroke_width=4.4)
                                   + svg.circle(0, 0, 4, "#f0e6d6", stroke=INK, stroke_width=1)))
    markup = svg.path(loops, "none", 0, stroke="#bcd0fa", stroke_width=1.3, opacity=0.6)
    for left, top, degrees, coat in ((756, 318, -10, "#c8473f"), (770, 530, 150, "#4f9a72")):
        turn = svg.rotate(degrees)
        markup += (svg.use(arms, svg.translate(left + 5, top + 7) + turn, stroke=SHADOW,
                           stroke_width=6, opacity=0.5)
                   + svg.use(figure, svg.translate(left, top) + turn, stroke=coat))
    return markup


def island(defs: UnitDefs) -> str:
    """A low mound of snow above the ice."""
    shape = defs.shape("island", svg.path(svg.smooth_path(ISLAND), None, 0))
    return (svg.use(shape, "translate(9 12)", fill=SHADOW, opacity=0.5)
            + svg.use(shape, "translate(3 4.5)", fill=INK)
            + svg.use(shape, fill=SNOW.mid, stroke="#b4c6f4", stroke_width=1.4))


# Causeways

def gate_place(side: int) -> tuple[Point, float]:
    """The middle of one side of the wall, and the direction that leads out of it."""
    start, end = WALL[side], WALL[(side + 1) % len(WALL)]
    outward = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])) - 90
    return ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2), outward


def causeway_line(start: Point, side: int) -> list[Point]:
    """From a marker over the ice, and square to the gate at its end."""
    gate, outward = gate_place(side)
    turn = polar(52, outward, gate)
    return [start, *(tuple((1 - share) ** 2 * start[axis] + 2 * share * (1 - share) * turn[axis]
                           + share ** 2 * gate[axis] for axis in (0, 1))
                     for share in (0.33, 0.66, 1))]


def causeways(defs: UnitDefs, ways: list[list[Point]]) -> str:
    """Stone decks on the ice, with a pale curb on both sides and joints between the slabs."""
    deck = defs.shape("deck", svg.path("".join(svg.smooth_path(way, False) for way in ways),
                                       "none", 0))
    return svg.group(
        svg.use(deck, "translate(5 7)", stroke=SHADOW, stroke_width=22, opacity=0.5)
        + "".join(svg.use(deck, stroke=color, stroke_width=width, stroke_dasharray=dashes)
                  for color, width, dashes in (
                      (INK, 23, None), (STONE.light, 20, None), (STONE.shadow, 15.6, None),
                      ("#6e79a8", 15.6, "7 1.4"))),
        None, stroke_linecap="butt")


def lanterns(defs: UnitDefs, ways: list[list[Point]]) -> str:
    """Candles on both curbs of the causeways, and some in the court."""
    lines = "".join(f"M{left} {top}h1" for left, top in (
        (494, 300), (516, 296), (540, 306), (560, 322), (574, 346), (576, 372), (482, 396)))
    lines += "".join(svg.smooth_path(parallel_line(way, side)[1 + (way is ways[2]):], False)
                     for way in ways for side in (-10, 10))
    row = defs.shape("lanterns", svg.path(lines, None, 0))
    return svg.group("".join(svg.use(row, stroke=color, stroke_width=width, opacity=opacity)
                             for color, width, opacity in ((LAMP, 15, 0.14), (LAMP, 8, 0.3),
                                                           ("#ffe9b0", 3.2, None))),
                     None, fill="none", stroke_dasharray="0 19")


# Monastery

def onion_dome(defs: UnitDefs) -> str:
    """The id of a gold dome of 10 units in radius: ten ribs that run up to a small bright tip."""
    ribs = "".join(f"M0 0L{svg.numbers(polar(9.4, 36 * index), 1)}" for index in range(10))
    gold = defs.radial("gold", (0, 0), 10, ((0, "#fff3c4"), (0.3, GOLD.light), (0.6, GOLD.mid),
                                            (0.85, GOLD.shadow),
                                            (1, "#5e3d18")), (-3.6, -4.6))
    return defs.shape("dome", svg.circle(4, 5.4, 11, SHADOW, opacity=0.5)
                      + svg.circle(0, 0, 11, STONE.light, stroke=INK, stroke_width=1.2)
                      + svg.circle(0, 0, 9.6, gold, stroke=GOLD.shadow, stroke_width=0.6)
                      + svg.path(ribs, None, stroke="#6b4417", stroke_width=0.7, opacity=0.7)
                      + svg.circle(0.7, 1, 2.6, "#4a2e14", opacity=0.5)
                      + svg.circle(0, 0, 2.1, "#fff3c4", stroke=GOLD.shadow, stroke_width=0.6))


def gatehouses(defs: UnitDefs, dome: str) -> str:
    """Four gates in the wall, each a snowy roof with a small gold dome, and the light of the open
    door on the threshold."""
    house = defs.shape("gate", (
        spot(defs.prefix + "warm", (19, 0), 26, 15)
        + svg.rect(-9, -14, 20, 28, STONE.mid, 1.5, stroke=INK, stroke_width=2)
        + svg.path("M11-5V5", None, stroke="#ffe9b0", stroke_width=3)
        + svg.rect(-7.6, -12.4, 16, 24.8, SNOW_CAP.mid, 1, stroke=ROOFS.mid, stroke_width=1.6)))
    markup = ""
    for side in GATES.values():
        center, outward = gate_place(side)
        markup += (svg.use(house, svg.translate(*center) + svg.rotate(round(outward)))
                   + svg.use(dome, svg.translate(*center) + svg.scale(0.6)))
    return markup


def monastery(defs: UnitDefs) -> str:
    """A white church with five gold domes in a court full of candles, inside a wall with round
    towers and four gates."""
    source = seeded_random(WORLD, "map2", "monastery")
    warm = soft_spot(defs, "warm", LAMP, 0.6)
    ring = defs.shape("wall", svg.polygon(WALL, None))
    cone = defs.linear("cone", (-5, -6), (5, 6), ((0, SNOW_CAP.light), (0.42, SNOW_CAP.mid),
                                                  (0.62, ROOFS.mid), (1, ROOFS.shadow)))
    tower = defs.shape("tower", svg.circle(5, 6.6, 9.4, SHADOW, opacity=0.55)
                       + svg.circle(0, 0, 9.4, STONE.mid, stroke=INK, stroke_width=1.2)
                       + svg.circle(0, 0, 7.4, cone, stroke=ROOFS.shadow, stroke_width=0.8)
                       + svg.circle(0, 0, 1.5, GOLD.light))
    slopes = small_slopes(defs, source, HOUSE)[0]
    stack = defs.shape("stack", small_chimney(HOUSE, STONE))
    houses = [small_house(defs, f"h{index}", slopes, stack, size, degrees, place, HOUSE, height=10)
              for index, (size, degrees, place) in enumerate((((44, 22), 82, -0.3),
                                                              ((48, 22), -5, 0.32)))]
    court = (svg.use(ring, "translate(7 9)", fill=SHADOW, stroke=SHADOW, stroke_width=8,
                     opacity=0.45)
             + svg.use(ring, fill="#5a659c") + spot(warm, CHURCH, 96, 82)
             + "".join(svg.use(ring, stroke=color, stroke_width=width, fill="none",
                               stroke_linecap="butt", stroke_dasharray=dashes)
                       for color, width, dashes in (
                           (INK, 9.6, None), (STONE.light, 7.6, None),
                           (STONE.shadow, 7.6, "1.5 3"), (STONE.mid, 4, None))))
    towers = "".join(svg.use(tower, svg.translate(*corner)) for corner in WALL)
    buildings = (svg.use(houses[0], "translate(440 356)")
                 + svg.use(houses[1], "translate(530 408)"))
    dome = onion_dome(defs)
    return court + towers + buildings + gatehouses(defs, dome) + church(defs, slopes, dome)


def church(defs: UnitDefs, slopes: tuple[str, str], dome: str) -> str:
    """Four gabled arms under blue roofs with snow, the great dome in the middle and a small one in
    each corner."""
    half, reach = 11, 31
    cross = [(half, -reach), (half, -half), (reach, -half), (reach, half), (half, half),
             (half, reach), (-half, reach),
             (-half, half), (-reach, half), (-reach, -half), (-half, -half), (-half, -reach)]
    bays = [(-21, -21), (21, -21), (21, 21), (-21, 21)]
    turn = -8
    shade = "".join(svg.polygon(swept_outline(turned(corners, (0, 0), turn), 18), SHADOW, 0)
                    for corners in ([cross[0], cross[5], cross[6], cross[11]],
                                    [cross[2], cross[3], cross[8], cross[9]],
                                    bays))
    arm = defs.shape("arm", svg.use(slopes[1], "translate(20)scale(.6 .82)")
                     + svg.use(slopes[0], "translate(20)scale(.6-.82)"))
    arms = "".join(svg.use(arm, turns) for turns in (
        None, "rotate(90)scale(1-1)", "scale(-1 1)", "rotate(-90)"))
    walls = defs.shape("walls", svg.path(svg.polygon_path(bays) + svg.polygon_path(cross),
                                         STONE.light))
    body = svg.use(walls, stroke=INK, stroke_width=5) + svg.use(walls, stroke=STONE.light,
                                                                stroke_width=2) + arms
    domes = "".join(svg.use(dome, svg.translate(*polar(24.5, 45 + 90 * index)) + svg.scale(0.66))
                    for index in range(4))
    return svg.group(svg.group(shade, None, opacity=0.5)
                     + svg.group(body + domes + svg.use(dome, "scale(1.3)"), svg.rotate(turn)),
                     svg.translate(*CHURCH))


# Trees

def birch(defs: UnitDefs, source: Random) -> str:
    """The id of a bare birch from above: pale limbs that fork twice, over the thin shade of
    their twigs, with a few gold leaves."""
    limbs = twigs = leaves = ""
    for index in range(6):
        degrees, length = 360 / 6 * index + source.uniform(-16, 16), source.uniform(7.6, 10)
        bend = source.choice((-1, 1)) * source.uniform(8, 20)
        limbs += brush_stroke((0, 0), length, degrees, bend)
        for step, side in ((0.4, 1), (0.62, -1), (0.76, 1)):
            root = polar(length * step, degrees - bend * (1 - step))
            twig = length * (1 - step) * 0.55 + 2
            heading = degrees + side * source.uniform(30, 52)
            twigs += brush_stroke(root, twig, heading)
            if source.random() < 0.18:
                leaves += f"M{svg.numbers(polar(twig, heading, root))}h.1"
    bare = defs.shape("limbs", svg.path(limbs, "none", 1, stroke_width=0.8)
                      + svg.path(twigs, None, 1, stroke_width=0.45))
    return defs.shape("birch", svg.circle(4, 5.4, 8, SHADOW, opacity=0.3)
                      + svg.circle(0, 0, 8.6, "#8fa6e0", opacity=0.35)
                      + svg.use(bare, "translate(1 1.4)", stroke="#26376f")
                      + svg.use(bare, stroke="#93a6da") + svg.circle(0, 0, 1.6, "#b9c8f0")
                      + svg.path(leaves, None, 1, stroke="#b98b3e", stroke_width=1))


def woods(defs: UnitDefs, nodes: list[Point], road: list[Point]) -> str:
    """Birches in the outer corners, with some spruces among them."""
    source = seeded_random(WORLD, "map2", "woods", 2)

    crowns = [birch(defs, source), fir_crown(defs, source, SPRUCE)]
    copse = grove(defs, "g", source, crowns, 9, 44, (1.4, 2, 2.6))

    def corner(center: Point, reach: float) -> float:
        is_free = (min(math.dist(center, node) for node in nodes) > 52 + reach
                   and distance_to_line(center, road) > 20
                   + reach and not inside_lake(center, 10 + reach))
        return is_free * abs(center[0] - 550) / 550 * abs(center[1] - 350) / 350

    dense = scattered(source, 14, WIDTH, HEIGHT, lambda center: 42 * (corner(center, 60) > 0.58))
    single = scattered(source, 7, WIDTH, HEIGHT,
                       lambda center: (corner(center, 16) > 0.4) * source.choice((14, 20)))
    single = [tree for tree in single if all(math.dist(tree[0], other) > 50 for other,
                                             _reach in dense)]
    return ("".join(svg.use(copse, svg.translate(*map(round, center))) for center,
                    _reach in dense)
            + planted(source, crowns, single, (1.4, 2)))
