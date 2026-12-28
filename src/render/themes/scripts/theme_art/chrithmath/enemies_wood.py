"""Wooden toys: the peg man in his marble, and Jack in his box. Drawn in world units, facing +X."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import polar, tapered_stroke
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_materials import (DEEP_GLASS, INK, WORLD, across_axis, edged_shape, jingle_bell,
                                mirrored_outline, part_shadow, repainted_path, scalloped_circle)

GLASS_RADIUS = 12
# The degrees between two vanes. In one walk loop the marble rolls half around.
VANE_STEP = 90


def marble_man() -> dict[str, Any]:
    """A wooden peg man in red inside a glass marble. He pushes with both hands against the front of the
    glass, and the twisted vanes of a cat's eye run backward under him as the marble rolls."""
    defs = UnitDefs(WORLD, "shielded")
    color = palette.ENEMY_COLORS["shielded"]
    red, wood, icing, gold = palette.PEPPERMINT, palette.WOOD, palette.ICING, palette.GOLD
    deep, pale = mix(color, DEEP_GLASS, 0.8), mix(color, icing.light, 0.3)
    shine, glare = mix(color, icing.light, 0.6), mix(color, icing.light, 0.78)

    floor = defs.radial("floor", (0, 0), GLASS_RADIUS, (
        (0, pale), (0.4, mix(color, pale, 0.4)), (0.85, color), (1, deep)))
    marble = defs.shape("marble", svg.circle(0, 0, GLASS_RADIUS, floor, **ink_line(INK, 0.8)))
    glass = defs.radial("glass", (0, 0), GLASS_RADIUS, (
        (0.64, deep, 0), (0.8, deep, 0.35), (0.88, deep, 0.95), (0.93, deep, 1), (0.95, shine, 1),
        (1, pale, 1)))
    # Light that went through the ball gathers at its rear.
    glow = svg.circle(0, 0, GLASS_RADIUS - 2, defs.radial("glow", (-9.5, 0), 6.5, (
        (0, shine, 0.6), (0.4, shine, 0.25), (1, shine, 0))))
    cover = defs.shape("cover", svg.circle(0, 0, GLASS_RADIUS, glass) + glow
                       + mirrored_pair(svg.path(window_reflection(5.3, 8.6), glare, opacity=0.85)))
    coat = mirrored_outline(defs, "coat", "M2.4 0Q2.8-3.2-.4-3.8-2.7-4-4.1-2.6-5.1-1.3-5.1 0")
    coat_paint = defs.radial("red", (-2.6, 0), 5, ((0, red.light), (0.55, red.mid), (1, red.shadow)))
    arm = defs.shape("arm", "".join(
        svg.path("M-.6-3.4Q4-5.2 7.4-3.4", "none", stroke=paint, stroke_width=width)
        for paint, width in ((INK, 3.3), (red.mid, 2.3)))
        + svg.ellipse(8.4, -3, 1.1, 1.7, wood.light, **ink_line(INK, 0.5)))
    head_paint = defs.radial("wood", (2, 0), 3.5, (
        (0, mix(wood.light, icing.light, 0.55)), (0.55, wood.light), (1, wood.mid)))
    torso = defs.shape("torso", part_shadow(coat, 0.8, 0.25)
                       + edged_shape(coat, coat_paint, red.light, 0.5, 0.3)
                       + svg.circle(2, 0, 3.9, INK, opacity=0.3)
                       + svg.circle(2, 0, 3.1, head_paint, **ink_line(INK, 0.5))
                       + svg.circle(2, 0, 1.9, "none", stroke=wood.mid, stroke_width=0.3, opacity=0.6))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        shift = (1.7 if reach > 0 else 3.6) * reach
        lean, push = ((1.7, 0.8) if reach > 0 else (4.4, 6)) if reach else (0, 0)
        rolled = 180 * pose.index / 8 if pose.action == "walk" else 24 * pose.index
        vanes = svg.path("".join(glass_vane(135 - VANE_STEP * step - rolled, 9) for step in range(4)),
                         gold.mid, 1, stroke=shine, stroke_width=0.8)
        arms = "".join(
            svg.use(arm, svg.translate(1.1 * pose.stride(lag) + push * reach) + svg.scale(1, side))
            for side, lag in ((1, 180), (-1, 340)))
        man = arms + svg.use(torso, svg.translate(lean * reach))
        return svg.group(svg.use(marble) + vanes + man + svg.use(cover), svg.translate(shift))

    return enemy_record("shielded", defs, color, draw)


