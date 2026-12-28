"""The ground of the Icon Snows: blue snow, crust, packed ice, and snow drifts on dark ice with gold leaf."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from functools import partial
from typing import Any

from .. import svg
from ..color import mix
from ..images import DETAIL_SIZE
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs, lit_edges
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from .ground_textures import (WORLD, ContourMap, Field, brush_stroke, periodic_noise, plate_cells,
                              region_ground, rounded_loop, scattered_shapes, shape_variants, soft_patches,
                              soft_tone)

# Shadow of the props on snow and ice.
SNOW_SHADOW = "#2a3b74"
# The wind that drew the drifts on the highest level blows this way.
DRIFT_DEGREES = -24


def trodden_ice(defs: UnitDefs, fill: str) -> str:
    """The sleigh road over the ice, gray with use: pieces of runner tracks with the prints of the reindeer
    between them, frozen crumbs of snow, and a few hair cracks."""
    source = seeded_random(WORLD, 2, "path", 4)
    texture = SeamlessTexture(DETAIL_SIZE)
    markup = (soft_patches(defs, source, "deep", "#1a1c3c", 0.4, texture.scatter(source, 7, 58),
                           (34, 56), -30)
              + soft_patches(defs, source, "worn", "#7a7898", 0.22, texture.scatter(source, 7, 58),
                             (28, 46), -30))
    tracks = shape_variants(defs, "track", sleigh_track, source, ((84, 7), (62, -4), (72, -6)))
    for index, center in enumerate(texture.scatter(source, 7, 58)):
        markup += scattered_shapes(source, [tracks[index % 3]], [center], 48,
                                   lambda _center: 90 * index + source.uniform(-14, 14))
    cracks = shape_variants(defs, "k", ice_crack, source, (26, 17, 34))
    split = scattered_shapes(source, cracks, texture.scatter(source, 8, 54), 22)
    crumbs = shape_variants(defs, "c", snow_crumbs, source, (6, 9, 4))
    return (markup + svg.group(split, None, fill="#aab4da", opacity=0.36)
            + scattered_shapes(source, crumbs, texture.scatter(source, 24, 28), 10, lambda center: 0))


def sleigh_track(source: random.Random, size: tuple[float, float]) -> str:
    """Two grooves that run out at both ends, and the hoof prints between them. `size` is the length and how
    far the track bends."""
    length, sag = size

    def place(share: float, side: float) -> Point:
        return length * (share - 0.5), sag * math.sin(math.pi * share) + side

    grooves = ""
    for side in (-6.2, 6.2):
        early, late = source.uniform(0, 0.12), source.uniform(0.88, 1)
        line = [place(early + (late - early) * step / 8, side) for step in range(9)]
        grooves += rounded_loop(tapered_stroke(line, (0.1, 0.8, 1.3, 1.5, 1.6, 1.5, 1.3, 0.8, 0.1)))
    prints = ""
    for index in range(1, round(length / 9)):
        along, across = place(9 * index / length, 1.9 if index % 2 else -1.9)
        for side in (-0.75, 0.75):
            prints += (f"M{svg.numbers((along - 1, across + side), 1)}q.9 {svg.number(side * 0.9, 1)} 2.1 "
                       f"{svg.number(-side * 0.3, 1)}")
    return (svg.path(grooves, "#8f98c4", digits=1, opacity=0.3, transform="translate(.7 .9)")
            + svg.path(grooves, "#15132a", digits=1, opacity=0.36)
            + svg.path(prints, "none", digits=1, stroke="#8f98c4", stroke_width=0.8, opacity=0.2,
                       transform="translate(.4 .5)")
            + svg.path(prints, "none", digits=1, stroke="#15132a", stroke_width=0.8, opacity=0.4))


def snow_crumbs(source: random.Random, count: int) -> str:
    """Frozen crumbs of snow around one that is larger."""
    crumbs = shadows = ""
    for index in range(count):
        size = source.uniform(1.1, 1.6) if index == 0 else source.uniform(0.35, 0.8)
        center = polar(3 * index ** 0.55 * source.uniform(0.7, 1.2), 137 * index)
        outline = irregular_outline(source, center, size * 1.25, size, 5, 0.3)
        shadows += svg.polygon_path([(left + 0.35, top + 0.45) for left, top in outline])
        crumbs += svg.polygon_path(outline)
    return (svg.path(shadows, "#0e0d20", digits=1, opacity=0.5)
            + svg.path(crumbs, "#7d87b4", digits=1, opacity=0.75))


def ice_crack(source: random.Random, length: float) -> str:
    """A jagged crack with side branches, as tapered outlines."""
    points = [(length * (index / 6 - 0.5), source.uniform(-1.1, 1.1)) for index in range(7)]
    outline = svg.polygon_path(tapered_stroke(points, (0.05, 0.3, 0.6, 0.75, 0.5, 0.3, 0.05)))
    for index in (2, 4):
        side = source.choice((-1, 1))
        middle = polar(length * 0.12, side * source.uniform(35, 60), points[index])
        end = polar(length * 0.13, side * source.uniform(15, 40), middle)
        outline += svg.polygon_path(tapered_stroke([points[index], middle, end], (0.45, 0.25, 0.05)))
    return svg.path(outline, None, digits=1)


def wind_carved_snow(defs: UnitDefs, fill: str) -> str:
    """Hard blue snow that the wind cut into long shelves: a crisp bright lip, and below it a shadow that
    fades out downwind."""
    source = seeded_random(WORLD, 2, "terrain1", 28)
    warp = periodic_noise(source, DETAIL_SIZE, 1.5, 6.5, ridge_degrees=22, stretch=1.8)
    breadth = periodic_noise(source, DETAIL_SIZE, 2, 7)

    def beyond_lip(left: float, top: float) -> float:
        """Distance from the nearest lip as a share of a shelf, -0.5 to 0.5."""
        shelf = (-3 * left + 7 * top) / DETAIL_SIZE + 0.32 * warp(left, top)
        return (shelf + 0.5) % 1 - 0.5

    def band(width: float, side: int) -> Field:
        def depth(left: float, top: float) -> float:
            distance = side * beyond_lip(left, top)
            reach = width * max(0.0, 0.5 + 0.8 * breadth(left, top) * side)
            return min(distance, reach - distance)
        return depth

    markup = ""
    for width, color, opacity in ((0.46, "#6f8fd0", 0.11), (0.26, "#6f8fd0", 0.13), (0.11, "#5f7fc4", 0.2)):
        shadow = ContourMap(band(width, 1), DETAIL_SIZE, 90, 2, 30)
        markup += svg.path(shadow.area_above(0, 0.45, 12), color, opacity=opacity)
    for width, opacity in ((0.32, 0.26), (0.13, 0.55)):
        light = ContourMap(band(width, -1), DETAIL_SIZE, 90, 2, 30)
        markup += svg.path(light.area_above(0, 0.45, 12), "#fff", opacity=opacity)
    return markup


def frost_crust(defs: UnitDefs, fill: str) -> str:
    """Crusted snow that broke into wide shelves. Only their broken edges on the side away from the light
    stand out, each with a bright lip and a shadow."""
    source = seeded_random(WORLD, 2, "terrain2", 8)
    texture = SeamlessTexture(DETAIL_SIZE)
    markup = ""
    for index, share in enumerate((0.55, 0.3)):
        broad = periodic_noise(source, DETAIL_SIZE, 2, 5)
        rough = periodic_noise(source, DETAIL_SIZE, 7, 14)
        crust = ContourMap(lambda left, top: broad(left, top) + 0.2 * rough(left, top), DETAIL_SIZE, 72, 8)
        crust.evened(60)
        shelf = defs.shape(f"shelf{index}", svg.path(crust.share_above(share, 0.8, 160, angular=True), None))
        markup += (svg.use(shelf, "translate(2 2.6)", fill="#4f69ae", opacity=0.14)
                   + svg.use(shelf, "translate(1.1 1.5)", fill="#4f69ae", opacity=0.26)
                   + svg.use(shelf, fill=mix(fill, "#c6d5f5", 0.7))
                   + svg.use(shelf, "translate(-.5-.7)", fill=mix(fill, "#a9bdea", 0.35 * index + 0.2)))
    edge = crust.level_at(0.3)
    markup += (soft_patches(defs, source, "hollow", "#6d88c6", 0.18, texture.scatter(source, 6, 62),
                            (34, 54), -20)
               + soft_patches(defs, source, "bright", "#dbe5fa", 0.22, texture.scatter(source, 6, 62),
                              (30, 50), -20))
    cracks = shape_variants(defs, "k", ice_crack, source, (24, 34, 18))
    on_plates = [center for center in texture.scatter(source, 60, 26) if crust.value_at(center) > edge + 0.2]
    markup += svg.group(scattered_shapes(source, cracks, on_plates[:9], 22), None, fill="#6d86c4", opacity=0.5)
    return markup


def frost_feather(defs: UnitDefs, name: str, length: float) -> str:
    """The id of a feather of ice along +X: a stem with barbs that get shorter toward the tip."""
    barbs = f"M0 0H{svg.number(length)}"
    count = 7
    for index in range(1, count):
        along = length * index / count
        reach = length * 0.32 * math.sin(math.pi * (0.22 + 0.7 * index / count))
        for side in (-1, 1):
            barbs += brush_stroke((along, 0), reach, side * 48, -side * 14)
    return defs.shape(name, svg.path(barbs, "none"))


def packed_ice(defs: UnitDefs, fill: str) -> str:
    """Large plates of old ice, frozen together again: white seams, paler and deeper plates, fine fractures."""
    source = seeded_random(WORLD, 2, "terrain3", 2)
    parts = plate_cells(source, DETAIL_SIZE, 34, 24, 0.9)
    warp_x, warp_y = (periodic_noise(source, DETAIL_SIZE, 6, 14) for _axis in (0, 1))
    # Neighbors that grew together form one plate, which gives angular shapes of very different sizes.
    plate_of = list(range(len(parts)))
    for own, part in enumerate(parts):
        neighbor = source.choice(part.neighbors)
        part_count = plate_of.count(plate_of[own]) + plate_of.count(plate_of[neighbor])
        if source.random() < 0.6 and part_count < 5:
            joined, kept = plate_of[own], plate_of[neighbor]
            plate_of = [kept if plate == joined else plate for plate in plate_of]
    pale, deep = "#8fabe0", "#3d5aa0"
    tones = (None, mix(fill, pale, 0.11), mix(fill, deep, 0.22), None, mix(fill, pale, 0.24))
    tone_of = {plate: source.choice(tones) for plate in sorted(set(plate_of))}

    def broken(start: Point, end: Point, shares: Sequence[float], shift: Point) -> list[Point]:
        places = [mix_points(start, end, share) for share in shares]
        return [(left + 0.9 * warp_x(left, top) + shift[0], top + 0.9 * warp_y(left, top) + shift[1])
                for left, top in places]

    faces: dict[str, str] = {}
    seams = healed = snow = ""
    for own, part in enumerate(parts):
        edges = list(zip(part.outline, [*part.outline[1:], part.outline[0]], part.neighbors))
        tone = tone_of[plate_of[own]]
        for left, top in repeated_places(part.center, 60):
            shift = (left - part.center[0], top - part.center[1])
            if tone:
                outline = [point for start, end, _neighbor in edges
                           for point in broken(start, end, (0, 0.5), shift)]
                faces[tone] = faces.get(tone, "") + svg.polygon_path(outline)
            for start, end, neighbor in edges:
                if own > neighbor:
                    continue
                if plate_of[own] == plate_of[neighbor]:
                    healed += svg.polygon_path(broken(start, end, (0, 0.36), shift), closed=False)
                    continue
                seams += svg.polygon_path(broken(start, end, (0, 0.5, 1), shift), closed=False)
                if (own * 7 + neighbor * 3) % 5 < 2:
                    ragged = tapered_stroke(broken(start, end, (0, 0.2, 0.45, 0.7, 1), shift),
                                            (0.6, 2 + own % 2, 1.2, 2.6 - own % 2, 0.5))
                    snow += rounded_loop(ragged)
    markup = "".join(svg.path(path_data, color, stroke=color, stroke_width=0.4)
                     for color, path_data in faces.items())
    seam = defs.shape("seam", svg.path(seams, "none"))
    drift = defs.shape("drift", svg.path(snow, None))
    markup += (svg.path(healed, "none", stroke="#a8bfee", stroke_width=0.4, opacity=0.45)
               + svg.use(seam, "translate(.6 .8)", stroke="#2c488c", stroke_width=1, opacity=0.3)
               + svg.use(seam, stroke="#a3bbec", stroke_width=0.7, opacity=0.5)
               + svg.use(drift, "translate(.5 .7)", fill="#2c488c", opacity=0.2)
               + svg.use(drift, fill="#bacdf4", opacity=0.55))
    cracks = [defs.shape(f"k{index}", ice_crack(source, length))
              for index, length in enumerate((30, 18, 24))]
    split = scattered_shapes(source, cracks, SeamlessTexture(DETAIL_SIZE).scatter(source, 14, 38), 22)
    return markup + svg.group(split, None, fill="#b7caf3", opacity=0.36)


def mix_points(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def snowed_ice(defs: UnitDefs, fill: str) -> str:
    """The wind-swept heights: night-blue ice, and on it drifts of snow that the wind drew out into tongues.
    Their upper side lies in the light. Between them short cracks and a few flecks of gold leaf show."""
    source = seeded_random(WORLD, 2, "terrain4", 20)
    texture = SeamlessTexture(DETAIL_SIZE)
    markup = (soft_patches(defs, source, "deep", "#22357a", 0.34, texture.scatter(source, 7, 58),
                           (32, 52), DRIFT_DEGREES)
              + soft_patches(defs, source, "pale", "#8096cc", 0.12, texture.scatter(source, 7, 58),
                             (30, 50), DRIFT_DEGREES))
    cracks = shape_variants(defs, "k", ice_crack, source, (26, 18, 34))
    markup += svg.group(scattered_shapes(source, cracks, texture.scatter(source, 9, 50), 20), None,
                        fill="#9db4ea", opacity=0.34)
    warp = periodic_noise(source, DETAIL_SIZE, 1.5, 6, DRIFT_DEGREES, 2)
    breadth = periodic_noise(source, DETAIL_SIZE, 2, 6.5)

    def beyond_crest(left: float, top: float) -> float:
        """Distance from the nearest crest as a share of a drift, -0.5 to 0.5."""
        drift = (2 * left + 5 * top) / DETAIL_SIZE + 0.26 * warp(left, top)
        return (drift + 0.5) % 1 - 0.5

    def band(width: float, side: int) -> Field:
        def depth(left: float, top: float) -> float:
            distance = side * beyond_crest(left, top)
            reach = width * max(0.0, 0.6 + 0.7 * breadth(left, top))
            return min(distance, reach - distance)
        return depth

    for width, side, color, opacity in ((0.36, 1, "#1b2b68", 0.17), (0.15, 1, "#1b2b68", 0.2),
                                        (0.85, -1, "#aab8e4", 0.08), (0.56, -1, "#b4c1e8", 0.07),
                                        (0.3, -1, "#c3cff0", 0.05), (0.12, -1, "#e4ebfb", 0.26)):
        strip = ContourMap(band(width, side), DETAIL_SIZE, 80, 3, 30)
        narrow = width < 0.2
        markup += svg.path(strip.area_above(0, 0.6 if narrow else 0.85, 20), color, digits=int(narrow),
                           opacity=opacity)
    sprays = shape_variants(defs, "s", snow_spray, source, (16, 26, 11))
    markup += scattered_shapes(source, sprays, texture.scatter(source, 11, 44), 12,
                               lambda center: DRIFT_DEGREES)
    flecks = ["", ""]
    for index, center in enumerate(texture.scatter(source, 13, 42)):
        for _fleck in range(source.choice((1, 2, 4))):
            left, top = (min(178.0, max(2.0, value + source.gauss(0, 3))) for value in center)
            outline = irregular_outline(source, (left, top), source.uniform(0.4, 0.95), 0.55, 5, 0.4)
            flecks[index % 2] += svg.polygon_path(outline)
    return (markup + svg.path(flecks[0], "#e3bd62", opacity=0.9)
            + svg.path(flecks[1], "#b58d43", opacity=0.9))


def snow_spray(source: random.Random, count: int) -> str:
    """Loose snow that the wind carries along +X: grains that get smaller farther out."""
    paths = ["", ""]
    for index in range(count):
        left, top = source.gauss(0, 4.4), source.gauss(0, 2)
        paths[index % 3 > 0] += f"M{svg.numbers((left, top), 1)}h0"
    return (svg.path(paths[0], None, stroke="#c6d4f6", stroke_width=1.1, opacity=0.5)
            + svg.path(paths[1], None, stroke="#dfe8fc", stroke_width=0.6, opacity=0.6))


# Props, lit from the north-west. Their outlines are thin and in a dark shade of their own color.

SNOW, SNOW_SHADE = "#f2f6ff", "#a9bde6"


def birch_limb(defs: UnitDefs, seed: int, degrees: float, mirrored: bool = False) -> str:
    """A limb that the snow broke out of a birch crown: white bark with dark marks, dark twigs that fan out
    to both sides, snow along their upper edges, and a few golden leaves that are left."""
    source = seeded_random(WORLD, "birch", seed)
    trunk = [(-12, 2.6), (-7.4, 1.2), (-2.6, 0.6), (2.6, -0.4), (7.4, -2.2), (11.6, -4.6)]
    limbs = twigs = gold = ""
    for index in range(5):
        first = index // 2 + 1 if index > 1 else index + 1
        root = mix_points(trunk[first], trunk[index // 2 + 2 if index > 1 else 2],
                          (index % 2) * 0.6)
        side = 1 if index % 2 else -1
        length, heading = 9.4 - 1.1 * index + source.uniform(-0.7, 0.7), side * (46 - 3 * index) - 8
        limbs += brush_stroke(root, length, heading, side * 14)
        for share, turn in ((0.4, 34), (0.62, -36), (0.84, 26)):
            place = polar(length * share, heading - side * 7 * (1 - share), root)
            reach = length * source.uniform(0.3, 0.46)
            twigs += brush_stroke(place, reach, heading + side * turn, source.uniform(-12, 12))
            if source.random() < 0.4:
                gold += birch_leaf(polar(reach * 0.9, heading + side * turn, place), heading + side * turn + 24)
    bark = svg.polygon_path(tapered_stroke(trunk, (2.7, 2.4, 2, 1.6, 1, 0.3)))
    marks = "M-10.4 1.2 -10.2 2.6M-8.2 1.7 -8.1 2.4M-5.4 .1-5.2 1.2M-3 .8-2.9 1.4M.4-.6 .6.4M3.8-1 4 -.3"
    wood = defs.shape("w", svg.path(limbs, "none", stroke_width=1.15)
                      + svg.path(twigs, None, stroke_width=0.55))
    snow = svg.path(limbs, "none", stroke_width=0.75) + svg.path(twigs, None, stroke_width=0.35)
    place = "translate(18 17.6)" + svg.rotate(degrees) + ("scale(1-1)" if mirrored else "")
    upward = polar(0.55, -135 - degrees)
    lift = svg.translate(upward[0], -upward[1] if mirrored else upward[1])
    return (svg.group(svg.use(f"{defs.prefix}w") + svg.path(bark, SNOW_SHADOW), "translate(1 1.3)" + place,
                      stroke=SNOW_SHADOW, opacity=0.3)
            + svg.group(svg.use(wood, stroke="#5a4c5c", stroke_width=1)
                        + svg.group(snow, lift, stroke=SNOW)
                        + svg.path(bark, "#ded8dc", stroke="#5a4c5c", stroke_width=0.6)
                        + svg.path(marks, None, stroke="#6d5f6c", stroke_width=0.5)
                        + svg.path(gold, "#cf9d45", digits=1, stroke="#80602a", stroke_width=0.3), place))


def birch_leaf(start: Point, degrees: float) -> str:
    """A small leaf, 2.7 units long, pointed at both ends."""
    tip, one, other = (polar(reach, degrees + turn, start) for reach, turn in ((2.7, 0), (1.9, -48), (1.9, 48)))
    return f"M{svg.numbers(start, 1)}Q{svg.numbers((*one, *tip, *other, *start), 1)}Z"


def laden_spruce(defs: UnitDefs) -> str:
    """The id of a blue spruce from exactly above, 10.6 units in radius: four rounds of toothed boughs that
    get smaller and lighter toward the tip, and snow on those that the light reaches."""
    source = seeded_random(WORLD, "spruce", 4)
    turns = [round(36 * (step + source.uniform(-0.18, 0.18))) for step in range(10)]
    half = [(0, -1.1), (2.4, -2.2), (3.4, -1.7), (4.7, -2.9), (5.6, -2), (7.4, -2.6), (8, -1.5), (9.4, -1.4),
            (10.6, 0)]
    bough = defs.shape("b", svg.polygon([*half, *((left, -top) for left, top in reversed(half[:-1]))], None, 1))
    whorl = defs.shape("w", "".join(svg.use(bough, svg.rotate(turn)) for turn in turns))
    ribs = defs.shape("r", svg.path("".join(f"M0 0L{svg.numbers(polar(8.6, turn), 1)}" for turn in turns),
                                    None))
    crown = ""
    rounds = ((1, 0, "#3b6a86"), (0.76, 18, "#4a7d98"), (0.52, 3, "#5f94aa"), (0.29, 20, "#80b0c0"))
    for layer, (size, twist, color) in enumerate(rounds):
        place = svg.rotate(twist) + svg.scale(size)
        crown += (svg.use(whorl, "translate(.7 .9)" + place, fill="#17324e", opacity=0.34)
                  + svg.use(whorl, place, fill=color, stroke="#2b506c", stroke_width=round(0.5 / size, 2)))
        if size > 0.8:
            crown += svg.use(ribs, place, stroke=mix(color, "#b5d3dd", 0.35), stroke_width=round(0.4 / size, 2))
        loads = ""
        for turn in turns:
            facing = math.cos(math.radians(turn + twist + 135))
            if facing > source.uniform(-0.3, 0.45):
                start = size * (6.4 - 2.6 * facing + source.uniform(-0.9, 0.9))
                end = size * source.uniform(7.6, 9.2)
                loads += brush_stroke(polar(start, turn + twist), end - start, turn + twist)
        snow = defs.shape(f"s{layer}", svg.path(loads, None))
        for offset, color, width in (("translate(.25 .35)", "#8fa9d6", 2.5),
                                     ("translate(-.15-.2)", "#eaf1fd", 1.7)):
            crown += svg.use(snow, offset, stroke=color, stroke_width=round(width * size ** 0.6, 1))
    return defs.shape("spruce", svg.use(whorl, "translate(1.4 1.9)", fill=SNOW_SHADOW, stroke=SNOW_SHADOW,
                                        opacity=0.34)
                      + crown + svg.circle(-0.1, -0.2, 0.9, "#eaf1fd"))


def lone_spruce(defs: UnitDefs, size: float) -> str:
    return svg.use(laden_spruce(defs), "translate(17.6 17.5)" + svg.scale(size))


def two_spruces(defs: UnitDefs) -> str:
    spruce = laden_spruce(defs)
    return svg.use(spruce, "translate(22.8 22.4) scale(.48)") + svg.use(spruce, "translate(14 14.4) scale(.68)")


def candles_in_snow(defs: UnitDefs) -> str:
    """What is left of a vigil: a stub that still burns in the hollow that it melted, and two candles that
    the wind threw over. They lie on their sides, one with its foot under the snow."""
    source = seeded_random(WORLD, "candles", 3)
    line = "#87755a"
    wax = defs.linear("wax", (0, -1.8), (0, 1.8), ((0, "#efe6d0"), (0.45, "#e2d5b8"), (1, "#a8946f")))
    body = "M-5.6-1.6 4.8-1.7Q5.8-1.6 5.6-.7 6.4-.4 5.7.4 5.9 1.5 4.8 1.6L-5.6 1.7Z"
    lying = defs.shape("lying", svg.path(body, wax, stroke=line, stroke_width=0.45)
                         + svg.path("M5.8 0Q6.8-.1 7.5-.8", "none", stroke="#40362f", stroke_width=0.6)
                         + svg.path("M4.6-1.6Q3.2-.6 1.4-.9", "none", stroke="#f8f2e2", stroke_width=0.6))
    center = (13.6, 14.4)
    hollow_outline = rounded_loop([polar(5.4 * source.uniform(0.85, 1.1), 40 * index, center)
                                   for index in range(9)])
    stub_outline = rounded_loop([polar(2.9 * source.uniform(0.85, 1.12), 45 * index, center)
                                 for index in range(8)])
    flame = "M13.2 15.1Q12.7 14 13.6 13.4 14.8 12.6 16.2 12.6 15.8 14 14.9 14.9 13.9 15.7 13.2 15.1Z"
    hollow = defs.linear("hollow", (10, 10.4), (17.4, 18.8), ((0, "#8ba2d4"), (0.5, "#bccbec"), (1, "#eef3fe")))
    glow = defs.radial("glow", (13.8, 14.4), 7.4,
                       ((0, "#f4c67c", 0.55), (0.5, "#f6d49a", 0.2), (1, "#f6d49a", 0)))
    stub = (svg.circle(14.5, 15.5, 2.7, "#4c5688", opacity=0.4)
            + svg.path(stub_outline, "#e2d5b8", stroke=line, stroke_width=0.45)
            + svg.circle(13.7, 14.5, 1.6, "#c9b48a")
            + svg.path(flame, "#ef9a48")
            + svg.path("M13.6 14.8Q13.4 14.1 14.1 13.8L15.1 13.3Q14.8 14.3 14.2 14.8Z", "#ffeeb8"))
    places = ("translate(23.2 18.8) rotate(-42) scale(.96)", "translate(13.4 24.4) rotate(24) scale(.74)")
    shadow = "".join(svg.path("M-5.6-1.7H5.6V1.7H-5.6Z", None, transform=place) for place in places)
    foot = snow_cover([(16.8, 23.4), (18.4, 21.2), (20.8, 21.4), (22, 23.2), (21, 25.2), (18.2, 25.4)])
    toe = snow_cover([(8, 22.2), (10, 20.8), (12, 21.8), (12.2, 24.4), (9.6, 25.2)])
    return (svg.path(hollow_outline, hollow) + svg.circle(13.8, 14.4, 7.4, glow) + stub
            + svg.group(shadow, "translate(.8 1.1)", fill="#4c5688", opacity=0.4)
            + "".join(svg.use(lying, place) for place in places) + foot + toe)


def snow_cover(corners: Sequence[Point], top: str = SNOW) -> str:
    """Snow that lies over something: a cool shade at its lower side and the light top."""
    outline = rounded_loop(corners)
    return (svg.path(outline, SNOW_SHADOW, opacity=0.22, transform="translate(.6 .9)")
            + svg.path(outline, SNOW_SHADE) + svg.path(outline, top, transform="translate(-.4-.6)"))


def ice_plates(defs: UnitDefs, turned: bool = False) -> str:
    """Broken plates of ice that the frost pushed over each other, snow on their upper sides."""
    line = "#38558f"
    if turned:
        plates = (([(7.6, 13.4), (11.4, 8.2), (19.6, 7.4), (23.8, 12.6), (19.4, 17.8), (12.8, 16.6)],
                   "#7f9ed5", 1.4),
                  ([(9.8, 21.6), (14.2, 15.6), (20.4, 16.4), (25, 13.4), (28.4, 19.6), (22.6, 25.8),
                    (15.6, 24.8)], "#94b0e2", 1.8))
        snow = [(9.4, 21.2), (13.8, 15), (19, 15.6), (18, 18.2), (15, 18.6), (13.6, 21.6)]
        cracks = "M20.6 25.4 21.6 21.4 25.8 18.4M21.6 21.4 19.4 19.6M16 7.9 15.4 11.2"
    else:
        plates = (([(5.8, 17.2), (9.6, 12.4), (16.4, 12.8), (20.6, 17.4), (18.4, 23.4), (11, 24)],
                   "#86a5da", 1.2),
                  ([(13.4, 13.6), (17.2, 7.8), (25.2, 8.4), (28, 14), (22.6, 18.8), (18, 17.4)],
                   "#93b0e2", 1.5),
                  ([(14.6, 23.4), (19, 18.6), (27.4, 18.2), (26, 24.6), (20, 27)], "#a6c0ec", 1.8))
        snow = [(13, 13.8), (16.8, 7.2), (22, 7.4), (20.6, 9.6), (17.8, 10.6), (17, 13.6)]
        cracks = "M8.6 21.4 12 18.8 11.8 15M12 18.8 15 20.4M25.4 12 22.6 13.6 23 16.4"
    markup = ""
    for corners, color, height in plates:
        path_data = svg.polygon_path(corners)
        markup += (svg.path(path_data, SNOW_SHADOW, opacity=0.34,
                            transform=svg.translate(1.1 * height, 1.5 * height))
                   + svg.path(path_data, "#5f80c4", stroke=line, stroke_width=0.45,
                              transform=svg.translate(0.4 * height, 0.7 * height))
                   + svg.path(path_data, color, stroke=line, stroke_width=0.45)
                   + lit_edges(corners, "#dce8fd", "#7593cf", 0.55))
    return svg.group(markup + svg.path(rounded_loop(snow), "#e6eefd") + svg.path(
        cracks, "none", stroke="#d6e4fc", stroke_width=0.35, opacity=0.8), "translate(-.6-.6)")


def broken_bauble(defs: UnitDefs) -> str:
    """A glass ball that fell from a tree and broke: a thin, tarnished shell with a jagged hole. The wind has
    blown snow over half of it, so nobody takes it for something to collect."""
    line = "#5b4c36"
    gilding = defs.radial("glass", (18.4, 18.2), 7.4, ((0, "#b9a980"), (0.5, "#927e56"), (1, "#5d4e35")),
                          (16, 15))
    inside = defs.linear("inside", (16, 18), (21, 24), ((0, "#352c22"), (0.6, "#66583f"), (1, "#a08f69")))
    hole = ("M15.6 23.2 17.2 20.8 16.8 18.8 19.2 19.4 20.4 17.6 22 19.4 23.8 19.2"
            "Q22.8 24.4 18.4 24.2 16.8 24 15.6 23.2Z")
    ring, cap = "M26.2 14.2Q28.8 14 28.8 12.2 27.8 10.6 26.2 12", "M22.6 14.4 24.6 12.4 26.6 14.4 24.4 16.4Z"
    pit = defs.radial("pit", (19, 19.2), 9, ((0.55, "#4a62a4", 0.5), (0.8, "#6d86c4", 0.24), (1, "#8ea6dc", 0)))
    drift = snow_cover([(8.4, 13), (12, 9.6), (17, 10), (20, 9.4), (20.8, 12), (17.6, 13.4), (18, 16),
                        (15, 17.4), (15.6, 20.4), (13.4, 22.4), (14, 25.2), (10.6, 25.4), (7.6, 21.6),
                        (8.8, 17.4)], "#d5e0f8")
    shards = "M25.8 23.2 27.8 24.4 25.6 25.4ZM21.6 26.4 23.4 26 23.2 27.6ZM18.4 26.2 19.4 27.6 17.8 27.4Z"
    return (svg.circle(19, 19.2, 9, pit)
            + svg.circle(18.4, 18.2, 6, gilding, stroke=line, stroke_width=0.5)
            + svg.path(hole, inside, stroke="#cbbd97", stroke_width=0.4)
            + svg.path("M20.4 17.6 20 15.6 21.4 14.4M20 15.6 18.6 15", "none", stroke=line, stroke_width=0.35,
                       opacity=0.7)
            + svg.path(ring, "none", stroke="#6a7390", stroke_width=0.7)
            + svg.path(cap, "#8d96ae", stroke="#565f7c", stroke_width=0.45)
            + drift
            + svg.path(shards, SNOW_SHADOW, opacity=0.35, transform="translate(.5 .7)")
            + svg.path(shards, "#958158", stroke=line, stroke_width=0.35))


def frozen_leaves(defs: UnitDefs) -> str:
    """Birch leaves that froze into the surface, with a thin drift of snow against them."""
    leaf = svg.path("M0 0Q.6-2.6 3.4-2.2L4-2.6 4.6-1.6 5.4-1.6 5.6-.7 7.4 0"
                    "L5.6.7 5.4 1.6 4.6 1.6 4 2.6 3.4 2.2Q.6 2.6 0 0Z", None)
    veins = svg.path("M-1.8.2 6.6 0M2.2 0 3.9-1.6M2.2 0 3.9 1.6M4 0 5.1-1M4 0 5.1 1", "none", stroke="#e7cd8c",
                     stroke_width=0.35, opacity=0.8)
    shape = defs.shape("leaf", leaf + veins)
    places = (("translate(12.6 20.4) rotate(-52) scale(1.1)", "#b3904a"),
              ("translate(20.4 16.6) rotate(18)", "#96793f"),
              ("translate(19.4 25.4) rotate(74) scale(.7)", "#a5853f"))
    shadow = "".join(svg.use(shape, "translate(.4 .6)" + place, fill="#1c2c66") for place, _color in places)
    drift = [(7.4, 23.8), (11, 21.4), (15, 21.8), (19, 20), (23.6, 20.6), (20, 22), (16.4, 23.4), (11.6, 23.6)]
    return (svg.group(shadow, None, opacity=0.5)
            + svg.group("".join(svg.use(shape, place, fill=color) for place, color in places), None,
                        opacity=0.85)
            + svg.path(rounded_loop(drift), "#22357a", opacity=0.36, transform="translate(.5 .8)")
            + svg.path(rounded_loop(drift), "#a3b9e9"))


def spruce_twig(defs: UnitDefs) -> str:
    """A twig that fell from a sleigh and froze to the road: needles on both sides, frost on the upper ones."""
    source = seeded_random(WORLD, "twig")
    needles = ["", ""]
    for index in range(13):
        along = -8.6 + 1.35 * index
        for side in (-1, 1):
            reach = (4.6 - 0.2 * index) * source.uniform(0.82, 1.1)
            needles[side > 0] += brush_stroke((along, 0), reach, side * source.uniform(36, 50), side * 9)
    stem = "M-11 .7Q-3-.5 8.8 0"
    whole = defs.shape("twig", svg.path("".join(needles) + stem, "none"))
    place = "translate(17.8 18.4) rotate(-27)"
    return (svg.use(whole, "translate(.5 .8)" + place, stroke="#0e0d20", stroke_width=1.1, opacity=0.5)
            + svg.group(svg.use(whole, None, stroke="#315a70", stroke_width=1)
                        + svg.path(needles[1], "none", stroke="#6f9cab", stroke_width=0.55)
                        + svg.path(needles[0], "none", stroke="#c3d6e3", stroke_width=0.6)
                        + svg.path(stem, "none", stroke="#8c7873", stroke_width=0.9), place, opacity=0.9))


def frost_flowers(defs: UnitDefs) -> str:
    """Feathers of hoarfrost that grew flat on the ice from three places, each feather apart from the next."""
    frond = frost_feather(defs, "feather", 9)
    markup = ""
    for center, reach, turns in (((13.6, 22.6), 1.2, (-104, -52, 2)), ((23.8, 22.8), 0.6, (-118, -62, -6)),
                                 ((12, 24.2), 0.5, (170, 112))):
        markup += "".join(svg.use(frond, svg.translate(*center) + svg.rotate(turn)
                                  + svg.scale(reach * (0.8 if index % 2 else 1)))
                          for index, turn in enumerate(turns))
    return (svg.group(markup, "translate(.4 .6)", stroke="#141834", stroke_width=0.6, opacity=0.5)
            + svg.group(markup, None, stroke="#c3d2f6", stroke_width=0.45, opacity=0.75))


def icon_snows() -> dict[str, Any]:
    painters = {
        "path": (trodden_ice, (spruce_twig, frost_flowers)),
        "terrain1": (wind_carved_snow, (partial(birch_limb, seed=1, degrees=-34), candles_in_snow,
                                        partial(lone_spruce, size=1))),
        "terrain2": (frost_crust, (two_spruces, broken_bauble,
                                   partial(birch_limb, seed=2, degrees=-34, mirrored=True),
                                   partial(ice_plates, turned=True))),
        "terrain3": (packed_ice, (ice_plates, partial(lone_spruce, size=0.86),
                                  partial(birch_limb, seed=5, degrees=110))),
        "terrain4": (snowed_ice, (frozen_leaves, partial(ice_plates, turned=True),
                                  partial(birch_limb, seed=4, degrees=-160))),
    }
    return region_ground(2, painters, soft_tone(2, "#101c5c", "#e9efff", 0.13, 0.06))
