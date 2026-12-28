"""Irradiated wildlife on the lanes and scrap flyers above them."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import polar, seeded_random, symmetric_outline
from ..shading import UnitDefs, edged_outline, ink_line, mirrored_pair
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
ASH = palette.CONCRETE
# Smoldering paper and hot metal.
EMBER = mix(palette.ENEMY_COLORS["boss"], palette.ENEMY_COLORS["broodwing"], 0.5)
CHAR = mix(INK, palette.SCRAP_WOOD.shadow, 0.5)
# The upper side of a body and its mirror image, as factors for y.
BOTH_SIDES = (1, -1)


def hide_ramp(color: str, shade: str, glow: str) -> Ramp:
    """The declared color with a shadow that leans to `shade` and a light that leans to `glow`."""
    return Ramp(mix(color, shade, 0.62), color, mix(color, glow, 0.6))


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


def bad_bug() -> dict[str, Any]:
    """From above: a stout acid-green beetle whose neck shield wears an angry face. The black
    slanted brows over yellow eyes have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "minion")
    acid = hide_ramp(palette.ENEMY_COLORS["minion"], "#2b2a0c", "#fbffc4")
    dusk = mix(acid.mid, acid.shadow, 0.5)

    # The inner edge keeps its distance from the axis, or the ink of one case covers the other case.
    case_outline = [(2.4, -0.42), (2.7, -3.2), (1, -5.4), (-2.4, -6.2), (-6, -5.4), (-8.7, -3.1),
                    (-9.7, -1.1), (-9, -0.42)]
    shell = defs.radial("shell", (-0.8, -1.2), 8.8, (
        (0, acid.light), (0.3, mix(acid.mid, acid.light, 0.6)), (0.58, acid.mid), (0.8, dusk),
        (1, mix(acid.shadow, palette.RUST.mid, 0.35))))
    ridge = limb((1.8, -3.6), (-8, -2.2), 0.1, -1.8, 0.1)
    gloss = limb((1.6, -1.8), (-6.4, -1.6), 0.3, 1.4, 0.1)
    boil_paint = defs.radial("boil-paint", (0, 0), 1.2, (
        (0, "#fdffd2"), (0.3, "#eef27c"), (0.62, mix(acid.mid, acid.light, 0.3)),
        (0.8, acid.shadow, 0.9), (1, acid.shadow, 0)))
    boil = defs.shape("boil", svg.circle(0, 0, 1.2, boil_paint))
    places = ((-0.4, -4.1, 0.8), (-2.6, -4.8, 0.65), (-2.4, -3, 1.2), (-4.9, -3.9, 0.95), (-5.4, -2, 0.6))
    boils = "".join(svg.use(boil, svg.translate(center_x, center_y) + svg.scale(radius))
                    for center_x, center_y, radius in places)
    speckles = "M-8.6-1.6h0M-7.9-2.5h.3M-7.2-1.5h0M-6.9-3.7h.2M-6.7-2.6h0M-8-1h.2M-5.9-4.6h0"
    case = defs.shape("case", (
        edged_outline(case_outline, shell, INK, mix(acid.light, acid.mid, 0.25), 0.85, 0.35, smooth=True)
        + svg.path(ridge, acid.shadow, opacity=0.6) + svg.path(gloss, "#fff", opacity=0.45) + boils
        + svg.path(speckles, "none", stroke=mix(palette.RUST.mid, acid.shadow, 0.25), stroke_width=0.5)))
    hind_wings = defs.shape("hind-wings", (
        svg.path("M2 0Q-4-4.4-9.4-3-11 0-9.4 3-4 4.4 2 0Z", palette.CANVAS.light, stroke=INK,
                 stroke_width=0.8)
        + svg.path("M1 0H-10M-2 0-9-1.7M-2 0-9 1.7", "none", stroke=palette.CANVAS.shadow,
                   stroke_width=0.4)))

    shield = symmetric_outline([(8.4, 0), (8, -2.8), (6.2, -5.1), (3.3, -5.8), (1.1, -4.5), (0.6, 0)])
    plate = defs.radial("shield", (3, 0), 6.6, (
        (0, acid.light), (0.5, mix(acid.mid, acid.light, 0.35)), (0.8, acid.mid), (1, dusk)))
    eye = (svg.path("M7-1.2 3.4-4.6Q4.3-5.6 5.8-4.8 7.7-3.6 7.7-1.5 7.5-1 7-1.2Z", palette.HAZARD,
                    stroke=INK, stroke_width=0.5)
           + svg.circle(6.1, -3.1, 0.8, INK) + svg.circle(6.4, -3.4, 0.28, "#fff"))
    brow = svg.path("M7.6-.5Q4.6-1.3 1.9-4.8 5.2-4.4 7.6-.5Z", INK, stroke=INK, stroke_width=0.5)
    neck = defs.shape("neck", svg.path("M2.6-6.2Q-1 0 2.6 6.2Z", INK, opacity=0.4)
                      + edged_outline(shield, plate, INK, acid.light, 0.85, 0.4, smooth=True)
                      + mirrored_pair(eye + brow))
    jaw = defs.shape("jaw", svg.path(
        "M7.2-3Q10-3.9 11.2-.5 10.3-1.3 9.6-1.4L9.2-.8 8.6-1.5 7.4-1.1Z", palette.BONE.light,
        **ink_line(INK, 0.55)))
    antennae = defs.shape("antennae", mirrored_pair(
        svg.path("M7-3.4Q9.2-4.6 9.9-7V-7.1", "none") + svg.circle(9.9, -7.2, 0.3, None)))

    def legs(pose: Pose) -> str:
        """Six jointed legs that step in alternating threes. The small extra lag from front to rear
        keeps them from moving like one part."""
        thighs = shins = claws = ""
        for side in BOTH_SIDES:
            for index, (hip, thigh_degrees, shin_degrees) in enumerate((
                    ((2.8, -4), -72, -18), ((-1.6, -4.6), -80, -128), ((-5, -4), -112, -168))):
                lag = 22.5 + 14 * index + (180 if (index + (side > 0)) % 2 else 0)
                swing = 17 * pose.stride(lag) + 12 * pose.reach * (1 - index)
                reach = 1 + 0.06 * pose.lift(lag)
                knee = polar(3.7 * reach, thigh_degrees + swing, hip)
                ankle = polar(2.6 * reach, shin_degrees + swing * 1.4, knee)
                claw = polar(0.8, shin_degrees + swing * 1.4 + (35 if index else -35), ankle)
                joints = [(joint_x, side * joint_y) for joint_x, joint_y in (hip, knee, ankle, claw)]
                thighs += limb(joints[0], joints[1], 1.3, 2.5, 1.4)
                shins += limb(joints[1], joints[2], 1.3, 1.5, 0.7)
                claws += svg.polygon_path(joints[2:], closed=False)
        segments = "".join(svg.path(path_data, paint) for path_data, paint in (
            (shins, mix(acid.mid, acid.shadow, 0.35)), (thighs, acid.mid)))
        return (svg.path(claws, "none", stroke=INK, stroke_width=0.9)
                + svg.group(segments, None, **ink_line(INK, 0.525)))

    def draw(pose: Pose) -> str:
        case_degrees = 1.4 + 1.2 * pose.stride(60) + 10 * max(pose.reach, 0)
        if pose.action == "walk":
            jaw_degrees = 5 * pose.stride(150)
        else:
            jaw_degrees = (-26, 16, 0)[pose.index]
        feelers = "".join(
            svg.use(antennae, svg.translate(0.3 * pose.stride(100)), stroke=paint, stroke_width=width,
                    fill=paint) for paint, width in ((INK, 1.4), (acid.mid, 0.65)))
        head = turned_pair(jaw, jaw_degrees, (7, -2)) + feelers + svg.use(neck)
        lunge = svg.translate(0.7 * pose.reach) if pose.reach else None
        return (legs(pose) + svg.use(hind_wings) + turned_pair(case, case_degrees, (2.6, 0))
                + svg.group(head, lunge))

    return enemy_record("minion", defs, palette.ENEMY_COLORS["minion"], draw)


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


