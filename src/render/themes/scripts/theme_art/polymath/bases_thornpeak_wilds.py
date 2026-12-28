"""Thornpeak Wilds: a stepped slate fort whose keep is a difference engine."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, lighten, mix
from ..outline import inset_outline, polar, regular_polygon
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .bases_shared import (FORT_HEIGHT, LAMP_DUSK, MIDDLE, centered_base, dashed_ring,
                           gem_setting, keep_shadow, light_axis, raised_part, sentry_pads)
from .sites_shared import INK, curved_bevel
from .towers_shared import turned_edges

BRASS, IVORY, STEEL = palette.BRASS, palette.IVORY, palette.STEEL
# The dark floor of the terraces keeps the pads and the machine apart from the ground.
FLOOR = Ramp("#2c3444", "#3c465c", "#7f8ca6")
COPING = Ramp("#94907f", "#cdc9ba", "#f0ecdc")
READING_RED = "#c8553d"

KEEP_HALF = 23.6
TOOTH_HEIGHT = 1.7
MAIN_WHEEL_RADIUS, SIDE_WHEEL_RADIUS = 10.6, 8.9
# The teeth reach into each other, but not down to the ground of the gaps.
WHEEL_DISTANCE = MAIN_WHEEL_RADIUS + SIDE_WHEEL_RADIUS - TOOTH_HEIGHT + 0.2
DIAGONALS = (45, 135, 225, 315)


def cut_square(half_size: float, cut: float) -> list[Point]:
    near = half_size - cut
    return [(-near, -half_size), (near, -half_size), (half_size, -near), (half_size, near),
            (near, half_size), (-near, half_size), (-half_size, near), (-half_size, -near)]


def notched_wall() -> list[Point]:
    """The outline of the fort: a square with cut corners, and a notch on both sides of every edge pad."""
    side = ((-41, -48.8), (-24, -48.8), (-21.5, -44), (-14.5, -44), (-12, -48.8),
            (12, -48.8), (14.5, -44), (21.5, -44), (24, -48.8), (41, -48.8))
    outline: list[Point] = []
    for quarter in range(4):
        for point_x, point_y in side:
            for _ in range(quarter):
                point_x, point_y = -point_y, point_x
            outline.append((point_x, point_y))
    return outline


def terraced_fort(defs: UnitDefs) -> str:
    """The fort from above: a pale wall with notches between the sentries and a brass rail along its
    inner edge, and a dark floor that rises in two octagonal terraces around the machine. A stair climbs
    them from every corner."""
    wall = notched_wall()
    stone = defs.linear("wall", *light_axis(40), ((0, COPING.light), (1, COPING.mid)))
    corners = regular_polygon(MIDDLE, 34 / math.cos(math.pi / 8), 8, 22.5)
    terrace = defs.shape("terrace", (
        svg.polygon(corners, None, stroke=FLOOR.shadow, stroke_width=1)
        + turned_edges(corners, FLOOR.light, FLOOR.mid, FLOOR.shadow, 1)))
    terraces = "".join(svg.use(terrace, svg.scale(size), fill=mix(FLOOR.mid, FLOOR.light, share))
                       for size, share in ((1, 0), (0.86, 0.14)))
    descent = defs.linear("descent", (26, 0), (40, 0), ((0, COPING.light), (1, FLOOR.mid)))
    stair = defs.shape("stair", (
        svg.rect(24.5, -3, 15, 6, descent, **ink_line(INK, 0.7))
        + svg.path("M26.6 0H40", "none", stroke=FLOOR.shadow, stroke_width=6, stroke_linecap="butt",
                   stroke_dasharray="1 1.4")))
    inner_edge = inset_outline(wall, 3.6)
    return (raised_part(defs, "footing", svg.polygon_path(wall), stone, FORT_HEIGHT)
            + turned_edges(wall, lighten(COPING.light, 0.5), COPING.light, COPING.shadow, 0.9)
            + svg.polygon(inner_edge, FLOOR.shadow, stroke=INK, stroke_width=2)
            + svg.polygon(inner_edge, "none", stroke=BRASS.light, stroke_width=0.9)
            + terraces + "".join(svg.use(stair, svg.rotate(degrees)) for degrees in DIAGONALS))


def toothed_wheel(defs: UnitDefs, name: str, radius: float, tooth_count: int, turn: float) -> str:
    """A brass wheel, turned by `turn` from the place where one tooth points to +X. Only the teeth turn,
    the light on the rim stays in the north-west."""
    outline = [polar(radius - depth, 360 / tooth_count * (index + share)) for index in range(tooth_count)
               for share, depth in ((-0.33, TOOTH_HEIGHT), (-0.16, 0), (0.16, 0), (0.33, TOOTH_HEIGHT))]
    teeth = defs.shape(name + "-teeth", svg.polygon(
        outline, mix(BRASS.mid, BRASS.light, 0.3), 1, **ink_line(INK, 0.6)))
    edge = curved_bevel(defs, name + "-edge", Ramp(BRASS.shadow, BRASS.mid, lighten(BRASS.light, 0.3)),
                        MIDDLE, radius)
    return (svg.use(teeth, svg.rotate(turn))
            + svg.circle(0, 0, radius - 2.2, "none", stroke=edge, stroke_width=0.9))


def number_dial(defs: UnitDefs) -> str:
    """The id of the ivory face of a number wheel: eight broad divisions, and a red one for the reading."""
    reading = [polar(2.6, 0), polar(6, -20), polar(6.2, 0), polar(6, 20)]
    return defs.shape("number-dial", (
        svg.circle(0, 0, 6.2, IVORY.light, stroke=INK, stroke_width=0.6)
        + dashed_ring(4.9, 1.9, 8, 1.1, INK)
        + svg.polygon(reading, READING_RED, stroke=INK, stroke_width=0.4)))


def difference_engine(defs: UnitDefs) -> str:
    """The roof of the keep: a steel frame over a lit shaft. The main wheel drives four number wheels and
    hangs on two beams that end in bolted plates."""
    frame, shaft = cut_square(KEEP_HALF, 8.6), cut_square(KEEP_HALF - 2.9, 7.4)
    steel = defs.linear("frame", *light_axis(17), ((0, STEEL.light), (1, STEEL.mid)))
    glow = defs.radial("shaft", MIDDLE, 27, (
        (0.35, "#b0602a"), (0.65, "#8a431d"), (1, LAMP_DUSK)))
    beam = defs.shape("beam", (
        svg.rect(9, -1.6, 13, 3.2, STEEL.mid, **ink_line(INK, 0.6))
        + svg.rect(18.8, -3.6, 4, 7.2, STEEL.light, 0.6, **ink_line(INK, 0.6))
        + svg.circle(20.8, -2.1, 0.8, STEEL.shadow) + svg.circle(20.8, 2.1, 0.8, STEEL.shadow)))
    beams = "".join(svg.use(beam, svg.rotate(90 * index)) for index in range(4))
    dial = number_dial(defs)
    axle = defs.shape("axle", (
        svg.circle(0, 0, 2.3, BRASS.shadow, stroke=INK, stroke_width=0.5)
        + svg.circle(0, 0, 1.4, STEEL.mid) + svg.circle(-0.35, -0.35, 0.6, STEEL.light)))
    wheels = ""
    # A tooth of the main wheel points at the first and the third number wheel, a gap at the others.
    for degrees, half_tooth, reading in zip(DIAGONALS, (15, 0, 15, 0), (55, 160, 250, 285)):
        wheels += svg.group(
            svg.circle(1.6, 2.2, SIDE_WHEEL_RADIUS - 0.4, INK, opacity=0.4)
            + toothed_wheel(defs, "side-wheel", SIDE_WHEEL_RADIUS, 12, degrees + 180 + half_tooth)
            + svg.use(dial, svg.rotate(reading)) + svg.use(axle),
            svg.translate(*polar(WHEEL_DISTANCE, degrees)))
    return (svg.polygon(frame, steel, **ink_line(INK, 1.1))
            + turned_edges(frame, lighten(STEEL.light, 0.4), STEEL.light, STEEL.shadow, 0.8)
            + svg.polygon(shaft, glow, stroke=INK, stroke_width=0.8) + beams + wheels
            + svg.circle(1.6, 2.2, MAIN_WHEEL_RADIUS - 0.4, INK, opacity=0.45)
            + toothed_wheel(defs, "main-wheel", MAIN_WHEEL_RADIUS, 18, 5))


def difference_engine_fort() -> str:
    """From above: a pale fort with a notched wall on dark terraces. Its keep is a machine of five
    meshing wheels over a lit shaft, the largest with the gem. The brass wheels have to survive."""
    defs = UnitDefs("polymath", "base2")
    keep = svg.polygon_path(cut_square(KEEP_HALF, 8.6))
    # The large straight parts need one decimal, only the gem is cut finer.
    large_parts = svg.rounded_markup(
        terraced_fort(defs) + keep_shadow(defs, keep)
        + sentry_pads(defs, COPING, 24) + difference_engine(defs), 1)
    return centered_base(large_parts + gem_setting(defs, 5.2, 0.7), defs)
