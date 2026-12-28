"""The map of Ashen Highs: a crater in the evening light. The road runs along its rim."""

from __future__ import annotations

import math

from .. import svg
from ..images import map_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from .region_maps_parts import (WORLD, bare_tree, cast_shadow, clipped_shape, distance_to_line,
                                dots, gable_roof, long_shadows, scattered,
                                smooth_step, soft_spot, stroke_layers, sunken_area)
from .region_maps_relief import ReliefField
from .region_maps_roads import TENSION, RoadTones, worn_roads

NODES = region_node_positions(WORLDS[WORLD], 2)
CRATER: Point = (550, 580)
RIM_RADII: Point = (450, 378)
CONE: Point = (596, 524)
LODGE: Point = (741, 398)

SHADE = "#111"
LIGHT = "#d8d2c8"
BASALT = "#46494f"
EMBER = "#ff8a3a"
ROAD = RoadTones(SHADE, "#b9b3a9", "#48484a", "#575757")

RIM = [NODES["level", level] for level in range(1, 13)]
RIM_ROAD = [(88, 730), (92, 650), *RIM, (1008, 650), (1012, 730)]
SPUR_ROADS = [[RIM[0], NODES["progressive", 1], (268, 730)],
              [RIM[4], (326, 160), NODES["progressive", 5], (284, 40), (290, -30)],
              [RIM[8], (893, 222), NODES["progressive", 9], (990, 100), (1130, 50)],
              [RIM[11], NODES["progressive", 12], (832, 730)]]


def crater_share(place_x: float, place_y: float) -> float:
    """0 in the middle of the crater, 1 on its rim."""
    return math.hypot((place_x - CRATER[0]) / RIM_RADII[0], (place_y - CRATER[1]) / RIM_RADII[1])


def crater_place(share: float, degrees: float) -> Point:
    unit_x, unit_y = polar(share, degrees)
    return CRATER[0] + RIM_RADII[0] * unit_x, CRATER[1] + RIM_RADII[1] * unit_y


def ring_outline(share: float, roughness: float, seed: str) -> list[Point]:
    """An uneven ring inside the crater, open below because the picture ends there."""
    source = seeded_random(WORLD, "map2", seed)
    points = []
    for index in range(19):
        degrees = 360 / 19 * index + source.uniform(-2, 2)
        reach = share * (1 + roughness * (source.random() - 0.5)
                         + 0.03 * math.sin(math.radians(degrees * 5)))
        if seed == "lower":
            # Room on the ledge above for the lodge.
            reach -= 0.17 * math.exp(-((degrees - 318) / 19) ** 2)
        points.append(crater_place(reach, degrees))
    return points


def outer_ridges() -> str:
    """Mountain backs run outward from the rim. Each has a winding crest and side ribs, and the gullies
    between them join on the way down."""
    source = seeded_random(WORLD, "map2", "ridges")
    field = ReliefField((-24, -24, 1148, 680), 8)
    crests = ""

    def add_mountain(crest: list[Point], heights: list[float]) -> None:
        nonlocal crests
        field.add_ridge(crest, heights, 22, 22)
        crests += svg.polygon_path(crest[1:], False)
        for index in range(1, len(crest) - 1):
            outward = math.degrees(math.atan2(crest[index + 1][1] - crest[index][1],
                                              crest[index + 1][0] - crest[index][0]))
            side = 1 if index % 2 else -1
            elbow = polar(source.uniform(20, 30), outward + side * source.uniform(48, 62), crest[index])
            tip = polar(source.uniform(26, 38), outward + side * source.uniform(18, 40), elbow)
            field.add_ridge([crest[index], elbow, tip], (heights[index] * 0.94, heights[index] * 0.66, 5),
                            13, 13)

    add_mountain([(28, 196), (66, 158), (100, 142), (138, 96), (186, 82), (222, 34), (262, -20)],
                 [8, 34, 48, 52, 48, 40, 30])
    degrees = 176.0
    while degrees < 368:
        crest, heights = [], []
        # A ridge that points straight at the light would have no dark side, so these turn aside.
        aside = 34 * math.exp(-((degrees - 233) / 26) ** 2) * (1 if degrees > 233 else -1)
        wander = 0.0
        for index in range(7):
            wander += source.uniform(-2.4, 2.4)
            crest.append(crater_place(1.12 + index * 0.125, degrees + aside * index / 6 + wander))
            heights.append((14, 40, 52, 54, 52, 46, 40)[index] * source.uniform(0.88, 1.1))
        add_mountain(crest, heights)
        degrees += source.uniform(15, 20)

    def away_from_roads(place_x: float, place_y: float) -> float:
        lanes = min(distance_to_line((place_x, place_y), line)[0] for line in SPUR_ROADS[1:3])
        return (smooth_step(crater_share(place_x, place_y), 1.04, 1.2) * smooth_step(lanes, 8, 62))

    field.multiply(away_from_roads)
    dark_edge, dark, deep, light_edge, light = field.bands((-0.2, -0.65, -1.3, 0.2, 0.75), 2.3, 220)
    return (svg.group("".join(svg.path(path_data, None, 0, opacity=opacity) for path_data, opacity in (
                (dark_edge, 0.2), (dark, 0.26), (deep, 0.32))), None, fill=SHADE)
            + svg.path(crests, "none", 0, stroke="#efe6d8", stroke_width=1.4, opacity=0.3)
            + svg.group("".join(svg.path(path_data, None, 0, opacity=opacity) for path_data, opacity in (
                (light_edge, 0.11), (light, 0.19))), None, fill="#efe6d8"))


