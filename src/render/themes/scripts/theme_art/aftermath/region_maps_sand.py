"""The map of Sand and Regret: the coast of a sea that has dried up. The road zigzags between the dunes."""

from __future__ import annotations

from .. import svg
from ..images import map_image
from ..outline import polar, rounded_path, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from .region_maps_parts import (WORLD, cast_shadow, crack_network, distance_to_line, dots, dune_shapes,
                                gable_roof, smooth_step, soft_spot, stroke_layers,
                                sunken_area, turned)
from .region_maps_roads import RoadTones, worn_roads

NODES = region_node_positions(WORLDS[WORLD], 1)
SHADE = "#210"
LIGHT = "#fe9"
ROAD = RoadTones(SHADE, "#e6cf9e", "#4e463c", "#5a5145")

COAST: tuple[Point, ...] = ((-30, 92), (60, 112), (150, 84), (228, 74), (306, 88), (366, 134), (440, 166),
                            (516, 138), (560, 92), (622, 78), (684, 98), (724, 150), (790, 172), (850, 142),
                            (890, 92), (952, 74), (1020, 90), (1070, 124), (1130, 110))
BOAT: Point = (446, 74)


def zigzag_road() -> list[Point]:
    """The road through all levels. At each of the hairpins it swings out around the end of a dune."""
    places: list[Point] = [(-30, 664), (56, 622)]
    for level in range(1, 13):
        place_x, place_y = NODES["level", level]
        turn = {3: 1, 7: 1, 11: 1, 5: -1, 9: -1}.get(level)
        if turn:
            places += [(place_x - 25, place_y + turn * 30), (place_x, place_y),
                       (place_x + 25, place_y + turn * 30)]
        else:
            places.append((place_x, place_y))
    return [*places, (1080, 262), (1130, 220)]


MAIN_ROAD = zigzag_road()
LANES: list[list[Point]] = [
    [NODES["level", 1], NODES["progressive", 1], (226, 720)],
    [NODES["level", 5], NODES["progressive", 5], (290, 720)],
    [NODES["level", 9], NODES["progressive", 9], (906, 720)],
    [NODES["level", 12], NODES["progressive", 12], (1046, 600), (1130, 640)]]


def dried_sea(defs: UnitDefs) -> str:
    """The basin. Each paler band is a shore the water stayed at for a while."""
    outline = svg.smooth_path([*COAST, (1130, -30), (-30, -30)], tension=0.9)
    source = seeded_random(WORLD, "map1", "salt")
    identifier = defs.prefix + "sea-outline"
    shores = "".join(svg.use(identifier, stroke=color, stroke_width=width, opacity=opacity)
                     for color, width, opacity in (
        ("#eee4c4", 148, 0.1), ("#eee4c4", 104, 0.1), ("#2a2114", 62, 0.12)))

    def salt_share(place_x: float, place_y: float) -> float:
        return smooth_step(distance_to_line((place_x, place_y), COAST)[0], 58, 74)

    plates = defs.shape("salt", svg.path(crack_network(source, (0, 8, 1100, 100), 50, salt_share),
                                         "none", 0))
    floor = defs.linear("floor", (0, 0), (0, 170), ((0, "#b3a98a"), (0.6, "#a0947a"), (1, "#8f8164")))
    content = shores + stroke_layers(plates, ((SHADE, 1.1, 0.35), ("#dcd2b4", 0.7, 0.4, 0.9, 1.1)))
    return sunken_area(defs, "sea", outline, floor, ("#6b5636", "#c4a873"), LIGHT, SHADE, 10, content)


