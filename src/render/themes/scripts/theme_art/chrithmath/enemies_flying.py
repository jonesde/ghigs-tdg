"""Toys that fly on paper wings and on a string. Drawn in world units, facing +X."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import polar, star_points
from ..shading import UnitDefs, ink_line
from . import palette
from .enemies_materials import INK, WORLD, repainted_path, ribbon_bow

KITE_NOSE, KITE_SPAR, KITE_REAR, KITE_HALF_WIDTH = 11.6, 5, -5.8, 6.6
LAST_BOW_X, BOW_COUNT = -11.3, 3


def paper_kite() -> dict[str, Any]:
    """The classic long kite: cream paper with two cranberry panels in the tapering rear, stretched over
    two thin spars, a brass nose, and a tail with three ribbon bows that streams behind and swings."""
    defs = UnitDefs(WORLD, "flyer")
    color = palette.ENEMY_COLORS["flyer"]
    red, gold = palette.PEPPERMINT, palette.GOLD
    halves = defs.mirrored_shape("sail", svg.path(
        f"M{svg.numbers((KITE_NOSE, 0.3))}V0Q{svg.numbers((7.1, -2.9, KITE_SPAR, -KITE_HALF_WIDTH))} "
        f"{svg.numbers((-1, -4, KITE_REAR, 0))}V.3Z", None))
    panels = defs.shape("panels", sail_panels(defs, color))
    spars = (f"M{svg.number(KITE_NOSE - 1)} 0H{svg.number(KITE_REAR + 0.5)}"
             f"M{svg.number(KITE_SPAR)}-6.4V6.4")
    frame = defs.shape("frame", (
        svg.path(spars, None, stroke=INK, stroke_width=2.2, opacity=0.1)
        + svg.path(spars, None, stroke=palette.CHOCOLATE.mid, stroke_width=1)
        + svg.path(spars, None, stroke=palette.WOOD.light, stroke_width=0.35)
        + svg.circle(KITE_SPAR, 0, 1.2, red.mid, **ink_line(INK, 0.45))
        + svg.circle(KITE_SPAR, 0, 0.55, red.light)
        + svg.path("M12 0 8.8 1.9Q9.5 0 8.8-1.9Z", gold.mid, **ink_line(INK, 0.5))
        + svg.path("M11.1 0 9.6 .8Q9.9 0 9.6-.8Z", gold.light)))
    bow = defs.shape("bow", ribbon_bow(red))

    def tail(rear_x: float, pose: Pose) -> str:
        """The wave runs from the sail to the end. The strike pulls the string straight."""
        first_x = rear_x - 1.2
        spacing = (first_x - LAST_BOW_X) / (BOW_COUNT - 1)
        swing = 2.1 if pose.reach == 0 else 1.2 * (1 - pose.reach)
        string = [(rear_x + 0.4, 0.0)]
        for step in range(BOW_COUNT):
            turn = 45 * pose.index - 50 * step if pose.action == "walk" else 60 + 150 * step
            string.append((first_x - spacing * step,
                           swing * (0.45 + 0.25 * step) * math.sin(math.radians(turn))))
        markup = repainted_path(defs, "tail" + pose.name, svg.smooth_path(string, closed=False), (
            {"stroke": INK, "stroke_width": 1.6},
            {"stroke": palette.ICING.light, "stroke_width": 0.8}), 1)
        for before, place in zip(string, string[1:]):
            slope = math.degrees(math.atan2(before[1] - place[1], before[0] - place[0]))
            markup += svg.use(bow, svg.translate(*place) + svg.rotate(slope) + svg.scale(0.5, 0.78))
        return markup

    def draw(pose: Pose) -> str:
        reach = pose.reach
        shift = (0.3 if reach > 0 else 6) * reach
        length, width = 1 + 0.04 * reach, 1 - 0.2 * reach
        sail = svg.scale(length, width)
        paper = "".join(
            svg.use(panels, svg.scale(length, side * (width + 0.09 * pose.stride(lag))))
            for side, lag in ((1, 0), (-1, 130)))
        return (tail(KITE_REAR * length + shift, pose)
                + svg.group(svg.use(halves, sail, stroke=INK, stroke_width=1.9)
                            + svg.use(halves, sail, fill=palette.ICING.light) + paper
                            + svg.use(frame, sail), svg.translate(shift)))

    return enemy_record("flyer", defs, color, draw)


def sail_panels(defs: UnitDefs, color: str) -> str:
    """The two panels of one side. The wind bulges them, so each is light in the middle and dark along
    the spars. They are drawn at half their length and stretched, so that the round gradients get
    long."""
    red, wood, icing = palette.PEPPERMINT, palette.WOOD, palette.ICING
    paper = defs.radial("paper", (3.5, -2.1), 2.8, (
        (0, icing.light), (0.45, color), (1, mix(color, wood.mid, 0.6))))
    cranberry = defs.radial("cranberry", (0.7, -2.4), 3.2, (
        (0, red.light), (0.4, red.mid), (1, mix(red.shadow, INK, 0.25))))
    near = "M5.5 0Q3.7-2.2 2.5-5.9V0Z"
    far = "M2.5-5.3Q-.2-3.3-2.5-.4L-2.4 0H2.5Z"
    creases = "M2.5 0 3.5-3M2.5 0-.1-3"
    return svg.group(svg.path(near, paper) + svg.path(far, cranberry)
                     + svg.path(creases, None, stroke=icing.light, stroke_width=0.25, opacity=0.6),
                     "scale(2 1)")


YO_YO_CENTER, YO_YO_RADIUS = 4.5, 8
FINGER_LOOP_X = -8.8
# The star has five tips, so three fifths of a turn bring the walk back to its first frame.
SPIN_STEP = 3 * 72 / 8


def yo_yo() -> dict[str, Any]:
    """A yo-yo that lies flat and spins like a flying saucer: a rounded violet rim, a painted star in
    the dish, a brass cap on the axle, and the string that streams behind and ends in the finger loop."""
    defs = UnitDefs(WORLD, "jet")
    color = palette.ENEMY_COLORS["jet"]
    icing, gold = palette.ICING, palette.GOLD
    violet = Ramp(mix(color, palette.REGIONS[2].path, 0.55), color, mix(color, icing.light, 0.45))
    deep_violet = mix(violet.shadow, INK, 0.45)

    rim = defs.radial("rim", (0, 0), YO_YO_RADIUS, (
        (0.72, violet.shadow), (0.8, color), (0.87, violet.light), (0.93, color), (1, violet.shadow)))
    dish = defs.radial("dish", (0, 0), 5.9, (
        (0, violet.light), (0.45, color), (0.85, violet.shadow), (1, deep_violet)))
    shine = "".join(f"M{svg.numbers(polar(6.9, middle - 30))}A6.9 6.9 0 0 1 "
                    f"{svg.numbers(polar(6.9, middle + 30))}" for middle in (90, -90))
    disc = defs.shape("disc", svg.circle(0, 0, YO_YO_RADIUS, violet.light, **ink_line(INK, 0.9))
                      + svg.circle(0, 0, YO_YO_RADIUS - 0.4, rim)
                      + svg.path(shine, "none", stroke=icing.light, stroke_width=0.8)
                      + svg.circle(0, 0, 5.8, dish, stroke=deep_violet, stroke_width=0.7))
    outline = svg.polygon(star_points((0, 0), 5.9, 2.9, 5), icing.light, stroke=deep_violet,
                          stroke_width=0.6)
    low_side = mix(icing.mid, icing.shadow, 0.6)
    star = defs.shape("star", outline + "".join(
        svg.path("M0 0L5.9 0 2.35 1.7Z", low_side, transform=svg.rotate(72 * tip)) for tip in range(5)))
    cap = defs.shape("cap", svg.circle(0, 0, 2.5, INK, opacity=0.25)
                     + svg.circle(0, 0, 1.7, gold.mid, **ink_line(INK, 0.5))
                     + svg.circle(0, 0, 1, gold.light))

    knot = defs.shape("knot", svg.circle(0, 0, 0.8, icing.light, **ink_line(INK, 0.4)))

    def string(center_x: float, pose: Pose) -> str:
        """One line from below the disc into the loop. The strike pulls it straight."""
        start_x, turn, slack = center_x - 6, 45 * pose.index, 1.0 - max(pose.reach, 0)
        length = start_x - FINGER_LOOP_X
        points = [(start_x, 0.0)]
        for step in range(1, 5):
            swing = math.sin(math.radians(turn - 62 * step if pose.action == "walk" else 100 * step))
            points.append((start_x - length * step / 4, 2.4 * slack * (step / 4) ** 0.6 * swing))
        end, before = points[-1], points[-2]
        slope = math.degrees(math.atan2(before[1] - end[1], before[0] - end[0]))
        loop = [polar(2, slope + turned, polar(-2, slope, end)) for turned in (120, 240)]
        line = (svg.smooth_path(points, closed=False)
                + "".join(f"A2 2 0 0 1 {svg.numbers(point)}" for point in (*loop, end)))
        return repainted_path(defs, "string" + pose.name, line, (
            {"stroke": INK, "stroke_width": 2.4}, {"stroke": icing.light, "stroke_width": 1.2},
            {"stroke": icing.shadow, "stroke_width": 0.5, "stroke_dasharray": ".1 1"})) + svg.use(
                knot, svg.translate(*polar(1, slope, end)))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        center_x = YO_YO_CENTER + (0.5 if reach > 0 else 11) * reach
        turned = SPIN_STEP * pose.index if pose.action == "walk" else 40 * pose.index
        return string(center_x, pose) + svg.group(
            svg.use(disc) + svg.use(star, svg.rotate(turned)) + svg.use(cap),
            svg.translate(center_x))

    return enemy_record("jet", defs, color, draw)