def glass_vane(longitude: float, half_width: float) -> str:
    """One twisted band of color from pole to pole of a ball that rolls along X. `longitude` is where
    its middle stands: -90 at the rear rim, 0 in the middle, 90 at the front rim."""
    radius = GLASS_RADIUS - 1.2
    edges: list[list[Point]] = [[], []]
    for latitude in range(-75, 76, 25):
        for edge, offset in zip(edges, (half_width, -half_width)):
            turn = longitude + 26 * math.sin(math.radians(latitude * 1.2)) + offset
            turn = math.radians(max(-90.0, min(90.0, turn)))
            edge.append((radius * math.cos(math.radians(latitude)) * math.sin(turn),
                         radius * math.sin(math.radians(latitude))))
    return svg.smooth_path([*edges[0], *reversed(edges[1])])


def window_reflection(inner: float, outer: float) -> str:
    """The panes of a window as they mirror in the near side of the glass."""
    middle = (inner + outer) / 2
    panes = ""
    for low, high in ((inner, middle - 0.25), (middle + 0.25, outer)):
        for start, end in ((-104, -82), (-78, -56)):
            panes += (f"M{svg.numbers(polar(low, start))}L{svg.numbers(polar(high, start))}"
                      f"A{svg.numbers((high, high))} 0 0 1 {svg.numbers(polar(high, end))}"
                      f"L{svg.numbers(polar(low, end))}"
                      f"A{svg.numbers((low, low))} 0 0 0 {svg.numbers(polar(low, start))}Z")
    return panes


BOX_REAR, BOX_FRONT, BOX_SIDE = -15.6, 8.8, 13.9
SPRING_REAR, SPRING_LENGTH = -6.8, 12
# Lighter than the red of the box, so that hat and box also separate in gray.
JESTER_GREEN = Ramp(palette.FIR.mid, mix(palette.FIR.light, palette.ENEMY_COLORS["aegis"], 0.45),
                    mix(palette.ENEMY_COLORS["aegis"], palette.ICING.light, 0.55))


