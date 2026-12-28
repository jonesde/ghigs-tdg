"""The background of the main menu: a village under snow at night, seen from above. The houses keep
to the left edge and the corners, a frozen pond lies at the lower right, and a sleigh has just left
the ground."""

from __future__ import annotations

from random import Random
from typing import Any

from .. import svg
from ..color import Ramp
from ..images import menu_image
from ..outline import polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from . import palette
from .region_maps_parts import (BROKEN_DRIFT, LAMP, LONG_DRIFT, WORLD, FirPaint, HousePaint,
                                chimney, clipped_outline, drifts, facing_strength, fir_crown,
                                light_string, parallel_line, peppermint_tower, planted, rectangle,
                                snow_cover, snowman, soft_spot, sparkles, spot, swept_outline,
                                turned)

WIDTH, HEIGHT = 1600, 900
SNOW = Ramp("#44568a", "#586da4", "#6f86bd")
SHADOW, INK = "#141d40", "#1b1520"
SNOW_CAP = Ramp("#6078b0", "#92a6d2", "#c6d4ee")
TILES = Ramp("#4c2d22", "#7c4a34", "#a26a45")
BRICK = Ramp("#4a2420", "#84403a", "#a95a50")
GINGERBREAD = "#a8683c"
HOUSE = HousePaint(TILES, SNOW_CAP, INK, SHADOW, GINGERBREAD)
FIR = FirPaint(Ramp("#1a3a37", "#2f5f52", "#4a7a69"), Ramp("#5f78a8", "#8aa0c8", "#c0cfea"),
               "#0e1830")
BULBS = ("#ff8f63", LAMP, "#8fdcae")
ICING, RED, GOLD = palette.ICING, palette.PEPPERMINT, palette.GOLD
PLAIN, PINK, MINT = "#b9c9e8", "#dba6c0", "#a5d3c6"

# Center, length and width, direction of the ridge, place of the chimney along it, and icing.
HOUSES = (((92, 92), (216, 132), 9, 0.24, PLAIN), ((66, 318), (190, 124), 81, -0.2, PINK),
          ((250, 246), (150, 104), -12, 0.22, MINT),
          ((206, 470), (176, 116), 14, -0.26, PLAIN), ((58, 640), (196, 128), 96, 0.2, MINT),
          ((226, 742), (150, 108), 74, 0.24, PINK), ((108, 880), (206, 126), -6, 0.25, PLAIN),
          ((474, 26), (190, 116), -7, 0.26, PINK), ((1546, 92), (190, 124), 78, -0.22, PLAIN),
          ((1572, 420), (170, 116), 100, 0.22, MINT))
TOWER = (352, 92)
POND = [(1214, 762), (1250, 700), (1330, 676), (1392, 660), (1456, 690), (1504, 744), (1476, 818),
        (1402, 838), (1330, 870), (1262, 838)]
TRACK = [(520, 930), (566, 800), (690, 676), (850, 580), (1000, 488), (1122, 388)]
SLEIGH = (1216, 330)


def build() -> dict[str, Any] | None:
    return {"menuBackground": night_village()}


def night_village() -> str:
    defs = UnitDefs(WORLD, "menu")
    source = seeded_random(WORLD, "menu")
    content = (snowfield(defs, source) + sleigh_track(defs, source) + pond(defs)
               + village(defs, source) + trees(defs, source)
               + svg.group(snowman(SNOW_CAP, SHADOW, INK), "translate(1166 742)")
               + flying_sleigh(defs) + night_air(defs))
    return menu_image(content, defs.markup)


# Snow and ice

def snowfield(defs: UnitDefs, source: Random) -> str:
    """Open snow under the moon. The crests of the drifts keep out of the middle."""
    base = defs.linear("snow", (300, 0), (1300, 900), ((0, SNOW.light), (0.5, SNOW.mid),
                                                       (1, SNOW.shadow)))
    waves = drifts(defs, ("#b4c8f2", 0.5), ("#24346a", 0.36), (
        (640, 176, 150, -12), (930, 92, 190, -8), (1240, 130, -120, 10), (500, 330, -110, -6),
        (440, 640, 100, -20), (820, 790, 180, -12), (1080, 850, -110, 2), (1330, 560, -120, 12)),
                   (LONG_DRIFT, BROKEN_DRIFT))
    return (svg.rect(0, 0, WIDTH, HEIGHT, base) + waves
            + sparkles(defs, source, WIDTH, HEIGHT, "#eef3ff", 0.6))


