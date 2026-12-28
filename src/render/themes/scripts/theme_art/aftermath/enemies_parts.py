"""What the enemies of this world share: hides, limbs, fur, and scrap metal."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..outline import polar
from ..path_data import NUMBER
from ..shading import GradientStop, UnitDefs
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
# The upper side of a body and its mirror image, as factors for y.
BOTH_SIDES = (1, -1)
# Lobster shells, sore skin and chipped enamel: rust with the red of the bottle.
CORAL = Ramp(mix(palette.RUST.shadow, palette.ENEMY_COLORS["jet"], 0.25),
             mix(palette.RUST.light, palette.ENEMY_COLORS["jet"], 0.6),
             mix(palette.ENEMY_COLORS["jet"], palette.BONE.light, 0.55))

# Smoldering paper and hot metal.
EMBER = mix(palette.ENEMY_COLORS["boss"], palette.ENEMY_COLORS["broodwing"], 0.5)


def hide_ramp(color: str, shade: str, glow: str) -> Ramp:
    """The declared color with a shadow that leans to `shade` and a light that leans to `glow`."""
    return Ramp(mix(color, shade, 0.62), color, mix(color, glow, 0.6))


def rounded_paint(defs: UnitDefs, name: str, half_width: float,
                  stops: Sequence[GradientStop]) -> str:
    """The light on a limb, a pipe or a folded sheet that lies along the X axis. `stops` run from its
    middle line outward, and both sides are alike."""
    return defs.linear(name, (0, 0), (0, -half_width), stops, spread="reflect")


def limb(start: Point, end: Point, start_width: float, belly_width: float, end_width: float) -> str:
    """One segment of a leg, thicker or thinner between its joints than at them."""
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    length = math.hypot(delta_x, delta_y)
    normal_x, normal_y = -delta_y / length / 2, delta_x / length / 2
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)

    def beside(point: Point, width: float) -> Point:
        return point[0] + normal_x * width, point[1] + normal_y * width

    return (f"M{svg.numbers(beside(start, start_width))}Q"
            f"{svg.numbers((*beside(middle, belly_width), *beside(end, end_width)))}"
            f"L{svg.numbers(beside(end, -end_width))}Q"
            f"{svg.numbers((*beside(middle, -belly_width), *beside(start, -start_width)))}Z")


def turned_pair(shape: str, degrees: float, pivot: Point, spread: float = 1) -> str:
    """A shape of the upper side and its mirror image, both turned around the same joint. A
    `spread` below 1 shortens them across the body, as a wing that is raised."""
    return "".join(svg.use(shape, svg.scale(1, side * spread) + svg.rotate(degrees, *pivot))
                   for side in BOTH_SIDES)


def bent_joint(start: Point, end: Point, first_length: float, second_length: float, side: int) -> Point:
    """Where a limb of two segments with fixed lengths bends when it spans from `start` to `end`.
    `side` 1 or -1 picks one of the two possible knees."""
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    distance = min(math.hypot(delta_x, delta_y), first_length + second_length - 0.01)
    along = (first_length ** 2 - second_length ** 2 + distance ** 2) / (2 * distance)
    across = math.sqrt(max(first_length ** 2 - along ** 2, 0)) * side
    unit_x, unit_y = (part / math.hypot(delta_x, delta_y) for part in (delta_x, delta_y))
    return start[0] + unit_x * along - unit_y * across, start[1] + unit_y * along + unit_x * across


def placed_segment(shape: str, start: Point, end: Point) -> str:
    """A shape that is drawn along +X from the origin, laid from one joint toward the next."""
    degrees = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    return svg.use(shape, svg.translate(*start) + svg.rotate(degrees))


def jointed_leg(thigh: str, shin: str, hip: Point, foot: Point, thigh_length: float, shin_length: float,
                side: int) -> str:
    """A leg whose foot stands at a given place. The segments keep their length, only the knee moves."""
    knee = bent_joint(hip, foot, thigh_length, shin_length, side)
    return placed_segment(shin, knee, foot) + placed_segment(thigh, hip, knee)


def tufted_fur(source: random.Random, center_x: float, reach_x: float, reach_y: float, tuft_count: int,
               depth: float) -> str:
    """The rim of a furry body from above: curved locks that lean back, on both sides alike."""
    def placed(reach: float, degrees: float, side: int) -> Point:
        unit_x, unit_y = polar(reach, degrees)
        return center_x + reach_x * unit_x, side * reach_y * unit_y

    base = 1 - depth
    front_side = f"M{svg.numbers((center_x + reach_x * base, 0))}"
    returning_side = ""
    for index in range(tuft_count):
        start, belly, tip, end = (180 * (index + share) / tuft_count for share in (0, 0.63, 1.15, 1))
        length = source.uniform(0.92, 1.04)
        front_side += (f"Q{svg.numbers((*placed(1.02, belly, -1), *placed(length, tip, -1)))}"
                       f"L{svg.numbers(placed(base, end, -1))}")
        lock_back = (f"L{svg.numbers(placed(length, tip, 1))}"
                     f"Q{svg.numbers((*placed(1.02, belly, 1), *placed(base, start, 1)))}")
        returning_side = lock_back + returning_side
    return front_side + returning_side + "Z"


# How far a stored half reaches over the axis, so that no gap shows between it and its mirror image.
HALF_OVERLAP = 0.1


def shaggy_half(source: random.Random, upper_side: Sequence[Point], lock_count: int, depth: float) -> str:
    """The upper half of a furry outline that is symmetric about the X axis: locks that lean back along any
    line. `upper_side` runs from the front to the rear, as for symmetric_outline. Pass the result to
    mirrored_outline."""
    steps = 12
    line: list[Point] = []
    for index in range(len(upper_side) - 1):
        before, start = upper_side[max(index - 1, 0)], upper_side[index]
        end, after = upper_side[index + 1], upper_side[min(index + 2, len(upper_side) - 1)]
        line += [_between(before, start, end, after, step / steps) for step in range(steps)]
    line.append(upper_side[-1])
    walked = [0.0]
    for start, end in zip(line, line[1:]):
        walked.append(walked[-1] + math.dist(start, end))

    def beside(share: float, outward: float) -> Point:
        place = min(max(share, 0), 1) * walked[-1]
        index = min(next(index for index, length in enumerate(walked) if length >= place), len(line) - 2)
        delta_x, delta_y = line[index + 1][0] - line[index][0], line[index + 1][1] - line[index][1]
        length = math.hypot(delta_x, delta_y) or 1
        return (line[index][0] - delta_y / length * outward,
                min(line[index][1] + delta_x / length * outward, HALF_OVERLAP))

    path_data = f"M{svg.numbers((upper_side[0][0], HALF_OVERLAP))}"
    for index in range(lock_count):
        belly = beside((index + 0.6) / lock_count, 0.35 * depth)
        tip = beside((index + source.uniform(1.1, 1.3)) / lock_count, source.uniform(0.3, 0.6) * depth)
        end = beside((index + 1) / lock_count, -0.5 * depth)
        # The last lock ends flat, or the two halves would leave a notch at the axis.
        path_data += (f"Q{svg.numbers((*belly, *upper_side[-1]))}" if index == lock_count - 1 else
                      f"Q{svg.numbers((*belly, *tip))}L{svg.numbers(end)}")
    return f"{path_data}L{svg.numbers((upper_side[-1][0], HALF_OVERLAP))}Z"


def smooth_half(upper_side: Sequence[Point]) -> str:
    """The upper half of a smooth outline. The curve runs on into the mirror image without a corner."""
    mirrored = [(point_x, -point_y) for point_x, point_y in (upper_side[1], upper_side[-2])]
    whole = [mirrored[0], *upper_side, mirrored[1]]
    segments = svg.smooth_path(whole, closed=False).split("C")[1]
    values = [float(value) for value in NUMBER.findall(segments)][6:-6]
    return (f"M{svg.numbers((upper_side[0][0], HALF_OVERLAP))}L{svg.numbers(upper_side[0])}"
            f"C{svg.numbers(values)}L{svg.numbers((upper_side[-1][0], HALF_OVERLAP))}Z")


def mirrored_outline(defs: UnitDefs, name: str, upper_half: str) -> str:
    """Stores one half of an outline without paint. `raised` paints it."""
    return defs.mirrored_shape(name, svg.path(upper_half, None))


def paired(defs: UnitDefs, name: str, upper_markup: str) -> str:
    """A painted part and its mirror image, stored once. For short markup shading.mirrored_pair is smaller."""
    return svg.use(defs.mirrored_shape(name, upper_markup))


def raised(outline: str, fill: str, ink_width: float = 0.85, shade_width: float = 0,
           shade_opacity: float = 0.4) -> str:
    """A stored outline as a part that lies on another one: the darkening around it, its ink, its fill."""
    shade = svg.use(outline, None, fill=INK, stroke=INK, stroke_width=2 * (ink_width + shade_width),
                    opacity=shade_opacity) if shade_width else ""
    return (shade + svg.use(outline, None, stroke=INK, stroke_width=2 * ink_width)
            + svg.use(outline, None, fill=fill))


def _between(before: Point, start: Point, end: Point, after: Point, share: float) -> Point:
    """A point of the smooth curve through four points, the one svg.smooth_path draws."""
    weights = ((-share + 2 * share ** 2 - share ** 3) / 2, (2 - 5 * share ** 2 + 3 * share ** 3) / 2,
               (share + 4 * share ** 2 - 3 * share ** 3) / 2, (share ** 3 - share ** 2) / 2)
    points = (before, start, end, after)
    return (sum(weight * point[0] for weight, point in zip(weights, points)),
            sum(weight * point[1] for weight, point in zip(weights, points)))


def dots(centers: Sequence[Point]) -> str:
    """Round spots as one path: a line of no length, which the round pen turns into a disc."""
    return "".join(f"M{svg.numbers(center)}h0" for center in centers)


def rivet_heads(centers: Sequence[Point], radius: float, paint: Ramp) -> str:
    """A dark foot and a light top for each rivet, without a lit side."""
    path_data = dots(centers)
    return (svg.path(path_data, "none", stroke=paint.shadow, stroke_width=2 * radius)
            + svg.path(path_data, "none", stroke=paint.light, stroke_width=radius))


def contact_shade(path_data: str, width: float, opacity: float = 0.4) -> str:
    """The darkening right around a part that lies on another. It is centered, because units turn."""
    return svg.path(path_data, INK, stroke=INK, stroke_width=2 * width, opacity=opacity)


def pinprick_eyes(centers: Sequence[Point], radius: float) -> str:
    """The pupils of wide open eyes."""
    return svg.path(dots(centers), "none", stroke=INK, stroke_width=2 * radius)
