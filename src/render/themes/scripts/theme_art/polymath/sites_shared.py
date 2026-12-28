"""What the sites and spawns of Polymath have in common: the pale limestone apron, tiled roofs and
the light of the north-west on curved parts."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..outline import polar
from ..shading import SHADOW_DIRECTION, UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette

INK = palette.INK


def limestone_apron(defs: UnitDefs, corners: Sequence[Point], joints: str) -> str:
    """The low slab under a building, with its shadow on the ground, which the renderer does not
    cast for sites. `joints` is path data for the gaps between its flagstones, or empty."""
    stone = palette.LIMESTONE
    surface = defs.linear("apron", (3, 3), (33, 33), (
        (0, stone.light), (0.6, stone.mid), (1, mix(stone.mid, stone.shadow, 0.5))))
    return (painted_shadow(svg.polygon_path(corners), 2)
            + svg.polygon(corners, surface, **ink_line(INK, 0.9))
            + (svg.path(joints, "none", stroke=stone.shadow, stroke_width=0.4) if joints else "")
            + lit_edges(corners, lighten(stone.light, 0.5), stone.shadow, 0.6))


def roof_ramp(color: str) -> Ramp:
    """The declared color of a building as roof tiles. The shadow turns toward violet."""
    return Ramp(mix(darken(color, 0.42), "#3a2038", 0.2), color, lighten(color, 0.32))


def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def tile_joints(eave: tuple[Point, Point], ridge: tuple[Point, Point]) -> str:
    """Path data for the gaps between three rows of tiles on one side of a roof."""
    row_count, tile_width = 3, 3.6
    middle, top = between(*eave, 0.5), between(*ridge, 0.5)
    down = [(low - high) / row_count for low, high in zip(middle, top)]
    joints = ""
    for row in range(1, row_count + 1):
        start, end = (between(eave[side], ridge[side], row / row_count) for side in (0, 1))
        if row < row_count:
            joints += svg.polygon_path([start, end], closed=False)
        length = math.dist(start, end)
        offset = tile_width * (0.5 if row % 2 else 1)
        while offset < length:
            joint = between(start, end, offset / length)
            joints += f"M{svg.numbers(joint, 1)}l{svg.numbers(down, 1)}"
            offset += tile_width
    return joints


def tiled_slope(defs: UnitDefs, name: str, eave: tuple[Point, Point], ridge: tuple[Point, Point],
                paint: str, joint_opacity: float) -> str:
    """One side of a roof with three rows of tiles. `eave` and `ridge` run in the same direction."""
    surface = defs.linear(name, between(*eave, 0.5), between(*ridge, 0.5),
                          ((0, darken(paint, 0.1)), (1, lighten(paint, 0.06))))
    return svg.polygon([*eave, *ridge[::-1]], surface) + svg.path(
        tile_joints(eave, ridge), "none", stroke=darken(paint, 0.45), stroke_width=0.4,
        opacity=joint_opacity)


def hipped_roof(defs: UnitDefs, corners: Sequence[Point], ridge: tuple[Point, Point],
                ramp: Ramp) -> str:
    """Four tiled slopes that rise to a ridge from north to south. `corners` runs clockwise from
    the north-west."""
    northwest, northeast, southeast, southwest = corners
    ridge_north, ridge_south = ridge
    markup = svg.polygon(corners, ramp.shadow, **ink_line(INK, 0.9))
    markup += tiled_slope(defs, "north", (northwest, northeast), (ridge_north, ridge_north),
                          ramp.light, 0.35)
    markup += tiled_slope(defs, "west", (southwest, northwest), (ridge_south, ridge_north),
                          mix(ramp.mid, ramp.light, 0.25), 0.35)
    markup += tiled_slope(defs, "east", (northeast, southeast), (ridge_north, ridge_south),
                          mix(ramp.mid, ramp.shadow, 0.55), 0.6)
    markup += tiled_slope(defs, "south", (southeast, southwest), (ridge_south, ridge_south),
                          mix(ramp.mid, ramp.shadow, 0.85), 0.6)
    south_hips = svg.polygon_path([southwest, ridge_south, southeast], closed=False)
    north_hips = svg.polygon_path([northwest, ridge_north, northeast], closed=False)
    markup += svg.path(south_hips, "none", stroke=mix(ramp.mid, ramp.light, 0.4), stroke_width=0.6)
    markup += svg.path(north_hips + svg.polygon_path(ridge, closed=False), "none",
                       stroke=lighten(ramp.light, 0.25), stroke_width=0.9)
    return markup + lit_edges(corners, lighten(ramp.light, 0.35), darken(ramp.shadow, 0.25), 0.6)


def facing_tone(ramp: Ramp, degrees: float) -> str:
    """The tone of a slope that falls toward `degrees`: light to the north-west, dark to the
    south-east."""
    share = math.cos(math.radians(degrees - 225))
    return mix(ramp.mid, ramp.light if share > 0 else ramp.shadow, abs(share))


def curved_bevel(defs: UnitDefs, name: str, ramp: Ramp, center: Point, radius: float) -> str:
    """Paint for the raised edge of a round part: light on its north-west half, dark on the other."""
    reach = radius * 0.7
    return defs.linear(name, (center[0] - reach, center[1] - reach),
                       (center[0] + reach, center[1] + reach),
                       ((0.3, ramp.light), (0.5, ramp.mid), (0.7, ramp.shadow)))


def turned(points: Sequence[Point], degrees: float, pivot: Point) -> list[Point]:
    """The points after a turn about `pivot`, clockwise on screen."""
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(pivot[0] + (point_x - pivot[0]) * cosine - (point_y - pivot[1]) * sine,
             pivot[1] + (point_x - pivot[0]) * sine + (point_y - pivot[1]) * cosine)
            for point_x, point_y in points]


def rectangle(origin: Point, size: Point) -> list[Point]:
    """Clockwise from the north-west corner."""
    (left, top), (width, height) = origin, size
    return [(left, top), (left + width, top), (left + width, top + height), (left, top + height)]


def circle_path(center: Point, radius: float) -> str:
    start = svg.numbers((center[0] - radius, center[1]))
    size, width = svg.numbers((radius, radius)), svg.number(2 * radius)
    return f"M{start}a{size} 0 1 1 {width} 0a{size} 0 1 1-{width} 0z"


def spoke(center: Point, degrees: float, inner_radius: float, outer_radius: float) -> str:
    """Path data for a piece of a radius."""
    return svg.polygon_path([polar(radius, degrees, center) for radius in (inner_radius, outer_radius)],
                            closed=False)


def shadow_place(position: Point, height: float) -> str:
    """The offset of the shadow under a part that is placed with svg.use at `position`."""
    return svg.translate(position[0] + SHADOW_DIRECTION[0] * height,
                         position[1] + SHADOW_DIRECTION[1] * height)
