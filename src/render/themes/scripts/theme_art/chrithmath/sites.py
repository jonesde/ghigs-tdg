"""Buildings of the village. They stand on pale flagstone, never on the towers' chocolate and
icing, and take their light from the north-west."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import lighten, mix
from ..images import tile_image
from ..outline import inset_outline, polar, seeded_random
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK


def flagstone_apron(defs: UnitDefs, unit: str, corners: Sequence[Point]) -> str:
    """The swept stone edge under every site. `corners` is its outline, one unit inside the box."""
    stone = palette.FLAGSTONE
    paint = defs.lit_plate("apron", stone, (2, 2), (32, 32))
    slab = (svg.polygon(corners, paint, **ink_line(INK, 0.9))
            + lit_edges(corners, lighten(stone.light, 0.35), stone.shadow, 0.8))
    random_source = seeded_random(WORLD, unit, "apron")
    outer, inner = inset_outline(corners, 0.8), inset_outline(corners, 5)
    joints = ""
    for index in range(len(corners)):
        following = (index + 1) % len(corners)
        joint_count = round(math.dist(corners[index], corners[following]) / 6)
        for joint in range(1, joint_count):
            share = (joint + random_source.uniform(-0.2, 0.2)) / joint_count
            joints += "M" + "L".join(svg.numbers(between(border[index], border[following], share), 1)
                                     for border in (outer, inner))
    return slab + svg.path(joints, None, stroke=stone.shadow, stroke_width=0.6)


def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def laid_tool(outline: str, center: Point, degrees: float, paint: str) -> str:
    """A turned part that lies on a roof: its shadow, the ink around it, and its own drawing. The
    shadow is turned back, so it still falls to the south-east."""
    shadow = svg.use(outline, svg.translate(*polar(1.9, 53 - degrees)), stroke="#000", opacity=0.4)
    ink = svg.use(outline, stroke=INK, stroke_width=1.8)
    return svg.group(shadow + ink + paint, svg.translate(*center) + svg.rotate(degrees))


# Roofs

def biscuit_roof(defs: UnitDefs, left: float, top: float, width: float, half_depth: float) -> str:
    """A gable roof from above, its ridge along X. Each slope has three courses of round biscuit
    tiles, the north one in the light, and piped icing hangs over both eaves."""
    ginger, icing = palette.GINGERBREAD, palette.ICING
    ridge, tile, course_depth = top + half_depth, width / 8, (half_depth - 1.5) / 3
    radius, first = svg.number(tile / 2), svg.number(left - tile / 2)
    arcs = " ".join(f"{radius} {radius} 0 0 1 {svg.number(tile)} 0" for _tile in range(9))
    course = defs.shape("course", svg.path(f"M{first} 0a{arcs}v{svg.number(course_depth + 0.3)}H{first}Z", None))
    seam = mix(ginger.shadow, palette.CHOCOLATE.mid, 0.4)
    slopes = ""
    lit, shaded = (ginger.mid, ginger.light), (ginger.mid, mix(ginger.shadow, palette.CHOCOLATE.light, 0.4))
    for flip, (near, far), tones in ((1, lit, (0.45, 0.8, 0.6)), (-1, shaded, (0.95, 0.6, 0.78))):
        for index, tone in enumerate(tones):
            color = mix(near, far, tone)
            offset = half_depth - tile / 2 - 0.6 - index * course_depth
            place = svg.translate(tile / 2 * (index % 2), ridge - flip * offset)
            slopes += svg.use(course, place + (svg.scale(1, -1) if flip < 0 else ""), fill=color)
    clip = defs.clip("roof", svg.rect(left, top, width, 2 * half_depth, None))
    body = svg.rect(left, top, width, 2 * half_depth, seam, stroke=INK, stroke_width=1.8)

    def eave(edge: float, inward: float) -> str:
        """Icing with one drip per tile over the edge, and a straight inner side."""
        drips = " ".join([f"{radius} 0"] * 15)
        return (f"M{svg.numbers((left, edge))}q{svg.numbers((tile / 4, -1.5, tile / 2, 0))}t{drips}"
                f"v{svg.number(inward)}H{svg.number(left)}z")

    eaves = defs.shape("eaves", svg.path(eave(top + 0.2, 0.8) + eave(top + 2 * half_depth - 0.2, -0.8), None))
    border = "".join(svg.use(eaves, shift, fill=paint, stroke=paint, stroke_width=line_width)
                     for paint, line_width, shift in ((INK, 3.2, None), (icing.shadow, 1.6, None),
                                                      (icing.light, 0.8, "translate(-.2 -.25)")))
    return body + svg.group(slopes, None, clip_path=clip, stroke=seam, stroke_width=0.55) + border


def candy_ridge(left: float, right: float, ridge: float, drops: Sequence[tuple[float, str]]) -> str:
    """Icing along the ridge with candy drops pressed into it."""
    icing = palette.ICING
    line = "".join(svg.line(left, ridge + shift, right, ridge + shift, paint, line_width)
                   for paint, line_width, shift in ((INK, 3.2, 0), (icing.shadow, 2, 0),
                                                    (icing.light, 1.2, -0.2)))
    sweets = "".join(svg.circle(center_x, ridge, 1.3, paint) for center_x, paint in drops)
    shine = "".join(f"M{svg.numbers((center_x - 0.4, ridge - 0.4))}h0" for center_x, _paint in drops)
    return (line + svg.group(sweets, None, stroke=INK, stroke_width=0.6)
            + svg.path(shine, None, stroke=icing.light, stroke_width=0.8))


def biscuit_chimney(center_x: float, center_y: float) -> str:
    """From straight above: a square rim around the dark flue, whose far wall catches the light."""
    ginger, chocolate = palette.GINGERBREAD, palette.CHOCOLATE
    left, top = center_x - 2.7, center_y - 2.7
    return (svg.rect(left + 1.2, top + 1.6, 5.8, 5.8, "#000", 1, opacity=0.4)
            + svg.rect(left, top, 5.4, 5.4, ginger.shadow, 0.8, **ink_line(INK, 0.8))
            + svg.path(f"M{svg.numbers((left + 0.6, top + 4.8))}v-4.2h4.2", "none", stroke=ginger.light,
                       stroke_width=0.9)
            + svg.rect(left + 1.4, top + 1.4, 2.6, 2.6, chocolate.shadow, 0.3, stroke=INK,
                       stroke_width=0.5)
            + svg.path(f"M{svg.numbers((left + 1.8, top + 3.7))}h1.9v-1.9", "none", stroke=chocolate.light,
                       stroke_width=0.5))


# Buildings

def toy_workshop() -> str:
    """Damage: a gingerbread roof with a peppermint mallet and a toy sword crossed on it."""
    defs = UnitDefs(WORLD, "site-armory")
    apron = flagstone_apron(defs, "armory", [(3.4, 1), (32.6, 1), (35, 3.4), (35, 32.6), (32.6, 35),
                                             (3.4, 35), (1, 32.6), (1, 3.4)])
    drops = ((24.2, palette.FIR.mid), (27.4, palette.GOLD.mid), (30.6, palette.PEPPERMINT.mid))
    roof = (painted_shadow("M4 4H32V32H4Z", 2.8) + biscuit_roof(defs, 4, 4.4, 28, 13.6)
            + candy_ridge(4.4, 31.6, 18, drops) + biscuit_chimney(8.2, 18))
    sword = defs.shape("sword", svg.path("M-2.1-14.2 0-17.2 2.1-14.2V5.6H5V8.4H1.5V17H-1.5V8.4H-5V5.6H-2.1Z",
                                         None))
    mallet = defs.shape("mallet", svg.path("M-6.8-14V-15.6H6.8V-7.2H1.6V16.6H-1.6V-7.2H-6.8Z", None))
    crossing = (17.6, 18.2)
    tools = laid_tool(sword, crossing, -45, toy_sword()) + laid_tool(mallet, crossing, 45, toy_mallet(defs))
    return tile_image(apron + roof + tools, defs.markup)


def toy_sword() -> str:
    """Points along -Y, to be turned to the north-west."""
    tin, green, gold = palette.TIN, palette.FIR, palette.GOLD
    blade = (svg.path("M-2.1-14.2 0-17.2 2.1-14.2V6H-2.1Z", palette.ICING.light)
             + svg.path("M0-17.2V6H-2.1V-14.2Z", tin.mid) + svg.line(0, -14, 0, 6, tin.shadow, 0.5))
    grip = (svg.path("M-1.5 8H1.5V15H-1.5Z", green.mid)
            + svg.path("M-1.3 10.4 1.3 9.4M-1.3 12.4 1.3 11.4", None, stroke=green.shadow, stroke_width=0.6))
    pommel = svg.circle(0, 15.6, 1.9, gold.mid, **ink_line(INK, 0.9))
    guard = svg.rect(-5, 5.6, 10, 2.8, gold.mid, 0.6) + svg.line(-4.2, 6.5, 4.2, 6.5, gold.light, 0.7)
    return pommel + blade + grip + svg.circle(0, 14.8, 0.6, gold.light) + guard


def toy_mallet(defs: UnitDefs) -> str:
    """A peppermint head on a candy cane. The head lies toward -Y, to be turned to the north-east. Its
    lit end is then the one at -X."""
    red, icing = palette.PEPPERMINT, palette.ICING
    deep, bright = mix(red.shadow, palette.CHOCOLATE.mid, 0.2), mix(red.mid, red.shadow, 0.3)
    head = defs.linear("head", (0, -15.6), (0, -7.2), ((0, deep), (0.3, bright), (0.45, red.light),
                                                       (0.62, bright), (1, deep)))
    cane = defs.linear("cane", (-1.6, 0), (1.6, 0), ((0, icing.light), (0.5, icing.mid), (1, icing.shadow)))
    stripes = "".join(f"M-1.6 {svg.number(top)}l3.2-2v1.9l-3.2 2z" for top in (-2.4, 1.4, 5.2, 9, 12.8))
    return (svg.rect(-1.6, -8, 3.2, 24.6, cane, 0.8) + svg.path(stripes, red.mid)
            + svg.rect(-6.8, -15.6, 13.6, 8.4, head, 0.8)
            + svg.path("M-5.5-15.3h1.8v7.8h-1.8z", icing.light)
            + svg.path("M3.7-15.3h1.8v7.8h-1.8z", icing.shadow))


def build() -> dict[str, Any] | None:
    return {"sites": {"buildings": {"armory": toy_workshop()}}}