def sleigh_track(defs: UnitDefs, source: Random) -> str:
    """Two runners and the hoof prints between them. They run out where the sleigh took off, in a
    spray of snow."""
    fade = defs.linear("fade", (950, 520), (1112, 396), ((0, "#33437a", 0.85), (1, "#33437a", 0)))
    ridge = defs.linear("furrow", (950, 520), (1112, 396), ((0, "#b4c8f2", 0.6), (1, "#b4c8f2", 0)))
    runners = defs.shape("runners", svg.path("".join(svg.smooth_path(tapered_stroke(
        parallel_line(TRACK, side), (4.4, 4.2, 4, 3.6, 3, 0.4))) for side in (-15, 15)), None, 0))
    hooves = "".join(svg.smooth_path(parallel_line(TRACK, side), False) for side in (-5, 6))
    flecks = [polar(source.uniform(6, 74), source.uniform(-74, 12), (1086, 410))
              for _fleck in range(14)]
    spray = "".join(f"M{svg.numbers(fleck, 0)}h1" for fleck in flecks)
    return (svg.use(runners, "translate(1.4 2)", fill=ridge) + svg.use(runners, fill=fade)
            + svg.path(hooves, "none", 0, stroke=fade, stroke_width=4, stroke_dasharray="1 13 1 19")
            + svg.path(spray, None, 0, stroke="#e2eafc", stroke_width=3.4, opacity=0.8))


def pond(defs: UnitDefs) -> str:
    """Black ice in a lumpy bank of snow, with broken moonlight, cracks and the loops of skaters. A
    bench stands on the shore."""
    outline, clip = clipped_outline(defs, "pond", svg.smooth_path(POND))
    ice = defs.linear("ice", (1240, 680), (1470, 850), ((0, "#5688ae"), (0.45, "#365f8c"),
                                                        (1, "#24426c")))
    loops = ("M1262 770C1290 706 1376 716 1382 760S1300 826 1290 784 1372 712 1424 726 1470 776"
             " 1430 800 1352 796 1340 768")
    bench = (svg.path("M4 6H34", None, stroke=SHADOW, stroke_width=15, opacity=0.45)
             + svg.rect(-2, -7, 38, 14, "#9a6a42", 1, stroke=INK, stroke_width=1.6)
             + svg.path("M-1-2H35M-1 2.6H35", None, stroke="#4a2f22", stroke_width=1.2)
             + svg.path("M3-6H15M21-6H33", None, stroke=SNOW_CAP.light, stroke_width=4))
    return (svg.use(outline, "translate(6 8)", stroke=SHADOW, stroke_width=20, opacity=0.4)
            + svg.use(outline, stroke="#a9bde8", stroke_width=22, stroke_dasharray="0 31 0 22 0 37")
            + svg.use(outline, stroke="#a9bde8", stroke_width=12) + svg.use(outline, fill=ice)
            + svg.group(svg.path("M1190 806L1320 690 1350 694 1200 850ZM1330 850L1470 700 1484 712"
                                 " 1360 850ZM1370 716L1410 670 1440 676 1390 724Z", "#c0dcf2", 0,
                                 opacity=0.16)
                        + svg.path(loops, "none", 0, stroke="#c0dcf2", stroke_width=1.8,
                                   opacity=0.55)
                        + svg.path("M1230 700l30 34 8 40 30 24M1500 770l-40 24-14 34-26 20", "none",
                                   0, stroke="#d6e8f8", stroke_width=1.6, opacity=0.7)
                        + svg.use(outline, "translate(5 7)", fill="none", stroke=SHADOW,
                                  stroke_width=16, opacity=0.5),
                        None, clip_path=clip)
            + svg.group(bench, "translate(1330 640)rotate(-14)"))


# Houses