def stranded_trawler(defs: UnitDefs) -> str:
    """A rusty fishing boat on the sea floor, seen from above: bow, planked deck, wheelhouse, open hold."""
    hull = [(66, 0), (50, -10), (28, -17), (-6, -19), (-44, -17), (-60, -11), (-60, 11), (-44, 17),
            (-6, 19), (28, 17), (50, 10)]
    deck = [(place_x * 0.9 - 1, place_y * 0.8) for place_x, place_y in hull]
    turn = 24
    planks = defs.linear("planks", (0, -2.6), (0, 2.6), ((0, SHADE, 0.45), (0.12, LIGHT, 0.12),
                                                         (0.8, LIGHT, 0), (1, SHADE, 0.45)),
                         "repeat")
    body = (svg.path(svg.smooth_path(hull, tension=0.8), "#9c4f30", 0, stroke=SHADE, stroke_width=2)
            + svg.path("M62-3 48-12 28-18-6-19.6-44-17.6-60-11.5", "none", 1, stroke="#e59a6c",
                       stroke_width=1.6)
            + svg.path(svg.smooth_path(deck, tension=0.8), "#a58b66", 0, stroke="#2b1c12", stroke_width=1.2)
            + svg.path(svg.smooth_path(deck, tension=0.8), planks, 0)
            + svg.rect(2, -7, 20, 14, "#17100b", 1.5, stroke="#a08863", stroke_width=2)
            + svg.rect(-42, -11, 30, 22, "#a99c86", 2, stroke=SHADE, stroke_width=1.4)
            + svg.path("M-41.4-10.4H-12.6V-4H-41.4Z", "#c9bda6")
            + svg.path("M-13-9V9", "none", stroke="#3b4a50", stroke_width=2.6)
            + svg.circle(-31, 2, 4.6, "#6b3a24", stroke=SHADE, stroke_width=1.2)
            + svg.line(26, 0, -10, 0, "#33241a", 2.4))
    return (cast_shadow(turned(hull, BOAT, turn), 17, SHADE, 0.6)
            + svg.group(body, svg.translate(*BOAT) + svg.rotate(turn)))


def old_jetty(defs: UnitDefs) -> str:
    """Planks that lead out into a sea without water, with a rowing boat at the end."""
    rows = [(791 + index * 0.5 + (index * 7 % 3) * 0.7,
             166 - index * 5.1) for index in range(25) if index not in (11, 12, 19)]
    boards = defs.shape("jetty", svg.path("".join(f"M{svg.numbers(place, 1)}h15" for place in rows), "none",
                                          1))
    skiff = [(17, 0), (8, -6), (-13, -5.5), (-16, 0), (-13, 5.5), (8, 6)]
    boat = (svg.path(svg.smooth_path(skiff), "#2a1d13", 1, stroke="#8f7a58", stroke_width=2)
            + svg.path("M-6-5V5M3-5.5V5.5", "none", stroke="#8f7a58", stroke_width=2.4))
    return (stroke_layers(boards, ((SHADE, 4.6, 0.45, 7, 9), (SHADE, 4.4, 1), ("#85704f", 2.8, 1)))
            + svg.ellipse(840, 57, 17, 7, SHADE, opacity=0.5, transform="rotate(-38 840 57)")
            + svg.group(boat, "translate(834 50)rotate(-38)"))


# Middle, length share, height share, turn, and which of the three shapes.
DUNES: tuple[tuple[Point, float, float, float, int], ...] = (
    ((84, 214), 0.86, 1.1, -27, 0), ((58, 322), 0.74, 1, -31, 1), ((40, 446), 0.56, 0.9, -29, 2),
    ((446, 232), 0.8, 1.1, -28, 1), ((440, 338), 0.38, 0.62, -26, 2),
    ((608, 292), 0.3, 0.5, -29, 0), ((784, 236), 0.82, 1.1, -27, 2), ((779, 348), 0.38, 0.62, -30, 0),
    ((950, 312), 0.32, 0.55, -28, 1), ((938, 452), 0.62, 0.9, -30, 0),
    ((1122, 366), 0.46, 0.9, -28, 1), ((1106, 214), 0.4, 0.8, -26, 2))


def dunes(defs: UnitDefs) -> str:
    """Long ridges of sand across the wind, which blows from the north-west. The road lies between them."""
    shapes = dune_shapes(defs, "#fbe6b4", SHADE)
    return "".join(svg.use(shapes[kind], svg.translate(*middle) + svg.rotate(turn)
                           + svg.scale(length, height))
                   for middle, length, height, turn, kind in DUNES)


def car_wreck(defs: UnitDefs) -> str:
    """The body takes its paint from svg.use. The nose points to +X."""
    return defs.shape("car", (
        svg.rect(-11.4, -2.4, 18, 9, SHADE, 2.5, opacity=0.45)
        + svg.rect(-9, -4.4, 18, 8.8, None, 2.6, stroke=SHADE, stroke_width=1)
        + svg.rect(-4.6, -3.7, 9.4, 7.4, "#1d211f", 1.6) + svg.rect(-3, -3.2, 5.6, 6.4, None, 1)
        + svg.path("M-7.6-3.7H8M-2.6-2.8H2", "none", stroke=LIGHT, stroke_width=0.6, opacity=0.6)))


