"""What the three bases of Polymath have in common: the round pads of the sentries, the cyan gem in
its lit brass setting, and helpers for parts that are drawn around the middle of the picture."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..images import base_image
from ..outline import polar
from ..shading import SHADOW_DIRECTION, SHADOW_OPACITY, UnitDefs, ink_line
from ..svg import Point
from . import palette
from .sites_shared import INK, curved_bevel

BRASS, SLATE = palette.BRASS, palette.SLATE
# Bases are drawn around their middle, so that opposite sides mirror each other.
MIDDLE: Point = (0, 0)
PAD_PLACES = tuple((column, row) for row in (-36, 0, 36) for column in (-36, 0, 36)
                   if (column, row) != MIDDLE)
CORNER_PLACES = tuple(place for place in PAD_PLACES if 0 not in place)
PAD_RADIUS = 11.4
PLATE_RADIUS = 9.6
# How high the walls of every base stand over the ground.
FORT_HEIGHT = 6

GEM_CYAN = Ramp("#0f6f98", "#3fc4e6", "#c4f6ff")
LAMP_AMBER = Ramp("#a8521c", "#f3a63c", "#ffe3a1")
# The lamplight in the far corners of a hall or a shaft.
LAMP_DUSK = "#4a2412"


def centered_base(content: str, defs: UnitDefs) -> str:
    return base_image(svg.group(content, svg.translate(54, 54)), defs.markup)


def light_axis(reach: float) -> tuple[Point, Point]:
    """Ends of a gradient that runs from the north-west to the south-east across the middle."""
    return (-reach, -reach), (reach, reach)


def placed(identifier: str, places: Sequence[Point]) -> str:
    return "".join(svg.use(identifier, svg.translate(*place)) for place in places)


def dashed_ring(radius: float, width: float, count: int, dash: float, stroke: str,
                **paint: object) -> str:
    """A ring of `count` separate pieces, each `dash` long: joints, merlons, the ticks of a dial. The
    first piece lies across +X. This is far shorter than one path segment for each piece."""
    step = 2 * math.pi * radius / count
    return svg.circle(0, 0, radius, "none", stroke=stroke, stroke_width=width, stroke_linecap="butt",
                      stroke_dasharray=svg.numbers((dash, step - dash), 3),
                      stroke_dashoffset=dash / 2, **paint)


def raised_part(defs: UnitDefs, name: str, path_data: str, paint: str, height: float,
                shadow_opacity: float = SHADOW_OPACITY, ink_width: float = 1.1) -> str:
    """A part with a flat top, inked, and the shadow it throws from this height."""
    outline = defs.shape(name, svg.path(path_data, None))
    offset = svg.translate(SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height)
    return (svg.use(outline, offset, opacity=shadow_opacity)
            + svg.use(outline, None, fill=paint, **ink_line(INK, ink_width)))


def keep_shadow(defs: UnitDefs, path_data: str) -> str:
    """The shadow of the keep on the yard: dark at its foot, wide and faint farther out. It is drawn
    before the pads, which stand as high as the keep and stay clean."""
    outline = defs.shape("keep", svg.path(path_data, None))
    paint = {"fill": INK, "stroke": INK}
    return (svg.use(outline, "translate(2.6 3.5)", stroke_width=2.4, opacity=0.24, **paint)
            + svg.use(outline, "translate(.9 1.2)", stroke_width=1.2, opacity=0.45, **paint))


def sentry_pads(defs: UnitDefs, ring: Ramp, stone_count: int) -> str:
    """Eight round platforms: a ring of dressed stones around a sunken slate plate with faint degree
    ticks. The brass pivot in the middle shows only while no sentry stands there."""
    raised = curved_bevel(defs, "pad-edge", ring, MIDDLE, 11.2)
    sunken = curved_bevel(defs, "pad-well", Ramp(lighten(SLATE.light, 0.3), SLATE.light, SLATE.shadow),
                          MIDDLE, 8.7)
    plate = defs.linear("pad-plate", *light_axis(7), (
        (0, lighten(SLATE.light, 0.05)), (1, lighten(SLATE.light, 0.17))))
    pivot = (svg.circle(0, 0, 2.3, curved_bevel(defs, "pivot", BRASS, MIDDLE, 2.3),
                        stroke=SLATE.shadow, stroke_width=0.6)
             + svg.circle(0, 0, 1, SLATE.shadow))
    pad = defs.shape("pad", (
        svg.circle(1.8, 2.4, PAD_RADIUS + 0.6, INK, opacity=0.35)
        + svg.circle(0, 0, PAD_RADIUS, darken(ring.mid, 0.12), **ink_line(INK, 0.9))
        + dashed_ring(10.3, 1.4, stone_count, 0.45, ring.shadow)
        + svg.circle(0, 0, PAD_RADIUS - 0.35, "none", stroke=raised, stroke_width=0.7)
        + svg.circle(0, 0, PLATE_RADIUS, plate, stroke=INK, stroke_width=0.6)
        + svg.circle(0, 0, PLATE_RADIUS - 0.65, "none", stroke=sunken, stroke_width=0.8)
        + svg.circle(0, 0, 6.6, "none", stroke=SLATE.light, stroke_width=0.5)
        + dashed_ring(7.3, 1, 24, 0.4, SLATE.light) + pivot))
    return placed(pad, PAD_PLACES)


def lit_gem(radius: float) -> str:
    """An icosahedron with one face up: that face, its three neighbors, and six more that fall away to a
    hexagon. The corners of the top face lie at the golden ratio between middle and edge."""
    golden_ratio = (1 + math.sqrt(5)) / 2
    top = [polar(radius / golden_ratio, 120 * index - 90) for index in range(3)]
    rim = [polar(radius, 60 * index - 90) for index in range(6)]
    # A slope of 0 is level, 1 is the steepest.
    faces: list[tuple[float, list[Point]]] = []
    for index, corner in enumerate(top):
        faces.append((0.6, [corner, rim[2 * index + 1], top[(index + 1) % 3]]))
        faces += [(1.0, [corner, rim[2 * index], rim[2 * index + side]]) for side in (-1, 1)]
    level_tone = mix(GEM_CYAN.mid, GEM_CYAN.light, 0.55)
    markup = svg.polygon(rim, level_tone, **ink_line(INK, 0.7))
    for slope, corners in faces:
        middle_x, middle_y = (sum(corner[axis] for corner in corners) / 3 for axis in (0, 1))
        toward_light = -slope * (middle_x + middle_y) / math.hypot(middle_x, middle_y) / math.sqrt(2)
        far_tone = GEM_CYAN.light if toward_light > 0 else GEM_CYAN.shadow
        markup += svg.polygon(corners, mix(GEM_CYAN.mid, far_tone, abs(toward_light)))
    edges = svg.polygon_path(top) + "".join(
        svg.polygon_path([corner, rim[(2 * index + step) % 6]], closed=False)
        for index, corner in enumerate(top) for step in (-1, 0, 1))
    glint = [polar(radius * 0.86, 200), polar(radius * 0.93, 215), polar(radius * 0.8, 236)]
    return (markup + svg.path(edges, "none", stroke="#e6fcff", stroke_width=0.35, opacity=0.75)
            + svg.polygon(glint, "#fff"))


def gem_setting(defs: UnitDefs, gem_radius: float, ring_width: float) -> str:
    """The gem in its well: a brass ring with six claws, and lamplight that rises around the stone."""
    well_radius = gem_radius + 1.5
    outer_radius = well_radius + ring_width + 0.2
    glow = defs.radial("well", MIDDLE, well_radius, (
        (0.7, "#fff0c2"), (0.86, LAMP_AMBER.light), (1, LAMP_AMBER.mid)))
    edge = curved_bevel(defs, "ring-edge", Ramp(BRASS.shadow, BRASS.mid, lighten(BRASS.light, 0.4)),
                        MIDDLE, outer_radius)
    foot, tip = well_radius + 0.9, gem_radius - 1.2
    claw = defs.shape("claw", svg.polygon(
        [(foot, -1.1), (tip, -0.6), (tip, 0.6), (foot, 1.1)], BRASS.light, stroke=BRASS.shadow,
        stroke_width=0.5))
    return (svg.circle(0, 0, outer_radius, BRASS.mid, **ink_line(INK, 0.9))
            + svg.circle(0, 0, outer_radius - 0.45, "none", stroke=edge, stroke_width=0.9)
            + svg.circle(0, 0, well_radius, glow, stroke=darken(BRASS.shadow, 0.35), stroke_width=0.7)
            + lit_gem(gem_radius)
            + "".join(svg.use(claw, svg.rotate(60 * index)) for index in range(6)))
