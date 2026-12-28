"""Brushes that the three region maps of Polymath share: calm versions of the ground colors, smooth
outlines at few bytes, height lines, the route through the level markers, and trees."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from .. import svg
from ..color import Ramp, mix
from ..outline import polar
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from ..worlds import WORLDS, region_node_positions
from .ground_brushes import light_share

MAP_WIDTH, MAP_HEIGHT = 1100, 700
# A marker reaches 39 units from its center while it is selected.
CLEARING_RADIUS, BRANCH_RADIUS = 43, 41
WAY_HALF_WIDTH = 20
LEVEL_COUNT = 12

Field = Callable[[float, float], float]


def quiet(color: str, shade: str, amount: float = 0.5) -> str:
    """A ground color as it looks on the map: in the shade, so that light text is readable on it."""
    return mix(color, shade, amount)


def spline_path(points: Sequence[Point], closed: bool = True) -> str:
    """A soft curve that is pulled by its points and passes through the middles between them. Each point
    costs one pair of numbers, a third of svg.smooth_path."""
    count = len(points)
    if closed:
        middles = [_middle(points[index - 1], points[index]) for index in range(count)]
        data = f"M{svg.numbers(middles[0])}"
        for index in range(count):
            data += f"Q{svg.numbers((*points[index], *middles[(index + 1) % count]))}"
        return data + "Z"
    data = f"M{svg.numbers(points[0])}"
    for index in range(1, count - 1):
        end = points[-1] if index == count - 2 else _middle(points[index], points[index + 1])
        data += f"Q{svg.numbers((*points[index], *end))}"
    return data


def _middle(first: Point, second: Point) -> Point:
    return (first[0] + second[0]) / 2, (first[1] + second[1]) / 2


def evenly_spaced(points: Sequence[Point], spacing: float, closed: bool = True) -> list[Point]:
    """The same line with its points at equal distances."""
    line = [*points, points[0]] if closed else list(points)
    lengths = [math.dist(start, end) for start, end in zip(line, line[1:])]
    total = sum(lengths)
    count = max(round(total / spacing), 5)
    wanted = [total * index / count for index in range(count if closed else count + 1)]
    placed, passed, segment = [], 0.0, 0
    for distance in wanted:
        while segment < len(lengths) - 1 and passed + lengths[segment] < distance:
            passed += lengths[segment]
            segment += 1
        share = (distance - passed) / (lengths[segment] or 1)
        start, end = line[segment], line[segment + 1]
        placed.append((start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share))
    return placed


def area_above(field: Field, level: float, spacing: float = 24, grid_step: float = 10,
               smallest: int = 6) -> str:
    """Path data of the area where a field is above `level`. The area is closed outside the map, where
    its outline is never seen."""
    margin = 3
    columns, rows = round(MAP_WIDTH / grid_step), round(MAP_HEIGHT / grid_step)

    def height(column: int, row: int) -> float:
        if not (-margin <= column <= columns + margin and -margin <= row <= rows + margin):
            return -1.0
        return field(column * grid_step, row * grid_step) - level or 1e-9

    def crossing(first: tuple[int, int], second: tuple[int, int]) -> Point:
        first_height, second_height = height(*first), height(*second)
        share = first_height / (first_height - second_height)
        return tuple((own + (other - own) * share) * grid_step for own, other in zip(first, second))

    following = {}
    for row in range(-margin - 1, rows + margin + 1):
        for column in range(-margin - 1, columns + margin + 1):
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
        points = evenly_spaced(crossings, spacing)
        if len(points) >= smallest:
            path_data += spline_path(_without_hidden(points))
    return path_data


def _without_hidden(points: Sequence[Point]) -> list[Point]:
    """Leaves out points far outside the map whose neighbors lie outside at the same side."""
    def side(point: Point) -> str:
        reach = 14
        return ("left" if point[0] < -reach else "right" if point[0] > MAP_WIDTH + reach
                else "top" if point[1] < -reach else "bottom" if point[1] > MAP_HEIGHT + reach else "")

    sides = [side(point) for point in points]
    count = len(points)
    return [point for index, point in enumerate(points)
            if not sides[index] or sides[index - 1] != sides[index]
            or sides[(index + 1) % count] != sides[index]]


def sunken_area(defs: UnitDefs, name: str, path_data: str, body: str, light: str, dark: str,
                depth: float, content: str = "") -> str:
    """An area that lies lower than its surroundings: a lit lip at its south-east bank, and the shade of
    the north-west bank on its floor. `content` is painted on the floor and ends at the banks."""
    shape = defs.prefix + name
    floor = defs.clip(name + "-floor", svg.path(path_data, None, 0, id=shape))
    return (svg.use(shape, svg.translate(1.2, 1.6), fill=light, stroke=light, opacity=0.6)
            + svg.use(shape, fill=body)
            + svg.group(content + svg.use(shape, svg.translate(-0.3 * depth, -0.4 * depth), fill="none",
                                          stroke=dark, stroke_width=1.6 * depth, opacity=0.5),
                        None, clip_path=floor)
            + svg.use(shape, fill="none", stroke=dark, stroke_width=1.3, opacity=0.7))


def light_and_shade(defs: UnitDefs, light: str, dark: str, light_strength: float = 0.16,
                    dark_strength: float = 0.5, light_center: Point = (430, 270)) -> str:
    """Soft light from the north-west over the whole map, and darker corners."""
    everywhere = (0, 0, MAP_WIDTH, MAP_HEIGHT)
    glow = defs.radial("glow", light_center, 620, ((0, light, light_strength), (1, light, 0)))
    corners = defs.radial("corners", (530, 330), 700, (
        (0.55, dark, 0), (0.8, dark, dark_strength * 0.45), (1, dark, dark_strength)))
    return svg.rect(*everywhere, glow) + svg.rect(*everywhere, corners)


def soft_spots(defs: UnitDefs, name: str, paint: str, strength: float,
               spots: Sequence[tuple[float, float, float, float, float]]) -> str:
    """Large spots without an edge. Each is its center, both radii and its turn in degrees."""
    gradient = defs.radial(name, (0, 0), 1, ((0, paint, strength), (0.5, paint, strength * 0.55),
                                              (1, paint, 0)))
    return svg.group("".join(
        svg.element("circle", {"r": 1, "transform": svg.translate(center_x, center_y) + svg.rotate(turn)
                               + svg.scale(radius_x, radius_y)})
        for center_x, center_y, radius_x, radius_y, turn in spots), None, fill=gradient)


class Relief:
    """Rocks built from flat facets. Every facet is as bright as it faces the light, and all facets of one
    brightness share a path."""

    LIGHT = (-0.52, -0.62, 0.59)

    def __init__(self, paints: Sequence[str]) -> None:
        """`paints` go from the darkest to the brightest."""
        self._paints = paints
        self._facets = [""] * len(paints)

    def add(self, *corners: tuple[float, float, float]) -> None:
        """A facet from its corners with their heights."""
        first, second, third = corners[0], corners[1], corners[-1]
        ahead, aside = ([other[axis] - first[axis] for axis in range(3)] for other in (second, third))
        normal = [ahead[(axis + 1) % 3] * aside[(axis + 2) % 3]
                  - ahead[(axis + 2) % 3] * aside[(axis + 1) % 3] for axis in range(3)]
        facing = sum(part * ray for part, ray in zip(normal, self.LIGHT)) / math.copysign(
            math.hypot(*normal) or 1, normal[2])
        tone = round((facing + 0.35) / 1.3 * (len(self._paints) - 1))
        self._facets[min(max(tone, 0), len(self._paints) - 1)] += svg.polygon_path(
            [corner[:2] for corner in corners])

    @property
    def markup(self) -> str:
        return svg.group("".join(svg.path(data, paint, 0, stroke=paint)
                                 for data, paint in zip(self._facets, self._paints) if data),
                         None, stroke_width=0.7)


def standing_rock(defs: UnitDefs, name: str, outline: Sequence[Point], relief: str, ink: str,
                  height: float) -> str:
    """A shared rock with its ink line and its shadow on the ground."""
    foot = defs.shape(name + "-foot", svg.polygon(outline, None, 0))
    shadow = "".join(svg.use(foot, svg.translate(0.6 * height * share, 0.8 * height * share), fill="#000",
                             opacity=0.24) for share in (1, 0.5))
    return defs.shape(name, shadow + svg.use(foot, fill=ink, stroke=ink, stroke_width=2) + relief)


class Route:
    """The way through the twelve level markers and its four branches."""

    def __init__(self, region_id: int) -> None:
        self.places = region_node_positions(WORLDS["polymath"], region_id)
        self.main = [self.places["level", level] for level in range(1, LEVEL_COUNT + 1)]
        self.branches = [(self.places["level", level], place)
                         for (kind, level), place in self.places.items() if kind == "progressive"]

    def distance(self, point_x: float, point_y: float) -> float:
        """How far a place is from the straight connections between the markers."""
        place = point_x, point_y
        return min(nearest_distance(place, line) for line in (self.main, *self.branches))

    @staticmethod
    def winding(source: random.Random, places: Sequence[Point], sway: float) -> list[Point]:
        """Points of one curve through all places that swings to either side of the straight lines the map
        screen draws between them."""
        line = [places[0]]
        for start, end in zip(places, places[1:]):
            turn = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])) + 90
            side = source.choice((-1, 1))
            for share, direction in ((0.33, side), (0.67, -side)):
                on_line = (start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share)
                line.append(polar(sway * direction * source.uniform(0.6, 1.2), turn, on_line))
            line.append(end)
        return line

    def ways(self, source: random.Random, sway: float) -> list[list[Point]]:
        """The main way, and one way for each branch."""
        return [self.winding(source, self.main, sway),
                *(self.winding(source, pair, sway * 0.7) for pair in self.branches)]

    def area(self, source: random.Random, ways: Sequence[Sequence[Point]],
             sides: Sequence[Field] = (), spacing: float = 21) -> str:
        """Path data of the ways, of equal width everywhere and a little wider at every marker, with soft
        joints. `sides` gives the distance from other areas that belong to them."""
        blend, roughness = 9.0, wavy_noise(source, 60)
        lines = [_curve_samples(way) for way in ways]
        clearings = [(place, BRANCH_RADIUS if kind == "progressive" else CLEARING_RADIUS)
                     for (kind, _level), place in self.places.items()]

        def inside(point_x: float, point_y: float) -> float:
            place = point_x, point_y
            distances = [min(math.dist(place, sample) for sample in line) - WAY_HALF_WIDTH
                         for line in lines]
            distances += [math.dist(place, center) - radius for center, radius in clearings]
            distances += [side(point_x, point_y) for side in sides]
            nearest = min(distances)
            if nearest > 45:
                return -nearest
            return (blend * math.log(sum(math.exp((nearest - distance) / blend) for distance in distances))
                    - nearest + 0.9 * roughness(point_x, point_y))

        return area_above(inside, 0, spacing, 7)


def _curve_samples(points: Sequence[Point], step: float = 6) -> list[Point]:
    """Places along the curve that svg.smooth_path draws through the same points."""
    samples = []
    for index in range(len(points) - 1):
        before, start = points[max(index - 1, 0)], points[index]
        end, after = points[index + 1], points[min(index + 2, len(points) - 1)]
        count = max(round(math.dist(start, end) / step), 1)
        for part in range(count):
            share = part / count
            samples.append(tuple(0.5 * (
                2 * own + (following - previous) * share
                + (2 * previous - 5 * own + 4 * following - later) * share ** 2
                + (3 * own - previous - 3 * following + later) * share ** 3)
                for previous, own, following, later in zip(before, start, end, after)))
    return [*samples, points[-1]]


def wavy_noise(random_source: random.Random, wavelength: float) -> Field:
    """A slowly changing value, mostly between -1 and 1."""
    waves = []
    for index in range(6):
        degrees, length = random_source.uniform(0, 360), wavelength * random_source.uniform(0.7, 1.6)
        across, down = polar(2 * math.pi / length, degrees)
        waves.append((across, down, random_source.uniform(0, 2 * math.pi)))
    return lambda point_x, point_y: sum(
        math.sin(point_x * across + point_y * down + phase) for across, down, phase in waves) / 2.4


def nearest_distance(place: Point, line: Sequence[Point]) -> float:
    return min(_segment_distance(place, start, end) for start, end in zip(line, line[1:]))


def _segment_distance(point: Point, start: Point, end: Point) -> float:
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    share = ((point[0] - start[0]) * delta_x + (point[1] - start[1]) * delta_y) / (
        delta_x * delta_x + delta_y * delta_y)
    share = min(max(share, 0), 1)
    return math.hypot(point[0] - start[0] - share * delta_x, point[1] - start[1] - share * delta_y)


def crown_shape(source: random.Random, defs: UnitDefs, name: str, paints: Ramp, shadow: str,
                clump_count: int = 7) -> str:
    """A tree of radius 10 from above: round clumps of leaves around a middle one, each lit from the
    north-west, and the shadow on the ground."""
    turn = source.uniform(0, 360)
    rim = [polar(source.uniform(5.2, 6.4), turn + 360 * index / clump_count + source.uniform(-9, 9))
           for index in range(clump_count)]
    dots = [f"M{svg.numbers(center, 1)}h.1" for center in rim]
    lit = [dot for dot, center in zip(dots, rim)
           if light_share(math.degrees(math.atan2(center[1], center[0]))) > 0.1]
    outline = defs.shape(name + "-clumps", svg.path("".join(dots) + "M0 0h.1", None))
    markup = (svg.use(outline, "translate(3 4)", stroke=shadow, stroke_width=9, opacity=0.45)
              + svg.use(outline, stroke=paints.shadow, stroke_width=8.6)
              + svg.use(outline, "translate(-.6 -.8)", stroke=paints.mid, stroke_width=6)
              + svg.path("".join(lit) + "M-1.5-2h.1", None, stroke=paints.light, stroke_width=3,
                         transform="translate(-1.4 -1.8)"))
    return defs.shape(name, markup)


def placed(shape: str, center: Point, size: float) -> str:
    return svg.use(shape, svg.translate(*center) + svg.scale(round(size, 2)))
