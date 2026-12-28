"""Shared by the grounds of all three regions: noise that repeats with the texture, its contour lines as
smooth areas, scattered marks, and the record of a region."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

from .. import svg
from ..images import TONE_SIZE, detail_image, prop_image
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


def ripple_field(random_source: random.Random, size: float, wave_count: float, ridge_degrees: float,
                 looseness: float) -> Field:
    """Parallel ripples of equal strength, 1 on a crest and -1 in a trough, that split and join like those
    of wind on sand. `looseness` is how far single waves differ from the main one, in waves per side."""
    main_x, main_y = polar(wave_count, ridge_degrees + 90)
    waves = []
    for count_x in range(math.floor(main_x - 2 * looseness), math.ceil(main_x + 2 * looseness) + 1):
        for count_y in range(math.floor(main_y - 2 * looseness), math.ceil(main_y + 2 * looseness) + 1):
            distance = math.hypot(count_x - main_x, count_y - main_y)
            if distance < 2 * looseness:
                weight = random_source.gauss(0, 1) * math.exp(-(distance / looseness) ** 2)
                waves.append((count_x, count_y, random_source.uniform(0, 2 * math.pi), weight))
    turn = 2 * math.pi / size

    def value(position_x: float, position_y: float) -> float:
        cosine = sine = 0.0
        for count_x, count_y, phase, weight in waves:
            angle = turn * (count_x * position_x + count_y * position_y) + phase
            cosine += weight * math.cos(angle)
            sine += weight * math.sin(angle)
        return cosine / (math.hypot(cosine, sine) or 1.0)

    return value


def lit_from_north_west(height: Field, distance: float) -> Field:
    """How strongly each place of a relief faces the light: positive on slopes that rise toward the
    south-east."""
    step = distance / math.sqrt(8)
    return lambda position_x, position_y: (height(position_x + step, position_y + step)
                                           - height(position_x - step, position_y - step))


class ContourMap:
    """A field on a grid, and the areas above a level as one smooth path. The areas go on for `margin`
    cells outside the texture, so both sides of an edge are cut from the same line. A coarse outline, with a
    large tolerance, only meets itself at the opposite edge if it is also followed for `traced` cells
    farther out. Those corners are left out of the path."""

    def __init__(self, field: Field, size: float, cells: int = CONTOUR_CELLS, margin: int = 2,
                 traced: int = 0) -> None:
        self.cells = cells
        self.margin = margin
        self.traced = traced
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

    def share_above(self, share: float, tolerance: float = 0.25, smallest: float = 8,
                    angular: bool = False) -> str:
        """The highest part of the field, as a share of the area."""
        return self.area_above(self.level_at(share), tolerance, smallest, angular)

    def area_above(self, level: float, tolerance: float, smallest: float, angular: bool = False) -> str:
        """Marching squares. Every crossing leads to the next one along the border of the area. An
        `angular` area keeps its corners, like broken rock or ice."""
        first, last = -self.margin - self.traced, self.cells + self.margin + self.traced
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
                outline = self._simplified(loop, points, tolerance)
                if self.traced:
                    outline = self._without_far_corners(outline)
                if len(outline) > 2:
                    path_data += svg.polygon_path(outline) if angular else rounded_loop(outline)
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

    def _without_far_corners(self, outline: list[Point]) -> list[Point]:
        """Drops the corners beyond the margin. Two stay on each side of a gap, because they shape the
        curve on its way into the texture."""
        near, far = -self.margin * self.cell, (self.cells + self.margin) * self.cell
        count = len(outline)

        def beyond(index: int) -> set[tuple[int, bool]]:
            place = outline[index % count]
            return {(axis, place[axis] > far) for axis in (0, 1) if not near <= place[axis] <= far}

        return [corner for index, corner in enumerate(outline)
                if not set.intersection(*(beyond(index + offset) for offset in range(-2, 3)))]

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


def soft_patches(defs: UnitDefs, random_source: random.Random, name: str, color: str, opacity: float,
                 centers: Sequence[Point], radii: tuple[float, float], degrees: float = 0,
                 flatness: float = 0.6) -> str:
    """Wide washes of color that fade out without an edge. Contour areas in several strengths would show
    their steps when the player zooms in."""
    paint = defs.radial(name, (0, 0), 10, ((0, color, opacity), (0.3, color, round(opacity * 0.84, 3)),
                                           (0.65, color, round(opacity * 0.34, 3)), (1, color, 0)))
    patch = defs.shape(f"{name}-patch", svg.circle(0, 0, 10, paint))
    markup = ""
    for center in centers:
        radius = random_source.uniform(*radii)
        shape = (svg.rotate(round(degrees + random_source.uniform(-25, 25)))
                 + svg.scale(round(radius / 10, 1), round(radius * flatness / 10, 1)))
        for left, top in repeated_places((round(center[0]), round(center[1])), radius):
            markup += svg.use(patch, svg.translate(left, top) + shape)
    return markup


def leaf_blade(start: Point, length: float, degrees: float, width: float, bend: float = 0) -> str:
    """A closed blade that is widest near its root and runs out into a point, curved by `bend` degrees."""
    half = width / 2
    root_x, root_y = polar(half * 0.6, degrees + 90)
    tip_x, tip_y = polar(length, degrees)
    middle_x, middle_y = polar(length * 0.5, degrees - bend)
    side_x, side_y = polar(half, degrees + 90)
    outward = (middle_x + side_x - root_x, middle_y + side_y - root_y, tip_x - root_x, tip_y - root_y)
    way_back = (middle_x - side_x - tip_x, middle_y - side_y - tip_y, -tip_x - root_x, -tip_y - root_y)
    return (f"M{svg.numbers((start[0] + root_x, start[1] + root_y), 1)}q{svg.numbers(outward, 1)}"
            f"q{svg.numbers(way_back, 1)}z")


def shape_variants(defs: UnitDefs, name: str, draw: Callable[[random.Random, Any], str],
                   random_source: random.Random, sizes: Sequence[Any]) -> list[str]:
    """The ids of one shared drawing for each size. `draw` gets the random source and the size."""
    return [defs.shape(f"{name}{index}", draw(random_source, size)) for index, size in enumerate(sizes)]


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
                outline = cut_half(outline, (center_x, center_y), toward_other, (distance - gap) / 2)
        stones.append(((center_x, center_y), outline))
    return stones


def cut_half(outline: list[Point], center: Point, normal: Point, distance: float) -> list[Point]:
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


class Cell(NamedTuple):
    """One plate of a cracked surface. `outline` is convex, and `neighbors` names the plate beyond each of
    its edges: the edge from outline[index] to the next corner belongs to neighbors[index]."""

    center: Point
    outline: list[Point]
    neighbors: list[int]


def plate_cells(source: random.Random, size: float, count: int, spacing: float,
                unevenness: float) -> list[Cell]:
    """Plates that fill the texture without gaps and go on at the opposite edges. `unevenness` 0 to 1
    makes some of them larger at the cost of their neighbors."""
    centers = SeamlessTexture(size).scatter(source, count, spacing)
    weights = [source.uniform(0, unevenness) * spacing ** 2 for _center in centers]
    cells = []
    for own, (center_x, center_y) in enumerate(centers):
        outline = [(center_x + side_x * size / 2, center_y + side_y * size / 2)
                   for side_x, side_y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        borders = []
        for other, (other_x, other_y) in enumerate(centers):
            for shift_x in (-size, 0, size):
                for shift_y in (-size, 0, size):
                    delta_x, delta_y = other_x + shift_x - center_x, other_y + shift_y - center_y
                    distance = math.hypot(delta_x, delta_y)
                    if other == own or distance > 4 * spacing:
                        continue
                    normal = (delta_x / distance, delta_y / distance)
                    reach = (distance + (weights[own] - weights[other]) / distance) / 2
                    outline = cut_half(outline, (center_x, center_y), normal, reach)
                    borders.append((other, normal, reach))
        corners = [corner for index, corner in enumerate(outline)
                   if math.dist(corner, outline[index - 1]) > 0.05]
        neighbors = []
        for index, corner in enumerate(corners):
            middle = _middle(corner, corners[(index + 1) % len(corners)])
            offset_x, offset_y = middle[0] - center_x, middle[1] - center_y
            distances = [(abs(offset_x * normal[0] + offset_y * normal[1] - reach), other)
                         for other, normal, reach in borders]
            neighbors.append(min(distances)[1])
        cells.append(Cell((center_x, center_y), corners, neighbors))
    return cells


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