def crater_steps(defs: UnitDefs) -> str:
    """The inner wall and two ledges that step down to the lake. The wall that faces the light is warm and
    bright, the other one throws its shadow on the ledge below."""
    content = ""
    for name, share, roughness, floor, wall in (("wall", 0.875, 0.02, BASALT, 20),
                                                ("upper", 0.745, 0.05, "#4f5156", 18),
                                                ("lower", 0.585, 0.07, "#5d5d61", 15)):
        content += sunken_area(defs, name, svg.smooth_path(ring_outline(share, roughness, name)), floor,
                               ("#8d847a", "#a0978b"), LIGHT, SHADE, wall)
    return content


def ash_lake(defs: UnitDefs) -> str:
    outline = ring_outline(0.41, 0.1, "lake")
    fill = defs.radial("lake", (520, 500), 270, ((0, "#a8a39b"), (0.55, "#94908a"), (1, "#75736f")))
    shore, inside = clipped_shape(defs, "shore", svg.smooth_path(outline))
    drifts = ""
    source = seeded_random(WORLD, "map2", "drifts")
    for index in range(4):
        center_y = 478 + index * 58
        center_x = 490 + source.uniform(-70, 60) + index * 6
        half_length = source.uniform(34, 74)
        bend = source.uniform(4, 11)
        line = [(center_x - half_length, center_y + bend),
                (center_x - half_length * 0.3, center_y - bend * 0.5),
                (center_x + half_length * 0.35, center_y + bend * 0.2),
                (center_x + half_length, center_y - bend)]
        drifts += svg.smooth_path(tapered_stroke(line, (0, 6, 5, 0)))
    drift = defs.shape("drift", svg.path(drifts, None, 0))
    return (svg.group(stroke_layers(shore, ((LIGHT, 11, 0.16), (LIGHT, 3, 0.4))), None, fill="none")
            + svg.group(svg.use(shore, fill=fill)
                        + svg.use(drift, "translate(1.5 3)", fill=SHADE, opacity=0.16)
                        + svg.use(drift, None, fill="#c9c4bb", opacity=0.4)
                        + stroke_layers(shore, ((SHADE, 34, 0.18, 9, 12), (SHADE, 16, 0.36, 5, 7))),
                        None, clip_path=inside, fill="none"))


