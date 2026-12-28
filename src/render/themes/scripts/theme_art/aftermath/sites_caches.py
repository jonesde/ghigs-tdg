"""The cache in its three states, and the supply drop. A cache is one olive footlocker that lies askew on a
broken piece of slab: strapped and locked, open with its lid beside it, or smashed with a card left in it."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, mix
from ..images import tile_image
from ..outline import star_points
from ..shading import UnitDefs, ink_line, lit_edges
from ..svg import Point
from . import palette
from .sites_parts import BONE, INK, STEEL, WORLD, slab, turned_shadow
from .towers_parts import BRASS, layered_line

OLIVE = Ramp(mix(palette.HAZARD, INK, 0.76), mix(palette.HAZARD, STEEL.shadow, 0.54),
             mix(palette.HAZARD, STEEL.mid, 0.5))
SADDLE = Ramp(palette.SCRAP_WOOD.shadow, mix(palette.RUST.shadow, palette.CANVAS.shadow, 0.55),
              palette.CANVAS.mid)
SPLINTER = Ramp(palette.SCRAP_WOOD.light, mix(palette.CANVAS.light, palette.HAZARD, 0.15), BONE.light)
HOLLOW = darken(INK, 0.5)
CLOSED_BOW = "M-3.2 .5V-3.4Q-3.2-6.6 0-6.6T3.2-3.4V.5"
LOCKER_TURN = -8


def cache_slab(defs: UnitDefs) -> str:
    return slab(defs, [(3, 6), (5, 4.2), (14, 4.6), (15, 5.2), (30.8, 4.2), (33.4, 6.8), (32.8, 16),
                       (33.6, 17.6), (33.2, 28), (30.4, 31.4), (21, 31), (19.6, 32), (6, 31.6),
                       (2.4, 28.4), (3, 19)],
                "M3 9 5.4 10M24 31 24.6 29M33 22 31 22.6", height=1.5)


def placed(outline: str, markup: str, place: Point, degrees: float, height: float) -> str:
    """A part drawn around the origin, turned, and the shadow it casts from this height."""
    turn = svg.rotate(degrees)
    return turned_shadow(outline, place, turn, height) + svg.group(markup, svg.translate(*place) + turn)


def locker_corners(half_width: float, half_depth: float) -> list[Point]:
    """The footlocker around the origin, with cut corners."""
    cut_width, cut_depth = half_width - 1.4, half_depth - 1.4
    return [(-cut_width, -half_depth), (cut_width, -half_depth), (half_width, -cut_depth),
            (half_width, cut_depth), (cut_width, half_depth), (-cut_width, half_depth),
            (-half_width, cut_depth), (-half_width, -cut_depth)]


def painted_plate(defs: UnitDefs, corners: Sequence[Point], **line: object) -> str:
    """Flat olive sheet with a beveled edge, for the lid, the rim of the box and the torn pieces."""
    paint = defs.linear("paint", (-12, -10), (12, 10), (
        (0, mix(OLIVE.mid, OLIVE.light, 0.55)), (0.5, OLIVE.mid), (1, mix(OLIVE.mid, OLIVE.shadow, 0.35))))
    return (svg.polygon(corners, paint, **line)
            + lit_edges(corners, mix(OLIVE.light, BONE.light, 0.45), OLIVE.shadow, 1.2))


def corner_plates(defs: UnitDefs, half_width: float, half_depth: float,
                  sides: Sequence[int] = (1, -1)) -> str:
    plate = defs.shape("corner", (
        svg.path("M0 0H4L0 4Z", STEEL.light, **ink_line(INK, 0.5))))
    return "".join(svg.use(plate, svg.translate(-across * half_width, -down * half_depth)
                           + svg.scale(across, down)) for across in sides for down in (1, -1))


def strap(defs: UnitDefs, half_depth: float, buckle_place: float | None = None) -> str:
    """Saddle leather over the lid and down both long sides."""
    leather = defs.linear("leather", (-1.7, 0), (1.7, 0), (
        (0, SADDLE.light), (0.3, SADDLE.mid), (1, SADDLE.shadow)))
    reach = half_depth + 0.7
    buckle = "" if buckle_place is None else layered_line(
        f"M-2.4 {svg.number(buckle_place)}h4.8v3.8h-4.8Z", (INK, 2), (STEEL.light, 1))
    return defs.shape("strap", (
        svg.rect(-0.8, 0.6 - reach, 3.5, 2 * reach - 1, "#000", opacity=0.35)
        + svg.rect(-1.7, -reach, 3.4, 2 * reach, leather, 0.5, **ink_line(INK, 0.6)) + buckle))


def lying_card(defs: UnitDefs, place: Point, degrees: float, size: float) -> str:
    """A bright card with a star, and its shadow, which turns with it, so keep the turn small."""
    paper = defs.linear("paper", (-5, -7), (5, 7), ((0, "#fff"), (0.55, "#fff6dc"), (1, BONE.light)))
    card = defs.shape("card", (
        svg.rect(-5, -6.2, 11.4, 14.2, "#000", 1.6, opacity=0.4)
        + svg.rect(-5.2, -7, 10.4, 14, paper, 1.2, **ink_line(INK, 0.8))
        + svg.polygon(star_points((0, 0), 4.1, 1.9, 5, -90), palette.HAZARD, **ink_line(INK, 0.5))))
    return svg.use(card, svg.translate(*place) + svg.rotate(degrees) + svg.scale(size))


def padlock(defs: UnitDefs, bow: str) -> str:
    """Lies flat, with its middle at the origin."""
    brass = defs.linear("brass", (-5, -1), (5, 8), (
        (0, BRASS.light), (0.25, "#fff3c0"), (0.35, BRASS.mid), (1, BRASS.shadow)))
    return defs.shape("lock", (
        layered_line(bow, (INK, 3.8), (STEEL.mid, 2.2), (palette.STEEL_HIGHLIGHT, 0.7))
        + svg.rect(-5, -0.6, 10, 8.2, brass, 1.6, **ink_line(INK, 0.8))
        + svg.path("M0 2.6h0", "none", stroke=INK, stroke_width=2.4)
        + svg.path("M0 3V5.2", "none", stroke=INK, stroke_width=1.1)))


def sealed() -> str:
    """From above: the closed lid of a footlocker, two straps across it, and a brass padlock that lies on a
    steel hasp in its middle. The olive plane, the dark straps and the yellow lock have to survive at 24
    pixels."""
    defs = UnitDefs(WORLD, "cache-sealed")
    half_width, half_depth = 13.1, 10
    corners = locker_corners(half_width, half_depth)
    outline = svg.polygon_path(corners)
    leather = strap(defs, half_depth, 3.4)
    plate = "M-7-2.6H7Q8-2.6 8-1.6V1.6Q8 2.6 7 2.6H-7Q-8 2.6-8 1.6V-1.6Q-8-2.6-7-2.6Z"
    steel = defs.linear("steel", (-8, -3), (8, 3), (
        (0, palette.STEEL_HIGHLIGHT), (0.5, STEEL.light), (1, STEEL.mid)))
    hasp = (svg.path(plate, "#000", opacity=0.35, transform=svg.translate(0.7, 0.9))
            + svg.path(plate, steel, **ink_line(INK, 0.6)))
    lid = (painted_plate(defs, corners, **ink_line(INK, 0.8)) + corner_plates(defs, half_width, half_depth)
           + "".join(svg.use(leather, svg.translate(side)) for side in (-8.4, 8.4)) + hasp)
    lock_place, turn = (18, 17), svg.rotate(32) + svg.scale(0.88)
    shadow = svg.group(
        svg.rect(-5.6, -1.2, 11.2, 9.4, "#000", 2)
        + svg.path(CLOSED_BOW, "none", stroke="#000", stroke_width=3.4),
        svg.translate(lock_place[0] + 1, lock_place[1] + 1.4) + turn, opacity=0.42)
    return tile_image(cache_slab(defs) + placed(outline, lid, (17.8, 17.8), LOCKER_TURN, 2.4) + shadow
                      + svg.use(padlock(defs, CLOSED_BOW), svg.translate(*lock_place) + turn), defs.markup)


def unlocked() -> str:
    """From above: the open box with three cards flat on its floor, and the lid beside it to the south-east,
    partly under the box. The bright cards in the dark box have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "cache-unlocked")
    half_width, half_depth = 12, 9.2
    corners = locker_corners(half_width, half_depth)
    outline = "M-11.6-8.8H11.6V8.8H-11.6Z"
    leather = strap(defs, half_depth)
    plate = svg.use(defs.shape("plate", painted_plate(defs, corners, **ink_line(INK, 0.8))))
    lid = (plate + corner_plates(defs, half_width, half_depth, (-1,))
           + "".join(svg.use(leather, svg.translate(side)) for side in (-7.4, 7.4)))
    floor = defs.radial("floor", (0, 0), 11, (
        (0, palette.HAZARD), (0.7, mix(palette.HAZARD, palette.RUST.light, 0.6)), (1, palette.RUST.mid)))
    box = (plate
           + svg.path("M-10-7.2H10V7.2H-10Z", floor, stroke=INK, stroke_width=1.2)
           + svg.path("M-9.4-6.6H9.4L8.6-5.6H-8.4V5.8L-9.4 6.6Z", HOLLOW)
           + svg.path("M9.4-6.6V6.6H-9.4L-8.4 5.8H8.6V-5.6Z", palette.SCRAP_WOOD.light))
    cards = "".join(lying_card(defs, *card) for card in (
        ((-4.9, 1), -13, 0.7), ((5.1, 0.8), 14, 0.7), ((0.2, 0.7), -2, 0.8)))
    wall_shadow = svg.path("M-10-7.2H10L8.8-4.6H-7.6V6.6L-10 7.2Z", "#000", opacity=0.3)
    turn = svg.rotate(24) + svg.scale(0.6)
    lock = turned_shadow("M-5-.6H5V7.6H-5Z", (21.8, 28), turn, 1.2) + svg.use(
        padlock(defs, "M3.2 .5V-3.4Q3.2-6.6 6-6.6T8.8-3.4V-2"), svg.translate(21.8, 28) + turn)
    return tile_image(
        cache_slab(defs) + placed(outline, lid, (21.6, 22.4), 9, 1)
        + placed(outline, box + cards + wall_shadow, (14.6, 13.9), LOCKER_TURN, 2.2) + lock, defs.markup)


