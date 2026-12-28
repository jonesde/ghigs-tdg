"""Wildlife that walks the lanes: mantis, bear and hermit crab."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import mix
from ..frames import Pose, enemy_record
from ..outline import polar, seeded_random, star_points, tapered_stroke
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .enemies_parts import (BOTH_SIDES, CORAL, INK, WORLD, hide_ramp, jointed_leg, limb,
                            mirrored_outline, pinprick_eyes, raised, rivet_heads, rounded_paint,
                            shaggy_half)

STEEL = palette.STEEL
BONE = palette.BONE
RUST = palette.RUST


def manic_mantis() -> dict[str, Any]:
    """From above: a long green mantis that carries two open sickles in front of itself. The light sickles,
    the bulging white eyes in the gap between them and the dark swept-back legs have to survive at 24
    pixels."""
    defs = UnitDefs(WORLD, "runner")
    leaf = hide_ramp(palette.ENEMY_COLORS["runner"], "#04262a", "#dcfff0")
    dark, pale = mix(leaf.mid, leaf.shadow, 0.45), mix(leaf.mid, leaf.light, 0.8)
    gleam = mix(leaf.light, "#fff", 0.6)
    thigh_length, shin_length = 5.6, 6.8

    # Every shell part has one flat tone and a hard bright edge along its front. The tones follow the
    # height: legs and wings dark, thorax and upper arms middle, sickles and head light.
    thigh = defs.shape("thigh", (
        svg.path("M0-.7Q3-1.5 6-.6 6.7 0 6 .6 3 1.3 0 .7Z", dark, **ink_line(INK, 0.45))
        + svg.path("M.6-.6Q3.2-1.2 5.8-.4 3.2-.4.6-.6Z", leaf.mid)))
    shin = defs.shape("shin", (
        svg.path("M0-.6Q3.6-1 6-.3 7.6-.1 7.9 1.2 7 .5 5.8.5 3 .8 0 .6Z", dark, **ink_line(INK, 0.45))
        + svg.path("M.4-.4Q3.4-.8 5.6-.1 3.4-.2.4-.4Z", leaf.mid)))

    abdomen = defs.shape("abdomen", (
        svg.path("M-4-1.8Q-7-3-9.8-2.6-12.6-1.8-13.2 0-12.6 1.8-9.8 2.6-7 3-4 1.8Z", pale,
                 **ink_line(INK, 0.6))
        + svg.path("M-8.6-2.6Q-9.2 0-8.6 2.6M-10.6-2.2Q-11.2 0-10.6 2.2", "none", stroke=leaf.shadow,
                   stroke_width=0.8)))
    wing = defs.shape("wing", (
        svg.path("M-2.6-.2Q-4-3.4-8-3.7-11.6-3.7-13.3-.8-13.2-.2-12-.2Z", dark, **ink_line(INK, 0.65))
        + svg.path("M-13.3-.8Q-11.6-3.7-9.4-3.7-10.6-2.4-13.3-.8Z", palette.RUST.light)
        + svg.path("M-2.6-.2-3.4-2.4-4.8-3.2Q-6-1.6-5.8-.2Z", INK, opacity=0.4)
        + svg.path("M-3-.8Q-4.4-3-7.8-3.3-4.8-2.4-3-.8Z", leaf.mid)
        + svg.path("M-4-.8Q-8-2-11.6-1.4", "none", stroke=leaf.mid, stroke_width=0.4)))
    thorax = defs.shape("thorax", (
        svg.path("M5.6-1.4Q3.8-2.6 1.8-1.8-.6-1.4-3.4-2.3-4.4-1.4-4.4 0-4.4 1.4-3.4 2.3-.6 1.4 1.8 1.8"
                 " 3.8 2.6 5.6 1.4Z", leaf.mid, **ink_line(INK, 0.6))
        + svg.path("M5 0H-3.4", None, stroke=leaf.light, stroke_width=1)
        + svg.path("M5.6-1.4 4-2Q3 0 4 2L5.6 1.4Z", INK, opacity=0.4)))

    upper_arm = defs.shape("upper-arm", (
        svg.path(limb((0, 0), (7, 0), 1.8, 3.4, 2.2), leaf.mid, **ink_line(INK, 0.6))
        + svg.path("M.8.4Q3.6 1.8 6.4.7 3.6.7.8.4Z", leaf.light)))
    # The thorns grow out of the blade: they lie under it, so their bases never show.
    sickle = defs.shape("sickle", (
        svg.path("M1.6 0 2.8 2.8 3.8 0ZM4 0 5.4 2.6 6.2 0ZM6.4 0 7.8 3.4 8.4 1Z", BONE.light,
                 **ink_line(INK, 0.45))
        + svg.path("M-1.5.9Q-2-1.4 0-2.2 4.4-4.4 7.8-2 10.9.4 10.8 4.8 9.2 2.2 6.9 1 4.1-.2 1.5 1.3"
                   "-.5 2.2-1.5.9Z", pale, **ink_line(INK, 0.7))
        + svg.path("M-.7-1Q4-3.9 7.4-1.6 9.6.2 10.2 2.8 8.6.4 6.6-.4 4-1.6-.7-1Z", gleam)))

    face = "M9.4 0Q9-1.6 7.8-2.6L5.4-3Q4.2-1.4 4.2 0 4.2 1.4 5.4 3L7.8 2.6Q9 1.6 9.4 0Z"
    feeler = "M8.4-1.2Q10.4-1.8 11.6-.8"
    head = defs.shape("head", (
        mirrored_pair(svg.path(feeler, "none", stroke=INK, stroke_width=1.3)
                        + svg.path(feeler, "none", stroke=pale, stroke_width=0.5))
        + svg.path(face, pale, **ink_line(INK, 0.65))
        + svg.path("M8.8 0H5", None, stroke=gleam, stroke_width=0.9)
        + mirrored_pair(svg.circle(6.6, -3.4, 2.4, dark, **ink_line(INK, 0.55))
                        + svg.circle(6.9, -3.4, 2, defs.radial("eye", (6.9, -3.4), 2, (
                            (0.4, "#fff"), (1, BONE.mid)))))))

    def legs(pose: Pose, shift: float) -> str:
        markup = ""
        for side in BOTH_SIDES:
            pairs = ""
            for index, (hip, foot, travel) in enumerate((((-4.8, -1), (-11, -8.6), 1.7),
                                                         ((-3.6, -1.2), (-4.8, -11.9), 2.7))):
                lag = 150 * index + (165 if side > 0 else 0)
                place = foot[0] + travel * pose.stride(lag), foot[1] + pose.lift(lag)
                pairs += jointed_leg(thigh, shin, (hip[0] + shift, hip[1]), place, thigh_length,
                                     shin_length, 1)
            markup += svg.group(pairs, svg.scale(1, side))
        return markup

    def arms(pose: Pose) -> str:
        """The upper arm swings around the shoulder and the sickle around the elbow. The windup opens both
        sickles wide, the strike snaps them shut in front of the head."""
        markup, joint_root = "", (3, -1.2)
        for side in BOTH_SIDES:
            if pose.action == "walk":
                lag = 90 if side > 0 else 240
                shoulder, stretch = -101 + 6 * pose.stride(lag), 1.1
                elbow = 6 * pose.stride(lag - 60) + 1
            else:
                shoulder, stretch, elbow = ((-116, 0.86, -36), (-87, 0.86, 15), (-99, 1.06, -6))[pose.index]
            joint = polar(7 * stretch, shoulder, joint_root)
            markup += svg.group(
                svg.use(upper_arm, svg.translate(*joint_root) + svg.rotate(shoulder)
                        + svg.scale(stretch, 1))
                + svg.use(sickle, svg.translate(*joint) + svg.rotate(elbow)),
                svg.scale(1, side))
        return markup

    def draw(pose: Pose) -> str:
        shift = (-1.6, 0.4, 0)[pose.index] if pose.action == "attack" else 0
        flutter = 2.4 + 1.4 * pose.stride(60) + 14 * max(pose.reach, 0)
        wings = "".join(svg.use(wing, svg.scale(1, side) + svg.rotate(flutter, -3, 0))
                        for side in BOTH_SIDES)
        pupil_x = 7.7 + 0.4 * pose.stride(40)
        front = svg.use(head) + pinprick_eyes([(pupil_x, -3), (pupil_x, 3)], 0.6)
        return (legs(pose, shift) + svg.use(abdomen, svg.rotate(5 * pose.stride(), -4)) + wings
                + svg.group(arms(pose) + svg.use(thorax) + front, svg.translate(shift)))

    return enemy_record("runner", defs, palette.ENEMY_COLORS["runner"], draw)


def yow_guy() -> dict[str, Any]:
    """From above: a broad red-brown bear under a riveted car hood, with an open bear trap that bites into
    its rump. The large light face between round ears, the steel hood and the toothed jaws behind it have
    to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "tank")
    fur = hide_ramp(palette.ENEMY_COLORS["tank"], "#24110a", "#ffe6ae")
    pelt = mix(fur.mid, RUST.light, 0.5)
    dark, dusk = mix(pelt, fur.shadow, 0.6), mix(pelt, fur.shadow, 0.17)
    source = seeded_random(WORLD, "tank", "fur")

    claws = defs.shape("claws", svg.path("".join(
        f"M2.4 {middle - 0.9:.2f}Q4.8 {middle - 1:.2f} 6.2 {middle * 1.12 + 0.1:.2f} "
        f"4.6 {middle + 0.9:.2f} 2.4 {middle + 0.9:.2f}Z" for middle in (-2.7, 0, 2.7)), BONE.light,
        **ink_line(INK, 0.6)))
    paw = defs.shape("paw", (
        svg.path("M-4.4-2.4Q-2.6-4.2 1-4 3.6-4 3.6-1.5 4.7-1.4 4.7 0 4.7 1.4 3.6 1.5 3.6 4 1 4"
                 "-2.6 4.2-4.4 2.4-5.2 0-4.4-2.4Z",
                 defs.radial("paw-paint", (0, 0), 5.6, ((0.6, dusk), (1, dark))), **ink_line(INK, 0.7))
        + svg.path("M3.6-1.5 1.6-1.3M3.6 1.5 1.6 1.3", None, stroke=fur.shadow, stroke_width=0.6)))
    arm = defs.shape("arm", svg.path(limb((-7.4, 4.6), (-1.6, 0.4), 7.4, 8.6, 6.4), mix(dark, dusk, 0.5),
                                     **ink_line(INK, 0.7)))

    back = mirrored_outline(defs, "back", shaggy_half(source, [
        (7, 0), (6.4, -7.6), (3, -9.8), (-1.4, -9.8), (-5.6, -8.8), (-10.6, -8.8), (-14.8, -6),
        (-15.4, 0)], 9, 1.4))
    body = defs.shape("body", raised(back, defs.radial("pelt", (-4, 0), 13, (
        (0.1, mix(pelt, fur.light, 0.3)), (0.6, pelt), (1, fur.mid))), 0.7))

    # The trap lies open on the rump: two jaws whose teeth reach for each other, and a flat spring at each
    # hinge.
    springs = "M0-5V-9M0 5V9"
    jaws = "M1.2-5Q5-4.4 5 0 5 4.4 1.2 5M-1.2-5Q-5-4.4-5 0-5 4.4-1.2 5"
    trap = defs.shape("trap", (
        svg.path(springs, None, stroke=INK, stroke_width=3.4)
        + svg.path(springs, None, stroke=STEEL.light, stroke_width=2.2)
        + svg.ellipse(0, 0, 5, 5.2, fur.shadow, **ink_line(INK, 1.1))
        + svg.path("M4.6-4.2 .4-2.6 4.8-1.4ZM5-1.3.2 0 5 1.3ZM4.8 1.4.4 2.6 4.6 4.2Z"
                   "M-5-2.7-.2-1.3-5-.1ZM-5 .1-.2 1.3-5 2.7ZM-3.6-4.8-.6-3.8-4.6-2.8Z"
                   "M-3.6 4.8-.6 3.8-4.6 2.8Z", "#fff", stroke=INK, stroke_width=0.35)
        + svg.path(jaws, "none", stroke=INK, stroke_width=2.8)
        + svg.path(jaws, "none", stroke=STEEL.light, stroke_width=1.8)))

    plate = "M3.4-8Q4.6-3.4 4.6 0 4.6 3.4 3.4 8L-2.6 9Q-3.6 7-3.6 0-3.6-7-2.6-9Z"
    hood = defs.shape("hood", (
        svg.path(plate, mix(STEEL.mid, STEEL.light, 0.75), **ink_line(INK, 0.7))
        + svg.path("M4.6-2.2-3.6-3.2V3.2L4.6 2.2Z", palette.STEEL_HIGHLIGHT)
        + mirrored_pair(svg.path("M-2.6-9-3.5-6.6-1.8-6.8-.8-5.8.4-7.2 1.6-8.4Z",
                                 mix(RUST.mid, RUST.light, 0.6)))
        + svg.path(plate, "none", stroke=palette.STEEL_HIGHLIGHT, stroke_width=0.5)
        + rivet_heads([(-2.4, -4.5), (-2.4, 4.5)], 0.6, STEEL)))

    skull = mirrored_outline(defs, "skull", shaggy_half(source, [
        (7.4, 0), (6.9, -2.6), (5, -3.9), (3.4, -5.4), (0.6, -7), (-3.6, -6.8), (-6.4, -4), (-7, 0)], 7, 1))
    head = defs.shape("head", (
        mirrored_pair(svg.circle(-4, -6.3, 2.5, pelt, **ink_line(INK, 0.75))
                      + svg.circle(-3.4, -5.9, 1.4, fur.shadow))
        + raised(skull, defs.radial("brow", (0.6, 0), 8, (
            (0, mix(fur.light, BONE.light, 0.6)), (0.6, mix(fur.light, BONE.light, 0.2)), (1, fur.light))),
            0.7)
        + svg.ellipse(4.4, 0, 2.9, 2.9, BONE.light)
        + svg.path("M6.8 0Q6.8-1.9 5.4-1.8 3.8-1.2 3.8 0 3.8 1.2 5.4 1.8 6.8 1.9 6.8 0ZM3.8 0H2", INK,
                   stroke=INK, stroke_width=0.5)
        + mirrored_pair(svg.circle(1.2, -3.7, 1.8, palette.HAZARD, **ink_line(INK, 0.5))
                        + svg.path("M3.6-.9Q.8-1.4-1.8-5 1.6-4.2 3.6-.9Z", INK))
        + pinprick_eyes([(1.9, -3.9), (1.9, 3.9)], 0.5)))

    def draw(pose: Pose) -> str:
        hind = arms = paws = ""
        lunge = (-1.6, -2.6, -1)[pose.index] if pose.action == "attack" else 0
        for side in BOTH_SIDES:
            lag = 160 if side > 0 else 0
            mirror = svg.scale(1, side)
            step = -7.6 + 3 * pose.stride(lag + 200)
            hind += svg.group(svg.use(claws) + svg.use(paw),
                              mirror + svg.translate(step, -11.6) + svg.rotate(-30) + svg.scale(0.85))
            place, turn = (7.3 + 3.4 * pose.stride(lag), -9.6), 4
            if pose.action == "attack":
                place, turn = (((3.4, -11.1), -30), ((10.2, -7), 28), ((8.4, -9.4), 10))[pose.index]
            reached = (mirror + svg.translate(*place) + svg.rotate(turn)
                       + svg.scale(0.9 + 0.05 * pose.lift(lag)))
            arms += svg.use(arm, reached)
            paws += svg.group(svg.use(claws) + svg.use(paw), reached)
        return (hind + arms + paws + svg.use(body)
                + svg.use(trap, svg.translate(-10) + svg.rotate(6 * pose.stride(30)) + svg.scale(0.92))
                + svg.use(hood, svg.translate(0.4 + 0.2 * lunge) + svg.rotate(3 * pose.stride(20)))
                + svg.use(head, svg.translate(7.6 + 0.3 * pose.stride(110) + lunge) + svg.scale(1.12)))

    return enemy_record("tank", defs, palette.ENEMY_COLORS["tank"], draw)


