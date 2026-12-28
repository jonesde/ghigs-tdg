"""Ground of Sand and Regret: a dried sea coast with wind ripples, old tide lines, tufts of dune grass and
low scrub around a road of broken asphalt."""

from __future__ import annotations

import math
import random
from functools import partial
from typing import Any

from .. import svg
from ..color import mix
from ..images import DETAIL_SIZE, TONE_SIZE, detail_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..texture import repeated_places
from .ground_marks import (WORLD, Place, crack_line, crest_lines, grit, one_sided_stroke, open_curve,
                           outline_path, periodic_cells, periodic_noise, placed, random_places,
                           region_record, ripple_field, sculpted, shifted, soft_patches, soft_tone,
                           spaced_centers, torus_distance, turned, wash, wrapped_marks, wrapped_offsets)
from .ground_sand_props import (broken_bottle, cattle_skull, flattened_cone, flip_flops, message_bottle,
                                pothole, prickly_pear, tumbleweed)

# A shade that leans toward olive instead of black.
SHADE = "#5a4520"


def wind_ripples(fill: str, unit: str) -> str:
    """Blown sand: long ripples with one sharp crest each, lit on the side of the wind and dark on the lee
    side. They fork, run out, and leave calm places between them."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#94703f", 0.8), mix(fill, "#fff8e6", 0.8)
    field, meander = ripple_field(source, (5, 9), 2, 7), periodic_noise(source, 6, 12)
    blown = periodic_noise(source, 2, 5)
    lee, windward, crests = [], [], ""
    for crest in crest_lines(source, field, 0.25, 11, 10.5, (4, 9)):
        # A crest runs from the lower left to the upper right, so its lee side is on the right.
        line = crest[::-1] if crest[0][0] > crest[-1][0] else crest
        count = len(line)
        strengths = [min(1.0, 0.2 + abs(field(*point)))
                     * min(1, 0.02 + 0.45 * min(index, count - 1 - index))
                     * min(1, max(0.35, 0.8 + 0.7 * blown(*point))) for index, point in enumerate(line)]
        line = [(point_x + 1.2 * meander(point_y, point_x), point_y + 2.6 * meander(point_x, point_y))
                for point_x, point_y in line]
        lee.append(one_sided_stroke(line, [4.2 * strength for strength in strengths]))
        windward.append(one_sided_stroke(line, [-6 * strength for strength in strengths]))
        if sum(strengths) / count > 0.45:
            crests += "".join(open_curve(shifted(line, *offset)) for offset in wrapped_offsets(line))
    ridge = defs.shape("ridge", svg.path(crests, "none", stroke_width=0.6))
    shells = grit(source, 34, lambda point_x, point_y: -blown(point_x, point_y), (0.5, 1.2), 0.1)
    content = (svg.path(wrapped_marks(windward, True), light, opacity=0.24)
               + svg.path(wrapped_marks(lee, True), dark, opacity=0.16)
               + svg.use(ridge, "translate(.3 .6)", stroke=dark, opacity=0.24)
               + svg.use(ridge, None, stroke=light, opacity=0.45)
               + sculpted(defs, "shells", wrapped_marks(shells), light, dark, 0.45, 0.8))
    return detail_image(content, defs.markup)


def tide_front(source: random.Random, center: Point, width: float, heading: float) -> list[Point]:
    """The rim a wave leaves where it runs out: a wide arc of a few uneven tongues that ends in a thin
    line on both sides."""
    tongue_count, bulge = source.uniform(1.6, 4.4), width * source.uniform(0.07, 0.15)
    phase, depth = source.uniform(0, math.pi), width * source.uniform(0.025, 0.05)
    count = max(7, round(width / 10))
    line = []
    for index in range(count + 1):
        share = 2 * index / count - 1
        tongues = depth * abs(math.sin(tongue_count * math.pi * share / 2 + phase))
        line.append((width / 2 * share, -bulge * (1 - share * share) - tongues * (1 - share ** 4)
                     + source.uniform(-0.6, 0.6)))
    return turned(line, center, math.radians(heading))


def tide_sand(fill: str, unit: str) -> str:
    """Hard sand of the old beach. Each wave that ran out here wiped out what lay in its way. It left a thin
    rim of salt with damp sand behind it that fades out, and dropped a few pebbles and broken shells there."""
    source = seeded_random(WORLD, unit, 2)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#6f5230", 0.8), mix(fill, "#fff3d8", 0.75)
    # The areas are drawn 20 units wide and then stretched, so that these paints fade at the ends too.
    wiped = defs.radial("wiped", (0, -3), 10, ((0.5, fill), (1, fill, 0)))
    damp = defs.radial("damp", (0, -4), 10, ((0, dark, 0.32), (0.45, dark, 0.2), (1, dark, 0)))
    waves, pebbles = "", []
    for index, center in enumerate(spaced_centers(source, 14, 38)):
        width = source.uniform(80, 128) if index % 3 else source.uniform(40, 64)
        front, heading = tide_front(source, (0, 0), width, 0), source.gauss(26, 16)
        world_front = turned(front, center, math.radians(heading))
        count, depth = len(front) - 1, width * source.uniform(0.3, 0.42)
        stretch = 2 * front[-1][0] / 20, depth / 10
        flat = open_curve([(point_x / stretch[0], point_y / stretch[1]) for point_x, point_y in front])
        pool = defs.shape(f"pool{index}", svg.path(f"{flat}L9 8 -9 8Z", None))
        rim = tapered_stroke(front, [0.1 + 1.1 * math.sin(math.pi * place / count) * source.uniform(0.4, 1)
                                     for place in range(count + 1)])
        salt = defs.shape(f"rim{index}", svg.path(outline_path(rim, True), None))
        area = defs.shape(f"wave{index}", svg.group(
            svg.use(pool, None, fill=wiped) + svg.use(pool, None, fill=damp), svg.scale(*stretch))
            + svg.use(salt, "translate(.3 .9)", fill=dark, opacity=0.2)
            + svg.use(salt, None, fill=light, opacity=0.45))
        box = [(side * width / 2, reach) for side in (-1, 1) for reach in (-0.2 * width, depth)]
        for offset in wrapped_offsets(turned(box, center, math.radians(heading))):
            waves += svg.use(area, svg.translate(center[0] + offset[0], center[1] + offset[1])
                             + svg.rotate(heading))
        for spot in source.sample(world_front[1:-1], source.choice((0, 1, 1, 2))):
            middle = polar(source.uniform(3, 7), heading + 90, spot)
            for _pebble in range(source.randint(2, 6)):
                radius = 0.5 + 1.2 * source.random() ** 4
                place = polar(source.uniform(1, 7), source.uniform(0, 360), middle)
                pebbles.append(irregular_outline(source, place, radius, radius * source.uniform(0.6, 0.9),
                                                 5 if radius < 1.1 else 7, 0.25))
    source.shuffle(pebbles)
    light_count = len(pebbles) // 2
    content = (waves
               + sculpted(defs, "stones", wrapped_marks(pebbles[light_count:]), mix(fill, "#a59b8b", 0.8),
                          dark, 0.6, 0.95)
               + sculpted(defs, "shells", wrapped_marks(pebbles[:light_count]), light, dark, 0.45, 0.75))
    return detail_image(content, defs.markup)


def wind_drifts(source: random.Random, count: int, spacing: float, radii: Point,
                size: float = DETAIL_SIZE) -> list[Place]:
    """Long low drifts, all along the same wind."""
    return [(round(center_x), round(center_y), round(source.uniform(*radii)), source.uniform(0.32, 0.5),
             round(source.uniform(-44, -16)))
            for center_x, center_y in spaced_centers(source, count, spacing, size)]


def grass_tuft(source: random.Random, root: Point, size: float) -> list[str]:
    """Path data of slim curved blades that leave one root and lean toward +X, where the wind pushes them.
    The outer ones start across the wind and bend into it."""
    blades = []
    for index in range(11):
        across = index / 5 - 1
        start = 66 * across + source.uniform(-13, 13)
        length = size * source.uniform(6, 16) * (1 - 0.35 * abs(across))
        base = (root[0] + source.uniform(-1.2, 1.2), root[1] + 2.4 * across)
        knee = polar(length * 0.5, start, base)
        tip = polar(length * 0.6, start * source.uniform(0.2, 0.8), knee)
        sides = [polar(side * 0.5, start + 90, knee) for side in (-1, 1)]
        there, back = svg.numbers((*sides[0], *tip)), svg.numbers((*sides[1], *base))
        blades.append(f"M{svg.numbers(base)}Q{there}Q{back}Z")
    return blades


def dune_grass(fill: str, unit: str) -> str:
    """Dry dune grass: tufts of straw that the wind combs toward the south-east. They grow together in some
    areas, and leave bare sand in others."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#565233", 0.9), mix(fill, "#e2d59c", 0.8)
    sand = mix(fill, "#d0ac72", 0.75)
    thickness, combed = periodic_noise(source, 4, 11), periodic_noise(source, 2, 6)
    kinds = []
    mass = defs.radial("mass", (0, 0), 15, ((0, dark, 0.26), (0.5, dark, 0.15), (1, dark, 0)))
    for index in range(4):
        blades = [blade for side in (-1, 0, 1) for blade in grass_tuft(
            source, (source.uniform(-10, 6), side * 6 + source.uniform(-4, 4)), source.uniform(0.7, 1.15))]
        source.shuffle(blades)
        kinds.append(defs.shape(str(index), svg.circle(1, 0, 15, mass) + "".join(
            svg.path("".join(blades[start::3]), paint)
            for start, paint in enumerate(
                (mix(fill, dark, 0.65), mix(fill, dark, 0.25), mix(fill, light, 0.5))))))
    clumps = []
    for center in spaced_centers(source, 58, lambda point_x,
                                 point_y: 17.5 - 5 * thickness(point_x, point_y)):
        cover = thickness(*center) + source.uniform(-0.25, 0.25)
        if cover < -0.35:
            continue
        size = min(1.1, 0.9 + 0.2 * cover) + source.uniform(-0.1, 0.1)
        turn, kind = 38 + 36 * combed(*center) + source.uniform(-16, 16), source.choice(kinds)
        # Clumps nearer to the wind lie on the roots of the next ones.
        clumps += [(-place[0] - place[1], svg.use(kind, svg.translate(round(place[0]), round(place[1]))
                                                  + svg.rotate(round(turn)) + svg.scale(round(size, 1))))
                   for place in repeated_places(center, 18 * size)]
    litter = grit(source, 22, lambda point_x, point_y: -thickness(point_x, point_y), (0.4, 1.2), 0.1)
    content = (wash("#b8a05c", 0.14)
               + soft_patches(defs, "bare", sand, 0.42, wind_drifts(source, 9, 42, (34, 62)))
               + sculpted(defs, "litter", wrapped_marks(litter), light, dark, 0.4, 0.5)
               + svg.group("".join(markup for _order, markup in sorted(clumps)), None, opacity=0.72))
    return detail_image(content, defs.markup)


