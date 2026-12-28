"""Enemies of Polymath that walk on the lane: plain geometric solids that rock, stretch, grind and
breathe while they keep their course."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import lighten, mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, polar, regular_polygon, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_materials import (INK, TintedFacets, attack_travel, beveled_solid, chalk_tip,
                                closed_solid, edged_facets, glass_plate, lines, mirrored_lines,
                                tinted_shade)

CHALK = palette.CHALK


def minion() -> dict[str, Any]:
    """From above: a tetrahedron, the simplest solid. Three facets meet at a raised apex, and the
    front corner is cut from chalk. The body rolls over its base, so the apex rocks fore and aft and
    the facets grow, shrink and change their tone. The three-toned triangle with the white tip has to
    survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "minion"), palette.ENEMY_COLORS["minion"]
    shades = TintedFacets(color, "#6d1f58")
    warm_light = "#ffc4ac"

    # The front cut, then the two points of the cut rear corner.
    outline = symmetric_outline([(10.4, -0.9), (-6.3, -10.6), (-8.6, -9.2)])
    rim, girdle = inset_outline(outline, 0.45), inset_outline(outline, 1.55)
    nose_x, nose_half = 5.4, 3.3
    base = defs.shape("base", (
        closed_solid(outline, shades.edge, 0.95)
        + svg.polygon(rim, color)
        + svg.polygon([rim[1], rim[2], rim[3], rim[4], girdle[4], girdle[3], girdle[2], girdle[1]],
                      tinted_shade(color, "#4a1238", 0.12))))
    chalk_side = mix(CHALK, palette.IVORY.mid, 0.5)
    nose = defs.shape("nose", (
        svg.polygon(symmetric_outline([outline[0], (nose_x, -nose_half - 0.5)]), CHALK)
        + svg.polygon(symmetric_outline([rim[0], (nose_x, -nose_half)]), chalk_side)
        + svg.polygon([(rim[0][0], 0), (nose_x, -1), (nose_x, 1)], CHALK)
        + svg.line(nose_x, -nose_half, nose_x, nose_half, INK, 0.95)))

    def tilted_paint(level: float) -> str:
        """The paint of a facet: 1 when it lies flat, -1 when it stands steep."""
        if level > 0:
            return mix(color, warm_light, 0.62 * level)
        return mix(color, shades.rear, min(-level, 1))

    def draw(pose: Pose) -> str:
        tilt = pose.stride(60) if pose.action == "walk" else attack_travel(pose, 1.1, 1.1)
        apex: Point = (-1.4 + 2.6 * tilt, 0)
        flank_paint, rear_paint = tilted_paint(0.15 - 0.75 * tilt), tilted_paint(-0.3 + 0.75 * tilt)
        corner, inside = ((apex[0] + share * (rim[1][0] - apex[0]), share * rim[1][1])
                          for share in (girdle[1][1] / rim[1][1], 0.5))
        flank = [(nose_x, 0), (nose_x, -2.2), corner, apex]
        reflection = [(nose_x, 0), (nose_x, -0.9), inside, apex]
        rear = symmetric_outline([apex, corner, girdle[1], girdle[2]])
        cap = symmetric_outline([(apex[0] + 2, 0), (apex[0] - 1, -1.7)])
        picture = (svg.use(base) + svg.polygon(rear, rear_paint)
                   + mirrored_pair(svg.polygon(flank, flank_paint)
                                   + svg.polygon(reflection, lighten(flank_paint, 0.14)))
                   + svg.path(mirrored_lines([apex, rim[1]]) + lines([apex, (nose_x, 0)]), "none",
                              stroke=shades.glint, stroke_width=0.45)
                   + svg.polygon(cap, lighten(color, 0.8), stroke=shades.glint, stroke_width=0.4)
                   + svg.use(nose))
        # The base follows the apex by a quarter of the loop, as when a block is walked along.
        travel = 0.6 * pose.stride(150) + attack_travel(pose, 0.6, 1.9)
        return svg.group(picture, svg.translate(travel))

    return enemy_record("minion", defs, color, draw)


