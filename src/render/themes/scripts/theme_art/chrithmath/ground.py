"""The three grounds. Each surface is painted in layers: large soft forms, the material itself in
patches, and calm areas between them."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from typing import Any

from .. import svg
from ..color import darken, lighten, mix
from ..images import DETAIL_SIZE, TONE_SIZE, detail_image, prop_image
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from . import palette

WORLD = "chrithmath"

Field = Callable[[float, float], float]
# Draws the detail texture from the fill of its surface, and draws one prop in a tile box.
SurfacePainters = tuple[Callable[[UnitDefs, str], str], Sequence[Callable[[UnitDefs], str]]]

# Grid cells along one side of a texture when a field is turned into contour lines.
CONTOUR_CELLS = 54


def periodic_noise(random_source: random.Random, size: float, slowest: float, fastest: float,
                   ridge_degrees: float = 0, stretch: float = 1) -> Field:
    """Smooth random values, mostly between -1 and 1, that continue across the edges of the
    texture. `slowest` and `fastest` count waves per texture side. `ridge_degrees` with a
    `stretch` above 1 draws the shapes out in that direction."""
    waves = []
    reach = math.ceil(fastest)
    for count_x in range(-reach, reach + 1):
        for count_y in range(0, reach + 1):
            if count_y == 0 and count_x <= 0:
                continue
            direction_x, direction_y = polar(1, ridge_degrees)
            along = (count_x * direction_x + count_y * direction_y) * stretch
            across = count_y * direction_x - count_x * direction_y
            frequency = math.hypot(along, across)
            if slowest <= frequency <= fastest:
                waves.append((count_x, count_y, random_source.uniform(0, 2 * math.pi),
                              random_source.gauss(0, 1) / frequency))
    scale = 0.7 / math.sqrt(sum(weight ** 2 for *_wave, weight in waves) / 2)
    turn = 2 * math.pi / size

    def value(position_x: float, position_y: float) -> float:
        return scale * sum(weight * math.cos(turn * (count_x * position_x + count_y * position_y) + phase)
                           for count_x, count_y, phase, weight in waves)

    return value


def lit_from_north_west(height: Field, distance: float) -> Field:
    """How strongly each place of a relief faces the light: positive on slopes that rise toward the
    south-east."""
    step = distance / math.sqrt(8)
    return lambda position_x, position_y: (height(position_x + step, position_y + step)
                                           - height(position_x - step, position_y - step))


class ContourMap:
    """A field on a grid, and the areas above a level as one smooth path. The areas go on for a few
    cells outside the texture, so both sides of an edge are cut from the same line."""

    MARGIN = 2

    def __init__(self, field: Field, size: float, cells: int = CONTOUR_CELLS) -> None:
        self.cells = cells
        self.cell = size / cells
        self.values = [[field(column * self.cell, row * self.cell) for column in range(cells)]
                       for row in range(cells)]
        self.ordered = sorted(value for line in self.values for value in line)

    def evened(self, radius: float) -> ContourMap:
        """Divides every value by the usual strength around it, so no part of the texture is much
        busier than another. An uneven texture shows its repeat."""
        reach = round(radius / self.cell)
        window = range(-reach, reach + 1)
        squares = [[value ** 2 for value in line] for line in self.values]
        for _axis in range(2):
            means = [[sum(line[(column + offset) % self.cells] for offset in window) / len(window)
                      for column in range(self.cells)] for line in squares]
            squares = [list(line) for line in zip(*means)]
        for line, strengths in zip(self.values, squares):
            line[:] = [value / math.sqrt(strength + 1e-9) for value, strength in zip(line, strengths)]
        self.ordered = sorted(value for line in self.values for value in line)
        return self

    def value_at(self, position: Point) -> float:
        column, row = (round(value / self.cell) % self.cells for value in position)
        return self.values[row][column]

    def level_at(self, share: float) -> float:
        """The level that `share` of the area lies above, 0 to 1."""
        return self.ordered[min(int((1 - share) * len(self.ordered)), len(self.ordered) - 1)]

    def share_above(self, share: float, tolerance: float = 0.25, smallest: float = 8) -> str:
        """The highest part of the field, as a share of the area."""
        return self.area_above(self.level_at(share), tolerance, smallest)

    def area_above(self, level: float, tolerance: float, smallest: float) -> str:
        """Marching squares. Every crossing leads to the next one along the border of the area."""
        first, last = -self.MARGIN, self.cells + self.MARGIN
        next_crossings: dict[tuple, tuple] = {}
        points: dict[tuple, Point] = {}

        def value(column: int, row: int) -> float:
            if not (first <= column <= last and first <= row <= last):
                return level - 1
            return self.values[row % self.cells][column % self.cells]

        for row in range(first - 1, last + 1):
            for column in range(first - 1, last + 1):
                corners = [(column, row), (column + 1, row), (column + 1, row + 1), (column, row + 1)]
                heights = [value(*corner) - level for corner in corners]
                exits, entries = [], []
                for index in range(4):
                    own, following = heights[index], heights[(index + 1) % 4]
                    if (own > 0) == (following > 0):
                        continue
                    start, end = corners[index], corners[(index + 1) % 4]
                    crossing = tuple(sorted((start, end)))
                    share = own / (own - following)
                    points[crossing] = ((start[0] + (end[0] - start[0]) * share) * self.cell,
                                        (start[1] + (end[1] - start[1]) * share) * self.cell)
                    (exits if own > 0 else entries).append((index, crossing))
                for index, crossing in exits:
                    next_crossings[crossing] = min(entries, key=lambda entry: (entry[0] - index) % 4)[1]
        path_data = ""
        while next_crossings:
            crossing = next(iter(next_crossings))
            loop = []
            while crossing in next_crossings:
                loop.append(crossing)
                crossing = next_crossings.pop(crossing)
            corners = [points[crossing] for crossing in loop]
            area = abs(sum(corners[index - 1][0] * point[1] - point[0] * corners[index - 1][1]
                           for index, point in enumerate(corners))) / 2
            if area >= smallest:
                path_data += rounded_loop(self._simplified(loop, points, tolerance))
        return path_data

    def _simplified(self, loop: list[tuple], points: dict[tuple, Point],
                    tolerance: float) -> list[Point]:
        """Drops points that lie almost on the line between their neighbors. Which of two neighbors
        goes first depends only on its place in the texture, so opposite edges stay equal."""
        remaining = loop
        for turn in range(12):
            order = [self._drop_order(crossing, turn) for crossing in remaining]
            kept = []
            for index, crossing in enumerate(remaining):
                following = (index + 1) % len(remaining)
                goes_first = order[index] < order[index - 1] and order[index] < order[following]
                before, after = points[remaining[index - 1]], points[remaining[following]]
                on_line = _line_distance(points[crossing], before, after) < tolerance
                if not (goes_first and on_line and len(remaining) > 6):
                    kept.append(crossing)
            remaining = kept
        return [points[crossing] for crossing in remaining]

    def _drop_order(self, crossing: tuple, turn: int) -> int:
        (column, row), (end_column, _end_row) = crossing
        mixed = ((column % self.cells) * 7919 + (row % self.cells) * 104729
                 + (end_column - column) * 1299709 + turn * 15485863)
        return mixed * 2654435761 % 2 ** 32


def _line_distance(point: Point, start: Point, end: Point) -> float:
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    length = math.hypot(delta_x, delta_y) or 1.0
    return abs(delta_y * (point[0] - start[0]) - delta_x * (point[1] - start[1])) / length


def rounded_loop(points: Sequence[Point]) -> str:
    """A closed curve through the middles of the edges."""
    if len(points) < 3:
        return ""
    path_data = "M" + svg.numbers(_middle(points[-1], points[0]))
    for corner, following in zip(points, [*points[1:], points[0]]):
        path_data += "Q" + svg.numbers((*corner, *_middle(corner, following)))
    return path_data + "Z"


def _middle(start: Point, end: Point) -> Point:
    return (start[0] + end[0]) / 2, (start[1] + end[1]) / 2


def scattered_shapes(random_source: random.Random, shapes: Sequence[str], centers: Sequence[Point],
                     reach: float, heading: Callable[[Point], float] | None = None) -> str:
    """Shared drawings, for example a clump of grass, at `centers`. `heading` gives the degrees each
    is turned by, and without it they point anywhere."""
    markup = ""
    for center in centers:
        shape = random_source.choice(shapes)
        degrees = round(heading(center) if heading else random_source.uniform(0, 360))
        for left, top in repeated_places((round(center[0]), round(center[1])), reach):
            markup += svg.use(shape, svg.translate(left, top) + svg.rotate(degrees))
    return markup


def brush_stroke(start: Point, length: float, degrees: float, bend: float = 0) -> str:
    """One stroke that leaves `start` toward `degrees`, curved by `bend` degrees."""
    end_x, end_y = polar(length, degrees)
    if not bend:
        return f"M{svg.numbers(start, 1)}l{svg.numbers((end_x, end_y), 1)}"
    middle_x, middle_y = polar(length * 0.55, degrees - bend)
    return f"M{svg.numbers(start, 1)}q{svg.numbers((middle_x, middle_y, end_x, end_y), 1)}"


def packed_stones(random_source: random.Random, size: float, columns: int, rows: int,
                  gap: float) -> list[tuple[Point, list[Point]]]:
    """Paving stones in uneven courses, each with its center: the cells of a jittered brick grid,
    moved apart by `gap`. `rows` has to be even, or the courses do not fit at the edge."""
    width, depth = size / columns, size / rows
    centers = [((column + 0.5 * (row % 2) + random_source.uniform(-0.24, 0.24)) * width,
                (row + 0.5 + random_source.uniform(-0.2, 0.2)) * depth)
               for row in range(rows) for column in range(columns)]
    stones = []
    for center_x, center_y in centers:
        outline = [(center_x - size, center_y - size), (center_x + size, center_y - size),
                   (center_x + size, center_y + size), (center_x - size, center_y + size)]
        for other_x, other_y in centers:
            delta_x = (other_x - center_x + size / 2) % size - size / 2
            delta_y = (other_y - center_y + size / 2) % size - size / 2
            distance = math.hypot(delta_x, delta_y)
            if 0 < distance < 3 * width:
                toward_other = (delta_x / distance, delta_y / distance)
                outline = _cut_half(outline, (center_x, center_y), toward_other, (distance - gap) / 2)
        stones.append(((center_x, center_y), outline))
    return stones


def _cut_half(outline: list[Point], center: Point, normal: Point, distance: float) -> list[Point]:
    """Keeps the part of an outline that lies less than `distance` from `center` along `normal`."""
    kept: list[Point] = []
    depths = [(point[0] - center[0]) * normal[0] + (point[1] - center[1]) * normal[1] - distance
              for point in outline]
    for index, point in enumerate(outline):
        before, own, last = depths[index - 1], depths[index], outline[index - 1]
        if (before > 0) != (own > 0):
            share = before / (before - own)
            kept.append((last[0] + (point[0] - last[0]) * share,
                         last[1] + (point[1] - last[1]) * share))
        if own <= 0:
            kept.append(point)
    return kept


# The Yule Vale

def yule_path(defs: UnitDefs, fill: str) -> str:
    """Rounded cobbles in uneven courses. Frost lies on some of them, in patches."""
    source = seeded_random(WORLD, 0, "path")
    frost = periodic_noise(source, DETAIL_SIZE, 2, 5)
    tones = ["", "", ""]
    for center, stone in packed_stones(source, DETAIL_SIZE, 15, 16, 4.6):
        tone = 2 if frost(*center) + source.uniform(-0.4, 0.4) > 0.75 else source.randrange(2)
        for left, top in repeated_places(center, 9):
            shift_x, shift_y = left - center[0], top - center[1]
            tones[tone] += svg.polygon_path([(point[0] + shift_x, point[1] + shift_y) for point in stone])
    shapes = [defs.shape(f"stones{index}", svg.path(path_data, None))
              for index, path_data in enumerate(tones)]

    def layer(colors: Sequence[str], width: float, shift: float) -> str:
        """All stones once. The stroke in the color of the stone rounds its corners."""
        stones = "".join(svg.use(shape, fill=color, stroke=color) for shape, color in zip(shapes, colors))
        return svg.group(stones, svg.translate(shift, shift * 1.2), stroke_width=width)

    joint, shade, edge = darken(fill, 0.14), darken(fill, 0.32), lighten(fill, 0.11)
    tops = (darken(fill, 0.05), lighten(fill, 0.015), mix(fill, "#8f8d9c", 0.1))
    return (svg.rect(0, 0, DETAIL_SIZE, DETAIL_SIZE, joint) + layer((shade, shade, shade), 3.6, 0.55)
            + layer((edge, edge, "#5f5a68"), 3.5, -0.2) + layer(tops, 3, 0.15))


def yule_snow(defs: UnitDefs, fill: str) -> str:
    """Wind-blown snow: long soft drifts that bend a little, with a lit side and a cool shadow side."""
    source = seeded_random(WORLD, 0, "terrain1", 24)
    swell = periodic_noise(source, DETAIL_SIZE, 3, 7, ridge_degrees=-20, stretch=2.8)
    bend = periodic_noise(source, DETAIL_SIZE, 1, 2.3)
    relief = lit_from_north_west(lambda left, top: -abs(swell(left, top + 8 * bend(left, top))), 6)
    light = ContourMap(relief, DETAIL_SIZE, 45).evened(26)
    markup = "".join(svg.path(light.share_above(share, 0.7), "#fff", opacity=opacity)
                     for share, opacity in ((0.32, 0.35), (0.12, 0.45)))
    dark = ContourMap(lambda left, top: -relief(left, top), DETAIL_SIZE, 45).evened(26)
    markup += "".join(svg.path(dark.share_above(share, 0.7), "#93a7cc", opacity=opacity)
                      for share, opacity in ((0.36, 0.08), (0.2, 0.09), (0.08, 0.09)))
    texture = SeamlessTexture(DETAIL_SIZE)
    glints = "".join(f"M{svg.numbers(center, 1)}h0" for center in texture.scatter(source, 60, 14)
                     if dark.value_at(center) < 0 and 1 < min(center) and max(center) < DETAIL_SIZE - 1)
    return markup + svg.path(glints, None, stroke="#a9b9d6", stroke_width=0.7, opacity=0.4)


def yule_frosted_grass(defs: UnitDefs, fill: str) -> str:
    """Frosted tussocks of sage grass between tongues of thin snow, which lie the way the wind blows."""
    source = seeded_random(WORLD, 0, "terrain2")
    streaks = periodic_noise(source, DETAIL_SIZE, 5, 12, ridge_degrees=-20, stretch=2.6)
    bend = periodic_noise(source, DETAIL_SIZE, 1, 2.3)
    cover = ContourMap(lambda left, top: streaks(left, top + 8 * bend(left, top)), DETAIL_SIZE, 45)
    cover.evened(30)
    snow = "".join(svg.path(cover.share_above(share, 0.9, 20), "#f8fbfb", opacity=opacity)
                   for share, opacity in ((0.4, 0.21), (0.27, 0.21), (0.14, 0.17)))
    tussocks = [defs.shape(f"g{index}", grass_tussock(source, 13, 5)) for index in range(3)]
    clumps = []
    for index in range(4):
        places = [polar(4.6, 120 * step + source.uniform(-25, 25))
                  for step in range(source.choice((2, 3, 3)))]
        clumps.append(defs.shape(f"c{index}", "".join(
            svg.use(source.choice(tussocks),
                    svg.translate(*place) + svg.rotate(round(source.uniform(-60, 60))))
            for place in places)))
    centers = [center for center in SeamlessTexture(DETAIL_SIZE).scatter(source, 70, 16)
               if cover.value_at(center) < 0.25]
    wind = periodic_noise(source, DETAIL_SIZE, 1, 3)
    return snow + scattered_shapes(source, clumps, centers, 14, lambda center: 50 * wind(*center) - 50)


def grass_tussock(random_source: random.Random, blade_count: int, length: float) -> str:
    """From straight above: blades that bend outward from one root, longer on the side the wind blows
    to, and frost on some of the tips."""
    blades = tips = ""
    for index in range(blade_count):
        degrees = 360 * (index + random_source.uniform(-0.4, 0.4)) / blade_count
        reach = length * random_source.uniform(0.45, 0.8) * (1 + 0.45 * math.cos(math.radians(degrees)))
        blades += brush_stroke(polar(0.3, degrees), reach, degrees * 0.86, random_source.uniform(-30, 30))
        if random_source.random() < 0.55:
            tips += brush_stroke(polar(reach * 0.6, degrees), reach * 0.45, degrees * 0.8)
    return (svg.path(blades, "none", stroke="#87a291", stroke_width=0.7, opacity=0.6)
            + svg.path(tips, None, stroke="#e6efe9", stroke_width=0.6, opacity=0.75))


def yule_moss(defs: UnitDefs, fill: str) -> str:
    """Low mounds of moss, overgrown with clover in patches, and a dusting of frost in the hollows."""
    source = seeded_random(WORLD, 0, "terrain3", 2)
    mounds = periodic_noise(source, DETAIL_SIZE, 3, 6.5)
    relief = lit_from_north_west(mounds, 7)
    light = ContourMap(relief, DETAIL_SIZE, 36).evened(30)
    dark = ContourMap(lambda left, top: -relief(left, top), DETAIL_SIZE, 36).evened(30)
    moss = "".join(svg.path(field.share_above(share, 1.1, 24), color, digits=0, opacity=opacity)
                   for field, color, opacity, share in (
                       (light, "#b4cdbb", 0.12, 0.36), (light, "#b4cdbb", 0.12, 0.14),
                       (dark, "#4c765f", 0.1, 0.32)))
    texture = SeamlessTexture(DETAIL_SIZE)
    tufts = [defs.shape(f"m{index}", moss_tufts(source)) for index in range(2)]
    nap = scattered_shapes(source, tufts, texture.scatter(source, 18, 32), 13)
    growth = periodic_noise(source, DETAIL_SIZE, 2, 5)
    clover = [defs.shape(f"c{index}", clover_patch(source, 8)) for index in range(2)]
    leaves = scattered_shapes(source, clover, [center for center in texture.scatter(source, 80, 15)
                                               if growth(*center) > 0.25], 15)
    flakes = [defs.shape(f"f{index}", loose_flakes(source, 1.3)) for index in range(3)]
    frost = scattered_shapes(source, flakes, [center for center in texture.scatter(source, 160, 10)
                                              if mounds(*center) < -0.8], 15)
    return moss + nap + leaves + svg.group(frost, None, stroke="#f1f8f5", opacity=0.4)


def loose_flakes(random_source: random.Random, reach: float) -> str:
    """Dots of three sizes, the small ones farthest out."""
    markup = ""
    for size, count, spread in ((3, 4, 2), (1.9, 7, 2.8), (1, 10, 4.2)):
        dots = "".join(f"M{svg.numbers([random_source.gauss(0, spread * reach) for _axis in (0, 1)], 1)}h0"
                       for _flake in range(count))
        markup += svg.path(dots, None, stroke_width=size)
    return markup


def moss_tufts(random_source: random.Random) -> str:
    """Tiny curved strokes in small sprays."""
    paths = ["", ""]
    for _spray in range(9):
        root = polar(12 * math.sqrt(random_source.random()), random_source.uniform(0, 360))
        degrees = random_source.uniform(0, 360)
        for side in (-1, 0, 1):
            length = random_source.uniform(1.2, 2.2)
            paths[side == 0] += brush_stroke(root, length, degrees + 42 * side, 15 * side)
    return "".join(svg.path(path_data, "none", stroke=color, stroke_width=0.5, opacity=0.5)
                   for path_data, color in zip(paths, ("#547e67", "#c9dccd")))


def clover_patch(random_source: random.Random, plant_count: int) -> str:
    """Three-leaved clovers side by side. A leaf is a line of no length with a round cap."""
    sizes: dict[float, str] = {3: "", 3.8: ""}
    hearts = ""
    for index in range(plant_count):
        center = polar(3.6 * math.sqrt(index + 0.2),
                       137.5 * index + random_source.uniform(-15, 15))
        size, turn = random_source.choice(list(sizes)), random_source.uniform(0, 120)
        for leaf in range(3):
            sizes[size] += f"M{svg.numbers(polar(size * 0.55, turn + 120 * leaf, center), 1)}h0"
            hearts += brush_stroke(center, size * 0.55, turn + 120 * leaf)

    def layer(color: str, grow: float, factor: float = 1, opacity: float | None = None) -> str:
        return "".join(svg.path(path_data, None, stroke=color, stroke_width=size * factor + grow,
                                opacity=opacity) for size, path_data in sizes.items())

    return (layer("#4c765f", 1, 1, 0.3) + layer("#789f86", 0) + layer("#8fb09a", 0, 0.6)
            + svg.path(hearts, None, stroke="#a5bfad", stroke_width=0.6))


def yule_needles(defs: UnitDefs, fill: str) -> str:
    """The floor of a fir wood: layers of fallen needles and a few small twigs."""
    source = seeded_random(WORLD, 0, "terrain4")
    hollows = ContourMap(periodic_noise(source, DETAIL_SIZE, 3, 7), DETAIL_SIZE, 40).evened(30)
    ground = "".join(svg.path(hollows.share_above(share, 0.8, 16), "#2c4a3a", digits=0, opacity=0.13)
                     for share in (0.42, 0.2))
    drift = periodic_noise(source, DETAIL_SIZE, 1, 3)
    texture = SeamlessTexture(DETAIL_SIZE)
    litter = [defs.shape(f"n{index}", needle_litter(source, 20, 12)) for index in range(4)]
    twigs = [defs.shape(f"t{index}", fir_twig(source, 13)) for index in range(2)]
    fallen = scattered_shapes(source, litter, texture.scatter(source, 66, 15), 16,
                              lambda center: 90 * drift(*center) + source.gauss(0, 30))
    broken = scattered_shapes(source, twigs, texture.scatter(source, 10, 40), 16)
    return ground + svg.group(fallen + broken, None, fill="none", stroke_width=0.65, opacity=0.55)


def needle_litter(random_source: random.Random, needle_count: int, reach: float) -> str:
    """Loose needles, dark, frosted and brown, that lie roughly the same way."""
    paths = ["", "", ""]
    for _needle in range(needle_count):
        start = polar(reach * math.sqrt(random_source.random()), random_source.uniform(0, 360))
        color_index = random_source.choices((0, 1, 2), (5, 4, 2))[0]
        length, degrees = random_source.uniform(3, 6), random_source.gauss(0, 48)
        paths[color_index] += brush_stroke(start, length, degrees + 180 * random_source.randrange(2),
                                           random_source.uniform(-9, 9))
    return "".join(svg.path(path_data, None, stroke=color)
                   for path_data, color in zip(paths, ("#2b4a3a", "#709a80", "#94805a")) if path_data)


def fir_twig(random_source: random.Random, length: float) -> str:
    """A twig with needles on both sides, shorter toward the tip."""
    needles = ""
    for index in range(11):
        along = length * (index / 11 - 0.5)
        for side in (-1, 1):
            needles += brush_stroke((along, 0), (3.4 - 0.18 * index) * random_source.uniform(0.85, 1.1),
                                    side * random_source.uniform(38, 52), side * 10)
    stem = svg.line(-length / 2, 0, length / 2, 0, "#94805a", 0.8)
    return svg.path(needles, None, stroke="#243f31") + stem


def soft_tone(region_id: int, shade: str, glow: str, shade_opacity: float, glow_opacity: float) -> str:
    """Wide areas of light and shade over the whole board, which also hide the repeat of the
    surface textures."""
    defs, texture = UnitDefs(WORLD, f"ground{region_id}-tone"), SeamlessTexture(TONE_SIZE)
    source = seeded_random(WORLD, region_id, "tone")
    paints = [defs.radial(name, (0, 0), 10, ((0, color, opacity), (0.5, color, opacity * 0.55), (1, color, 0)))
              for name, color, opacity in (("shade", shade, shade_opacity), ("glow", glow, glow_opacity))]
    for index, center in enumerate(texture.scatter(source, 12, 58)):
        size = svg.scale(source.uniform(5, 8), source.uniform(3.4, 5))
        shape = svg.rotate(source.uniform(-60, 20)) + size
        texture.stamp(lambda left, top: svg.circle(0, 0, 10, paints[index % 2],
                                                   transform=svg.translate(left, top) + shape), *center)
    return texture.image(defs.markup)


def region_ground(region_id: int, painters: dict[str, SurfacePainters], tone: str) -> dict[str, Any]:
    """The JSON record of one region. `painters` names the detail texture and the props of every
    surface, path first and terrain in rising order."""
    region = palette.REGIONS[region_id]
    surfaces = {}
    for surface, (paint_detail, paint_props) in painters.items():
        fill = region.fill(surface)
        defs = UnitDefs(WORLD, f"ground{region_id}-{surface}")
        content = paint_detail(defs, fill)
        decorations = []
        for index, paint_prop in enumerate(paint_props):
            prop_defs = UnitDefs(WORLD, f"ground{region_id}-{surface}-{index}")
            prop = paint_prop(prop_defs)
            decorations.append(prop_image(prop, prop_defs.markup))
        surfaces[surface] = {"fill": fill, "detail": detail_image(content, defs.markup),
                             "decorations": decorations}
    return {"id": region_id, "ground": {
        "surfaces": surfaces, "tone": tone, "cliff": region.cliff, "rim": region.rim,
        "track": region.track, "void": region.void}}


def yule_vale() -> dict[str, Any]:
    painters = {
        "path": (yule_path, (frozen_puddle, blown_snow)),
        "terrain1": (yule_snow, (snowy_fir, young_firs, buried_sled, hare_track)),
        "terrain2": (yule_frosted_grass, (birch_logs, holly_sprig, young_firs)),
        "terrain3": (yule_moss, (holly_sprig, birch_logs)),
        "terrain4": (yule_needles, (bare_fir, pine_cones)),
    }
    return region_ground(0, painters, soft_tone(0, "#26386c", "#fff1d0", 0.12, 0.045))


# Props of the Yule Vale, lit from the north-west. Their outlines are thin and in a dark shade of
# their own color, so they stay quieter than towers and enemies.

SNOW, SNOW_SHADE = "#e6edef", "#b9c8da"


def fir_crown(defs: UnitDefs, snowy: bool) -> str:
    """The id of a fir from exactly above, 10 units in radius: three whorls of broad boughs around the
    tip, the upper ones smaller and lighter, with snow where the light comes from."""
    dark, mid, light = palette.FIR
    source = seeded_random(WORLD, "fir")
    turns = [round(40 * (step + source.uniform(-0.2, 0.2))) for step in range(9)]
    half = [(0, -1.2), (2.2, -2.3), (2.6, -1.6), (4.5, -2.6), (4.9, -1.7), (6.7, -2.2), (7.1, -1.3),
            (8.6, -1.4), (10, 0)]
    bough = defs.shape("b", svg.polygon([*half, *((left, -top) for left, top in reversed(half[:-1]))],
                                        None))
    whorl = defs.shape("w", "".join(svg.use(bough, svg.rotate(turn)) for turn in turns))
    ribs = defs.shape("ribs", svg.path(
        "".join(f"M0 0L{svg.numbers(polar(8, turn), 0)}" for turn in turns), None))
    crown = ""
    for size, twist, color in ((1, 0, mix(dark, mid, 0.25)), (0.7, 20, mix(dark, mid, 0.75)),
                               (0.42, -9, mix(mid, light, 0.3))):
        place = svg.rotate(twist) + svg.scale(size)
        line_width = 0.6 / size
        crown += (svg.use(whorl, "translate(.7 .9)" + place, fill="#000", opacity=0.3)
                  + svg.use(whorl, place, fill=color, stroke=mix(dark, palette.INK, 0.3),
                            stroke_width=line_width))
        if size > 0.5:
            crown += svg.use(ribs, place, stroke=mix(color, light, 0.35), stroke_width=line_width)
        snow = ""
        for turn in turns if snowy else ():
            facing = math.cos(math.radians(turn + twist - 225))
            if facing > -0.2:
                start = size * (5.6 - 2 * facing + source.uniform(-0.6, 0.6))
                snow += (f"M{svg.numbers(polar(start, turn + twist), 1)}"
                         f"L{svg.numbers(polar(8.3 * size, turn + twist), 1)}")
        if snow and size > 0.5:
            crown += svg.path(snow, None, stroke=SNOW_SHADE, stroke_width=2.7 * size ** 0.6)
        if snow:
            crown += svg.path(snow, None, stroke=SNOW, stroke_width=1.9 * size ** 0.6,
                              transform="translate(-.3-.3)")
    return defs.shape("fir", crown + svg.circle(0, 0, 1.1, SNOW if snowy else light))


def snowy_fir(defs: UnitDefs) -> str:
    return svg.use(fir_crown(defs, True), "translate(18 18) scale(1.08)")


def young_firs(defs: UnitDefs) -> str:
    crown = fir_crown(defs, True)
    return (svg.use(crown, "translate(23.4 23) scale(.5)")
            + svg.use(crown, "translate(14.4 15.4) scale(.76)"))


def bare_fir(defs: UnitDefs) -> str:
    return svg.use(fir_crown(defs, False), "translate(18 18) scale(1.08)")


def hare_track(defs: UnitDefs) -> str:
    """Three leaps through the snow: two long hind prints side by side, two small ones behind them."""
    prints = ""
    paws = ((1, -1.2, 1.4), (1.3, 1.1, 1.4), (-1.6, -0.4, 0.2), (-3.2, 0.3, 0.2))
    for center_x, center_y in ((-8.6, 0.7), (0.2, -0.6), (9, 0.4)):
        for offset_x, offset_y, length in paws:
            prints += f"M{svg.numbers((center_x + offset_x, center_y + offset_y), 1)}h{svg.number(length, 1)}"
    track = defs.shape("prints", svg.path(prints, None, transform="translate(18 18) rotate(-38)"))
    return (svg.use(track, "translate(.3 .4)", stroke="#fff", stroke_width=1.1)
            + svg.use(track, stroke="#adbcd6", stroke_width=1.1)
            + svg.use(track, "translate(.15 .2)", stroke="#c6d2e4", stroke_width=0.6))


def birch_logs(defs: UnitDefs) -> str:
    """Two logs on the ground and one lying on them, under a cap of snow."""
    source = seeded_random(WORLD, "birch")
    line = "#6b5c52"
    bark = defs.linear("bark", (0, -2.5), (0, 2.5), ((0, "#dcd6ca"), (0.45, "#c9c2b5"), (0.8, "#a29a8f"),
                                                     (1, "#80786f")))
    markup = ""
    for center_y, start, length, scale in ((-3.4, -9.4, 17, 1), (3.4, -7.6, 16.4, 1), (0, -8.6, 16.6, 1.04)):
        marks = ""
        for _mark in range(7):
            mark_x = source.uniform(start + 1.8, start + length - 2.2)
            marks += (f"M{svg.numbers((mark_x, source.uniform(-1.7, 1.2)), 1)}"
                      f"v{svg.number(source.uniform(0.5, 1.3), 1)}")
        ends = f"M{svg.number(start + 0.8)}-1.8v3.6M{svg.number(start + length - 0.8)}-1.8v3.6"
        log = (svg.rect(start + 0.5, -1.8, length, 5.2, "#000", 1.2, opacity=0.25)
               + svg.rect(start, -2.5, length, 5, bark, 1, stroke=line, stroke_width=0.6)
               + svg.path(marks, None, stroke=line, stroke_width=0.5)
               + svg.path(ends, None, stroke=mix(palette.WOOD.mid, "#a29a8f", 0.4), stroke_width=0.8))
        markup += svg.group(log, svg.translate(0, center_y) + svg.scale(1, scale))
    cap = [(-7.4, -5.6), (-3.6, -6.5), (1, -5.8), (3.6, -3.6), (2.4, -1.4), (3.4, 0.6), (0, 1.4),
           (-2.4, 0.4), (-5.2, 1.6), (-8.4, 0.2), (-8.6, -3)]
    snow = snow_heap(cap)
    shadow = svg.rect(9.4, 13.4, 18.8, 12, "#000", 2, opacity=0.22, transform="rotate(-24 18 18)")
    return shadow + svg.group(markup + snow, svg.translate(18, 18) + svg.rotate(-24))


def snow_heap(points: Sequence[Point]) -> str:
    """Snow that lies on something: a cool lower edge and the white top, a little smaller."""
    center_x, center_y = (sum(point[axis] for point in points) / len(points) for axis in (0, 1))
    outline = rounded_loop(points)
    top = [(center_x + (left - center_x) * 0.84 - 0.35, center_y + (height - center_y) * 0.8 - 0.45)
           for left, height in points]
    return (svg.path(outline, "#5d6b86", opacity=0.3, transform="translate(.4 .6)")
            + svg.path(outline, SNOW_SHADE) + svg.path(rounded_loop(top), SNOW))


def holly_sprig(defs: UnitDefs) -> str:
    """Three spiny leaves around dull red berries, small enough not to look like a pickup."""
    leaf = [(0, 0), (1.8, -1.7), (3.2, -1.5), (4.4, -3.1), (6, -2), (7.6, -2.8), (8.3, -1.2), (10.6, 0)]
    outline = svg.polygon_path([*leaf, *((point[0], -point[1]) for point in reversed(leaf[1:-1]))])
    half = svg.polygon_path(leaf)
    dark, mid, light = palette.FIR
    leaves = shadows = ""
    for degrees, size in ((-158, 0.86), (-34, 0.92), (84, 0.78)):
        place = svg.translate(18, 17.6) + svg.rotate(degrees) + svg.scale(size)
        lit_half = None if math.sin(math.radians(degrees - 45)) < 0 else "scale(1 -1)"
        shadows += svg.path(outline, None, transform=place)
        leaves += svg.group(svg.path(outline, mix(dark, mid, 0.3), stroke=darken(dark, 0.25),
                                     stroke_width=0.55)
                            + svg.path(half, mix(dark, mid, 0.85), transform=lit_half)
                            + svg.line(0.6, 0, 9.6, 0, mix(mid, light, 0.5), 0.45), place)
    berry = mix(palette.PEPPERMINT.shadow, palette.CHOCOLATE.mid, 0.3)
    berries = ""
    for center_x, center_y in ((16.8, 18.5), (19.4, 18.3), (18, 16.2)):
        berries += (svg.circle(center_x, center_y, 1.35, berry, stroke=darken(berry, 0.4),
                               stroke_width=0.45)
                    + svg.circle(center_x - 0.3, center_y - 0.35, 0.45, palette.PEPPERMINT.shadow))
    frost = svg.path("M10.6 13.8l2.6 1.4M22.4 14.4l2.2-1.6", None, stroke=SNOW, stroke_width=1.1,
                     opacity=0.7)
    return svg.group(shadows, svg.translate(0.9, 1.2), fill="#000", opacity=0.22) + leaves + frost + berries


def buried_sled(defs: UnitDefs) -> str:
    """A wooden sled with its middle under a heap of snow. Bow and runner ends stick out."""
    wood = palette.WOOD
    red = mix(palette.PEPPERMINT.shadow, wood.shadow, 0.25)
    line = mix(palette.CHOCOLATE.light, wood.shadow, 0.3)
    runner = "M-11 4.4H7Q10.8 4.4 10.8 1.4M-11-4.4H7Q10.8-4.4 10.8-1.4"
    slats = "".join(svg.rect(-9.4, top, 17.2, 2.1, color, 0.5, stroke=line, stroke_width=0.45)
                    for top, color in ((-3.8, mix(wood.mid, wood.light, 0.6)),
                                       (-1.05, mix(wood.mid, wood.light, 0.2)), (1.7, wood.mid)))
    bars = (svg.path("M5-4.7V4.7M-7-4.7V4.7", None, stroke=line, stroke_width=1.9)
            + svg.path("M5-4.6V4.6M-7-4.6V4.6", None, stroke=wood.shadow, stroke_width=1.1))
    rope = svg.path("M10.7-1.6Q13.4 0 10.7 1.6", "none", stroke=wood.shadow, stroke_width=0.6)
    sled = (svg.path(runner, "none", stroke=line, stroke_width=2)
            + svg.path(runner, "none", stroke=red, stroke_width=1.1) + rope + slats + bars)
    drift = [(-9, -3.6), (-7.2, -6.8), (-3, -7.4), (0.6, -6), (2.4, -3), (1.4, -0.4), (3, 2.2),
             (1, 5.4), (-3.4, 6.6), (-7.4, 6.4), (-9.4, 3.4), (-7.8, 0)]
    snow = "".join(snow_heap(heap) for heap in (
        drift, [(4.6, 5.4), (6.4, 4.8), (7.4, 6), (6, 7.2), (4.4, 6.8)],
        [(-11.6, -6.4), (-9.6, -7.2), (-8.8, -5.8), (-10.4, -4.8)]))
    shadow = svg.path("M-10-4.6H8.6Q12 0 8.6 5.4H-10Z", "#2c3a5c", opacity=0.28,
                      transform="translate(19.4 19.8) rotate(24)")
    place = svg.translate(18.2, 17.9) + svg.rotate(24) + svg.scale(0.92)
    return shadow + svg.group(sled + snow, place)


def pine_cones(defs: UnitDefs) -> str:
    """Two closed cones with overlapping scales, and a short twig."""
    source = seeded_random(WORLD, "cones")
    wood = palette.WOOD
    groove = darken(wood.shadow, 0.4)
    body = defs.radial("cone", (-1, -1), 6.5, ((0, mix(wood.mid, wood.shadow, 0.3)),
                                               (0.6, wood.shadow), (1, groove)))
    scales = ""
    for row in range(6):
        along = 4 - 1.6 * row
        half = 2.9 * math.sqrt(max(0, 1 - (along / 6) ** 2))
        count = 3 + row % 2
        for index in range(count):
            across, span = half * ((index + 0.5) * 2 / count - 1), half / count
            scales += (f"M{svg.numbers((along - 0.3, across - span * 0.9), 1)}"
                       f"q1.5 {svg.number(span * 0.9, 1)} 0 {svg.number(span * 1.8, 1)}")
    cone = defs.shape("cone-body", svg.ellipse(0, 0, 5.7, 3.5, body, stroke=groove, stroke_width=0.7)
                      + svg.path(scales, "none", stroke=groove, stroke_width=0.7)
                      + svg.path(scales, "none", stroke=mix(wood.mid, wood.light, 0.3), stroke_width=0.35,
                                 opacity=0.8, transform="translate(-.35 0)"))
    twig = svg.group(fir_twig(source, 15), "translate(17 14.5) rotate(38)", fill="none", stroke_width=0.9)
    shadows = "".join(svg.ellipse(0, 0, 6, 3.8, "#000", opacity=0.3, transform=place) for place in (
        "translate(15.6 21.7) rotate(-28)", "translate(23 18.6) rotate(52) scale(.85)"))
    return (twig + shadows + svg.use(cone, "translate(22 17.2) rotate(52) scale(.85)")
            + svg.use(cone, "translate(14.6 20.3) rotate(-28)"))


def frozen_puddle(defs: UnitDefs) -> str:
    """A thin sheet of ice in the hollows of the paving, cracked, with frost along its rim."""
    source = seeded_random(WORLD, "puddle", 3)
    corners = ((7.4, 17), (10, 13), (14, 13.6), (17, 11), (21.6, 11.4), (23, 15), (28, 16), (28.4, 20),
               (24, 21), (21, 24.6), (16.4, 23), (13, 25), (9.6, 22.6), (10.6, 19.6))
    outline = [(left + source.uniform(-0.7, 0.7), top + source.uniform(-0.7, 0.7)) for left, top in corners]
    sheen = defs.radial("ice", (18.5, 17.6), 11, ((0, "#7d83a2", 0.12), (0.6, "#8f95b2", 0.24),
                                                  (1, "#b4bbd4", 0.5)), (15.5, 15))
    cracks = "M12.2 21.4 15.6 18.2 19.8 17.4 22.4 14.2M15.6 18.2 14.6 15.4M19.8 17.4 22.8 19.2 25.6 18.6"
    return (svg.path(rounded_loop(outline), sheen, stroke="#aab1ca", stroke_width=0.4, stroke_opacity=0.35)
            + svg.path(cracks, "none", stroke="#c3c9dc", stroke_width=0.35, opacity=0.5))


def blown_snow(defs: UnitDefs) -> str:
    """Thin tongues of snow that the wind drew over the paving."""
    source = seeded_random(WORLD, "blown")
    markup = ""
    tongues = ((17, 18.4, 10.5, 1.9), (20, 14.8, 7, 1.2), (15.4, 22, 7.4, 1.3), (24, 21, 4.4, 0.8),
               (11, 14.6, 3.6, 0.7))
    for center_x, center_y, half_length, half_width in tongues:
        upper = [(half_length * share, -half_width * weight * source.uniform(0.7, 1.2))
                 for share, weight in ((-1, 0.1), (-0.6, 0.8), (-0.2, 1), (0.3, 0.7), (0.7, 0.4), (1, 0.05))]
        lower = [(half_length * share, half_width * weight * source.uniform(0.7, 1.2))
                 for share, weight in ((0.6, 0.5), (0.1, 0.9), (-0.4, 0.9), (-0.8, 0.6))]
        tongue = rounded_loop([*upper, *lower])
        place = svg.translate(center_x, center_y) + svg.rotate(-24)
        ridge = place + svg.translate(-0.4, -0.25) + svg.scale(0.82, 0.55)
        markup += (svg.path(tongue, "#8f90a6", opacity=0.42, transform=place)
                   + svg.path(tongue, "#c9ccda", opacity=0.42, transform=ridge))
    return markup


def build() -> dict[str, Any] | None:
    return {"regions": [yule_vale()]}