def lava_cracks(defs: UnitDefs) -> str:
    """The crust of the lake floor has torn open around the cone. The fissures come out from under its foot,
    fork at flat angles, and close to a hair line. The glow in them cools to dark red on the way."""
    source = seeded_random(WORLD, "map2", "fissures")
    outlines = ""

    def split(place: Point, degrees: float, width: float, length: float, fork_side: int = 0) -> None:
        nonlocal outlines
        step_count = max(3, round(length / 19))
        line, turn = [place], degrees
        for index in range(step_count):
            turn = degrees + (turn - degrees) * -0.4 + source.uniform(-15, 15)
            line.append(polar(length / step_count * source.uniform(0.7, 1.3), turn, line[-1]))
        widths = [width * (1 - index / step_count) + 0.4 for index in range(step_count + 1)]
        outlines += svg.polygon_path(tapered_stroke(line, widths))
        if fork_side:
            middle = step_count // 2
            split(line[middle], degrees + fork_side * 38, widths[middle] * 0.8, length * 0.36)

    for degrees, width, length, fork_side in ((20, 6, 88, 1), (76, 5, 62, 0), (121, 7, 132, -1),
                                              (163, 7, 150, -1), (204, 5, 96, 0), (322, 4, 44, 0)):
        split((CONE[0] + 46 * math.cos(math.radians(degrees)), CONE[1]
               + 39 * math.sin(math.radians(degrees))),
              degrees, width, length, fork_side)
    cracks = defs.shape("lava", svg.path(outlines, None, 0))
    heat = defs.radial("heat", CONE, 180, ((0.28, "#ffb858"), (0.42, "#ee6c28"), (0.62, "#a83716"),
                                           (0.85, "#40201a")))
    halo = defs.radial("halo", CONE, 130, ((0.3, EMBER, 0.3), (1, EMBER, 0)))
    return (svg.use(cracks, fill="none", stroke=halo, stroke_width=18)
            + svg.use(cracks, fill=heat, stroke="#33201c", stroke_width=1.6, paint_order="stroke"))


def cinder_cone(defs: UnitDefs) -> str:
    """A small volcano in the lake. The glow in its mouth is the only strong color of the picture."""
    source = seeded_random(WORLD, "map2", "cone")
    foot = irregular_outline(source, CONE, 62, 52, 13, 0.14)
    edge = irregular_outline(source, CONE, 20, 16, 9, 0.12)
    slope = defs.linear("cone", (CONE[0] - 42, CONE[1] - 46), (CONE[0] + 42, CONE[1] + 46), (
        (0, "#9d978f"), (0.36, "#6e6b69"), (0.52, "#3f3e41"), (1, "#1d1d21")))
    fire = defs.radial("fire", (CONE[0] + 2, CONE[1] + 3), 15, (
        (0, "#ffe0a0"), (0.35, EMBER), (0.75, "#9a3516"), (1, "#2a1310")))
    gullies = ""
    for degrees in (78, 121, 166, 214, 281, 335):
        reach, length = source.uniform(0.45, 0.6), source.uniform(0.8, 0.97)
        line = [(CONE[0] + 62 * share * math.cos(math.radians(degrees + bend)),
                 CONE[1] + 52 * share * math.sin(math.radians(degrees + bend)))
                for share, bend in ((reach, 0), (length, source.uniform(-6, 6)))]
        gullies += svg.polygon_path(tapered_stroke(line, (0.3, 4.5)))
    glow = soft_spot(defs, "glow", EMBER, 0.42)
    return (lava_cracks(defs) + cast_shadow(foot, 24, SHADE, 0.5, False) + glow(CONE, 250, 210, 0, 0.36)
            + svg.path(svg.smooth_path(foot), slope) + svg.path(gullies, SHADE, 0, opacity=0.32)
            + svg.path(svg.smooth_path(edge), fire, 1, stroke="#b9b2a8", stroke_width=2.2)
            + glow(CONE, 58))


def lodge(defs: UnitDefs) -> str:
    """The mountain lodge on the upper ledge inside its ring of standing stones. Somebody has left a light
    on: a skylight glows, and a warm patch lies on the ash before the porch."""
    source = seeded_random(WORLD, "map2", "stones")
    places = [polar(43, index * 40 + 12, LODGE) for index in range(9)]
    outlines = "".join(svg.polygon_path(irregular_outline(source, place, 7, 5.4, 6,
                                                          0.2)) for place in places)
    stones = (long_shadows(places, 15, 10, 0.5, SHADE)
              + svg.path(outlines, "#bdb7ad", 0, stroke="#2a2a2e", stroke_width=1))
    roofs = (gable_roof((0, 3), (48, 30), 24, "#31211b", "#a4765a", 12)
             + gable_roof((-12, 11), (24, 19), 114, "#35241d", "#a4765a", 5))
    details = ("M5-5 12-2 9 4 2 1Z", "M-16 1-10 4-12 9-18 6Z")
    chimney = (svg.polygon([(10, -9), (22, -9), (27, 0), (24, 3), (13, 0)], SHADE, 1, opacity=0.5)
               + svg.rect(13, -9, 8, 8, "#a49c91", stroke="#1d1a19", stroke_width=1)
               + svg.circle(17, -5, 2.3, "#17110f"))
    glow = soft_spot(defs, "glow", EMBER, 0.42)
    return (svg.ellipse(*LODGE, 43, 40, "#76706a", opacity=0.55) + stones
            + svg.group(roofs + svg.path("".join(details), "#ffd27a", stroke="#1d1a19", stroke_width=1.2)
                        + chimney, svg.translate(*LODGE) + "scale(1.28)")
            + glow((LODGE[0] - 22, LODGE[1] + 14), 40))


