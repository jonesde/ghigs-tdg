"""Ground of the Ashen Highs: powder ash, ash over flat rock, slate scree and basalt columns around a road
of ropy lava. The ash is a little warm and the rock a little cool. The ember that is left in the lava and
between the columns is the only strong color."""

from __future__ import annotations

import cmath
import math
import random
from collections.abc import Sequence
from functools import partial
from typing import Any

from .. import svg
from ..color import mix
from ..images import DETAIL_SIZE, detail_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..texture import repeated_places
from .ground_ashen_props import (SHORT_CRACK, STAR_CRACK, ash_boulder, basalt_cluster, burnt_branch,
                                 charred_stump, ember_crack, snapped_skis)
from .ground_marks import (COAL, WORLD, Outline, crack_line, crest_lines, glowing_seams, grit,
                           one_sided_stroke, open_curve, outline_path, periodic_cells, periodic_noise,
                           random_places, region_record, sculpted, shifted, soft_patches, soft_tone,
                           spaced_centers, torus_distance, turned, wash, wrapped_marks, wrapped_offsets,
                           wrapped_plate)


def drift_edge(source: random.Random, width: float) -> list[Point]:
    """The sharp edge of an ash drift. It lies along X and bulges toward +Y."""
    count, bulge = max(7, round(width / 9)), width * source.uniform(0.06, 0.17)
    waves, phase = source.uniform(1.4, 3.2), source.uniform(0, math.pi)
    edge = []
    for index in range(count + 1):
        share = 2 * index / count - 1
        swell = width * 0.03 * math.sin(waves * math.pi * share + phase)
        edge.append((width / 2 * share, (bulge + swell) * (1 - share * share) - bulge * 0.6))
    return edge


def ash_drift(defs: UnitDefs, name: str, edge: Outline, depth: float, paints: Sequence[str]) -> str:
    """The light falls on the back of a drift, which rises softly to its edge, and the shade beyond the
    edge fades out. Both fade at the ends too: their paints are round, and the drift is drawn 20 units wide
    and then stretched."""
    lit, shaded, edge_light, edge_dark = paints
    count, stretch = len(edge) - 1, (edge[-1][0] / 10, depth / 10)
    flat = open_curve([(point_x / stretch[0], point_y / stretch[1]) for point_x, point_y in edge])
    back, front = (f"{flat}L10 {side}-10 {side}Z" for side in (-9.5, 9.5))
    line = tapered_stroke(edge[1:-1], [0.05 + 0.8 * math.sin(math.pi * index / (count - 2)) ** 2
                                       for index in range(count - 1)])
    return defs.shape(name, svg.group(svg.path(front, shaded) + svg.path(back, lit), svg.scale(*stretch))
                      + svg.path(outline_path(shifted(line, 0, 0.6), True), edge_dark, opacity=0.25)
                      + svg.path(outline_path(line, True), edge_light, opacity=0.7))


