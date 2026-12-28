"""Plush toys. Drawn in world units, facing +X."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import ellipse_points
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .enemies_materials import (INK, WORLD, Lock, edged_shape, fur_outline, material, mirrored_outline,
                                part_shadow, stitches, winding_key)


def grizzly_ted() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "tank")
    color = palette.ENEMY_COLORS["tank"]
    plush = material(color, mix(palette.ICING.light, palette.GOLD.light, 0.45))
    low_fur, dark_fur = mix(plush.mid, plush.shadow, 0.4), mix(plush.mid, plush.shadow, 0.95)

    torso_side = [(3.4, 0), (2.4, -5), (-1.4, -7.8), (-6, -8.7), (-10.6, -7.8), (-13.6, -4.6),
                  (-14.4, 0)]
    torso = mirrored_outline(defs, "torso", fur_outline(torso_side, [
        Lock(0.5, 2.8, 1), Lock(0.6, 2.4, 0.8)]), 1)
    back = defs.radial("back", (-5, 0), 11, (
        (0, low_fur), (0.6, mix(low_fur, dark_fur, 0.5)), (1, dark_fur)))
    tail = svg.circle(-14.2, 0, 1.9, plush.light, **ink_line(INK, 0.9))
    plate = defs.shape("plate", tin_plate(defs))
    armor = defs.shape("armor", "".join(
        svg.use(plate, svg.translate(center_x) + svg.scale(1, width))
        for center_x, width in ((-10.8, 0.78), (-6.8, 0.9), (-2.6, 0.84))))
    limb_side = [(12, 0), (11, -2.8), (8, -3.9), (4.4, -3.3), (0.6, -2.9), (-1.6, 0)]
    limb = mirrored_outline(defs, "limb", fur_outline(limb_side, [
        Lock(0.46, 2, 0.9), Lock(0.6, 2.2, 1.1)]), 1)
    limb_fur = defs.radial("limb-fur", (8.4, 0), 8, ((0, mix(color, plush.light, 0.35)), (0.45, color),
                                                     (0.7, low_fur), (1, dark_fur)))
    toes = svg.path("M9.9-1.3 11.7-1.6M9.9 1.3 11.7 1.6", None, stroke=dark_fur, stroke_width=0.9)
    leg = defs.shape("leg", edged_shape(limb, limb_fur, plush.light, 0.9, 0.4) + toes)
    claws = defs.shape("claws", svg.path(
        "M11-3.6Q13.4-3.6 14.4-2.6 13-1.8 11-1.8ZM11.6-.9Q14.2-.9 15.2 0 14.2.9 11.6.9Z"
        "M11 1.8Q13 1.8 14.4 2.6 13.4 3.6 11 3.6Z", palette.ICING.light, **ink_line(INK, 0.6)))
    head = defs.shape("head", bear_head(defs, plush))
    key = defs.shape("key", winding_key(defs))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        legs = ""
        for side, hip_x, lag in ((1, -11, 200), (-1, -11, 20), (1, 0, 0), (-1, 0, 160)):
            stride, blow = pose.stride(lag), reach if hip_x == 0 else 0
            push = (1.8 if blow > 0 else 9) * blow
            place = svg.translate(hip_x + 2.4 * stride + push, side * (4.9 + 1.9 * max(blow, 0)))
            legs += svg.group((svg.use(claws) if blow == 1 else "") + svg.use(leg),
                              place + svg.rotate(side * (42 - 7 * stride - 24 * blow))
                              + svg.scale(1 + 0.05 * pose.lift(lag)))
        turning_key = svg.use(key, svg.translate(-6.6 + 0.6 * reach)
                              + svg.rotate(24 + pose.cycle() + 40 * reach))
        nod = 8.1 + 0.35 * pose.stride(100) + (0.5 if reach > 0 else 1.6) * reach
        return (legs + tail + edged_shape(torso, back, plush.light, 0.9, 0.4)
                + svg.use(armor, svg.translate(0.6 * reach)) + turning_key
                + svg.use(head, svg.translate(nod) + svg.scale(0.92)))

    return enemy_record("tank", defs, color, draw)


def tin_plate(defs: UnitDefs) -> str:
    """One riveted band of the armor. It lies across the back and bends down at both sides."""
    tin = palette.TIN
    low_tin = mix(tin.shadow, INK, 0.2)
    paint = defs.linear("tin", (0, -7.6), (0, 7.6), (
        (0, tin.shadow), (0.16, tin.mid), (0.4, tin.light), (0.6, tin.light), (0.84, tin.mid),
        (1, tin.shadow)))
    band = ("M-2.8-6.6Q-3-7.6-2-7.6H1.4Q2.2-7.4 2.4-6.4 3.4 0 2.4 6.4 2.2 7.4 1.4 7.6H-2"
            "Q-3 7.6-2.8 6.6-1.8 0-2.8-6.6Z")
    front_edge = "M1.6-6.6Q2.6 0 1.6 6.6"
    rivets = "".join(svg.circle(-0.6, side * 5.8, 0.7, tin.light, stroke=low_tin, stroke_width=0.5)
                     for side in (-1, 1))
    return (svg.path(band, None, stroke=INK, stroke_width=2.4, opacity=0.3)
            + svg.path(band, paint, **ink_line(INK, 0.65))
            + svg.path(front_edge, "none", stroke=tin.light, stroke_width=0.6) + rivets)


def bear_head(defs: UnitDefs, plush: Ramp) -> str:
    """From above: a round skull with the ears at its rear corners, the light muzzle in front."""
    skull_side = ellipse_points((0, 0), 6.7, -7.3, 12)[:7]
    skull = mirrored_outline(defs, "skull", fur_outline(
        skull_side, [Lock(0.34, 2, 0.7), Lock(0.43, 2.2, 0.9)]), 1)
    pale = mix(plush.light, palette.ICING.light, 0.3)
    fur = defs.radial("fur", (0.5, 0), 7.6, (
        (0.2, pale), (0.7, plush.light), (1, mix(plush.light, plush.mid, 0.6))))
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
