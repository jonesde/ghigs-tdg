"""The map of Rustbloom Wastes: pale cracked clay, red table land with a mine, and crop strips south of a dry
river bed."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from .. import svg
from ..images import map_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from .region_maps_parts import (WORLD, RoofGroup, cast_shadow, crack_network, distance_to_line,
                                long_shadows, raised_area, rust_bloom, sheet_roof, slope_tone,
                                soft_spot, stroke_layers, sunken_area)
from .region_maps_roads import RoadTones, curve_places, worn_roads

NODES = region_node_positions(WORLDS[WORLD], 0)
SHADE = "#210"
LIGHT = "#eb7"
ROAD = RoadTones(SHADE, "#d9b48a", "#50453e", "#5f534a")

RIVER: tuple[Point, ...] = ((-40, 322), (70, 326), (180, 350), (300, 340), (420, 370), (500, 414),
                            (580, 412), (640, 462), (698, 492), (742, 462), (790, 426), (850, 442),
                            (905, 456))
RIVER_WIDTHS = (46, 44, 40, 36, 42, 38, 44, 40, 38, 36, 46, 74, 34)

SHAFT: Point = (676, 136)
SPOIL_HEAP: Point = (590, 234)
MAIN_ROAD: list[Point] = [(-30, 610), *(NODES["level", level] for level in range(1, 13)),
                          NODES["progressive", 12], (170, 40), (150, -30)]
LANES: list[list[Point]] = [
    [NODES["level", 1], NODES["progressive", 1], (132, 340), (120, 250), (-20, 236)],
    [NODES["level", 5], (657, 462), NODES["progressive", 5], (678, 210), (677, 184)],
    [NODES["level", 9], NODES["progressive", 9], (862, 90), (900, -20)],
    [NODES["level", 7], (972, 588), (1016, 568)]]

CLAY_EDGE: tuple[Point, ...] = ((372, -30), (394, 30), (362, 88), (410, 142), (466, 188), (474, 250),
                                (540, 292), (584, 352), (640, 392), (650, 470))
SOUTH_EDGE: tuple[Point, ...] = ((905, 474), (962, 494), (1010, 462), (1130, 452))
OLD_SOIL, DEAD_CORN, GREEN_CROP, STUBBLE = "#75532f", "#a98234", "#656c42", "#b3935a"

# West and east end of every field, its tone, and the direction of its furrows. A field below the road
# also has the distances of its near and far side from the road.
ROAD_FIELDS: tuple[tuple[float, float, float, float, str, float], ...] = (
    (-12, 78, 26, 140, STUBBLE, -30), (304, 366, 26, 190, GREEN_CROP, 30),
    (376, 506, 26, 92, DEAD_CORN, -30), (378, 507, 100, 240, OLD_SOIL, -30),
    (516, 646, 26, 118, STUBBLE, 30), (517, 646, 126, 240, GREEN_CROP, 30),
    (656, 786, 26, 240, OLD_SOIL, -30), (796, 916, 26, 104, DEAD_CORN, 30),
    (797, 917, 112, 240, GREEN_CROP, 30))
RIVER_FIELDS: tuple[tuple[float, float, str, float], ...] = (
    (-12, 82, GREEN_CROP, -30), (146, 226, DEAD_CORN, -30), (236, 362, OLD_SOIL, 30),
    (374, 500, GREEN_CROP, -30), (520, 630, STUBBLE, 30))


def height_at(line: Sequence[Point], place_x: float) -> float:
    """The y of a line that runs from left to right."""
    for start, end in zip(line, line[1:]):
        if start[0] <= place_x <= end[0] and end[0] > start[0]:
            return start[1] + (end[1] - start[1]) * (place_x - start[0]) / (end[0] - start[0])
    return line[0][1] if place_x < line[0][0] else line[-1][1]


def field_quilt(defs: UnitDefs) -> str:
    """Old fields. They follow the road and the river at a fixed distance, and their furrows run along the
    nearest stretch of road. A strip without furrows is left at every edge, where the plough turned."""
    road = [place for place, _degrees in curve_places(MAIN_ROAD[:9], 12)]
    soils: dict[str, str] = {}
    furrows: dict[float, str] = {}

    def add(places: Sequence[float], upper: Callable[[float], float], lower: Callable[[float], float],
            tone: str, degrees: float) -> None:
        outline = svg.polygon_path([*((place_x, upper(place_x) + 5) for place_x in places),
                                    *((place_x, lower(place_x) - 5) for place_x in reversed(places))])
        soils[tone] = soils.get(tone, "") + outline
        furrows[degrees] = furrows.get(degrees, "") + outline

    for west, east, near, far, tone, degrees in ROAD_FIELDS:
        add((west + 5, east - 5), lambda place_x: height_at(road, place_x) + near,
            lambda place_x: min(height_at(road, place_x) + far, 720), tone, degrees)
    for west, east, tone, degrees in RIVER_FIELDS:
        add((west + 5, (west + east) / 2, east - 5), lambda place_x: height_at(RIVER, place_x) + 34,
            lambda place_x: height_at(road, place_x) - 26, tone, degrees)
    content = "".join(svg.path(outlines, tone, 0, stroke=tone) for tone, outlines in soils.items())
    for degrees, outlines in furrows.items():
        paint = defs.linear(f"furrow{len(content)}", (0, 0), polar(9, degrees + 90), (
            (0, SHADE, 0.3), (0.35, SHADE, 0.03), (0.6, LIGHT, 0.16), (1, SHADE, 0.3)), "repeat")
        content += svg.path(outlines, paint, 0)
    return svg.group(content, None, stroke_width=10)


def river_bed(defs: UnitDefs) -> str:
    """The bed ends in a cracked pan, so that no main road has to cross it."""
    outline = svg.smooth_path(tapered_stroke(RIVER, RIVER_WIDTHS))
    source = seeded_random(WORLD, "map0", "river")

    def on_floor(place_x: float, place_y: float) -> float:
        distance, position = distance_to_line((place_x, place_y), RIVER)
        return 1 if distance < 30 and position > 0.84 else 0

    joints = defs.shape("mud", svg.path(crack_network(source, (700, 390, 240, 110), 29, on_floor), "none",
                                        0))
    middle = defs.shape("middle", svg.path(svg.smooth_path([
        (place_x + source.uniform(-3, 3), place_y + source.uniform(-4, 4) + 3)
        for place_x, place_y in RIVER], False), "none", 0))
    floor = (stroke_layers(middle, (("#e0c49a", 11, 0.5),))
             + stroke_layers(joints, ((SHADE, 1.1, 0.5), ("#f0d6b0", 0.5, 0.5, 0.8, 1))))
    return sunken_area(defs, "river", outline, "#c3a179", ("#6b4229", "#b98a60"), LIGHT, SHADE, 9, floor)


def iron_mesa(defs: UnitDefs) -> str:
    """A table of iron crust above the plain, in two steps. The mine is a bay in its southern edge."""
    outline = [(462, 34), (508, -30), (780, -30), (792, 40), (764, 92), (772, 138), (738, 170), (712, 154),
               (708, 108), (672, 96), (640, 114), (636, 162), (606, 184), (566, 170), (536, 128),
               (488, 112)]
    upper = [(560, -30), (742, -30), (738, 22), (704, 56), (650, 58), (600, 66), (566, 36)]
    ground = defs.linear("mesa", (480, 0), (780, 170), ((0, "#b0603f"), (0.6, "#8f452c"), (1, "#743522")))
    splits = "M489 60 512 54 530 74 556 80M512 54 520 26 512-4M530 74 524 98"
    split = defs.shape("splits", svg.path(splits, "none", 0))
    return (raised_area(defs, "mesa-low", svg.smooth_path(outline, tension=0.45), ground, "#421c12",
                        "#f0b288", SHADE, 17)
            + stroke_layers(split, ((SHADE, 2, 0.45), ("#f0b288", 0.9, 0.35, 1, 1.5)))
            + raised_area(defs, "mesa-high", svg.smooth_path(upper, tension=0.45), ground, "#421c12",
                          "#f0b288", SHADE, 13))


def mine(defs: UnitDefs) -> str:
    """A square shaft in the bay of the table hill, its rim lined with crossed timber. A track runs from it to
    the heap where the waste rock is tipped, and one ore cart still stands on the way."""
    left, top = SHAFT[0] - 14, SHAFT[1] - 14
    beams = defs.shape("beams", svg.path(
        f"M{left - 8} {top}h44M{left - 8} {top + 28}h44M{left} {top - 8}v44M{left + 28} {top - 8}v44",
        "none", 0))
    track = defs.shape("track", svg.path("M664 158Q654 198 604 226", "none", 0))
    foot = irregular_outline(seeded_random(WORLD, "map0", "heap"), SPOIL_HEAP, 31, 27, 10, 0.22)
    top_place = (SPOIL_HEAP[0] + 1, SPOIL_HEAP[1] - 1)
    slopes: dict[str, str] = {}
    for start, end in zip(foot, foot[1:] + foot[:1]):
        facing = math.degrees(math.atan2(start[1] + end[1] - 2 * top_place[1],
                                         start[0] + end[0] - 2 * top_place[0]))
        tone = slope_tone("#5c3e2e", "#dcbd98", round(facing / 45) * 45)
        slopes[tone] = slopes.get(tone, "") + svg.polygon_path([top_place, start, end])
    heap = cast_shadow(foot, 12, SHADE, 0.5, False) + svg.group("".join(
        svg.path(path_data, tone, 0, stroke=tone) for tone, path_data in slopes.items()))
    cart = (svg.rect(-7, -4, 18, 14, SHADE, 2, opacity=0.45)
            + svg.rect(-9, -6, 18, 12, "#2a1a13", 2, stroke="#8f979c", stroke_width=2.4)
            + svg.path("M-4-1h0M1 2h0M4-2h0", "none", 0, stroke="#c98a5c", stroke_width=5))
    return (svg.ellipse(*SHAFT, 32, 30, "#2c130c", stroke="#c07a55", stroke_width=1.6)
            + svg.rect(left, top, 28, 28, "#080403")
            + stroke_layers(beams, ((SHADE, 7, 0.5, 3, 4), (SHADE, 7.6, 1), ("#a88255", 5, 1),
                                    ("#dcb680", 1.3, 0.8, -1, -1.4)))
            + heap
            + svg.use(track, stroke="#b08a5c", stroke_width=15, stroke_dasharray="3 5",
                      stroke_linecap="butt")
            + stroke_layers(track, (("#c9bdb1", 7.4, 1), ("#6d3a28", 4.6, 1)))
            + svg.group(cart, "translate(640 201)rotate(144)"))


def rust_blooms(defs: UnitDefs) -> str:
    """Rosettes of rusted sheet that grow on the waste, as the props of this region do. They stand in
    groups, and one between the two northern lanes has become a giant."""
    bloom = rust_bloom(defs)
    return "".join(svg.use(bloom, svg.translate(*place) + svg.rotate(turn) + svg.scale(size / 3))
                   for place, size, turn in (
        ((78, 118), 1.75, 0), ((132, 74), 0.9, 12), ((40, 176), 0.8, -9), 
        ((340, 52), 1.3, -8), ((392, 84), 0.75, 9), ((764, 262), 2.1, 4), ((806, 308), 0.65, 12),
        ((916, 252), 0.8, 0), ((952, 296), 1.2, -7)))


def farmstead(defs: UnitDefs) -> str:
    """The silo of the region's base, with a barn, in the first bend of the road."""
    silo_center = (264, 622)
    roofs = RoofGroup(SHADE)
    roofs.add_arched((194, 632), (70, 44), -14, ("#cf8159", "#b5623f", "#8a4129", "#5b2819"), 14)
    roofs.add((172, 681), (27, 20), -14, ("#574b40", "#85776a", "#b0a193"), 8, 0.9)
    tones = ("#3b3f45", "#565d64", "#7b848b", "#a1a9af", "#c4cacf")
    cone = (long_shadows([silo_center], 40, 38, 0.5, SHADE) + sheet_roof(silo_center, 19, tones, 10, SHADE)
            + svg.circle(*silo_center, 4.4, "#b4bbc0", stroke="#25282c", stroke_width=1))
    yard = irregular_outline(seeded_random(WORLD, "map0", "yard"), (212, 636), 88, 50, 9, 0.16)
    return svg.path(svg.smooth_path(yard), "#a88257", 0, stroke="#a88257", stroke_width=12,
                    stroke_opacity=0.4, opacity=0.6) + roofs.markup + cone


