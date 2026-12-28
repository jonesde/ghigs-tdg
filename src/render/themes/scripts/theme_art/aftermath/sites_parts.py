"""The concrete slab, materials and parts that several sites of this world share. None of them ever
rotates, so everything is lit from the north-west."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import darken, mix
from ..shading import (SHADOW_DIRECTION, SHADOW_OPACITY, UnitDefs, ink_line, lit_edges,
                       painted_shadow)
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
STEEL = palette.STEEL
CONCRETE = palette.CONCRETE
BONE = palette.BONE
RUST = palette.RUST


def slab(defs: UnitDefs, corners: Sequence[Point], cracks: str, bars: str = "",
         height: float = 1.9) -> str:
    """The ground of every site: pale cracked concrete, with bent reinforcing bars where a piece has
    broken off."""
    outline = svg.polygon_path(corners)
    surface = defs.linear("slab", (2, 2), (33, 33), (
        (0, CONCRETE.light), (0.55, CONCRETE.mid), (1, mix(CONCRETE.mid, CONCRETE.shadow, 0.5))))
    rods = (svg.path(bars, "none", stroke=INK, stroke_width=1.7)
            + svg.path(bars, "none", stroke=RUST.light, stroke_width=0.7)) if bars else ""
    return (painted_shadow(outline, height) + rods + svg.path(outline, surface, **ink_line(INK, 0.8))
            + lit_edges(corners, BONE.light, CONCRETE.shadow, 0.65)
            + svg.path(cracks, "none", stroke=darken(CONCRETE.shadow, 0.35), stroke_width=0.45))


def standing(outline: str, fill: str, height: float, ink_width: float = 0.8,
             opacity: float = SHADOW_OPACITY) -> str:
    """A part with its ink line and the shadow it casts from this height."""
    return painted_shadow(outline, height, opacity) + svg.path(outline, fill, **ink_line(INK, ink_width))


def turned_shadow(outline: str, place: Point, turn: str, height: float) -> str:
    """The shadow of a part that is drawn around the origin, then turned and moved to its place. It
    falls to the south-east whatever the turn is."""
    shifted = svg.translate(place[0] + SHADOW_DIRECTION[0] * height,
                            place[1] + SHADOW_DIRECTION[1] * height)
    return svg.path(outline, "#000", opacity=0.4, stroke="#000", stroke_width=1.2,
                    transform=shifted + turn)