def shell_shocked() -> dict[str, Any]:
    """From above: a hermit crab that lives in a cracked army helmet with a star on its front. The
    steel-blue helmet with its bright brim, the crack, and two fat coral claws in front have to survive
    at 24 pixels."""
    defs = UnitDefs(WORLD, "shielded")
    helmet = hide_ramp(palette.ENEMY_COLORS["shielded"], "#1c2436", "#ffffff")
    crust, slate = mix(CORAL.mid, CORAL.shadow, 0.28), mix(helmet.mid, helmet.shadow, 0.5)
    middle = -3

    rod = rounded_paint(defs, "rod", 1.5, ((0, CORAL.light), (0.4, CORAL.mid), (1, crust)))
    leg = defs.shape("leg", (
        svg.path("M5-1Q7.6-1.4 9 1.8 6.8 1.5 5 1Z", crust, **ink_line(INK, 0.6))
        + svg.path(limb((0, 0), (5.6, 0), 2.2, 3.4, 2), rod, **ink_line(INK, 0.6))
        + svg.path("M3-1.2H4.9V1.2H3Z", INK, opacity=0.4)))
    claw_paint = defs.radial("claw", (3.6, -0.6), 5, ((0, CORAL.light), (0.6, CORAL.mid), (1, crust)))
    # Both fingers end in dark tips, and a light edge runs along the outer side of the claw.
    palm = defs.shape("palm", (
        svg.path(limb((-5.6, 3.4), (0.6, 0), 2.6, 3.4, 2.4), CORAL.mid, **ink_line(INK, 0.65))
        + svg.path("M-.4-.8Q.4-4 4-3.7 7.4-3 7.8 1.4 6.2-.5 4.6-.6 3.4 0 3.6 1.4 1.6 2.6.2 1.6"
                   "-.7.6-.4-.8Z", claw_paint, **ink_line(INK, 0.75))
        + svg.path("M7.8 1.4Q7.6-.8 6.4-2.2L5.4-.6Q6.6-.2 7.8 1.4Z", CORAL.shadow)
        + svg.path("M.3-1.4Q1.2-3.2 3.8-3.1 5-2.9 5.8-2.2", "none", stroke="#ffd0b8", stroke_width=0.6)
        + rivet_heads([(1.6, 0.2), (3, -1.4)], 0.5, CORAL)))
    finger = defs.shape("finger", (
        svg.path("M2.6 1.2Q3.8.2 5 1.3 6 2.4 7.3 2.4 5.6 4.2 3.4 3.2 2.1 2.4 2.6 1.2Z", claw_paint,
                 **ink_line(INK, 0.6))
        + svg.path("M7.3 2.4Q6.2 2.4 5.4 1.7L4.9 3.4Q6.2 3.4 7.3 2.4Z", CORAL.shadow)))
    eye = defs.shape("eye", (
        svg.path("M5 0H9.6", "none", stroke=INK, stroke_width=2.4)
        + svg.path("M5 0H9.6", "none", stroke=CORAL.mid, stroke_width=1.2)
        + svg.circle(10.2, 0, 1.6, defs.radial("eyeball", (10.6, 0), 2.1, (
            (0, "#fff"), (0.55, BONE.light), (1, BONE.shadow))), **ink_line(INK, 0.55))
        + pinprick_eyes([(10.9, 0)], 0.5)))

    dome_paint = defs.radial("dome", (0.6, 0), 8.8, (
        (0, "#f4f9fd"), (0.28, helmet.light), (0.6, helmet.mid), (0.86, slate), (1, helmet.shadow)))
    brim = defs.radial("brim", (0, 0), 11.2, (
        (0.7, helmet.shadow), (0.82, helmet.mid), (0.9, helmet.light), (1, helmet.mid)))
    # A dent is dark in its middle and has a bright edge. It has no lit side, because the helmet turns.
    dent = svg.circle(0, 0, 1.9, defs.radial("dent", (0, 0), 1.9, (
        (0, helmet.shadow, 0.85), (0.6, helmet.shadow, 0.3), (0.76, "#fff", 0.7), (1, "#fff", 0))),
                      transform="translate(-3.4 -4.6)rotate(-32)scale(1.15 .62)")
    # Star and chin straps are what makes a round steel shell an army helmet.
    star = svg.polygon(star_points((4.3, 0), 3.7, 1.6, 5), BONE.light, stroke=slate, stroke_width=0.5)
    strap = (svg.path("M-1.4-10H1.4L1.1-6.9H-1.1Z", palette.CANVAS.mid, **ink_line(INK, 0.5))
             + svg.path("M-.8-7.8H.8", None, stroke=palette.HAZARD, stroke_width=0.9))
    # The crack starts wide at the splintered rear of the brim and forks to both sides on the crown. Its
    # outline stays open at that end, or a light line would close it off.
    lines = (
        ([(-8, -0.5), (-5.8, 0.8), (-3.8, -0.4), (-2.4, 0.7), (-0.4, -0.5), (1.4, 0.3),
          (3.4, -0.5), (5, 0.1)], [2.4, 1.8, 1.5, 1.3, 1.1, 0.8, 0.5, 0.1]),
        ([(-3.8, -0.3), (-2.8, -2.2), (-0.8, -3.2), (0.2, -5)], [1.3, 1, 0.8, 0.1]),
        ([(-2.4, 0.6), (-1.8, 2.6), (0, 3.4), (0.4, 5.2)], [1.3, 1, 0.8, 0.1]))
    crack = defs.shape("crack", "".join(
        svg.path(svg.polygon_path(tapered_stroke(line, widths), closed=False), None)
        for line, widths in lines))
    shell = defs.shape("shell", (
        svg.path("M-9.2-2.8Q-7.4-9 0-9.1 7.4-9 10.2-4.6 12 0 10.2 4.6 7.4 9 0 9.1-7.4 9-9.2 2.8"
                   "L-8 1.4-8.6.2-7.7-1.2Z", brim, **ink_line(INK, 0.85))
        + svg.ellipse(0.2, 0, 8.4, 7.4, dome_paint, **ink_line(INK, 0.4))
        + mirrored_pair(dent + strap) + star
        + svg.use(crack, None, fill=INK, stroke=helmet.light, stroke_width=0.5, opacity=0.55)
        + svg.use(crack, None, fill=INK)))

    def draw(pose: Pose) -> str:
        legs = claws = eyes = ""
        for side in BOTH_SIDES:
            markup = ""
            for index, degrees in enumerate((-70, -104, -136)):
                swing = 15 * pose.stride(160 * index + (200 if side > 0 else 0)) - 8 * pose.reach
                place = polar(4.9, degrees, (middle, 0))
                markup += svg.use(leg, svg.translate(*place) + svg.rotate(degrees + swing))
            legs += svg.group(markup, svg.scale(1, side))
            if pose.action == "walk":
                lag = 210 if side > 0 else 30
                push, turn = 0.8 * pose.stride(lag), 5 * pose.stride(lag + 60)
                gape = 6 + 8 * pose.lift(lag)
            else:
                push, turn, gape = ((-2.6, -20, 34), (1.9, 14, -6), (0.4, 4, 8))[pose.index]
            claws += svg.group(
                svg.use(finger, svg.rotate(gape, 2.6, 1.6)) + svg.use(palm),
                svg.scale(1, side) + svg.translate(4.4 + push, -7.4) + svg.rotate(turn))
            stalk = svg.translate(0.5 * pose.stride(80) - 1.6 * max(pose.reach, 0), -1.8)
            sway = svg.rotate(-6 - 7 * pose.stride(140 if side > 0 else 0))
            eyes += svg.use(eye, svg.scale(1, side) + stalk + sway)
        rock = (svg.translate(middle - 0.6 * pose.reach) + svg.rotate(5 * pose.stride(45))
                + svg.scale(0.93))
        return legs + claws + eyes + svg.use(shell, rock)

    return enemy_record("shielded", defs, palette.ENEMY_COLORS["shielded"], draw)