def large_house(defs: UnitDefs, source: Random) -> str:
    """The id of a house of 100 by 64 units under icing, with the slope at +Y in the shade: light
    from its windows on the ground, gingerbread eaves with bulbs, round biscuit tiles, and drops of
    icing along the ridge. The icing takes its color from svg.use."""
    lit = soft_spot(defs, "lit", "#ffce6e", 0.9)
    window = defs.shape("w", spot(lit, (0, 2), 15, 27)
                        + svg.path("M-4.6 3H5", None, stroke="#fff0c0", stroke_width=3,
                                   stroke_dasharray="4 2", stroke_linecap="butt"))
    scales = "".join(f"M-50 {top}" + "a5 4.6 0 0 0 10 0" * 10 + "V0H-50Z" for top in (28.4, 22.6))
    cover = defs.shape("cover", svg.path(snow_cover(source, 49, 32, 13, 0.36), None, 1))
    slope = defs.shape("slope", (
        svg.path(scales, TILES.light, stroke=TILES.shadow, stroke_width=0.8)
        + svg.use(cover, "translate(0 2.2)", fill=INK, opacity=0.6) + svg.use(cover)
        + svg.use(cover, "scale(.96 .84)", fill="#fff", opacity=0.14)))
    ridge = "M-46 0H47"
    return defs.shape("house", (
        svg.use(window, "translate(-31 32)") + svg.use(window, "translate(29 32)")
        + svg.use(window, "rotate(-90)translate(0 50)")
        + svg.rect(-50, -32, 100, 64, TILES.shadow, stroke=INK, stroke_width=7)
        + svg.rect(-50, -32, 100, 64, "none", stroke=GINGERBREAD, stroke_width=4)
        + svg.use(slope) + svg.use(slope, "scale(1-1)")
        + svg.rect(-50, 0, 100, 32, SHADOW, opacity=0.42)
        + svg.path(ridge, None, stroke=INK, stroke_width=6, stroke_dasharray="0 6", opacity=0.5)
        + svg.path(ridge, None, stroke="#eef2fb", stroke_width=4.4, stroke_dasharray="0 6",
                   opacity=0.8)
        + light_string(defs, "bulbs", "M-48-33H50M-48 33H50", 8.4, 3, BULBS, INK, 0)))


def rooftops(defs: UnitDefs, source: Random) -> str:
    house = large_house(defs, source)
    stack = defs.shape("stack", chimney(19, HOUSE, BRICK))
    shadows = roofs = ""
    for center, (length, width), degrees, stack_place, icing in HOUSES:
        shadows += svg.polygon_path(swept_outline(
            turned(rectangle(length / 2 + 3, width / 2 + 3), center, degrees), 46))
        half_turn = 180 if facing_strength(degrees + 90) > 0 else 0
        place = turned([(stack_place * length, -width * 0.21)], center, degrees)[0]
        roofs += (svg.use(house, svg.translate(*center) + svg.rotate(degrees - half_turn)
                          + svg.scale(round(length / 100, 1), round(width / 64, 1)), fill=icing)
                  + svg.use(stack, svg.translate(*map(round, place))
                            + svg.rotate((degrees + 45) % 90 - 45)))
    return svg.path(shadows, SHADOW, 0, opacity=0.5) + roofs


def village(defs: UnitDefs, source: Random) -> str:
    """Rooftops with warm light between them, bulbs across the lanes, and a round tower."""
    warm = soft_spot(defs, "warm", LAMP, 0.34)
    tower = peppermint_tower(defs, HOUSE, "#b34a48", "#ccd3e6")
    return (spot(warm, (150, 420), 330, 460) + spot(warm, (400, 60), 300, 190)
            + spot(warm, (1540, 250), 220, 330) + rooftops(defs, source)
            + light_string(defs, "garlands", "M198 176Q196 204 172 206M128 262Q158 296 186 312"
                           "M136 566Q170 590 156 676M290 554Q306 606 264 652"
                           "M332 262Q400 210 372 128", 13, 5.4, BULBS, INK, 0)
            + svg.use(tower, svg.translate(*TOWER)))


# Trees and figures

def trees(defs: UnitDefs, source: Random) -> str:
    places = (((1560, 640), 58), ((1512, 612), 38), ((1582, 752), 60), ((1476, 892), 62),
              ((1392, 908), 42), ((1232, 890), 52), ((1176, 846), 34), ((1190, 690), 30),
              ((352, 838), 50), ((404, 892), 60), ((640, 14), 48), ((700, 34), 32),
              ((1190, 12), 46), ((1430, 30), 52), ((372, 368), 34), ((404, 410), 26),
              ((1506, 250), 28))
    return planted(source, [fir_crown(defs, source, FIR)], places, (2.6, 3.4, 4.4, 5.8))