def powder_ash(fill: str, unit: str) -> str:
    """Fresh ash as deep as snow: drifts with soft backs and sharp edges, with the round pits of cinders
    that fell into it."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#62666e", 0.85), "#fffaf0"
    paints = (defs.radial("lit", (0, 0), 8.6, ((0, light, 0.44), (0.4, light, 0.3), (1, light, 0))),
              defs.radial("shaded", (0, 0), 7.8,
                          ((0, dark, 0.35), (0.35, dark, 0.22), (1, dark, 0))), light, dark)
    drifts, taken = "", []
    for index, center in enumerate(spaced_centers(source, 13, 40)):
        width = source.uniform(84, 136) if index % 3 else source.uniform(40, 64)
        candidates = [(drift_edge(source, width), source.gauss(-34, 13)) for _attempt in range(30)]

        def distance_to_others(candidate: tuple[Outline, float]) -> float:
            points = turned(candidate[0], center, math.radians(candidate[1]))
            return min((torus_distance(point, other) for point in points for other in taken), default=0)

        edge, turn = max(candidates, key=distance_to_others)
        taken += turned(edge, center, math.radians(turn))
        depth = min(30, width * source.uniform(0.32, 0.46))
        drift = ash_drift(defs, f"drift{index}", edge, depth, paints)
        box = turned([(side_x * width / 2, side_y * depth) for side_x in (-1, 1) for side_y in (-1, 1)],
                     center, math.radians(turn))
        drifts += "".join(svg.use(drift, svg.translate(center[0] + offset[0], center[1] + offset[1])
                                  + svg.rotate(round(turn))) for offset in wrapped_offsets(box))
    fallen = periodic_noise(source, 3)
    pits, cinders = [], []
    for center in spaced_centers(source, 36, 9):
        if fallen(*center) < source.uniform(-0.1, 0.6):
            continue
        radius = 0.45 + 1.1 * source.random() ** 2
        pits.append(irregular_outline(source, center, radius, radius * 0.92, 8, 0.15))
        if radius > 0.9:
            size = radius * 0.55
            cinders.append(irregular_outline(source, (center[0] + size * 0.3, center[1] + size * 0.3), size,
                                             size, 5, 0.3))
    content = (wash("#dccba8", 0.16) + drifts
               + sculpted(defs, "pits", wrapped_marks(pits, True), dark, light, 0.7, 0.36, 0.4)
               + svg.path(wrapped_marks(cinders), COAL, opacity=0.28))
    return detail_image(content, defs.markup)


def rock_ledge(source: random.Random, defs: UnitDefs, name: str, has_joint: bool,
               paints: Sequence[str]) -> str:
    """The ragged edge of a rock slab, 80 units long. It lies along X and drops toward +Y. Ash has gathered
    behind it, and a joint may run back into the rock."""
    ash, light, dark = paints
    count, bow, height = 12, source.uniform(-4, 6), 0.0
    edge = []
    for index in range(count + 1):
        share = 2 * index / count - 1
        height = 0.45 * height + source.uniform(-1.8, 1.8)
        edge.append((40 * share + source.uniform(-1.6, 1.6), bow * (1 - share * share) + height))
    joint = ""
    if has_joint:
        root = source.choice(edge[4:-4])
        crack = crack_line(source, root, polar(source.uniform(16, 26), source.gauss(-66, 18), root), 5, 2.4)
        joint = svg.polygon(tapered_stroke(crack, [0.8 * (1 - place / len(crack)) + 0.05
                                                   for place in range(len(crack))]), dark, opacity=0.36)
    foot = one_sided_stroke(edge, [1.8 * (1 - (2 * index / count - 1) ** 2) for index in range(count + 1)])
    line = defs.shape(f"{name}-edge", svg.path(
        svg.polygon_path(edge[1:-1], closed=False), "none"))
    cover = ""
    if ash:
        depth = source.uniform(0.8, 1.5)
        cover = svg.group(svg.path(svg.polygon_path(
            [*((point_x / 4, point_y / depth) for point_x, point_y in edge), (9, -9), (-9, -9)]), ash),
            svg.scale(4, depth))
    return defs.shape(name, cover
                      + svg.use(line, "translate(.6 2.2)", stroke=dark, stroke_width=4, opacity=0.08)
                      + svg.path(outline_path(foot), dark, opacity=0.26) + joint
                      + svg.use(line, None, stroke=light, stroke_width=0.6, opacity=0.4))


def ledge_rock(fill: str, unit: str) -> str:
    """Flat blue-gray rock that breaks off in low ledges. The wind has swept ash against some of their
    edges."""
    source = seeded_random(WORLD, unit, 7)
    defs = UnitDefs(WORLD, unit)
    dark, light, ash = mix(fill, "#33383f", 0.8), mix(fill, "#ffffff", 0.6), mix(fill, "#d8d0c0", 0.8)
    swept = defs.radial("ash", (0, 0), 9, ((0, ash, 0.5), (0.45, ash, 0.36), (1, ash, 0)))
    kinds = [rock_ledge(source, defs, f"l{index}", index in (0, 2, 5),
                        ("" if index == 4 else swept, light, dark))
             for index in range(6)]
    ledges, taken = "", []
    for index, center in enumerate(spaced_centers(source, 20, 33)):
        size = round(source.uniform(0.75, 1.25) if index % 3 else source.uniform(0.4, 0.6), 2)

        def reached(heading: float) -> list[Point]:
            return [polar(80 * size * share, heading, center) for share in (-0.5, -0.25, 0, 0.25, 0.5)]

        def clearance(heading: float) -> float:
            return min((torus_distance(point, other) for point in reached(heading) for other in taken),
                       default=0)

        heading = round(max((source.gauss(13, 6) for _attempt in range(16)), key=clearance))
        taken += reached(heading)
        kind, side = kinds[index % len(kinds)], source.choice((-1, 1))
        box = turned([(side_x * 42 * size, reach) for side_x in (-1, 1) for reach in (-14 * size, 12 * size)],
                     center, math.radians(heading))
        ledges += "".join(svg.use(kind, svg.translate(round(center[0]) + offset[0],
                                                      round(center[1]) + offset[1])
                                  + svg.rotate(heading) + svg.scale(side * size, size))
                          for offset in wrapped_offsets(box))
    chips = grit(source, 40, periodic_noise(source, 4), (0.5, 1.6), 0.1)
    content = (wash("#7f94ad", 0.21)
               + soft_patches(defs, "bare", dark, 0.1, random_places(source, 5, 56, (30, 52)))
               + ledges + sculpted(defs, "chips", wrapped_marks(chips), light, dark, 0.45, 0.35))
    return detail_image(content, defs.markup)


def slate_block(source: random.Random, defs: UnitDefs, name: str, turn: float, light: str, dark: str) -> str:
    """A flat splinter of slate, 20 units long, with its shadow, lit and shaded sides, and a large top. Its
    color comes from whoever uses it."""
    width = source.uniform(5, 7.5)
    corners = [(-1, source.uniform(-0.3, 0.5)), (source.uniform(-0.75, -0.35), -1),
               (source.uniform(0.15, 0.7), -0.85), (1, source.uniform(-0.5, 0.3)),
               (source.uniform(0.2, 0.7), 1), (source.uniform(-0.75, -0.3), 0.8)]
    del corners[source.choice((1, 2, 4, 5))]
    foot = turned([(10 * along, width * across) for along, across in corners], (0, 0), math.radians(turn))
    top = [(point_x * source.uniform(0.74, 0.88) - 0.5, point_y * source.uniform(0.74, 0.88) - 0.6)
           for point_x, point_y in foot]
    lit_sides = shaded_sides = ""
    for index, start in enumerate(foot):
        following = (index + 1) % len(foot)
        end = foot[following]
        side = svg.polygon_path([start, end, top[following], top[index]])
        # The outline runs clockwise, so the outside of an edge lies on its left.
        if (end[1] - start[1]) - (end[0] - start[0]) < 0:
            lit_sides += side
        else:
            shaded_sides += side
    body = defs.shape(f"{name}-body", svg.polygon(foot, None))
    return defs.shape(name, svg.use(body, "translate(1.5 2.2)", fill=dark, opacity=0.4) + svg.use(body)
                      + svg.path(lit_sides, light, opacity=0.38) + svg.path(shaded_sides, dark, opacity=0.38)
                      + svg.polygon(top, light, opacity=0.16))


def slate_scree(fill: str, unit: str) -> str:
    """Slate that slid down the slope in tongues. The blocks rolled farthest and lie at the lower end of each
    tongue with their chips and crumbs behind them. A few are red cinders. Quiet gravel lies between."""
    source = seeded_random(WORLD, unit, 6)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#2b2623", 0.75), mix(fill, "#efe8de", 0.6)
    stones = [slate_block(source, defs, f"r{index}", turn, light, dark)
              for index, turn in enumerate((8, 32, 58, 118, 150))]
    colors = [mix(fill, "#a39c97", 0.35), mix(fill, "#84756b", 0.5), mix(fill, "#8f5d46", 0.36)]
    lying: list[tuple[Point, float]] = []
    crumbs, tongues = [], []
    for index, (center_x, center_y) in enumerate(spaced_centers(source, 8, 52)):
        slide = 52 + source.uniform(-22, 22)
        length = source.uniform(30, 48)
        tongues.append((*polar(-length * 0.3, slide, (center_x, center_y)), length, 0.42, slide))
        for count, sizes, reaches, spread in ((source.choice((1, 2, 2)), (6, 9), (0, 10), 9),
                                              (source.randint(4, 7), (2.4, 4.6), (-18, 13), 10)):
            for _stone in range(count):
                for _attempt in range(30):
                    size = source.uniform(*sizes)
                    along = polar(source.uniform(*reaches), slide, (center_x, center_y))
                    spot = polar(source.gauss(0, spread), slide + 90, along)
                    if all(torus_distance(spot, other) > 0.85 * (size + reach) for other, reach in lying):
                        lying.append((spot, size))
                        break
        for _crumb in range(source.randint(12, 18)):
            along = polar(source.uniform(-32, 24), slide, (center_x, center_y))
            size = 0.6 + 1.7 * source.random() ** 2
            crumbs.append(irregular_outline(source, polar(source.gauss(0, 11), slide + 90, along), size,
                                            size * source.uniform(0.5, 0.8), 4 if size < 1.2 else 5, 0.35))
    heaps = {color: "" for color in colors}
    for (spot_x, spot_y), size in sorted(lying, key=lambda stone: stone[1]):
        factor = svg.number(size / 10, 2)
        # Swapping both axes gives a second shape that is still lit from the north-west.
        factors = source.choice((f"{factor} 0 0 {factor}", f"0 {factor} {factor} 0"))
        stone = source.choice(stones)
        heaps[source.choices(colors, (5, 3, 0 if size > 5 else 2))[0]] += "".join(
            svg.use(stone, f"matrix({factors} {place[0]:g} {place[1]:g})")
            for place in repeated_places((round(spot_x), round(spot_y)), 1.4 * size))
    content = (wash("#a0683f", 0.07)
               + soft_patches(defs, "slid", light, 0.17, tongues)
               + soft_patches(defs, "worn", dark, 0.15, random_places(source, 5, 56, (26, 42)))
               + sculpted(defs, "crumbs", wrapped_marks(crumbs), mix(fill, light, 0.3), dark, 0.45, 0.85, 0.6)
               + "".join(svg.group(stones_of_color, None, fill=color)
                         for color, stones_of_color in heaps.items()))
    return detail_image(content, defs.markup)


def joined_edges(source: random.Random, edges: Sequence[tuple[Point, Point]], count: int) -> list[Outline]:
    """Lines of two or three edges that meet end to end and stay away from each other. Each begins and ends
    somewhere along an edge."""
    lines: list[Outline] = []
    for start, end in source.sample(list(edges), len(edges)):
        line = [start, end]
        for _step in range(source.choice((1, 1, 2))):
            following = [(far[0] + line[-1][0] - near[0], far[1] + line[-1][1] - near[1])
                         for edge in edges for near, far in (edge, edge[::-1])
                         if math.dist(near, line[-1]) < 0.01]
            following = [point for point in following if math.dist(point, line[-2]) > 1]
            if following:
                line.append(source.choice(following))
        others = [point for other_line in lines for point in other_line]
        if len(line) < 3 or any(torus_distance(point, other) < 30 for point in line for other in others):
            continue
        for outer, inner in ((0, 1), (-1, -2)):
            line[outer] = tuple(own + (other - own) * source.uniform(0.1, 0.5)
                                for own, other in zip(line[outer], line[inner]))
        lines.append(line)
        if len(lines) == count:
            break
    return lines


def basalt_columns(fill: str, unit: str) -> str:
    """The blue-gray heads of basalt columns. Some stand higher than the rest, light on top and with a shaded
    side, a few have sunk, and only faint joints part the others. In a few joints the ember still glows."""
    source = seeded_random(WORLD, unit, 3)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#070a14", 0.8), mix(fill, "#d3d8df", 0.6)
    rows, columns = 10, 8
    centers = [(((column + 0.5 * (row % 2)
                  + source.uniform(-0.24, 0.24)) * DETAIL_SIZE / columns) % DETAIL_SIZE,
                ((row + source.uniform(-0.24, 0.24)) * DETAIL_SIZE / rows) % DETAIL_SIZE)
               for row in range(rows) for column in range(columns)]
    cells = periodic_cells(centers)
    levels = [0] * len(cells)
    for index, spot in enumerate(spaced_centers(source, 15, 38)):
        nearest = min(range(len(centers)), key=lambda cell: torus_distance(spot, centers[cell]))
        level = -1 if index % 3 == 2 else 1
        levels[nearest] = level
        if level == 1 and source.random() < 0.4:
            levels[source.choice(cells[nearest])[1]] = 1
    joints, lit_steps, shaded_steps, shadows, level_edges = "", "", "", [], []
    faces: dict[str, list[Outline]] = {"sunk": [], "dull": [], "pale": [], "high": []}
    for index, cell in enumerate(cells):
        corners = [corner for corner, _neighbor in cell]
        kind = {-1: "sunk", 1: "high"}.get(levels[index], source.choice(("dull", "pale", "", "")))
        if kind:
            faces[kind].append(corners)
        for position, (start, neighbor) in enumerate(cell):
            end = corners[(position + 1) % len(corners)]
            step = levels[index] - levels[neighbor]
            if step < 0 or step == 0 and index > neighbor:
                continue
            edge = "".join(svg.polygon_path(shifted((start, end), *offset), closed=False)
                           for offset in wrapped_offsets((start, end)))
            if step == 0:
                joints += edge
                level_edges.append((start, end))
            # The cells run clockwise, so the outside of an edge lies on its left.
            elif (end[1] - start[1]) - (end[0] - start[0]) < 0:
                lit_steps += edge
            else:
                shaded_steps += edge
                reach = 1.3 * step
                shadows.append([start, end, (end[0] + 0.8 * reach, end[1] + reach),
                                (start[0] + 0.8 * reach, start[1] + reach)])
    warm_joints = [(line, [1.35 * math.sin(math.pi * index / (len(line) - 1)) for index in range(len(line))])
                   for line in joined_edges(source, level_edges, 6)]
    top = defs.linear("top", (0.1, 0), (0.9, 1), ((0, light, 0.24), (1, light, 0.11)), box_relative=True)
    plain = "".join(svg.path(wrapped_marks(faces[kind]), paint, opacity=opacity)
                    for kind, paint, opacity in (("sunk", dark, 0.14), ("dull", dark, 0.07),
                                                 ("pale", light, 0.06)))
    seams = defs.shape("joints", svg.path(joints, "none", stroke_width=0.6))
    chips = grit(source, 30, periodic_noise(source, 4), (0.5, 1.5), 0.1)
    content = (wash("#5a6f92", 0.12) + plain
               + "".join(wrapped_plate(corners, top) for corners in faces["high"])
               + svg.use(seams, "translate(.4 .5)", stroke=light, opacity=0.2)
               + svg.use(seams, None, stroke=dark, opacity=0.45)
               + svg.path(wrapped_marks(shadows), dark, opacity=0.36)
               + svg.path(shaded_steps, "none", stroke=dark, stroke_width=0.7, opacity=0.4)
               + svg.path(lit_steps, "none", stroke=light, stroke_width=0.7, opacity=0.36)
               + sculpted(defs, "chips", wrapped_marks(chips), light, dark, 0.5, 0.35)
               + glowing_seams(defs, warm_joints, 0.16))
    return detail_image(content, defs.markup)


def ember_fissure(source: random.Random, fold: Outline, width: float) -> list[tuple[Outline, Sequence[float]]]:
    """A ragged crack along a fold, widest near its middle and thinner toward both ends, with one or two thin
    branches that cross to the next fold. Returns the lines and their widths."""
    line = [(point_x + source.uniform(-1.3, 1.3), point_y + source.uniform(-1.3, 1.3))
            for point_x, point_y in fold]
    last, widest = len(line) - 1, source.uniform(0.3, 0.7)
    widths = []
    for index in range(last + 1):
        share = index / last
        rise = share / widest if share < widest else (1 - share) / (1 - widest)
        widths.append(width * rise ** 0.8 * source.uniform(0.85, 1.1))
    heading = math.degrees(math.atan2(line[-1][1] - line[0][1], line[-1][0] - line[0][0]))
    strands = [(line, widths)]
    for root, side in zip(source.sample(range(1, last), min(last - 1, source.choice((1, 2, 2)))), (-1, 1)):
        tip = polar(source.uniform(7, 14), heading + side * source.uniform(40, 70), line[root])
        branch = crack_line(source, line[root], tip, 4.5, 1.6)
        strands.append((branch, [0.6 * widths[root] * (1 - index / (len(branch) - 1))
                                 for index in range(len(branch))]))
    return strands


def lava_road(fill: str, unit: str) -> str:
    """A road on an old lava flow. The skin of the flow lies in long ropes that swing around each other and
    run out where traffic wore them flat. Clinker and soot have gathered beside them, and here and there the
    skin has torn and the ember below it glows."""
    source = seeded_random(WORLD, unit, 11)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#000000", 0.6), mix(fill, "#a5a7ab", 0.4)
    swing, wrinkled = periodic_noise(source, 2, 6), periodic_noise(source, 3, 8)

    def folds(point_x: float, point_y: float) -> complex:
        phase = 2 * math.pi * (-6 * point_x + 18 * point_y) / DETAIL_SIZE + 8.5 * swing(point_x, point_y)
        return cmath.rect(max(0.01, 0.62 + 0.62 * wrinkled(point_x, point_y)), phase)

    ropes, fissures, torn = [], [], []
    for line in crest_lines(source, folds, 0.34, 10.5, 7.5, (3, 7)):
        count = len(line)
        widths = [0.1 + 4.8 * min(1, abs(folds(*point))) * min(1, 0.42 * min(index, count - 1 - index))
                  * source.uniform(0.85, 1.1) for index, point in enumerate(line)]
        ropes.append(tapered_stroke(line, widths))
        if count > 5 and all(torus_distance(line[count // 2], other) > 56 for other in torn):
            torn.append(line[count // 2])
            fold = line[source.randint(0, 1):][:source.choice((4, 5, 6, 7))]
            fissures += ember_fissure(source, shifted(fold, 0.9, 2), 0.4 * len(fold) - source.uniform(0, 0.6))
    lumps = [irregular_outline(source, center, radius, radius * source.uniform(0.65, 0.95), 6, 0.3)
             for center in spaced_centers(source, 32, 14) if wrinkled(*center) < 0
             for radius in (0.6 + 1.6 * source.random() ** 2.2,)]
    body = defs.shape("ropes", svg.path(wrapped_marks(ropes, True), None))
    content = (soft_patches(defs, "ash", mix(fill, "#8f8f90", 0.5), 0.18,
                            random_places(source, 6, 54, (28, 50)))
               + svg.use(body, "translate(.8 1.1)", fill=dark, opacity=0.38)
               + svg.use(body, "translate(-.4 -.5)", fill=light, opacity=0.3)
               + svg.use(body, None, fill=mix(fill, light, 0.07))
               + sculpted(defs, "lumps", wrapped_marks(lumps), mix(fill, light, 0.4), dark, 0.6, 0.9, 0.6)
               + soft_patches(defs, "soot", dark, 0.3, random_places(source, 7, 50, (28, 48)))
               + glowing_seams(defs, fissures, 0.24))
    return detail_image(content, defs.markup)


TEXTURES = {"path": lava_road, "terrain1": powder_ash, "terrain2": ledge_rock, "terrain3": slate_scree,
            "terrain4": basalt_columns}


PROPS = {
    "path": {"ember-crack": ember_crack, "short-crack": partial(ember_crack, strands=SHORT_CRACK, turn=14),
             "star-crack": partial(ember_crack, strands=STAR_CRACK, turn=50)},
    "terrain1": {"stump": charred_stump, "skis": snapped_skis,
                 "turned-skis": partial(snapped_skis, turn=62, side=-1),
                 "boulders": partial(ash_boulder,
                                     rocks=(((14.6, 15.4), 6.6, 4.8, 24, 7), ((22, 21.6), 4.4, 3.2, -52, 6)))},
    "terrain2": {"boulder": ash_boulder,
                 "sharp-boulder": partial(ash_boulder, rocks=(((17.6, 17), 7.6, 5.2, 58, 6),)),
                 "branch": burnt_branch, "skis": partial(snapped_skis, turn=14, side=-1),
                 "turned-skis": partial(snapped_skis, turn=-62)},
    "terrain3": {"branch": partial(burnt_branch, turn=64), "stump": partial(charred_stump, turn=25, radius=5.9),
                 "broken-branch": partial(burnt_branch, turn=158, side=-1, is_broken=True)},
    "terrain4": {"columns": basalt_cluster,
                 "turned-columns": partial(basalt_cluster, standing=(
                     (22.4, 13, 3.6, 0.9), (16.2, 12, 3.4, 0.25), (22.6, 19.6, 3.3, 0.4)),
                     fallen_place=((13.6, 21.4), 38))},
}


def tone(unit: str) -> str:
    return soft_tone(unit, "#23262c", "#ffffff", (0.12, 0.05))


def ashen_highs() -> dict[str, Any]:
    return region_record(2, TEXTURES, PROPS, tone)
