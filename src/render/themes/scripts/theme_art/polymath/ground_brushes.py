"""Brushes that all regions of the Polymath ground share: marks that continue at the opposite edge of
their texture, soft patches, and the light and shadow of props."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import DETAIL_SIZE, TONE_SIZE, detail_image, tone_image
from ..outline import polar, seeded_random
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from . import palette

INK = palette.INK
FULL_TURN = 2 * math.pi
# Consecutive multiples of this share of a turn fill a disc evenly, as in a sunflower.
GOLDEN_TURN = 0.382
CAST_SHADOW_OPACITY = 0.3
# The middle of the box of a prop.
MIDDLE = (18, 18)

Painter = Callable[[str, str], str]


class BrushMarks:
    """Many short marks of one paint in a single path, which is the only way to fit hundreds of
    them into the byte limit of a texture."""

    def __init__(self) -> None:
        self._data: list[str] = []

    def add(self, start: Point, relative_data: str, reach: float) -> None:
        """`reach` is how far the mark extends from its start."""
        self._data += [f"M{svg.numbers(place, 1)}{relative_data}"
                       for place in repeated_places(start, reach)]

    def line(self, start: Point, length: float, degrees: float, bend: float = 0.0) -> None:
        """`bend` turns the first half of the line away from its direction, in degrees."""
        end = polar(length, degrees)
        data = "l" + svg.numbers(end, 1)
        if bend:
            data = "q" + svg.numbers((*polar(length * 0.55, degrees - bend), *end), 1)
        self.add(start, data, length + 1)

    def leaf(self, start: Point, length: float, degrees: float, width: float,
             sag: float = 0.0) -> None:
        """A filled mark with a point at both ends. `sag` moves its middle to the side."""
        end_x, end_y = polar(length, degrees)
        side_x, side_y = polar(1, degrees + 90)
        near, far = ((end_x / 2 + side_x * offset, end_y / 2 + side_y * offset)
                     for offset in (sag + width, sag - width))
        outward = svg.numbers((*near, end_x, end_y), 1)
        back = svg.numbers((far[0] - end_x, far[1] - end_y, -end_x, -end_y), 1)
        self.add(start, f"q{outward}q{back}", length + abs(sag) + width)

    def outline(self, points: Sequence[Point], smooth: bool = True, closed: bool = True,
                margin: float = 2.0) -> None:
        """A mark given by its points, which may lie anywhere outside the texture. `margin` is how far a
        curve or a stroke may reach over them. Only copies that touch the texture are kept."""
        write = svg.smooth_path if smooth else svg.polygon_path
        lines = list(zip(points, [*points[1:], points[0]] if closed else points[1:]))
        reaches = [[(min(start[axis], end[axis]) - margin, max(start[axis], end[axis]) + margin)
                    for axis in (0, 1)]
                   for start, end in lines]
        shifts = []
        for axis in (0, 1):
            low = min(reach[axis][0] for reach in reaches)
            high = max(reach[axis][1] for reach in reaches)
            first, last = math.floor(-high / DETAIL_SIZE) + 1, math.ceil(1 - low / DETAIL_SIZE)
            shifts.append([copy * DETAIL_SIZE for copy in range(first, last)])
        for shift_x in shifts[0]:
            for shift_y in shifts[1]:
                if any(all(low + shift < DETAIL_SIZE and high + shift > 0
                           for (low, high), shift in zip(reach, (shift_x, shift_y)))
                       for reach in reaches):
                    self._data.append(write([(point_x + shift_x, point_y + shift_y)
                                             for point_x, point_y in points], closed))

    @property
    def path_data(self) -> str:
        return "".join(self._data)

    def drawn(self, paint: str, width: float, opacity: float) -> str:
        return svg.path("".join(self._data), "none", stroke=paint, stroke_width=width,
                        opacity=opacity)

    def filled(self, paint: str, opacity: float) -> str:
        return svg.path("".join(self._data), paint, opacity=opacity)


def raised(shape: str, body: str, light: str, dark: str, height: float = 1, lit_opacity: float = 0.6,
           shade_opacity: float = 0.5) -> str:
    """A shape with a crisp light edge toward the light and a dark one away from it: two copies
    look out from under it. Swap `light` and `dark` for a hollow."""
    return (svg.use(shape, svg.translate(0.6 * height, 0.8 * height), fill=dark, opacity=shade_opacity)
            + svg.use(shape, svg.translate(-0.36 * height, -0.48 * height), fill=light,
                      opacity=lit_opacity)
            + svg.use(shape, fill=body))


def light_share(degrees: float) -> float:
    """1 for a slope that faces the light in the north-west, -1 for one that faces away."""
    return math.cos(math.radians(degrees + 135))


def smooth_noise(random_source: random.Random,
                 wave_counts: Sequence[int]) -> Callable[[float, float], float]:
    """A slowly changing value, mostly between -1 and 1, that repeats with the texture."""
    waves = [(random_source.randint(-count, count), random_source.choice((-count, count)),
              random_source.uniform(0, FULL_TURN)) for count in wave_counts for _repeat in range(2)]

    def value(point_x: float, point_y: float) -> float:
        return sum(math.sin(FULL_TURN * (wave_x * point_x + wave_y * point_y) / DETAIL_SIZE + phase)
                   for wave_x, wave_y, phase in waves) / math.sqrt(len(waves) * 0.9)

    return value


def soft_patches(texture: SeamlessTexture, defs: UnitDefs, random_source: random.Random,
                 paints: Sequence[str], count: int, radius_range: Point, opacity: float,
                 minimum_distance: float) -> None:
    """Patches without an edge, stretched and turned at random, in alternating paints."""
    gradients = [
        defs.radial(f"patch{index}", (0, 0), 1, ((0, paint), (0.45, paint, 0.6), (1, paint, 0)))
        for index, paint in enumerate(paints)]
    for index, center in enumerate(texture.scatter(random_source, count, minimum_distance)):
        radius = random_source.uniform(*radius_range)
        turn, stretch = random_source.uniform(0, 180), random_source.uniform(0.55, 0.9)
        shape = svg.rotate(round(turn)) + svg.scale(radius, radius * stretch)
        strength = opacity * random_source.uniform(0.6, 1)

        def draw(center_x: float, center_y: float, paint: str = gradients[index % len(gradients)],
                 shape: str = shape, strength: float = strength) -> str:
            return svg.circle(0, 0, 1, paint, opacity=strength,
                              transform=svg.translate(center_x, center_y) + shape)

        texture.stamp(draw, *center)


def soft_wash(defs: UnitDefs, random_source: random.Random, paints: Sequence[tuple[str, float]],
              count: int, radius_range: Point, minimum_distance: float,
              size: float = DETAIL_SIZE) -> str:
    """`soft_patches` at half the bytes: all patches of one paint have the same strength, which
    comes with the paint. Patches of different paints lie between each other."""
    layers = [""] * len(paints)
    centers = SeamlessTexture(size).scatter(random_source, count, minimum_distance)
    for index, center in enumerate(centers):
        radius, turn = random_source.uniform(*radius_range), round(random_source.uniform(0, 180))
        breadth = radius * random_source.uniform(0.55, 0.9)
        shape = (svg.rotate(turn) if turn else "") + svg.scale(round(radius), round(breadth))
        for place in repeated_places(center, radius, size):
            layers[index % len(paints)] += svg.element("circle", {
                "r": 1, "transform": svg.translate(round(place[0]), round(place[1])) + shape})
    return "".join(
        svg.group(layer, None, fill=defs.radial(f"wash{index}", (0, 0), 1, (
            (0, paint, strength), (0.45, paint, strength * 0.6), (1, paint, 0))))
        for index, (layer, (paint, strength)) in enumerate(zip(layers, paints)))


def texture_parts(unit: str, variant: str = "") -> tuple[random.Random, UnitDefs, SeamlessTexture]:
    """`variant` changes all random shapes. Choose the one whose repeat shows least on a wide view."""
    random_source = seeded_random(unit, variant) if variant else seeded_random(unit)
    return random_source, UnitDefs("polymath", unit), SeamlessTexture(DETAIL_SIZE)


def finished_texture(texture: SeamlessTexture, defs: UnitDefs, *layers: str) -> str:
    """The soft patches of `texture` under the layers, whose marks have their copies already."""
    return detail_image(texture.content + "".join(layers), defs.markup)


def region_tone(unit: str, light: str, dark: str) -> str:
    """Large soft areas of light and shade over the whole board."""
    defs, texture = UnitDefs("polymath", unit), SeamlessTexture(TONE_SIZE)
    soft_patches(texture, defs, seeded_random(unit), (light, dark), 12, (55, 85), 0.1, 62)
    return texture.image(defs.markup)


def broad_tone(unit: str, light: str, dark: str) -> str:
    """Like `region_tone`, painted with a wash."""
    defs = UnitDefs("polymath", unit)
    wash = soft_wash(defs, seeded_random(unit), ((light, 0.06), (dark, 0.1)), 14, (52, 88), 58,
                     TONE_SIZE)
    return tone_image(wash, defs.markup)


def prop_parts(unit: str) -> tuple[random.Random, UnitDefs]:
    return seeded_random(unit), UnitDefs("polymath", unit)


def contour(fill: str, strength: float = 0.62) -> str:
    """The outline of a prop: the dark shade of its ground, so that it does not stand out like the
    ink of a unit."""
    return mix(fill, INK, strength)


def cast_offset(height: float) -> str:
    return svg.translate(SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height)


def level_area(field: Field, level: float, grid_step: float = 9) -> str:
    """Path data of the area where a field that repeats with the texture is above `level`. It
    reaches over the texture on each side, so its outline there is never seen."""
    size = round(DETAIL_SIZE / grid_step)

    def height(column: int, row: int) -> float:
        if not (-2 <= column <= size + 2 and -2 <= row <= size + 2):
            return -1.0
        return field(column % size * grid_step, row % size * grid_step) - level or 1e-9

    def crossing(first: tuple[int, int], second: tuple[int, int]) -> Point:
        first_height, second_height = height(*first), height(*second)
        share = first_height / (first_height - second_height)
        return tuple((own + (other - own) * share) * grid_step for own, other in zip(first, second))

    # In every square of the grid the outline runs from the side where it enters to the side where
    # it leaves.
    following: dict[tuple[tuple[int, int], tuple[int, int]],
                    tuple[tuple[int, int], tuple[int, int]]] = {}
    for row in range(-3, size + 3):
        for column in range(-3, size + 3):
            corners = [(column, row), (column + 1, row), (column + 1, row + 1), (column, row + 1)]
            sides = [tuple(sorted((corners[index - 1], corners[index]))) for index in range(4)]
            above = [height(*corner) > 0 for corner in corners]
            leaving = [sides[index] for index in range(4) if above[index - 1] and not above[index]]
            entering = [sides[index] for index in range(4) if above[index] and not above[index - 1]]
            following.update(zip(entering, leaving))
    path_data = ""
    while following:
        side = next(iter(following))
        crossings = []
        while side in following:
            crossings.append(crossing(*side))
            side = following.pop(side)
        # Middles of neighboring points: a smoother line that is the same on both edges of the texture.
        points = [((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
                  for start, end in zip(crossings, [*crossings[1:], crossings[0]])]
        hidden = [_hidden_side(point) for point in points]
        points = [point for index, point in enumerate(points)
                  if not hidden[index] or hidden[index - 1] != hidden[index]
                  or hidden[(index + 1) % len(hidden)] != hidden[index]]
        if len(points) > 5:
            path_data += svg.smooth_path(points)
    return path_data


# Two points of an outline beyond the edge are enough to bend it the same way on both sides.
HIDDEN_MARGIN = 13


def _hidden_side(point: Point) -> str:
    """The side of the texture on which a point lies too far out to be seen, or an empty string."""
    for value, sides in zip(point, (("left", "right"), ("top", "bottom"))):
        if value < -HIDDEN_MARGIN or value > DETAIL_SIZE + HIDDEN_MARGIN:
            return sides[value > 0]
    return ""


def scattered_uses(source: random.Random, places: Sequence[Point], shapes: Sequence[str], reach: float,
                   sizes: Point, turns: Point = (0, 0), flattening: Point = (1, 1)) -> str:
    """Copies of a few shared shapes, each of its own size and direction. `reach` is that of a shape
    at size 1, `flattening` the range of its height in relation to its width."""
    drawn = ""
    for index, center in enumerate(places):
        size, turn = source.uniform(*sizes), round(source.uniform(*turns))
        shape = svg.rotate(turn) + svg.scale(round(size, 2),
                                             round(size * source.uniform(*flattening), 2))
        for place in repeated_places(center, reach * size):
            drawn += svg.use(shapes[index % len(shapes)], svg.translate(*place) + shape)
    return drawn


def edge_band(line: Sequence[Point], widths: Sequence[float], side: int = 1) -> list[Point]:
    """The area between a line and its copy that is moved to one side by a width at every point.
    `side` 1 is the right-hand side of somebody who walks along the line."""
    moved = []
    for index, (point_x, point_y) in enumerate(line):
        before, after = line[max(index - 1, 0)], line[min(index + 1, len(line) - 1)]
        delta_x, delta_y = after[0] - before[0], after[1] - before[1]
        distance = widths[index] * side / (math.hypot(delta_x, delta_y) or 1.0)
        moved.append((point_x - delta_y * distance, point_y + delta_x * distance))
    return [*line, *reversed(moved)]


Field = Callable[[float, float], float]


def ripple_lines(warp: Field, waves_across: int, waves_down: int, step: float) -> list[list[Point]]:
    """Lines at equal distances, `waves_down` of them from top to bottom, that `warp` bends by as
    many distances as it says. They fall by `waves_across` lines from left to right. Each line
    returns to its own start in the repeated texture, so it is as long as it needs to be for that. A
    `step` that does not divide the size of the texture keeps the points of neighboring lines out of
    columns."""
    count = math.gcd(waves_across, waves_down)
    spacing = DETAIL_SIZE / waves_down
    lines = []
    for index in range(count):
        line = []
        position_y = index * spacing
        steps = round(DETAIL_SIZE * waves_down / count / step)
        for step_index in range(steps + 1):
            position_x = step_index * DETAIL_SIZE * waves_down / count / steps
            wanted = index + waves_across * position_x / DETAIL_SIZE
            for _attempt in range(30):
                error = position_y / spacing + warp(position_x, position_y) - wanted
                position_y -= 0.6 * error * spacing
                if abs(error) < 0.005:
                    break
            line.append((position_x, position_y))
        lines.append(line)
    return lines


def visible_runs(line: Sequence[Point], strength: Field,
                 longest: int) -> list[tuple[list[Point], list[float]]]:
    """The stretches of a closed line where `strength` is above 0, with the strength at every point.
    Both ends of a stretch taper to 0, and one with more than `longest` points is cut."""
    points = list(line[:-1])
    values = [strength(*point) for point in points]
    weakest = min(range(len(points)), key=lambda index: values[index])
    end_x, end_y = line[-1][0] - line[0][0], line[-1][1] - line[0][1]
    points = points[weakest:] + [(point_x + end_x, point_y + end_y)
                                 for point_x, point_y in points[:weakest]]
    values = values[weakest:] + values[:weakest]
    runs: list[tuple[list[Point], list[float]]] = []
    current: list[int] = []
    for index in range(len(points) + 1):
        if index < len(points) and values[index] > 0 and len(current) < longest:
            current.append(index)
            continue
        if len(current) > 2:
            strengths = [values[place] for place in current]
            strengths[0] = strengths[-1] = 0.0
            runs.append(([points[place] for place in current], strengths))
        current = []
    return runs


def texture_distance(first: Point, second: Point) -> float:
    """The distance over the edges of the texture when that is the shorter way."""
    deltas = (abs(own - other) % DETAIL_SIZE for own, other in zip(first, second))
    return math.hypot(*(min(delta, DETAIL_SIZE - delta) for delta in deltas))


def cell_mosaic(texture: SeamlessTexture,
                centers: Sequence[Point]) -> list[tuple[int, list[tuple[Point, int]]]]:
    """Divides a texture among its centers: every place belongs to the nearest one. Each cell is the
    index of its center and its corners in order, each with the index of the center behind the edge
    that starts there. Cells at an edge of the texture reach over it."""
    copies = [(index, (center_x + shift_x, center_y + shift_y))
              for index, (center_x, center_y) in enumerate(centers)
              for shift_x in (-texture.size, 0, texture.size)
              for shift_y in (-texture.size, 0, texture.size)]
    cells = []
    for own_index, own in enumerate(centers):
        reach = texture.size / 2
        corners: list[tuple[Point, int]] = [
            ((own[0] + side_x * reach, own[1] + side_y * reach), own_index)
            for side_x, side_y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for other_index, other in sorted(copies, key=lambda copy: math.dist(copy[1], own))[1:40]:
            middle = (own[0] + other[0]) / 2, (own[1] + other[1]) / 2
            toward = other[0] - own[0], other[1] - own[1]
            heights = [(corner[0] - middle[0]) * toward[0] + (corner[1] - middle[1]) * toward[1]
                       for corner, _behind in corners]
            kept: list[tuple[Point, int]] = []
            for index, (corner, behind) in enumerate(corners):
                following = (index + 1) % len(corners)
                if heights[index] <= 0:
                    kept.append((corner, behind))
                if (heights[index] <= 0) != (heights[following] <= 0):
                    share = heights[index] / (heights[index] - heights[following])
                    after = corners[following][0]
                    crossing = (corner[0] + (after[0] - corner[0]) * share,
                                corner[1] + (after[1] - corner[1]) * share)
                    # The edge along the new border starts where the outline leaves the kept side.
                    kept.append((crossing, other_index if heights[index] <= 0 else behind))
            corners = kept
        cells.append((own_index, corners))
    return cells


def flat_place(center: Point, degrees: float = 0, size: float = 1) -> str:
    return svg.translate(*center) + svg.rotate(degrees) + svg.scale(size)


def muted(ramp: Ramp, fill: str, amount: float) -> Ramp:
    """A material under the dust of the ground it lies on."""
    return Ramp(*(mix(shade, fill, amount) for shade in ramp))


def leaf_rosette(source: random.Random, defs: UnitDefs, fill: str, leaf: str, highlight: str,
                 paints: Ramp, leaf_count: int, shrinking: float) -> str:
    """Leaves that spread flat over the ground around the middle, each a golden turn from the last
    and smaller. Those toward the light are brighter. `highlight` lies on every leaf in the light
    paint."""
    blade = defs.shape("blade", svg.path(leaf, None))
    shape = defs.shape("leaf", svg.use(blade)
                       + svg.path(highlight, paints.light, stroke="none", opacity=0.42))
    shadow, leaves, turn = "", "", source.uniform(0, 360)
    for index in range(leaf_count):
        degrees, size = round(turn + 360 * GOLDEN_TURN * index) % 360, 1 - shrinking * index
        lightness = 0.5 + 0.42 * light_share(degrees) + source.uniform(-0.08, 0.08)
        place = svg.rotate(degrees) + svg.scale(round(size, 2))
        leaves += svg.use(shape, place, fill=mix(paints.shadow, paints.mid, lightness))
        if index < 7:
            shadow += svg.use(blade, place)
    shadow_place = svg.translate(MIDDLE[0] + 0.8, MIDDLE[1] + 1.1)
    return (svg.group(shadow, shadow_place, fill="#000", opacity=CAST_SHADOW_OPACITY)
            + svg.group(leaves, svg.translate(*MIDDLE), stroke=contour(fill, 0.75), stroke_width=0.6))


def grass_blades(source: random.Random, defs: UnitDefs, name: str, blade_count: int, reach: float,
                 paints: Ramp, wind: float) -> str:
    """A tuft around the origin whose blades leave one root in all directions and are longer
    downwind. Those toward the light are bright."""
    middle, turn = (DETAIL_SIZE / 2, DETAIL_SIZE / 2), source.uniform(0, 360)
    layers = {"shadow": BrushMarks(), "mid": BrushMarks(), "light": BrushMarks()}
    for blade in range(blade_count):
        degrees = turn + 360 * blade / blade_count + source.uniform(-9, 9)
        downwind = math.cos(math.radians(degrees - wind))
        length = reach * (0.72 + 0.28 * downwind) * source.uniform(0.7, 1)
        tone = light_share(degrees) + source.uniform(-0.4, 0.4)
        layers["light" if tone > 0.35 else "mid" if tone > -0.35 else "shadow"].leaf(
            polar(reach * 0.05, degrees, middle), length, degrees, reach * 0.055,
            source.uniform(-0.1, 0.1) * reach)
    return defs.shape(name, svg.group(
        "".join(svg.path(marks.path_data, getattr(paints, tone)) for tone, marks in layers.items()),
        svg.translate(-middle[0], -middle[1])))


def shard_outline(source: random.Random, center: Point, size: float) -> list[Point]:
    """A flat splinter of slate, with straight edges and longer than wide."""
    turn, slim = source.uniform(0, 180), source.uniform(0.42, 0.85)
    corner_count = source.choice((3, 4, 4, 5, 5))
    points = []
    for index in range(corner_count):
        corner_x, corner_y = polar(size * source.uniform(0.78, 1.15),
                                   360 * (index + source.uniform(-0.3, 0.3)) / corner_count)
        corner_y *= slim
        degrees = math.degrees(math.atan2(corner_y, corner_x))
        points.append(polar(math.hypot(corner_x, corner_y), degrees + turn, center))
    return points
