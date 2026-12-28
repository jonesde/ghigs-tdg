"""Welded junk on dark steel pads with a worn bone edge."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, darken, mix
from ..frames import tower_record
from ..outline import inset_outline, polar, star_points, symmetric_outline
from ..shading import UnitDefs, edged_ellipse, edged_outline, ink_line, lit_edges, mirrored_pair
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK
STEEL = palette.STEEL
RUBBER = Ramp(mix(STEEL.shadow, INK, 0.7), palette.MOUNT_PLATE, mix(STEEL.shadow, STEEL.mid, 0.6))
MOUNT_CENTER: Point = (18, 18)
Puff = tuple[float, float, float]


def arc_path(center: Point, radius_x: float, radius_y: float, start_degrees: float,
             end_degrees: float) -> str:
    """Part of an ellipse, clockwise on screen from the first angle to the second."""
    (start_x, start_y), (end_x, end_y) = polar(1, start_degrees), polar(1, end_degrees)
    start = (center[0] + radius_x * start_x, center[1] + radius_y * start_y)
    end = (center[0] + radius_x * end_x, center[1] + radius_y * end_y)
    large = 1 if end_degrees - start_degrees > 180 else 0
    return f"M{svg.numbers(start)}A{svg.numbers((radius_x, radius_y))} 0 {large} 1 {svg.numbers(end)}"


def pad_plate(defs: UnitDefs, north_west: Point, south_east: Point) -> str:
    return defs.linear("pad", north_west, south_east, (
        (0, RUBBER.light), (0.45, palette.MOUNT_PLATE), (1, darken(palette.MOUNT_PLATE, 0.3))))


def steel_pad(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """The plate every mount of this world shows: dark steel with a worn bone edge, lit from the
    north-west. Cut or round the corners, because terrain corners at the path are cut as well."""
    columns, rows = [corner[0] for corner in corners], [corner[1] for corner in corners]
    plate = pad_plate(defs, (min(columns), min(rows)), (max(columns), max(rows)))
    inner = inset_outline(corners, palette.MOUNT_EDGE_WIDTH)
    return (edged_outline(corners, plate, INK, palette.MOUNT_EDGE, 0.7, palette.MOUNT_EDGE_WIDTH)
            + lit_edges(inner, STEEL.mid, RUBBER.shadow, 0.5))


def round_pad(defs: UnitDefs, center: Point, radius: float) -> str:
    """The same plate as a disc. The flakes are spots where the bone paint is gone."""
    inner, ring = radius - palette.MOUNT_EDGE_WIDTH, radius - palette.MOUNT_EDGE_WIDTH / 2
    plate = pad_plate(defs, polar(radius, 225, center), polar(radius, 45, center))
    flakes = "".join(arc_path(center, ring, ring, start, start + length)
                     for start, length in ((14, 8), (72, 4), (131, 12), (204, 5), (266, 9)))
    shaded, lit = (arc_path(center, inner, inner, start, start + 170) for start in (140, 320))
    return (edged_ellipse(center, radius, radius, plate, INK, palette.MOUNT_EDGE, 0.7,
                          palette.MOUNT_EDGE_WIDTH)
            + svg.path(flakes, "none", stroke=palette.BONE.shadow, stroke_width=0.7)
            + svg.path(shaded, "none", stroke=INK, stroke_width=0.5)
            + svg.path(lit, "none", stroke=STEEL.mid, stroke_width=0.5))


def tractor_tire(defs: UnitDefs) -> str:
    """A tire lying flat, so its sidewall is on top and the lugs of the tread stick out around it.
    Each lug is one block in the tone its direction gets from the light in the north-west."""
    dust = mix(STEEL.mid, palette.CANVAS.shadow, 0.5)
    tones = (mix(dust, INK, 0.5), mix(dust, INK, 0.25), dust, mix(dust, palette.CANVAS.light, 0.3))
    lugs: dict[str, str] = dict.fromkeys(tones, "")
    count = 18
    for index in range(count):
        middle = 360 * index / count
        facing_light = (1 + math.cos(math.radians(middle - 225))) / 2
        tone = tones[min(int(facing_light * len(tones)), len(tones) - 1)]
        lugs[tone] += svg.polygon_path([
            polar(radius, middle + offset, MOUNT_CENTER)
            for radius, offset in ((14, -9), (16, -7), (17.4, -4.5), (17.4, 5.5), (16, 4), (14, 3))])
    tread = "".join(svg.path(path_data, tone) for tone, path_data in lugs.items())
    wall = defs.radial("wall", MOUNT_CENTER, 15, (
        (0.88, RUBBER.shadow), (0.94, mix(RUBBER.light, STEEL.mid, 0.5)), (1, RUBBER.shadow)))
    light = defs.linear("light", (7, 7), (29, 29), (
        (0, STEEL.light, 0.4), (0.4, STEEL.light, 0), (0.6, INK, 0), (1, INK, 0.6)))
    return (svg.circle(*MOUNT_CENTER, 16, INK) + svg.group(tread, None, stroke=INK, stroke_width=1.1)
            + svg.circle(*MOUNT_CENTER, 15, wall, stroke=INK, stroke_width=0.6)
            + svg.circle(*MOUNT_CENTER, 15, light))


def rivets(centers: Sequence[Point], radius: float, paint: Ramp) -> str:
    """Round heads for parts that rotate: a dark foot and a light top."""
    feet = "".join(svg.circle(*center, radius, None) for center in centers)
    tops = "".join(svg.circle(*center, radius * 0.5, None) for center in centers)
    return svg.group(feet, None, fill=paint.shadow) + svg.group(tops, None, fill=paint.light)


def gear_path(outer_radius: float, root_radius: float, tooth_count: int) -> str:
    """A cogwheel around the origin, with one tooth on the X axis."""
    pitch = 360 / tooth_count
    return svg.polygon_path([polar(radius, pitch * (index + share)) for index in range(tooth_count)
                             for radius, share in ((root_radius, -0.32), (outer_radius, -0.2),
                                                   (outer_radius, 0.2), (root_radius, 0.32))])


def smoke_cloud(puffs: Sequence[Puff], opacity: float) -> str:
    """Puffs (center x, center y, radius) that merge into one cloud. Those off the axis get a twin
    on the other side."""
    placed = [(center_x, side * center_y, radius) for center_x, center_y, radius in puffs
              for side in ((-1, 1) if center_y else (1,))]
    markup = ""
    for growth, shift, fill in ((0.35, 0, palette.SCRAP_WOOD.mid), (0, 0, palette.CONCRETE.mid),
                                (-0.9, 0.3, palette.CONCRETE.light)):
        circles = "".join(svg.circle(center_x + shift, center_y, radius + growth, None)
                          for center_x, center_y, radius in placed)
        markup += svg.group(circles, None, fill=fill)
    return svg.group(markup, None, opacity=opacity)


def junk_cannon() -> dict[str, Any]:
    """From above: a fat ochre oil drum that points forward and a little up. Its wide black mouth
    with one big bright gear stuck in it has to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "cannon")
    color = palette.TOWER_COLORS["cannon"]
    ochre = Ramp(mix(darken(color, 0.5), STEEL.shadow, 0.3), color, mix(color, palette.BONE.light, 0.6))
    tomato = Ramp(palette.RUST.shadow, mix(palette.RUST.mid, palette.ENEMY_COLORS["jet"], 0.55),
                  palette.RUST.light)
    bolts = "".join(svg.circle(*polar(10.6, degrees, MOUNT_CENTER), 0.9, None)
                    for degrees in range(0, 360, 45))
    mount = (tractor_tire(defs) + round_pad(defs, MOUNT_CENTER, 13.3)
             + svg.group(bolts, None, fill=STEEL.mid, stroke=INK, stroke_width=0.5))

    shade, glint = ochre.shadow, palette.BONE.light
    roundness = defs.linear("round", (0, -9.1), (0, 9.1), (
        (0, shade, 0.6), (0.1, shade, 0.95), (0.3, shade, 0), (0.43, glint, 0), (0.47, glint, 0.7),
        (0.53, glint, 0.7), (0.57, glint, 0), (0.7, shade, 0), (0.9, shade, 0.95), (1, shade, 0.6)))
    hull = f"{defs.prefix}hull"
    # The outline lies inside its clip path, because `use` cannot fetch a shared group into one.
    area = defs.clip("hull-area", svg.path("M-7-8.6 9.8-9.1V9.1L-7 8.6A3.6 8.6 0 0 1-7-8.6Z", None,
                                           id=hull))

    def hoop(center_x: float, paint: str, width: float) -> str:
        """A pressed ridge of the drum. It bends to the rear, which shows how the drum is tilted."""
        return svg.path(arc_path((center_x, 0), 4, 9.1, 90, 270), "none", stroke=paint,
                        stroke_width=width)

    groove = mix(color, ochre.shadow, 0.6)
    hoops = "".join(hoop(center_x + 0.85, groove, 0.8) + hoop(center_x - 0.75, groove, 0.4)
                    + hoop(center_x, ochre.light, 0.85) for center_x in (-2.4, 2.6))
    rust = mirrored_pair(svg.path(
        "M-10.4 3Q-8.6 2.6-8.4 4.2-6.8 4.6-7.4 6.2-6 7.2-7 8.6H-9.6Z"
        "M2.2 5.6Q3.4 5 3.8 6 5.4 6.4 4 7.4 2.6 8 1.8 7Z", palette.RUST.mid))
    drum = defs.shape("drum", (
        svg.use(hull, None, fill=INK, stroke=INK, stroke_width=3.4, opacity=0.35)
        + svg.use(hull, None, fill=INK, stroke=INK, stroke_width=1.8)
        + svg.group(svg.use(hull, None, fill=color) + svg.use(hull, None, fill=roundness) + rust + hoops
                    + svg.use(hull, None, fill="none", stroke=ochre.light, stroke_width=0.9), None,
                    clip_path=area)
        + svg.ellipse(9.9, 0, 5.1, 9.1, ochre.light, **ink_line(INK, 0.85))
        + svg.ellipse(10, 0, 4.2, 8.1, defs.linear("bore", (5.8, 0), (14.2, 0), (
            (0, "#000"), (0.65, INK), (1, palette.RUST.shadow))), stroke=ochre.shadow, stroke_width=0.6)))
    # The front of the rim once more, over the gear. Its ink lies only on the inner side.
    front_rim = (svg.path(arc_path((9.95, 0), 4.2, 8.1, -46, 46), "none", stroke=INK, stroke_width=0.9)
                 + svg.path(arc_path((9.95, 0), 4.65, 8.6, -48, 48), "none", stroke=ochre.light,
                            stroke_width=0.95))

    metal = defs.radial("metal", (0, 0), 5.2, (
        (0, STEEL.light), (0.45, STEEL.light), (0.6, palette.STEEL_HIGHLIGHT), (1, "#fff")))
    cog_outline = gear_path(5.2, 3.8, 8)
    cog = defs.shape("cog", svg.path(cog_outline, metal, stroke=INK, stroke_width=0.7)
                     + svg.circle(0, 0, 2.7, "none", stroke=STEEL.mid, stroke_width=0.45)
                     + svg.circle(0, 0, 1.4, INK, stroke=STEEL.mid, stroke_width=0.5))
    can = defs.shape("can", (
        svg.rect(-3.4, -2.2, 6, 4.4, defs.height_barrel("label", tomato, 2.2), 0.5, stroke=INK,
                 stroke_width=0.7)
        + svg.ellipse(2.6, 0, 1.2, 2.2, palette.STEEL_HIGHLIGHT, stroke=INK, stroke_width=0.6)
        + svg.ellipse(2.6, 0, 0.6, 1.4, STEEL.mid)))

    cheeks = symmetric_outline([(3.6, 0), (3.6, -10), (2, -11.4), (-5, -11.4), (-6.6, -10), (-6.6, 0)])
    steering_wheel = "M-14.6 0H-8M-7.4 0A3.6 3.6 0 1 1-14.6 0 3.6 3.6 0 1 1-7.4 0Z"
    cradle = svg.use(defs.shape("cradle", (
        svg.path(steering_wheel, "none", stroke=INK, stroke_width=2.5)
        + svg.path(steering_wheel, "none", stroke=STEEL.light, stroke_width=0.9)
        + edged_outline(cheeks, palette.RUST.mid, INK, palette.RUST.light, 0.9, 0.55)
        + rivets([(-4.4, -10.1), (1.4, -10.1), (-4.4, 10.1), (1.4, 10.1)], 0.7, palette.RUST))))

    def cans(center_x: float, center_y: float, turn: float, size: float) -> str:
        return "".join(svg.use(can, svg.translate(center_x, side * center_y) + svg.rotate(side * turn)
                               + svg.scale(size)) for side in (-1, 1))

    def turret(state: str) -> str:
        if state == "rest":
            # The gear leans in the mouth, so it is as foreshortened as the mouth itself.
            lean = svg.translate(10.7) + svg.scale(0.72, 1)
            side_of_gear = svg.path(cog_outline, STEEL.shadow, stroke=INK, stroke_width=1.2,
                                    transform=svg.translate(9.7) + svg.scale(0.72, 1))
            return (cradle + svg.use(drum) + side_of_gear + svg.use(cog, lean) + front_rim
                    + cans(9.3, 6.1, 24, 0.8))
        if state == "settle":
            wisps = smoke_cloud(((10.4, 0, 2), (9, 2.6, 1.8), (11.4, 4.4, 1.2)), 0.45)
            return cradle + svg.use(drum, svg.translate(-1)) + wisps
        smoke = smoke_cloud(((1.6, 10.2, 1.7), (4.6, 11, 2.2), (8, 10.4, 2.4), (10.8, 8.3, 1.9)), 0.95)
        burst = (svg.polygon(star_points((6.8, 0), 8.9, 5.4, 13), palette.HAZARD,
                             stroke=palette.RUST.light, stroke_width=0.6)
                 + svg.circle(6.6, 0, 5, palette.BONE.light))
        return (cradle + svg.use(drum, svg.translate(-2.8)) + smoke + burst + cans(8.9, 6.4, 34, 0.85)
                + svg.use(cog, svg.translate(10.6) + svg.scale(0.85)))

    fork = "M4 0H14.4M14.2-3H10.4Q7.4-3 6.4 0 7.4 3 10.4 3H14.2"
    shot = (svg.use(cog, svg.translate(-5) + svg.scale(1.8))
            + svg.path(fork, "none", stroke=INK, stroke_width=3)
            + svg.path(fork, "none", stroke=palette.STEEL_HIGHLIGHT, stroke_width=1.5)
            + svg.use(can, svg.translate(0.4) + svg.scale(1.9)))
    return tower_record(defs, color, mount, turret, shot)


def build() -> dict[str, Any] | None:
    return {"towers": {"cannon": junk_cannon()}}
