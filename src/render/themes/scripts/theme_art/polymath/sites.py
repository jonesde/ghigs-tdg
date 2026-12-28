"""Buildings, caches and spawns of Polymath. Buildings stand on a pale limestone apron, never on
the slate of the towers, and all light comes from the north-west."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..images import tile_image
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette

INK = palette.INK
# The hot metal that marks the building which raises tower damage.
HOT_TIP = palette.TOWER_COLORS["cannon"]


def limestone_apron(defs: UnitDefs, corners: Sequence[Point], joints: str) -> str:
    """The low slab under a building, with its shadow on the ground, which the renderer does not
    cast for sites. `joints` is path data for the gaps between its flagstones."""
    stone = palette.LIMESTONE
    surface = defs.linear("apron", (3, 3), (33, 33), (
        (0, stone.light), (0.6, stone.mid), (1, mix(stone.mid, stone.shadow, 0.5))))
    return (painted_shadow(svg.polygon_path(corners), 2)
            + svg.polygon(corners, surface, **ink_line(INK, 0.9))
            + svg.path(joints, "none", stroke=stone.shadow, stroke_width=0.4)
            + lit_edges(corners, lighten(stone.light, 0.5), stone.shadow, 0.6))


def roof_ramp(color: str) -> Ramp:
    """The declared color of a building as roof tiles. The shadow turns toward violet."""
    return Ramp(mix(darken(color, 0.42), "#3a2038", 0.2), color, lighten(color, 0.32))


def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def tiled_slope(defs: UnitDefs, name: str, eave: tuple[Point, Point], ridge: tuple[Point, Point],
                paint: str, joint_opacity: float) -> str:
    """One side of a roof with three rows of tiles. `eave` and `ridge` run in the same direction."""
    row_count, tile_width = 3, 3.6
    middle, top = between(*eave, 0.5), between(*ridge, 0.5)
    surface = defs.linear(name, middle, top, ((0, darken(paint, 0.1)), (1, lighten(paint, 0.06))))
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
    return svg.polygon([*eave, *ridge[::-1]], surface) + svg.path(
        joints, "none", stroke=darken(paint, 0.45), stroke_width=0.4, opacity=joint_opacity)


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


def drafting_dividers(defs: UnitDefs, hinge: Point, tips: tuple[Point, Point]) -> str:
    """An open pair of dividers with its shadow. Both legs have their lit side in the west, and
    their points are red-hot."""
    steel, brass, head_radius = palette.STEEL, palette.BRASS, 3
    legs, lit_halves, hot_points = "", "", ""
    for tip in tips:
        length = math.dist(hinge, tip)
        west_x, west_y = (hinge[1] - tip[1]) / length, (tip[0] - hinge[0]) / length
        half_widths = ((0, 1.5), (0.5, 1.9), (0.56, 1.25), (0.84, 0.95), (1, 0.1))
        axis = [between(hinge, tip, share) for share, _half_width in half_widths]
        west, east = ([(point_x + side * half_width * west_x, point_y + side * half_width * west_y)
                       for (point_x, point_y), (_share, half_width) in zip(axis, half_widths)]
                      for side in (1, -1))
        legs += svg.polygon_path([*west, *reversed(east)])
        lit_halves += svg.polygon_path([*west, *reversed(axis)])
        hot_points += svg.polygon_path([*west[3:], *reversed(east[3:])])
    grip = (hinge[0] - 1.3, hinge[1] - 6, 2.6, 5)
    outline = defs.shape("dividers", (
        svg.path(legs, None) + svg.circle(*hinge, head_radius, None) + svg.rect(*grip, None, 0.8)))
    grip_paint = defs.linear("grip", (grip[0], 0), (grip[0] + grip[2], 0), (
        (0, brass.mid), (0.3, brass.light), (1, brass.shadow)))
    head_paint = defs.lit_dome("head", brass, hinge, head_radius)
    knurls = "".join(f"M{svg.numbers((grip[0] + 0.4, grip[1] + 1 + 0.9 * index))}h1.8"
                     for index in range(3))
    return (svg.use(outline, "translate(1.2 1.6)", opacity=0.35)
            + svg.use(outline, None, fill=INK, stroke=INK, stroke_width=1.8)
            + svg.path(legs, mix(steel.mid, steel.shadow, 0.3))
            + svg.path(lit_halves, lighten(steel.light, 0.35))
            + svg.path(hot_points, HOT_TIP, stroke=INK, stroke_width=0.35)
            + svg.rect(*grip, grip_paint, 0.8)
            + svg.path(knurls, "none", stroke=brass.shadow, stroke_width=0.35)
            + svg.circle(*hinge, head_radius, head_paint, stroke=INK, stroke_width=0.6)
            + svg.circle(*hinge, 1, steel.light, stroke=INK, stroke_width=0.5))


def armory() -> str:
    """A large pair of dividers with hot points, laid open over the ridge of a hipped roof."""
    defs = UnitDefs("polymath", "site-armory")
    apron = limestone_apron(defs, [(3.4, 3.4), (32.6, 3.4), (32.6, 32.6), (3.4, 32.6)],
                            "M10.7 4v28M18 4v28M25.3 4v28M4 10.7h28M4 18h28M4 25.3h28")
    eaves = [(6.2, 6.2), (29.8, 6.2), (29.8, 29.8), (6.2, 29.8)]
    roof = painted_shadow(svg.polygon_path(eaves), 2.4) + hipped_roof(
        defs, eaves, ((18, 14), (18, 22)), roof_ramp(palette.BUILDING_COLORS["armory"]))
    dividers = drafting_dividers(defs, (18, 8), ((5.6, 33.6), (30.4, 33.6)))
    return tile_image(apron + roof + dividers, defs.markup)


BUILDINGS = {
    "armory": armory,
}


def build() -> dict[str, Any] | None:
    return {"sites": {"buildings": {name: draw() for name, draw in BUILDINGS.items()}}}
