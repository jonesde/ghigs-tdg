"""The hatch in the path from which the toys come: a toy box let into the ground, with a lid in two halves. Its
three states differ in outline and in the color of the candy moulding. The lid covers the box, stands half open on a
pair of eyes, or lies folded back to the north and south of a deep hole."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..images import tile_image
from ..shading import UnitDefs, ink_line, painted_shadow
from ..svg import Point
from . import palette
from .sites_parts import INK, WORLD, layered_line

LEFT, TOP, RIGHT, BOTTOM = 7.4, 9.4, 28.6, 26.6
# Where the frame ends, and how much of a half shows that lies beyond it.
FRAME_TOP, FRAME_BOTTOM, FOLDED_DEPTH = 5.6, 30.4, 4.2
HALF_DEPTH = 8.6
# What is left of a half that stands up, seen from above.
RAISED_DEPTH = 3.4
TO_SOUTH = "translate(0 36) scale(1 -1)"

GROOVE = mix(palette.WOOD.shadow, INK, 0.35)

SHUT = palette.PEPPERMINT
AMBER, GREEN = palette.ENEMY_COLORS["runner"], palette.ENEMY_COLORS["aegis"]
WARNING = Ramp(palette.GOLD.shadow, mix(palette.GOLD.mid, AMBER, 0.6), palette.GOLD.light)
READY = Ramp(palette.FIR.mid, mix(palette.FIR.mid, GREEN, 0.6), GREEN)


# States

def closed_hatch() -> str:
    defs = UnitDefs(WORLD, "spawn-closed")
    gold = palette.GOLD
    lid = lid_half(defs, HALF_DEPTH, is_north=True) + lid_half(defs, HALF_DEPTH, is_north=False)
    # Two rings to pull, one for each half, laid flat.
    rings = defs.shape("rings", svg.path(
        "M15.2 15A2.9 2.9 0 1 1 20.8 15M15.2 21A2.9 2.9 0 1 0 20.8 21", None))
    clasp = (svg.use(rings, "translate(.7 1)", fill="none", stroke="#000", stroke_width=2.2, opacity=0.35)
             + layered_line(rings, ((INK, 3.2), (gold.mid, 1.7), (gold.light, 0.6)))
             + svg.rect(14.6, 15.9, 8.4, 5.4, "#000", 0.8, opacity=0.35)
             + svg.rect(13.8, 15.2, 8.4, 5.6, defs.lit_plate("clasp", gold, (13, 15), (10, 7)), 0.8,
                        **ink_line(INK, 0.8))
             + svg.path("M14.4 20V15.8H21.4", "none", stroke=gold.light, stroke_width=0.7)
             + svg.path("M14 18H22", None, stroke=INK, stroke_width=0.7))
    return tile_image(box_frame(defs, SHUT) + lid + clasp, defs.markup)


def moving_hatch() -> str:
    defs = UnitDefs(WORLD, "spawn-transition")
    halves = (lid_half(defs, RAISED_DEPTH, is_north=True) + lid_half(defs, RAISED_DEPTH, is_north=False))
    return tile_image(box_frame(defs, WARNING) + pit(defs) + halves + watching_eyes(defs, (18, 18)), defs.markup)


def open_hatch() -> str:
    defs = UnitDefs(WORLD, "spawn-open")
    board = folded_half(defs)
    halves = (svg.use(board, svg.translate(0, FRAME_TOP - FOLDED_DEPTH))
              + svg.use(board, svg.translate(0, FRAME_BOTTOM)))
    return tile_image(halves + box_frame(defs, READY) + pit(defs), defs.markup)


# The box

def box_frame(defs: UnitDefs, signal: Ramp) -> str:
    """A frame of candy around the opening, in the color of the state."""
    icing = palette.ICING
    candy = defs.linear("candy", (0, 0), (4.4, 4.4), ((0.22, icing.light), (0.22, signal.mid)), "repeat")
    return (svg.rect(3.6, 5.6, 28.8, 24.8, candy, 1.6, **ink_line(INK, 1))
            + svg.path("M4 29.4V6H31.4", "none", stroke=signal.light, stroke_width=0.8)
            + svg.path("M32 6.6V30H4.6", "none", stroke=signal.shadow, stroke_width=0.8))


def pit(defs: UnitDefs) -> str:
    """The inside of the box: walls in the shade to the north and west, lit walls to the south and east, and a
    floor that is lost in the dark."""
    wood, gold = palette.WOOD, palette.GOLD
    shade = darken(palette.CHOCOLATE.shadow, 0.25)
    deep = darken(shade, 0.5)
    south = defs.linear("south", (0, BOTTOM), (0, 21.6), ((0.1, mix(wood.mid, gold.mid, 0.35)), (1, deep)))
    east = defs.linear("east", (RIGHT, 0), (23.6, 0), ((0.1, mix(wood.shadow, wood.mid, 0.5)), (1, deep)))
    return (svg.rect(LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP, deep, stroke=INK, stroke_width=1.6)
            + svg.path(f"M{LEFT} {BOTTOM}V{TOP}H{RIGHT}L25.6 11.6H9.6V23.4Z", shade)
            + svg.path(f"M{RIGHT} {TOP}V{BOTTOM}L23.6 21.6V14.4Z", east)
            + svg.path(f"M{LEFT} {BOTTOM}H{RIGHT}L23.6 21.6H12.4Z", south))


def watching_eyes(defs: UnitDefs, center: Point) -> str:
    gold = palette.GOLD
    pair = defs.shape("eyes", svg.path("M-3 0h0M3 0h0", None))
    return svg.group(layered_line(pair, ((gold.mid, 5), (gold.light, 3.8)))
                     + svg.path("M-2.5-.9V.9M2.5-.9V.9", None, stroke=INK, stroke_width=1.4),
                     svg.translate(*center))


# The lid

def lid_half(defs: UnitDefs, depth: float, is_north: bool) -> str:
    """The outside of one half, hinged at the frame: two planks and two straps of tin. A half that stands up
    looks shorter from above and shows the edge of its wood toward the gap."""
    wood, tin = palette.WOOD, palette.TIN
    is_raised = depth < HALF_DEPTH
    high = lighten(wood.light, 0.25)
    planks = defs.linear("planks" if is_north else "planks-south", (LEFT, TOP), (RIGHT, TOP), (
        (0, high if is_north else wood.light), (1, wood.mid if is_north else mix(wood.mid, wood.shadow, 0.35))))
    end = TOP + depth
    outline = defs.shape("half", svg.path(f"M{LEFT} {TOP}H{RIGHT}V{svg.number(end)}H{LEFT}Z", None))
    middle = svg.number(TOP + depth / 2)
    grain = defs.shape("grain", svg.path(f"M{LEFT} {middle}H{RIGHT}", None, stroke=GROOVE, stroke_width=0.6))
    strap_end = TOP + depth * 0.72
    strap = f"{TOP}V{svg.number(strap_end)}"
    straps = defs.shape("straps", svg.path(
        f"M10 {strap}H12.8V{TOP}ZM23.2 {strap}H26V{TOP}Z", tin.mid, **ink_line(INK, 0.6))
        + svg.path("".join(f"M{left} {TOP + 0.5}V{svg.number(strap_end - 0.5)}" for left in (10.6, 23.8)), None,
                   stroke=tin.light, stroke_width=0.7))
    edge = ""
    if is_raised:
        edge = svg.rect(LEFT, end - 0.4, RIGHT - LEFT, 1.7, lighten(wood.light, 0.5) if is_north else wood.light,
                        0.3, **ink_line(INK, 0.6))
    shadow = svg.use(outline, "translate(1.4 2.4)" if is_north else "translate(1.4 -.6)", opacity=0.4)
    half = (shadow + svg.use(outline, fill=planks, **ink_line(INK, 0.8)) + svg.use(grain) + svg.use(straps)
            + edge)
    return half if is_north else svg.group(half, TO_SOUTH)


def folded_half(defs: UnitDefs) -> str:
    """The inside of one half, which lies flat on the path beyond the frame: rough wood on two battens."""
    wood = palette.WOOD
    outline = f"M9 0H27V{FOLDED_DEPTH}H9Z"
    paint = defs.linear("inside", (9, 0), (27, 0), ((0, wood.light), (1, mix(wood.mid, wood.shadow, 0.3))))
    battens = "".join(svg.rect(left, 0.4, 2.8, FOLDED_DEPTH - 0.8, lighten(wood.light, 0.25), 0.3,
                               stroke=GROOVE, stroke_width=0.6) for left in (11.2, 22))
    return defs.shape("folded", painted_shadow(outline, 1.2, 0.4) + svg.path(outline, paint, **ink_line(INK, 0.8))
                      + svg.path("M9.4 2.2H26.6", None, stroke=GROOVE, stroke_width=0.6) + battens)
