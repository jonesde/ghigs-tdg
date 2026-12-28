"""The materials toys are made of: tin, enamel, brass, glass, cloth, plush and ribbon. All parts turn with
their enemy, so every shade follows height and both sides of the X axis are equal."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import NamedTuple

from .. import svg
from ..color import Ramp, mix
from ..ink_bounds import path_points
from ..outline import polar, symmetric_outline
from ..shading import GradientStop, UnitDefs, ink_line
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK

# Where glass is thick it takes the blue of the deepest ice.
DEEP_GLASS = palette.REGIONS[2].terrain[3]

# Lacquer for ground enemies. The plain fir green is too dark for the lanes.
BRIGHT_FIR = Ramp(palette.FIR.mid, mix(palette.FIR.mid, palette.FIR.light, 0.5),
                  mix(palette.FIR.light, palette.ICING.light, 0.25))


def material(color: str, glow: str = palette.ICING.light) -> Ramp:
    """The three heights of a declared color. The shadow leans toward chocolate, the light toward
    `glow`, so neither turns gray."""
    return Ramp(mix(color, palette.CHOCOLATE.mid, 0.45), color, mix(color, glow, 0.38))


def mirrored_outline(defs: UnitDefs, name: str, upper_path: str, digits: int = 2) -> str:
    """defs.mirrored_shape for an outline that `upper_path` draws from the axis to the axis. The halves
    overlap there, or a hairline would show."""
    start_x = upper_path[1:].split(" ", 1)[0]
    return defs.mirrored_shape(name, svg.path(f"M{start_x} .3L{upper_path[1:]}v.3", None, digits))


def repainted_path(defs: UnitDefs, name: str, path_data: str, paints: Sequence[dict[str, object]],
                   digits: int = 2) -> str:
    """One path drawn once per entry of `paints`, for a line or an outline that changes in every frame.
    `name` has to differ in every frame, as for UnitDefs.placed_pair."""
    identifier = defs.prefix + name
    first, *others = ({"fill": "none", **paint} for paint in paints)
    return (svg.group(svg.path(path_data, None, digits, id=identifier), None, **first)
            + "".join(svg.use(identifier, **paint) for paint in others))


def part_shadow(shape: str, spread: float = 1.4, opacity: float = 0.35) -> str:
    """Darkens what lies directly beneath a part, equally on all sides."""
    return svg.use(shape, fill=INK, stroke=INK, stroke_width=spread * 2, opacity=opacity)


def edged_shape(shape: str, fill: str, edge: str, ink_width: float = 0.9,
                edge_width: float = 0.5) -> str:
    """Ink, the thin light line and the body. Ink and line lie outside the path, so nothing has
    to be clipped."""
    return (svg.use(shape, stroke=INK, stroke_width=(ink_width + edge_width) * 2)
            + svg.use(shape, stroke=edge, stroke_width=edge_width * 2)
            + svg.use(shape, fill=fill))


# Metal

def across_axis(defs: UnitDefs, name: str, half_width: float, stops: Sequence[GradientStop]) -> str:
    """A gradient across X that is the same on both sides. The stops run from the axis to the edge."""
    return defs.linear(name, (0, 0), (0, half_width), stops, "reflect")


def rolled_metal(defs: UnitDefs, name: str, ramp: Ramp, half_width: float) -> str:
    """The fill of a painted or polished metal cylinder along X: a shine on the ridge, dark flanks."""
    return across_axis(defs, name, half_width, (
        (0.1, ramp.light), (0.35, ramp.mid), (0.68, ramp.mid), (1, ramp.shadow)))


# Cloth

def scalloped_circle(radius: float, scallop_count: int) -> str:
    """A circle of outward bulges around the origin: a pleated ruff, a paper case, a fluted tin."""
    corners = [polar(radius, 360 * index / scallop_count) for index in range(scallop_count)]
    bulge = radius * math.pi / scallop_count * 1.08
    path_data = "M" + svg.numbers(corners[-1])
    for corner in corners:
        path_data += f"A{svg.numbers((bulge, bulge))} 0 0 1 {svg.numbers(corner)}"
    return path_data + "Z"


# Glass

def glass_floor(defs: UnitDefs, name: str, radius: float, color: str) -> str:
    """The far side of a glass ball or dome around the origin, which lies behind what is inside."""
    return defs.radial(name, (0, 0), radius, (
        (0, mix(color, palette.ICING.light, 0.45)), (0.6, color), (1, mix(color, DEEP_GLASS, 0.25))))


def glass_cover(defs: UnitDefs, name: str, radius: float, color: str) -> str:
    """The near side of the same ball, painted over what is inside: clear in the middle, deep where the
    glass curves away, and bright at the rim."""
    deep, bright = mix(color, DEEP_GLASS, 0.7), mix(color, palette.ICING.light, 0.75)
    return defs.radial(name, (0, 0), radius, (
        (0.55, deep, 0), (0.72, deep, 0.25), (0.86, deep, 0.75), (0.9, mix(deep, bright, 0.35), 0.85),
        (1, bright, 1)))


def crescent(radius: float, thickness: float, half_angle: float) -> str:
    """A shine inside the front of a round rim, thickest on the X axis."""
    corner_x, corner_y = polar(radius, half_angle)
    inner = radius_through((radius - thickness, 0), (corner_x, corner_y))
    return (f"M{svg.numbers((corner_x, -corner_y))}"
            f"A{svg.numbers((radius, radius))} 0 0 1 {svg.numbers((corner_x, corner_y))}"
            f"A{svg.numbers((inner, inner))} 0 0 0 {svg.numbers((corner_x, -corner_y))}Z")


def radius_through(on_axis: Point, corner: Point) -> float:
    """The circle whose middle lies on the X axis and that passes through both points."""
    depth, half_height = on_axis[0] - corner[0], corner[1]
    return (depth * depth + half_height * half_height) / (2 * depth)


# Plush

class Lock(NamedTuple):
    """One lock of fur on an outline, combed to the rear. `start` is a share of the half outline."""

    start: float
    length: float
    height: float


def fur_outline(upper_side: Sequence[Point], locks: Sequence[Lock]) -> str:
    """The upper half of a symmetric outline from front to rear, calm except for the locks."""
    around = path_points(svg.smooth_path(symmetric_outline(upper_side)))
    # Neighboring segments of a path share a point, which would give a step without a direction.
    upper_count = next(index for index, point in enumerate(around) if point[1] > 0)
    half = list(dict.fromkeys(around[:upper_count]))
    lengths = [0.0]
    for start, end in zip(half, half[1:]):
        lengths.append(lengths[-1] + math.dist(start, end))

    def place(along: float, height: float = 0) -> Point:
        index = min(range(len(half)), key=lambda candidate: abs(lengths[candidate] - along))
        before, after = half[max(index - 1, 0)], half[min(index + 1, len(half) - 1)]
        span = math.dist(before, after)
        return (half[index][0] + (after[1] - before[1]) / span * height,
                min(half[index][1] - (after[0] - before[0]) / span * height, 0.0))

    path_data, along = f"M{svg.number(half[0][0])} 0", 0.0

    def curve_to(control: Point, target: Point) -> None:
        nonlocal path_data
        path_data += "Q" + svg.numbers((*control, *target))

    def calm_line(target: float) -> None:
        nonlocal along
        pieces = max(1, round((target - along) / 3))
        for piece in range(pieces):
            start, end = (along + (target - along) * (piece + part) / pieces for part in (0, 1))
            middle, ends = place((start + end) / 2), (place(start), place(end))
            control = [2 * middle[axis] - (ends[0][axis] + ends[1][axis]) / 2 for axis in (0, 1)]
            curve_to((control[0], control[1]), ends[1])
        along = target

    for lock in locks:
        start = lock.start * lengths[-1]
        if start > along + 0.3:
            calm_line(start)
        curve_to(place(start + lock.length * 0.5, lock.height * 0.75),
                 place(start + lock.length, lock.height))
        along = start + lock.length * 0.75
        curve_to(place(start + lock.length * 0.85, lock.height * 0.25), place(along))
    calm_line(lengths[-1])
    return path_data


def stitches(path_data: str, color: str) -> str:
    """A seam: a thin line with short threads across it."""
    return (svg.path(path_data, "none", stroke=color, stroke_width=0.35)
            + svg.path(path_data, "none", stroke=color, stroke_width=1.5, stroke_dasharray=".35 1.5",
                       stroke_linecap="butt"))


# Brass and ribbon

def winding_key(defs: UnitDefs) -> str:
    """The brass key of a clockwork toy, seen from above: a bar on its shaft that widens to an open loop at
    each end."""
    gold = palette.GOLD
    grip = defs.mirrored_shape("grip", svg.path("M-1 0V-1.6C-3.4-3-2.6-6.4 0-6.4S3.4-3 1-1.6V0Z", None))
    slots = "".join(svg.ellipse(0, side * 4.1, 0.85, 1.25, palette.TIN.mid, stroke=INK,
                                stroke_width=0.55) for side in (-1, 1))
    return (svg.use(grip, stroke=INK, stroke_width=2.8, opacity=0.25)
            + svg.use(grip, stroke=INK, stroke_width=1.2) + svg.use(grip, fill=gold.light)
            + svg.use(grip, svg.scale(0.76, 0.93), fill=gold.mid) + slots
            + svg.circle(0, 0, 1.4, gold.shadow, **ink_line(INK, 0.55))
            + svg.circle(0, 0, 0.75, gold.light))


def ribbon_bow(ramp: Ramp) -> str:
    """Two loops across the string, creased toward the knot."""
    loops = ("M0-.3C-1.6-1-1.5-2.7-1-2.9-.2-3.1.9-2.9 1.1-2.7 1.5-2 1-.8 0-.3Z"
             "M0 .3C-1.6 1-1.5 2.7-1 2.9-.2 3.1.9 2.9 1.1 2.7 1.5 2 1 .8 0 .3Z")
    return (svg.path(loops, ramp.mid, **ink_line(INK, 0.6))
            + svg.path("M0-.6V-2M0 .6V2", None, stroke=ramp.light, stroke_width=0.6)
            + svg.circle(0, 0, 0.75, ramp.mid, stroke=INK, stroke_width=0.45))


def jingle_bell(radius: float = 1.3) -> str:
    """A round bell, all shine at this size."""
    gold = palette.GOLD
    return (svg.circle(0, 0, radius, gold.mid, **ink_line(INK, 0.3 + 0.25 * radius))
            + svg.circle(0, 0, radius * 0.65, gold.light))
