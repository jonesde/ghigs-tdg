"""What the towers of this world share: icing outlines, parts that turn, shot flashes, chocolate pads."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..ink_bounds import path_points
from ..outline import polar, symmetric_outline
from ..path_data import path_segments
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK
MOUNT_CENTER = (18.0, 18.0)


# Paths

def upper_curve(upper_side: Sequence[Point]) -> str:
    """The upper half of the smooth outline through `upper_side` and its mirror image."""
    segments = path_segments(svg.smooth_path(symmetric_outline(upper_side)))[:len(upper_side)]
    return "".join(command + svg.numbers(values) for command, values in segments)


def wavy_path(corners: Sequence[Point]) -> str:
    """An open wave that turns at each corner without reaching it: quadratic curves between the
    middles of the edges."""
    path_data = "M" + svg.numbers(corners[0])
    for corner, following in zip(corners[1:], corners[2:]):
        middle = ((corner[0] + following[0]) / 2, (corner[1] + following[1]) / 2)
        path_data += "Q" + svg.numbers((*corner, *middle))
    return path_data


def evenly_spaced(points: Sequence[Point], count: int) -> list[tuple[Point, Point]]:
    """`count` points at equal distances along an open line, each with its unit normal."""
    lengths = [0.0]
    for start, end in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(start, end))
    spaced, segment = [], 0
    for step in range(count):
        target = lengths[-1] * step / (count - 1)
        while segment < len(points) - 2 and lengths[segment + 1] < target:
            segment += 1
        start, end = points[segment], points[segment + 1]
        span = lengths[segment + 1] - lengths[segment]
        share = (target - lengths[segment]) / span if span else 0.0
        delta_x, delta_y = end[0] - start[0], end[1] - start[1]
        length = math.hypot(delta_x, delta_y) or 1.0
        spaced.append(((start[0] + delta_x * share, start[1] + delta_y * share),
                       (-delta_y / length, delta_x / length)))
    return spaced


def upper_wave(upper_side: Sequence[Point], height: float, turn_count: int) -> str:
    """A wave along the upper half of a symmetric outline, `height` to each side of it."""
    around = path_points(svg.smooth_path(symmetric_outline(upper_side)))
    half = around[:next(index for index, point in enumerate(around) if index and point[1] > 0)]
    corners = []
    for index, ((point_x, point_y), (normal_x, normal_y)) in enumerate(evenly_spaced(half, turn_count)):
        shift = height if index % 2 else -height
        corners.append((point_x - normal_x * shift, min(point_y - normal_y * shift, 0.0)))
    return wavy_path([*corners, corners[-1]])


def fluted_circle(center: Point, radius: float, flute_count: int) -> str:
    """A circle of small outward bulges, like the rim of a biscuit or a paper case."""
    corners = [polar(radius, 360 * index / flute_count, center) for index in range(flute_count)]
    bulge = svg.number(radius * math.pi / flute_count * 1.12, 1)
    path_data = "M" + svg.numbers(corners[0])
    for start, end in zip(corners, [*corners[1:], corners[0]]):
        path_data += f"a{bulge} {bulge} 0 0 1 {svg.numbers((end[0] - start[0], end[1] - start[1]))}"
    return path_data + "z"


# Parts that rotate

def outline_shape(defs: UnitDefs, name: str, path_data: str) -> str:
    """The id of a path without paint. Several svg.use calls with their own fill and stroke then
    share its coordinates."""
    return defs.shape(name, svg.path(path_data, None))


def own_definitions(own_defs: UnitDefs) -> str:
    """Definitions that only one picture needs, written into that picture. The shared `defs` field of a unit
    has a limit of its own."""
    return svg.element("defs", {}, own_defs.markup)


def part_shadow(shape: str, spread: float = 1.5, opacity: float = 0.35) -> str:
    """Darkens what lies directly beneath a rotating part, equally on all sides."""
    return svg.use(shape, fill=INK, stroke=INK, stroke_width=spread * 2, opacity=opacity)


def icing_line(shape: str, width: float, transform: str | None = None) -> str:
    """Piped icing on a part that rotates: a soft dark foot, the round line, a bright ridge."""
    return svg.group(svg.use(shape, stroke=palette.CHOCOLATE.light, stroke_width=width + 0.5, opacity=0.35)
                     + svg.use(shape, stroke=palette.ICING.mid, stroke_width=width)
                     + svg.use(shape, stroke=palette.ICING.light, stroke_width=width * 0.5),
                     transform, fill="none")


# Shot flashes: the edge is darker than anything beneath, so the flash stays apart from icing and gold.
FLASH_EDGE = mix(palette.PEPPERMINT.shadow, INK, 0.45)
FLASH_YELLOW = mix(palette.GOLD.mid, "#ffe45c", 0.65)


def muzzle_flash(center: Point, tips: Sequence[tuple[float, float]], inner_radius: float,
                 glow: str = FLASH_YELLOW, edge: str = FLASH_EDGE, core_share: float = 0.6) -> str:
    """A star that bursts toward +X, symmetric about the line through its center. `tips` gives direction and
    length of its points from the front (0 degrees) to the rear (-180)."""
    points = [polar(*reversed(tips[0]))]
    for (direction, _length), (following, length) in zip(tips, tips[1:]):
        points += [polar(inner_radius, (direction + following) / 2), polar(length, following)]
    star = symmetric_outline([(left, top if abs(top) > 1e-6 else 0) for left, top in points])

    def layer(share: float, paint: str, **ink: object) -> str:
        return svg.polygon([(center[0] + left * share, center[1] + top * share) for left, top in star],
                           paint, **ink)

    return layer(1, glow, **ink_line(edge, 0.9)) + layer(core_share, "#fff")


# Mounts

def chocolate_pad(defs: UnitDefs, outer_path: str, inner_path: str,
                  chocolate: Ramp = palette.CHOCOLATE) -> str:
    """The body of every mount of this world. `inner_path` is the raised top inside the bevel."""
    dark, mid, light = chocolate
    lit_corner = mix(light, palette.GINGERBREAD.mid, 0.4)
    bevel = defs.linear("pad-bevel", (4, 4), (32, 32), ((0, lit_corner), (0.45, light), (1, dark)))
    top = defs.linear("pad-top", (5, 5), (31, 31), ((0, light), (0.45, mid), (1, dark)))
    return (svg.path(outer_path, bevel, **ink_line(INK, 0.8))
            + svg.path(inner_path, top))


def chocolate_well(defs: UnitDefs, radius: float) -> str:
    """A shallow round hollow in the middle of a pad: dark wall north-west, lit wall south-east."""
    dark, mid, light = palette.CHOCOLATE
    floor = defs.radial("well", (14, 14), radius * 1.35, ((0, mix(mid, light, 0.35)), (1, dark)))
    wall = defs.linear("well-wall", (9, 9), (27, 27), ((0.3, dark), (0.8, light)))
    return svg.circle(*MOUNT_CENTER, radius, floor, stroke=wall, stroke_width=0.8)


def floor_paint(defs: UnitDefs, paint: Ramp) -> str:
    """The paint of a colored cover on the top of a pad, lit from the north-west: felt, icing or ice."""
    return defs.linear("floor", (7, 7), (29, 29), ((0, paint.light), (0.5, paint.mid), (1, paint.shadow)))


def piped_border(defs: UnitDefs, path_data: str, width: float) -> str:
    """A line of icing along the edge of a pad: its shadow, a round body and a bright ridge toward the
    north-west."""
    icing = palette.ICING
    body = defs.linear("border", (4, 4), (32, 32), ((0, icing.mid), (0.45, mix(icing.mid, icing.shadow, 0.5)),
                                                    (1, mix(icing.shadow, palette.CHOCOLATE.light, 0.25))))
    # Written into the mount itself, because the shared defs have a limit of their own.
    line = defs.prefix + "border-line"
    foot = mix(icing.shadow, palette.CHOCOLATE.light, 0.5)
    layers = (svg.path(path_data, None, id=line)
              + svg.use(line, "translate(.5 .7)", stroke="#000", stroke_width=width + 0.3, opacity=0.4)
              + svg.use(line, stroke=foot, stroke_width=width)
              + svg.use(line, "translate(-.08 -.1)", stroke=body, stroke_width=width - 0.35)
              + svg.use(line, "translate(-.2 -.25)", stroke=icing.light, stroke_width=width * 0.25))
    return svg.group(layers, None, fill="none")


def circle_path(center: Point, radius: float) -> str:
    size, span = svg.number(radius), svg.number(2 * radius)
    start = svg.numbers((center[0] + radius, center[1]))
    return f"M{start}a{size} {size} 0 0 1 -{span} 0a{size} {size} 0 0 1 {span} 0z"
