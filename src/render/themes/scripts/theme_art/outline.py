"""Outlines as lists of points: regular shapes, seeded irregular shapes, insets, mirroring.

Angles are degrees, 0 is +X, and they turn clockwise on screen because y points down.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .svg import Point, numbers


def seeded_random(*parts: object) -> random.Random:
    """The same parts give the same shapes on every run, which keeps the output stable."""
    return random.Random(":".join(str(part) for part in parts))


def polar(radius: float, degrees: float, center: Point = (0, 0)) -> Point:
    radians = math.radians(degrees)
    return center[0] + radius * math.cos(radians), center[1] + radius * math.sin(radians)


def ellipse_points(center: Point, radius_x: float, radius_y: float, count: int,
                   start_degrees: float = 0) -> list[Point]:
    points = []
    for index in range(count):
        unit_x, unit_y = polar(1, start_degrees + 360 * index / count)
        points.append((center[0] + radius_x * unit_x, center[1] + radius_y * unit_y))
    return points


def regular_polygon(center: Point, radius: float, side_count: int,
                    start_degrees: float = 0) -> list[Point]:
    return ellipse_points(center, radius, radius, side_count, start_degrees)


def star_points(center: Point, outer_radius: float, inner_radius: float, tip_count: int,
                start_degrees: float = 0) -> list[Point]:
    step = 180 / tip_count
    return [polar(inner_radius if index % 2 else outer_radius, start_degrees + step * index, center)
            for index in range(tip_count * 2)]


def symmetric_outline(upper_side: Sequence[Point]) -> list[Point]:
    """Closes an outline that is mirrored about the X axis. `upper_side` runs from the front to
    the rear at y <= 0; points on the axis are not doubled."""
    lower_side = [(point_x, -point_y) for point_x, point_y in reversed(upper_side) if point_y != 0]
    return [*upper_side, *lower_side]


def irregular_outline(random_source: random.Random, center: Point, radius_x: float, radius_y: float,
                      point_count: int = 9, roughness: float = 0.15) -> list[Point]:
    """A rounded blob whose radius varies by up to `roughness` of itself. Draw it with
    smooth_path."""
    points = []
    for index in range(point_count):
        degrees = 360 * (index + random_source.uniform(-0.25, 0.25)) / point_count
        reach = 1 - roughness * random_source.random()
        unit_x, unit_y = polar(reach, degrees)
        points.append((center[0] + radius_x * unit_x, center[1] + radius_y * unit_y))
    return points


def irregular_symmetric_outline(random_source: random.Random, center_x: float, radius_x: float,
                                radius_y: float, half_count: int = 5,
                                roughness: float = 0.15) -> list[Point]:
    """The irregular blob for a part that rotates: both halves about the X axis are equal."""
    upper_side = [(center_x + radius_x * (1 - roughness * random_source.random()), 0.0)]
    for index in range(1, half_count):
        degrees = -180 * (index + random_source.uniform(-0.25, 0.25)) / half_count
        reach = 1 - roughness * random_source.random()
        unit_x, unit_y = polar(reach, degrees)
        upper_side.append((center_x + radius_x * unit_x, radius_y * unit_y))
    upper_side.append((center_x - radius_x * (1 - roughness * random_source.random()), 0.0))
    return symmetric_outline(upper_side)


def tapered_stroke(line: Sequence[Point], widths: Sequence[float]) -> list[Point]:
    """The outline of a stroke that follows a line with its own width at every point: a blade, a crack,
    a horn. Draw it as a polygon, or with smooth_path."""
    left, right = [], []
    for index, (point_x, point_y) in enumerate(line):
        before, after = line[max(index - 1, 0)], line[min(index + 1, len(line) - 1)]
        delta_x, delta_y = after[0] - before[0], after[1] - before[1]
        length = math.hypot(delta_x, delta_y) or 1.0
        offset_x, offset_y = -delta_y / length * widths[index] / 2, delta_x / length * widths[index] / 2
        left.append((point_x + offset_x, point_y + offset_y))
        right.append((point_x - offset_x, point_y - offset_y))
    return [*left, *reversed(right)]


def signed_area(points: Sequence[Point]) -> float:
    return sum(points[index - 1][0] * point[1] - point[0] * points[index - 1][1]
               for index, point in enumerate(points)) / 2


def inset_outline(points: Sequence[Point], distance: float) -> list[Point]:
    """Moves every edge inward by `distance`. Sharp corners are cut back to twice the distance,
    so a thin spike does not turn inside out."""
    inward_sign = 1 if signed_area(points) > 0 else -1
    count = len(points)
    moved = []
    for index in range(count):
        before, corner, after = points[index - 1], points[index], points[(index + 1) % count]
        normals = []
        for start, end in ((before, corner), (corner, after)):
            delta_x, delta_y = end[0] - start[0], end[1] - start[1]
            length = math.hypot(delta_x, delta_y) or 1.0
            normals.append((-delta_y / length * inward_sign, delta_x / length * inward_sign))
        sum_x, sum_y = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        squared_length = sum_x * sum_x + sum_y * sum_y
        scale = 2 / squared_length if squared_length > 1e-6 else 0.0
        step = min(scale * math.sqrt(squared_length), 2.0) * distance
        length = math.sqrt(squared_length) or 1.0
        moved.append((corner[0] + sum_x / length * step, corner[1] + sum_y / length * step))
    return moved


def rounded_path(points: Sequence[Point], radius: float) -> str:
    """Straight edges with rounded corners. The rounding never uses more than half an edge."""
    count = len(points)
    path_data = ""
    for index in range(count):
        before, corner, after = points[index - 1], points[index], points[(index + 1) % count]
        near_points = []
        for other in (before, after):
            delta_x, delta_y = other[0] - corner[0], other[1] - corner[1]
            length = math.hypot(delta_x, delta_y) or 1.0
            reach = min(radius, length / 2) / length
            near_points.append((corner[0] + delta_x * reach, corner[1] + delta_y * reach))
        path_data += ("L" if path_data else "M") + numbers(near_points[0])
        path_data += "Q" + numbers((*corner, *near_points[1]))
    return path_data + "Z"