def causeways(defs: UnitDefs) -> str:
    """Banks of rock that carry the two southern lanes from the rim across the first ledge."""
    lines = "".join(svg.smooth_path([start, *line[1:]], False, TENSION) for start, line in (
        ((149, 610), SPUR_ROADS[0]), ((951, 610), SPUR_ROADS[3])))
    bank = defs.shape("bank", svg.path(lines, "none", 0) + svg.path(
        dots([line[1] for line in (SPUR_ROADS[0], SPUR_ROADS[3])]), None, stroke_width=100))
    return stroke_layers(bank, ((SHADE, 40, 0.45, 13, 17), ("#2d2c2d", 40, 1, 6, 8), ("#6d6861", 40, 1)))


def dead_wood(defs: UnitDefs) -> str:
    """Five groups of burned trees. Their shadows are longer than they are."""
    source = seeded_random(WORLD, "map2", "wood")
    trees, trunks = "", []
    for center in ((-27, 8), (0, -15), (24, 9)):
        trees += bare_tree(source, center, source.uniform(11, 14))
        trunks.append(center)
    branches = defs.shape("branches", svg.path(trees, "none", 0))
    grove = defs.shape("grove", (
        long_shadows(trunks, 15, 3, 0.45, SHADE)
        + stroke_layers(branches, ((SHADE, 1.6, 0.38, 9, 12), ("#1c1b1e", 3, 1),
                                   ("#b3aaa0", 1.3, 1)))))
    return "".join(svg.use(grove, svg.translate(*place) + svg.rotate(turn) + svg.scale(size))
                   for place, size, turn in (((60, 286), 0.95, 0), ((196, 172), 1.05, 14),
                                             ((428, 132), 0.95, -8), ((664, 126), 1, 10),
                                             ((1046, 300), 1, 6)))


def ashen_map() -> str:
    """From above: a crater whose rim carries the road, basalt ledges down to a pale lake of ash, and a small
    glowing cone in it. The ring of the rim, the pale lake and the orange mouth have to survive."""
    defs = UnitDefs(WORLD, "map2")
    ground = defs.linear("ground", (60, 0), (1040, 640), ((0, "#77716a"), (0.5, "#645f5a"), (1, "#4c4a4b")))
    source = seeded_random(WORLD, "map2", "scree")
    scree = scattered(source, (110, 230, 880, 460), 16, 20,
                      lambda place_x, place_y: 0.44 < crater_share(place_x, place_y) < 0.56
                      or 0.79 < crater_share(place_x, place_y) < 0.86)
    stones = defs.shape("scree", svg.path(dots(scree[::4]), None, stroke_width=6)
                        + svg.path(dots(scree), None, stroke_width=3))
    haze = soft_spot(defs, "haze", "#e6dccb", 0.2)
    content = (svg.rect(0, 0, 1100, 700, ground) + outer_ridges() + crater_steps(defs)
               + svg.use(stones, "translate(1.6 2.2)", stroke=SHADE, opacity=0.5)
               + svg.use(stones, stroke="#8d877f")
               + ash_lake(defs) + cinder_cone(defs) + lodge(defs) + haze((90, 40), 380, 200, 20)
               + dead_wood(defs)
               + causeways(defs)
               + worn_roads(defs, "map2", RIM_ROAD, SPUR_ROADS, [*NODES.values()], ROAD, 34, reach=58))
    return map_image(content, defs.markup)
