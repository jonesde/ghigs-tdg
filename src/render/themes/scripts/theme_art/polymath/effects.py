"""The particle chips and the death clip of Polymath: splinters of a solid, and a whole one that comes
apart."""

from __future__ import annotations

from typing import Any, NamedTuple

from .. import svg
from ..frames import effects_record
from ..outline import polar
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette

INK = palette.INK
# The renderer multiplies a chip with a color, so the tones of its facets are plain grays.
CHIP_LIGHT, CHIP_MIDDLE, CHIP_DARK, CHIP_EDGE = "#ffffff", "#d2d2d2", "#a0a0a0", "#707070"
# The facets of one piece in turn around its middle. The order has no lit side.
FACET_TONES = ("#ffffff", "#c3d2df", "#eef4f8", "#d6e2eb", "#fafcfe")
DEATH_SECONDS = 0.42


class Shard(NamedTuple):
    """One of the six pieces of the dying solid. `goal` is where its middle ends, `spin` how far it turns
    until then, `last_size` how small it gets."""

    corners: tuple[Point, ...]
    goal: Point
    spin: float
    last_size: float


# All cracks meet near the middle. The two smallest pieces are corners that break off and fly farthest,
# the largest hardly leaves its place, so the pieces never stand in a ring.
CRACK_CENTER: Point = (0.6, 0.6)
SHARDS = (Shard((CRACK_CENTER, (-10.8, 0), (-7, -8), (-1.4, -9.2), (8, -5.2)), (-1, -3.8), 40, 0.66),
          Shard((CRACK_CENTER, (8, -5.2), (11.8, 0), (4.2, 10.3)), (9.6, 2.6), -58, 0.6),
          Shard((CRACK_CENTER, (-2.5, 9), (-9.1, 3.6), (-10.8, 0)), (-6.8, 8.2), -84, 0.56),
          Shard((CRACK_CENTER, (4.2, 10.3), (-2.5, 9)), (3.4, 11.4), 135, 0.62),
          Shard(((4.2, -10.3), (8, -5.2), (-1.4, -9.2)), (8.8, -10.2), 170, 0.8),
          Shard(((-7.4, 8.4), (-9.1, 3.6), (-2.5, 9)), (-11.8, -0.4), -95, 0.86))


def chip_solid(outline: list[Point], facets: list[tuple[list[Point], str]]) -> str:
    return (svg.polygon(outline, CHIP_EDGE, stroke=CHIP_EDGE, stroke_width=1.6)
            + "".join(svg.polygon(points, tone) for points, tone in facets))


def triangle_chip() -> str:
    corners = [polar(15, 120 * index) for index in range(3)]
    return chip_solid(corners, [([corners[index], corners[(index + 1) % 3], (0, 0)], tone)
                                for index, tone in enumerate((CHIP_MIDDLE, CHIP_LIGHT, CHIP_DARK))])


def kite_chip() -> str:
    front, left, rear, right = (15, 0), (-6, -5), (-15, 0), (-6, 5)
    return chip_solid([front, left, rear, right], [
        ([front, left, rear], CHIP_LIGHT), ([front, right, rear], CHIP_MIDDLE)])


def bar_chip() -> str:
    return chip_solid([(-13, -5.5), (13, -5.5), (13, 5.5), (-13, 5.5)], [
        ([(-13, -5.5), (13, -5.5), (13, 0.8), (-13, 0.8)], CHIP_LIGHT),
        ([(-13, 0.8), (13, 0.8), (13, 5.5), (-13, 5.5)], CHIP_MIDDLE)])


def hexagon_chip() -> str:
    rim = [polar(11.5, 60 * index) for index in range(6)]
    table = [(point_x * 0.55, point_y * 0.55) for point_x, point_y in rim]
    return chip_solid(rim, [(rim, CHIP_MIDDLE), (table, CHIP_LIGHT)])


def flash(size: float) -> str:
    """The burst of light between the facets: a star with a hot core."""
    points = [polar(size if index % 2 == 0 else size * 0.42, 30 * index) for index in range(12)]
    return (svg.polygon(points, "#ffcf6b", **ink_line(INK, 0.6))
            + svg.polygon([(point_x * 0.6, point_y * 0.6) for point_x, point_y in points], palette.CHALK))