def runner() -> dict[str, Any]:
    """From above: one long, slim bipyramid that lies on its side, so a bright ridge runs from the
    chalk needle to the tail. Two loose chips follow on the axis like a dashed line. The body
    stretches and shortens like a spring. The long yellow needle has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "runner"), palette.ENEMY_COLORS["runner"]
    shades = TintedFacets(color, "#8f3a10")
    belly_x = 1.4

    def tier(name: str, rear: tuple[str, str], front: tuple[str, str]) -> str:
        """The paint of all facets at one height, from the tail to the neck, with a hard step at the
        belly, where the two pyramids meet."""
        step = (belly_x + 7) / 16
        return defs.linear(name, (-7, 0), (9, 0), (
            (0, rear[0]), (step, rear[1]), (step, front[0]), (1, front[1])))

    # Outer and inner share of the half width, then the paint in between.
    tiers = ((1, 0.68, tier("low", (shades.rear, shades.rear), (shades.outer, shades.outer))),
             (0.68, 0.27, tier("middle", (mix(color, shades.outer, 0.9),
                                          mix(color, shades.outer, 0.4)),
                               (lighten(color, 0.24), color))),
             (0.27, 0, tier("ridge", (color, lighten(color, 0.42)),
                            (lighten(color, 0.86), lighten(color, 0.55)))))

    def chip(name: str, half_length: float, half_width: float) -> str:
        outline = symmetric_outline([(half_length, 0), (0.2, -half_width), (-half_length, 0)])
        return defs.shape(name, edged_facets(outline, (0.2, 0), (
            shades.top, shades.outer, shades.outer, shades.top), shades, 0.8, 0.4))

    near_chip, far_chip = chip("near-chip", 1.4, 2.5), chip("far-chip", 0.9, 1.6)

    def draw(pose: Pose) -> str:
        # The nose darts ahead and the tail follows. Frame 0, which every still picture shows, is a
        # long one.
        strike = attack_travel(pose, 1, 1.5)
        nose_x = 11.9 + 1.1 * (pose.stride(-95) + strike)
        tail_x = -5.8 - 0.8 * (pose.stride(-35) + strike)
        half_width = 5.2 - 0.29 * (nose_x - tail_x - 17.7)

        def across(point_x: float, share: float = 1) -> Point:
            """A point at y < 0 on the ring around the axis, at a share of its half width."""
            end_x = nose_x if point_x > belly_x else tail_x
            return point_x, -share * half_width * (end_x - point_x) / (end_x - belly_x)

        neck_x = nose_x - 5.4
        outline = symmetric_outline([across(neck_x), across(belly_x), (tail_x, 0)])
        rim = inset_outline(outline, 0.45)
        cut_x, tail = rim[0][0], (tail_x + 0.9, 0.0)
        facets = ""
        for low, high, paint in tiers:
            neck, belly = rim[:2] if low == 1 else (across(cut_x, low), across(belly_x, low))
            facets += svg.polygon([neck, belly, tail, across(belly_x, high), across(cut_x, high)],
                                  paint)
        body = closed_solid(outline, shades.edge, 0.95) + mirrored_pair(facets)
        nose = chalk_tip(nose_x, neck_x, -across(neck_x)[1])
        chips = (svg.use(far_chip, svg.translate(-11.95 + 0.2 * pose.stride(40)))
                 + svg.use(near_chip, svg.translate(-8.5 + 0.5 * (tail_x + 5.8))))
        return chips + nose + body

    return enemy_record("runner", defs, color, draw)


def tank() -> dict[str, Any]:
    """From above: a long steel block, cut like an emerald. Three heavy slabs overlap along each flank
    like roof tiles. They creep backward together and jump forward one after the other, so the block
    grinds along. A blunt ram as wide as the slabs closes the front with a chalk edge. The light block
    between dark, stepped flanks behind the white edge has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "tank"), palette.ENEMY_COLORS["tank"]
    shades = TintedFacets(color, "#14386e")
    gap = "#1b2533"
    slab_face, slab_lip, slab_low = (tinted_shade(color, "#14386e", luminance)
                                     for luminance in (0.2, 0.32, 0.12))

    # A slab at y < 0. Its rear lip stands out, and lies on the front of the slab behind it.
    slab_outline: list[Point] = [(4.6, -5), (4.6, -11.1), (-4.4, -12.4), (-4.4, -5)]
    rim = inset_outline(slab_outline, 0.45)
    slab = defs.mirrored_shape("slab", (
        closed_solid(slab_outline, lighten(slab_lip, 0.35), 0.75)
        + svg.polygon([(4.15, -5), rim[1], rim[2], (-3.95, -5)], slab_face)
        + svg.polygon([(4.15, -5), rim[1], (1.2, -11.12), (1.2, -5)], slab_low)
        + svg.polygon([(-2.4, -5), (-2.4, -11.7), rim[2], (-3.95, -5)], slab_lip)))
    overlap = defs.mirrored_shape("overlap", svg.rect(-6.4, -11, 2, 6, gap, opacity=0.6))

    hull_outline = symmetric_outline([(9, -7.2), (-13.8, -7.2)])
    hull_rim = inset_outline(hull_outline, 0.45)
    table = symmetric_outline([(4.6, -3.7), (-9.8, -3.7)])
    # Polished steel mirrors the light with a sharp border.
    sheen = [(4.4, -3.5), (-3.4, -3.5), (-0.6, 0), (-3.4, 3.5), (4.4, 3.5)]
    hull = defs.shape("hull", (
        beveled_solid(hull_outline, table, (color, shades.rear, color, lighten(color, 0.72)),
                      lighten(color, 0.36), shades, 0.85, ridge=shades.glint)
        + svg.path(mirrored_lines([hull_rim[0], table[0]], [hull_rim[1], table[1]]), "none",
                   stroke=shades.edge, stroke_width=0.35)
        + svg.polygon(sheen, lighten(color, 0.54))))

    ram_outline = symmetric_outline([(15.2, -8.4), (12.4, -12.7), (7.4, -12.7)])
    ram = defs.shape("ram", (
        svg.rect(1, -5.4, 9, 10.8, shades.rear, **ink_line(INK, 0.6))
        + closed_solid(ram_outline, CHALK, 0.95)
        + svg.polygon(symmetric_outline([(13.4, -7.9), (10.9, -11.7), (7.4, -11.7)]),
                      mix(CHALK, palette.IVORY.mid, 0.8))
        + svg.polygon(symmetric_outline([(12.4, -7.6), (10.1, -11.1), (7.4, -11.1)]),
                      mix(color, shades.outer, 0.6), stroke=INK, stroke_width=0.7)))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        slabs, rear_x = "", 0.0
        for index, center_x in enumerate((-9.6, -2.8, 4)):
            creep = (pose.index + 3 * index + 2) % 8 if pose.action == "walk" else 3.5
            offset = center_x + 1.6 - 3.3 * creep / 7 - 1.3 * max(reach, 0)
            place = svg.translate(offset)
            slabs += (svg.use(overlap, place) if index else "") + svg.use(slab, place)
            rear_x = min(rear_x, offset - 4)
        surge = 0.45 * pose.stride(20)
        hull_x = surge + attack_travel(pose, 0.6, 1.4)
        ram_x = surge + attack_travel(pose, 0.8, 3.2)
        front_x = min(hull_x + 10.6, ram_x + 12)
        shadow = svg.polygon(symmetric_outline(
            [(front_x, -7), (front_x - 1.1, -8.7), (rear_x, -8.7)]), gap, opacity=0.5)
        return (slabs + svg.use(ram, svg.translate(ram_x)) + shadow
                + svg.use(hull, svg.translate(hull_x)))

    return enemy_record("tank", defs, color, draw)


