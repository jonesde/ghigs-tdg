"""Particle chips and the death clip of this world: hardware that flies off, and a puff of tan dust. All of
it turns to any heading, so it is shaded by height only."""

from __future__ import annotations

from typing import Any, NamedTuple

from .. import svg
from ..color import Ramp
from ..frames import effects_record
from ..outline import polar, regular_polygon, star_points
from ..shading import UnitDefs, ink_line
from . import palette

WORLD = "aftermath"
# The renderer multiplies a chip with the color of the unit that lost it, so chips are gray.
CHIP = Ramp("#8e8e8e", "#d2d2d2", "#ffffff")
CHIP_LINE = "#4c4c4c"
DUST = Ramp("#4d311d", "#cfa36c", "#f5e0b4")
FLASH = Ramp(palette.HAZARD, "#ffe98c", "#fffbe6")
DEATH_SECONDS = 0.42


def hole(radius: float) -> str:
    """A round opening for a path with the even-odd rule."""
    half_turn = f"A{svg.numbers((radius, radius))} 0 1 0"
    return f"M{svg.number(radius)} 0{half_turn}-{svg.number(radius)} 0{half_turn} {svg.number(radius)} 0Z"


def hexagon(radius: float) -> str:
    return svg.polygon_path(regular_polygon((0, 0), radius, 6))


def hex_nut() -> str:
    """A flat six-sided face up to the bevel along its edges, with a small hole."""
    return (svg.path(hexagon(14.6) + hole(4.2), CHIP.shadow, fill_rule="evenodd", stroke=CHIP_LINE,
                     stroke_width=1.4)
            + svg.path(hexagon(12.4) + hole(5.4), CHIP.light, fill_rule="evenodd"))


def spring_washer() -> str:
    """A thin, wide ring that is cut open."""
    corners = [polar(radius, degrees) for radius, degrees in ((14.8, 28), (14.8, -28), (8.6, -28), (8.6, 28))]
    outer_start, outer_end, inner_start, inner_end = (svg.numbers(corner) for corner in corners)
    ring = f"M{outer_start}A14.8 14.8 0 1 1 {outer_end}L{inner_start}A8.6 8.6 0 1 0 {inner_end}Z"
    ridge_start_x, ridge_start_y = polar(11.8, 40)
    ridge = (f"M{svg.numbers((ridge_start_x, ridge_start_y))}"
             f"A11.8 11.8 0 1 1 {svg.numbers((ridge_start_x, -ridge_start_y))}")
    return (svg.path(ring, CHIP.mid, stroke=CHIP_LINE, stroke_width=1.4)
            + svg.path(ridge, "none", stroke=CHIP.light, stroke_width=3.4))


def rust_flake() -> str:
    """One solid piece with broken edges. Its thick middle is light, the edges slope away."""
    outline = "M-14.6-1.6-9.8-9.4-3-7.4 2.4-12 7.4-6.6 14.4-5.2 11.4 1.8 13 7.6 4.6 8.4-.6 12.2-6 7.8-12.6 8.6Z"
    plate = "M-12.4-1.4-8.8-7.4-2.6-5.6 2.4-9.6 6.6-4.8 12-3.8 9.6 1.8 10.6 5.8 4 6.4-.6 9.8-5.6 6-10.8 6.6Z"
    crest = "M-9.4.2-6.6-4.6-1.8-3 2.4-6 5-2.8 8.8-1.6 7 1.8 7.6 3.8 3 3.6-.8 6-4.6 3-8 3.6Z"
    return (svg.path(outline, CHIP.shadow, stroke=CHIP_LINE, stroke_width=1.2) + svg.path(plate, CHIP.mid)
            + svg.path(crest, CHIP.light))


def straight_nail() -> str:
    """A thick shaft with a point, and a head three times as wide."""
    return (svg.path("M-11-3.6H7.6L15.2 0 7.6 3.6H-11Z", CHIP.mid, stroke=CHIP_LINE, stroke_width=1.2)
            + svg.path("M-11-2.2H7.6L12.4 0 7.6 2.2H-11Z", CHIP.light)
            + svg.path("M-15-10.4H-10.4Q-8.8-5-8.8 0-8.8 5-10.4 10.4H-15Z", CHIP.light, stroke=CHIP_LINE,
                       stroke_width=1.2))


class Lobe(NamedTuple):
    """One lobe of the cloud, which later becomes one wisp. `size` is its share of the common radius, `reach`
    its share of the common distance, and `curl` -1 for a tail that bends the other way."""

    direction: float
    size: float
    reach: float
    curl: int


# Unequal on purpose, so that the cloud looks torn and not like a flower.
LOBES = (Lobe(2, 1.2, 0.96, 1), Lobe(62, 0.76, 0.98, 1), Lobe(112, 1, 1.06, -1), Lobe(178, 1.32, 0.9, 1),
         Lobe(240, 0.8, 1.06, -1), Lobe(292, 1.08, 0.96, -1))


class DeathFrame(NamedTuple):
    """`distance` is how far the lobes or wisps lie from the middle, `radius` their size, and `flight` the
    distance of the nut and the slivers."""

    distance: float
    radius: float
    flight: float
    opacity: float


