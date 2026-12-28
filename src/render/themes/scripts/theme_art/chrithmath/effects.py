"""Candy chips that fly off every hit, and the clip of a toy that bursts into its stuffing."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any, NamedTuple

from .. import svg
from ..color import mix
from ..frames import effects_record
from ..outline import inset_outline, polar, rounded_path, seeded_random, star_points
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK, ICING, TIN, GOLD = palette.INK, palette.ICING, palette.TIN, palette.GOLD

# The renderer multiplies a chip with a color, so its own tones are neutral.
CHIP_LIGHT, CHIP_BODY, CHIP_SHADE, CHIP_LINE = "#ffffff", "#e0e0e0", "#8c8c8c", "#595959"

DEATH_SECONDS = 0.4


def build() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "effects")
    chips = [sugar_cube(), jimmie(), peppermint(), star()]
    return {"effects": effects_record(defs, chips, death_frames(defs), DEATH_SECONDS)}


# Chips

def sugar_cube() -> str:
    """A pressed cube: sharp corners, one of them crumbled, four beveled sides and loose crystals on top."""
    block = [(-11.3, -11.3), (11.3, -11.3), (11.3, 7.6), (9.4, 8.4), (8.6, 11.3), (-11.3, 11.3)]
    top = [(-7.6, -7.6), (7.6, -7.6), (7.6, 5), (5, 7.6), (-7.6, 7.6)]
    west_side = [block[0], top[0], top[4], block[5]]
    east_side = [block[1], top[1], top[2], block[2]]
    grains = "M-4.2-4.4l1.2.5M2.6-3.4l.7 1M-.6.4l1-.7M-4.6 3.8l.6-1M3.4 3h0M-.4 5h0M5.2-5.4h0"
    return (svg.polygon(block, CHIP_BODY, **ink_line(CHIP_LINE, 1.6))
            + svg.path(svg.polygon_path(west_side) + svg.polygon_path(east_side), "#bdbdbd")
            + svg.polygon(top, CHIP_LIGHT) + svg.path(grains, None, stroke="#b4b4b4", stroke_width=1.5))


def jimmie() -> str:
    line = "M-10.2 0H10.2"
    return (svg.path(line, None, stroke=CHIP_LINE, stroke_width=9.2)
            + svg.path(line, None, stroke="#c4c4c4", stroke_width=6)
            + svg.path("M-9.6 0H9.6", None, stroke=CHIP_LIGHT, stroke_width=3))


def peppermint() -> str:
    """Four broad blades, so that the swirl is still there on a chip of a few pixels."""
    radius, blades = 12.4, ""
    for index in range(4):
        rim_start, rim_end = polar(radius, 90 * index), polar(radius, 90 * index + 32)
        blades += (f"M0 0Q{svg.numbers((*polar(7, 90 * index - 40), *rim_start))}"
                   f"A{radius} {radius} 0 0 1 {svg.numbers(rim_end)}"
                   f"Q{svg.numbers((*polar(7, 90 * index - 2), 0, 0))}Z")
    return svg.circle(0, 0, radius, CHIP_LIGHT, **ink_line(CHIP_LINE, 1.3)) + svg.path(blades, CHIP_SHADE)


def star() -> str:
    points = star_points((0, 0), 14, 6.8, 4)
    return (svg.polygon(points, "#c4c4c4", **ink_line(CHIP_LINE, 1.5))
            + svg.polygon(star_points((0, 0), 11, 5.4, 4), CHIP_LIGHT))


# Death

class Stage(NamedTuple):
    """One frame of the clip: how far the stuffing is out, how large and how solid it is, and the same for the
    parts of the toy. `spring_stretch` makes the spring shorter or longer. `flash` is how bright the burst is."""

    reach: float
    size: float
    solidity: float
    part_reach: float
    part_size: float
    spring_stretch: float = 1
    flash: float = 0


class Tuft(NamedTuple):
    """One flake of stuffing: its direction, its size, how far it flies, and its shape."""

    degrees: float
    size: float
    travel: float
    shape: str


STAGES = (Stage(2.4, 0.7, 1, 4.8, 0.66, 0.6, 1), Stage(4.6, 0.86, 1, 8.6, 0.82, 0.85, 0.85),
          Stage(6.4, 0.86, 1, 12, 0.84, 1.1), Stage(7.8, 0.74, 1, 14.2, 0.74), Stage(9.2, 0.6, 0.95, 15.6, 0.6),
          Stage(10.5, 0.46, 0.85, 16.6, 0.44), Stage(11.6, 0.32, 0.7, 0, 0))
WOOL_LINE = mix(TIN.shadow, "#3c4666", 0.6)
WOOL_SHADE = "#a3aec6"
SPRING_HEADING, BUTTON_HEADING, GEAR_HEADING = -38, 218, 54


def scallops(points: Sequence[Point]) -> str:
    """Path data of a line that bulges outward between the points."""
    path_data = f"M{svg.numbers(points[0])}"
    for start, end in zip(points, points[1:]):
        bulge = svg.number(math.dist(start, end) * 0.56)
        path_data += f"A{bulge} {bulge} 0 0 1 {svg.numbers(end)}"
    return path_data


def cotton(defs: UnitDefs, name: str, outline: str, curls: str) -> str:
    """The id of a piece of cotton wool. The rim is cool and low, the middle bright and high."""
    piece = defs.shape(name + "-line", svg.path(outline, None, 1))
    return defs.shape(name, svg.use(piece, fill=WOOL_SHADE, **ink_line(WOOL_LINE, 0.8))
                      + svg.use(piece, "scale(.86 .8)", fill=mix(ICING.light, "#ffffff", 0.5))
                      + svg.path(curls, "none", 1, stroke=mix(WOOL_SHADE, "#ffffff", 0.25), stroke_width=0.7))


def wool_tuft(defs: UnitDefs, name: str, crown: list[Point]) -> str:
    """A flake that trails a curled wisp toward -X. Its soft head bulges between the points of `crown`."""
    return cotton(defs, name, scallops(crown) + f"C-5.6 3.4-8.8 2-9.6-1.6-7.6.2-6-.4{svg.numbers(crown[0])}Z",
                  "M-1.6 1C-2.6-1.8 1.4-2.6 2 -.2M3 2.2C4.4 1.6 4.8.2 4.2-1M-6.6.8C-5 1.5-3.8 1.3-2.8.6")


def wool_ball(defs: UnitDefs) -> str:
    """The middle of the stuffing: a round piece with seven uneven bulges."""
    rim = [polar(reach, degrees) for reach, degrees in (
        (5.2, 0), (4.8, 58), (5.4, 104), (4.9, 160), (5.3, 204), (4.8, 262), (5.3, 306), (5.2, 360))]
    return cotton(defs, "ball", scallops(rim) + "Z",
                  "M-3.2.6C-3.2-1.8-.8-2.8.8-1.6M.2 1.2C1.8 2 3.6.8 3.2-1.2M-1.8 3.2C-.8 4 .8 4 1.8 3.4")


def loose_spring(defs: UnitDefs) -> str:
    """The id of a steel spring that lies on its side: four thick windings, the upper half of each bright."""
    turns = [-6 + 3.6 * index for index in range(4)]
    front = "".join(f"M{svg.number(left)}-3.2L{svg.number(left + 1.4)} 3.2" for left in turns)
    back = "".join(f"M{svg.number(left + 1.4)} 3.2L{svg.number(left + 3.6)}-3.2" for left in turns[:-1])
    return defs.shape("spring", svg.path(back + front, None, stroke=INK, stroke_width=3)
                      + svg.path(back, None, stroke=TIN.shadow, stroke_width=1.4)
                      + svg.path(front, None, stroke=TIN.mid, stroke_width=1.7)
                      + svg.path(front, None, stroke="#ffffff", stroke_width=0.6))


def coat_button(defs: UnitDefs) -> str:
    green = palette.FIR
    return defs.shape("button", svg.circle(0, 0, 3.4, green.light, **ink_line(INK, 0.8))
                      + svg.circle(0, 0, 2.3, green.mid)
                      + svg.path("M-.9 0h0M.9 0h0", None, stroke=INK, stroke_width=1.1))


def brass_gear(defs: UnitDefs) -> str:
    return defs.shape("gear", svg.polygon(star_points((0, 0), 4.3, 3, 8), GOLD.mid, **ink_line(INK, 0.8))
                      + svg.circle(0, 0, 2.2, GOLD.light) + svg.circle(0, 0, 1, INK))


def rip_burst(defs: UnitDefs) -> str:
    """The id of the flash of the seam that gives way: eight broad soft rays."""
    random_source, points = seeded_random(WORLD, "burst"), []
    for index in range(8):
        degrees = 45 * index + random_source.uniform(-6, 6)
        points += [polar(random_source.uniform(13, 15), degrees), polar(8.2, degrees + 22.5)]
    return defs.shape("burst", svg.path(rounded_path(points, 2.4), GOLD.light, stroke=GOLD.mid, stroke_width=0.9)
                      + svg.path(rounded_path(inset_outline(points, 2.2), 2), "#fffdf2"))


def stuffing(defs: UnitDefs) -> list[Tuft]:
    """Seven flakes at uneven distances all around, and a ball that stays in the middle on top of them."""
    large = wool_tuft(defs, "tuft-a", [(-3.6, -2.6), (0.6, -4.2), (5, -2.6), (5.6, 1.8), (1.4, 4), (-3, 3)])
    small = wool_tuft(defs, "tuft-b", [(-3.2, -1.8), (2, -3.2), (5.2, 0.4), (1.6, 3), (-2.6, 2.4)])
    return [Tuft(-90, 1.12, 0.98, small), Tuft(-37, 0.98, 0.84, large), Tuft(12, 1.1, 1.06, small),
            Tuft(61, 0.85, 0.86, large), Tuft(108, 1, 1, large), Tuft(161, 1.12, 0.88, small),
            Tuft(212, 0.95, 1.04, large), Tuft(330, 1.05, 0.12, wool_ball(defs))]


def death_frames(defs: UnitDefs) -> list[str]:
    """The seam gives way, stuffing swells out and drifts apart, and a spring, a button and a gear fly farther."""
    tufts, burst = stuffing(defs), rip_burst(defs)
    spring, button, gear = loose_spring(defs), coat_button(defs), brass_gear(defs)

    def flying(shape: str, reach: float, heading: float, turn: float, *size: float) -> str:
        return svg.use(shape, svg.translate(*polar(reach, heading)) + svg.rotate(turn) + svg.scale(*size))

    frames = []
    for index, stage in enumerate(STAGES):
        parts = "".join(flying(tuft.shape, stage.reach * tuft.travel, tuft.degrees, round(tuft.degrees + 9 * index),
                               tuft.size * stage.size) for tuft in tufts)
        if stage.part_size:
            parts += (flying(spring, stage.part_reach * 0.94, SPRING_HEADING, SPRING_HEADING + 30 * index,
                             stage.part_size * stage.spring_stretch, stage.part_size)
                      + flying(button, stage.part_reach, BUTTON_HEADING, 30 * index, stage.part_size)
                      + flying(gear, stage.part_reach, GEAR_HEADING, 30 * index, stage.part_size))
        flash = svg.use(burst, opacity=stage.flash if stage.flash < 1 else None) if stage.flash else ""
        frames.append(flash + svg.group(parts, None, opacity=stage.solidity if stage.solidity < 1 else None))
    return frames
