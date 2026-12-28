"""The main menu of Polymath: a green cutting mat from above, with drafting instruments and glass solids at
its corners. The middle stays empty for the menu card."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..images import menu_image
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from . import palette
from .menu_instruments import (SHADOW, compass, dodecahedron, glass_solid, icosahedron, set_square,
                               slide_rule, soft_shadow, tetrahedron)

WIDTH, HEIGHT = 1600, 900
MAT_LIGHT, MAT, MAT_DARK = "#2c5c49", "#1d4437", "#0d251e"
PRINT = "#9fd8b4"
# The head of the compass lies in the band that the low, wide world card shows, its pencil above the menu card.
HINGE, NEEDLE_TIP, PENCIL_TIP = (84, 474), (112, 77), (404, 239)


def printed_grid(defs: UnitDefs) -> str:
    """The lines of the mat, strong at the corners and gone in the middle."""
    prefix = defs.prefix
    fade = defs.radial("fade", (0, 0), 1, ((0.3, "#000"), (0.72, "#888"), (1, "#fff")))
    everywhere = (0, 0, WIDTH, HEIGHT)
    defs.shape("mask-parts", (
        svg.element("mask", {"id": prefix + "mask", "maskUnits": "userSpaceOnUse", "x": 0, "y": 0,
                             "width": WIDTH, "height": HEIGHT},
                    svg.rect(-1, -1, 2, 2, fade, transform="translate(800 450)scale(1000 640)"))
        + svg.element("pattern", {"id": prefix + "grid", "width": 100, "height": 100,
                                  "patternUnits": "userSpaceOnUse"},
                      svg.path("M20 0V100M40 0V100M60 0V100M80 0V100M0 20H100M0 40H100M0 60H100M0 80H100",
                               "none", stroke=PRINT, stroke_width=0.8, opacity=0.2)
                      + svg.path("M0 0H100M0 0V100", "none", stroke=PRINT, stroke_width=2.6, opacity=0.34))))
    guides = svg.path("M-20 920L920-20M680 920L1620-20M1000 920L1620 562M-20 338L620-20", "none",
                      stroke=PRINT, stroke_width=1.6, opacity=0.24)
    arcs = "".join(svg.circle(1600, 900, radius, "none", stroke=PRINT, stroke_width=1.6, opacity=0.24)
                   for radius in (300, 400, 500))
    return svg.group(svg.rect(*everywhere, f"url(#{prefix}grid)") + guides + arcs, None,
                     mask=f"url(#{prefix}mask)")


def knife_marks(defs: UnitDefs) -> str:
    """Fine cuts of many years, few and only at the edges."""
    source, cuts = seeded_random("knife-marks"), ""
    for center_x, center_y in ((560, 90), (720, 60), (960, 830), (820, 850), (70, 520), (1330, 480),
                               (1080, 120), (680, 800), (1560, 480), (420, 560)):
        reach_x, reach_y = source.uniform(40, 120) * source.choice((-1, 1)), source.uniform(-50, 50)
        cuts += f"M{center_x} {center_y}l{svg.numbers((reach_x, reach_y), 0)}"
    marks = defs.shape("cuts", svg.path(cuts, "none", 0))
    return (svg.use(marks, "translate(-.8 -1)", stroke="#06140f", stroke_width=1.4, opacity=0.4)
            + svg.use(marks, stroke="#b8e6c8", opacity=0.2))


def drawn_arc() -> str:
    """The arc the compass has just drawn around its needle, and the first radius laid out along it."""
    radius = math.dist(NEEDLE_TIP, PENCIL_TIP)
    pencil_turn = math.degrees(math.atan2(PENCIL_TIP[1] - NEEDLE_TIP[1], PENCIL_TIP[0] - NEEDLE_TIP[0]))
    start, crossing = (polar(radius, turn, NEEDLE_TIP) for turn in (-24, pencil_turn - 30))
    reach = svg.number(radius)
    arc = f"M{svg.numbers(start)}A{reach} {reach} 0 0 1 {svg.numbers(PENCIL_TIP)}"
    return (svg.path(arc, "none", stroke="#eef7ea", stroke_width=2.8, opacity=0.6)
            + svg.path(f"M{svg.numbers(NEEDLE_TIP)}L{svg.numbers(PENCIL_TIP)}M{svg.numbers(NEEDLE_TIP)}L"
                       f"{svg.numbers(crossing)}", "none", stroke="#eef7ea", stroke_width=1.6,
                       opacity=0.34, stroke_dasharray="10 8"))


def shaving(defs: UnitDefs) -> str:
    """One curl from the pencil, with the red paint along its scalloped edge, and crumbs of the eraser."""
    center, outer, inner = (462, 236), [], []
    for index in range(15):
        turn, widening = 200 + 24 * index, 0.55 + 0.032 * index
        outer.append(polar((31 if index % 2 else 27) * widening, turn, center))
        inner.append(polar(11 * widening, turn + 10, center))
    curl = defs.shape("curl", svg.path(
        svg.smooth_path([*outer, *reversed(inner)]), None))
    rim = svg.path(svg.smooth_path(outer, closed=False), "none", stroke="#b8452f", stroke_width=3)
    grain = "".join(f"M{svg.numbers(start, 0)}L{svg.numbers(end, 0)}"
                    for start, end in list(zip(inner, outer))[1:14:2])
    crumbs = defs.shape("crumbs", svg.path("M1012 866l3-2M1030 846l3 2M994 838h2", "none"))
    return (soft_shadow(curl, 7) + svg.use(curl, fill="#dcb983", stroke="#4a2f1c", stroke_width=2)
            + svg.path(grain, "none", stroke="#a87d4c", stroke_width=1.2) + rim
            + svg.use(crumbs, "translate(2 3)", stroke=SHADOW, stroke_width=6, opacity=0.35)
            + svg.use(crumbs, stroke="#e6d9d0", stroke_width=3.6))


def eraser_smudges(defs: UnitDefs) -> str:
    """Pale places where a drawing has been rubbed out."""
    haze = defs.radial("haze", (0, 0), 1, ((0, "#d8f0dc", 0.11), (0.5, "#d8f0dc", 0.06), (1, "#d8f0dc", 0)))
    return "".join(
        svg.circle(0, 0, 1, haze, transform=svg.translate(*center) + svg.rotate(turn) + svg.scale(*reach))
        for center, turn, reach in (((560, 120), -24, (150, 44)), ((950, 826), 16, (170, 46))))


def build() -> dict[str, Any] | None:
    defs = UnitDefs("polymath", "menu")
    everywhere = (0, 0, WIDTH, HEIGHT)
    mat = defs.radial("mat", (640, 330), 1150, ((0, MAT_LIGHT), (0.45, MAT), (1, MAT_DARK)))
    colors = palette.ENEMY_COLORS
    content = (
        svg.rect(*everywhere, mat) + printed_grid(defs) + eraser_smudges(defs) + knife_marks(defs)
        + drawn_arc() + set_square(defs, ((66, 872), (548, 804), (28, 602)))
        + compass(defs, HINGE, NEEDLE_TIP, PENCIL_TIP) + shaving(defs)
        + slide_rule(defs, "translate(1090 -112)rotate(50)")
        + glass_solid(defs, "dodecahedron", dodecahedron(), (1412, 536), 88, 14, colors["boss"])
        + glass_solid(defs, "icosahedron", icosahedron(), (1476, 726), 62, 40, colors["shielded"])
        + glass_solid(defs, "tetrahedron", tetrahedron(), (1190, 806), 66, 200, colors["minion"]))
    return {"menuBackground": menu_image(content, defs.markup)}
