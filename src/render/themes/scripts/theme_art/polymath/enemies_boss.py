"""The boss of Polymath, the largest solid of the world."""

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
from .enemies_materials import (INK, TintedFacets, attack_travel, chalk_tip, closed_solid,
                                contact_shadow, lines, tinted_shade)

# The spikes meet behind the middle of the box, which leaves room for the longest one in front.
CENTER_X = -3.4

# From the middle to the tip, with the spike drawn in.
FRONT_LENGTH, SIDE_LENGTH, REAR_LENGTH, LOW_LENGTH = 23.4, 14, 19.4, 13.7
# How far a spike surges out in the walk.
SURGE = 2.8


def boss() -> dict[str, Any]:
    """From above: a great stellated solid. Five thick spikes lie on top, the longest in front with a
    chalk tip. A second star of dark violet looks out between them, and a dark core sits in a gold
    ring in the middle. The spikes surge one after the other from the tail to the nose. The heavy
    star with one long white-tipped spike has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "boss"), palette.ENEMY_COLORS["boss"]
    brass, violet_night = palette.BRASS, "#3a1a86"
    shades = TintedFacets(color, violet_night)
    abyss = tinted_shade(color, "#1c1040", 0.04)
    middle: Point = (0, 0)

    def spike(name: str, length: float, base: Point, front_paint: str, rear_paint: str, ridge: str,
              edge: str) -> tuple[str, str]:
        """Ids of the ink and of the facets of a pyramid along +X. All ink of a star lies below all of
        its facets, so its spikes grow together into one solid. The front paint is for the side at
        y > 0, which faces the front once the spike is turned to the upper half of the body."""
        outline = [(length, 0), base, middle, (base[0], -base[1])]
        rim = inset_outline(outline, 0.45)
        facets = (svg.polygon(outline, edge)
                  + svg.polygon([rim[0], rim[1], middle], front_paint)
                  + svg.polygon([rim[0], rim[3], middle], rear_paint)
                  + svg.line(rim[0][0], 0, 0, 0, ridge, 0.45))
        return defs.shape(name + "-ink", closed_solid(outline, INK, 0.95)), defs.shape(name, facets)

    front_light = defs.linear("front-light", (8, 0), (17, 0), (
        (0, color), (1, lighten(color, 0.4))))
    rear_light = defs.linear("rear-light", (8, 0), (17, 0), (
        (0, shades.rear), (1, mix(color, shades.outer, 0.5))))
    upper_spikes = [
        (*spike(name, length, (8.6, 6.4), front_light, rear_light, shades.glint, shades.edge),
         degrees, length)
        for name, degrees, length in (("rear", 143.4, REAR_LENGTH), ("side", 70, SIDE_LENGTH))]
    night_front, night_rear = (tinted_shade(color, violet_night, luminance)
                               for luminance in (0.13, 0.08))
    low_spike = defs.shape("low", "".join(svg.use(part) for part in spike(
        "low-spike", LOW_LENGTH, (8, 5.4), night_front, night_rear, shades.rear, shades.outer)))

    neck_x = 16.2
    front_base: Point = (8.4, 6.8)
    neck_half = front_base[1] * (FRONT_LENGTH - neck_x) / (FRONT_LENGTH - front_base[0])
    front_outline = [(neck_x, neck_half), front_base, middle, (front_base[0], -front_base[1]),
                     (neck_x, -neck_half)]
    front_rim = inset_outline(front_outline, 0.45)
    crest = defs.linear("crest", (neck_x, 0), (5, 0), (
        (0, lighten(color, 0.62)), (1, lighten(color, 0.3))))
    front_ink = defs.shape("front-ink", closed_solid(front_outline, INK, 0.95))
    front_spike = defs.shape("front", (
        chalk_tip(FRONT_LENGTH, neck_x, neck_half) + svg.polygon(front_outline, shades.edge)
        + svg.line(neck_x + 0.45, -neck_half, neck_x + 0.45, neck_half, INK, 0.9)
        + mirrored_pair(
            svg.polygon([front_rim[0], front_rim[1], middle, (front_rim[0][0], 0)], color))
        + svg.polygon([(front_rim[0][0], -1.3), (front_rim[0][0], 1.3), (6, 2.8), (6, -2.8)], crest,
                      stroke=shades.glint, stroke_width=0.45)))

    ring_outline = regular_polygon(middle, 6.8, 10, 18)

    def band(radius: float, center: float) -> list[Point]:
        return [polar(radius, center - 18), polar(radius, center + 18)]

    ring = defs.shape("ring", (
        contact_shadow(ring_outline, 1.6, 0.5, violet_night)
        + svg.polygon(ring_outline, brass.mid, **ink_line(INK, 0.7))
        + svg.path("".join(svg.polygon_path([*band(6.8, center), *reversed(band(4.5, center))])
                           for center in range(0, 360, 72)), lighten(brass.light, 0.2))
        + svg.polygon(regular_polygon(middle, 6.5, 10, 18), "none", stroke=lighten(brass.light, 0.45),
                      stroke_width=0.35)
        + svg.polygon(regular_polygon(middle, 4.6, 10, 18), abyss, stroke=INK, stroke_width=0.7)))
    girdle = regular_polygon(middle, 4.1, 5)
    tones = [mix(abyss, color, share) for share in (0.62, 0.3, 0.08, 0.3, 0.62)]
    core = defs.shape("core", (
        "".join(svg.polygon([girdle[index], girdle[(index + 1) % 5], middle], tone)
                for index, tone in enumerate(tones))
        + svg.path(lines(*([middle, corner] for corner in girdle)), "none", stroke=color,
                   stroke_width=0.3)))
    flash = defs.shape("flash", svg.polygon(girdle, palette.CHALK))

    # Fills the valleys between the spikes, where their ink lines would meet as cracks.
    hub = defs.shape("hub", svg.polygon(symmetric_outline(
        [polar(11.6, -33.4), polar(9, -70), polar(11.6, -106.8), polar(9, -143.4), (-11.6, 0)]),
        shades.rear))

    def draw(pose: Pose) -> str:
        reach = pose.reach

        def surge(degrees: float) -> float:
            """How far a spike at this angle stands out, 0 to 1. The wave needs half a loop from the
            tail at 180 degrees to the nose at 0. A strike pulls all of them in."""
            if pose.action == "attack":
                return -0.9 * reach
            return (0.5 + 0.5 * math.cos(math.radians(pose.cycle(180 - degrees)))) ** 2

        def placed(shape_id: str, degrees: float, length: float, share: float = 1) -> str:
            stretch = share + SURGE * surge(degrees) / length
            swept = 7 * max(reach, 0) if degrees < 120 else 0
            return svg.use(shape_id, svg.rotate(-degrees - swept) + svg.scale(stretch))

        low = placed(low_spike, 180, LOW_LENGTH, 1.1) + defs.placed_pair(f"low-{pose.name}", (
            placed(low_spike, 35, LOW_LENGTH, 1.17) + placed(low_spike, 106, LOW_LENGTH)))
        inks, facets = (
            defs.placed_pair(f"{part_name}-{pose.name}", "".join(
                placed(spike_parts[part], *spike_parts[2:]) for spike_parts in upper_spikes))
            for part, part_name in enumerate(("inks", "facets")))
        thrust = 1.5 * surge(0) if pose.action == "walk" else attack_travel(pose, 1.4, 5)
        front_place = svg.scale(1 + thrust / FRONT_LENGTH, 1)
        back = svg.use(ring) + svg.use(core) + (svg.use(flash, opacity=0.92) if reach == 1 else "")
        hub_place = svg.scale(1 - 0.15 * max(reach, 0))
        return svg.group(low + inks + svg.use(front_ink, front_place) + svg.use(hub, hub_place)
                         + facets + svg.use(front_spike, front_place) + back, svg.translate(CENTER_X))

    return enemy_record("boss", defs, color, draw)