def leafy_edge(source: random.Random, radius: float, lobe_size: float) -> str:
    """The edge of a low plant that grows in small rounded lobes, as path data around the origin."""
    count = round(2 * math.pi * radius / lobe_size)
    phase, flatness = source.uniform(0, 360), source.uniform(0.78, 0.94)
    notches = []
    for index in range(count):
        degrees = 360 * (index + source.uniform(-0.25, 0.25)) / count
        swell = 0.9 + 0.1 * math.sin(math.radians(3 * degrees + phase)) - 0.06 * source.random()
        point_x, point_y = polar(radius * swell, degrees)
        notches.append((point_x, point_y * flatness))
    path_data = f"M{svg.numbers(notches[-1])}"
    for before, notch in zip([notches[-1], *notches], notches):
        control = (before[0] + notch[0] + 1.3 * (notch[1] - before[1])) / 2, (
            before[1] + notch[1] - 1.3 * (notch[0] - before[0])) / 2
        path_data += f"Q{svg.numbers((*control, *notch))}"
    return path_data + "Z"


def lit_leaves(source: random.Random, radius: float, count: int) -> str:
    """Path data of short arcs on a cushion, each the lit edge of one lobe inside it."""
    arcs = ""
    for index in range(count):
        middle = polar((radius - 2.4) * math.sqrt(source.random()), 360 * (index + source.random()) / count)
        size = source.uniform(0.9, 1.7)
        start, end = (polar(size, 225 + side * source.uniform(45, 75), middle) for side in (-1, 1))
        arcs += f"M{svg.numbers(start)}Q{svg.numbers((*polar(size * 1.8, 225, middle), *end))}"
    return arcs


