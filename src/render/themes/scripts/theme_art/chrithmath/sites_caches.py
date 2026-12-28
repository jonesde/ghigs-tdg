"""The gift box in its three states, and the sack that a boss leaves behind. Closed, the box is one square with a
padlock on its bow. Unlocked, it stands open on golden light, with the lid pushed under its south-east corner.
Broken, it is torn in two halves. The reward card is the brightest thing in both open states."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, mix
from ..images import tile_image
from ..outline import polar, star_points
from ..shading import UnitDefs, ink_line, painted_shadow
from ..svg import Point
from . import palette
from .sites_parts import (CENTER, INK, WORLD, cut_rectangle, flagstone_apron, fluff, laid_part,
                          layered_line)

# The plain inside of the wrapped cardboard.
CARDBOARD = Ramp(mix(palette.GINGERBREAD.shadow, palette.CHOCOLATE.light, 0.3),
                 mix(palette.WOOD.light, palette.GINGERBREAD.light, 0.4),
                 mix(palette.WOOD.light, palette.ICING.mid, 0.6))
WRAP = Ramp(palette.FIR.shadow, mix(palette.FIR.shadow, palette.FIR.mid, 0.8), palette.FIR.light)
CARD_WIDTH, CARD_HEIGHT = 12.6, 15.6


# Parts

def reward_card(defs: UnitDefs, center: Point, degrees: float, height: float) -> str:
    """A card of thick cream paper with a golden border and a red star."""
    gold, icing, red = palette.GOLD, palette.ICING, palette.PEPPERMINT
    left, top = -CARD_WIDTH / 2, -CARD_HEIGHT / 2
    outline = defs.shape("card", svg.rect(left, top, CARD_WIDTH, CARD_HEIGHT, None, 1.3))
    star = star_points((0, 0.4), 4.7, 2.2, 5, -90)
    facets = "".join(svg.polygon_path([(0, 0.4), star[index], star[index - 1]]) for index in range(0, 10, 2))
    lit_border = [(left + 0.5, -top - 1.2), (left + 0.5, top + 0.5), (-left - 1.2, top + 0.5)]
    paint = (svg.use(outline, fill=gold.mid) + svg.polyline(lit_border, gold.light, 0.8)
             + svg.rect(left + 1.4, top + 1.4, CARD_WIDTH - 2.8, CARD_HEIGHT - 2.8,
                        icing.light, 0.7)
             + svg.polygon(star, red.mid, 1, **ink_line(mix(red.shadow, INK, 0.3), 0.4))
             + svg.path(facets, red.shadow, 1))
    return laid_part(outline, center, degrees, paint, height, 1.8)


def wrapped_top(defs: UnitDefs, half_size: float) -> str:
    """The upper side of the box around the origin: paper, and the ribbon that crosses it."""
    icing = palette.ICING
    size, low, high = 2 * half_size, svg.number(-half_size), svg.number(half_size)
    paper = defs.linear("paper", (-half_size, -half_size), (half_size, half_size), (
        (0, mix(WRAP.mid, WRAP.light, 0.45)), (0.45, WRAP.mid), (1, mix(WRAP.shadow, INK, 0.15))))
    square = svg.rect(-half_size, -half_size, size, size, paper, 0.8, **ink_line(INK, 0.9))
    edge = 0.4 - half_size
    lit_edge = [(edge, half_size - 0.8), (edge, edge), (half_size - 0.8, edge)]
    bevel = (svg.polyline(lit_edge, WRAP.light, 0.8)
             + svg.polyline(lit_edge, mix(WRAP.shadow, INK, 0.5), 0.8, transform="scale(-1)"))

    def bands(half_width: float) -> str:
        near, far = svg.number(-half_width), svg.number(half_width)
        return f"M{near} {low}H{far}V{high}H{near}ZM{low} {near}H{high}V{far}H{low}Z"

    def lengthwise(across: float) -> str:
        """A line along each of the two bands, `across` from its middle."""
        end = half_size - 0.6
        return (svg.polygon_path([(across, -end), (across, end)], closed=False)
                + svg.polygon_path([(-end, across), (end, across)], closed=False))

    ribbon = (svg.path(bands(2.4), icing.mid, stroke=INK, stroke_width=0.6) + svg.path(bands(2.1), icing.mid)
              + svg.path(lengthwise(-1.2), None, stroke=icing.light, stroke_width=1)
              + svg.path(lengthwise(1.7), None, stroke=icing.shadow, stroke_width=0.7))
    return square + bevel + ribbon


def ribbon_bow(defs: UnitDefs) -> str:
    """Two wide loops and two loose ends, tied at the origin."""
    icing = palette.ICING
    fold = mix(icing.shadow, palette.GINGERBREAD.shadow, 0.6)
    loop = defs.shape("loop", svg.path(
        "M0 0C2-4 7-7.4 10.4-6.2 13-5.2 12.6 3 10.2 4.2 7 5.6 2.6 3 0 0Z", None))
    silk = defs.linear("silk", (0, 0), (12, 0), ((0.2, icing.shadow), (0.6, icing.mid), (0.85, icing.light)))
    hollow = (svg.path("M3.4-1.4C5-3.2 6.6-4 7.8-4 6.6-2.4 6.6.6 7.6 2.4 6 2 4.4.6 3.4-1.4Z", fold)
              + svg.path("M9.4-5C8.4-2.6 8.4 1 9.4 3.4", "none", stroke=icing.shadow, stroke_width=0.5))
    half = defs.shape("half", svg.use(loop, fill=silk, **ink_line(INK, 0.8)) + hollow)
    tail = defs.shape("tail", svg.path("M-1.4 0-3 11 0 9.2 2.8 11.2 1.6 0Z", None, **ink_line(INK, 0.7)))
    sides = (-8, "scale(-1 1) rotate(-8)")
    shadow = "".join(svg.use(loop, svg.rotate(turn) if turn == -8 else turn) for turn in sides)
    tails = "".join(svg.use(tail, svg.rotate(degrees), fill=paint)
                    for degrees, paint in ((32, icing.mid), (-32, icing.shadow)))
    return (svg.group(shadow, "translate(1.2 1.6)", opacity=0.35) + tails
            + "".join(svg.use(half, svg.rotate(turn) if turn == -8 else turn) for turn in sides))


def padlock(defs: UnitDefs) -> str:
    """A golden padlock that lies flat on the knot, around the origin."""
    gold, tin = palette.GOLD, palette.TIN
    shackle = defs.shape("shackle", svg.path("M-2.5-.6V-3.4A2.5 2.5 0 0 1 2.5-3.4V-.6", None))
    body = defs.shape("lock", svg.rect(-4.3, -1.6, 8.6, 7.4, None, 1.4))
    return (svg.use(body, "translate(1 1.3)", opacity=0.4)
            + layered_line(shackle, ((INK, 3.6), (tin.mid, 2), (tin.light, 0.8)))
            + svg.use(body, fill=defs.lit_plate("brass", gold, (-4.3, -1.6), (8.6, 7.4)), **ink_line(INK, 0.9))
            + svg.path("M-3.6 4.6V-.9H3", "none", stroke=gold.light, stroke_width=0.7)
            + svg.path("M0 1.4h0", None, stroke=INK, stroke_width=2.4)
            + svg.path("M0 1.4V3.9", None, stroke=INK, stroke_width=1.3))


# States

def sealed_gift() -> str:
    defs = UnitDefs(WORLD, "cache-sealed")
    apron = flagstone_apron(defs, "sealed", cut_rectangle(2.2, 2.2, 31.6, 31.6, 2.8), 1)
    box_shadow = painted_shadow("M4.8 4.8H31.2V31.2H4.8Z", 1.8)
    gift = svg.group(wrapped_top(defs, 13.2) + ribbon_bow(defs) + padlock(defs), svg.translate(*CENTER))
    return tile_image(apron + box_shadow + gift, defs.markup)


def unlocked_gift() -> str:
    defs = UnitDefs(WORLD, "cache-unlocked")
    gold, icing, dark = palette.GOLD, palette.ICING, palette.CHOCOLATE
    apron = flagstone_apron(defs, "unlocked", cut_rectangle(1.1, 1.1, 27.6, 27.6, 2.6), 1)
    lid = svg.group(svg.rect(-7.4, -7.8, 17.6, 17.6, "#000", 0.8, opacity=0.38) + wrapped_top(defs, 8.8),
                    "translate(23.1 23.1) rotate(20)")
    glow = defs.radial("glow", (14.6, 14.6), 12, (
        (0.6, mix(gold.light, icing.light, 0.4)), (0.85, gold.light), (1, gold.mid)))
    box = (painted_shadow("M3 3H26.4V26.4H3Z", 2)
           + svg.rect(3, 3, 23.4, 23.4, WRAP.mid, 0.6, **ink_line(INK, 0.9))
           + svg.path("M3.4 26V3.4H26", "none", stroke=WRAP.light, stroke_width=0.8)
           + svg.rect(4.8, 4.8, 19.8, 19.8, glow, stroke=INK, stroke_width=0.7)
           + svg.path("M5.1 24.3V5.1H24.3L22 7.4H7.4V22Z", mix(dark.mid, gold.shadow, 0.5)))
    curl = defs.shape("curl", svg.path("M16.6 27.6C14.6 32 11.8 26.6 9.4 30.2 7.4 33.2 5.2 31.4 3.8 33", None))
    ribbon = layered_line(curl, ((INK, 3.6), (icing.shadow, 2.3), (icing.light, 1.3)))
    return tile_image(apron + lid + box + ribbon + reward_card(defs, (15, 14.6), -8, 2.6), defs.markup)


# Where the box has torn apart, from the top to the bottom of its left and its right half, around the middle of
# the whole box. The right half has lost its lower corner too.
LEFT_TEAR = ((-1.6, -13.2), (-4.2, -9.6), (-1.8, -6.6), (-5, -2.4), (-2.2, 1), (-5.2, 5), (-2.6, 8.4), (-4, 13.2))
RIGHT_TEAR = ((3.4, -13.2), (1.4, -9), (4.6, -5.4), (1.8, -1.6), (4.8, 2.4), (2, 6), (4.4, 9.6), (2.4, 13.2),
              (7, 13.2), (8.6, 10.4), (13.2, 8.6))


def broken_gift() -> str:
    """The sealed box, torn in two. The halves have tipped apart over a dark hole, where the card lies."""
    defs = UnitDefs(WORLD, "cache-broken")
    icing, dark = palette.ICING, palette.CHOCOLATE
    apron = flagstone_apron(defs, "broken", cut_rectangle(4.4, 2.4, 27.2, 31.2, 3), 1)
    hole = svg.path("M11 7.6 25 7.2 27 28.6 11 29.6Z", dark.shadow, stroke=INK, stroke_width=1.4)
    whole = defs.shape("whole", wrapped_top(defs, 13.2))
    halves = ""
    for name, tear, side, place in (
            ("left", LEFT_TEAR, -1, "translate(14.6 17.6) rotate(-9) scale(.86)"),
            ("right", RIGHT_TEAR, 1, "translate(21.8 18.4) rotate(8) scale(.86)")):
        # The cardboard under the paper has torn a little further out.
        board = [(across - 1.9 * side * (index < 8), along + 1.8 * (index > 8)) for index, (across, along)
                 in enumerate(tear)]
        half = svg.polygon_path([(13.2 * side, -13.2), *board, *([(-13.2, 13.2)] if side < 0 else [])])
        paper = defs.clip(name, svg.polygon([(14.2 * side, -14.2), *tear, (14.2 * side, tear[-1][1])], None))
        halves += (svg.path(half, "#000", transform="translate(1 1.4)" + place, opacity=0.4)
                   + svg.path(half, CARDBOARD.light, transform=place, **ink_line(INK, 1))
                   + svg.group(svg.use(whole, clip_path=paper), place))
    curl = defs.shape("curl", svg.path("M17.4 27C20.4 28 15.4 31.4 11.6 30 8.6 29 7.4 31.4 5 32.6", None))
    ribbon = layered_line(curl, ((INK, 4.4), (icing.shadow, 3), (icing.light, 1.7)))
    card = svg.group(reward_card(defs, (0, 0), 9, 2), "translate(18.2 17.2) scale(.88)")
    return tile_image(apron + hole + halves + ribbon + card, defs.markup)


# Supply drop

SACK_CENTER, MOUTH = (17.4, 18.8), (17.8, 18)


def santa_sack() -> str:
    """A plump sack that stands open: a thick ring of white fur, and in it a candy cane and a large parcel."""
    defs = UnitDefs(WORLD, "supply-drop")
    red, icing = palette.PEPPERMINT, palette.ICING
    # Folds draw the cloth together, and it bulges between them.
    places = (18, 66, 101, 150, 187, 232, 268, 322)
    rim = []
    for index, degrees in enumerate(places):
        width = (places[(index + 1) % len(places)] - degrees) % 360
        rim += [polar(reach, degrees + share * width, SACK_CENTER)
                for share, reach in ((0, 13.7), (0.3, 14.5), (0.7, 14.5))]
    body = defs.shape("body", svg.path(svg.smooth_path(rim), None))
    deep = mix(red.shadow, palette.CHOCOLATE.mid, 0.35)
    cloth = defs.lit_dome("cloth", Ramp(deep, mix(red.mid, red.shadow, 0.2), red.light), SACK_CENTER, 16)
    folds = "".join(svg.polygon_path([polar(9, degrees - 8, SACK_CENTER), polar(13.4, degrees, SACK_CENTER),
                                      polar(9, degrees + 5, SACK_CENTER)]) for degrees in places)
    shines = "".join(svg.polygon_path([polar(12.4, degrees + turn, SACK_CENTER) for turn in (-7, 7)], closed=False)
                     for degrees in (168, 209, 250))
    sack = (svg.use(body, "translate(1.2 1.6)", opacity=0.35) + svg.use(body, fill=cloth, **ink_line(INK, 1))
            + svg.path(folds, deep, 1) + svg.path(shines, None, 1, stroke=red.light, stroke_width=1.8,
                                                  opacity=0.7))
    fur = defs.shape("fur", svg.path(fluff(MOUTH, 8.7, 12), None))
    ring = (svg.use(fur, "translate(1.1 1.5)", opacity=0.4) + svg.use(fur, fill=icing.mid, **ink_line(INK, 0.9))
            + svg.path("M10.1 19.4A7.9 7.9 0 0 1 19.2 10.3", "none", stroke=icing.light, stroke_width=2)
            + svg.path("M25.5 16.6A7.9 7.9 0 0 1 16.4 25.7", "none", stroke=icing.shadow, stroke_width=1.4)
            + svg.circle(*MOUTH, 6.4, palette.CHOCOLATE.shadow, stroke=INK, stroke_width=0.8))
    return tile_image(sack + ring + sack_toys(defs), defs.markup)


def sack_toys(defs: UnitDefs) -> str:
    """A large cane whose hook sticks out over the fur, and a mint parcel with a golden bow."""
    icing, red, gold, mint = palette.ICING, palette.PEPPERMINT, palette.GOLD, palette.MINT_ICE
    cane = defs.shape("cane", svg.path("M16.6 21 22.2 8.6C24.4 3.6 31 6.4 29 11.4L28.4 12.8", None))
    stripes = "M16.8 16 20.4 17.2M18.6 12 22.2 13.2M20.4 8 24 9.4M23.6 4.4 25 7.6M29.6 6.2 27.2 8.6"
    toys = (svg.group(layered_line(cane, (("#000", 4.6),)), "translate(1 1.4)", opacity=0.35)
            + layered_line(cane, ((INK, 5.4), (icing.shadow, 3.6), (icing.light, 2.6)))
            + svg.path(stripes, None, stroke=red.mid, stroke_width=1.9, stroke_linecap="butt"))
    parcel = defs.shape("parcel", svg.rect(-6, -6, 12, 12, None, 0.8))
    ribbon = "M0-6V6M-6 0H6"
    wrapped = (svg.use(parcel, fill=defs.lit_plate("mint", mint, (-6, -6), (12, 12)))
               + svg.path(ribbon, None, stroke=gold.shadow, stroke_width=3.4, stroke_linecap="butt")
               + svg.path(ribbon, None, stroke=gold.mid, stroke_width=2.4, stroke_linecap="butt")
               + svg.path("M0 0C1.8-5 6.4-3.2 0 0-1.8-5-6.4-3.2 0 0Z", gold.light, **ink_line(INK, 0.6)))
    return toys + laid_part(parcel, (16.2, 19.6), -18, wrapped, 1.8, 1.8)