def dead_town(defs: UnitDefs) -> str:
    """Empty blocks between straight streets. Two roofs have fallen in. Nobody lives here."""
    streets = "M1002 712 1024 470 1112 478M1014 566 1112 575M1006 652 1112 662M1068 474 1050 712"
    street = defs.shape("street", svg.path(streets, "none", 0))
    houses = ((1045, 502, 25, 20, 96), (1090, 498, 30, 22, 6), (1092, 544, 34, 22, 6),
              (1037, 592, 34, 23, 96), (1086, 599, 30, 24, 6), (1088, 637, 34, 18, 6),
              (1030, 684, 32, 24, 96), (1082, 690, 38, 26, 6))
    tones = (("#6a5a4d", "#94806e", "#c7af98"), ("#6b3021", "#a2563b", "#d58a62"),
             ("#4c5054", "#777d82", "#b0b7bc"))
    roofs = RoofGroup(SHADE)
    for index, (center_x, center_y, length, width, turn) in enumerate(houses):
        roofs.add((center_x, center_y), (length, width), turn, tones[index * 5 % 3], 9, 0.9)
    hole = defs.shape("holes", svg.path("M1031 584 1045 581 1047 596 1037 603 1030 595Z"
                                        "M1078 684 1092 682 1096 694 1084 699Z", None, 0))
    rafters = "M1030 589 1047 591M1030 596 1045 598M1083 683V698M1090 682V697"
    return (stroke_layers(street, ((ROAD.edge, 13.5, 0.7), (ROAD.asphalt, 11, 1), (ROAD.worn, 5, 0.5)))
            + roofs.markup + svg.use(hole, fill="#170c07")
            + svg.path(rafters, "none", 0, stroke="#a58560", stroke_width=1.5))


