"""The two enemies that heal others."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, polar, rounded_path, seeded_random, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_parts import (BOTH_SIDES, CORAL, INK, WORLD, dots, hide_ramp, limb,
                            mirrored_outline, paired, raised, rounded_paint,
                            shaggy_half, smooth_half, turned_pair)

BONE = palette.BONE
CANVAS = palette.CANVAS
RUST = palette.RUST
# The nose is redder than the paws, so that the two stay apart at small sizes.
NOSE_RED = mix(palette.ENEMY_COLORS["jet"], "#ff4a78", 0.6)


def healing_cross(reach: float) -> str:
    """The sign both healers carry on something round and dark: a fat bone cross around the origin."""
    half = 0.36 * reach
    cross = rounded_path([
        (reach, -half), (reach, half), (half, half), (half, reach), (-half, reach), (-half, half),
        (-reach, half), (-reach, -half), (-half, -half), (-half, -reach), (half, -reach),
        (half, -half)], 0.5)
    return svg.path(cross, palette.HEALING_CROSS, stroke=BONE.shadow, stroke_width=0.5)


def mole_mender() -> dict[str, Any]:
    """From above: a plump mauve mole that digs along with two huge pale shovel paws, a red star of
    fingers for a nose, and a round medic's satchel on its back. The cross, the two shovels and the star
    have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "healer")
    velvet = hide_ramp(palette.ENEMY_COLORS["healer"], "#2c1040", "#ffeefa")
    dawn, dusk = mix(velvet.mid, velvet.light, 0.7), mix(velvet.mid, velvet.shadow, 0.5)
    flesh = Ramp(mix(CORAL.mid, velvet.shadow, 0.35), mix(CORAL.light, BONE.light, 0.3),
                 mix(CORAL.light, BONE.light, 0.75))
    nose = Ramp(mix(NOSE_RED, INK, 0.45), NOSE_RED, mix(NOSE_RED, "#ffffff", 0.55))
    source = seeded_random(WORLD, "healer", "fur")

    flesh_paint = defs.radial("flesh", (0.4, 0), 5, (
        (0, flesh.light), (0.55, flesh.mid), (1, mix(flesh.mid, flesh.shadow, 0.6))))
    claws = "".join(
        f"M1 {middle - 0.9:.2f}Q3.6 {middle * 1.2 - 0.9:.2f} {5.8 - 0.1 * middle ** 2:.2f} "
        f"{middle * 1.3:.2f} 3.4 {middle * 1.2 + 0.95:.2f} 1 {middle + 0.9:.2f}Z"
        for middle in (-2.7, -0.9, 0.9, 2.7))
    paw = defs.shape("paw", (
        svg.path(limb((-6, 0), (-2, 0), 3.6, 4.6, 4.2), velvet.mid, **ink_line(INK, 0.75))
        + svg.path(claws, BONE.light, **ink_line(INK, 0.55))
        + svg.path("M-3.4-2.2Q-2.4-4-.4-4.2 2.2-4.4 2.3-2.2 2.9 0 2.3 2.2 2.2 4.4-.4 4.2-2.4 4-3.4 2.2"
                   "-4 0-3.4-2.2Z", flesh_paint, **ink_line(INK, 0.75))
        + svg.path("M2.2-1.8.6-1.4M2.5 0 .8 0M2.2 1.8.6 1.4", None, stroke=flesh.shadow,
                   stroke_width=0.4)))
    foot = defs.shape("foot", (
        svg.path("M1.6-2 4.6-2.3 2.4-.7ZM2.4-.7 5.2 0 2.4.7ZM2.4.7 4.6 2.3 1.6 2Z", BONE.light,
                 **ink_line(INK, 0.5))
        + svg.path("M-3.4-1.5Q-.6-2 .6-2.5 3-2.6 3 0 3 2.6.6 2.5-.6 2-3.4 1.5Z", flesh_paint,
                   **ink_line(INK, 0.7))))
    tail = defs.shape("tail", svg.path(limb((1.4, 0), (-2.4, 0), 2.6, 2.2, 0.9), flesh.mid,
                                       **ink_line(INK, 0.65)))

    # The star points forward, so from above it is a fan of fingers around the tip of the snout.
    fingers = "".join(svg.polygon_path([polar(1, degrees), polar(reach, degrees)], closed=False)
                      for degrees, reach in ((-22, 3), (-66, 3), (-112, 2.6)))
    fan = defs.shape("fan", (
        svg.path(fingers, None, stroke=INK, stroke_width=2.6)
        + svg.path(fingers, None, stroke=nose.mid, stroke_width=1.6)
        + svg.path(dots([polar(2.8, -22), polar(2.8, -66), polar(2.4, -112)]), None, stroke=nose.light,
                   stroke_width=1)))

    pelt = mirrored_outline(defs, "pelt", shaggy_half(source, [
        (5, 0), (4.2, -4.4), (1.4, -7.4), (-2.8, -8.4), (-7, -7.4), (-9.9, -4.5), (-10.9, 0)], 8, 1))
    pelt_paint = defs.radial("velvet", (-2.8, 0), 8.8, (
        (0.6, velvet.light), (0.82, velvet.mid), (1, mix(velvet.mid, dusk, 0.5))))
    body = defs.shape("body", (
        raised(pelt, pelt_paint, 0.75)
        + svg.path("M-5.3-7.9Q-5.7 0-5.3 7.9H-3.3Q-2.9 0-3.3-7.9Z", CANVAS.mid, stroke=velvet.shadow,
                   stroke_width=0.5)))
    satchel = defs.shape("satchel", (
        svg.circle(0, 0, 5.8, velvet.shadow, opacity=0.35)
        + svg.circle(0, 0, 4.9, CANVAS.shadow, **ink_line(INK, 0.6))
        + svg.circle(0, 0, 4.55, "none", stroke=CANVAS.light, stroke_width=0.7)
        + svg.circle(0, 0, 4.2, palette.HEALING_DISC) + healing_cross(3.5)))

    skull = mirrored_outline(defs, "skull", smooth_half([
        (9.2, 0), (8.4, -1.7), (6.4, -2.9), (4, -4.6), (1, -5.2), (-0.6, -3.6), (-1, 0)]))
    face_paint = defs.radial("face", (3.2, 0), 6.2, ((0.2, velvet.light), (0.6, dawn), (1, dusk)))
    head = defs.shape("head", (
        raised(skull, face_paint, 0.7, 0.3, 0.3)
        + svg.path("M9-1.2Q7.4-1.6 6.8 0 7.4 1.6 9 1.2 9.4 0 9-1.2Z", nose.mid)
        + mirrored_pair(svg.circle(5, -3.1, 1.35, INK) + svg.circle(5.4, -3.3, 0.55, "#fff"))))

    def draw(pose: Pose) -> str:
        paws = feet = ""
        strikes = pose.name == "attack1"
        for side in BOTH_SIDES:
            lag = 150 if side > 0 else 0
            mirror = svg.scale(1, side)
            degrees = -58 + 32 * pose.stride(lag)
            place = polar(3.8 + 0.4 * pose.lift(lag), degrees, (2 + 1.2 * pose.stride(lag), -3.5))
            if pose.action == "attack":
                degrees, place = ((-98, (0.4, -7)), (5, (7.4, -3.9)), (-34, (5.4, -6.4)))[pose.index]
            paws += svg.use(paw, mirror + svg.translate(*place) + svg.rotate(degrees) + svg.scale(0.9))
            step = svg.translate(-7.3 + 2.1 * pose.stride(lag + 180), -8)
            feet += svg.use(foot, mirror + step + svg.rotate(-40) + svg.scale(0.85))
        # In the strike both shovels clap together in front of the nose, which draws back between them.
        star = turned_pair(fan, 9 * pose.stride(40) - 8 * max(pose.reach, 0), (0, 0))
        snout = svg.group(svg.group(star, svg.translate(8.4)) + svg.use(head, svg.translate(-0.8)),
                          svg.translate((-1.2, -2, 0)[pose.index] if pose.action == "attack" else 0))
        behind, before = ("", paws) if strikes else (paws, "")
        return (svg.use(tail, svg.translate(-10.4) + svg.rotate(18 * pose.stride(90))) + feet + behind
                + svg.use(body) + snout + before + svg.use(satchel, svg.translate(-4.3)))

    return enemy_record("healer", defs, palette.ENEMY_COLORS["healer"], draw)


