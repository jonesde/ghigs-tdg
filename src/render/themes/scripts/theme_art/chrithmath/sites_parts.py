"""What the buildings, caches and hatches of this world share: the flagstone apron, outlines, slopes in the
light, and parts that lie on something. Nothing here rotates, so all light comes from the north-west."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, lighten, mix
from ..outline import inset_outline, polar, seeded_random
from ..shading import SHADOW_DIRECTION, UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK
CENTER = (18.0, 18.0)


# Outlines

def cut_rectangle(left: float, top: float, width: float, height: float, cut: float) -> list[Point]:
    """A rectangle whose corners are cut off at 45 degrees."""
    right, bottom = left + width, top + height
    return [(left + cut, top), (right - cut, top), (right, top + cut), (right, bottom - cut),
            (right - cut, bottom), (left + cut, bottom), (left, bottom - cut), (left, top + cut)]


def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def fluff(center: Point, radius: float, tuft_count: int) -> str:
    """A ring of soft bulges."""
    corners = [polar(radius, 360 * index / tuft_count, center) for index in range(tuft_count)]
    size = svg.number(radius * math.pi / tuft_count * 1.1)
    return f"M{svg.numbers(corners[-1])}" + "".join(
        f"A{size} {size} 0 0 1 {svg.numbers(corner)}" for corner in corners) + "Z"


# Stone

def flagstone_apron(defs: UnitDefs, unit: str, corners: Sequence[Point], height: float = 0,
                    corner_joints: bool = False) -> str:
    """The swept stone edge under every site. `corners` is its outline, one unit inside the box. An apron
    that leaves room in the box throws a shadow of its `height` on the ground. A round apron has one stone
    for each side, so its joints stand at the corners."""
    stone = palette.FLAGSTONE
    ground_shadow = painted_shadow(svg.polygon_path(corners), height, 0.3) if height else ""
    paint = defs.linear("apron", (4, 4), (32, 32), ((0, lighten(stone.light, 0.3)), (0.5, stone.light),
                                                    (1, stone.mid)))
    slab = (svg.polygon(corners, paint, **ink_line(INK, 0.9))
            + lit_edges(corners, lighten(stone.light, 0.7), stone.shadow, 0.8))
    random_source = seeded_random(WORLD, unit, "apron")
    outer, inner = inset_outline(corners, 0.8), inset_outline(corners, 5)
    joints = ""
    for index in range(len(corners)):
        following = (index + 1) % len(corners)
        joint_count = round(math.dist(corners[index], corners[following]) / 6)
        shares = [0.0] if corner_joints else [(joint + random_source.uniform(-0.2, 0.2)) / joint_count
                                              for joint in range(1, joint_count)]
        for share in shares:
            joints += "M" + "L".join(svg.numbers(between(border[index], border[following], share), 1)
                                     for border in (outer, inner))
    return ground_shadow + slab + svg.path(joints, None, stroke=stone.shadow, stroke_width=0.6)


# Light

def slope_tone(ramp: Ramp, downhill_degrees: float, strength: float = 1.0) -> str:
    """The color of a roof slope that falls in this direction."""
    unit_x, unit_y = polar(1, downhill_degrees)
    lit = -(unit_x * SHADOW_DIRECTION[0] + unit_y * SHADOW_DIRECTION[1]) * strength
    return mix(ramp.mid, ramp.light if lit > 0 else ramp.shadow, abs(lit))


# Parts that lie on something

def laid_tool(outline: str, center: Point, degrees: float, paint: str) -> str:
    """A turned part that lies on a roof: its shadow, the ink around it, and its own drawing. The
    shadow is turned back, so it still falls to the south-east."""
    return laid_part(outline, center, degrees, paint, 1.9, 1.8)


def laid_part(outline: str, center: Point, degrees: float, paint: str, height: float,
              ink_width: float) -> str:
    """`laid_tool` for a part of any height. `ink_width` is the whole stroke, half of which shows."""
    shadow = svg.use(outline, svg.translate(*polar(height, 53 - degrees)), stroke="#000", opacity=0.4)
    ink = svg.use(outline, stroke=INK, stroke_width=ink_width)
    return svg.group(shadow + ink + paint, svg.translate(*center) + svg.rotate(degrees))


def round_shadow(center: Point, radius: float, height: float, opacity: float) -> str:
    """`painted_shadow` of a round part."""
    center_x, center_y = (place + part * height for place, part in zip(center, SHADOW_DIRECTION))
    return svg.circle(center_x, center_y, radius, "#000", opacity=opacity)


def layered_line(shape: str, layers: Sequence[tuple[str, float]], transform: str | None = None) -> str:
    """A rope, a loop of metal or a ribbon: one line, painted with each color and width from below."""
    lines = "".join(svg.use(shape, stroke=paint, stroke_width=line_width) for paint, line_width in layers)
    return svg.group(lines, transform, fill="none")
