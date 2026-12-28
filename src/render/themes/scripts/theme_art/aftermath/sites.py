"""Buildings, caches, the supply drop and the spawn hatch. Buildings and caches stand on a cracked
concrete slab, never on the dark pad of the towers."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import darken, mix
from ..images import tile_image
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
STEEL = palette.STEEL
CONCRETE = palette.CONCRETE


def broken_slab(defs: UnitDefs) -> str:
    """The ground of every site: pale concrete whose south-east corner has broken off, with two
    bent reinforcing bars in the break."""
    corners = [(3, 1.7), (12, 1.7), (13, 2.3), (31.8, 1.7), (33.1, 3), (33.1, 21.4), (32.5, 22.6),
               (33.1, 24.6), (30.6, 26), (31, 28), (28.4, 28.3), (28.2, 30.8), (25.8, 31), (25.2, 33.1),
               (3, 33.1), (1.7, 31.8), (1.7, 3)]
    outline = svg.polygon_path(corners)
    surface = defs.linear("slab", (2, 2), (33, 33), (
        (0, CONCRETE.light), (0.55, CONCRETE.mid), (1, mix(CONCRETE.mid, CONCRETE.shadow, 0.5))))
    bars = "M28 27.4 32.8 28.4 33.4 30M27 29.4 30 33.4"
    cracks = "M1.8 12.4 4.4 13.2 5 16M22.6 1.8 22 4M20.8 29 21.2 33"
    return (painted_shadow(outline, 1.9) + svg.path(bars, "none", stroke=INK, stroke_width=1.7)
            + svg.path(bars, "none", stroke=palette.RUST.light, stroke_width=0.7)
            + svg.path(outline, surface, **ink_line(INK, 0.8))
            + lit_edges(corners, palette.BONE.light, CONCRETE.shadow, 0.65)
            + svg.path(cracks, "none", stroke=darken(CONCRETE.shadow, 0.35), stroke_width=0.45))


def iron_roof(defs: UnitDefs) -> str:
    """Two rusty sheets of corrugated iron over the slab. They are the dark ground on which the sign
    of a building stands out."""
    crest = mix(palette.RUST.mid, palette.RUST.light, 0.12)
    valley = mix(palette.RUST.shadow, INK, 0.15)
    ribs = defs.linear("ribs", (5, 0), (7.7, 0), (
        (0, valley), (0.35, crest), (0.55, palette.RUST.mid), (1, valley)), spread="repeat")
    shade = defs.linear("shade", (5, 5), (30, 30), (
        (0, palette.RUST.light, 0.25), (0.4, INK, 0), (1, INK, 0.45)))
    sheets = ("M5 6 17.8 5.4V29.4L11 29.6 10.4 28.9 5.2 29.3Z",
              "M16.4 4.8 29.9 5.2 29.7 22.6 28.2 24 28 26.4 25.6 27.2 25 28.8 16.6 28.6Z")
    return "".join(
        painted_shadow(sheet, 1.2) + svg.path(sheet, ribs, **ink_line(INK, 0.6)) + svg.path(sheet, shade)
        for sheet in sheets)


def armory() -> str:
    """From above: a machete ground from a mower blade and a bat full of nails, crossed on the roof
    of a scrap shed. Two bright heads at the top and two thin handles have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "site-armory")
    crossing: Point = (17.4, 18.8)

    def laid(name: str, turn: float, outline: str, details: str) -> str:
        """A weapon along its own X axis, head forward, with its shadow on the roof."""
        shape = defs.shape(name, svg.path(outline, None, stroke_width=1.7))
        cast = svg.translate(crossing[0] + 0.9, crossing[1] + 1.3) + svg.rotate(turn)
        return (svg.use(shape, cast, opacity=0.42, stroke="#000")
                + svg.group(svg.use(shape, None, fill=INK, stroke=INK) + details,
                            svg.translate(*crossing) + svg.rotate(turn)))

    blade = "M-5-1.8 16.6-2.7 18.4-2.4Q16.8 2.2 11.8 3.8 8.4 4.4 5 3.2L-5 1.7Z"
    grip = "M-13.4-1.6-5-1.6V1.6L-13.4 1.6Q-15 0-13.4-1.6Z"
    steel = defs.linear("steel", (0, -2.6), (0, 4), (
        (0, STEEL.mid), (0.25, STEEL.light), (0.6, mix(STEEL.mid, STEEL.light, 0.7)),
        (0.62, palette.STEEL_HIGHLIGHT), (1, "#fff")))
    wraps = "".join(f"M{svg.number(-12.6 + 1.7 * index)}-1.6l1 3.2" for index in range(5))
    machete = (svg.path(blade, steel)
               + svg.path("M9.4-2.4Q10.4-.7 12-1.2 13.4-.6 14.4-2.6Z", palette.RUST.mid, opacity=0.6)
               + svg.circle(6.4, -0.4, 0.9, INK, stroke=STEEL.mid, stroke_width=0.4)
               + svg.path(grip, palette.CANVAS.light)
               + svg.path(wraps, "none", stroke=palette.CANVAS.shadow, stroke_width=0.6)
               + svg.rect(-5.7, -2.6, 1.4, 5.2, STEEL.mid, 0.5, stroke=INK, stroke_width=0.6))

    bat = ("M-13.4-1.9-12.2-1.9-11.8-1.1-3-1.3Q3-2 8.4-3 13.4-3.6 17-3.2 19.6-2.4 19.6 0"
           " 19.6 2.4 17 3.2 13.4 3.6 8.4 3 3 2-3 1.3L-11.8 1.1-12.2 1.9-13.4 1.9Q-14.2 0-13.4-1.9Z")
    pale_wood = mix(palette.SCRAP_WOOD.light, palette.BONE.mid, 0.6)
    wood = defs.linear("wood", (0, -3.4), (0, 3.4), (
        (0, pale_wood), (0.2, palette.BONE.light), (0.45, pale_wood), (0.7, palette.SCRAP_WOOD.light),
        (1, palette.SCRAP_WOOD.mid)))
    nails = ("M8.4-2 9.4-5.8 10-2ZM12.4-2 13.4-6.2 14-2ZM16-2 17.8-5.8 17.8-2Z"
             "M10.4 2 11.4 5.8 12 2ZM14.4 2 15.6 6 16 2Z")
    heads = "M9.6-.4h0M13.4.9h0M16.6-.7h0"
    club = (svg.path(nails, palette.STEEL_HIGHLIGHT, **ink_line(INK, 0.65))
            + svg.path(bat, wood)
            + svg.path("M3.4.5Q10 .1 17.6 1.9", "none", stroke=palette.SCRAP_WOOD.mid,
                       stroke_width=0.35, opacity=0.7)
            + svg.path(heads, "none", stroke=INK, stroke_width=1.5)
            + svg.path(heads, "none", stroke=STEEL.light, stroke_width=0.8)
            + svg.path("M-11.6-1.1-4-1.3V1.3L-11.6 1.1Z", STEEL.shadow))
    rope = "M-2.5-2.6 2.6 2.5M-3.4-1.4 1.4 3.4M-1.4-3.4 3.4 1.4M1.4 3.4 1.7 5.4"
    lashing = (svg.path(rope, "none", stroke=INK, stroke_width=1.9) + svg.path(
        rope, "none", stroke=mix(palette.HAZARD, palette.BONE.shadow, 0.25), stroke_width=0.95))
    weapons = laid("blade", -135, blade + grip, machete) + laid("bat", -45, bat, club)
    return tile_image(broken_slab(defs) + iron_roof(defs) + weapons
                      + svg.group(lashing, svg.translate(*crossing)), defs.markup)


def build() -> dict[str, Any] | None:
    return {"sites": {"buildings": {"armory": armory()}}}
