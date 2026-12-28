"""The two enemies that heal others. Both carry the same badge on their highest block: a chalk cross
that lies in a dark well."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .. import svg
from ..color import mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, regular_polygon, symmetric_outline
from ..shading import UnitDefs, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_materials import (INK, TintedFacets, attack_travel, beveled_solid, chalk_tip,
                                closed_solid, contact_shadow)

CHALK = palette.CHALK
CHALK_SIDE = mix(CHALK, palette.IVORY.mid, 0.6)
WELL_WALL = "#0a0e12"


def cross_points(reach: float, half_width: float) -> list[Point]:
    corners = [(reach, -half_width), (reach, half_width), (half_width, half_width)]
    quarter_turns = ((1, 0), (0, 1), (-1, 0), (0, -1))
    return [(point_x * turn_x - point_y * turn_y, point_x * turn_y + point_y * turn_x)
            for turn_x, turn_y in quarter_turns for point_x, point_y in corners]


def healing_badge(reach: float, half_width: float) -> str:
    """A thick chalk cross, for the floor of a dark well."""
    cross = cross_points(reach, half_width)
    return (contact_shadow(cross, 0.6, 0.65, "#05070a") + svg.polygon(cross, CHALK_SIDE)
            + svg.polygon(inset_outline(cross, 0.38), CHALK))


def healer() -> dict[str, Any]:
    """From above: a bright green cube, unfolded into a cross that crawls. Four thick blocks are hinged
    to a middle block, which carries the badge. The front one is the longest and ends in a chalk point,
    the rear one is a stub. They fold up and flatten in turn. At the strike the front one is thrust
    out and the side ones are swept back. The green cross with the dark badge has to survive at 24
    pixels."""
    defs, color = UnitDefs("polymath", "healer"), palette.ENEMY_COLORS["healer"]
    shades = TintedFacets(color, "#067a4a")
    lit, end = "#d2ffc0", "#16906a"
    block_half, slab_half, slab_length = 5.2, 4.4, 6.0

    def slab(fold_degrees: int, struck: bool = False) -> str:
        """One face of the cube along +X, from under the middle block. Folded up it is shorter from
        above, wider at its far edge and lighter, because that edge is nearer to the camera."""
        height, flatness = (part(math.radians(fold_degrees)) for part in (math.sin, math.cos))
        reach = block_half + slab_length * flatness
        far_half = slab_half * (1 + 0.12 * height)
        outline = [(reach, -far_half), (reach, far_half), (6.2, slab_half), (2.5, 2),
                   (2.5, -2), (6.2, -slab_half)]
        table_x = reach - 0.5 - 1.4 * flatness
        table = [(table_x, 1.5 - far_half), (table_x, far_half - 1.5), (6.2, slab_half - 1.5),
                 (2.5, 1), (2.5, -1), (6.2, 1.5 - slab_half)]
        side = shades.outer
        bevels = (CHALK if struck else end, side, side, side, side, side)
        return defs.shape(f"slab{'-struck' if struck else fold_degrees}", beveled_solid(
            outline, table, bevels, mix(color, lit, 1 if struck else height), shades,
            ridge=shades.glint))

    hinge = defs.shape("hinge", svg.rect(5, -slab_half, 1.5, 2 * slab_half, shades.seam,
                                         opacity=0.4))

    corner = block_half - 1.5
    block_outline = [(block_half, -corner), (block_half, corner), (corner, block_half),
                     (-corner, block_half), (-block_half, corner), (-block_half, -corner),
                     (-corner, -block_half), (corner, -block_half)]
    block_table = [(point_x * 0.84, point_y * 0.84) for point_x, point_y in block_outline]
    block = defs.shape("block", (
        beveled_solid(block_outline, block_table, (lit, shades.top) * 4, color, shades, 0.8)
        + svg.circle(0, 0, 4.65, WELL_WALL) + svg.circle(0, 0, 4, palette.SLATE.mid)
        + healing_badge(3.95, 1.5)))
    nose = defs.shape("nose", chalk_tip(4.4, -1, 4.4))

    def draw(pose: Pose) -> str:
        def fold(lag: float) -> int:
            return 15 * round(3 * pose.lift(lag))

        def arm(turn: str, fold_degrees: int, ahead: float, struck: bool = False) -> str:
            return (svg.use(slab(fold_degrees, struck), turn + svg.translate(ahead))
                    + svg.use(hinge, turn))

        center_x, thrust, front_fold, side_fold, rear_fold, sweep = {
            0: (-4.6, -1.4, 45, 0, 30, -14), 1: (-3.3, 0, 0, 0, 0, 26), 2: (-3.7, 0, 0, 0, 15, 10),
        }[pose.index] if pose.action == "attack" else (
            -3.9, 0.4 * pose.stride(-20), fold(200), fold(0), fold(180), 7 * pose.stride(0))
        front_reach = block_half + slab_length * math.cos(math.radians(front_fold)) + thrust
        return svg.group(
            svg.use(nose, svg.translate(front_reach + 0.2))
            + arm("", front_fold, thrust + 0.2, pose.reach == 1)
            + arm("scale(-1 1)", rear_fold, -3.2)
            + mirrored_pair(arm(svg.rotate(90 + sweep), side_fold, 0)) + svg.use(block),
            svg.translate(center_x))

    return enemy_record("healer", defs, color, draw)


def mender() -> dict[str, Any]:
    """From above: a heavy octagon that heaves itself forward. Seven deep teal plates lie around a pale
    green crown. A wave runs through them from the rear to the front, where a chalk wedge stands out.
    The dark ring, the large badge and the wedge have to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "mender"), palette.ENEMY_COLORS["mender"]
    shades = TintedFacets(color, "#0a4670")
    plate_shades = TintedFacets("#176f86", "#0a2c66")
    lit = "#e4fff2"
    half_side, rest_x = math.tan(math.radians(22.5)), -1.8

    def share(outer: float, inner: float, narrowing: float) -> list[Point]:
        """A share of the octagon along +X, narrower by `narrowing` on each side."""
        outer_half, inner_half = outer * half_side - narrowing, inner * half_side - narrowing
        return [(outer, -outer_half), (outer, outer_half), (inner, inner_half), (inner, -inner_half)]

    plate = defs.shape("plate", beveled_solid(
        share(11.3, 5, 0.8), share(9.7, 5, 1.8),
        (plate_shades.rear, plate_shades.outer, plate_shades.outer, plate_shades.outer),
        plate_shades.top, plate_shades, ridge=plate_shades.glint))

    nose_outline = symmetric_outline([(16.4, -0.7), (10.4, -6.3), (5, -4.4)])
    nose = defs.shape("nose", (
        closed_solid(nose_outline, CHALK_SIDE, 0.95)
        + svg.polygon(symmetric_outline([(15.9, -0.3), (9.6, -2.7), (5, -2.7)]), CHALK)))

    crown_outline = regular_polygon((0, 0), 10.2, 8, -22.5)
    crown_top = regular_polygon((0, 0), 7.8, 8, -22.5)
    well = regular_polygon((0, 0), 6.3, 8, -22.5)
    crown = defs.shape("crown", (
        contact_shadow(crown_outline, 1.6, 0.35)
        + beveled_solid(crown_outline, crown_top, (color, shades.outer) * 4, shades.top, shades,
                      ridge=shades.glint)
        + svg.polygon(well, WELL_WALL) + svg.polygon(inset_outline(well, 0.8), palette.SLATE.mid)
        + healing_badge(5.05, 1.9)))
    hull = defs.shape("hull", svg.polygon(regular_polygon((0, 0), 11.6, 8, -22.5), INK))

    def draw(pose: Pose) -> str:
        def place(degrees: float) -> str:
            wave = 0.5 + 0.5 * pose.stride(200 + 1.1 * (180 - degrees))
            outward = 2.6 * wave if pose.action == "walk" else (2.6, 0, 0.9)[pose.index]
            return svg.rotate(degrees) + svg.translate(outward)

        rim = svg.use(plate, place(180)) + mirrored_pair(
            "".join(svg.use(plate, place(45 * index)) for index in (3, 2, 1)))
        nose_x = 0.6 * pose.stride(200) - 0.4 + attack_travel(pose, 1.1, 3.4)
        picture = svg.use(hull) + rim + svg.use(nose, svg.translate(nose_x)) + svg.use(crown)
        if pose.reach == 1:
            picture += svg.polygon(regular_polygon((0, 0), 6.9, 8, -22.5), "none", stroke=lit,
                                   stroke_width=1.1)
        return svg.group(picture, svg.translate(rest_x + attack_travel(pose, 0.6, 0)))

    return enemy_record("mender", defs, color, draw)


MENDERS: dict[str, Callable[[], dict[str, Any]]] = {"healer": healer, "mender": mender}
