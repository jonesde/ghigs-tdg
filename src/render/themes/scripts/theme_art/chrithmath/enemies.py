"""Toys attack: wind-up tin, plush, paper and wood. Drawn in world units, facing +X."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any, NamedTuple

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..ink_bounds import path_points
from ..outline import ellipse_points, inset_outline, polar, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK


def material(color: str, glow: str = palette.ICING.light) -> Ramp:
    """The three heights of a declared color. The shadow leans toward chocolate, the light toward
    `glow`, so neither turns gray."""
    return Ramp(mix(color, palette.CHOCOLATE.mid, 0.45), color, mix(color, glow, 0.38))


def mirrored_fur(defs: UnitDefs, name: str, upper_path: str) -> str:
    """defs.mirrored_shape for an outline that `upper_path` draws from the axis to the axis. The halves
    overlap there, or a hairline would show."""
    start_x = upper_path[1:].split(" ", 1)[0]
    return defs.mirrored_shape(name, svg.path(f"M{start_x} .3L{upper_path[1:]}v.3", None, digits=1))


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


def grizzly_ted() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "tank")
    color = palette.ENEMY_COLORS["tank"]
    plush = material(color, mix(palette.ICING.light, palette.GOLD.light, 0.45))
    low_fur, dark_fur = mix(plush.mid, plush.shadow, 0.4), mix(plush.mid, plush.shadow, 0.95)

    torso_side = [(3.4, 0), (2.4, -5.4), (-1.4, -8.4), (-6, -9.3), (-10.6, -8.3), (-13.6, -4.8),
                  (-14.4, 0)]
    torso = mirrored_fur(defs, "torso", fur_outline(torso_side, [
        Lock(0.5, 2.8, 1), Lock(0.6, 2.4, 0.8)]))
    back = defs.radial("back", (-5, 0), 11, ((0, plush.mid), (0.6, low_fur), (1, dark_fur)))
    tail = svg.circle(-14.2, 0, 1.9, plush.light, **ink_line(INK, 0.9))
    armor = defs.shape("armor", tin_plate(defs))
    limb_side = [(12, 0), (11, -2.8), (8, -3.9), (4.4, -3.3), (0.6, -2.9), (-1.6, 0)]
    limb = mirrored_fur(defs, "limb", fur_outline(limb_side, [Lock(0.46, 2, 0.9), Lock(0.6, 2.2, 1.1)]))
    limb_fur = defs.radial("limb-fur", (8.4, 0), 8, ((0, mix(color, plush.light, 0.35)), (0.45, color),
                                                     (0.7, low_fur), (1, dark_fur)))
    toes = svg.path("M9.4-1.9 11-2.2M9.8 0H11.7M9.4 1.9 11 2.2", None, stroke=dark_fur, stroke_width=0.6)
    leg = defs.shape("leg", edged_shape(limb, limb_fur, plush.light, 0.9, 0.4) + toes)
    claw_lines = "M11-2.4 13.2-2.9M11.8 0H14.2M11 2.4 13.2 2.9"
    claws = "".join(svg.path(claw_lines, None, stroke=paint, stroke_width=width)
                    for paint, width in ((INK, 1.9), (palette.ICING.light, 0.9)))
    head = defs.shape("head", bear_head(defs, plush))
    key = defs.shape("key", winding_key())

    def draw(pose: Pose) -> str:
        reach = pose.reach
        legs = ""
        for side, hip_x, lag in ((1, -11, 200), (-1, -11, 20), (1, 0, 0), (-1, 0, 160)):
            stride, blow = pose.stride(lag), reach if hip_x == 0 else 0
            place = svg.translate(hip_x + 2.4 * stride + 3.4 * blow, side * (4.3 + 0.8 * blow))
            legs += svg.group((claws if blow > 0 else "") + svg.use(leg),
                              place + svg.rotate(side * (42 - 7 * stride - 8 * blow))
                              + svg.scale(1 + 0.05 * pose.lift(lag)))
        plates = ""
        for index, (center_x, width) in enumerate(((-10.8, 0.82), (-6.8, 0.96), (-2.6, 0.9))):
            shift = center_x + 0.45 * pose.stride(80 * index) + 0.6 * reach
            plates += svg.use(armor, svg.translate(shift) + svg.scale(1, width))
        turning_key = svg.use(key, svg.translate(-6.4 + 0.6 * reach)
                              + svg.rotate(pose.cycle() + 24 * reach))
        nod = 7.6 + 0.35 * pose.stride(100) + (0.5 if reach > 0 else 1.6) * reach
        return (legs + tail + edged_shape(torso, back, plush.light, 0.9, 0.4) + plates + turning_key
                + svg.use(head, svg.translate(nod)))

    return enemy_record("tank", defs, color, draw)


def tin_plate(defs: UnitDefs) -> str:
    """One riveted band of the armor. It lies across the back and bends down at both sides."""
    tin = palette.TIN
    low_tin = mix(tin.shadow, INK, 0.2)
    paint = defs.linear("tin", (0, -7.6), (0, 7.6), (
        (0, low_tin), (0.1, tin.shadow), (0.3, tin.mid), (0.5, tin.light), (0.7, tin.mid),
        (0.9, tin.shadow), (1, low_tin)))
    band = ("M-2.8-6.6Q-3-7.6-2-7.6H1.4Q2.2-7.4 2.4-6.4 3.4 0 2.4 6.4 2.2 7.4 1.4 7.6H-2"
            "Q-3 7.6-2.8 6.6-1.8 0-2.8-6.6Z")
    front_edge = "M1.6-6.6Q2.6 0 1.6 6.6"
    rivets = "".join(svg.circle(-0.6, side * 5.8, 0.7, tin.light, stroke=low_tin, stroke_width=0.5)
                     for side in (-1, 1))
    return (svg.path(band, None, stroke=INK, stroke_width=2.4, opacity=0.3)
            + svg.path(band, paint, **ink_line(INK, 0.65))
            + svg.path(front_edge, "none", stroke=tin.light, stroke_width=0.6) + rivets)


def winding_key() -> str:
    """The brass key in his back, seen from above: two flat wings with a hole each, and the shaft."""
    gold = palette.GOLD
    grip = "M-.8 0-2.5-3.9Q-2.9-5.9-1-6.1H1Q2.9-5.9 2.5-3.9L.8 0 2.5 3.9Q2.9 5.9 1 6.1H-1Q-2.9 5.9-2.5 3.9Z"
    holes = "".join(svg.circle(0, side * 4.3, 0.65, INK) for side in (-1, 1))
    return (svg.path(grip, None, stroke=INK, stroke_width=3.4, opacity=0.35)
            + svg.path(grip, gold.mid, **ink_line(INK, 0.85))
            + svg.path(grip, "none", stroke=gold.light, stroke_width=0.7, transform="scale(.82 .9)") + holes
            + svg.circle(0, 0, 1.5, gold.shadow, stroke=INK, stroke_width=0.5)
            + svg.circle(0, 0, 0.8, gold.light))


def bear_head(defs: UnitDefs, plush: Ramp) -> str:
    """From above: a round skull with the ears at its rear corners, the light muzzle in front."""
    skull_side = ellipse_points((0, 0), 6.7, -7.3, 12)[:7]
    skull = mirrored_fur(defs, "skull", fur_outline(
        skull_side, [Lock(0.34, 2, 0.7), Lock(0.43, 2.2, 0.9)]))
    pale = mix(plush.light, palette.ICING.light, 0.15)
    fur = defs.radial("fur", (0.5, 0), 7.6, ((0, pale), (0.5, plush.light), (1, plush.mid)))
    ear = (svg.circle(-4.2, 6.6, 3.2, plush.mid, **ink_line(INK, 1))
           + svg.circle(-4.2, 6.6, 2.9, None, fill_opacity=0, stroke=plush.light, stroke_width=0.4)
           + svg.circle(-4.4, 6.9, 1.8, mix(plush.light, palette.ICING.mid, 0.45), stroke=plush.shadow,
                        stroke_width=0.5))
    cream = mix(palette.ICING.mid, plush.light, 0.25)
    muzzle = (svg.ellipse(5.6, 0, 2.8, 3.6, cream, stroke=plush.shadow, stroke_width=0.6)
              + svg.path("M4.4-2.8Q2.6 0 4.4 2.8 3.8 0 4.4-2.8Z", mix(plush.mid, cream, 0.4))
              + svg.line(4.2, 0, 6.6, 0, plush.shadow, 0.45) + svg.ellipse(7.5, 0, 1.2, 1.8, INK)
              + svg.ellipse(7.1, 0, 0.3, 0.8, plush.shadow))
    eye = (svg.circle(3, 4.3, 1.2, INK) + svg.circle(2.8, 4.1, 0.42, palette.ICING.light))
    return (mirrored_pair(ear) + part_shadow(skull, 1.2, 0.3) + edged_shape(skull, fur, pale, 0.9, 0.4)
            + stitches("M-5.6 0H1.4", plush.shadow) + mirrored_pair(eye) + muzzle)


# Paper

def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


TAIL_LENGTH, TAIL_STEPS, TAIL_SWING = 7.4, 8, 65


def paper_kite() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "flyer")
    color = palette.ENEMY_COLORS["flyer"]
    red = palette.PEPPERMINT
    front_paper = (palette.ICING.light, color)
    rear_paper = (mix(color, palette.WOOD.light, 0.2), mix(color, palette.WOOD.light, 0.42))
    snowflake = defs.shape("snowflake", svg.path(snowflake_path(1.6), None, stroke=palette.ICING.light,
                                                 stroke_width=0.45))
    bows = [defs.shape(name, ribbon_bow(ramp))
            for name, ramp in (("red-bow", red), ("green-bow", palette.FIR))]
    bell = defs.shape("bell", jingle_bell())

    def tail(rear: Point, pose: Pose) -> str:
        """A string of three bows. The wave runs from the sail to the end."""
        turn = 45 * pose.index if pose.action == "walk" else 60 * pose.index - 40
        string, slopes = [rear], []
        for step in range(TAIL_STEPS):
            swing = TAIL_SWING * ((step + 0.5) / TAIL_STEPS) ** 0.5
            slopes.append(swing * math.sin(math.radians(turn - 28 * step)))
            string.append(polar(-TAIL_LENGTH / TAIL_STEPS, slopes[-1], string[-1]))
        path_data = svg.smooth_path(string, closed=False)
        markup = "".join(svg.path(path_data, "none", 1, stroke=paint, stroke_width=width)
                         for paint, width in ((INK, 1.4), (palette.WOOD.light, 0.5)))
        for step, size, bow in ((8, 0.54, bows[0]), (5, 0.64, bows[1]), (2, 0.76, bows[0])):
            slope = (slopes[step - 1] + slopes[min(step, 7)]) / 2
            place = svg.translate(*string[step]) + svg.rotate(slope)
            markup += svg.use(bow, place + svg.scale(size))
        return markup

    def draw(pose: Pose) -> str:
        jab = pose.reach
        nose, heart, rear = (12 + 0.5 * jab, 0.0), (6.2 + 0.5 * jab, 0.0), (-4.9 + 0.5 * jab, 0.0)
        sides, bellies = [], []
        for side, lag in ((1, 0), (-1, 130)):
            sides.append((heart[0] - 0.6 + 0.8 * pose.stride(lag) - 1.8 * jab,
                          side * (9.7 - 0.8 * pose.lift(lag + 40) - 0.6 * jab)))
            bellies.append(pose.stride(lag + 70) if pose.action == "walk" else -jab)
        billows = [(middle[0] - 0.3 - 0.5 * belly, middle[1] * (1.06 + 0.1 * belly))
                   for middle, belly in ((between(rear, corner, 0.52), belly)
                                         for corner, belly in zip(sides, bellies))]
        outline = [nose, sides[0], billows[0], rear, billows[1], sides[1]]
        cloth, seam, paper = (inset_outline(outline, distance) for distance in (0.5, 1.15, 1.8))
        sail = (svg.path(sail_path(outline), palette.ICING.light, 1, **ink_line(INK, 0.9))
                + svg.path(sail_path(cloth), red.shadow, 1) + hem_stitches(seam, red.light)
                + svg.path(sail_path(paper), rear_paper[0], 1))
        front_facets, side_facets, rear_facets, prints = "", "", "", ""
        for corner, billow, belly, side in ((paper[1], paper[2], bellies[0], 1),
                                            (paper[5], paper[4], bellies[1], -1)):
            front_crease = between(paper[0], corner, 0.5 + 0.08 * belly)
            rear_bend = between(paper[3], billow, 0.5)
            rear_crease = between(rear_bend, between(billow, corner, 0.5), 0.5)
            front_facets += svg.polygon_path([heart, paper[0], front_crease])
            side_facets += svg.polygon_path([heart, corner, front_crease])
            rear_facets += (f"M{svg.numbers((*heart, *paper[3]))}"
                            f"Q{svg.numbers((*rear_bend, *rear_crease))}Z")
            prints += svg.use(snowflake, svg.translate(3.2 + 0.5 * jab, side * (2.6 + 0.2 * belly)))
        sail += (svg.path(front_facets, front_paper[0], 1) + svg.path(side_facets, front_paper[1], 1)
                 + svg.path(rear_facets, rear_paper[1], 1) + prints)
        shaded, spars = (spar_path(heart, *ends) for ends in (
            (paper[0], paper[3], paper[1], paper[5]),
            ((cloth[0][0] - 0.7, 0), (cloth[3][0] + 0.7, 0), between(cloth[1], heart, 0.06),
             between(cloth[5], heart, 0.06))))
        frame = svg.path(shaded, None, 1, stroke=palette.CHOCOLATE.mid, stroke_width=2, opacity=0.18,
                         stroke_linecap="butt") + "".join(
            svg.path(spars, None, 1, stroke=paint, stroke_width=width)
            for paint, width in ((palette.CHOCOLATE.mid, 1.05), (palette.WOOD.light, 0.4)))
        frame = svg.group(frame, None, fill="none")
        wisps = ""
        if jab == 1:
            wisps = mirrored_pair(svg.path("M3.4-10.2Q-3-12.4-10-10.6-3-11.2 3.4-10.2Z"
                                           "M-1.6-8Q-6-8.6-11-7.2-6-7.6-1.6-8Z",
                                           palette.ICING.light, opacity=0.6))
        return wisps + tail(rear, pose) + sail + frame + svg.use(bell, svg.translate(heart[0] + 0.5))

    return enemy_record("flyer", defs, color, draw)


def sail_path(corners: Sequence[Point]) -> str:
    """Nose, side, the point the rear edge bends toward, tail end, and the same on the other side."""
    nose, right, right_belly, rear, left_belly, left = (svg.numbers(corner) for corner in corners)
    return f"M{nose}L{right}Q{right_belly} {rear}Q{left_belly} {left}Z"


def spar_path(heart: Point, front: Point, rear: Point, right: Point, left: Point) -> str:
    """The long spar, and the one across it that bows forward."""
    return (f"M{svg.numbers((*front, *rear))}M{svg.numbers(right)}Q{svg.numbers((heart[0] + 1, 0))} "
            f"{svg.numbers(left)}")


def hem_stitches(corners: Sequence[Point], color: str) -> str:
    """The same number of whole stitches on both sides, four in front and five behind."""
    nose, right, right_belly, rear, left_belly, left = (svg.numbers(corner) for corner in corners)
    edges = ((f"M{nose}L{right}", 4), (f"M{nose}L{left}", 4), (f"M{rear}Q{right_belly} {right}", 5),
             (f"M{rear}Q{left_belly} {left}", 5))
    lines = "".join(svg.path(path_data, None, 1, pathLength=count) for path_data, count in edges)
    return svg.group(lines, None, fill="none", stroke=color, stroke_width=0.45, stroke_dasharray=".5 .5",
                     stroke_dashoffset=-0.25)


def snowflake_path(radius: float) -> str:
    """Six arms with a pair of barbs each."""
    path_data = ""
    for index in range(6):
        tip, fork = polar(radius, 60 * index), polar(radius * 0.55, 60 * index)
        path_data += f"M0 0L{svg.numbers(tip)}"
        for side in (-1, 1):
            barb = polar(radius * 0.42, 60 * index + side * 55, fork)
            path_data += f"M{svg.numbers(fork)}L{svg.numbers(barb)}"
    return path_data


def ribbon_bow(ramp: Ramp) -> str:
    """Two loops across the string, creased toward the knot."""
    loops = ("M0-.3C-1.6-1-1.5-2.7-1-2.9-.2-3.1.9-2.9 1.1-2.7 1.5-2 1-.8 0-.3Z"
             "M0 .3C-1.6 1-1.5 2.7-1 2.9-.2 3.1.9 2.9 1.1 2.7 1.5 2 1 .8 0 .3Z")
    return (svg.path(loops, ramp.mid, **ink_line(INK, 0.6))
            + svg.path("M0-.6V-2M0 .6V2", None, stroke=ramp.light, stroke_width=0.6)
            + svg.circle(0, 0, 0.75, ramp.mid, stroke=INK, stroke_width=0.45))


def jingle_bell() -> str:
    """A round bell, all shine at this size."""
    gold = palette.GOLD
    return (svg.circle(0, 0, 1.3, gold.mid, **ink_line(INK, 0.55))
            + svg.circle(0, 0, 0.9, gold.light) + svg.circle(0, 0, 0.4, palette.ICING.light))


def build() -> dict[str, Any] | None:
    return {"enemies": {"tank": grizzly_ted(), "flyer": paper_kite()}}