def motel(defs: UnitDefs) -> str:
    """Two long roofs around a yard, a swimming pool that holds only sand, one guest who never left, and an
    arrow on a tall mast that still points to the vacancies."""
    lot = [(188, 388), (350, 374), (364, 496), (202, 512)]
    pool = [(262, 440), (284, 428), (310, 432), (326, 448), (322, 468), (302, 474), (286, 464), (268, 470),
            (252, 460)]
    corners = [(0, 0), (140, 0), (140, 25), (25, 25), (25, 114), (0, 114), (12.5, 101), (12.5, 12.5),
               (127, 12.5)]
    places = turned(corners, (196, 391), -5.2)
    outline = defs.shape("roof", svg.polygon(places[:6], None, 1))
    # Six slopes around one ridge that turns the corner.
    slopes = (((0, 1, 8, 7), "#d98261"), ((0, 5, 6, 7), "#c8704f"), ((1, 2, 8), "#a05a40"),
              ((4, 5, 6), "#8e4c36"), ((3, 4, 6, 7), "#83432e"), ((2, 3, 7, 8), "#6f3625"))
    roofs = (svg.use(outline, "translate(4 5)", fill=SHADE, opacity=0.4)
             + svg.use(outline, "translate(8 11)", fill=SHADE, opacity=0.4)
             + svg.use(outline, stroke=SHADE, stroke_width=2)
             + "".join(svg.polygon([places[index] for index in face], tone, 1) for face, tone in slopes)
             + svg.polyline(places[6:], "#f0ab88", 1, 1, opacity=0.7))
    basin = sunken_area(defs, "pool", svg.smooth_path(pool), "#5f9a97", ("#cfd8c4", "#8fb9b2"), "#fff3d6",
                        SHADE, 4, svg.path("M256 476Q276 448 300 462T330 446V486H256Z", "#c4a873", 0)
                        + svg.path("M284 426 290 440 284 448 294 458", "none", 0, stroke="#1f3533",
                                   stroke_width=1.4), "none")
    vents = defs.shape("vents", svg.path("M240 402h0M306 396h0M213 446h0", "none", 0))
    # The sign is a thin upright panel. Its long shadow is the arrow itself, laid on the ground.
    foot, along = (286, 546), polar(1, -58)
    arrow_shape = [(27, 34), (9, 20), (9, 28), (-26, 28), (-20, 34), (-26, 40), (9, 40), (9, 48)]
    arrow = [(foot[0] + along[0] * reach + 0.6 * height, foot[1] + along[1] * reach + 0.8 * height)
             for reach, height in arrow_shape]
    ends = [(foot[0] + along[0] * reach, foot[1] + along[1] * reach) for reach in (-26, 27)]
    sign = (svg.line(*foot, foot[0] + 18, foot[1] + 24, SHADE, 3.4, 0, opacity=0.5)
            + svg.polygon(arrow, SHADE, 0, opacity=0.5)
            + svg.line(*ends[0], *ends[1], SHADE, 8.5, 0) + svg.line(*ends[0], *ends[1], "#4fc0b4", 5.6, 0)
            + svg.line(*ends[0], *ends[1], "#ffe9b0", 2.8, 0, stroke_dasharray="0 6.6"))
    site = (svg.path(rounded_path(lot, 9), "#5a4f3f", 0, stroke=ROAD.edge, stroke_width=1.6,
                     stroke_opacity=0.6)
            + svg.path(svg.smooth_path(pool), "none", 0, stroke="#cbbd9e", stroke_width=9)
            + basin + svg.path("M244 432l7-3M247 440l7-3", "none", 0,
                               stroke="#f0cba8", stroke_width=3)
            + svg.use(car_wreck(defs), "translate(341 412)rotate(170)", fill="#8d9a86") + roofs
            + stroke_layers(vents, (("#b5ad9a", 6, 1), ("#2a241d", 2.4, 1))))
    return svg.group(site, "translate(5 15)") + sign