def sparks(start: float, length: float) -> str:
    """Short rays of light in the gaps between the pieces."""
    rays = "".join(svg.polygon_path([polar(radius, degrees, CRACK_CENTER)
                                     for radius in (start, start + length * share)], closed=False)
                   for degrees, share in ((-37, 1), (68, 0.7), (108, 1), (177, 0.6), (-104, 0.8)))
    return svg.path(rays, "none", stroke=palette.CHALK, stroke_width=1.3)


class ShardShapes:
    """The shared shapes of all pieces, each around its own middle: the solid piece, and the same outline
    as a chalk line on ink, which shows on dark loam and on pale sand."""

    def __init__(self, defs: UnitDefs) -> None:
        self.middles: list[Point] = []
        self.layers: dict[str, list[str]] = {"solid": [], "drawn": []}
        for number, shard in enumerate(SHARDS):
            middle_x, middle_y = (sum(corner[axis] for corner in shard.corners) / len(shard.corners)
                                  for axis in (0, 1))
            self.middles.append((middle_x, middle_y))
            corners = [(point_x - middle_x, point_y - middle_y) for point_x, point_y in shard.corners]
            outline = defs.shape(f"outline{number}", svg.polygon(corners, None))
            facets = "".join(
                svg.polygon([corner, corners[(index + 1) % len(corners)], (0, 0)], FACET_TONES[index])
                for index, corner in enumerate(corners) if index)
            self.layers["solid"].append(defs.shape(f"solid{number}", (
                svg.use(outline, None, fill=FACET_TONES[0], stroke=INK, stroke_width=2.4,
                        paint_order="stroke")
                + facets + svg.use(outline, None, fill="none", stroke=palette.CHALK, stroke_width=0.8))))
            self.layers["drawn"].append(defs.shape(f"drawn{number}", (
                svg.use(outline, None, fill="none", stroke=INK, stroke_width=2.8)
                + svg.use(outline, None, fill="none", stroke=palette.CHALK, stroke_width=1.2))))

    def placed(self, layer: str, progress: float) -> str:
        """All six pieces after this share of their flight."""
        markup = ""
        for shard, middle, shape in zip(SHARDS, self.middles, self.layers[layer]):
            place = (start + (end - start) * progress for start, end in zip(middle, shard.goal))
            markup += svg.use(shape, svg.translate(*place) + svg.rotate(shard.spin * progress)
                              + svg.scale(1 - (1 - shard.last_size) * progress))
        return markup


def death_frames(defs: UnitDefs) -> list[str]:
    """A white solid is already cracked when the clip starts. Light bursts out, its six pieces tumble
    away at different speeds, turn into drawn outlines and fade."""
    shapes = ShardShapes(defs)
    # Share of the flight, opacity of the faces and of the whole, rays, size of the star.
    moments = ((0.05, 1, 1, "", 6), (0.36, 1, 1, sparks(9, 4.5), 8.5), (0.58, 1, 1, sparks(12, 2.5), 3.6),
               (0.75, 1, 1, "", 0), (0.87, 0.4, 1, "", 0), (0.95, 0, 0.85, "", 0), (1, 0, 0.5, "", 0))
    frames = []
    for progress, solidity, visibility, rays, star_size in moments:
        frame = rays
        if solidity:
            solid = shapes.placed("solid", progress)
            frame += svg.group(solid, None, opacity=solidity) if solidity < 1 else solid
        if solidity < 1:
            frame += shapes.placed("drawn", progress)
        if star_size:
            frame += svg.group(flash(star_size), svg.translate(*CRACK_CENTER))
        frames.append(svg.group(frame, None, opacity=visibility) if visibility < 1 else frame)
    return frames


def build() -> dict[str, Any] | None:
    defs = UnitDefs("polymath", "effects")
    chips = [triangle_chip(), kite_chip(), bar_chip(), hexagon_chip()]
    return {"effects": effects_record(defs, chips, death_frames(defs), DEATH_SECONDS)}