def cairn_mender() -> dict[str, Any]:
    """From above: a giant old tortoise whose shell is a cairn: six flat gray stones, five pale ones on
    their joints, and a dark cap stone with the cross. The two steps of the pile, the cross, and the
    rust-brown head with a yellow eye on each side have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "mender")
    stone = hide_ramp(palette.ENEMY_COLORS["mender"], "#2a2630", "#fffdf6")
    joint = mix(stone.shadow, INK, 0.4)
    hide = Ramp(mix(RUST.mid, INK, 0.4), RUST.light, mix(RUST.light, BONE.light, 0.5))
    middle = -3.7

    # The pile keeps the light off the lower stones where the upper ones begin.
    low_top = defs.radial("low-top", (0, 0), 12.6, (
        (0.62, mix(stone.mid, stone.shadow, 0.5)), (0.82, mix(stone.mid, stone.shadow, 0.1)),
        (1, mix(stone.mid, stone.light, 0.15))))
    low_side = mix(stone.mid, stone.shadow, 0.45)

    def slab(corners: Sequence[Point], side: str, top: str) -> str:
        """A flat stone: its sloping side, and its worn top."""
        return (svg.polygon(corners, side, 1, stroke=joint, stroke_width=0.5)
                + svg.polygon(inset_outline(corners, 0.8), top, 1))

    lower = ([(4, -0.4), (9.9, -0.4), (10.9, -3.4), (9.8, -7.4), (7.2, -8.8), (3.4, -4.6)],
             [(2.8, -5), (6.7, -9.4), (5.2, -11.8), (-1.2, -12.7), (-5.4, -10.8), (-3.2, -5)],
             [(-4, -4.8), (-6.3, -10.2), (-9, -9.6), (-12.3, -5.4), (-11.6, -0.4), (-4.4, -0.4)])
    stones = [defs.shape(f"stone{index}", slab(corners, low_side, low_top))
              for index, corners in enumerate(lower)]
    base = defs.shape("base", svg.path(
        "".join(svg.polygon_path(symmetric_outline(corners)) for corners in lower) + "M-5-6H5V6H-5Z",
        joint, stroke=INK, stroke_width=2.4))
    front = [(2.6, -0.3), (7, -0.3), (8.1, -3.6), (5.6, -6.8), (2.4, -4.4)]
    flank = [(1.8, -4.4), (4.9, -7.5), (-0.2, -9), (-5.2, -7.8), (-3, -4)]
    rear = symmetric_outline([(-3, 0), (-3.6, -4), (-6.2, -6.7), (-9.2, -3), (-8.4, 0)])
    shade = "".join(svg.polygon_path(corners) for corners in (front, flank))
    shade = svg.path(shade, joint, stroke=joint, stroke_width=1.6)
    blocks = defs.shape("blocks", (
        svg.group(mirrored_pair(shade) + svg.polygon(rear, joint, stroke=joint, stroke_width=1.6), None,
                  opacity=0.28)
        + paired(defs, "upper-stones", (
            slab(front, stone.mid, stone.light)
            + slab(flank, stone.mid, mix(stone.light, stone.mid, 0.25))))
        + slab(rear, stone.mid, stone.light)))
    moss = mix(palette.ENEMY_COLORS["minion"], stone.shadow, 0.4)
    growth = defs.shape("growth", (
        svg.path("M-9-7Q-9.4-8.6-7.6-8.6-7-10-5.2-9.4-3.6-10.4-3-9-3.4-7.6-5-7.8-5.8-6.4-7-6.8"
                 "-8.2-5.8-9-7Z", moss, 1)))
    cap_corners = symmetric_outline([
        (5.7, 0), (5.1, -3.6), (2, -5.5), (-2.4, -5.3), (-5.3, -3.4), (-5.8, 0)])
    cap = defs.shape("cap", (
        svg.circle(0, 0, 6.6, joint, opacity=0.35)
        + svg.polygon(cap_corners, mix(palette.HEALING_DISC, stone.mid, 0.4), 1, **ink_line(INK, 0.45))
        + svg.polygon(inset_outline(cap_corners, 0.8), palette.HEALING_DISC, 1)
        + healing_cross(4.3)))

    scales = defs.radial("scales", (0, 0), 6.2, (
        (0, hide.light), (0.5, hide.mid), (1, mix(hide.mid, hide.shadow, 0.5))))
    nails = "".join(f"M3 {place - 1:.2f}Q6 {place * 1.1 - 0.9:.2f} 6.2 {place * 1.15:.2f} "
                    f"6 {place * 1.1 + 0.9:.2f} 3 {place + 1:.2f}Z" for place in (-2.5, 0, 2.5))
    foot = defs.shape("foot", (
        svg.path(nails, BONE.light, 1, **ink_line(INK, 0.6))
        + svg.path("M-6-2.6Q-1-3.6 1.4-3.9 4.4-3.8 4.6 0 4.4 3.8 1.4 3.9-1 3.6-6 2.6Z", scales,
                   **ink_line(INK, 0.85))
        + svg.path("M1.4-1.4Q2.4 0 1.4 1.4", "none", stroke=hide.shadow, stroke_width=0.55)))
    # Seen from above, the head is a wedge: the eyes look out of its two sides, and the horn beak shows
    # only as the edge around its tip.
    skull = mirrored_outline(defs, "skull", smooth_half([
        (6.1, 0), (4.9, -1.5), (3, -2.7), (0.6, -3.7), (-2, -3.4), (-3.6, -2.2), (-4, 0)]))
    side_view = svg.rotate(24, 1.1, -3.5)
    head = defs.shape("head", (
        raised(skull, scales, 0.8)
        + svg.path("M6.1 0Q5.9-1 4.9-1.5L3-2.7Q4.1-1.3 4.2 0 4.1 1.3 3 2.7L4.9 1.5Q5.9 1 6.1 0Z",
                   BONE.light, stroke=INK, stroke_width=0.45)
        + svg.path("M2.9-.8h0M2.9.8h0", None, stroke=hide.shadow, stroke_width=0.7)
        + paired(defs, "eyes", (
            svg.ellipse(1.1, -3.5, 2, 1.5, palette.HAZARD, transform=side_view, **ink_line(INK, 0.6))
            + svg.ellipse(1.3, -4, 1, 0.75, INK, transform=side_view)
            + svg.path("M-1-3.3Q-.6-1.7 1-1.7 2.6-1.8 3-2.8 1.4-3.2-1-3.3Z", hide.mid,
                       stroke=hide.shadow, stroke_width=0.45)))))
    # The neck stays under the shell until the strike pulls it out.
    neck_paint = rounded_paint(defs, "neck-paint", 3, (
        (0, hide.mid), (0.6, mix(hide.mid, hide.shadow, 0.35)), (1, mix(hide.mid, hide.shadow, 0.8))))
    neck = defs.shape("neck", (
        svg.path("M-14-3.6Q-7-2.2-2-2.4V2.4Q-7 2.2-14 3.6Z", neck_paint, **ink_line(INK, 0.8))
        + svg.path("M-5.4-1.9Q-6.1 0-5.4 1.9M-7.2-2Q-7.9 0-7.2 2M-9-2.2Q-9.7 0-9 2.2", "none",
                   stroke=hide.shadow, stroke_width=0.55)))

    def draw(pose: Pose) -> str:
        feet = ring = ""
        for side in BOTH_SIDES:
            lag = 165 if side > 0 else 0
            mirror = svg.scale(1, side)
            # The feet follow the head into the shell and brace themselves against the strike.
            brace = (0.6, -2, -0.6)[pose.index] if pose.action == "attack" else 0
            tuck = 1.6 if pose.name == "attack0" else 0
            for place, degrees, step, size in (
                    (5.6, -32, 1.8 * pose.stride(lag), 0.82 + 0.05 * pose.lift(lag)),
                    (-9.4, 216, 1.7 * pose.stride(lag + 200), 0.76)):
                swing = degrees + 12 * pose.stride(lag if place > 0 else lag + 200)
                feet += svg.use(foot, mirror + svg.translate(place + step + brace, -10.8 + tuck)
                                + svg.rotate(swing) + svg.scale(size))
            for index, shape in enumerate(stones):
                ring += svg.use(shape, mirror + svg.rotate(1.8 * pose.stride(lag + 70 * index)))
        shifted = svg.translate(1.6 * pose.reach) + svg.rotate(2 * pose.stride(50))
        cairn = (svg.use(base) + ring + svg.use(growth) + svg.use(blocks, shifted))
        reach = 8.9 + 0.6 * pose.stride(30)
        # The strike throws the head out on its long neck. The shell rears up behind it, so from above it
        # looks shorter.
        place, length, width = middle, 0.97, 0.97
        if pose.action == "attack":
            reach = (3, 10, 9.2)[pose.index]
            place = (middle, -6.3, -4.2)[pose.index]
            length, width = ((0.97, 0.97), (0.77, 0.92), (0.92, 0.95))[pose.index]
        front, back = svg.translate(reach), svg.translate(place)
        return (feet + svg.use(neck, front) + svg.use(head, front)
                + svg.group(cairn, back + svg.scale(length, width))
                + svg.use(cap, svg.translate(place + 2.6 * min(pose.reach, 0)) + svg.scale(width)))

    return enemy_record("mender", defs, palette.ENEMY_COLORS["mender"], draw)


MENDERS: dict[str, Callable[[], dict[str, Any]]] = {"healer": mole_mender, "mender": cairn_mender}
