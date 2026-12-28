"""Ground textures whose left and right edges, and top and bottom edges, fit together.

The renderer repeats a surface's `detail` every 180 units and a region's `tone` every 252. A mark
that crosses an edge is cut there, so the rest of it has to enter at the opposite edge.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable

from .images import DETAIL_SIZE, TONE_SIZE, detail_image, tone_image
from .ink_bounds import frame_ink_box
from .svg import Point, group

DrawMark = Callable[[float, float], str]


def repeated_places(place: Point, reach: float, size: float = DETAIL_SIZE) -> list[Point]:
    """A place in a texture, and its copies beyond the opposite edges when a mark that extends by `reach`
    in every direction crosses an edge there. Stamp the same mark at all of them."""
    def positions(value: float) -> list[float]:
        copies = (value % size + offset for offset in (0, -size, size))
        return [copy for copy in copies if -reach < copy < size + reach]

    columns, rows = positions(place[0]), positions(place[1])
    return [(column, row) for column in columns for row in rows]


class SeamlessTexture:
    def __init__(self, size: float) -> None:
        self.size = size
        self._marks: list[str] = []

    def stamp(self, draw: DrawMark, center_x: float, center_y: float, reach: float | None = None) -> None:
        """Adds a mark, and its copies on the opposite edges and corners when it crosses an edge.
        `draw` receives the center, so a copy costs no transform. It must return the same mark
        every time: choose random values before the call, not inside it.

        The mark is measured, which works only for plain shapes. A mark with svg.use needs `reach`, the
        distance from its center that it stays within."""
        center_x, center_y = center_x % self.size, center_y % self.size
        if reach is not None:
            self._marks += [draw(*place) for place in repeated_places((center_x, center_y), reach, self.size)]
            return
        minimum_x, minimum_y, maximum_x, maximum_y = frame_ink_box(draw(center_x, center_y))
        # A ripple across the whole texture is its own continuation, so it gets no copies there.
        offsets = (0, -self.size, self.size)
        offsets_x = offsets if maximum_x - minimum_x < self.size else (0,)
        offsets_y = offsets if maximum_y - minimum_y < self.size else (0,)
        for offset_y in offsets_y:
            for offset_x in offsets_x:
                inside_x = maximum_x + offset_x > 0 and minimum_x + offset_x < self.size
                inside_y = maximum_y + offset_y > 0 and minimum_y + offset_y < self.size
                if inside_x and inside_y:
                    self._marks.append(draw(center_x + offset_x, center_y + offset_y))

    def scatter(self, random_source: random.Random, count: int, minimum_distance: float) -> list[Point]:
        """Centers that keep their distance across the edges too, so the repeat shows no gap and
        no cluster. Returns fewer than `count` when the texture is full."""
        centers: list[Point] = []
        for _attempt in range(count * 40):
            if len(centers) == count:
                break
            candidate = (random_source.uniform(0, self.size), random_source.uniform(0, self.size))
            if all(self._distance(candidate, center) >= minimum_distance for center in centers):
                centers.append(candidate)
        return centers

    def _distance(self, first: Point, second: Point) -> float:
        deltas = (abs(own - other) for own, other in zip(first, second))
        return math.hypot(*(min(delta, self.size - delta) for delta in deltas))

    def wave(self, amplitude: float, wave_count: int, phase_degrees: float = 0,
             step: float = 6) -> list[Point]:
        """Offsets (x, y) of a ripple that crosses the whole texture. `wave_count` is a whole
        number, so the line leaves the right edge where it enters at the left. Draw it with
        svg.smooth_path at any height and stamp it at x = 0."""
        point_count = round(self.size / step) + 2
        points = []
        for index in range(-2, point_count + 1):
            offset_x = index * self.size / (point_count - 2)
            angle = 2 * math.pi * wave_count * offset_x / self.size + math.radians(phase_degrees)
            points.append((offset_x, amplitude * math.sin(angle)))
        return points

    @property
    def content(self) -> str:
        return "".join(self._marks)

    def image(self, defs: str = "", **paint: object) -> str:
        """`paint` goes on the group around all marks, for example one stroke color for all."""
        content = group(self.content, None, **paint) if paint else self.content
        return {DETAIL_SIZE: detail_image, TONE_SIZE: tone_image}[self.size](content, defs)