def sage_leaves(source: random.Random, leaf_count: int, reach: float) -> str:
    """Path data of narrow leaves that spread from one root."""
    leaves = ""
    for index in range(leaf_count):
        degrees, length = 360 * index / leaf_count + source.uniform(-13, 13), reach * source.uniform(0.7, 1.1)
        leaves += outline_path(placed([(0, 0), (0.55, -0.18), (1, 0), (0.55, 0.18)], (0, 0), degrees, length),
                               True)
    return leaves


def scrub_cap(fill: str, unit: str) -> str:
    """The old cliff top, where nothing grazes: moss in soft cushions of all sizes that crowd together, and
    gray sage beside them. Olive ground stays free in between."""
    source = seeded_random(WORLD, unit, 3)
    defs = UnitDefs(WORLD, unit)
    dark, sun = mix(fill, "#1c2414", 0.65), mix(fill, "#eff0c0", 0.5)
    sage, earth = mix(fill, "#a9b39c", 0.36), mix(fill, "#86704a", 0.6)
    broad, ragged = periodic_noise(source, 4, 13), periodic_noise(source, 9, 13)

    def grown(point_x: float, point_y: float) -> float:
        return broad(point_x, point_y) + 0.35 * ragged(point_x, point_y)

    body = defs.linear("body", (0.1, 0), (0.9, 1), (
        (0, sun, 0.13), (0.5, sun, 0), (0.6, dark, 0), (1, dark, 0.3)), box_relative=True)
    edge = defs.linear("edge", (0.15, 0), (0.75, 1), ((0, sun, 0.62), (0.45, sun, 0.15), (1, dark, 0.35)),
                       box_relative=True)
    kinds = []
    for index, (radius, leaf_count) in enumerate(((3.4, 1), (5.4, 3), (7, 5), (9, 8))):
        outline = defs.shape(f"o{index}", svg.path(leafy_edge(source, radius, 2.4 + 0.1 * radius), None))
        kinds.append((radius, defs.shape(f"c{index}", (
            svg.use(outline, "translate(.9 1.4)", fill=dark, opacity=0.4) + svg.use(outline)
            + svg.use(outline, None, fill=body, stroke=edge, stroke_width=0.7)
            + svg.path(lit_leaves(source, radius, leaf_count), "none", stroke=sun, stroke_width=0.7,
                       opacity=0.25)))))
    cushions: list[tuple[Point, float, str]] = []
    for count, choices, lowest in ((8, kinds[3:], 0.4), (36, kinds[1:3], 0.15), (50, kinds[:1], 0)):
        wanted = len(cushions) + count
        for _attempt in range(4000):
            center = (source.randrange(DETAIL_SIZE), source.randrange(DETAIL_SIZE))
            size, (radius, kind) = source.choice((0.8, 0.9, 1, 1.1, 1.2)), source.choice(choices)
            if len(cushions) < wanted and grown(*center) > lowest and all(
                    torus_distance(center, other) > 0.76 * (size * radius + reach)
                    for other, reach, _markup in cushions):
                # Swapping both axes gives a second shape that is still lit from the north-west.
                factor = svg.number(size)
                factors = source.choice((f"{factor} 0 0 {factor}", f"0 {factor} {factor} 0"))
                cushions.append((center, size * radius, "".join(
                    svg.use(kind, f"matrix({factors} {place[0]:g} {place[1]:g})")
                    for place in repeated_places(center, size * radius + 3))))
    tints = [mix(fill, "#527a3c", 0.3), mix(fill, "#78824c", 0.35), mix(fill, "#768a72", 0.4)]
    carpet = ""
    for index, tint in enumerate(tints):
        own = [cushion for cushion in cushions
               if index == min(2, max(0, round(1 + 1.6 * broad(cushion[0][1], cushion[0][0]))))]
        carpet += svg.group("".join(markup for _center, _reach, markup in sorted(
            own, key=lambda cushion: -sum(cushion[0]))), None, fill=tint)
    plants = []
    for index in range(2):
        lower = defs.shape(f"low{index}", svg.path(sage_leaves(source, 10, 5), None))
        plants.append(defs.shape(f"s{index}", svg.use(lower, "translate(.6 .9)", fill=dark, opacity=0.5)
                                 + svg.use(lower, None, fill=mix(sage, dark, 0.22))
                                 + svg.path(sage_leaves(source, 6, 3.2), mix(sage, sun, 0.2))))
    bushes = ""
    for center in spaced_centers(source, 60, 11):
        if -0.6 < grown(*center) < 0 and broad(center[1], center[0]) > -0.1:
            size, turn = round(source.uniform(0.6, 1.4), 1), svg.rotate(source.randrange(0, 360, 30))
            plant = source.choice(plants)
            bushes += "".join(svg.use(plant, svg.translate(round(place[0]), round(place[1])) + turn
                                      + svg.scale(size)) for place in repeated_places(center, 6.5 * size))
    litter = grit(source, 16, lambda point_x, point_y: -grown(point_x, point_y), (0.5, 1.2), 0)
    content = (soft_patches(defs, "bare", earth, 0.4, wind_drifts(source, 7, 48, (26, 46)))
               + sculpted(defs, "litter", wrapped_marks(litter), mix(earth, "#cdb58c", 0.35), dark, 0.4, 0.6)
               + carpet + bushes)
    return detail_image(content, defs.markup)


