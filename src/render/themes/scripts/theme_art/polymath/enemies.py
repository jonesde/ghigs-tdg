"""Enemies of Polymath: solids whose facets are shaded by height, the same on both sides of X."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import lighten, mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .palette import FacetColors

INK = palette.INK
# The small warm accent on the gray tank.
SIGHT_AMBER = palette.ENEMY_COLORS["broodwing"]


def closed_solid(points: Sequence[Point], paint: str, ink_width: float = 1.0) -> str:
    """The lowest layer of a part: its fill with the ink line outside."""
    return svg.polygon(points, paint, **ink_line(INK, ink_width))


def edge_line(points: Sequence[Point], shades: FacetColors, width: float = 0.5) -> str:
    """The light line directly inside the ink, which shows the outline on a dark lane. Draw it
    after the facets."""
    return svg.polygon(inset_outline(points, width / 2), "none", stroke=shades.edge,
                       stroke_width=width)


def contact_shadow(points: Sequence[Point], growth: float, opacity: float = 0.35) -> str:
    """Darkens what lies directly beneath a raised part, equally on all sides. It must not reach
    past the body, because the renderer casts the shadow on the ground."""
    return svg.polygon(points, INK, stroke=INK, stroke_width=growth * 2, opacity=opacity)


def faceted_solid(outline: Sequence[Point], facets: str, shades: FacetColors,
                  ink_width: float = 1.0) -> str:
    """A part with its ink line outside, its light line inside, and the markup of its facets."""
    return closed_solid(outline, shades.edge, ink_width) + facets + edge_line(outline, shades)


def tank() -> dict[str, Any]:
    """A steel octahedron carried like the shell of a tortoise: three pairs of scales that paddle
    along the flanks, and a chalk-edged ram for a head."""
    defs, color = UnitDefs("polymath", "tank"), palette.ENEMY_COLORS["tank"]
    shades, night = FacetColors(color), "#2c3052"

    tail = symmetric_outline([(-15.6, 0), (-9, -4.6)])
    hull = closed_solid(symmetric_outline([(8, -8), (-4, -9), (-11, -5.6)]), mix(night, INK, 0.45),
                        0.9)
    hull += faceted_solid(tail, svg.polygon(tail, mix(color, night, 0.4)), shades, 0.9)

    scale_plate = defs.shape("scale", (
        closed_solid([(5.4, 0), (5, -7.2), (-4, -9.6), (-3.8, 0)], mix(color, night, 0.52), 0.8)
        + svg.polygon([(5.4, 0), (5, -7.2), (2.6, -7.8), (1.8, 0)], shades.main)
        + svg.polygon([(1.8, 0), (2.6, -7.8), (-4, -9.6), (-2, -0.8)], mix(color, night, 0.2))
        + svg.polyline([(4.7, -6.95), (-3.5, -9.1)], shades.edge, 0.6)))

    gem_front, gem_flanks, gem_rear = (6.4, 0), ((-3.4, -8.8), (-3.4, 8.8)), (-13.6, 0)
    gem_outline = symmetric_outline([gem_front, gem_flanks[0], gem_rear])
    table = symmetric_outline([(0.6, 0), (-3.4, -3.8), (-7.6, 0)])
    front_paint = defs.linear("gem-front", (0, 0), (6, 0), (
        (0, lighten(color, 0.52)), (1, lighten(color, 0.22))))
    rear_paint = defs.linear("gem-rear", (-4.6, 0), (-13.6, 0), (
        (0, mix(color, night, 0.2)), (1, mix(color, night, 0.5))))
    gem = defs.shape("gem", (
        contact_shadow(gem_outline, 1.5, 0.3)
        + faceted_solid(gem_outline, (
            svg.polygon([gem_front, *gem_flanks], front_paint)
            + svg.polygon([gem_rear, *gem_flanks], rear_paint)
            + svg.path("M.4 0H6M-7.6 0H-13.2", "none", stroke=mix(color, night, 0.45),
                       stroke_width=0.4)), shades, 0.85)
        + svg.polygon(table, lighten(color, 0.8), stroke=lighten(color, 0.62), stroke_width=0.5)))

    ram_outline = symmetric_outline([(14.6, -1.8), (9, -9), (2, -8.6)])
    edge_side = [(14.6, 0), (14.6, -1.8), (9, -9), (7.9, -8.9), (11.6, -1.4), (11.6, 0)]
    slope = [(11.6, 0), (11.6, -1.4), (7.9, -8.9), (2, 0)]
    sight = symmetric_outline([(11, 0), (8.7, -2.6), (7.5, 0)])
    ram = defs.shape("ram", (
        closed_solid(ram_outline, shades.main, 0.95)
        + mirrored_pair(svg.polygon(edge_side, palette.CHALK) + svg.polygon(slope, shades.top))
        + svg.polyline([(7.9, -8.9), (11.6, -1.4), (11.6, 1.4), (7.9, 8.9)], INK, 0.7)
        + svg.polygon(sight, SIGHT_AMBER, stroke=INK, stroke_width=0.8)
        + svg.line(8.8, 0, 9.8, 0, palette.CHALK, 0.6)))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        # The head draws back under the shell before it strikes.
        ram_place = svg.translate(1.3 * reach if reach > 0 else 8 * reach) if reach else None
        scales, pairs = "", ((-7.6, -25, 0.84), (-2.2, -10, 0.98), (3.7, 3, 1))
        for mirror, side_lag in (("", 0), ("scale(1 -1)", 135)):
            for index, (center_x, sweep, size) in enumerate(pairs):
                stride = pose.stride(side_lag - 80 * index) - 0.9 * reach
                scales += svg.use(scale_plate, mirror + svg.translate(center_x + 1.2 * stride, -4.4)
                                  + svg.rotate(sweep + 4 * stride) + svg.scale(size))
        return hull + scales + svg.use(ram, ram_place) + svg.use(gem)

    return enemy_record("tank", defs, color, draw)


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
    eyes = mirrored_pair(svg.polygon([(5.3, 0.5), (3.7, 0.75), (3.9, 1.75)], deep_blue))
    body_ink = defs.shape("body-ink", closed_solid(body_outline, INK, 0.7))
    body = defs.shape("body", (
        svg.polygon(body_outline, mix(color, deep_blue, 0.24), stroke=fold_line, stroke_width=0.35)
        + svg.polygon([(7.6, 0), *crown], lighten(color, 0.85)) + eyes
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


ENEMIES = {
    "tank": tank,
    "flyer": flyer,
}


def build() -> dict[str, Any] | None:
    return {"enemies": {enemy_id: draw() for enemy_id, draw in ENEMIES.items()}}
