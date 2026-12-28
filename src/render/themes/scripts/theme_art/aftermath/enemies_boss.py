"""Death Draw, the gunslinger at the end of a wave."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import mix
from ..frames import Pose, enemy_record
from ..shading import UnitDefs, ink_line
from . import palette
from .enemies_parts import (BOTH_SIDES, INK, WORLD, hide_ramp, limb, paired, raised, rounded_paint,
                            smooth_half)

STEEL = palette.STEEL
BONE = palette.BONE
RUST = palette.RUST


def death_draw() -> dict[str, Any]:
    """From above: a colossal orange lizard in a dark leather duster with broad shoulders, a bone-colored
    cowboy hat pushed far back, and a long revolver in each outstretched hand. The hat with its two
    curled sides and dark band, the long snout with yellow eyes in front of it, and the two guns have to
    survive at 24 pixels."""
    defs = UnitDefs(WORLD, "boss")
    hide = hide_ramp(palette.ENEMY_COLORS["boss"], "#2a0c08", "#ffd98a")
    wood, cream = palette.SCRAP_WOOD, "#fff6df"
    leather = mix(RUST.shadow, wood.mid, 0.35)
    worn, band = mix(RUST.mid, leather, 0.3), mix(wood.shadow, RUST.mid, 0.35)

    # Coat: a cape over broad shoulders, and two dusty tails under it that swing beside his own tail. The
    # light seam along each edge is what shows the dark leather on a dark lane.
    cape_line = defs.mirrored_shape("cut", svg.path(smooth_half([
        (4.4, 0), (3.8, -7.2), (-2.4, -10), (-4.2, -13.8), (-6.8, -15.8), (-10.6, -15.2), (-13.4, -12.4),
        (-14.6, -7.6), (-14, 0)]), None, 1))
    dust = mix(palette.CANVAS.mid, palette.CANVAS.light, 0.4)
    coat_paint = defs.linear("coat", (-4, 0), (-22, 0), ((0, worn), (0.4, leather), (1, dust)))
    cape = defs.shape("cape", (
        raised(cape_line, RUST.light, 0.8)
        + svg.use(cape_line, "translate(-.8)scale(.87 .92)", fill=coat_paint)))
    flap = svg.smooth_path([
        (-11, -3.4), (-11.6, -12.8), (-15, -11.8), (-19.8, -13), (-21, -8), (-19, -3.8)])
    coat_tail = defs.shape("flap", (
        svg.path(flap, RUST.light, 1, **ink_line(INK, 0.8))
        + svg.path(flap, coat_paint, 1, transform="translate(-2.4 -1.2)scale(.86 .85)")))

    skin = defs.radial("skin", (0, 0), 9.4, ((0, hide.light), (1, hide.mid)))
    tail = defs.shape("tail", (
        svg.path("M1-5.6Q-5.4-5-9.8 0-5.4 5 1 5.6Z", skin, **ink_line(INK, 0.8))
        + svg.path("M-5-3.8Q-6 0-5 3.8L-6.6 2.7Q-7.4 0-6.6-2.7Z", hide.shadow)))

    # A revolver that lies on its side: barrel with sight and rod, the thick drum, the guard.
    gunmetal = rounded_paint(defs, "steel", 3, ((0, "#fff"), (1, mix(STEEL.mid, STEEL.light, 0.5))))
    guard = "M.4-2V-3.6Q.4-5 2-5 3.6-5 3.6-3.6V-2"
    gun = defs.shape("gun", (
        svg.path(guard, "none", stroke=INK, stroke_width=2.4)
        + svg.path(guard, "none", stroke=STEEL.light, stroke_width=1)
        + svg.group(
            svg.path("M-2.6-1.8H1V1.6H-2.6ZM5-2.6H9.4V-1.6H12.2V1.6H11.8V2.4H10.4V1.6H5Z", None)
            + svg.path("M.8-2.4 1.8-3.3H5L6-2.4V2.4L5 3.3H1.8L.8 2.4Z", None), None, fill=gunmetal,
            **ink_line(INK, 0.65))
        + svg.path("M2.4-1.4H4.6M2.4 1.4H4.6", None, stroke=STEEL.shadow, stroke_width=0.8)))
    arm = defs.shape("arm", svg.path(limb((-8, 1.4), (4, -0.6), 8.6, 8.6, 5.2), skin,
                                     **ink_line(INK, 0.8)))
    fist = defs.shape("fist", (
        svg.path("M2-2.3 5-1.4 2-.2ZM2 .2 5 1.4 2 2.3Z", BONE.light, **ink_line(INK, 0.5))
        + svg.path("M-3 0Q-3.2-3-.4-3.2 2.6-3.4 2.8-1.6 3.4 0 2.8 1.6 2.6 3.2-.4 3.2-3 3-3 0Z", skin,
                   **ink_line(INK, 0.7))
        + svg.path("M2.9-.9H.8M2.9.9H.8", None, stroke=hide.shadow, stroke_width=0.5)))

    # The eyes bulge out from under two slanted brow ridges, which are the widest part of the head.
    snout = defs.mirrored_shape("snout", svg.path(smooth_half([
        (9, 0), (8.4, -2.4), (6, -3.4), (3.4, -3.2), (-0.4, -4.2), (-4, -7), (-5.4, -5.6),
        (-9, 0)]), None, 1))
    face = defs.shape("face", (
        paired(defs, "eye", (
            svg.circle(-0.6, -5.6, 2.5, palette.HAZARD, **ink_line(INK, 0.8))
            + svg.path("M.8-7-.4-4", None, stroke=INK, stroke_width=1)))
        + raised(snout, skin, 0.8)
        + paired(defs, "brow", (
            svg.path("M3.2-2.6Q-1-3.2-4.4-6-5-3-1.8-1.6 1-1 3.2-2.6Z", hide.light)
            + svg.path("M7.2-1.3h0", None, stroke=INK, stroke_width=1)))))

    # Hat: both sides of the brim curl up, so they draw the brim in, and each shows a bright rim with the
    # dark fold beside it. The front and the back lie flat and stay wide.
    brim = defs.mirrored_shape("brim", svg.path(smooth_half([
        (10, 0), (9.4, -3.6), (7.6, -6.6), (5, -7.5), (2.2, -7), (-0.4, -6.8), (-3, -7), (-6, -7.5),
        (-8.6, -6.4), (-10.2, -3.4), (-10.8, 0)]), None, 1))
    felt = defs.radial("felt", (0, 0), 10.8, ((0.4, BONE.shadow), (1, BONE.light)))
    crown = defs.shape("crown", svg.path(
        "M5.6-.6Q5.5-1.5 4.4-1.6 2.8-1.7 1.4-2.8.2-3.5-1.4-3.5H-3.4Q-5.4-3.5-5.4-1.6V1.6"
        "Q-5.4 3.5-3.4 3.5H-1.4Q.2 3.5 1.4 2.8 2.8 1.7 4.4 1.6 5.5 1.5 5.6.6Z", None))
    crown_paint = rounded_paint(defs, "top", 3.7, ((0, BONE.mid), (0.4, cream), (1, BONE.mid)))
    hat = defs.shape("hat", (
        raised(brim, felt, 0.8, 0.5, 0.35)
        + paired(defs, "curl", (
            svg.path("M7-6.4Q3.6-4.4-.4-4.2-4.4-4.4-7.8-6.4Z", wood.mid)
            + svg.path("M7.2-6.7Q5.6-7.6 4-7 1.8-6.4-.4-6.4-2.6-6.4-4.8-7-6.4-7.6-8-6.7-4.6-5.2-.4-5"
                       " 3.8-5.2 7.2-6.7Z", cream)))
        + svg.use(crown, None, stroke=INK, stroke_width=3)
        + svg.use(crown, None, fill=crown_paint, **ink_line(band))
        + svg.path("M4.6-1.4Q2.8-1.6.4-3.1.2-1.8 1.7-1.2 3.2-.8 4.6-1.4Z"
                   "M4.6 1.4Q2.8 1.6.4 3.1.2 1.8 1.7 1.2 3.2.8 4.6 1.4Z", BONE.shadow)
        + svg.path("M1.8 0H-4", None, stroke=wood.mid, stroke_width=1)))

    # The strike fires both guns: only the ends of the barrels glow, so that no flash casts a shadow.
    hot_muzzle = (svg.path("M9.8-1.6H12.2V1.6H11.8V2.4H10.4V1.6H9.8Z", palette.HAZARD)
                  + svg.path("M11-1.6H12.2V1.6H11Z", "#fff"))

    def draw(pose: Pose) -> str:
        lunge = (-2.2, 2.6, 0.8)[pose.index] if pose.action == "attack" else 0
        arms = coat_tails = ""
        for side in BOTH_SIDES:
            lag = 165 if side > 0 else 0
            mirror = svg.scale(1, side)
            draw_out, turn, swing = (
                1.4 * pose.stride(lag + 200), 3 * pose.stride(lag + 120), 5 * pose.stride(lag + 40))
            if pose.action == "attack":
                draw_out, turn, swing = ((-5.6, -9, 9), (1.4, 0, -7), (-1, 0, 0))[pose.index]
            coat_tails += svg.use(coat_tail, mirror + svg.rotate(swing, -10, -8))
            arms += svg.group(
                svg.use(arm, "translate(-6.4 -2.4)") + svg.use(gun)
                + (hot_muzzle if pose.name == "attack1" else "") + svg.use(fist, "translate(-2.6 -2.9)"),
                mirror + svg.translate(8 + draw_out, -10) + svg.rotate(turn))
        return (coat_tails + svg.use(tail, svg.translate(-11.8) + svg.rotate(9 * pose.stride())) + arms
                + svg.use(cape, svg.translate(0.7 * lunge) + svg.rotate(1.6 * pose.stride(20)))
                + svg.use(face, svg.translate(10 + lunge)) + svg.use(hat, svg.translate(-4.4 + lunge)))

    return enemy_record("boss", defs, palette.ENEMY_COLORS["boss"], draw)