def torn_piece(defs: UnitDefs, painted: Sequence[Point], wood: Sequence[Point], extra: str = "") -> str:
    """A piece of the box: raw wood where it broke, and the olive paint that ends before the splinters."""
    return (svg.polygon(wood, SPLINTER.mid, **ink_line(INK, 0.8))
            + painted_plate(defs, painted) + extra)


def broken() -> str:
    """From above: the east half of the footlocker is torn off. One half of the lid lies askew over the gap,
    a smaller piece has slid off to the south-west, and one card lies in the black box. The black hole with
    the bright card and the splintered edge have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "cache-broken")
    box = [(-11, -10), (4.4, -10), (9.4, -8.4), (5.6, -7.6), (9, 7.6), (6.4, 8.4), (2.4, 10), (-11, 10),
           (-12.4, 8.6), (-12.4, -8.6)]
    rim = [(-11, -10), (3, -10), (5.4, -7.9), (-10.3, -7.9), (-10.3, 7.9), (0.8, 7.9), (2.2, 10),
           (-11, 10), (-12.4, 8.6), (-12.4, -8.6)]
    remains = (svg.polygon(box, SPLINTER.mid, **ink_line(INK, 0.8))
               + svg.path("M-10.3-7.9H5.6L9 7.9H-10.3Z", HOLLOW)
               + svg.polygon(rim, OLIVE.mid, stroke=INK, stroke_width=0.6)
               + svg.path("M-11.6 8V-8.4L-10.8-9.2H3", "none", stroke=OLIVE.light, stroke_width=0.9)
               + corner_plates(defs, 12.4, 10, (1,)))
    half = [(-2.4, -9.8), (5.4, -9.8), (5.4, 9.8), (-2.6, 9.8), (-0.8, 6.6), (-3.4, 3.8), (-1, 0.8),
            (-2.6, -3), (-0.2, -5.8)]
    half_wood = [(-4.6, -9.8), (5.4, -9.8), (5.4, 9.8), (-6.2, 9.8), (-2.8, 7.2), (-4, 5), (-8.8, 3.2),
                 (-2.8, 0.8), (-5.6, -2.6), (-1.8, -5.4)]
    east = placed(svg.polygon_path(half_wood),
                  torn_piece(defs, half, half_wood, corner_plates(defs, 5.4, 9.8, (-1,))),
                  (26.6, 18.6), 13, 1.8)
    scrap = [(-6, -4), (2.4, -4), (0.6, -1.4), (2, 1), (-0.4, 4), (-6, 4)]
    scrap_wood = [(-6, -4), (6.4, -4), (2.6, -1.6), (4.4, 0), (9, 1.6), (2, 2.4), (2.6, 4), (-6, 4)]
    west = placed(svg.polygon_path(scrap_wood), torn_piece(defs, scrap, scrap_wood), (9, 28.2), 14, 1.2)
    return tile_image(
        cache_slab(defs) + placed(svg.polygon_path(box), remains, (15.4, 15.6), LOCKER_TURN, 1.8)
        + lying_card(defs, (13.4, 15), -14, 0.92) + east + west, defs.markup)


def supply_drop() -> str:
    """From above: a big wooden crate that has come down on the edge of its own parachute, a patched canopy of
    sand and olive canvas that spreads to the south-east. The pale crate and the gores around the vent have
    to survive at 24 pixels, and all ink stays inside the pulsing diamond of the renderer."""
    defs = UnitDefs(WORLD, "supply-drop")
    canvas = Ramp(palette.CANVAS.light, mix(palette.CANVAS.light, BONE.light, 0.5), BONE.light)
    faded_olive = Ramp(OLIVE.shadow, OLIVE.mid, mix(OLIVE.mid, OLIVE.light, 0.6))
    yellow = Ramp(BRASS.mid, palette.HAZARD, mix(palette.HAZARD, BONE.light, 0.5))
    # Drawn along the south-east side of the diamond: X points to the south-east, Y to the south-west.
    vent: Point = (0.6, -0.6)
    hem: list[Point] = [(7.7, -4.2), (7.2, 5.2), (1.8, 11.4), (-6, 9), (-7, 0), (-5.4, -9.4), (2.2, -11.6)]
    names = ("sand", "olive", "sand", "olive", "sand", "olive", "yellow")
    paints = {name: defs.radial(name, vent, 12.6, (
        (0.08, ramp.shadow), (0.35, ramp.mid), (0.75, ramp.light), (1, ramp.mid)))
        for name, ramp in (("sand", canvas), ("olive", faded_olive), ("yellow", yellow))}
    outline, panels, folds = f"M{svg.numbers(hem[0])}", "", ""
    for index, name in enumerate(names):
        first, last = hem[index], hem[(index + 1) % len(hem)]
        bulge = 0.7 * (first[0] + last[0]), 0.7 * (first[1] + last[1])
        lobe = f"Q{svg.numbers((*bulge, *last))}"
        outline += lobe
        panels += svg.path(f"M{svg.numbers(vent)}L{svg.numbers(first)}{lobe}Z", paints[name], stroke=INK,
                           stroke_width=0.6)
        crest = [(start + 2 * middle + end) / 4 for start, middle, end in zip(first, bulge, last)]
        pull = [(middle + end) / 2 for middle, end in zip(bulge, last)]
        folds += f"M{svg.numbers(vent)}L{svg.numbers(crest)}Q{svg.numbers((*pull, *last))}Z"
    patch = (svg.path("M3.8.4 6.4-1.7 8.4.9 6.1 3.1Z", palette.RUST.light, stroke=INK, stroke_width=0.5)
             + svg.path("M4.7-1.2 5.5-.1M7-.8 7.9-1.4M6.9 1.5 7.7 2.4M5.4 1.4 4.5 2.1", "none",
                        stroke=palette.SCRAP_WOOD.shadow, stroke_width=0.4))
    canopy = (svg.path(outline + "Z", INK, **ink_line(INK, 0.9)) + panels
              + svg.path(folds, INK, opacity=0.16) + patch
              + svg.circle(*vent, 1.2, INK, stroke=canvas.mid, stroke_width=0.8))
    cords = layered_line("M-13-5.6-5.4-9.4M-6-5.6 2.2-11.6M-13 5.6-6 9M-6 5.6 1.8 11.4", (INK, 1.6),
                         (BONE.light, 0.8))

    half = 6.4
    wood = Ramp(palette.SCRAP_WOOD.light, mix(mix(palette.CANVAS.light, palette.CANVAS.mid, 0.45),
                                              palette.HAZARD, 0.15),
                mix(palette.CANVAS.light, BONE.light, 0.3))
    board = defs.linear("board", (-half, 0), (half, 0), (
        (0, wood.light), (0.5, wood.mid), (1, wood.shadow)))
    square = "M-6.4-6.4H6.4V6.4H-6.4Z"
    # Three boards, held together by two battens that lie across them.
    crate = (svg.path(square, mix(wood.shadow, wood.mid, 0.35), **ink_line(INK, 0.9))
             + svg.path("M-6.4-2.1H6.4M-6.4 2.1H6.4", "none", stroke=palette.SCRAP_WOOD.shadow,
                        stroke_width=0.7)
             + svg.path("M-5.9 5.9V-5.9", "none", stroke=wood.light, stroke_width=0.9)
             + svg.path("M-5.3-6.4H-2.2V6.4H-5.3ZM2.2-6.4H5.3V6.4H2.2Z", board, stroke=INK, stroke_width=0.7)
             + svg.path("M-6.4-6.4H-1.6L-6.4-1.6ZM6.4 6.4H1.6L6.4 1.6Z", palette.HAZARD, stroke=INK,
                        stroke_width=0.7))
    return tile_image(
        placed(outline + "Z", canopy + cords, (21.3, 21.3), 45, 1)
        + placed(square, crate, (13.4, 13.4), 41, 1.8), defs.markup)
