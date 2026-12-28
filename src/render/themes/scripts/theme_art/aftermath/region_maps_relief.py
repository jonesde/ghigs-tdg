"""Shaded relief for the region maps: ridges raise a height field, and its slopes become tone bands.

A band holds all ground whose slope is turned to the light, or away from it, by more than one level. Four
or five bands on top of each other look like a soft hand-painted relief, and need no blur filter."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from .. import svg
from ..outline import signed_area
from ..shading import SHADOW_DIRECTION
from ..svg import Point

GridEdge = tuple[int, int, bool]


def simplified(points: Sequence[Point], tolerance: float) -> list[Point]:
    """Leaves out the points that lie closer than `tolerance` to the line between the kept ones."""
    if len(points) < 3:
        return list(points)
    start, end = points[0], points[-1]
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    length = math.hypot(delta_x, delta_y)
    distances = [abs(delta_x * (place[1] - start[1]) - delta_y * (place[0] - start[0])) / length if length
                 else math.dist(place, start) for place in points[1:-1]]
    farthest = max(range(len(distances)), key=distances.__getitem__)
    if distances[farthest] < tolerance:
        return [start, end]
    middle = farthest + 1
    return simplified(points[:middle + 1], tolerance)[:-1] + simplified(points[middle:], tolerance)


class ReliefField:
    """Heights on a grid. Draw ridges into it with `add_ridge`, then take the bands."""

    def __init__(self, box: tuple[float, float, float, float], step: float) -> None:
        self.left, self.top, self.step = box[0], box[1], step
        self.columns, self.rows = round(box[2] / step) + 1, round(box[3] / step) + 1
        self.heights = [[0.0] * self.columns for _row in range(self.rows)]

    def place(self, column: float, row: float) -> Point:
        return self.left + column * self.step, self.top + row * self.step

    def add_ridge(self, line: Sequence[Point], heights: Sequence[float], left_reach: float,
                  right_reach: float) -> None:
        """A crest with a height at every point. Each side falls off within its own reach, so a dune gets
        a long slope to the wind and a short one behind the crest. Left is meant along the line."""
        margin = 4 * max(left_reach, right_reach)
        for index in range(len(line) - 1):
            start, end = line[index], line[index + 1]
            delta_x, delta_y = end[0] - start[0], end[1] - start[1]
            squared_length = delta_x ** 2 + delta_y ** 2
            first_column = max(0, int((min(start[0], end[0]) - margin - self.left) / self.step))
            last_column = min(self.columns, int((max(start[0], end[0]) + margin - self.left) / self.step)
                              + 2)
            first_row = max(0, int((min(start[1], end[1]) - margin - self.top) / self.step))
            last_row = min(self.rows, int((max(start[1], end[1]) + margin - self.top) / self.step) + 2)
            for row in range(first_row, last_row):
                for column in range(first_column, last_column):
                    place_x, place_y = self.place(column, row)
                    offset_x, offset_y = place_x - start[0], place_y - start[1]
                    share = min(max((offset_x * delta_x + offset_y * delta_y) / squared_length, 0), 1)
                    distance = math.hypot(offset_x - share * delta_x, offset_y - share * delta_y)
                    on_left = delta_x * offset_y - delta_y * offset_x < 0
                    crest = heights[index] + (heights[index + 1] - heights[index]) * share
                    height = crest * math.exp(-distance / (left_reach if on_left else right_reach))
                    if height > self.heights[row][column]:
                        self.heights[row][column] = height

    def multiply(self, factor: Callable[[float, float], float]) -> None:
        """Levels the ground where `factor` goes to 0, for a road or a building."""
        for row in range(self.rows):
            for column in range(self.columns):
                self.heights[row][column] *= factor(*self.place(column, row))

    def _slopes(self) -> list[list[float]]:
        """Above 0 where the ground faces the light. The border stays level, which closes all outlines."""
        slopes = [[0.0] * self.columns for _row in range(self.rows)]
        for row in range(1, self.rows - 1):
            for column in range(1, self.columns - 1):
                slopes[row][column] = (
                    SHADOW_DIRECTION[0] * (self.heights[row][column + 1] - self.heights[row][column - 1])
                    + SHADOW_DIRECTION[1] * (self.heights[row + 1][column] - self.heights[row - 1][column])
                ) / (2 * self.step)
        return slopes

    def bands(self, levels: Sequence[float], tolerance: float = 1.0,
              smallest: float = 40) -> list[str]:
        """One path for each level: all ground that is lit more than a level above 0, or turned away from
        the light more than one below 0."""
        slopes = self._slopes()
        paths = []
        for level in levels:
            path_data = ""
            for loop in self._outlines(slopes, 1 if level > 0 else -1, abs(level)):
                if abs(signed_area(loop)) < smallest:
                    continue
                half = max(range(len(loop)), key=lambda index: math.dist(loop[0], loop[index]))
                points = (simplified(loop[:half + 1], tolerance)[:-1]
                          + simplified([*loop[half:], loop[0]], tolerance)[:-1])
                if len(points) > 2:
                    path_data += svg.polygon_path(points)
            paths.append(path_data)
        return paths

    def _outlines(self, slopes: list[list[float]], sign: int, level: float) -> list[list[Point]]:
        """Marching squares. Every segment runs from an edge where the band ends to the next one where it
        begins again, so the segments of neighboring cells form closed loops."""
        following: dict[GridEdge, GridEdge] = {}
        for row in range(self.rows - 1):
            for column in range(self.columns - 1):
                inside = [sign * slopes[row + down][column + right] > level
                          for down, right in ((0, 0), (0, 1), (1, 1), (1, 0))]
                if len(set(inside)) == 1:
                    continue
                edges = ((row, column, True), (row, column + 1, False), (row + 1, column, True),
                         (row, column, False))
                for side in range(4):
                    if inside[side] and not inside[(side + 1) % 4]:
                        entry = next(other % 4 for other in range(side + 1, side + 4)
                                     if not inside[other % 4] and inside[(other + 1) % 4])
                        following[edges[side]] = edges[entry]
        loops = []
        while following:
            edge = next(iter(following))
            loop = []
            while edge in following:
                row, column, horizontal = edge
                near = sign * slopes[row][column]
                far = sign * (slopes[row][column + 1] if horizontal else slopes[row + 1][column])
                share = (level - near) / (far - near)
                loop.append(self.place(column + share * horizontal, row + share * (not horizontal)))
                edge = following.pop(edge)
            loops.append(loop)
        return loops
