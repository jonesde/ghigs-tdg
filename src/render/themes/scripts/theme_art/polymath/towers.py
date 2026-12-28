"""Towers of Polymath: drafting instruments on slate pads with a pale rim."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import Ramp, lighten, mix
from ..frames import tower_record
from ..outline import inset_outline, regular_polygon, symmetric_outline
from ..shading import UnitDefs, edged_outline, ink_line, lit_edges, mirrored_pair, painted_shadow
from ..svg import Point
from . import palette
from .towers_devices import chaining_illogic, frozen_factor, linear_projection
from .towers_guns import scatter_plot, sub_tractor, unbounded_vector
from .towers_shared import (INK, PAD_CENTER, SLATE, STEEL, accent_ramp, boxes_path, hexagon_bolts,
                            radial_ticks, slate_pad)

# The apothem of this octagon ends where a muzzle at x = 15 ends, so every muzzle cuts the rim.
OCTAGON_PAD_RADIUS = 17.4
TILE = 36


def turning_groove(radius: float, width: float, tick_count: int) -> str:
    """The groove in a slate plate in which a heavy turret turns, with a few pale divisions."""
    length = width - 1.1
    ticks = radial_ticks(PAD_CENTER, radius + width / 2 - 0.55, tick_count, length, length, 1)
    return (svg.circle(*PAD_CENTER, radius, "none", stroke=lighten(SLATE.light, 0.12),
                       stroke_width=width + 0.8)
            + svg.circle(*PAD_CENTER, radius, "none", stroke=mix(SLATE.shadow, SLATE.mid, 0.5),
                         stroke_width=width)
            + svg.path(ticks, "none", stroke=mix(SLATE.light, palette.SLATE_RIM, 0.4),
                       stroke_width=0.8))


def beveled_die(defs: UnitDefs, enamel: Ramp, side: float) -> str:
    """Id of a die seen from above, centered on the origin: a flat top between four bevels. The
    bevels differ in pairs, so the cube shows its edges and still looks the same at every
    heading."""
    half, bevel, corner = side / 2, side * 0.15, side * 0.09
    table = half - bevel
    spread, pip_radius = side * 0.21, side * 0.094
    pips = svg.circle(0, 0, pip_radius, None) + "".join(
        svg.circle(side_x * spread, side_y * spread, pip_radius, None)
        for side_x in (1, -1) for side_y in (1, -1))
    outline = [(half, -half + corner), (half - corner, -half)]
    outline = [(sign_x * point_x, sign_y * point_y) for sign_x, sign_y, points in (
        (1, 1, outline), (-1, 1, outline[::-1]), (-1, -1, outline), (1, -1, outline[::-1]))
        for point_x, point_y in points]
    side_bevel = svg.polygon([(half - corner, -half), (table, -table), (-table, -table),
                              (-half + corner, -half)], enamel.shadow)
    face = defs.radial("die-face", (0, 0), side * 0.55, (
        (0, mix(enamel.mid, enamel.light, 0.45)), (0.7, enamel.mid)))
    return defs.shape("die", (
        svg.polygon(outline, mix(enamel.mid, enamel.shadow, 0.55), **ink_line(INK, 0.8))
        + mirrored_pair(side_bevel)
        + svg.rect(-table, -table, 2 * table, 2 * table, face, 0.5, stroke=enamel.light,
                   stroke_width=0.45)
        + svg.group(pips, None, fill=mix(enamel.shadow, INK, 0.75))))


def bell_chart(base_x: float, height: float, curve_paint: str) -> str:
    """The histogram behind the die: five ivory blocks that touch each other and rise from the rear
    toward the front, with the bell curve as one bold line over their ends."""
    ivory, block_width = palette.IVORY, 2.6
    blocks = [(base_x, block_width * (index - 2.5), height * share, block_width)
              for index, share in enumerate((0.3, 0.65, 1, 0.65, 0.3))]
    tops = [(left + 0.3, top + 0.25, length - 0.7, block_width - 0.5)
            for left, top, length, _width in blocks]
    curve = svg.smooth_path([(base_x + 1.5 + height * math.exp(-(offset / 3.5) ** 2 / 2), offset)
                             for offset in (6.7 * step / 6 for step in range(-6, 7))], closed=False)
    return (svg.path(boxes_path(blocks), ivory.shadow, **ink_line(INK, 0.6))
            + svg.path(boxes_path(tops), ivory.light)
            + svg.path(curve, "none", stroke=INK, stroke_width=2.7)
            + svg.path(curve, "none", stroke=curve_paint, stroke_width=1.4))


def stochastic_distribution() -> dict[str, Any]:
    """From above: a dark steel sled with a fat die in the open clamp at its front, and a histogram
    under a bell curve at its rear. The orange cube between two pale jaws has to survive at 24
    pixels, and then the stepped ivory blocks."""
    defs, color = UnitDefs("polymath", "cannon"), palette.TOWER_COLORS["cannon"]
    enamel = accent_ramp(color)
    mount = (slate_pad(defs, regular_polygon(PAD_CENTER, OCTAGON_PAD_RADIUS, 8, 22.5))
             + turning_groove(12.4, 2.6, 12))

    dark_steel = Ramp("#2a323a", "#52606c", STEEL.mid)
    sled = symmetric_outline([(11.4, -4.4), (-8, -4.4), (-9.4, -7), (-13, -7), (-13.9, -5.4)])
    die = beveled_die(defs, enamel, 11.2)
    carriage = defs.shape("carriage", (
        edged_outline(sled, dark_steel.mid, INK, dark_steel.light, 0.9, 0.5)
        + bell_chart(-12.8, 7.6, color)))

    # The jaws of a caliper: they open toward the front and have pale tips.
    jaw = [(13.7, -6.3), (12.6, -8.1), (2.2, -8.1), (-0.4, -7), (-1.9, -4.6), (-1.9, 0)]
    bore = [(0, 0), (0, -4.6), (1.2, -5.8), (11.4, -5.8)]
    clamp_outline = [*symmetric_outline(jaw), *reversed(symmetric_outline(bore[::-1]))]
    tip = [(13.7, -6.3), (12.6, -8.1), (10, -8.1), (10, -5.8), (11.4, -5.8)]
    clamp = defs.shape("clamp", (
        svg.rect(-0.4, -6.2, 12, 12.4, dark_steel.shadow, **ink_line(INK, 0.9))
        + svg.path("M2.4-3.4H10M2.4 3.4H10", "none", stroke=dark_steel.mid, stroke_width=1)
        + edged_outline(clamp_outline, STEEL.mid, INK, STEEL.light, 0.9, 0.55)
        + mirrored_pair(edged_outline(tip, palette.IVORY.light, INK, "#fffaf0", 0.6, 0.45))))

    flash = [(15.2, 0), (11.8, -2), (12.9, -5.8), (8.8, -4.2), (6, -7.6), (3.6, -4.3), (-1.4, -4.6),
             (1.2, 0)]
    heart = [(13.6, 0), (10.6, -1.5), (11.2, -4), (8, -2.9), (6, -5.2), (4, -3), (1.2, -3), (2.6, 0)]
    flames = (svg.polygon(symmetric_outline(flash), "#ffb347", **ink_line(INK, 0.8))
              + svg.polygon(symmetric_outline(heart), palette.CHALK))

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -3.4, "settle": -1.7}[state]
        load = {"rest": svg.use(die, svg.translate(5.9)), "discharge": flames, "settle": ""}[state]
        return svg.use(carriage) + svg.use(clamp, svg.translate(recoil) or None) + load

    return tower_record(defs, color, mount, turret, shot=svg.use(die, svg.scale(1.98)))


def corner_square(low: float, high: float) -> list[Point]:
    return [(low, low), (high, low), (high, high), (low, high)]


def turned_on_tile(points: list[Point], quarter_turns: int) -> list[Point]:
    """The points after clockwise quarter turns about the middle of the tile."""
    for _turn in range(quarter_turns):
        points = [(TILE - point_y, point_x) for point_x, point_y in points]
    return points


def ruler_edge(width: float) -> str:
    """Four ivory rulers along the edges of the tile. Their divisions have one distance all along a
    row of walls, because the first and the last stand half a step from the corners."""
    ivory, step = palette.IVORY, TILE / 10
    outer = corner_square(0.5, TILE - 0.5)
    ticks = ""
    for index in range(1, 9):
        place, length = step * (index + 0.5), width * 0.62
        ticks += "".join(svg.polygon_path(turned_on_tile([(place, 0.5), (place, length)], quarter),
                                          closed=False) for quarter in range(4))
    # Duller than the ivory of the turrets, so that a field of walls stays behind the guns.
    return (svg.rect(0, 0, TILE, TILE, INK) + svg.polygon(outer, mix(ivory.mid, ivory.shadow, 0.1))
            + lit_edges(outer, ivory.light, ivory.shadow, 0.55)
            + svg.path(ticks, "none", stroke=mix(ivory.shadow, INK, 0.5), stroke_width=0.9,
                       stroke_linecap="butt"))


def drawing_board(defs: UnitDefs, wood: Ramp, margin: float) -> str:
    """Id of the wooden block inside the rulers: four boards, each laid against the side of the
    next, with long grain lines."""
    low, high = margin, TILE - margin
    depth, end = 8.6, high - 8.6 - 0.6
    face_paint = defs.linear("wood", (low, low), (high, high), (
        (0, mix(wood.mid, wood.light, 0.35)), (0.6, wood.mid), (1, mix(wood.mid, wood.shadow, 0.25))))
    north_board = [(low, low), (end, low), (end, low + depth), (low, low + depth)]
    grain_lines = [
        [(low + 2, low + 2.7), (low + 7, low + 2.4), (low + 12, low + 3), (end - 2, low + 2.6)],
        [(low + 2, low + 4.5), (low + 6, low + 4.2), (low + 10, low + 5.2), (low + 14, low + 4.6),
         (end - 2, low + 4.5)],
        [(low + 2, low + 6.2), (low + 8, low + 6.7), (low + 13, low + 6.1), (end - 2, low + 6.4)]]
    boards = grain = ""
    for quarter in range(4):
        corners = turned_on_tile(north_board, quarter)
        boards += (svg.polygon(corners, face_paint)
                   + lit_edges(corners, wood.light, mix(wood.mid, wood.shadow, 0.75), 1.1))
        grain += "".join(svg.smooth_path(turned_on_tile(line, quarter), closed=False)
                         for line in grain_lines)
    return defs.shape("board", (
        svg.polygon(corner_square(low - 0.7, high + 0.7), mix(wood.shadow, INK, 0.7)) + boards
        + svg.path(grain, "none", stroke=wood.shadow, stroke_width=0.45, opacity=0.5)))


def end_of_proof_square(defs: UnitDefs, half_size: float, bevel_width: float) -> str:
    """Id of the filled square that ends a proof, as a slate block that stands above the board."""
    middle = PAD_CENTER[0]
    base = corner_square(middle - half_size, middle + half_size)
    top = inset_outline(base, bevel_width)
    # Clockwise from the north. Two bright and two dark slopes show that this is no hole.
    slopes = ("#8d9aa5", "#2a333b", "#161b20", "#66737e")
    facets = "".join(
        svg.polygon([base[side], base[(side + 1) % 4], top[(side + 1) % 4], top[side]], tone)
        for side, tone in enumerate(slopes))
    polish = defs.linear("polish", top[0], top[2], ((0, lighten(SLATE.light, 0.1)), (1, SLATE.mid)))
    return defs.shape("square", (
        painted_shadow(svg.polygon_path(base), 2.4, 0.4)
        + svg.polygon(base, INK, **ink_line(INK, 0.9)) + facets + svg.polygon(top, polish)))


def joint_clamps() -> str:
    """Half a steel clamp in the middle of each edge. It is open at the edge of the tile, where the
    half on the neighbor tile continues it."""
    middle, reach, half, bevel = PAD_CENTER[0], 5.8, 2.7, 0.7
    near, far, start = middle - half, middle + half, TILE - reach

    def plates(margin: float) -> str:
        width, length = 2 * (half + margin), reach + margin
        return boxes_path([(near - margin, 0, width, length), (0, near - margin, length, width),
                           (near - margin, start - margin, width, length),
                           (start - margin, near - margin, length, width)])

    lit = [(near, 0, bevel, reach), (0, near, reach, bevel), (near, start, bevel, reach),
           (near, start, 2 * half, bevel), (start, near, reach, bevel),
           (start, near, bevel, 2 * half)]
    shaded = [(far - bevel, 0, bevel, reach), (near, reach - bevel, 2 * half, bevel),
              (0, far - bevel, reach, bevel), (reach - bevel, near, bevel, 2 * half),
              (far - bevel, start, bevel, reach), (start, far - bevel, reach, bevel)]
    bolts = [(middle, 3.4), (3.4, middle), (middle, TILE - 3.4), (TILE - 3.4, middle)]
    return (svg.path(plates(0.7), INK) + svg.path(plates(0), STEEL.mid)
            + svg.path(boxes_path(shaded), STEEL.shadow) + svg.path(boxes_path(lit), STEEL.light)
            + hexagon_bolts(bolts, 1))


def terminal_condition() -> dict[str, Any]:
    """From above: a wooden drawing board between ivory rulers, with the dark square that ends a
    proof in the middle. Two walls side by side are held together by a steel clamp."""
    defs, color = UnitDefs("polymath", "sturdyWall"), palette.TOWER_COLORS["sturdyWall"]
    wood = Ramp("#6b4a30", color, "#e2c197")
    mount = (ruler_edge(3.2) + svg.use(drawing_board(defs, wood, 3.9))
             + svg.use(end_of_proof_square(defs, 6.1, 1.9)) + joint_clamps())
    return tower_record(defs, color, mount, None)


TOWERS = {
    "basic": sub_tractor,
    "ice": frozen_factor,
    "sniper": unbounded_vector,
    "cannon": stochastic_distribution,
    "lightning": chaining_illogic,
    "railgun": linear_projection,
    "sturdyWall": terminal_condition,
    "shotgunTank": scatter_plot,
}


def build() -> dict[str, Any] | None:
    return {"towers": {tower_id: draw() for tower_id, draw in TOWERS.items()}}
