"""The map of the Yule Vale: a valley in the moonlight. The sleigh road winds through the southern
meadow, turns at the frozen river and comes back to the gingerbread village below the fir forest."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp
from ..images import map_image
from ..outline import polar, seeded_random, star_points
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from . import palette
from .ground_textures import Field, periodic_noise
from .region_maps_parts import (LAMP, WORLD, FirPaint, HousePaint, Land, RoadPaint,
                                deep_fir_crown, distance_to_line, drifts, facing_tone, fir_crown,
                                grove, gumdrops, light_string, night_air, on_land, parallel_line,
                                peppermint_tower, piping, planted, road_network, scattered,
                                small_chimney, small_house, small_slopes, small_snowman, soft_spot,
                                sparkles, spot, swept_outline, terrace)

WIDTH, HEIGHT = 1100, 700
SNOW = Ramp("#48607f", "#637f9f", "#8ba4c0")
FROSTED, FOREST = "#4c6f62", "#2a4c39"
SHADOW = "#141c36"
SNOW_CAP = Ramp("#5b6f9c", "#8b9fc6", "#c3d1ea")
TILES = Ramp("#4a2c22", "#74452e", "#99623e")
BRICK = Ramp("#4a2420", "#7d3a33", "#a3524a")
GINGERBREAD, INK = "#a8683c", "#1b1520"
RED, GREEN = "#b8433f", "#3f7f5c"
HOUSE = HousePaint(TILES, SNOW_CAP, INK, SHADOW, GINGERBREAD)
PINK_HOUSE = HOUSE._replace(snow=Ramp("#93607f", "#c48fae", "#e6bdd2"))
FIR = FirPaint(Ramp("#1b4030", "#34704c", "#4d8a5e"), Ramp("#4f7a5c", "#a2beb8", "#e2ecec"),
               "#0e1f20")
SLEIGH_ROAD = RoadPaint("#a9bad2", SHADOW, "#1e1d2a", "#343240", "#4a485a")
BULBS = ("#ff8a68", LAMP, "#8fdcae")

RIVER = [(1012, -30), (1004, 40), (1036, 110), (1078, 190), (1070, 280), (1046, 370), (1070, 452),
         (1058, 540), (984, 616), (930, 668), (884, 730)]
SQUARE = (432, 338)
FARM = (120, 270)
# From the last marker into the forest.
WOOD_ROAD = [(400, 160), (330, 120), (262, 96), (180, 20), (150, -30)]
# Open snow between the trees: center and radius.
GLADES = (((590, 74), 60), ((850, 80), 54), ((90, 130), 50), ((330, 60), 40))


def yule_vale_map() -> str:
    defs = UnitDefs(WORLD, "map0")
    nodes = region_node_positions(WORLDS[WORLD], 0)
    places = list(nodes.values())
    road = [(-30, 628), *(nodes["level", level] for level in range(1, 13))]
    spurs = {level: [nodes["level", level], nodes["progressive", level]] for level in (1, 5, 9, 12)}
    grain = seeded_random(WORLD, "map0", "grain")
    content = (land(defs, places) + sparkles(defs, grain, WIDTH, HEIGHT, "#dce6fb", 0.55)
               + river(defs) + lanes(defs) + lamplight(defs) + roads(defs, road, spurs, places)
               + bridge() + forest(defs, places, road) + meadow(defs) + village(defs)
               + night_air(defs, WIDTH, HEIGHT))
    return map_image(content, defs.markup)


# Land

def valley_height(nodes: list[Point]) -> Field:
    """0 on the valley floor and higher toward the north and the corners. Every level marker lies
    on low ground."""
    source = seeded_random(WORLD, "map0", "height")
    swell = periodic_noise(source, 1200, 1.5, 5)

    def height(left: float, top: float) -> float:
        north = max(0.0, 1 - top / 270) * 1.25
        west = max(0.0, 1 - math.hypot(left + 40, (top - 250) * 0.8) / 210) * 0.8
        south_east = max(0.0, 1 - math.hypot(left - 1130, top - 700) / 160) * 1.5
        rise = max(north + west, south_east) + 0.13 * swell(left, top)
        clearing = max(math.exp(-(math.dist((left, top), node) / 88) ** 2)
                       for node in [*nodes, SQUARE])
        glade = max(math.exp(-(math.dist((left, top), center) / radius) ** 2)
                    for center, radius in GLADES)
        return rise - 0.9 * clearing - 0.5 * glade

    return height


def land(defs: UnitDefs, nodes: list[Point]) -> str:
    ground = Land(WIDTH, HEIGHT, valley_height(nodes))
    waves = drifts(defs, ("#c3d3e4", 0.5), ("#24344c", 0.36), (
        (700, 214, 130, -8), (770, 418, 112, -14), (330, 504, 90, -12), (150, 668, 124, -6),
        (390, 672, -100, 4), (790, 646, 118, -14)))
    base = defs.linear("snow", (150, 0), (900, 700), ((0, SNOW.light), (0.5, SNOW.mid),
                                                      (1, SNOW.shadow)))
    return (svg.rect(0, 0, WIDTH, HEIGHT, base) + waves
            + on_land(terrace(defs, "sage", ground.above(0.3), FROSTED, "#a9c4b4", SHADOW, 4)
                      + terrace(defs, "moss", ground.above(0.6), FOREST, "#7fae8c", SHADOW, 6)))


def river(defs: UnitDefs) -> str:
    """Black ice between lumpy banks of snow, with streaks of blown snow and a few cracks on it."""
    bed = defs.shape("bed", svg.path(svg.smooth_path(RIVER, False), None, 0))
    ice = defs.linear("ice", (980, 0), (1080, 700), ((0, "#47708f"), (0.5, "#30557a"),
                                                     (1, "#26456a")))

    def layer(width: float, color: str, shift: str | None = None, **attributes: object) -> str:
        return svg.use(bed, shift, stroke_width=width, stroke=color, **attributes)

    cracks = ("M985 44l22 14 12 32 24 12M1062 200l14 24-6 30M1032 400l24 10 14 30-8 28"
              "M1066 520l-26 20-12 34-30 10")
    return svg.group(
        layer(56, SHADOW, "translate(3 4)", opacity=0.6) + layer(54, "#b3c4da")
        + layer(62, "#b3c4da", stroke_dasharray="0 29 0 43 0 24 0 37") + layer(45, "#152544")
        + layer(40, ice, "translate(1.8 2.4)")
        + layer(4, "#a9bcdc", "translate(8 5)", opacity=0.4, stroke_dasharray="34 62 14 90")
        + svg.path(cracks, None, 0, stroke="#c3dcee", stroke_width=1, opacity=0.6),
        None, fill="none")


# Roads

def lanes(defs: UnitDefs) -> str:
    """Trodden snow between the houses. Every lane leads from door to door and ends at the road."""
    ways = defs.shape("lanes", svg.path(
        "M540 250Q470 276 432 338Q400 392 350 398Q250 410 225 545M432 338Q428 250 400 160"
        "M432 338Q500 366 545 384T640 430M382 318L418 336M268 316Q260 380 290 420M356 254L418 236"
        "M322 368L336 400M400 424L386 390M314 444L300 412M246 398L262 446"
        "M126 286Q104 380 150 450M96 268L124 300M152 296L124 312", "none", 0))
    return (svg.use(ways, "translate(-.8-1.2)", stroke="#a9b8cc", stroke_width=13, opacity=0.6)
            + svg.use(ways, stroke="#4c5668", stroke_width=9.5)
            + svg.use(ways, stroke="#343c50", stroke_width=3, stroke_dasharray="1 7 2 5"))


def lamplight(defs: UnitDefs) -> str:
    """Warm light on the snow of the village and of the farm. It lies below the roads, where the
    level labels need an even ground."""
    warm = soft_spot(defs, "warm", "#ffae4a", 0.68)
    return spot(warm, (396, 356), 280, 200) + spot(warm, FARM, 110, 84)


def roads(defs: UnitDefs, road: list[Point], spurs: dict[int, list[Point]],
          nodes: list[Point]) -> str:
    crossing = [*spurs[9], (1070, 288), (1130, 262)]
    lines = [(road, 27), *((line, 18) for line in (spurs[1], spurs[5], crossing,
                                                   [spurs[12][0], *WOOD_ROAD]))]
    return road_network(defs, seeded_random(WORLD, "map0", "road"), lines, nodes, SLEIGH_ROAD)


def bridge() -> str:
    """Planks over the ice, with a rail on both sides and snow on the rails."""
    markup = (svg.rect(-30, -11, 60, 22, SHADOW, 2, opacity=0.6, transform="translate(3 6)")
              + svg.rect(-30, -10, 60, 20, "#6b4a35", 1)
              + svg.path("M-27 0H30", None, stroke="#3a2824", stroke_width=19,
                         stroke_dasharray="1.2 5", stroke_linecap="butt")
              + svg.path("M-31-11H31M-31 11H31", None, stroke="#b4c4e2", stroke_width=3.4))
    return svg.group(markup, "translate(1069 285)rotate(-12)")


# Trees

def forest(defs: UnitDefs, nodes: list[Point], road: list[Point]) -> str:
    """Dark crowns deep in the wood, and snowy firs of three sizes along its edge."""
    source = seeded_random(WORLD, "map0", "trees")
    height = valley_height(nodes)
    fir, deep_fir = fir_crown(defs, source, FIR), deep_fir_crown(defs, FIR)
    thicket = grove(defs, "g", source, [deep_fir], 12, 48, (1.5, 2.1, 2.7))

    def is_free(center: Point, reach: float) -> bool:
        return (min(math.dist(center, node) for node in nodes) > 50 + reach
                and distance_to_line(center, road) > 20 + reach
                and distance_to_line(center, RIVER) > 26 + reach
                and distance_to_line(center, WOOD_ROAD) > 14 + reach
                and math.dist(center, FARM) > 44 + reach
                and all(math.dist(center, glade) > radius * 0.8 + reach * 0.6
                        for glade, radius in GLADES))

    deep = scattered(source, 22, WIDTH, HEIGHT,
                     lambda center: 44 * (height(*center) > 0.95 and is_free(center, 38)))
    edge = scattered(source, 24, WIDTH, HEIGHT, lambda center: is_free(center, 16) and (
        height(*center) > 0.68 and source.choice((12, 18, 26))) or 0)
    edge = [tree for tree in edge if all(math.dist(tree[0], other) > 50 for other, _reach in deep)]
    lonely = [((172, 674), 18), ((716, 238), 17), ((742, 256), 11), ((850, 442), 18),
              ((664, 668), 24), ((700, 686), 14), ((596, 268), 11)]
    return ("".join(svg.use(thicket, svg.translate(*map(round, center)))
                    for center, _reach in deep)
            + planted(source, [fir], [*edge, *lonely], (1.1, 1.8, 2.6)))


# Houses and people

def meadow(defs: UnitDefs) -> str:
    """A fenced field under snow, and a snowman whose builders left their sledge."""
    fence = defs.shape("fence", svg.path("M426 694L416 640 556 622 572 684", "none", 0))
    track = [(208, 622), (244, 660), (300, 668), (346, 652)]
    runners = "".join(svg.smooth_path(parallel_line(track, side), False) for side in (-4, 4))
    sledge = (svg.path("M-9 0H11", None, stroke=SHADOW, stroke_width=12, opacity=0.5)
              + svg.path("M-11-5H8Q13-4 13 0T8 5H-11", "none", stroke=RED, stroke_width=2)
              + svg.path("M-9-2.4H8M-9 0H8M-9 2.4H8", None, stroke="#c08a5a", stroke_width=1.9))
    posts = {"stroke_width": 4.8, "stroke_dasharray": "0 22"}
    return (svg.use(fence, "translate(3 4)", stroke=SHADOW, stroke_width=3, opacity=0.4)
            + svg.use(fence, stroke="#8a5a40", stroke_width=1.8)
            + svg.use(fence, stroke="#dfe6f4", **posts)
            + svg.use(fence, stroke=RED, stroke_dashoffset=-11, **posts)
            + svg.path(runners, "none", 0, stroke="#34436c", stroke_width=1.6, opacity=0.8)
            + svg.group(sledge, "translate(352 650)rotate(-24)")
            + svg.group(small_snowman(SNOW_CAP, SHADOW), "translate(296 636)"))


def village(defs: UnitDefs) -> str:
    """Gingerbread houses around a square with a lit tree, a church, and a farm apart."""
    source = seeded_random(WORLD, "map0", "village")
    slopes, pink = small_slopes(defs, source, HOUSE, PINK_HOUSE)
    stack = defs.shape("stack", small_chimney(HOUSE, BRICK))
    kinds = [small_house(defs, f"h{index}", icing, stack, size, degrees, place, HOUSE, trim)
             for index, (icing, size, degrees, place, trim) in enumerate((
                 (slopes, (52, 34), 12, 0.24, piping(defs, RED)),
                 (slopes, (42, 30), 82, -0.22, gumdrops((RED, "#e0b040"))),
                 (slopes, (46, 32), 130, 0.2, piping(defs, GREEN)),
                 (pink, (38, 28), -14, 0.22, "")))]
    houses = ((0, (362, 300)), (3, (268, 306)), (3, (330, 238)), (1, (306, 354)), (2, (410, 444)),
              (0, (318, 464)), (1, (236, 380)), (3, (84, 254)), (1, (166, 284)))
    mint = peppermint_tower(defs, HOUSE, RED, "#c9cfe4")
    return ("".join(svg.use(kinds[kind], svg.translate(*center)) for kind, center in houses)
            + svg.use(mint, "translate(536 336)scale(.44)") + church(defs, slopes, stack)
            + lit_tree(defs))


def church(defs: UnitDefs, slopes: tuple[str, str], stack: str) -> str:
    """A long nave and a square tower whose steep roof ends in a gold ball."""
    center, degrees = (484, 408), 24
    nave = small_house(defs, "nave", slopes, stack, (58, 30), degrees, -0.3, HOUSE, height=17)
    tower = polar(36, degrees, center)
    corners = [polar(17, degrees + 45 + 90 * index, tower) for index in range(4)]
    steeple = svg.polygon(corners, SNOW_CAP.light, 1) + "".join(
        svg.polygon([tower, corners[index], corners[(index + 1) % 4]],
                    facing_tone(SNOW_CAP, degrees + 90 + 90 * index), 1) for index in (0, 3))
    return (svg.polygon(swept_outline(corners, 46), SHADOW, 0, opacity=0.5)
            + svg.use(nave, svg.translate(*center))
            + svg.polygon(corners, INK, 1, stroke=INK, stroke_width=6)
            + svg.polygon(corners, None, 1, stroke=GINGERBREAD, stroke_width=3) + steeple
            + svg.circle(*tower, 3, palette.GOLD.mid)
            + svg.circle(tower[0] - 0.8, tower[1] - 1, 1.1, palette.GOLD.light))


def lit_tree(defs: UnitDefs) -> str:
    """The tree on the square, with a spiral of lights and a star."""
    spiral = [polar(22 - 1.7 * step, 62 * step) for step in range(11)]
    return svg.group(svg.use(defs.prefix + "fir", "scale(2.6)")
                     + light_string(defs, "lights", svg.smooth_path(spiral, False), 7, 3,
                                    BULBS, None)
                     + svg.polygon(star_points((0, 0), 7.5, 3.2, 5, -90), palette.GOLD.light, 1,
                                   stroke=palette.GOLD.shadow, stroke_width=0.8),
                     svg.translate(*SQUARE))
