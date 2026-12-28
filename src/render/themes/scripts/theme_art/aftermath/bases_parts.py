"""Pads, planks, timber and lights that the bases of this world share. A base never rotates, so all of it
is lit from the north-west."""

from __future__ import annotations

from collections.abc import Sequence
from random import Random

from .. import svg
from ..color import Ramp, mix
from ..images import base_image
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from . import palette
from .towers_parts import layered_line

WORLD = "aftermath"
INK = palette.INK
PAD_RADIUS = 10
CENTER: Point = (54, 54)
PAD_CENTERS: tuple[Point, ...] = tuple(
    (center_x, center_y) for center_y in (18, 54, 90) for center_x in (18, 54, 90)
    if (center_x, center_y) != CENTER)
# Swaps x and y, so a part lit from the north-west stays lit from there.
TRANSPOSED = "rotate(90)scale(1 -1)"
# Only longer boards show a line of their grain, so that the floor stays calm.
MINIMUM_GRAIN_BOARD = 40


def ink(width: float) -> dict[str, object]:
    """`ink_line` of the shared toolkit, without the paint order: `finished_base` sets it for all parts."""
    return {"stroke": INK, "stroke_width": width * 2}


def cast_shadow(path_data: str, height: float, shade: str = "#0006", turn: str = "") -> str:
    """The shadow a part throws to the south-east. `turn` is the transform of the part itself."""
    offset = svg.translate(SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height)
    return svg.path(path_data, shade, transform=offset + turn)


def swept_outline(corners: Sequence[Point], height: float) -> list[Point]:
    """The ground shadow of an upright part: the convex outline around its foot and the same foot moved to
    the south-east, so that the shadow hangs together with the part."""
    offset_x, offset_y = SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height
    points = sorted([*corners, *((across + offset_x, along + offset_y) for across, along in corners)])

    def half_outline(ordered: Sequence[Point]) -> list[Point]:
        outline: list[Point] = []
        for point in ordered:
            while len(outline) > 1 and turns_inward(outline[-2], outline[-1], point):
                outline.pop()
            outline.append(point)
        return outline[:-1]

    return half_outline(points) + half_outline(points[::-1])


def turns_inward(start: Point, corner: Point, end: Point) -> bool:
    return ((corner[0] - start[0]) * (end[1] - start[1])
            <= (corner[1] - start[1]) * (end[0] - start[0]))


def finished_base(content: str, defs: UnitDefs) -> str:
    """Every part strokes first and fills then, so strokes stand outside of what they outline."""
    return base_image(svg.group(content, None, paint_order="stroke"), defs.markup)


def sentry_pads(defs: UnitDefs) -> str:
    """Eight round plates in the bone-edged steel of the tower mounts. Four bolts and the socket in the middle
    make a pad without a sentry look finished. All of it stays nearly one tone."""
    groove = mix(palette.MOUNT_PLATE, "#000000", 0.4)
    raised = mix(palette.MOUNT_PLATE, palette.STEEL.mid, 0.42)
    plate = defs.linear("plate", (-7, -7), (7, 7), (
        (0, mix(palette.MOUNT_PLATE, palette.STEEL.mid, 0.3)), (0.6, palette.MOUNT_PLATE),
        (1, mix(palette.MOUNT_PLATE, "#000000", 0.15))))
    bolts = "M-5.3-5.3h0M5.3-5.3h0M-5.3 5.3h0M5.3 5.3h0"
    pad = defs.shape("sentry", (
        svg.circle(1, 1.3, PAD_RADIUS + 0.7, "#0006")
        + svg.circle(0, 0, PAD_RADIUS - 0.6, plate, stroke=INK, stroke_width=2.6)
        + svg.circle(0, 0, PAD_RADIUS - 0.6, "none", stroke=palette.MOUNT_EDGE, stroke_width=1.2)
        + layered_line(bolts, (groove, 2.3), (raised, 1.3))
        + svg.circle(0, 0, 2.6, groove, stroke=raised, stroke_width=1.1)))
    return "".join(svg.use(pad, svg.translate(*center)) for center in PAD_CENTERS)


def glow(defs: UnitDefs, center: Point, size: float) -> str:
    """Warm light on whatever lies below. `size` is the radius in units of 10."""
    light = defs.radial("glow", (0, 0), 10, ((0, "#ffd673", 0.75), (0.4, "#ffab3a", 0.4), (1, "#ff8a1e", 0)))
    return svg.use(defs.shape("light", svg.circle(0, 0, 10, light)),
                   svg.translate(*center) + svg.scale(size))


def plank_floor(defs: UnitDefs, source: Random, wood: Ramp, top: float, width: float,
                rows: Sequence[Point], lengths: Point) -> str:
    """Boards that lie along X, one row for each (left, right) in `rows`: one repeated gradient for the
    joints between the rows, and tones, ends and nails for single boards."""
    joint = mix(wood.shadow, INK, 0.5)
    boards = defs.linear("planks", (0, top), (0, top + width), (
        (0, joint), (0.07, joint), (0.1, wood.light), (0.24, wood.mid), (0.8, wood.mid),
        (1, mix(wood.mid, wood.shadow, 0.7))), spread="repeat")
    dark = light = ends = grain = ""
    height = svg.number(width - 0.5, 1)
    for index, (left, right) in enumerate(rows):
        board_top = top + index * width
        end = left - source.uniform(0, lengths[0])
        while end < right:
            start, end = max(end, left), end + source.uniform(*lengths)
            if end < left + 5:
                continue
            if end > right - 5:
                end = right
            shape = (f"M{svg.numbers((start, board_top + 0.4), 1)}H{svg.number(end, 1)}v{height}"
                     f"H{svg.number(start, 1)}Z")
            tone = source.random()
            if tone < 0.36:
                dark += shape
            elif tone > 0.68:
                light += shape
            if start > left:
                ends += f"M{svg.numbers((start, board_top + 0.4), 1)}v{height}"
            if end - start > MINIMUM_GRAIN_BOARD:
                line_start = (start + source.uniform(2.5, 6), board_top + width * source.choice((0.42, 0.62)))
                bend = (3, source.choice((-0.9, 0.9)), source.uniform(6, 11), 0)
                grain += f"M{svg.numbers(line_start, 1)}q{svg.numbers(bend, 1)}"
    end_lines = defs.shape("board-ends", svg.path(ends, "none", 1))
    # Dashes without a length are round dots: two nails beside every end.
    nails = "".join(svg.use(end_lines, svg.translate(side, width * 0.23), stroke=joint, stroke_width=0.65,
                            stroke_dasharray=f"0 {svg.number(width * 0.48)}") for side in (-1.1, 1.1))
    return (svg.use(row_outline(defs, top, width, rows), None, fill=boards)
            + svg.path(dark, wood.shadow, 1, opacity=0.38) + svg.path(light, wood.light, 1, opacity=0.3)
            + svg.path(grain, "none", 1, stroke=mix(joint, wood.mid, 0.4), stroke_width=0.35)
            + svg.use(end_lines, None, stroke=joint, stroke_width=0.6) + nails)


def row_outline(defs: UnitDefs, top: float, width: float, rows: Sequence[Point]) -> str:
    """The shape around all rows of a floor, with a step wherever one board is longer than the next."""
    left_side, right_side = [], []
    for index, (left, right) in enumerate(rows):
        for height in (top + index * width, top + (index + 1) * width):
            left_side.append((left, height))
            right_side.append((right, height))
    return defs.shape("floor", svg.polygon(right_side + left_side[::-1], None, 1))