def broken_asphalt(fill: str, unit: str) -> str:
    """An old desert road: long ragged cracks with thin branches, seams that were once closed with tar, and
    sand that the wind left in the cracks and in long thin drifts."""
    source = seeded_random(WORLD, unit, 8)
    defs = UnitDefs(WORLD, unit)
    dark, sand = mix(fill, "#000000", 0.65), mix(fill, "#c4a876", 0.5)
    stress = periodic_noise(source, 3, 8)
    long_lines, cracks, sand_cracks, seams = [], [], [], []
    for index, cell in enumerate(periodic_cells(spaced_centers(source, 15, 38))):
        for position, (start, neighbor) in enumerate(cell):
            if index > neighbor:
                continue
            end = cell[(position + 1) % len(cell)][0]
            middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
            strength = stress(*middle)
            if strength < -0.55:
                continue
            if strength > 0.5:
                line = crack_line(source, start, end, 11, 4)
                seams.append(tapered_stroke(line, [source.uniform(1.6, 2.4) for _point in line]))
                continue
            line = crack_line(source, start, end, 6, 3.8)
            if len(line) > 4:
                long_lines.append(line)
            widths = [source.uniform(0.35, 1.15) for _point in line]
            crack = tapered_stroke(line, widths)
            (sand_cracks if source.random() < 0.4 else cracks).append(crack)
    branches = []
    for line in source.sample(long_lines, 12):
        root = source.choice(line[1:-1])
        heading = math.degrees(math.atan2(line[-1][1] - line[0][1], line[-1][0] - line[0][0]))
        heading += source.choice((-1, 1)) * source.uniform(50, 85)
        tip = polar(source.uniform(9, 20), heading, root)
        branch = crack_line(source, root, tip, 5, 2.4)
        branches.append(tapered_stroke(branch, [0.8 * (1 - index / len(branch)) + 0.1
                                                for index in range(len(branch))]))
    gravel = grit(source, 36, periodic_noise(source, 5, 9), (0.5, 1.1), 0)
    content = (soft_patches(defs, "worn", mix(fill, "#8f8674", 0.6), 0.05,
                            random_places(source, 6, 54, (30, 52)))
               + soft_patches(defs, "oily", dark, 0.22, random_places(source, 5, 58, (24, 40)))
               + soft_patches(defs, "blown", sand, 0.1, wind_drifts(source, 6, 54, (36, 60)))
               + svg.path(wrapped_marks(gravel), sand, opacity=0.35)
               + sculpted(defs, "cracks", wrapped_marks(cracks + branches), dark, sand, 0.32, 0.75, 0.6)
               + sculpted(defs, "sand", wrapped_marks(sand_cracks), sand, dark, 0.55, 0.55, 0.5)
               + sculpted(defs, "seams", wrapped_marks(seams, True), dark, sand, 0.2, 0.55, -0.4))
    return detail_image(content, defs.markup)


