"""Candy defends: every tower stands on a dark chocolate pad with piped icing."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, darken, mix
from ..frames import tower_record
from ..ink_bounds import path_points
from ..outline import polar, symmetric_outline
from ..path_data import path_segments
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK
MOUNT_CENTER = (18.0, 18.0)

# Darker and redder than gingerbread, so the sticks stay apart from the arms that hold them.
CINNAMON = Ramp(mix(palette.CHOCOLATE.light, palette.PEPPERMINT.shadow, 0.3),
                mix(palette.GINGERBREAD.shadow, palette.PEPPERMINT.shadow, 0.55),
                mix(palette.GINGERBREAD.mid, palette.PEPPERMINT.mid, 0.4))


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


def part_shadow(shape: str, spread: float = 1.5, opacity: float = 0.35) -> str:
    """Darkens what lies directly beneath a rotating part, equally on all sides."""
    return svg.use(shape, fill=INK, stroke=INK, stroke_width=spread * 2, opacity=opacity)


def icing_line(shape: str, width: float, transform: str | None = None) -> str:
    """Piped icing on a part that rotates: a soft dark foot, the round line, a bright ridge."""
    return svg.group(svg.use(shape, stroke=palette.CHOCOLATE.light, stroke_width=width + 0.5, opacity=0.35)
                     + svg.use(shape, stroke=palette.ICING.mid, stroke_width=width)
                     + svg.use(shape, stroke=palette.ICING.light, stroke_width=width * 0.5),
                     transform, fill="none")


# Mounts

def chocolate_pad(defs: UnitDefs, outer_path: str, inner_path: str) -> str:
    """The body of every mount of this world. `inner_path` is the raised top inside the bevel."""
    dark, mid, light = palette.CHOCOLATE
    lit_corner = mix(light, palette.GINGERBREAD.mid, 0.4)
    bevel = defs.linear("pad-bevel", (4, 4), (32, 32), ((0, lit_corner), (0.45, light), (1, dark)))
    top = defs.linear("pad-top", (5, 5), (31, 31), ((0, light), (0.45, mid), (1, dark)))
    return (svg.path(outer_path, bevel, **ink_line(INK, 0.8))
            + svg.path(inner_path, top))


def chocolate_well(defs: UnitDefs, radius: float) -> str:
    """A shallow round hollow in the middle of a pad: dark wall north-west, lit wall south-east."""
    dark, mid, light = palette.CHOCOLATE
    floor = defs.radial("well", (14, 14), radius * 1.35, ((0, mix(mid, light, 0.35)), (1, dark)))
    near, far = MOUNT_CENTER[0] - radius * math.sqrt(0.5), MOUNT_CENTER[0] + radius * math.sqrt(0.5)
    size = svg.number(radius)

    def wall(start: Point, end: Point, color: str, width: float) -> str:
        return svg.path(f"M{svg.numbers(start)}A{size} {size} 0 0 1 {svg.numbers(end)}", "none",
                        stroke=color, stroke_width=width)

    return (svg.circle(*MOUNT_CENTER, radius, floor) + wall((near, far), (far, near), dark, 0.9)
            + wall((far, near), (near, far), light, 0.7))


def piped_border(defs: UnitDefs, path_data: str, width: float) -> str:
    """A line of icing along the edge of a pad: its shadow, a round body and a bright ridge toward the
    north-west."""
    icing = palette.ICING
    body = defs.linear("border", (4, 4), (32, 32), ((0, icing.mid), (0.45, mix(icing.mid, icing.shadow, 0.5)),
                                                    (1, mix(icing.shadow, palette.CHOCOLATE.light, 0.25))))
    line = outline_shape(defs, "border-line", path_data)
    foot = mix(icing.shadow, palette.CHOCOLATE.light, 0.5)
    layers = (svg.use(line, "translate(.5 .7)", stroke="#000", stroke_width=width + 0.3, opacity=0.4)
              + svg.use(line, stroke=foot, stroke_width=width)
              + svg.use(line, "translate(-.08 -.1)", stroke=body, stroke_width=width - 0.35)
              + svg.use(line, "translate(-.2 -.25)", stroke=icing.light, stroke_width=width * 0.25))
    return svg.group(layers, None, fill="none")


def circle_path(center: Point, radius: float) -> str:
    size, span = svg.number(radius), svg.number(2 * radius)
    start = svg.numbers((center[0] + radius, center[1]))
    return f"M{start}a{size} {size} 0 0 1 -{span} 0a{size} {size} 0 0 1 {span} 0z"


def gingerbread_mount(defs: UnitDefs) -> str:
    """A round chocolate biscuit with a fluted rim and a scalloped line of icing."""
    pad = chocolate_pad(defs, fluted_circle(MOUNT_CENTER, 16, 24), circle_path(MOUNT_CENTER, 15.6))
    return pad + chocolate_well(defs, 12.4) + piped_border(defs, fluted_circle(MOUNT_CENTER, 13.8, 24), 1.5)


# Towers

# The upper half of the line on which the icing lies. The edge of the biscuit runs 1.3 units outside.
GINGERBREAD_MAN = [(7.8, 0), (6.8, -3.1), (3.7, -4.5), (0.6, -3.5), (-1.2, -1.7), (-2.4, -2.8),
                   (-2.4, -6), (-2, -9.2), (-2.8, -10.8), (-4.5, -10.9), (-5.5, -9.4), (-5.7, -6.2),
                   (-6.2, -4.1), (-7.7, -3.7), (-9.4, -4.9), (-11.1, -5.6), (-12.6, -4.7), (-12.7, -3),
                   (-11.2, -1.4), (-9.5, 0)]
BISCUIT_RIM = 1.3


def gingerbread_barrage() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "basic")
    man = defs.mirrored_shape("man", svg.path(upper_curve(GINGERBREAD_MAN), None))
    wave = defs.mirrored_shape("wave", svg.path(upper_wave(GINGERBREAD_MAN, 0.4, 38), None))
    body = defs.shape("body", part_shadow(man, BISCUIT_RIM + 1.2) + gingerbread_dough(man)
                      + icing_line(wave, 0.9) + festive_hat(defs))
    stick = defs.shape("cinnamon", cinnamon_barrel(defs))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3, "settle": -1.1}[state]
        barrels = mirrored_pair(svg.use(stick, svg.translate(recoil, 6)))
        blasts = mirrored_pair(sugar_blast()) if state == "discharge" else ""
        return barrels + blasts + svg.use(body)

    color = palette.TOWER_COLORS["basic"]
    shot = (svg.use(man, stroke=INK, stroke_width=6.2)
            + svg.use(man, stroke=palette.ICING.mid, stroke_width=3)
            + svg.use(man, fill=color, stroke=color, stroke_width=0.6)
            + svg.path("M4.8-5.5Q11-4.4 12.6 0 11 4.4 4.8 5.5Z", palette.PEPPERMINT.mid, **ink_line(INK, 1))
            + svg.path("M4.8-5.2V5.2", None, stroke=palette.ICING.light, stroke_width=1.8))
    shot = svg.group(shot, svg.translate(0.2) + svg.scale(0.97))
    return tower_record(defs, color, gingerbread_mount(defs), turret, shot)


def gingerbread_dough(man: str) -> str:
    """The biscuit from the ink inward: a light edge line, the darker baked rim, the pale top that
    rises toward the middle of each limb."""
    ginger = palette.GINGERBREAD
    top = mix(ginger.mid, ginger.light, 0.4)
    layers = ((INK, BISCUIT_RIM + 1), (mix(ginger.light, palette.ICING.light, 0.25), BISCUIT_RIM),
              (ginger.mid, BISCUIT_RIM - 0.4))
    ridges = "M-11.4-3.8-7.4-1.3H-4.2L-4-9.2M-11.4 3.8-7.4 1.3H-4.2L-4 9.2M-7 0H4.4"
    rise = "".join(svg.path(ridges, "none", stroke=mix(top, ginger.light, share), stroke_width=width)
                   for share, width in ((0.35, 3.6), (0.65, 2)))
    return ("".join(svg.use(man, stroke=color, stroke_width=spread * 2) for color, spread in layers)
            + svg.use(man, fill=top, stroke=top, stroke_width=0.6) + rise)


def festive_hat(defs: UnitDefs) -> str:
    """Red felt on the crown of the head, white fur across the back of it, the bobble in front."""
    red, fur = palette.PEPPERMINT, palette.ICING
    felt = defs.height_barrel("felt", red, 4.4)
    cone = svg.path("M6.4-4C9-4 11.6-2.2 12.8 0 11.6 2.2 9 4 6.4 4Z", felt, **ink_line(INK, 0.9))
    band_line = "M5.9-4.3Q7.9 0 5.9 4.3"
    band = "".join(svg.path(band_line, "none", stroke=color, stroke_width=width)
                   for color, width in ((INK, 3.6), (fur.shadow, 2.3), (fur.light, 1.5)))
    bobble = (svg.circle(13.3, 0, 1.7, fur.shadow, **ink_line(INK, 0.9))
              + svg.circle(13.3, 0, 1.2, fur.light))
    return cone + band + bobble


def cinnamon_barrel(defs: UnitDefs) -> str:
    """A rolled stick along X with its two curls, twine around the middle and a gold muzzle ring."""
    dark, mid, light = CINNAMON
    bark = defs.linear("bark", (0, -2.3), (0, 2.3), ((0, dark), (0.22, light), (0.42, mid), (0.5, dark),
                                                     (0.58, mid), (0.78, light), (1, dark)))
    gold = defs.height_barrel("gold", palette.GOLD, 2.7)
    stick = (svg.rect(-9, -2.3, 21, 4.6, bark, 1, **ink_line(INK, 0.9))
             + svg.line(-8, 0, 10, 0, darken(dark, 0.35), 0.5))
    twine = (svg.rect(6.4, -2.4, 2.4, 4.8, palette.ICING.mid, 0.4, stroke=INK, stroke_width=0.4)
             + svg.path("M6.9-1.1l1.4-.8M6.9 .5l1.4-.8M6.9 2.1l1.4-.8", None, stroke=palette.PEPPERMINT.mid,
                        stroke_width=0.7))
    muzzle = (svg.rect(11.6, -1.8, 1.8, 3.6, INK, 0.6)
              + svg.rect(10.2, -2.7, 2.2, 5.4, gold, 0.6, **ink_line(INK, 0.45)))
    return stick + twine + muzzle


def sugar_blast() -> str:
    """A burst of icing sugar that leaves one muzzle toward +X, warm at its root, and two crumbs."""
    burst = [(8.8, 4), (9.4, 2.2), (11, 3.4), (12.6, 1.8), (12.7, 3.8), (14.8, 3.8), (13.4, 5.2),
             (14, 6.4), (12.5, 6.8), (12.2, 8.8), (10.8, 7.6), (9.3, 9), (8.8, 7.2)]
    core = [(9 + (left - 9) * 0.55, 5.6 + (top - 5.6) * 0.55) for left, top in burst]
    crumbs = "".join(svg.circle(center_x, center_y, 0.5, palette.GINGERBREAD.mid)
                     for center_x, center_y in ((12.7, 8.8), (14.3, 5.9)))
    cloud = svg.polygon(burst, palette.ICING.light, stroke=palette.ICING.shadow, stroke_width=0.8,
                        paint_order="stroke")
    return cloud + svg.polygon(core, palette.GOLD.light) + crumbs


def build() -> dict[str, Any] | None:
    return {"towers": {"basic": gingerbread_barrage()}}
