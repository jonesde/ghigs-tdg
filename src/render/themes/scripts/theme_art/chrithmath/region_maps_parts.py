"""What the region maps and the menu share: night colors, land that rises in steps, roads, fir
crowns and houses under snow. Nothing here rotates, so all light comes from the north-west."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from random import Random
from typing import NamedTuple

from .. import svg
from ..color import Ramp, mix
from ..outline import polar
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from . import palette
from .ground_textures import ContourMap, Field, packed_stones

WORLD = "chrithmath"

# Land goes on this far outside the picture, so no contour line ends inside it.
OVERHANG = 60
LAMP = "#ffc65c"

# Radius of the middle line of a road that runs in a circle around a level marker.
SPOT_LOOP = 24


# Color and light

def facing_tone(ramp: Ramp, downhill_degrees: float, strength: float = 1.0) -> str:
    """The color of a slope that falls in this direction."""
    unit_x, unit_y = polar(1, downhill_degrees)
    lit = -(unit_x * SHADOW_DIRECTION[0] + unit_y * SHADOW_DIRECTION[1]) * strength
    return mix(ramp.mid, ramp.light if lit > 0 else ramp.shadow, min(abs(lit), 1))


def soft_spot(defs: UnitDefs, name: str, color: str, opacity: float) -> str:
    """The id of a round spot of light or shade, 10 units in radius, that fades out without an
    edge."""
    paint = defs.radial(name + "-fade", (0, 0), 10, ((0, color, opacity),
                                                     (0.5, color, round(opacity * 0.42, 2)),
                                                     (1, color, 0)))
    return defs.shape(name, svg.circle(0, 0, 10, paint))


def spot(shape: str, center: Point, radius_x: float, radius_y: float | None = None,
         degrees: float = 0) -> str:
    size = svg.scale(radius_x / 10, None if radius_y is None else radius_y / 10)
    return svg.use(shape, svg.translate(*center) + svg.rotate(degrees) + size)


def clipped_outline(defs: UnitDefs, name: str, path_data: str) -> tuple[str, str]:
    """An outline that is drawn and also cuts what lies on it: its id for svg.use, and the value
    for a `clip_path` attribute. A clip takes the path itself, not a use of a shared shape."""
    outline = defs.prefix + name
    return outline, defs.clip(name + "-area", svg.path(path_data, None, 0, id=outline))


# Land

class Land:
    """A height field over a picture, and the areas above a level as smooth shapes."""

    def __init__(self, width: float, height: float, field: Field, cells: int = 60) -> None:
        def inside(left: float, top: float) -> float:
            top -= OVERHANG
            return field(left - OVERHANG, top) if top < height + 26 else -99.0

        self.contours = ContourMap(inside, width + 2 * OVERHANG, cells)

    def above(self, level: float, tolerance: float = 8, smallest: float = 9000) -> str:
        return self.contours.area_above(level, tolerance, smallest)


def on_land(markup: str, **paint: object) -> str:
    """Puts shapes of `Land` at their place in the picture."""
    return svg.group(markup, svg.translate(-OVERHANG, -OVERHANG), **paint)


def terrace(defs: UnitDefs, name: str, outline: str, fill: str, rim: str, bank: str,
            bank_height: float = 5) -> str:
    """One step of the land, like the height steps of the game: its bank to the south-east, the top
    and a thin light rim."""
    shape = defs.shape(name, svg.path(outline, None, 0))
    offset_x, offset_y = (part * bank_height for part in SHADOW_DIRECTION)
    return (svg.use(shape, svg.translate(offset_x, offset_y), fill=bank, opacity=0.7)
            + svg.use(shape, fill=fill, stroke=rim, stroke_width=1.2, stroke_opacity=0.5))


# The crest of a drift from the left to the right, and the way back along its lit upper side.
SICKLE_DRIFT = ("M-100 26C-62-24-34-44-2-28S58 24 100 0", "C58 32-34-37-100 26Z")
LONG_DRIFT = ("M-100-6C-70 26-46 34-16 14S52-34 100-14", "C60-14 24 4-8 26S-72 34-100-6Z")
BROKEN_DRIFT = ("M-100 10C-76-18-58-22-34-6S22 40 46 8 78-22 100-16",
                "C82-14 70-2 58 14S14 50-14 24-66-10-100 10Z")


def drifts(defs: UnitDefs, light: tuple[str, float], shade: tuple[str, float],
           places: Sequence[tuple[float, float, float, float]],
           forms: Sequence[tuple[str, str]] = (SICKLE_DRIFT,)) -> str:
    """Long wind-blown waves of snow or sand. Each rises toward the light, breaks at a crisp crest,
    and its shade fades out behind it. A place is a center, half the length and the direction. A
    negative length turns the wave around its middle. The places take the `forms` in turn."""
    rise = defs.radial("rise", (0, -20), 100, ((0, *light), (0.5, light[0], light[1] * 0.4),
                                               (1, light[0], 0)))
    lee = defs.radial("lee", (0, -14), 96, ((0, *shade), (0.45, shade[0], shade[1] * 0.55),
                                            (1, shade[0], 0)))
    drawn = [defs.shape(f"drift{index}", svg.group(
        svg.path(crest + "V100H-100Z", lee, 0) + svg.path(crest + "V-120H-100Z", rise, 0)
        + svg.path(crest + lit_side, light[0], 0, opacity=light[1] * 1.4),
        svg.scale(1, 0.32))) for index, (crest, lit_side) in enumerate(forms)]
    return "".join(svg.use(drawn[index % len(drawn)], svg.translate(left, top) + svg.rotate(degrees)
                           + svg.scale(round(reach / 100, 1), round(abs(reach) / 100, 1)))
                   for index, (left, top, reach, degrees) in enumerate(places))


# Roads

def distance_to_line(point: Point, line: Sequence[Point]) -> float:
    nearest = math.inf
    for start, end in zip(line, line[1:]):
        delta_x, delta_y = end[0] - start[0], end[1] - start[1]
        squared = delta_x ** 2 + delta_y ** 2 or 1.0
        along = ((point[0] - start[0]) * delta_x + (point[1] - start[1]) * delta_y) / squared
        along = min(1.0, max(0.0, along))
        nearest = min(nearest, math.hypot(point[0] - start[0] - along * delta_x,
                                          point[1] - start[1] - along * delta_y))
    return nearest


def parallel_line(line: Sequence[Point], distance: float) -> list[Point]:
    """The same open line, moved sideways."""
    moved = []
    for index, (left, top) in enumerate(line):
        before, after = line[max(index - 1, 0)], line[min(index + 1, len(line) - 1)]
        delta_x, delta_y = after[0] - before[0], after[1] - before[1]
        length = math.hypot(delta_x, delta_y) or 1.0
        moved.append((left - delta_y / length * distance, top + delta_x / length * distance))
    return moved


class RoadPaint(NamedTuple):
    """`bank` lies along both sides, `joint` is the ground between the cobbles, `stone` their top.
    The level labels are read on `stone`, so it stays mid-dark."""

    bank: str
    shadow: str
    edge: str
    joint: str
    stone: str


def winding_line(source: Random, line: Sequence[Point], sway: float) -> list[Point]:
    """The line with a point more in the middle of every long part, pushed off to either side."""
    wound = [line[0]]
    for start, end in zip(line, line[1:]):
        length = math.dist(start, end)
        if length < 100:
            wound.append(end)
            continue
        push = source.choice((-1, 1)) * source.uniform(0.5, 1) * sway
        wound += [((start[0] + end[0]) / 2 - (end[1] - start[1]) / length * push,
                   (start[1] + end[1]) / 2 + (end[0] - start[0]) / length * push), end]
    return wound


def cobbles(defs: UnitDefs, source: Random, joint: str, stone: str) -> str:
    """The markup of a pattern of paving stones, `k` in the ids of the picture."""
    size = 34
    stones = ""
    for _center, outline in packed_stones(source, size, 2, 4, 1.8):
        for shift_x in (-size, 0, size):
            for shift_y in (-size, 0, size):
                moved = [(left + shift_x, top + shift_y) for left, top in outline]
                if all(min(axis) < size and max(axis) > 0 for axis in zip(*moved)):
                    stones += svg.polygon_path(moved)
    name = defs.prefix + "k"
    return svg.element("pattern", {"id": name, "width": size, "height": size,
                                   "patternUnits": "userSpaceOnUse"},
                       svg.rect(0, 0, size, size, joint) + svg.path(stones, stone, 0))


def road_network(defs: UnitDefs, source: Random, lines: Sequence[tuple[Sequence[Point], float]],
                 places: Sequence[Point], paint: RoadPaint, sway: float = 9) -> str:
    """Cobbled roads between uneven banks, with a round wider spot of the same road at each of
    `places`. Every layer covers all of them before the next one starts, so junctions have no seams.
    `lines` come with their widths, and `sway` is how far the road leaves the straight way between
    markers."""
    data_by_width: dict[float, str] = {}
    for line, width in lines:
        wound = winding_line(source, line, sway)
        data_by_width[width] = data_by_width.get(width, "") + svg.smooth_path(wound, False)
    roads = [(width, defs.shape(f"w{index}", svg.path(path_data, "none", 0)))
             for index, (width, path_data) in enumerate(data_by_width.items())]
    # The spots are closed loops of the main road, so their outline is the edge of that road.
    loops = "".join(f"M{left - SPOT_LOOP} {top}a{SPOT_LOOP} {SPOT_LOOP} 0 1 0 0-.1Z"
                    for left, top in places)
    spots = [(lines[0][1], defs.shape("m", svg.path(loops, None, 1)))]

    def layer(shapes: Sequence[tuple[float, str]], extra_width: float, color: str,
              shift: Point = (0, 0), **attributes: object) -> str:
        return svg.group("".join(svg.use(shape, stroke_width=width + extra_width)
                                 for width, shape in shapes), svg.translate(*shift), stroke=color,
                         fill=None if shapes is roads else color, **attributes)

    everything = [*roads, *spots]
    stones = f"url(#{defs.prefix}k)"
    return (cobbles(defs, source, paint.joint, paint.stone)
            + layer(everything, 12, paint.shadow, (3, 4), opacity=0.4)
            + layer(roads, 11, paint.bank, stroke_dasharray="0 17 0 23 0 14 0 20")
            + layer(spots, 11, paint.bank, stroke_dasharray="0 11 0 14 0 9 0 12")
            + layer(spots, 5, paint.bank) + layer(everything, 0, paint.edge)
            + layer(everything, -3, stones, (0.9, 1.3)))


# Trees

class FirPaint(NamedTuple):
    boughs: Ramp
    snow: Ramp
    shadow: str


def bough_star(source: Random, radius: float, tip_count: int) -> str:
    """One whorl of boughs: a star with uneven tips and hollow sides."""
    step = 360 / tip_count
    path_data = f"M{svg.numbers(polar(radius * 0.68, -step / 2))}"
    for index in range(tip_count):
        degrees = step * index + source.uniform(-0.12, 0.12) * step
        tip = polar(radius * source.uniform(0.84, 1), degrees)
        path_data += ("Q" + svg.numbers((*polar(radius * 0.74, degrees - step * 0.16), *tip))
                      + "Q" + svg.numbers((*polar(radius * 0.74, degrees + step * 0.16),
                                           *polar(radius * 0.68, step * (index + 0.5)))))
    return path_data + "Z"


def fir_crown(defs: UnitDefs, source: Random, paint: FirPaint) -> str:
    """The id of a fir from exactly above, 10 units in radius: a cone of whorls. Snow lies on the
    side toward the light, and each whorl shades the one below."""
    star = defs.shape("s", svg.path(bough_star(source, 10, 12), None, 1))
    boughs, snow = paint.boughs, paint.snow
    dusted = defs.linear("dusted", (0.12, 0.08), (0.84, 0.92), (
        (0, snow.light), (0.32, snow.mid), (0.6, boughs.mid), (1, boughs.shadow)),
        box_relative=True)
    shadow = svg.circle(3, 4, 9, paint.shadow, opacity=0.45)
    whorls = ""
    for size, twist in ((1, 0), (0.7, 9), (0.4, 17)):
        turn = svg.rotate(twist)
        if size < 1:
            whorls += svg.use(star, svg.translate(size, size * 1.3) + turn + svg.scale(size),
                              fill=paint.shadow, opacity=0.5)
        whorls += (svg.use(star, turn + svg.scale(size), fill=boughs.shadow)
                   + svg.use(star, turn + svg.scale(size * 0.93), fill=dusted))
    return defs.shape("fir", shadow + whorls)


def deep_fir_crown(defs: UnitDefs, paint: FirPaint) -> str:
    """The id of a fir deep in the wood, of which only the dark tiers show. It has the outline of
    `fir_crown`, which comes first."""
    star, boughs = defs.prefix + "s", paint.boughs
    return defs.shape("deep", (
        svg.circle(3, 4, 9, paint.shadow, opacity=0.45) + svg.use(star, fill=boughs.shadow)
        + svg.use(star, "translate(-.5-.7)rotate(9)scale(.72)",
                  fill=mix(boughs.shadow, paint.snow.mid, 0.16))
        + svg.use(star, "translate(-.8-1.1)rotate(4)scale(.4)",
                  fill=mix(boughs.shadow, paint.snow.mid, 0.3))))


def planted(source: Random, crowns: Sequence[str], trees: Sequence[tuple[Point, float]],
            sizes: Sequence[float]) -> str:
    """Crowns at their places, the tall ones on top. Every tree gets the nearest of a few sizes,
    and trees of one size share one group."""
    groups: dict[float, str] = {size: "" for size in sorted(sizes)}
    for (left, top), radius in trees:
        size = min(groups, key=lambda candidate: abs(candidate - radius / 10))
        groups[size] += svg.use(source.choice(crowns), svg.translate(round(left / size),
                                                                     round(top / size)))
    return "".join(svg.group(markup, svg.scale(size)) for size, markup in groups.items())


def grove(defs: UnitDefs, name: str, source: Random, crowns: Sequence[str], count: int,
          reach: float, sizes: Sequence[float]) -> str:
    """The id of a group of trees around the origin."""
    trees = scattered(source, count, 2 * reach, 2 * reach, lambda _place: 10 * source.choice(sizes),
                      0)
    trees = [((left - reach, top - reach), radius) for (left, top), radius in trees]
    return defs.shape(name, planted(source, crowns, trees, sizes))


# Houses

class HousePaint(NamedTuple):
    """`board` is the edge of the roof all around, for example gingerbread."""

    tiles: Ramp
    snow: Ramp
    ink: str
    shadow: str
    board: str


def swept_outline(corners: Sequence[Point], height: float) -> list[Point]:
    """The ground that a convex block of this height keeps from the light, with the block itself."""
    offset_x, offset_y = (part * height for part in SHADOW_DIRECTION)
    points = sorted({*corners, *((left + offset_x, top + offset_y) for left, top in corners)})

    def half_hull(ordered: Sequence[Point]) -> list[Point]:
        hull: list[Point] = []
        for point in ordered:
            while len(hull) > 1 and ((hull[-1][0] - hull[-2][0]) * (point[1] - hull[-2][1])
                                     - (hull[-1][1] - hull[-2][1]) * (point[0] - hull[-2][0])) <= 0:
                hull.pop()
            hull.append(point)
        return hull[:-1]

    return half_hull(points) + half_hull(points[::-1])


def turned(points: Sequence[Point], center: Point, degrees: float) -> list[Point]:
    cosine, sine = polar(1, degrees)
    return [(center[0] + left * cosine - top * sine, center[1] + left * sine + top * cosine)
            for left, top in points]


def rectangle(half_length: float, half_width: float) -> list[Point]:
    return [(-half_length, -half_width), (half_length, -half_width), (half_length, half_width),
            (-half_length, half_width)]


def snow_cover(source: Random, half_length: float, depth: float, drop_length: float,
               bare_share: float) -> str:
    """Snow on a slope that falls from the ridge at y = 0 toward +Y. Its lower edge hangs in round
    drops like icing."""
    count = max(3, round(2 * half_length / drop_length))
    cuts = [half_length * (1 - 2 * (index + source.uniform(-0.25,
                                                           0.25) * (0 < index < count)) / count)
            for index in range(count + 1)]
    path_data = f"M{svg.numbers((-half_length, 0))}H{svg.number(half_length)}"
    edge = depth * (1 - bare_share)
    path_data += f"V{svg.number(edge * source.uniform(0.75, 0.95))}"
    for start, end in zip(cuts, cuts[1:]):
        low = edge * source.uniform(0.92, 1.16) + drop_length * 0.35
        high = edge * source.uniform(0.74, 0.92)
        path_data += "C" + svg.numbers((start, low, end, low, end, high))
    return path_data + "Z"


def small_slopes(defs: UnitDefs, source: Random, *paints: HousePaint) -> list[tuple[str, str]]:
    """For each paint the ids of two slopes of a small roof, 40 by 13 units below the ridge at
    y = 0: in the light and in the shade."""
    cover = defs.shape("cover", svg.path(snow_cover(source, 19.4, 13, 6.5, 0.3), None, 1))

    def slope(name: str, tile: str, snow: str, ink: str) -> str:
        return defs.shape(name, (svg.rect(-20, 0, 40, 13, tile)
                                 + svg.use(cover, svg.translate(0, 1.4), fill=mix(tile, ink, 0.6))
                                 + svg.use(cover, fill=snow)))

    return [(slope(f"lit{index}", mix(paint.tiles.mid, paint.tiles.light, 0.7),
                   mix(paint.snow.mid, paint.snow.light, 0.8), paint.ink),
             slope(f"dim{index}", paint.tiles.shadow,
                   mix(paint.snow.mid, paint.snow.shadow, 0.65), paint.ink))
            for index, paint in enumerate(paints)]


def small_house(defs: UnitDefs, name: str, slopes: Sequence[str], stack: str, size: Point,
                degrees: float, stack_place: float, paint: HousePaint, trim: str = "",
                height: float = 13) -> str:
    """The id of a snowy house around the origin, with its shadow, the light that falls from its
    windows into this shadow, and the chimney `stack` at a share of the length. `trim` is for a
    roof of 40 by 26 units and lies on the finished one."""
    half_length, half_width = size[0] / 2, size[1] / 2
    outline = turned(rectangle(half_length + 1.5, half_width + 1.5), (0, 0), degrees)
    light = window_glow(defs)
    side_glow = defs.shape("side", svg.use(light, "translate(-9 13)")
                           + svg.use(light, "translate(9 13)"))
    end_glow = defs.shape("end", svg.use(light, "rotate(-90)translate(0 20)"))
    eaves = defs.shape("eaves", svg.rect(-20, -13, 40, 26, None, stroke=paint.ink, stroke_width=5)
                       + svg.rect(-20, -13, 40, 26, None, stroke=paint.board, stroke_width=3.2))
    ridge = defs.shape("ridge", svg.path("M-19 0H19", None, stroke=paint.snow.light,
                                         stroke_width=1.2))
    near_is_lit = facing_strength(degrees + 90) > 0
    to_dark_side = svg.scale(1, -1 if near_is_lit else 1)
    roof = (svg.use(side_glow, to_dark_side)
            + svg.use(end_glow, svg.scale(-1, 1) if facing_strength(degrees) > 0 else None)
            + svg.use(eaves) + svg.use(slopes[0], svg.scale(1, 1 if near_is_lit else -1))
            + svg.use(slopes[1], to_dark_side) + svg.use(ridge) + trim)
    place = turned([(stack_place * size[0], -half_width * 0.38)], (0, 0), degrees)[0]
    return defs.shape(name, svg.polygon(swept_outline(outline, height), paint.shadow, 0,
                                        opacity=0.5)
                      + svg.group(roof, svg.rotate(degrees)
                                  + svg.scale(size[0] / 40, size[1] / 26))
                      + svg.use(stack, svg.translate(*place)
                                + svg.rotate((degrees + 45) % 90 - 45)))


def piping(defs: UnitDefs, color: str) -> str:
    """A line of white icing along the edge of a small roof, with stripes of a second color like a
    candy cane."""
    edge = defs.shape("edge-line", svg.rect(-20, -13, 40, 26, "none", stroke_width=2.4,
                                            stroke_linecap="butt"))
    return (svg.use(edge, stroke="#d9dff0")
            + svg.use(edge, stroke=color, stroke_dasharray="3.5 3.5"))


def gumdrops(colors: Sequence[str]) -> str:
    """Round sweets along the ridge of a small roof."""
    return "".join(svg.line(6 * index - 17, 0, 18, 0, color, 4.2,
                            stroke_dasharray=f"0 {6 * len(colors)}")
                   for index, color in enumerate(colors))


def peppermint_swirl(defs: UnitDefs, paint: HousePaint, red: str, white: str) -> str:
    """The id of a cone of curved red and white stripes from its tip, 48 units in radius."""
    blades = ""
    for start in range(0, 360, 72):
        blades += ("M0 0Q" + svg.numbers((*polar(24, start - 36), *polar(44, start)))
                   + "A44 44 0 0 1 " + svg.numbers(polar(44, start + 36))
                   + "Q" + svg.numbers((*polar(24, start), 0, 0)) + "Z")
    cone = defs.linear("cone", (-30, -36), (30, 36), ((0, "#fff", 0.32), (0.45, paint.shadow, 0.05),
                                                      (1, paint.shadow, 0.7)))
    return defs.shape("swirl", (
        svg.circle(0, 0, 48, paint.board, stroke=paint.ink, stroke_width=3)
        + svg.circle(0, 0, 44, white) + svg.path(blades, red, 0) + svg.circle(0, 0, 44, cone)))


def peppermint_tower(defs: UnitDefs, paint: HousePaint, red: str, white: str) -> str:
    """The id of a round tower under such a roof, with its shadow and a gold ball on the tip."""
    return defs.shape("mint", (
        svg.path("M-36 27L36-27L88 46Q66 96 20 98Z", paint.shadow, 0, opacity=0.5)
        + svg.use(peppermint_swirl(defs, paint, red, white))
        + svg.circle(0, 0, 6, palette.GOLD.mid, stroke=paint.ink, stroke_width=2)
        + svg.circle(-1.6, -2, 2.2, palette.GOLD.light)))


def facing_strength(degrees: float) -> float:
    """1 toward the light, -1 away from it."""
    unit_x, unit_y = polar(1, degrees)
    return -(unit_x * SHADOW_DIRECTION[0] + unit_y * SHADOW_DIRECTION[1])


def window_glow(defs: UnitDefs) -> str:
    """The id of the light of one window at the origin: a soft patch on the ground toward +Y and the
    bright sill."""
    patch = soft_spot(defs, "lit", "#ffce6e", 0.95)
    return defs.shape("w", spot(patch, (0, 1), 11, 21)
                      + svg.path("M-3 2.6H3", None, stroke="#ffe9b4", stroke_width=2))


def small_chimney(paint: HousePaint, brick: Ramp) -> str:
    return (svg.rect(-2.8, -2.8, 5.6, 5.6, brick.mid, stroke=paint.ink, stroke_width=0.8)
            + svg.path("M-2 2V-2H2", "none", stroke=paint.snow.light, stroke_width=1.2)
            + svg.rect(-1, -1, 2.6, 2.6, paint.ink))


def chimney(size: float, paint: HousePaint, brick: Ramp) -> str:
    """A square stack around the origin: its shadow on the roof, a rim of brick with snow on it, and
    the dark flue."""
    half, rim, flue = size / 2, size * 0.38, size * 0.24
    shade = swept_outline(rectangle(half, half), size * 0.9)
    return (svg.polygon(shade, paint.shadow, 1, opacity=0.5)
            + svg.rect(-half, -half, size, size, brick.mid, size * 0.08, stroke=paint.ink,
                       stroke_width=size * 0.12)
            + svg.rect(-flue, -flue, 2 * flue, 2 * flue, paint.ink)
            + svg.polyline([(-rim, rim), (-rim, -rim), (rim, -rim)], paint.snow.light, size * 0.2))


def light_string(defs: UnitDefs, name: str, path_data: str, spacing: float, size: float,
                 colors: Sequence[str], wire: str | None, digits: int = 1) -> str:
    """Colored bulbs at even distances on a wire. Each color is one dashed stroke of the same
    line."""
    shape = defs.shape(name, svg.path(path_data, None, digits))
    period, every = svg.number(spacing * len(colors)), f"0 {svg.number(spacing)}"
    lamps = "".join(svg.use(shape, stroke=color, stroke_width=size, stroke_dasharray=f"0 {period}",
                            stroke_dashoffset=-spacing * index or None) for index,
                            color in enumerate(colors))
    core = svg.use(shape, svg.translate(-size * 0.12, -size * 0.15), stroke="#fff6dc",
                   stroke_width=size * 0.42,
                   stroke_dasharray=every)
    line = svg.use(shape, stroke=wire, stroke_width=size * 0.3) if wire else ""
    return svg.group(line + lamps + core, None, fill="none")


def scattered(source: Random, count: int, width: float, height: float,
              allowed: Callable[[Point], float],
              overhang: float = 8) -> list[tuple[Point, float]]:
    """Places with a radius each, that keep off each other. `allowed` gives the largest radius at a
    place, 0 where nothing may stand."""
    placed: list[tuple[Point, float]] = []
    for _attempt in range(count * 60):
        if len(placed) == count:
            break
        center = (source.uniform(-overhang, width + overhang),
                  source.uniform(-overhang, height + overhang))
        radius = allowed(center)
        if radius and all(math.dist(center, other) > (radius + other_radius) * 0.72
                          for other, other_radius in placed):
            placed.append((center, radius))
    return placed


# Things in the snow, and the air above everything

def sparkles(defs: UnitDefs, source: Random, width: float, height: float, color: str,
             opacity: float) -> str:
    """Fine grains of light over the whole picture. Their pattern lies slanted, so that no rows
    show."""
    dots = "".join(f"M{source.randrange(3, 150)} {source.randrange(3, 110)}h.1"
                   for _dot in range(13))
    name = defs.prefix + "grain"
    return (svg.element("pattern", {"id": name, "width": 153, "height": 113,
                                    "patternUnits": "userSpaceOnUse",
                                    "patternTransform": "rotate(27)"},
                        svg.path(dots, None, 0, stroke=color, stroke_width=1.7))
            + svg.rect(0, 0, width, height, f"url(#{name})", opacity=opacity))


def snowman(snow: Ramp, shadow: str, ink: str) -> str:
    """From above: a body, a smaller head with a carrot, and a top hat."""
    red = palette.PEPPERMINT.shadow
    return (svg.ellipse(13, 17, 21, 20, shadow, opacity=0.4)
            + svg.circle(0, 0, 18, snow.mid, stroke=snow.shadow, stroke_width=1.5)
            + svg.circle(-3, -4, 12.6, snow.light)
            + svg.path("M-15 9L-27 21M-22 16L-29 15M15-9L28-20M22-15L28-12", None,
                       stroke="#4a3a35", stroke_width=2)
            + svg.path("M-17-6Q0 10 17 6", "none", stroke=red, stroke_width=5)
            + svg.path("M5 3L19 14L2 8Z", "#e08a3c")
            + svg.circle(0, 0, 9.6, "#241f2c", stroke=ink, stroke_width=1)
            + svg.circle(-1, -1.4, 6, "#3d3645", stroke=red, stroke_width=1.6))


def small_snowman(snow: Ramp, shadow: str) -> str:
    """The same figure where it is only 24 units wide."""
    return (svg.circle(5, 7, 12, shadow, opacity=0.4) + svg.circle(0, 0, 11.5, snow.mid)
            + svg.circle(-1.4, -1.8, 9, snow.light)
            + svg.path("M4-3L13-7 7 2Z", "#e08a3c")
            + svg.circle(0, 0, 6, "#241f2c", stroke=palette.PEPPERMINT.shadow, stroke_width=2.4))


def night_air(defs: UnitDefs, width: float, height: float) -> str:
    """Darkness toward the edges, less of it toward the moon in the north-west."""
    edge = defs.radial("edge", (width * 0.46, height * 0.44), width * 0.7,
                       ((0.6, "#0a0f24", 0), (0.82, "#0a0f24", 0.18), (1, "#0a0f24", 0.5)))
    return svg.rect(0, 0, width, height, edge)