TEXTURES = {"path": broken_asphalt, "terrain1": wind_ripples, "terrain2": tide_sand,
            "terrain3": dune_grass, "terrain4": scrub_cap}


PROPS = {
    "path": {"flattened-cone": flattened_cone, "pothole": pothole,
             "turned-cone": partial(flattened_cone, center=(18.6, 17.4), turn=112)},
    "terrain1": {"flip-flops": flip_flops, "cattle-skull": cattle_skull,
                 "message-bottle": partial(message_bottle, center=(17, 18.2), turn=-20),
                 "turned-shoes": partial(flip_flops, shoes=(
                     ((12.2, 16.4), 152, True), ((23.6, 19), 191, False))),
                 "buried-skull": partial(cattle_skull, center=(19, 17.2), turn=64, size=0.9,
                                         is_buried=True)},
    "terrain2": {"broken-skull": partial(cattle_skull, center=(18, 17), turn=74, size=0.86,
                                         broken_horn=True),
                 "tumbleweed": tumbleweed, "broken-bottle": broken_bottle,
                 "turned-bottle": partial(message_bottle, center=(18, 19), turn=-118)},
    "terrain3": {"pear": prickly_pear, "turned-pear": partial(prickly_pear, turn=30, pad_count=4),
                 "turned-skull": partial(cattle_skull, center=(18, 18), turn=-128, size=0.95)},
    "terrain4": {"tumbleweed": tumbleweed, "pear": partial(prickly_pear, turn=110),
                 "tumbleweeds": partial(tumbleweed, balls=(((14.4, 15.8), 6.8), ((23.9, 22.2), 4.6)))},
}


def tone(unit: str) -> str:
    """Long light and dark areas that lie across the wind like low dunes."""
    places = wind_drifts(seeded_random(WORLD, unit), 10, 58, (60, 100), TONE_SIZE)
    return soft_tone(unit, SHADE, "#fff3d6", (0.12, 0.05), places)


def sand_and_regret() -> dict[str, Any]:
    return region_record(1, TEXTURES, PROPS, tone)
