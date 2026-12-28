"""Towers of Polymath that work with cold, current and light: snowflake, coil and slide rule."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, lighten, mix
from ..frames import tower_record
from ..outline import (inset_outline, polar, regular_polygon, rounded_path, star_points,
                       symmetric_outline, tapered_stroke)
from ..shading import UnitDefs, edged_outline, edged_rect, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .towers_shared import (DEEP_SLATE, INK, PAD_CENTER, PAD_RIM_WIDTH, SLATE, STEEL,
                            metal_axle, metal_bar, ridge_paint, slate_pad, slate_paint, turned_edges)

WORLD = "polymath"


def cut_hexagon(radius: float, table_radius: float, slopes: Sequence[str], table: str) -> str:
    """A flat hexagonal crystal seen from above: six slopes around a table. The first slope faces
    +X, the others follow clockwise."""
    rim, inner = (regular_polygon((0, 0), size, 6, 30) for size in (radius, table_radius))
    return "".join(svg.polygon([rim[side - 1], rim[side], inner[side], inner[side - 1]], tone)
                   for side, tone in enumerate(slopes)) + svg.polygon(inner, table)


def frozen_factor() -> dict[str, Any]:
    """From above: a snowflake cut from thick ice, held by a steel spray horn that widens toward its
    mouth and carries a scale. Each arm splits into two crystals as a number splits into its
    factors. The forked arms and the wide pale mouth in front have to survive at 24 pixels."""
    defs, color = UnitDefs(WORLD, "ice"), palette.TOWER_COLORS["ice"]
    ice, ivory = Ramp("#3f86b4", color, "#eafaff"), palette.IVORY
    deep_ice = mix(ice.mid, ice.shadow, 0.6)

    marks = "".join(
        svg.polygon_path([polar(reach, 60 * corner, PAD_CENTER) for reach in (11.4, 13.8)],
                         closed=False) for corner in range(6))
    mount = (slate_pad(defs, regular_polygon(PAD_CENTER, 16.9, 6))
             + svg.path(marks, "none", stroke=mix(SLATE.light, ice.mid, 0.45), stroke_width=1.1))

    # The slopes that face away from the twin crystal are light.
    crystal = defs.shape("crystal", cut_hexagon(
        2.25, 1.15, (ice.light, ice.light, ice.mid, deep_ice, deep_ice, ice.mid), "#fff"))
    twin = polar(9.7, 14)
    fork = defs.shape("fork", svg.path("M3 0H6" + "".join(
        f"M6 0L{svg.numbers((twin[0], side * twin[1]))}" for side in (1, -1)), None))
    arm_ink = defs.shape("arm-ink", (
        svg.use(fork, stroke=INK, stroke_width=4.8)
        + mirrored_pair(svg.polygon(regular_polygon(twin, 2.25, 6, 30), INK, **ink_line(INK, 0.75)))))
    arm = defs.shape("arm", (
        "".join(svg.use(fork, stroke=paint, stroke_width=width) for paint, width in (
            (deep_ice, 3.3), (mix(ice.mid, ice.light, 0.15), 2)))
        + mirrored_pair(svg.use(crystal, svg.translate(*twin)))))

    def five_arms(part: str) -> str:
        return svg.group("".join(svg.use(part, svg.rotate(60 * turn)) for turn in range(1, 6)), None,
                         fill="none")

    flake = defs.shape("flake", (
        five_arms(arm_ink) + svg.polygon(regular_polygon((0, 0), 5.3, 6, 30), INK) + five_arms(arm)
        + cut_hexagon(4.5, 2.4, (deep_ice, ice.light) * 3, "#fff")))

    horn = symmetric_outline([(12, -5), (9, -3.7), (5, -2.9), (-1, -2.5)])
    dark_steel = Ramp(SLATE.light, mix(STEEL.shadow, STEEL.mid, 0.35), STEEL.light)
    scale = "".join(f"M{svg.numbers((place, -depth))}v1.6"
                    for place, depth in ((4, 2.5), (6.2, 2.9), (8.4, 3.4)))
    nozzle = defs.shape("nozzle", (
        edged_outline(horn, metal_bar(defs, "horn", dark_steel, 5), INK, STEEL.mid, 0.9, 0.45)
        + mirrored_pair(svg.path(scale, "none", stroke=ivory.light, stroke_width=1))
        + edged_rect((10.6, -5.1), (3.8, 10.2), "#d5f3ff", INK, "#fff", 1.1, 0.9, 0.7)
        + svg.path("M13.4-3.5V3.5", "none", stroke=INK, stroke_width=0.8)))
    collar = defs.shape("collar", edged_rect(
        (0.2, -3.7), (2.4, 7.4), metal_axle(defs, "steel", STEEL, 1.4, 1.2), INK, STEEL.light, 0.7,
        0.8, 0.35))

    navy = "#14284e"
    puff_center: Point = (10.4, 0)
    puff = (svg.polygon(star_points(puff_center, 4.7, 2.7, 6), ice.mid, **ink_line(navy, 0.9))
            + svg.polygon(star_points(puff_center, 3.8, 2.2, 6), "#fff"))
    drained = svg.polygon(regular_polygon((-3.3, 0), 2.4, 6, 30), ice.shadow)

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -3.6, "settle": -1.8}[state]
        front = {"rest": "", "discharge": drained + puff, "settle": drained}[state]
        return (svg.use(nozzle, svg.translate(recoil) or None) + svg.use(flake, svg.translate(-3.3))
                + svg.use(collar) + front)

    star = star_points((0, 0), 13.4, 6.4, 6)
    edges = "".join(svg.polygon_path([(0, 0), point], closed=False) for point in star)
    shot = (svg.polygon(star, ice.mid, **ink_line(INK, 1.7))
            + svg.path(edges, "none", stroke=ice.shadow, stroke_width=0.8)
            + svg.polygon(star_points((0, 0), 7, 4, 6), "#fff"))
    return tower_record(defs, color, mount, turret, shot)


def insulated_corners(defs: UnitDefs, distance: float) -> str:
    """Four ceramic insulators in the corners of a diamond mount, wired to an engraved ring."""
    ceramic = Ramp("#8f979b", "#c3c9c8", "#eef0ee")
    disc = defs.shape("insulator", (
        svg.circle(0, 0, 2.3, defs.lit_dome("ceramic", ceramic, (0, 0), 2.3), stroke=INK,
                   stroke_width=0.9)
        + svg.circle(0, 0, 1, STEEL.shadow, stroke=INK, stroke_width=0.5)))
    ring_radius, wires, discs = 8.6, "", ""
    for corner in range(4):
        place = polar(distance, 90 * corner, PAD_CENTER)
        wires += svg.polygon_path([polar(ring_radius, 90 * corner, PAD_CENTER), place], closed=False)
        discs += svg.use(disc, svg.translate(*place))
    return (svg.circle(*PAD_CENTER, ring_radius, "none", stroke=SLATE.mid, stroke_width=0.9)
            + svg.path(wires, "none", stroke=SLATE.mid, stroke_width=0.9) + discs)


def chaining_illogic() -> dict[str, Any]:
    """From above: the triangle of a NOT gate as an ivory set square, wound with copper wire around
    its rear leg, and the gate's circle as a glass sphere with a caught spark at the tip. The pale
    triangle, the copper coil and the blue sphere have to survive at 24 pixels."""
    defs, color = UnitDefs(WORLD, "lightning"), palette.TOWER_COLORS["lightning"]
    arc_blue, spark_blue = Ramp("#2f55bd", color, "#dce8ff"), "#4f7bff"

    outline = []
    for corner in range(4):
        outline += [polar(math.hypot(16.9, side * 3.2), 90 * corner + side * 10.7, PAD_CENTER)
                    for side in (-1, 1)]
    plate_corners = inset_outline(outline, PAD_RIM_WIDTH)
    stone = palette.LIMESTONE
    mount = (svg.polygon(outline, palette.SLATE_RIM, **ink_line(INK, 0.9))
             + turned_edges(outline, stone.light, palette.SLATE_RIM, stone.shadow, 0.65)
             + svg.polygon(plate_corners, slate_paint(defs), stroke=INK, stroke_width=0.5)
             + turned_edges(plate_corners, SLATE.shadow, SLATE.mid, lighten(SLATE.light, 0.12), 0.7)
             + insulated_corners(defs, 12.9))

    ivory = palette.IVORY
    frame = [(9.6, 0), (-10.8, 11.4), (-10.8, -11.4)]
    window = inset_outline(frame, 4.3)
    # Divisions at one distance along both long edges, at right angles to them.
    ticks = ""
    for index in range(6):
        along, length = 7 + 2.5 * index, 1.5 if index % 2 else 2.4
        start = (9.6 - 0.873 * along - 0.24, 0.488 * along - 0.44)
        ticks += svg.polygon_path([start, (start[0] - 0.488 * length, start[1] - 0.873 * length)],
                                  closed=False)
    gate = (
        svg.path(rounded_path(frame, 1.9), "#fffaf0", **ink_line(INK, 0.9))
        + svg.path(rounded_path(inset_outline(frame, 0.55), 1.6), ivory.light)
        + svg.path(rounded_path(inset_outline(frame, 3.2), 1), ivory.mid)
        + mirrored_pair(svg.path(ticks, "none", stroke=mix(ivory.shadow, INK, 0.35),
                                 stroke_width=0.75, stroke_linecap="butt"))
        + svg.path(rounded_path(window, 0.7), DEEP_SLATE, stroke=ivory.shadow, stroke_width=1.3))

    # Each turn is dark where it bends around the leg, so the wire goes underneath and does not lie on
    # top.
    copper = Ramp("#6e3518", "#d6824a", "#ffdcb4")
    turn_pitch, turns = 1.5, 6
    coil_half = turn_pitch * turns / 2
    wire_paint = ridge_paint(defs, "wire", (-8.6, 0), (-5.1, 0), (
        (0, copper.light), (0.16, copper.light), (0.34, copper.mid), (0.7, copper.mid),
        (1, copper.shadow)))
    turn_places = [turn_pitch * (index + 0.5) - coil_half for index in range(turns)]
    wire = "".join(f"M-11.6 {svg.number(place)}H-5.6" for place in turn_places)
    coil = (svg.rect(-10.8, -coil_half - 1.4, 4.6, 2 * coil_half + 2.8, DEEP_SLATE, 0.6, opacity=0.4)
            + svg.path(wire, "none", stroke=INK, stroke_width=2.6)
            + svg.path(wire, "none", stroke=wire_paint, stroke_width=1.1))
    body = defs.shape("gate", gate + coil)

    sphere_radius = 4.1
    collar = edged_rect((-5.6, -3.2), (2.6, 6.4), metal_axle(defs, "collar", STEEL, -4.3, 1.3), INK,
                        STEEL.light, 0.8, 0.8, 0.35)

    def sphere(name: str, middle: str, edge: str, rim: str) -> str:
        glass = defs.radial(name, (0, 0), sphere_radius, (
            (0, middle), (0.5, mix(middle, edge, 0.35)), (0.86, edge), (0.87, rim), (1, rim)))
        return defs.shape(name + "-sphere", collar + svg.circle(
            0, 0, sphere_radius, glass, **ink_line(INK, 0.9)))

    charged = sphere("charged", color, spark_blue, mix(color, arc_blue.light, 0.4))
    empty = sphere("empty", SLATE.light, SLATE.mid, mix(SLATE.light, color, 0.35))
    zigzag = tapered_stroke([(-0.9, -2.9), (1, -1.2), (-0.9, 0), (1, 1.2), (-0.9, 2.9)],
                            [0.2, 1.1, 1.4, 1.1, 0.2])
    spark = svg.polygon(zigzag, "#fff", **ink_line(arc_blue.shadow, 0.5))

    side_bolt = svg.polygon_path([(8, 0), (9.6, 4.6), (7.4, 6.4), (10, 8.2), (8.6, 11)],
                                 closed=False)
    bolts = defs.shape("bolts", mirrored_pair(svg.path(side_bolt, None)))
    burst = star_points((9.8, 0), 5.2, 2.7, 7)
    flash = ("".join(svg.use(bolts, stroke=paint, stroke_width=width, fill="none")
                     for paint, width in ((INK, 3.2), (spark_blue, 2.1), ("#fff", 0.9)))
             + svg.polygon(burst, spark_blue, **ink_line(INK, 0.7))
             + svg.polygon(star_points((9.8, 0), 4.3, 2.3, 7), "#fff"))
    live_wire = svg.path(wire, "none", stroke=arc_blue.light, stroke_width=0.9)

    def turret(state: str) -> str:
        if state == "discharge":
            # The bolts leave toward the target. The arc to the target itself is drawn by the renderer.
            return svg.use(body) + live_wire + svg.use(empty, svg.translate(7)) + flash
        if state == "settle":
            return svg.use(body) + svg.use(empty, svg.translate(8.7))
        return svg.use(body) + svg.group(svg.use(charged) + spark, svg.translate(10.6))

    return tower_record(defs, color, mount, turret)


def alignment_pad(defs: UnitDefs, half_size: float, tab_half: float, reach: float) -> str:
    """A square slate pad with sharp corners and a pointed tab in the middle of each edge, with the
    mark that lines the instrument up."""
    outline = []
    for quarter in range(4):
        cosine, sine = (1, 0, -1, 0)[quarter], (0, 1, 0, -1)[quarter]
        for along, out in ((-half_size, half_size), (-tab_half, half_size), (-tab_half * 0.45, reach),
                           (tab_half * 0.45, reach), (tab_half, half_size)):
            outline.append((PAD_CENTER[0] + along * cosine + out * sine,
                            PAD_CENTER[1] + along * sine - out * cosine))
    marks = "".join(
        svg.polygon_path([polar(reach - inward, 90 * quarter + turn, PAD_CENTER)
                          for inward, turn in ((2.2, 0), (5.6, -7), (5.6, 7))]) for quarter in range(4))
    return slate_pad(defs, outline) + svg.path(marks, SLATE.shadow)


def linear_projection() -> dict[str, Any]:
    """From above: a slide rule. A violet slide runs between two ivory rails and gets lighter toward
    the muzzle, and a glass cursor rides on them. The violet stripe between two pale ones has to
    survive at 24 pixels."""
    defs, color = UnitDefs(WORLD, "railgun"), palette.TOWER_COLORS["railgun"]
    violet = Ramp("#6a33c4", color, "#efe0ff")
    ivory = palette.IVORY
    mount = alignment_pad(defs, 14.6, 4.6, 16.6)

    front, rear, slot_half, rail_half = 14.4, -12.6, 3.4, 7.1
    rail = [(front, -slot_half), (front, -4.6), (11.4, -rail_half), (rear, -rail_half),
            (rear, -slot_half)]
    # Logarithmic divisions, as on a real slide rule, but only as many as the eye can count.
    ticks = "".join(f"M{svg.numbers((0.2 + 12 * math.log10(value), -slot_half - 0.3))}v-2"
                    for value in (1, 1.7, 2.9, 5, 8.4))
    rail_paint = defs.linear("rail", (0, -rail_half), (0, -slot_half), (
        (0, ivory.mid), (0.3, ivory.light), (0.75, ivory.light), (1, ivory.mid)))
    # The rails end as two bright prongs, and the slot between them stays open in front.
    prong = [(front, -slot_half), (front, -4.6), (11.4, -rail_half), (10.6, -rail_half),
             (10.6, -slot_half)]
    rails = defs.mirrored_shape("rail-pair", (
        edged_outline(rail, rail_paint, INK, "#fffaf0", 0.9, 0.45)
        + svg.path(ticks, "none", stroke=mix(ivory.shadow, INK, 0.35), stroke_width=0.8,
                   stroke_linecap="butt")
        + edged_outline(prong, STEEL.light, INK, "#f4f8fa", 0.6, 0.5)))
    slot = svg.rect(rear, -slot_half - 0.4, 23.6, 2 * slot_half + 0.8, DEEP_SLATE)

    slide_paint = defs.linear("slide", (rear, 0), (12, 0), (
        (0, violet.shadow), (0.45, mix(violet.shadow, color, 0.6)), (0.8, color), (1, violet.light)))

    def slide(end_x: float) -> str:
        return (svg.rect(rear, -2.25, end_x - rear, 4.5, slide_paint, 0.7, **ink_line(INK, 0.5))
                + svg.path(f"M{svg.number(rear + 1)} 0H{svg.number(end_x - 1.2)}", "none",
                           stroke=violet.light, stroke_width=0.9, opacity=0.75))

    brace = defs.shape("brace", (
        edged_rect((-13.5, -7.3), (2.6, 14.6), metal_axle(defs, "steel", STEEL, -12.2, 1.3), INK,
                   STEEL.light, 0.8, 0.8, 0.35)))
    cursor = defs.shape("cursor", (
        svg.rect(-7.6, -7.6, 5, 15.2, "#e4f3ff", 0.6, fill_opacity=0.45, stroke=INK, stroke_width=0.8)
        + svg.path("M-5.1-7V7", "none", stroke=violet.shadow, stroke_width=0.9)
        + mirrored_pair(edged_rect((-7.9, -8.9), (5.6, 1.8), STEEL.mid, INK, STEEL.light, 0.8, 0.8,
                                   0.35))))

    heat = defs.linear("heat", (-4, 0), (8, 0), ((0, violet.light, 0), (0.8, "#fff")))
    burst = [(15.2, 0), (12.2, -2.4), (10, -6.4), (7.8, -2.4), (3.4, 0)]
    burst_core = [(13.9, 0), (11.4, -1.7), (10, -4.4), (8.6, -1.7), (5, 0)]
    flare = (svg.rect(-4, -2.1, 14, 4.2, heat)
             + svg.polygon(symmetric_outline(burst), color, **ink_line(INK, 0.8))
             + svg.polygon(symmetric_outline(burst_core), "#fff"))

    def turret(state: str) -> str:
        cursor_shift = {"rest": 0, "discharge": -1.8, "settle": -0.9}[state]
        load = {"rest": slide(12.2), "discharge": "", "settle": slide(2)}[state]
        return (slot + load + svg.use(rails) + svg.use(cursor, svg.translate(cursor_shift) or None)
                + svg.use(brace) + (flare if state == "discharge" else ""))

    needle = [(14.4, 0), (7, -3.2), (-14, -1.4)]
    shot = (svg.polygon(symmetric_outline(needle), color, **ink_line(INK, 1.6))
            + svg.polygon(symmetric_outline([(12, 0), (6.4, -1.6), (-12.6, -0.5)]), "#fff"))
    return tower_record(defs, color, mount, turret, shot)
