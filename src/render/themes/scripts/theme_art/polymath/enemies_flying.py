"""Flyers of Polymath. They cross every ground, so each pairs a light material with a dark one."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import lighten, mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, symmetric_outline
from ..shading import UnitDefs, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_materials import (INK, TintedFacets, attack_travel, chalk_tip, closed_solid,
                                faceted_solid, lines, mirrored_lines, tinted_shade)
from .palette import FacetColors


def flyer() -> dict[str, Any]:
    """A bird folded from paper that is pale blue on one side and deep blue on the other."""
    defs, color = UnitDefs("polymath", "flyer"), palette.ENEMY_COLORS["flyer"]
    shades = FacetColors(color)
    deep_blue = "#164a72"
    reverse_side = mix(color, deep_blue, 0.8)
    fold_line = "#1f4663"
    half_span = 11.6

    def wing(pose: Pose) -> str:
        """The wing at y > 0, folded like a fan with creases that meet at the shoulder, its tip
        turned over. It turns about the body axis: seen from above a raised wing is shorter,
        lighter and slightly larger than a lowered one."""
        # The offset puts the widest wing into frame 0, which every still picture shows.
        phase = math.radians(pose.cycle(-25))
        drawn_back = max(pose.reach, 0.0)

        def flap(span: float) -> float:
            if pose.action == "attack":
                return 0.3 - 0.5 * drawn_back
            return 0.1 + 0.75 * math.sin(phase - 0.8 * span / half_span)

        def place(point_x: float, span: float) -> Point:
            nearness = 1 + 0.012 * span * math.sin(flap(span))
            sweep = 0.9 * math.cos(phase) if pose.action == "walk" else -5 * drawn_back
            return ((point_x + sweep * span / half_span) * nearness,
                    (0.7 + span * math.cos(flap(span))) * nearness)

        def tone(paint: str, span: float) -> str:
            lift = math.sin(flap(span))
            return lighten(paint, 0.25 * lift) if lift > 0 else mix(paint, deep_blue, -0.5 * lift)

        shoulder, armpit, wrist = place(4.4, 0), place(-3.8, 0), place(5.4, 5.6)
        front_fold, tip, rear_fold = place(2.4, 8.4), place(-5.4, half_span), place(-4.6, 7.6)
        crease, valley, inner_pleat = place(-0.9, 8.03), place(-2.9, 5.2), place(-4.6, 3)
        outline = [shoulder, wrist, front_fold, tip, rear_fold, valley, inner_pleat, armpit]
        facets = (([shoulder, wrist, front_fold, crease], lighten(color, 0.82), 7),
                  ([shoulder, crease, rear_fold], lighten(color, 0.1), 7),
                  ([shoulder, rear_fold, valley], mix(color, deep_blue, 0.3), 6),
                  ([shoulder, valley, inner_pleat], lighten(color, 0.4), 4),
                  ([shoulder, inner_pleat, armpit], mix(color, deep_blue, 0.3), 2),
                  ([front_fold, tip, rear_fold], reverse_side, 10))
        markup = "".join(svg.polygon(points, tone(paint, span)) for points, paint, span in facets)
        markup += svg.polyline([front_fold, rear_fold], fold_line, 0.5)
        return faceted_solid(outline, markup, shades, 0.95)

    tail_outline = symmetric_outline([(-9.4, 0), (-12.4, -4), (-9, -4.2), (-3, -0.8)])
    tail_half = (svg.polygon([(-3, 0), (-9.4, 0), (-12.4, 4)], mix(color, deep_blue, 0.16))
                 + svg.polygon([(-3, 0), (-12.4, 4), (-9, 4.2), (-3, 0.8)], color)
                 + svg.polygon([(-10.7, 1.7), (-12.4, 4), (-9, 4.2), (-7.9, 3.3)], reverse_side,
                               stroke=fold_line, stroke_width=0.35))
    tail = defs.shape("tail", faceted_solid(tail_outline, mirrored_pair(tail_half), shades, 0.95))

    # The beak lies in the fold of the head, so only a thin line parts them and no ink.
    beak_outline = symmetric_outline([(12, 0), (4.8, -1.9)])
    beak_ink = defs.shape("beak-ink", closed_solid(beak_outline, reverse_side, 0.9))
    beak = defs.shape("beak", (
        svg.polygon(beak_outline, reverse_side)
        + svg.polygon([(12, 0), (4.8, 0.8), (4.8, -0.8)], mix(reverse_side, color, 0.35))
        + svg.polyline([(4.8, -1.7), (11.4, 0), (4.8, 1.7)], shades.edge, 0.4)))
    body_outline = symmetric_outline([(7.6, 0), (2.4, -2.7), (-7.2, 0)])
    crown = [(2.4, -2.7), (0.4, 0), (2.4, 2.7)]
    body_ink = defs.shape("body-ink", closed_solid(body_outline, INK, 0.7))
    body = defs.shape("body", (
        svg.polygon(body_outline, mix(color, deep_blue, 0.24), stroke=fold_line, stroke_width=0.35)
        + svg.polygon([(7.6, 0), *crown], lighten(color, 0.85))
        + svg.line(0.4, 0, -6.6, 0, lighten(color, 0.7), 0.6)
        + svg.polyline(crown, mix(color, deep_blue, 0.5), 0.35)))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        # The box leaves little room ahead of the beak, so it draws back far before it strikes.
        thrust = 0.5 * reach if reach > 0 else 3.4 * reach
        beak_place = svg.translate(thrust) if reach else None
        return (svg.use(tail) + defs.placed_pair(f"wing-{pose.name}", wing(pose))
                + svg.use(beak_ink, beak_place)
                + svg.use(body_ink) + svg.use(beak, beak_place) + svg.use(body))

    return enemy_record("flyer", defs, color, draw)


def jet() -> dict[str, Any]:
    """From above: a long orange needle, cut like a stretched octahedron, between two slim blades of
    the same stone. The blades sweep back steeply and end in free tips far behind the tail. The needle
    and the two deep notches beside it have to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "jet"), palette.ENEMY_COLORS["jet"]
    shades = TintedFacets(color, "#7a1238")
    ember = tinted_shade(color, "#5c0a34", 0.11)

    # Drawn with its root at the origin, so that it can swing there. A ridge runs from root to tip.
    blade_outline: list[Point] = [(5.6, 1), (1.6, -3.6), (-10.8, -10.6), (-5.4, -2), (-4, 1)]
    rim = inset_outline(blade_outline, 0.45)
    root, crown, tip = (1.4, 1), (-1.6, -2.7), rim[2]
    leading = defs.linear("leading", (2, -2), (-11, -10), (
        (0, color), (0.5, lighten(color, 0.22)), (1, lighten(color, 0.42))))
    trailing = defs.linear("trailing", (-2, -1), (-11, -10), ((0, ember), (1, shades.rear)))
    blade = defs.shape("blade", (
        closed_solid(blade_outline, shades.edge, 0.85)
        + svg.polygon([rim[0], rim[1], tip, crown, root], leading)
        + svg.polygon([root, crown, tip, rim[3], rim[4]], trailing)
        + svg.path(lines([root, crown, tip]), "none", stroke=shades.glint, stroke_width=0.45)))

    neck_x, belly_x, tail_x = 7, 0.2, -10
    outline = symmetric_outline([(neck_x, -1.6), (belly_x, -3.6), (tail_x, 0)])
    front, side = inset_outline(outline, 0.45)[:2]
    tail = (tail_x + 1.1, 0.0)
    needle = defs.shape("needle", (
        closed_solid(outline, shades.edge, 0.95)
        + mirrored_pair(
            svg.polygon([(front[0], 0), front, side, (belly_x, -1.5)], color)
            + svg.polygon([side, tail, (belly_x, -1.5)], shades.rear))
        + svg.polygon([(front[0], -0.75), (front[0], 0.75), (belly_x, 1.5), (belly_x, -1.5)],
                      lighten(color, 0.55))
        + svg.polygon([(belly_x, -1.5), (belly_x, 1.5), tail], lighten(color, 0.12))
        + svg.path(mirrored_lines([(front[0], -0.75), (belly_x, -1.5), tail],
                                  [(belly_x, -1.5), side]), "none", stroke=shades.glint,
                   stroke_width=0.3)))
    nose = defs.shape("nose", chalk_tip(12.6, neck_x, 1.6))

    def draw(pose: Pose) -> str:
        blades = ""
        for mirror, lag in (("", 0), ("scale(1 -1)", 30)):
            sweep = 6 * pose.stride(lag) - 10 * pose.reach
            raised = 1 - 0.1 * (1 + pose.stride(lag + 70)) if pose.action == "walk" else 0.95
            blades += svg.use(blade, mirror + svg.translate(-0.4, -1) + svg.scale(1, raised)
                              + svg.rotate(sweep))
        return blades + svg.group(svg.use(nose) + svg.use(needle),
                                  svg.translate(attack_travel(pose, 0.4, 2.9)))

    return enemy_record("jet", defs, color, draw)
