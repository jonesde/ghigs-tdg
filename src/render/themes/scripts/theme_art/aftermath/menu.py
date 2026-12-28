"""The background of the main menu: an empty rust plain in the evening light, with a silo in one corner
and a broken highway in the opposite one."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import mix
from ..images import menu_image
from ..outline import polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .region_maps_parts import (WORLD, cast_shadow, crack_network, dots, dune_shapes, long_shadows,
                                rust_bloom,
                                soft_spot, stroke_layers, turned)
from .region_maps_roads import beside, curve_places, sand_tongue

SHADE = "#210"
LIGHT = "#fc8"
STEEL = palette.STEEL
RUST = palette.RUST
SILO: Point = (1450, 446)
SILO_RADIUS = 82
SHEET_COUNT = 16
BARN: Point = (1296, 606)
BARN_TURN = -12
FIELD: tuple[Point, ...] = ((1000, 915), (1092, 800), (1410, 744), (1478, 640), (1620, 606), (1620, 915))
HIGHWAY: tuple[Point, ...] = ((-60, 372), (120, 262), (330, 148), (520, 40), (660, -60))


def in_field(place_x: float, place_y: float) -> bool:
    crossings = 0
    for start, end in zip(FIELD, (*FIELD[1:], FIELD[0])):
        if (start[1] > place_y) != (end[1] > place_y):
            share = (place_y - start[1]) / (end[1] - start[1])
            crossings += place_x < start[0] + share * (end[0] - start[0])
    return crossings % 2 == 1


def corn_field(defs: UnitDefs) -> str:
    """Rows of dead corn from above: every plant is a star of long curved leaves, and a third of the plants is
    missing. Two stretches of a row are stored, and placed again and again."""
    inside = defs.clip("field", svg.polygon(FIELD, None, 0))
    row_gap, turn = 33, -10
    corner = (962, 700)
    across = polar(row_gap, turn + 90)
    furrows = defs.linear("furrows", corner, (corner[0] + across[0], corner[1] + across[1]), (
        (0, SHADE, 0.4), (0.3, SHADE, 0.05), (0.55, LIGHT, 0.2), (1, SHADE, 0.4)), "repeat")
    source = seeded_random(WORLD, "menu", "corn")
    kinds = []
    for name in ("corn-a", "corn-b"):
        dark = light = ""
        first = source.uniform(0, 50)
        for index in range(7):
            degrees = first + index * 51 + source.uniform(-15, 15)
            length = source.uniform(15, 23)
            bend = source.choice((-20, 24))
            leaf = "M0 0Q" + svg.numbers((*polar(length * 0.6, degrees - bend * 0.7),
                                          *polar(length, degrees + bend)), 0)
            leaf += f"Q{svg.numbers(polar(length * 0.5, degrees + bend * 0.5), 0)} 0 0"
            if math.cos(math.radians(degrees + 127)) > -0.2:
                light += leaf
            else:
                dark += leaf
        kinds.append(defs.shape(name, (svg.circle(5, 7, 15, SHADE, stroke="none", opacity=0.35)
                                       + svg.path(dark, "#ad833c", 0) + svg.path(light, "#e2bd6b", 0))))
    stretches = [defs.shape(name, "".join(
        svg.use(kind, svg.translate(place, round(source.uniform(-4, 4)))) for kind,
        place in zip(order, places)))
        for name, order, places in (("row-a", (*kinds, *kinds, kinds[0]), (0, 31, 92, 122, 183)),
                                    ("row-b", (kinds[1], *kinds, *kinds), (4, 62, 90, 152, 180)))]
    plants = ""
    for row in range(8):
        position = source.uniform(-150, 40)
        while position < 660:
            middles = [polar(position + step, turn, corner) for step in (0, 90, 180)]
            if any(in_field(place_x + across[0] * (row + 0.55), place_y + across[1] * (row + 0.55))
                   for place_x, place_y in middles):
                plants += svg.use(source.choice(stretches), svg.translate(round(position),
                                                                         round(row_gap * (row + 0.55))))
            position += 212
    return (svg.polygon(FIELD, "#5c3b25", 0, stroke="#5c3b25", stroke_width=16, stroke_opacity=0.35)
            + svg.group(svg.polygon(FIELD, furrows, 0) + svg.group(
                plants, svg.translate(*corner) + svg.rotate(turn), stroke="#4d3115", stroke_width=1),
                None, clip_path=inside))


def silo(defs: UnitDefs) -> str:
    """The silo of the first region, large: a cone of steel sheets with rust at the eaves, a ladder, and an
    open hatch over the last grain."""
    tones = ("#272b30", "#3f464d", "#646d75", "#959da4", "#cbd2d7")
    source = seeded_random(WORLD, "menu", "sheets")
    step = 360 / SHEET_COUNT
    seams = streaks = ""
    sheets: dict[str, str] = {}
    for index in range(SHEET_COUNT):
        start = index * step
        lit = (1 + math.cos(math.radians(start + step / 2 - 233))) / 2 * 4 + source.uniform(-0.25, 0.25)
        tone = tones[min(max(round(lit), 0), 4)]
        sheets[tone] = sheets.get(tone, "") + svg.polygon_path(
            [(0, 0), polar(SILO_RADIUS, start), polar(SILO_RADIUS, start + step)])
        seams += svg.polygon_path([polar(18, start), polar(SILO_RADIUS, start)], False)
        if index % 5 in (0, 2):
            streaks += svg.polygon_path([polar(SILO_RADIUS, start),
                                         polar(SILO_RADIUS * source.uniform(0.5, 0.75), start + 1),
                                         polar(SILO_RADIUS, start + step * source.uniform(0.2, 0.42))])
    seam = defs.shape("seams", svg.path(seams, "none", 0))
    height = defs.radial("cone", (0, 0), SILO_RADIUS, ((0.12, SHADE, 0.45), (0.3, SHADE, 0),
                                                       (0.84, SHADE, 0), (1, SHADE, 0.4)))
    hatch = [polar(36, 96), polar(68, 98), polar(68, 118), polar(36, 122)]
    lid = [polar(36, 128), polar(69, 126), polar(69, 146), polar(36, 150)]
    grain = defs.radial("grain", polar(56, 108), 30, ((0, "#ffe9a0"), (0.45, "#e8ad3c"), (1, "#7d4a17")))
    body = (svg.circle(0, 0, SILO_RADIUS + 7, "#8b8073", stroke=SHADE, stroke_width=3)
            + svg.circle(0, 0, SILO_RADIUS, "#646d75", stroke=SHADE, stroke_width=3)
            + "".join(svg.path(path_data, tone, 0) for tone, path_data in sheets.items())
            + svg.path(streaks, "#7a3f26", 0, opacity=0.6)
            + svg.circle(0, 0, SILO_RADIUS, height)
            + stroke_layers(seam, ((SHADE, 1.6, 0.6),))
            + svg.group(svg.path("M0-20V-86", "none", 0, stroke=SHADE, stroke_width=15)
                        + svg.path("M-5-20V-86M5-20V-86", "none", 0, stroke="#c7b48f", stroke_width=2)
                        + svg.path("M0-20V-86", "none", 0, stroke="#c7b48f", stroke_width=10,
                                   stroke_dasharray="2 5"), svg.rotate(24), stroke_linecap="butt")
            + svg.polygon(hatch, grain, 0, stroke=SHADE, stroke_width=5, paint_order="stroke")
            + svg.polygon([(place_x + 4, place_y + 5) for place_x, place_y in lid], SHADE, 0, opacity=0.5)
            + svg.polygon(lid, "#bcc5cb", 0, stroke=SHADE, stroke_width=2)
            + svg.circle(4, 5.5, 20, SHADE, opacity=0.5)
            + svg.circle(0, 0, 18, STEEL.light, stroke=SHADE, stroke_width=2.4)
            + svg.circle(-4, -5, 8, "#e4e9ec", opacity=0.6))
    return svg.group(body, svg.translate(*SILO))


def barn(defs: UnitDefs) -> str:
    """A long roof of corrugated iron. Some sheets are gone, and the rafters show."""
    crest, valley = mix(RUST.mid, RUST.light, 0.35), mix(RUST.shadow, RUST.mid, 0.5)
    ribs = defs.linear("ribs", (0, 0), (7, 0), ((0, valley), (0.5, crest), (1, valley)), "repeat")
    slope = defs.linear("slope", (0, -56), (0, 56), (
        (0, "#ffd9a8", 0.02), (0.49, "#ffd9a8", 0.26), (0.5, SHADE, 0.42), (1, SHADE, 0.74)))
    patches = "M-92-55H-64V-2H-92ZM22-55H50V-28H22ZM-10 3H18V55H-10ZM64 28H94V55H64Z"
    hole = "M-46-50-22-54-14-36-20-14-40-8-52-26ZM50 14 70 10 78 30 62 40 48 32Z"
    outline = [(-98, -56), (98, -56), (98, 56), (-98, 56)]
    body = (svg.rect(-98, -56, 196, 112, ribs, stroke=SHADE, stroke_width=4, paint_order="stroke")
            + svg.path(patches, "#7e8688", 0, opacity=0.5)
            + svg.path(hole, "#120a07", 0, stroke="#d08a5c", stroke_width=1.6)
            + svg.path("M-46-40-16-40M-50-24-18-24M-34-52V-9M54 20 76 24M62 11V38", "none", 0,
                       stroke="#6e5338", stroke_width=3)
            + svg.rect(-98, -56, 196, 112, slope)
            + svg.path("M-97-55V55M-97-55H97", "none", stroke="#f0b98a", stroke_width=1.6, opacity=0.5)
            + svg.path("M-98 0H98", "none", stroke="#c98a62", stroke_width=3))
    return cast_shadow(turned(outline, BARN, BARN_TURN), 52, SHADE, 0.59, False) + svg.group(
        body, svg.translate(*BARN) + svg.rotate(BARN_TURN))


def tractor(defs: UnitDefs) -> str:
    """It stopped at the end of its last furrow. The hood points to the left."""
    tire = defs.shape("tire", (
        svg.rect(-17, -7, 34, 14, "#1b1714", 4, stroke=SHADE, stroke_width=1.6)
        + svg.path("M-13-6V6M-7.8-6V6M-2.6-6V6M2.6-6V6M7.8-6V6M13-6V6", "none", stroke="#5a5048",
                   stroke_width=1.8)))
    hood = defs.linear("hood", (0, -11), (0, 11), ((0, "#c4613a"), (0.35, "#a34a2b"), (1, "#5c2717")))
    body = (svg.path("M22-24V24M-32-15V15", "none", stroke="#2a211b", stroke_width=6)
            + svg.use(tire, "translate(22 -27)") + svg.use(tire, "translate(22 27)")
            + svg.use(tire, "translate(-32 -16)scale(.55 .6)")
            + svg.use(tire, "translate(-32 16)scale(.55 .6)")
            + svg.path("M2-19H40V-13H2ZM2 19H40V13H2Z", "#8c3f26", stroke=SHADE, stroke_width=1.6)
            + svg.rect(2, -13, 34, 26, "#2b221c", 2, stroke=SHADE, stroke_width=1.6)
            + svg.rect(-46, -10, 50, 20, hood, 4, stroke=SHADE, stroke_width=2)
            + svg.circle(12, 0, 6, "none", stroke="#8d8378", stroke_width=1.8)
            + svg.rect(20, -7, 12, 14, "#7a5b3a", 3, stroke=SHADE, stroke_width=1.4))
    place, turn = (1040, 790), 6
    outline = turned([(-46, -13), (2, -19), (5, -34), (40, -34), (40, 34), (5, 34), (2, 19), (-46, 13)],
                     place, turn)
    return svg.polygon([(place_x + 11, place_y + 14) for place_x, place_y in outline], SHADE, 0,
                       stroke=SHADE,
                       stroke_width=5, opacity=0.5) + svg.group(body, svg.translate(*place)
                                                                   + svg.rotate(turn))


def highway(defs: UnitDefs) -> str:
    """Two lanes under drifting sand. Nobody painted the middle line again."""
    places = curve_places(HIGHWAY, 1, 1.0)
    road = defs.shape("road", svg.path(svg.smooth_path(HIGHWAY, False), "none", 0))
    source = seeded_random(WORLD, "menu", "road")
    cracks = drifts = ""
    for index in (90, 300, 610):
        (place_x, place_y), degrees = places[index]
        joints = [polar(41 * share, degrees + 90 + source.uniform(-14, 14), (place_x, place_y))
                  for share in (-1, -0.5, 0.1)]
        fork = polar(source.uniform(16, 30), degrees + source.choice((0, 180)) + source.uniform(-30, 30),
                     joints[1])
        cracks += svg.polygon_path(tapered_stroke([*joints, polar(34, degrees + 80, (place_x, place_y))],
                                                  (4, 3, 2, 0.5)))
        cracks += svg.polygon_path(tapered_stroke([joints[1], fork], (2.6, 0.4)))
    for index, length, reach, side in ((150, 230, 34, 1), (600, 240, 30, 1)):
        drifts += svg.smooth_path(sand_tongue(*places[index], 42, length, reach, side, 0.08))
    crack = defs.shape("rift", svg.path(cracks, None, 0))
    drift = defs.shape("drifts", svg.path(drifts, None, 0))
    return (stroke_layers(road, ((SHADE, 106, 0.15), (LIGHT, 91, 0.35), (SHADE, 87, 0.9),
                                 ("#443934", 83, 1), ("#54473f", 58, 0.5)))
            + svg.use(road, "translate(-15 -26)", stroke="#b8aa92", stroke_width=1.8, opacity=0.4)
            + svg.use(road, "translate(17 29)", stroke="#b8aa92", stroke_width=1.8, opacity=0.4)
            + svg.use(road, stroke="#d0a63c", stroke_width=3.4, stroke_dasharray="30 26 24 34 8 60",
                      stroke_linecap="butt", opacity=0.6)
            + svg.use(crack, fill="#15100d")
            + stroke_layers(drift, (("#96603c", 14, 0.25), ("#96603c", 6, 0.4)))
            + svg.use(drift, fill="#9c6540"))


def lost_car() -> str:
    """A faded teal car with rust on its roof, left where the lane ends, with one door open."""
    place, turn = (392, 78), -29
    outline = turned([(-46, -20), (46, -20), (46, 20), (-46, 20)], place, turn)
    body = (svg.path("M4-20 22-40", "none", stroke=SHADE, stroke_width=7)
            + svg.path("M4-20 22-40", "none", stroke="#5f8f8a", stroke_width=4)
            + svg.path("M-46-12Q-46-20-36-20H34Q47-20 47-8V8Q47 20 34 20H-36Q-46 20-46 12Z", "#5f8f8a",
                       stroke=SHADE, stroke_width=3)
            + svg.path("M-44-12Q-43-18-35-18H34Q45-17 45-7", "none", stroke="#b5d6cd", stroke_width=1.6)
            + svg.path("M-29-15-22-13V13L-29 15ZM12-13 22-16V16L12 13Z"
                       "M-19-16.5H9V-13.6H-19ZM-19 16.5H9V13.6H-19Z", "#141312")
            + svg.path("M-21-12.6H11V12.6H-21Z", "#76a69f")
            + svg.path("M28-9Q37-14 41-4T32 4ZM-14-9Q-3-12 0-5T-9 1ZM-42 5Q-35 3-34 10T-40 15Z", "#96502f",
                       opacity=0.85))
    return cast_shadow(outline, 16, SHADE, 0.6, False) + svg.group(body, svg.translate(*place)
                                                                   + svg.rotate(turn))


def power_line(defs: UnitDefs) -> str:
    """Poles from above are short bars. Their long shadows show how low the sun stands."""
    poles = [(46, 176), (232, 74), (404, -22)]
    arm = defs.shape("arm", svg.path("M-9-19 9 19", "none", stroke=SHADE, stroke_width=8)
                     + svg.path("M-9-19 9 19", "none", stroke="#8c6f51", stroke_width=5)
                     + svg.circle(0, 0, 5.5, "#b08d68", stroke=SHADE, stroke_width=1.6))
    wires = ""
    for side in (-1, 1):
        line = []
        for start, end in zip([(-140, 278), *poles], poles):
            line += [(start[0] + side * 8, start[1] + side * 17),
                     ((start[0] + end[0]) / 2 + side * 8 + 4, (start[1] + end[1]) / 2 + side * 17 + 5)]
        wires += svg.polygon_path([line[0]], False)[:-1]
        for index in range(1, len(line) - 1, 2):
            wires += f"Q{svg.numbers((*line[index], *line[index + 1]), 0)}"
        wires += f"Q{svg.numbers((*line[-1], poles[-1][0] + side * 8, poles[-1][1] + side * 17), 0)}"
    return (long_shadows(poles, 128, 8, 0.4, SHADE) + svg.path(wires, "none", 0, stroke=SHADE,
                                                               stroke_width=1.6, opacity=0.8)
            + "".join(svg.use(arm, svg.translate(*pole)) for pole in poles))


def rust_flowers(defs: UnitDefs) -> str:
    """The iron rosettes of the first region, at both quiet corners."""
    bloom = rust_bloom(defs, 2)
    return "".join(svg.use(bloom, svg.translate(*place) + svg.rotate(turn) + svg.scale(size))
                   for place, size, turn in (((104, 782), 1.15, 0), ((222, 858), 0.7, 9),
                                             ((36, 676), 0.55, -8), ((1512, 82), 0.85, 5)))


def tumbleweed(defs: UnitDefs) -> str:
    """The only thing that moves here, and it is slow."""
    source = seeded_random(WORLD, "menu", "tumbleweed")
    center: Point = (236, 486)
    twigs = ""
    for turn in range(0, 360, 45):
        bend = polar(source.uniform(2, 14), turn + 70, center)
        end = polar(source.uniform(17, 23), turn + source.uniform(130, 190), center)
        twigs += f"M{svg.numbers(polar(20, turn, center), 0)}Q{svg.numbers((*bend, *end), 0)}"
    twig = defs.shape("twigs", svg.path(twigs, "none", 0))
    return (long_shadows([center], 40, 34, 0.35, SHADE) + svg.circle(*center, 20, "#6d4a28", opacity=0.75)
            + stroke_layers(twig, ((SHADE, 3, 0.8), ("#d2a263", 1.4, 1, -1, -1.4))))


def wind_marks(defs: UnitDefs) -> str:
    """What the wind has made of the empty ground: three long low dunes and loose gravel."""
    source = seeded_random(WORLD, "menu", "wind")
    shapes = dune_shapes(defs, "#ffcf98", SHADE, 0.45, crest_line=False)
    markup = "".join(svg.use(shape, svg.translate(*middle) + svg.rotate(turn) + svg.scale(length, height))
                     for shape, middle, length, height, turn in (
        (shapes[0], (900, 250), 2.5, 1.9, -16), (shapes[1], (330, 610), 2, 1.7, -13),
        (shapes[2], (720, 800), 2.2, 1.6, -12)))
    gravel: dict[int, list[Point]] = {4: [], 7: [], 11: []}
    for index in range(7):
        gravel[11 if index == 0 else 7 if index < 3 else 4].append(
            polar(4 + index * source.uniform(4, 10), index * 137 + source.uniform(-50, 50), (330, 850)))
    stones = defs.shape("gravel", "".join(svg.path(dots(places), None, 0, stroke_width=width)
                                          for width, places in gravel.items()))
    return (markup + stroke_layers(stones, ((SHADE, None, 0.45, 3, 4), ("#b57c54", None, 1))))


def dry_crust(defs: UnitDefs) -> str:
    """Cracked iron crust in two corners. The gradient of the joints lets it fade into the sand."""
    source = seeded_random(WORLD, "menu", "crust")
    markup = ""
    for name, center, reach in (("joint", (70, 850), 310), ("joint-b", (1570, 40), 290)):
        left, top = max(center[0] - reach, 0), max(center[1] - reach, 0)
        joints = defs.shape(name + "s", svg.path(crack_network(
            source, (left, top, min(center[0] + reach, 1600) - left, min(center[1] + reach, 900) - top),
            130,
            lambda place_x, place_y: math.dist((place_x, place_y), center) < reach), "none", 0))
        paint = defs.radial(name, center, reach, ((0.3, SHADE, 0.5), (1, SHADE, 0)))
        markup += svg.use(joints, stroke=paint, stroke_width=3)
    return markup


def tire_tracks(defs: UnitDefs) -> str:
    """One pair of tracks. Somebody left the highway here and drove to the barn. Both ends are blown over."""
    route = [(330, 190), (430, 350), (560, 460), (720, 545), (900, 585), (1060, 590), (1190, 640)]
    places = curve_places(route, 150, 1.0)
    tracks = "".join(svg.smooth_path([beside(place, degrees, 0, side * 21) for place, degrees in places],
                                     False)
                     for side in (-1, 1))
    track = defs.shape("tracks", svg.path(tracks, "none", 0))
    fade = defs.linear("ruts", (330, 190), (1080, 610), ((0, SHADE, 0), (0.16, SHADE, 0.2),
                                                         (0.8, SHADE, 0.2),
                                                         (1, SHADE, 0)))
    return svg.group(svg.use(track) + svg.use(track, stroke_dasharray="4 5"), None, stroke=fade,
                     stroke_width=13, stroke_linecap="butt")


def rust_plain() -> str:
    """From above: bare rust-red ground. Only the corners hold something: the silo with its barn and dead
    corn, and the highway with one car. The middle belongs to the menu."""
    defs = UnitDefs(WORLD, "menu")
    ground = defs.linear("ground", (200, 0), (1400, 900),
                         ((0, "#96603c"), (0.5, "#7d4b30"), (1, "#623827")))
    rust = soft_spot(defs, "rust", "#d0632a", 0.3)
    lamp = soft_spot(defs, "lamp", "#ffb84c", 0.5)
    yard = [(1140, 640), (1290, 430), (1430, 330), (1640, 340), (1640, 620), (1470, 660), (1400, 760),
            (1170, 780)]
    content = (svg.rect(0, 0, 1600, 900, ground)
               + rust((180, 800), 420, 240, -12) + rust((1500, 110), 380, 210, 16)
               + rust((880, 860), 330, 110) + wind_marks(defs) + dry_crust(defs)
               + tire_tracks(defs)
               + svg.path(svg.smooth_path(yard), "#a57150", 0, stroke="#a57150", stroke_width=40,
                          stroke_opacity=0.35, opacity=0.5)
               + corn_field(defs) + tractor(defs) + long_shadows([SILO], 110, 172, 0.5, SHADE)
               + barn(defs) + silo(defs) + lamp(polar(54, 108, SILO), 95)
               + highway(defs) + power_line(defs) + lost_car() + tumbleweed(defs) + rust_flowers(defs))
    return menu_image(content, defs.markup)


def build() -> dict[str, Any] | None:
    return {"menuBackground": rust_plain()}
