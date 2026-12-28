"""The spawn hatch of Polymath: an iris of six blades at the origin of two axis lines, set flush in
the path. The blades, the arrowheads and the enamel ring tell its three states apart without color."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, lighten, mix
from ..images import tile_image
from ..outline import polar, regular_polygon
from ..shading import UnitDefs, ink_line, painted_shadow
from ..svg import Point
from . import palette
from .sites_shared import INK, circle_path, curved_bevel, facing_tone, spoke

IVORY, SLATE, STEEL = palette.IVORY, palette.SLATE, palette.STEEL
SHUT_COLOR, MOVING_COLOR, OPEN_COLOR = "#e85a6a", "#ffb52e", "#6abf6a"
BLADE = Ramp("#65747f", "#9fadb6", "#d6dee3")
# The black at the bottom of the shaft.
DEPTH = "#0a0c0e"

CENTER: Point = (18, 18)
COLLAR_RADIUS, ENAMEL_RADIUS, BLADE_REACH = 12.4, 10.3, 9.2
# The edge of a blade is an arc of this radius.
EDGE_RADIUS = 11
FIRST_BLADE_DEGREES = 12


def axis_lines() -> str:
    """Two ivory rules that cross under the hatch."""
    rules = "M18 2.6V33.4M2.6 18H33.4"
    return (svg.path(rules, "none", stroke=INK, stroke_width=3.2)
            + svg.path(rules, "none", stroke=IVORY.shadow, stroke_width=1.7)
            + svg.path(rules, "none", stroke=IVORY.light, stroke_width=0.6,
                       transform="translate(-.3 -.3)"))


def collar(defs: UnitDefs) -> str:
    """The ring of dark paving stones in the path, the steel rim of the hatch on it, and the dark hole
    that the blades cover."""
    steel = curved_bevel(defs, "collar", STEEL, CENTER, COLLAR_RADIUS)
    paving = curved_bevel(defs, "paving", SLATE, CENTER, 14)
    joints = "".join(spoke(CENTER, 22.5 + 45 * index, 12, 14.6) for index in range(8))
    return (svg.circle(*CENTER, 14.6, paving, **ink_line(INK, 0.7))
            + svg.path(joints, "none", stroke=INK, stroke_width=0.7)
            + painted_shadow(circle_path(CENTER, COLLAR_RADIUS + 0.4), 1.4, 0.5)
            + svg.circle(*CENTER, COLLAR_RADIUS, steel, **ink_line(INK, 0.9))
            + svg.circle(*CENTER, 10, INK))


def enamel_ring(defs: UnitDefs, color: str, dashes: str | None = None) -> str:
    """The colored inlay of the collar. It covers the outer ends of the blades. `dashes` breaks it
    into arcs."""
    enamel_ramp = Ramp(mix(color, INK, 0.45), color, lighten(color, 0.35))
    enamel = curved_bevel(defs, "enamel", enamel_ramp, CENTER, ENAMEL_RADIUS)
    return (svg.circle(*CENTER, ENAMEL_RADIUS, "none", stroke=INK, stroke_width=2.9)
            + svg.circle(*CENTER, ENAMEL_RADIUS, "none", stroke=enamel, stroke_width=1.9,
                         stroke_dasharray=dashes, stroke_linecap="butt" if dashes else None))


def blade_end(start: Point, end: Point) -> Point:
    """Where the edge of a blade, an arc through two corners of the hole, reaches the collar. The arc
    is bent around the middle of the hatch."""
    length = math.dist(start, end)
    along_x, along_y = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    rise = math.sqrt(EDGE_RADIUS ** 2 - (length / 2) ** 2)
    pivot_x = (start[0] + end[0]) / 2 - along_y * rise - CENTER[0]
    pivot_y = (start[1] + end[1]) / 2 + along_x * rise - CENTER[1]
    distance = math.hypot(pivot_x, pivot_y)
    # The two circles cross on both sides of the line between their middles.
    near = (distance ** 2 + BLADE_REACH ** 2 - EDGE_RADIUS ** 2) / (2 * distance)
    aside = math.sqrt(BLADE_REACH ** 2 - near ** 2)
    crossings = [(CENTER[0] + (near * pivot_x + side * pivot_y) / distance,
                  CENTER[1] + (near * pivot_y - side * pivot_x) / distance)
                 for side in (aside, -aside)]
    return max(crossings,
               key=lambda point: (point[0] - start[0]) * along_x + (point[1] - start[1]) * along_y)


def iris_blades(opening: float) -> str:
    """Six blades around a rounded hole of this radius. Each overlaps the next, so its edge runs on
    from the corner of the hole to the collar."""
    corners = regular_polygon(CENTER, max(opening, 0.05), 6, FIRST_BLADE_DEGREES)
    ends = [blade_end(corner, corners[(index + 1) % 6]) for index, corner in enumerate(corners)]
    edge_arc, collar_arc = (f"A{radius} {radius} 0 0" for radius in (EDGE_RADIUS, BLADE_REACH))
    blades = edges = ""
    for index in range(6):
        corner, end, previous_end = (
            svg.numbers(place) for place in (corners[index], ends[index], ends[index - 1]))
        edge = f"M{corner}{edge_arc} 1 {end}"
        edges += edge
        blades += svg.path(f"{edge}{collar_arc} 0 {previous_end}{edge_arc} 0 {corner}Z",
                           facing_tone(BLADE, FIRST_BLADE_DEGREES + 60 * (index + 1)))
    hole = f"M{svg.numbers(corners[-1])}" + "".join(
        f"{edge_arc} 1 {svg.numbers(corner)}" for corner in corners)
    return (blades
            + svg.path(edges, "none", stroke=lighten(BLADE.light, 0.4), stroke_width=0.5, opacity=0.6,
                       transform="translate(.35 .45)")
            + svg.path(edges, "none", stroke=INK, stroke_width=0.8)
            + (svg.path(hole, DEPTH, stroke=INK, stroke_width=2.4)
               + svg.path(hole, DEPTH, stroke=MOVING_COLOR, stroke_width=0.9) if opening else ""))


def raised_marks(color: str, tip_radius: float, base_radius: float, corner_degrees: float,
                 back_radius: float | None = None) -> str:
    """Four marks on the axis lines, each with a ridge between a lit and a dark slope: arrowheads from
    their base to their tip, or diamonds when `back_radius` gives a second tip."""
    lit_slopes = dark_slopes = ""
    for degrees in (0, 90, 180, 270):
        tip, middle = (polar(radius, degrees, CENTER)
                       for radius in (tip_radius, back_radius or base_radius))
        # Which side of a mark faces the north-west depends on its axis.
        half_width = corner_degrees if degrees in (90, 180) else -corner_degrees
        lit_corner, dark_corner = (polar(base_radius + 0.1, degrees + turn, CENTER)
                                   for turn in (half_width, -half_width))
        lit_slopes += svg.polygon_path([tip, lit_corner, middle])
        dark_slopes += svg.polygon_path([tip, dark_corner, middle])
    return (svg.path(lit_slopes + dark_slopes, INK, stroke=INK, stroke_width=1.6)
            + svg.path(lit_slopes, lighten(color, 0.4))
            + svg.path(dark_slopes, mix(color, INK, 0.12)))


def shaft(defs: UnitDefs) -> str:
    """The open hole. Its wall goes down in three steps, and the green of the ring shines on the edge
    that faces the light."""
    wall = defs.linear("wall", (10, 10), (25, 25), (
        (0.35, SLATE.shadow), (1, mix(OPEN_COLOR, SLATE.light, 0.45))))
    bottom = defs.radial("bottom", (17.5, 17.4), 5.6, ((0.5, "#000"), (1, DEPTH)))
    joints = "".join(spoke(CENTER, degrees, 7.4, 9.4) for degrees in (-20, 10, 45, 80, 110))
    return (svg.circle(*CENTER, 9.6, wall)
            + svg.path(joints, "none", stroke=SLATE.shadow, stroke_width=0.6)
            + svg.circle(17.8, 17.7, 7.6, SLATE.mid, stroke=INK, stroke_width=0.5)
            + svg.circle(17.5, 17.4, 5.7, bottom, stroke=INK, stroke_width=0.5))


def closed_spawn() -> str:
    """The blades are shut, and four arrowheads point inward."""
    defs = UnitDefs("polymath", "spawn-closed")
    return tile_image(axis_lines() + collar(defs) + iris_blades(0) + enamel_ring(defs, SHUT_COLOR)
                      + raised_marks(SHUT_COLOR, 13, 17.2, 13), defs.markup)


def half_open_spawn() -> str:
    """The blades have drawn back halfway, the enamel ring is broken into arcs, and the marks are
    diamonds that point nowhere."""
    defs = UnitDefs("polymath", "spawn-transition")
    # Six arcs with gaps of half their length. Together they are the circumference of the ring.
    ring = enamel_ring(defs, MOVING_COLOR, "7.2 3.59")
    return tile_image(axis_lines() + collar(defs) + iris_blades(5.4) + ring
                      + raised_marks(MOVING_COLOR, 17.2, 15.1, 7.5, back_radius=13), defs.markup)


def open_spawn() -> str:
    """The blades are gone, and four arrowheads point outward."""
    defs = UnitDefs("polymath", "spawn-open")
    return tile_image(axis_lines() + collar(defs) + shaft(defs) + enamel_ring(defs, OPEN_COLOR)
                      + raised_marks(OPEN_COLOR, 17.2, 13.2, 15), defs.markup)


SPAWNS = {
    "closed": closed_spawn,
    "transition": half_open_spawn,
    "open": open_spawn,
}
