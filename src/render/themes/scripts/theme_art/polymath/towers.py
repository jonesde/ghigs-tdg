"""Towers of Polymath: drafting instruments on slate pads with a pale rim."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..frames import tower_record
from ..outline import inset_outline, polar, regular_polygon, symmetric_outline
from ..shading import UnitDefs, edged_rect, ink_line, lit_edges
from ..svg import Point
from . import palette

INK = palette.INK
STEEL = palette.STEEL
PAD_CENTER: Point = (18, 18)
PAD_RIM_WIDTH = 1.7
# The apothem of this octagon ends where a muzzle at x = 15 ends, so every muzzle cuts the rim.
OCTAGON_PAD_RADIUS = 17.4


def accent_ramp(color: str) -> Ramp:
    """The declared color of a tower as enamel. The shadow turns toward red-brown, not black."""
    return Ramp(mix(color, "#7a2410", 0.55), color, lighten(color, 0.38))


def slate_pad(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """The pad under every turret: a pale rim that stands above a sunken slate plate, lit from the
    north-west. `corners` is the border between ink and rim."""
    slate, rim_stone = palette.SLATE, palette.LIMESTONE
    plate_corners = inset_outline(corners, PAD_RIM_WIDTH)
    plate = defs.linear("pad-plate", (4, 4), (32, 32), (
        (0, lighten(slate.light, 0.08)), (0.5, mix(slate.mid, slate.light, 0.6)), (1, slate.mid)))
    rim = (svg.polygon(corners, palette.SLATE_RIM, **ink_line(INK, 0.9))
           + lit_edges(corners, rim_stone.light, rim_stone.shadow, 0.65))
    surface = svg.polygon(plate_corners, plate, stroke=INK, stroke_width=0.5)
    # The rim shades the plate along its north-west edges, so this bevel is the reverse of a raised
    # one.
    return rim + surface + lit_edges(plate_corners, slate.shadow, lighten(slate.light, 0.12), 0.7)


def graduated_ring(defs: UnitDefs, radius: float, width: float, tick_count: int) -> str:
    """The brass slewing ring of a mount, divided like a protractor, around a dark well."""
    brass, slate = palette.BRASS, palette.SLATE
    # The ring shades the well, so its lit part is the south-east.
    ring_paint = defs.linear("ring", (8, 8), (28, 28), (
        (0, mix(brass.mid, brass.light, 0.55)), (0.4, brass.mid),
        (1, mix(brass.mid, brass.shadow, 0.7))))
    outer_radius, inner_radius = radius + width / 2, radius - width / 2
    ticks = ""
    for index in range(tick_count):
        degrees, is_long = 360 * index / tick_count, index % 6 == 0
        start = polar(outer_radius - (width - 0.5 if is_long else width * 0.5), degrees, PAD_CENTER)
        ticks += svg.polygon_path([start, polar(outer_radius, degrees, PAD_CENTER)], closed=False)
    well = defs.linear("well", (10, 10), (26, 26), (
        (0, slate.mid), (1, lighten(slate.light, 0.12))))
    return (svg.circle(*PAD_CENTER, radius, "none", stroke=INK, stroke_width=width + 1)
            + svg.circle(*PAD_CENTER, radius, "none", stroke=ring_paint, stroke_width=width)
            + svg.path(ticks, "none", stroke=mix(brass.shadow, INK, 0.7), stroke_width=0.45)
            + svg.circle(*PAD_CENTER, inner_radius - 0.2, well))


def boxes_path(boxes: Iterable[tuple[float, float, float, float]]) -> str:
    """Rectangles (x, y, width, height) as one path, which is shorter than one element each."""
    return "".join(f"M{svg.numbers((left, top))}h{svg.number(width)}v{svg.number(height)}"
                   f"h{svg.number(-width)}z" for left, top, width, height in boxes)


def five_pip_die(defs: UnitDefs, enamel: Ramp, side: float) -> str:
    """Id of a die seen from above, centered on the origin: a flat face between rounded edges."""
    half, bevel = side / 2, side * 0.1
    spread, pip_radius = side * 0.245, side * 0.118
    pips = svg.circle(0, 0, pip_radius, None) + "".join(
        svg.circle(side_x * spread, side_y * spread, pip_radius, None)
        for side_x in (1, -1) for side_y in (1, -1))
    edge = mix(enamel.mid, enamel.shadow, 0.62)
    face = defs.radial("die-face", (0, 0), side * 0.6, (
        (0, mix(enamel.mid, enamel.light, 0.35)), (0.55, enamel.mid),
        (1, mix(enamel.mid, enamel.shadow, 0.2))))
    return defs.shape("die", (
        svg.rect(-half, -half, side, side, edge, side * 0.24, **ink_line(INK, 0.8))
        + svg.rect(-half + bevel, -half + bevel, side - 2 * bevel, side - 2 * bevel, face,
                   side * 0.17, stroke=enamel.light, stroke_width=0.45)
        + svg.group(pips, None, fill=mix(enamel.shadow, INK, 0.82))))


def histogram_bars(defs: UnitDefs, base_x: float, unit_length: float) -> str:
    """Id of five ivory bars that rise from a steel base line toward the front. Their ends trace the
    bell curve, and the peak pushes the part in front of it."""
    ivory, counts, pitch, bar_height = palette.IVORY, (1, 2, 3, 2, 1), 3.5, 2.5
    bars = [(base_x, pitch * (index - 2) - bar_height / 2, count * unit_length, bar_height)
            for index, count in enumerate(counts)]
    marks = "".join(f"M{svg.numbers((base_x + unit_length * step, bar[1] + 0.15))}"
                    f"v{svg.number(bar_height - 0.3)}"
                    for bar, count in zip(bars, counts) for step in range(1, count))
    # The bars next to the peak stand higher than the outer ones.
    bar_paint = defs.height_barrel("bars", Ramp(ivory.mid, mix(ivory.mid, ivory.light, 0.6),
                                                lighten(ivory.light, 0.35)), pitch * 2.6)
    base_line = edged_rect((base_x - 2.4, -8.3), (2.4, 16.6),
                           defs.height_axle("base-line", STEEL, base_x - 1.2, 1.5), INK, STEEL.light,
                           0.7, 0.85, 0.35)
    return defs.shape("bell", (
        svg.path(boxes_path(bars), INK, stroke=INK, stroke_width=1.8)
        + svg.path(boxes_path(bars), bar_paint)
        + svg.path(marks, "none", stroke=ivory.shadow, stroke_width=0.45) + base_line))


def stochastic_distribution() -> dict[str, Any]:
    """An open steel cradle that throws a die, with a histogram behind it that takes the recoil."""
    defs, color = UnitDefs("polymath", "cannon"), palette.TOWER_COLORS["cannon"]
    enamel = accent_ramp(color)
    mount = (slate_pad(defs, regular_polygon(PAD_CENTER, OCTAGON_PAD_RADIUS, 8, 22.5))
             + graduated_ring(defs, 11.9, 2.7, 24))

    die_x = 6.2
    die = five_pip_die(defs, enamel, 10)
    bell = histogram_bars(defs, base_x=-9.9, unit_length=2.85)

    floor_outline = symmetric_outline([(14.9, -2.6), (13.6, -4.8), (0, -4.8)])
    wall_side = [(13.4, -6.1), (11.3, -8.5), (2.6, -8.5), (-0.5, -7.1), (-1.6, -4.6)]
    bore_side = [(0.6, -4.1), (1.6, -5.4), (13.4, -5.4)]
    wall = [*symmetric_outline(wall_side), *reversed(symmetric_outline(bore_side[::-1]))]
    graduation = "".join(
        f"M{svg.numbers((2.4 + 1.4 * index, side * 5.9))}v{svg.number(side * (0.8 if index % 3 else 1.5))}"
        for side in (1, -1) for index in range(7))
    cradle = defs.shape("cradle", (
        svg.polygon(floor_outline, STEEL.light, **ink_line(INK, 0.9))
        + svg.polygon(inset_outline(floor_outline, 0.7), darken(STEEL.shadow, 0.45))
        + svg.polygon(wall, STEEL.shadow, **ink_line(INK, 0.9))
        + svg.polygon(inset_outline(wall, 0.35), STEEL.mid)
        + svg.polygon(inset_outline(wall, 0.8), lighten(STEEL.light, 0.15))
        + svg.path(graduation, "none", stroke=STEEL.shadow, stroke_width=0.35)))

    flames = "".join(
        svg.polygon(symmetric_outline(points), paint) for paint, points in (
            (color, [(15.9, 0), (13, -1.9), (14.9, -5.4), (10.2, -4.7), (9.4, -7.6), (5.4, -5),
                     (0.6, -5.2), (-1.4, -2)]),
            ("#ffd27a", [(14.2, 0), (11.3, -1.6), (11.8, -3.8), (7.4, -3.5), (2, -3.6),
                         (0.2, -1.4)]),
            (palette.CHALK, [(11.8, 0), (8.4, -2.1), (3.6, -2.3), (1.6, -0.9)])))

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -2.4, "settle": -0.9}[state]
        load = {"rest": svg.use(die, svg.translate(die_x)), "discharge": flames,
                "settle": svg.use(die, svg.translate(die_x) + "rotate(45)" + svg.scale(0.7))}[state]
        return svg.use(bell) + svg.use(cradle, svg.translate(recoil) if recoil else None) + load

    return tower_record(defs, color, mount, turret, shot=svg.use(die, svg.scale(2.3)))


TOWERS = {
    "cannon": stochastic_distribution,
}


def build() -> dict[str, Any] | None:
    return {"towers": {tower_id: draw() for tower_id, draw in TOWERS.items()}}