def drive_in(defs: UnitDefs) -> str:
    """A fan of parking rows in front of a screen that stands on posts. The last show never ended."""
    middle: Point = (610, 366)
    rows = "".join(svg.smooth_path([polar(radius, degrees, middle) for degrees in range(34, 147, 28)],
                                   False) for radius in (66, 94, 122))
    mounds = defs.shape("rows", svg.path(rows, "none", 0))
    cars = "".join(svg.use(car_wreck(defs), svg.translate(*polar(radius, degrees, middle))
                           + svg.rotate(degrees - 180), fill=tone)
                   for radius, degrees, tone in ((80, 58, "#b5583f"), (108, 112, "#6f999b"),
                                                 (108, 80, "#b8ab7c"),
                                                 (136, 52, "#8d8468")))
    fan = svg.smooth_path([(572, 390), (648, 390), (724, 440), (700, 478), (610, 504), (520, 478),
                           (496, 440)], tension=0.7)
    # The screen stands upright, so from above it is a thin line. Its height lies in the long shadow, with
    # light between the legs.
    left, right, top = 566, 654, 378
    legs = "".join(f"M{place} {top}l13 18" for place in range(left + 5, right, 26))
    panel = [(left + 12, top + 16), (right + 12, top + 16), (right + 38, top + 50), (left + 38, top + 50)]
    return (svg.path(fan, "#6a5a3e", 0, opacity=0.75)
            + stroke_layers(mounds, ((SHADE, 5, 0.35, 1.5, 2.5), ("#b79d6c", 4, 0.8)))
            + svg.path(legs, "none", 0, stroke=SHADE, stroke_width=3, opacity=0.5)
            + svg.polygon(panel, SHADE, 0, opacity=0.5)
            + svg.path("".join(f"M{place} {top}v-9" for place in range(left + 5, right, 26)),
                       "none", 0, stroke="#3a3025", stroke_width=2.6)
            + svg.line(left, top, right, top, SHADE, 7, 0)
            + svg.line(left, top, right, top, "#f3e8cc", 4, 0)
            + gable_roof((610, 440), (18, 14), 0, "#5b5043", "#b3a68b", 6) + cars)


def crop_circle(defs: UnitDefs) -> str:
    """A field that a turning sprinkler once watered. Its arm is still there."""
    center: Point = (560, 660)
    rings = defs.radial("rings", center, 9, ((0, SHADE, 0.18), (0.5, SHADE, 0), (0.75, "#d8d68a", 0.12),
                                             (1, SHADE, 0.18)), spread="repeat")
    arm_x, arm_y = polar(63, 252, center)
    return (svg.circle(*center, 66, "#656b3c", stroke="#c0a970", stroke_width=3, stroke_opacity=0.4)
            + svg.circle(*center, 66, rings)
            + svg.line(center[0] + 3, center[1] + 4, arm_x + 3, arm_y + 4, SHADE, 4, 0, opacity=0.4)
            + svg.line(*center, arm_x, arm_y, "#cfcab6", 2, 0)
            + svg.line(*center, arm_x, arm_y, SHADE, 4, 0, stroke_dasharray="0 14")
            + svg.circle(*center, 4, "#cfcab6", stroke=SHADE, stroke_width=1.2))


def scrub(defs: UnitDefs) -> str:
    """Creosote bushes. They keep close together, large ones in the middle, and leave the sand between the
    clumps bare."""
    source = seeded_random(WORLD, "map1", "scrub")
    sizes: dict[int, list[Point]] = {19: [], 13: [], 8: []}
    for center in ((26, 556), (118, 676), (424, 640), (700, 640), (690, 556), (804, 676),
                   (968, 596), (1098, 566)):
        turn = source.uniform(0, 360)
        for index in range(source.randint(5, 8)):
            width = 19 if index < source.randint(1, 3) else 13 if index < 4 else 8
            offset_x, offset_y = polar(index * 5 + source.uniform(0, 7), turn + index * 137)
            sizes[width].append((center[0] + 1.35 * offset_x, center[1] + offset_y))
    bushes = defs.shape("bushes", "".join(svg.path(dots(places), None, 0, stroke_width=width)
                                          for width, places in sizes.items()))
    tops = [(place_x - width * 0.14, place_y - width * 0.17) for width in (19, 13)
            for place_x, place_y in sizes[width]]
    return (svg.use(bushes, "translate(4 6)", stroke=SHADE, opacity=0.35)
            + svg.use(bushes, stroke="#4a5030")
            + svg.path(dots(tops), "none", 0, stroke="#7d8350", stroke_width=6))


def sand_map() -> str:
    """From above: the pale floor of a dried sea along the top with a boat on it, dunes, a zigzag road, a motel
    with an empty pool, a drive-in cinema, and olive scrub below."""
    defs = UnitDefs(WORLD, "map1")
    ground = defs.linear("ground", (60, 60), (560, 760),
                         ((0, "#ae9160"), (0.62, "#a08355"), (1, "#7f7347")))
    green = soft_spot(defs, "green", "#5f6639", 0.7, 0.6)
    content = (svg.rect(0, 0, 1100, 700, ground)
               + green((240, 700), 360, 130) + green((740, 710), 480, 140)
               + dunes(defs) + dried_sea(defs) + old_jetty(defs) + stranded_trawler(defs)
               + crop_circle(defs) + scrub(defs) + drive_in(defs) + motel(defs)
               + worn_roads(defs, "map1", MAIN_ROAD, LANES, [*NODES.values()], ROAD))
    return map_image(content, defs.markup)
