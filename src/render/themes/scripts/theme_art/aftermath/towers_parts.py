"""Plates, metal, bolts and muzzle flashes that several towers of this world share."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, mix
from ..outline import inset_outline, polar, symmetric_outline
from ..shading import UnitDefs, edged_ellipse, edged_outline, edged_rect, ink_line, lit_edges
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
STEEL = palette.STEEL
RUBBER = Ramp(mix(STEEL.shadow, INK, 0.7), palette.MOUNT_PLATE, mix(STEEL.shadow, STEEL.mid, 0.6))
BRASS = Ramp(mix(palette.COPPER.shadow, palette.HAZARD, 0.15),
             mix(palette.COPPER.mid, palette.HAZARD, 0.6), mix(palette.HAZARD, palette.BONE.light, 0.55))
# Old barn paint, on everything in this set that is red.
FADED_RED = Ramp("#6e2a20", "#a8402f", "#d4705a")
# A muzzle flash is much lighter than any metal, so it never looks like a part of the gun.
FLASH = Ramp("#c9820a", "#ffd83a", "#fffbd8")
# The lugs of upright tires are dusty, the gaps between them black.
TREAD = Ramp(mix(STEEL.shadow, INK, 0.7), "#6e665c", "#b0a598")
MOUNT_CENTER: Point = (18, 18)


def arc_path(center: Point, radius_x: float, radius_y: float, start_degrees: float,
             end_degrees: float) -> str:
    """Part of an ellipse, clockwise on screen from the first angle to the second."""
    (start_x, start_y), (end_x, end_y) = polar(1, start_degrees), polar(1, end_degrees)
    start = (center[0] + radius_x * start_x, center[1] + radius_y * start_y)
    end = (center[0] + radius_x * end_x, center[1] + radius_y * end_y)
    large = 1 if end_degrees - start_degrees > 180 else 0
    return f"M{svg.numbers(start)}A{svg.numbers((radius_x, radius_y))} 0 {large} 1 {svg.numbers(end)}"


def pad_plate(defs: UnitDefs, north_west: Point, south_east: Point) -> str:
    return defs.linear("pad", north_west, south_east, (
        (0, RUBBER.light), (0.45, palette.MOUNT_PLATE), (1, darken(palette.MOUNT_PLATE, 0.3))))


def steel_pad(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """The plate every mount of this world shows: dark steel with a worn bone edge, lit from the
    north-west. Cut or round the corners, because terrain corners at the path are cut as well."""
    columns, rows = [corner[0] for corner in corners], [corner[1] for corner in corners]
    plate = pad_plate(defs, (min(columns), min(rows)), (max(columns), max(rows)))
    inner = inset_outline(corners, palette.MOUNT_EDGE_WIDTH)
    return (edged_outline(corners, plate, INK, palette.MOUNT_EDGE, 0.7, palette.MOUNT_EDGE_WIDTH)
            + lit_edges(inner, STEEL.mid, RUBBER.shadow, 0.5))


def round_pad(defs: UnitDefs, center: Point, radius: float) -> str:
    """The same plate as a disc. The flakes are spots where the bone paint is gone."""
    inner, ring = radius - palette.MOUNT_EDGE_WIDTH, radius - palette.MOUNT_EDGE_WIDTH / 2
    plate = pad_plate(defs, polar(radius, 225, center), polar(radius, 45, center))
    flakes = "".join(arc_path(center, ring, ring, start, start + length)
                     for start, length in ((14, 8), (72, 4), (131, 12), (204, 5), (266, 9)))
    shaded, lit = (arc_path(center, inner, inner, start, start + 170) for start in (140, 320))
    return (edged_ellipse(center, radius, radius, plate, INK, palette.MOUNT_EDGE, 0.7,
                          palette.MOUNT_EDGE_WIDTH)
            + svg.path(flakes, "none", stroke=palette.BONE.shadow, stroke_width=0.7)
            + svg.path(shaded, "none", stroke=INK, stroke_width=0.5)
            + svg.path(lit, "none", stroke=STEEL.mid, stroke_width=0.5))


def rivets(centers: Sequence[Point], radius: float, paint: Ramp) -> str:
    """Round heads for parts that rotate: a dark foot and a light top."""
    feet = "".join(svg.circle(*center, radius, None) for center in centers)
    tops = "".join(svg.circle(*center, radius * 0.5, None) for center in centers)
    return svg.group(feet, None, fill=paint.shadow) + svg.group(tops, None, fill=paint.light)


def muzzle_flash(upper_side: Sequence[Point], root_x: float, ramp: Ramp = FLASH) -> str:
    """A burst that shoots out of a muzzle at `root_x`, with a dark edge around three layers of light, so
    it stands out from bright metal and from a bright ground. `upper_side` is the outline from the tip to
    the muzzle, like that of `symmetric_outline`."""
    layers = ""
    for share, fill, paint in ((1, ramp.shadow, ink_line(INK, 0.8)), (0.84, ramp.mid, {}),
                               (0.56, ramp.light, {})):
        shrunk = [(root_x + (point_x - root_x) * share, point_y * share)
                  for point_x, point_y in upper_side]
        layers += svg.polygon(symmetric_outline(shrunk), fill, 1, **paint)
    return layers


def shiny_barrel(defs: UnitDefs, name: str, ramp: Ramp, half_width: float, glint: str,
                 center_y: float = 0) -> str:
    """Bare metal across a round bar that lies along X: a narrow bright line on the ridge, a dark band
    beside it and a little light from the ground at both rims. The same on both sides of the ridge."""
    rim = mix(ramp.shadow, ramp.mid, 0.45)
    return defs.linear(name, (0, center_y), (0, center_y + half_width), (
        (0.06, glint), (0.14, ramp.light), (0.36, ramp.mid), (0.72, ramp.shadow), (1, rim)),
        spread="reflect")


def raised_plate(corners: Sequence[Point], fill: str, edge: str, rounding: float = 0.6,
                 ink_width: float = 0.9, edge_width: float = 0.55, contact: float = 0.8) -> str:
    """A part that rotates and lies on top of another one: a soft dark contact line all around, ink,
    a light edge and the fill. `contact` is how far the dark line reaches past the ink.

    One small polygon is drawn several times with strokes of falling width. That rounds the corners
    and takes a third of the bytes of rounded outlines."""
    core = svg.polygon_path(inset_outline(corners, rounding))

    def grown(paint: str, distance: float, **more: object) -> str:
        return svg.path(core, paint, stroke=paint, stroke_width=2 * (rounding + distance), **more)

    inside = (grown(fill, -edge_width) if rounding > edge_width
              else svg.polygon(inset_outline(corners, edge_width), fill))
    halo = grown(INK, ink_width + contact, opacity=0.35) if contact else ""
    return halo + grown(INK, ink_width) + grown(edge, 0) + inside


def raised_bar(left: float, right: float, half_width: float, fill: str, edge: str, rounding: float = 0.5,
               ink_width: float = 0.9, edge_width: float = 0.5, contact: float = 0) -> str:
    """`raised_plate` for a straight piece across the X axis: a barrel, a flange, a strap."""
    size = (right - left, 2 * half_width)
    halo = svg.rect(left, -half_width, *size, "none", rounding, stroke=INK,
                    stroke_width=2 * (ink_width + contact), opacity=0.35) if contact else ""
    return halo + edged_rect((left, -half_width), size, fill, INK, edge, rounding, ink_width, edge_width)


def layered_line(path_data: str, *layers: tuple[str, float]) -> str:
    """The same line several times, each time in the next color and width: ink, metal and a glint for a
    cable, or round heads when every step of the path has no length (`h0`)."""
    return "".join(svg.path(path_data, "none", stroke=paint, stroke_width=width)
                   for paint, width in layers)