def jack_in_the_box() -> dict[str, Any]:
    """The square red box with its lid folded back, the bold spring that rises from the dark inside,
    and on it Jack from above: a jester hat with three belled horns, a big red nose and a white beard
    below its edge, and two white gloves that reach forward."""
    defs = UnitDefs(WORLD, "boss")
    color = palette.ENEMY_COLORS["boss"]
    green, gold = JESTER_GREEN, palette.GOLD

    box = defs.shape("box", toy_box(defs, color))
    lid = defs.shape("lid", box_lid(color))
    spring = defs.shape("spring", coil_spring(defs, SPRING_LENGTH, 3))
    bell = defs.shape("bell", jingle_bell(2.1) + svg.circle(0.4, 0, 0.55, gold.shadow)
                      + svg.path("M.7 0H1.8", None, stroke=gold.shadow, stroke_width=0.6))
    collar = defs.shape("collar", pleated_ruff(defs))
    low_felt = mix(green.mid, green.shadow, 0.6)
    side_felt = defs.linear("side-felt", (0, -3.4), (0, -14), (
        (0, low_felt), (0.25, green.mid), (0.75, green.mid), (1, low_felt)))
    front_felt = across_axis(defs, "front-felt", 4.6, (
        (0.3, mix(green.mid, green.light, 0.6)), (1, green.mid)))
    side_horn = defs.shape("side-horn", hat_horn(
        ((-1.4, -1.6), (-2.2, -6), (-1.2, -10.2), (2, -13)), (10, 8.8, 6.2, 2.4), side_felt)
        + svg.use(bell, svg.translate(3, -13.7) + svg.rotate(-45)))
    front_horn = defs.shape("front-horn", hat_horn(
        ((-6.6, 0), (-3, 0), (0.8, 0), (3.6, 0)), (7, 9, 6.8, 3), front_felt)
        + svg.use(bell, svg.translate(4.6)))
    face = defs.shape("face", jester_face(defs))
    glove = defs.shape("glove", white_glove())

    def draw(pose: Pose) -> str:
        reach = pose.reach
        strike = max(reach, 0)
        neck = 6.4 + 0.8 * pose.stride(0) + (3.9 if reach > 0 else 10) * reach
        flap = 1 + 0.06 * pose.stride(70) - 0.12 * reach
        sleeves = gloves = ""
        for side, lag in ((1, 0), (-1, 150)):
            hand = (13 + 1.5 * pose.stride(lag) + (3.9 if reach > 0 else 14) * reach,
                    side * (8.8 - 2 * strike))
            grown = 1 + 0.12 * strike
            sleeves += f"M{svg.numbers((neck - 1, side * 6))}L{svg.numbers(hand)}"
            gloves += svg.use(glove, svg.translate(*hand) + svg.scale(grown, side * grown))
        sleeves = repainted_path(defs, "sleeves" + pose.name, sleeves, (
            {"stroke": INK, "stroke_width": 5.4},
            {"stroke": green.mid, "stroke_width": 3.6}), 1)
        horns = "".join(
            svg.use(side_horn, svg.scale(1, side) + svg.rotate(-14 * reach + 8 * pose.stride(lag)))
            for side, lag in ((1, 20), (-1, 170)))
        horns += svg.use(front_horn, svg.rotate(7 * pose.stride(60)))
        return (svg.use(lid, svg.translate(BOX_REAR + 0.4) + svg.scale(flap, 1)) + svg.use(box)
                + svg.use(spring, svg.translate(SPRING_REAR)
                          + svg.scale((neck - SPRING_REAR) / SPRING_LENGTH, 1)) + sleeves
                + svg.group(svg.use(collar) + svg.use(face), svg.translate(neck)) + gloves
                + svg.group(horns, svg.translate(neck)))

    return enemy_record("boss", defs, color, draw)


def toy_box(defs: UnitDefs, color: str) -> str:
    """The open box from above: a gold rim, thick red walls, and the dark inside."""
    red, gold = palette.PEPPERMINT, palette.GOLD
    middle = (BOX_REAR + BOX_FRONT) / 2
    inside = defs.radial("inside", (middle, 0), 11, (
        (0, mix(INK, red.shadow, 0.1)), (0.55, mix(INK, red.shadow, 0.3)),
        (1, mix(INK, red.shadow, 0.8))))

    def frame(inset: float, fill: str, radius: float, **paint: object) -> str:
        return svg.rect(BOX_REAR + inset, inset - BOX_SIDE, BOX_FRONT - BOX_REAR - 2 * inset,
                        2 * (BOX_SIDE - inset), fill, radius, **paint)

    walls = defs.radial("walls", (middle, 0), 19, (
        (0.45, mix(color, red.shadow, 0.35)), (0.68, color), (1, mix(color, red.light, 0.4))))
    return (frame(0, gold.light, 2, **ink_line(INK, 1))
            + frame(0.5, gold.mid, 1.6)
            + frame(1.4, walls, 0.9, stroke=red.shadow, stroke_width=0.5)
            + frame(2.1, "none", 0.6, stroke=red.light, stroke_width=0.6)
            + frame(5.4, red.shadow, 1.6) + frame(6.1, inside, 1.2, stroke=INK, stroke_width=0.8))