def burnt_wing(defs: UnitDefs, name: str, margin: Sequence[Point], field: str, veins: str,
               vein_color: str, burn: str) -> str:
    """The wing on the upper side, like paper that burned from the rim: one charred band with an
    edge of ash, a glow where it meets the paper, and a burn that looks like an eye."""
    # The outline lies inside its clip path, because `use` cannot fetch a shared group into one.
    shape = f"{defs.prefix}{name}-outline"
    area = defs.clip(f"{name}-area", svg.path(svg.smooth_path(margin), None, id=shape))
    # Strokes on the outline, cut off outside it, give bands of the same width all around.
    bands = "".join(svg.use(shape, None, fill="none", stroke=paint, stroke_width=2 * width)
                    for paint, width in ((palette.RUST.light, 1.15), (CHAR, 0.95), (ASH.shadow, 0.22)))
    inside = svg.path(veins, "none", stroke=vein_color, stroke_width=0.25) + bands + burn
    return defs.shape(name, svg.use(shape, None, stroke=INK, stroke_width=1.6)
                      + svg.use(shape, None, fill=field)
                      + svg.group(inside, None, clip_path=area))


def ash_moth() -> dict[str, Any]:
    """From above: a pale dusty moth whose wings look like burnt paper. The light wings with one
    dark rim and two staring burns have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "flyer")
    dust = hide_ramp(palette.ENEMY_COLORS["flyer"], "#4a2f14", "#fffbe6")
    pale = mix(dust.light, palette.BONE.light, 0.5)
    fur = Ramp(mix(ASH.shadow, INK, 0.6), mix(ASH.shadow, INK, 0.15), ASH.light)

    large_burn = (svg.circle(2.4, -7, 2.1, EMBER) + svg.circle(2.5, -7, 1.55, INK)
                  + svg.circle(3, -6.6, 0.45, "#fff"))
    small_burn = svg.circle(-6.8, -5.4, 1, CHAR, stroke=palette.RUST.light, stroke_width=0.5)
    fore = burnt_wing(
        defs, "forewing",
        [(4, -0.6), (6.3, -4.8), (8.2, -8.8), (8.9, -11.5), (7.8, -12.5), (5.8, -11.8), (4, -12.2),
         (2.4, -11.2), (0.4, -11.1), (-0.8, -9.5), (-2.6, -8.9), (-3, -7.2), (-4.2, -5.8), (-3.2, -0.6)],
        defs.radial("fore", (1, -1), 12.8, (
            (0, palette.BONE.light), (0.6, pale), (0.85, mix(pale, dust.mid, 0.6)), (1, dust.mid))),
        "M3.6-2Q5.6-7 7.6-10.8M2.8-2Q3.4-8 5.6-11.2M1-2Q-.4-6 .2-10.2M-.6-2Q-2.2-4.6-2.4-7.6", dust.mid,
        large_burn)
    hind = burnt_wing(
        defs, "hindwing",
        [(0.8, -0.6), (-1, -5), (-2.8, -9.4), (-4.6, -10.2), (-6, -9.1), (-7.8, -9), (-8.7, -7.5),
         (-10.4, -6.8), (-10.7, -5.2), (-11.8, -4), (-11.6, -2), (-8, -0.6), (-3.4, -0.3)],
        defs.radial("hind", (-1, -1), 11, (
            (0, dust.light), (0.5, mix(dust.mid, dust.light, 0.4)), (1, dust.mid))),
        "M-1.4-1.4Q-2.4-6-4.6-9.2M-2-1.2Q-5-5-8.8-7M-2.6-1Q-7-1.8-10.8-3.4",
        mix(dust.mid, dust.shadow, 0.4), small_burn)

    source = seeded_random(WORLD, "flyer", "fur")
    tail = defs.height_barrel("tail", Ramp(fur.shadow, fur.mid, mix(fur.mid, fur.light, 0.7)), 2.2)
    segments = "".join(svg.ellipse(center_x, 0, 1.9, half_width, None)
                       for center_x, half_width in ((-7.6, 1), (-6.1, 1.55), (-4.5, 1.9), (-2.9, 2.1)))
    abdomen = "M0-2.2H-2.7Q-7.4-2.2-9.4 0-7.4 2.2-2.7 2.2H0Z"
    comb = defs.shape("comb", svg.path(
        "M8.6-.7Q11.6-1.4 12.5-5.6M9.3-1 9.8-3M10.5-1.8 10.7-4M11.6-3.2 11.5-5.2M10.2-1.4 11.6-1"
        "M11.3-2.6 12.6-2.4", "none"))
    # The bright shaft starts inside the head and its ink outside, so that nothing parts the two.
    bright_comb = svg.use(comb) + svg.path("M7.4-.5 8.7-.75", None)
    antenna = defs.shape("antenna", svg.use(comb, None, stroke=INK, stroke_width=1.35)
                         + svg.group(bright_comb, None, stroke=palette.BONE.light, stroke_width=0.55))
    eye = (svg.circle(6.8, -1.6, 1.1, palette.HAZARD, stroke=INK, stroke_width=0.6)
           + svg.circle(7.2, -1.6, 0.32, "#fff"))
    contact = defs.radial("contact", (0, 0), 1, ((0, INK, 0.6), (0.7, INK, 0.5), (1, INK, 0)))
    body = defs.shape("body", (
        svg.ellipse(0, 0, 1, 1, contact, transform="translate(-.6)scale(6 5.4)")
        + svg.path(abdomen, INK, stroke=INK, stroke_width=1.5)
        + svg.group(segments, None, fill=tail, stroke=fur.shadow, stroke_width=0.35)
        + svg.ellipse(6.2, 0, 2.1, 2, mix(fur.mid, fur.light, 0.3), stroke=INK, stroke_width=0.8)
        + mirrored_pair(eye)
        + svg.path(tufted_fur(source, 0.9, 3.9, 3.4, 7, 0.2), fur.mid, **ink_line(INK, 0.65))
        + svg.path(tufted_fur(source, 1.1, 3, 2.5, 6, 0.24), mix(fur.mid, fur.light, 0.55))
        + svg.path(tufted_fur(source, 1.3, 1.9, 1.5, 5, 0.26), fur.light)))

    def cloud(growth: float, shift: float) -> str:
        """Ash blown forward from the head, wider the further it gets."""
        lobes = ((8.8, 0, 1), (10.3, 1, 1.4), (11.7, 0, 1.2), (11.4, 2.7, 1.5), (12, 4.6, 0.8))
        return "".join(svg.circle(center_x + shift, side * center_y, radius + growth, None)
                       for center_x, center_y, radius in lobes
                       for side in (BOTH_SIDES if center_y else (1,)))

    ash_puff = "".join(svg.group(cloud(growth, shift), None, fill=paint) for growth, shift, paint in (
        (0.45, 0, mix(INK, ASH.shadow, 0.2)), (0, 0, ASH.shadow), (-0.25, 0.2, ASH.mid),
        (-0.8, 0.45, ASH.light)))

    def spread_at(degrees: float) -> float:
        """How wide a beating wing looks from above. It rises further than it falls."""
        return math.cos(math.radians(14 - 40 * math.cos(math.radians(degrees))))

    def draw(pose: Pose) -> str:
        if pose.action == "walk":
            return (turned_pair(hind, 5 * pose.stride(50), (-1, -1), spread_at(pose.cycle(50)))
                    + turned_pair(fore, 5 * pose.stride(), (2, -1), spread_at(pose.cycle()))
                    + svg.use(body) + turned_pair(antenna, 3 * pose.stride(120), (7, 0)))
        thrust = max(pose.reach, 0)
        return ((ash_puff if thrust == 1 else "")
                + turned_pair(hind, -12 * pose.reach, (-1, -1), 1 - 0.15 * thrust)
                + turned_pair(fore, -30 * pose.reach, (2, -1), 1 - 0.22 * thrust)
                + svg.use(body) + turned_pair(antenna, -32 * thrust, (7, 0)))

    return enemy_record("flyer", defs, palette.ENEMY_COLORS["flyer"], draw)


def build() -> dict[str, Any] | None:
    return {"enemies": {"minion": bad_bug(), "flyer": ash_moth()}}