def railway(defs: UnitDefs) -> str:
    """A track without trains, and three wagons that left it long ago."""
    line = svg.smooth_path([(944, -20), (985, 70), (1034, 170), (1058, 280), (1062, 390), (1050, 470)],
                           False)
    rail = defs.shape("rail", svg.path(line, "none", 0))
    bed = stroke_layers(rail, (("#96755b", 16, 0.7),))
    sleepers = svg.use(rail, stroke="#3a261b", stroke_width=12, stroke_dasharray="2.6 5.4",
                       stroke_linecap="butt")
    rails = stroke_layers(rail, (("#c0b3a7", 1.2, 0.9, -3.2, 0.6), ("#c0b3a7", 1.2, 0.9, 3.2, -0.6)))
    wagons = RoofGroup(SHADE)
    for center, turn, tones in (((998, 96), 66, ("#d98a60", "#b0603f", "#6b3020")),
                                ((1021, 170), 88, ("#b4bbbf", "#848c92", "#4b5055")),
                                ((984, 214), 128, ("#d9b27c", "#a87a4e", "#64432a"))):
        wagons.add_arched(center, (54, 19), turn, tones, 9)
    return bed + sleepers + rails + wagons.markup


def plank_bridges(defs: UnitDefs) -> str:
    """Boards over the dry bed, where the two lanes to the north cross it."""
    span = defs.shape("span", svg.path("M0-25V25", "none"))
    bridge = defs.shape("bridge", svg.use(span, "translate(5 7)", stroke=SHADE, stroke_width=26,
                                          opacity=0.5)
                        + svg.use(span, stroke=SHADE, stroke_width=26)
                        + svg.use(span, stroke="#b0895a", stroke_width=25, stroke_dasharray="3.6 1.2"))
    return svg.group(svg.use(bridge, "translate(657 481)rotate(5)")
                     + svg.use(bridge, "translate(131 340)rotate(-3)"), None, stroke_linecap="butt")