def box_lid(color: str) -> str:
    """The inner side of the lid, hinged at its origin behind the box."""
    red, gold = palette.PEPPERMINT, palette.GOLD
    return (svg.rect(-5.9, -12.4, 6.5, 24.8, gold.mid, 1.4, **ink_line(INK, 1))
            + svg.path("M-5.4-11.4V11.4", None, stroke=gold.light, stroke_width=0.6)
            + svg.rect(-4.8, -11.3, 5.4, 22.6, mix(color, red.shadow, 0.5), 0.8, stroke=red.shadow,
                       stroke_width=0.5)
            + svg.path("M-.6-10.4V10.4", None, stroke=mix(red.shadow, INK, 0.5), stroke_width=1.4))


def coil_spring(defs: UnitDefs, length: float, coil_count: int) -> str:
    """Rings of tin wire along X, from the origin on, and wider the nearer they are to the camera. Scale
    it along X to stretch it."""
    tin = palette.TIN
    coil = defs.shape("coil", "".join(
        svg.ellipse(0, 0, 1.9, 5.2, "none", stroke=paint, stroke_width=width)
        for paint, width in ((INK, 3.4), (tin.mid, 2.1), (tin.light, 0.8))))
    return "".join(
        svg.use(coil, svg.translate(length * index / coil_count) + svg.scale(1, 0.86 + 0.09 * index))
        for index in range(coil_count))


def pleated_ruff(defs: UnitDefs) -> str:
    """A round white collar. Its pleats are the dashes of one wide circle."""
    icing, scallop_count, pleat_radius = palette.ICING, 13, 6.6
    cloth = defs.radial("cloth", (0, 0), 9, ((0.5, icing.shadow), (0.85, icing.light), (1, icing.mid)))
    collar = defs.shape("ruff", svg.path(scalloped_circle(7.9, scallop_count), None, 1))
    pleat_gap = svg.number(2 * math.pi * pleat_radius / scallop_count - 0.6)
    return (part_shadow(collar, 1.6) + svg.use(collar, fill=cloth, **ink_line(INK, 0.9))
            + svg.circle(0, 0, pleat_radius, "none", stroke=icing.shadow, stroke_width=2.4,
                         stroke_dasharray=f".6 {pleat_gap}", stroke_linecap="butt"))


def jester_face(defs: UnitDefs) -> str:
    """What shows of the head from above: the round nose, and the tip of the white beard under it."""
    red, icing = palette.PEPPERMINT, palette.ICING
    nose = defs.height_dome("nose", Ramp(red.mid, red.mid, red.light), (8.4, 0), 2.6)
    return (svg.path("M3-5.8Q8.8-5.6 11.4 0 8.8 5.6 3 5.8Z", icing.light, **ink_line(INK, 0.8))
            + svg.circle(8.4, 0, 2.4, nose, **ink_line(INK, 0.7)))


def hat_horn(line: Sequence[Point], widths: Sequence[float], cloth: str) -> str:
    """A stuffed horn of the hat along `line`, with the light on its ridge."""
    before, tip = line[-2:]
    ridge = svg.smooth_path([*line[1:-1], ((before[0] + tip[0]) / 2, (before[1] + tip[1]) / 2)],
                            closed=False)
    return (svg.path(svg.smooth_path(tapered_stroke(line, widths)), cloth, 1, **ink_line(INK, 0.9))
            + svg.path(ridge, "none", stroke=JESTER_GREEN.light, stroke_width=1.8))


def white_glove() -> str:
    """A padded glove with short, fat fingers."""
    icing = palette.ICING
    hand = ("M-2.4-1.8Q-1.6-3.4 .4-3 3.2-3.6 3.4-2.1 4.2-1.1 3.5-.2 4 .9 3.1 1.6 2.8 2.9 .9 2.6"
            "-1.4 3-2.5 1.6-3.2 0-2.4-1.8Z")
    return (svg.path(hand, icing.light, **ink_line(INK, 0.9))
            + svg.path("M.8-1.2H3M1 .4H3.1M.8 1.7H2.5", None, stroke=icing.shadow, stroke_width=0.6))