def flying_sleigh(defs: UnitDefs) -> str:
    """Six reindeer in pairs draw the sleigh toward the upper right. Its shadow far below on the
    snow shows that it flies."""
    body = defs.shape("body", svg.path(
        "M-12 0Q-12-5-5-5T5-3.6Q9-2.8 11-3.2T18-1.8Q19.6 0 18 1.8T11 3.2Q9 2.8 5 3.6T-5 5-12 0Z",
        None))
    deer = defs.shape("deer", (
        svg.path("M4-3L11-7M-7-3L-14-6.6M4 3L11 7M-7 3L-14 6.6", None, stroke="#4a3024",
                 stroke_width=2.6)
        + svg.use(body, fill="#9c6c48", stroke=INK, stroke_width=1.4)
        + svg.path("M-7 0H3", None, stroke="#c89c6e", stroke_width=3)
        + svg.path("M13-2L7-9M10-5.6L14-9M13 2L7 9M10 5.6L14 9", None, stroke="#ecd9b0",
                   stroke_width=1.8)
        + svg.path("M2.6-4V4", None, stroke=RED.mid, stroke_width=2.4)
        + svg.circle(-12, 0, 1.8, ICING.light)))
    hull = "M-46-14Q-50 0-46 14L-6 16Q8 13 12 0Q8-13-6-16Z"

    def team(animal: str) -> str:
        row = defs.shape(animal[-4:] + "s", "".join(
            svg.use(animal, svg.translate(38 + 35 * pair)) for pair in range(3)))
        return svg.use(row, "translate(0-11)") + svg.use(row, "translate(0 11)")

    sleigh = (
        svg.path("M-50-17H4Q14-16 17-10M-50 17H4Q14 16 17 10", "none", stroke=GOLD.mid,
                 stroke_width=2.8)
        + svg.path("M12-4L32-11H108M12 4L32 11H108", "none", stroke="#6b3a30", stroke_width=1.3)
        + svg.path(hull, RED.shadow, stroke=INK, stroke_width=2.4)
        + svg.path("M-42-10.6Q-45 0-42 10.6L-6 12Q4 9 7 0Q4-9-6-12Z", "#4a2422", stroke=GOLD.light,
                   stroke_width=1.4)
        + svg.ellipse(-28, 0, 14.5, 11, "#8a6a44", stroke=INK, stroke_width=1.4)
        + svg.path("M-38-4Q-30-8-19-4M-39 4Q-28 0-17 4", "none", stroke="#5f452c", stroke_width=1.4)
        + svg.ellipse(-5, 0, 7, 10, RED.mid, stroke=INK, stroke_width=1.2)
        + svg.path("M1-7L8-4M1 7L8 4", None, stroke=RED.mid, stroke_width=4)
        + svg.circle(-4, 0, 6, ICING.light) + svg.path("M1-3Q-4-6-9-1L-13 4Q-6 6 1 3Z", RED.shadow)
        + svg.circle(-13, 4.4, 2.6, ICING.light) + team(deer)
        + svg.circle(127, -11, 7, "#ff6a4a", opacity=0.35) + svg.circle(127, -11, 2.4, "#ff8468"))
    heading = "rotate(-30)scale(1.5)"
    return (svg.group(svg.path(hull, None) + team(body),
                      svg.translate(SLEIGH[0] + 60, SLEIGH[1] + 80) + heading, fill=SHADOW,
                      opacity=0.4)
            + svg.group(sleigh, svg.translate(*SLEIGH) + heading))


# Air

def night_air(defs: UnitDefs) -> str:
    """Moonlight on the open snow, and darkness toward the corners."""
    moon = defs.radial("moon", (760, 330), 800, ((0, "#c6d8ff", 0.16), (1, "#c6d8ff", 0)))
    edge = defs.radial("edge", (800, 430), 980, ((0.55, "#0a1022", 0), (0.8, "#0a1022", 0.18),
                                                 (1, "#0a1022", 0.5)))
    return svg.rect(0, 0, WIDTH, HEIGHT, moon) + svg.rect(0, 0, WIDTH, HEIGHT, edge)