def shielded() -> dict[str, Any]:
    """From above: a pale six-sided stone that turns in the dark hollow of a hexagon of six thick
    glass panes. The panes breathe outward and back together, and the front one carries a chalk nose.
    The ring around the bright stone has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "shielded"), palette.ENEMY_COLORS["shielded"]
    shades = TintedFacets(color, "#1a3fb0")
    deep_glass, highlight = tinted_shade(color, "#1a3fb0", 0.2), lighten(color, 0.72)

    # The pane in front of the core, its long sides across the X axis, its ends cut at 30 degrees.
    outer_x, inner_x = 10.1, 6.2
    outline = symmetric_outline([(edge_x, 0.7 - edge_x * math.tan(math.radians(30)))
                                 for edge_x in (outer_x, inner_x)])
    clear = inset_outline(outline, 1)
    glass = defs.linear("glass", (outer_x, 0), (inner_x, 0), ((0, color), (0.5, deep_glass)))
    pane = defs.shape("pane", (
        glass_plate(outline, shades, color, svg.polygon(clear, glass)
                    + svg.polygon([(8.9, -3.1), (8.9, 3.1), (8.35, 2.8), (8.35, -2.8)], highlight))))
    nose = defs.shape("nose", chalk_tip(14.1, outer_x - 0.4, 3.3))
    hollow = defs.shape("hollow", svg.polygon(
        [polar(8.4, 30 + 60 * index) for index in range(6)], "#0f2038"))

    stone = regular_polygon((0, 0), 5.2, 6, 30)
    girdle, table = inset_outline(stone, 0.45), regular_polygon((0, 0), 2.9, 6, 30)
    core = defs.shape("core", (
        closed_solid(stone, lighten(color, 0.86), 0.75)
        + "".join(svg.polygon([girdle[index - 1], girdle[index], table[index], table[index - 1]],
                              lighten(color, 0.68 if index % 2 else 0.42)) for index in range(6))
        + svg.polygon(table, lighten(color, 0.86), stroke=lighten(color, 0.96), stroke_width=0.35)))

    def draw(pose: Pose) -> str:
        breath = 0.5 + 0.7 * pose.stride(45) if pose.action == "walk" else 0.4
        # In the strike the three front panes thrust forward together, and the others draw in.
        thrust = breath + attack_travel(pose, 0.9, 1.9)
        panes = ""
        for degrees in (180, 120, -120, 60, -60):
            distance = thrust if abs(degrees) < 90 else breath - 0.8 * max(pose.reach, 0)
            panes += svg.use(pane, svg.rotate(degrees) + svg.translate(distance))
        front = svg.group(svg.use(nose) + svg.use(pane), svg.translate(thrust))
        # A third of a turn brings facets of the same tone back to the same place.
        core_place = svg.translate(attack_travel(pose, 1.2, 1)) + svg.rotate(pose.cycle() / 3)
        return svg.group(svg.use(hollow) + panes + front + svg.use(core, core_place),
                         svg.translate(-1.9))

    return enemy_record("shielded", defs, color, draw)