def three_soils(defs: UnitDefs) -> str:
    """Red ground everywhere, pale clay over its north-western part down to the river, and ochre farm soil
    south of the river. The clay runs out in steps, as dry mud does."""
    red = defs.linear("red", (500, 0), (1000, 480), ((0, "#96492e"), (0.5, "#803a25"), (1, "#6e2f1f")))
    clay = defs.linear("clay", (0, 0), (480, 330), ((0, "#cfb08a"), (0.6, "#bb966e"), (1, "#a97d58")))
    soil = defs.linear("soil", (0, 400), (0, 700), ((0, "#8f7142"), (1, "#765a35")))
    shore = [place for place in RIVER if place[0] < 640]
    clay_outline = defs.shape("clay-o", svg.path(svg.smooth_path(
        [(-30, -30), *CLAY_EDGE, *shore[::-1]], tension=0.7), None, 0))
    farm_land = svg.smooth_path([(-30, 730), *RIVER, *SOUTH_EDGE, (1130, 730)], tension=0.7)
    source = seeded_random(WORLD, "map0", "crust")

    def on_clay(place_x: float, place_y: float) -> float:
        inside = place_x < height_at([(place[1], place[0]) for place in CLAY_EDGE], place_y) - 40
        return 0.86 if inside and place_y < height_at(RIVER, place_x) - 26 else 0

    joints = defs.shape("crust", svg.path(crack_network(source, (0, 0, 560, 340), 84, on_clay), "none", 0))
    return (svg.rect(0, 0, 1100, 700, red)
            + svg.use(clay_outline, stroke="#b57a4e", stroke_width=22, opacity=0.5)
            + svg.use(clay_outline, fill=clay)
            + stroke_layers(joints, ((SHADE, 1.8, 0.4), ("#f0d6b0", 1, 0.4, 0.9, 1.3)))
            + svg.path(farm_land, soil, 0))


def rustbloom_map() -> str:
    """From above: pale clay in the north-west, red table land with a mine in the north-east, ochre and green
    crop strips in the south, and a pale dry river between them."""
    defs = UnitDefs(WORLD, "map0")
    rust = soft_spot(defs, "rust", "#d0632a", 0.34)
    content = (three_soils(defs) + rust((840, 280), 230, 110)
               + field_quilt(defs) + river_bed(defs) + railway(defs) + iron_mesa(defs)
               + worn_roads(defs, "map0", MAIN_ROAD, LANES, [*NODES.values()], ROAD) + mine(defs)
               + plank_bridges(defs) + rust_blooms(defs) + farmstead(defs) + dead_town(defs))
    return map_image(content, defs.markup)