CLOUD_FRAMES = (DeathFrame(4, 5, 0, 1), DeathFrame(6.2, 5.8, 11.4, 1), DeathFrame(8.8, 4.7, 12.8, 1))
WISP_FRAMES = (DeathFrame(9.8, 5.2, 13.2, 1), DeathFrame(11, 4.4, 13.5, 0.9), DeathFrame(11.9, 3.3, 13.7, 0.66),
               DeathFrame(12.6, 2.2, 13.8, 0.34))


OPENING_DISTANCE = 7


class FlyingPart(NamedTuple):
    """`turn` is how far it spins from one frame to the next."""

    shape: str
    direction: float
    turn: float


def dust_cloud(frame: DeathFrame) -> str:
    """All lobes as one shape with one outline, and the light top as a second one inside it. Once the lobes
    have moved apart, the middle is open."""
    closed = frame.distance < OPENING_DISTANCE

    def lobes(share: float) -> str:
        return "".join(svg.circle(*polar(frame.distance * lobe.reach, lobe.direction),
                                  frame.radius * lobe.size * share, None) for lobe in LOBES)

    if closed:
        top = (svg.circle(0, 0, frame.distance, DUST.light)
               + svg.path("M-4.6-.8Q-2.4-4.4 1-2.8M4.2 1Q3 4.4-.6 3.6", "none", stroke=DUST.mid,
                          stroke_width=1.2))
    else:
        radius = frame.distance * 0.92
        start, end = (svg.numbers(polar(radius, LOBES[index].direction)) for index in (0, -1))
        # Leaves out the widest gap, where the cloud tears first.
        top = svg.path(f"M{start}A{svg.numbers((radius, radius))} 0 1 1 {end}", "none", stroke=DUST.light,
                       stroke_width=2.6)
    return (svg.group(lobes(1), None, fill=DUST.shadow, stroke=DUST.shadow, stroke_width=2.4)
            + svg.group(lobes(1), None, fill=DUST.mid) + svg.group(lobes(0.66), None, fill=DUST.light) + top)


def death_frames(defs: UnitDefs) -> list[str]:
    """A star flashes, a cloud with six lobes bursts outward, opens in the middle and tears into wisps that
    shrink, and a nut and three slivers of rust fly out beyond it."""
    outline = ink_line(palette.INK, 0.8)
    nut = defs.shape("nut", svg.path(hexagon(2.9) + hole(1), palette.STEEL.light, fill_rule="evenodd",
                                     **outline))
    sliver = defs.shape("sliver", svg.path("M-3.5.8-1.4-1.4.6-.8 3.5-1.4 1.6.6.8 1.5Z",
                                           palette.RUST.light, **outline))
    parts = (FlyingPart(nut, -32, 25), FlyingPart(sliver, 33, 48), FlyingPart(sliver, 146, -40),
             FlyingPart(sliver, 212, 55))
    # Lies across the way that it flies: a thick head and a tail that curls back to the middle.
    wisp = defs.shape("wisp", (
        svg.path("M-1.2-9.6C4.4-9.6 6.6-3.6 4.6 1.6 3 5.8-.6 8.6-5.4 9.6"
                 "-2.8 6-2.6 3.2-3.8.4-6.6-4.4-5.6-9.6-1.2-9.6Z",
                 DUST.mid, stroke=DUST.shadow, stroke_width=2.4, paint_order="stroke")
        + svg.path("M-.8-7.4C2.8-7.2 4.2-3 2.8.6 2-1.8 1-3-1-3.8-3-4.8-3-7.4-.8-7.4Z", DUST.light)))
    images = []
    for index, frame in enumerate((*CLOUD_FRAMES, *WISP_FRAMES)):
        if frame in WISP_FRAMES:
            picture = ""
            for lobe in LOBES:
                size = frame.radius * lobe.size / 10
                place = svg.translate(*polar(frame.distance * lobe.reach, lobe.direction))
                picture += svg.use(wisp, place + svg.rotate(lobe.direction) + svg.scale(size, lobe.curl * size))
        else:
            picture = dust_cloud(frame)
        if not index:
            picture += "".join(
                svg.polygon(star_points((0, 0), 12 * share, 6 * share, 7, 6), paint, **line)
                for share, paint, line in ((1, FLASH.mid, ink_line(DUST.shadow, 1.2)), (0.6, FLASH.light, {})))
        if frame.flight:
            picture += "".join(svg.use(part.shape, svg.translate(*polar(frame.flight, part.direction))
                                       + svg.rotate(part.turn * index)) for part in parts)
        images.append(svg.group(picture, None, opacity=frame.opacity if frame.opacity < 1 else None))
    return images


def build() -> dict[str, Any] | None:
    defs = UnitDefs(WORLD, "effects")
    frames = death_frames(defs)
    chips = [hex_nut(), rust_flake(), spring_washer(), straight_nail()]
    return {"effects": effects_record(defs, chips, frames, DEATH_SECONDS)}
