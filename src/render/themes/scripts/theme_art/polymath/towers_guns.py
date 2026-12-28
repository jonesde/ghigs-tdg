"""Towers of Polymath that throw something solid: the tractor, the arrow and the fan."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import Ramp, lighten, mix
from ..frames import tower_record
from ..outline import polar, symmetric_outline
from ..shading import UnitDefs, edged_outline, edged_rect, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .towers_shared import (COPPER, DEEP_SLATE, INK, IVORY, PAD_CENTER, SLATE, STEEL, arc_path,
                            contact_shadow, metal_axle, metal_bar, radial_ticks, ridge_paint,
                            rounded_slate_pad, slate_pad)

WORLD = "polymath"


def tractor_tire(defs: UnitDefs, name: str, center_x: float, half_length: float, inner_y: float,
                 outer_y: float, groove_count: int) -> str:
    """A tractor tire that stands upright, seen from above: pale rubber with a few bold grooves. It
    gets darker toward the front and the rear, where it turns away from the eye."""
    rubber = ridge_paint(defs, name, (center_x, 0), (center_x + half_length, 0), (
        (0, lighten(STEEL.light, 0.15)), (0.55, STEEL.light), (1, STEEL.mid)))
    grooves, pitch = "", 2 * half_length / groove_count
    for index in range(groove_count):
        rear = center_x - half_length + pitch * (index + 0.28)
        grooves += svg.polygon_path([(rear, outer_y), (rear + pitch * 0.34, outer_y),
                                     (rear + pitch * 0.59, inner_y), (rear + pitch * 0.25, inner_y)])
    size = (2 * half_length, outer_y - inner_y)
    return (svg.rect(center_x - half_length, inner_y, *size, rubber, 1.7, **ink_line(INK, 0.8))
            + svg.path(grooves, mix(STEEL.shadow, INK, 0.25)))


def sub_tractor() -> dict[str, Any]:
    """From above: a green tractor with two fat rear wheels and two small front wheels. An ivory
    scale rule along the hood is the barrel, and the steering wheel with its single spoke is a
    circled minus. The four pale wheels, the green body and the bright muzzle have to survive at 24
    pixels."""
    defs, color = UnitDefs(WORLD, "basic"), palette.TOWER_COLORS["basic"]
    green = Ramp("#2f8a45", mix(color, "#66d868", 0.65), "#ccfbb0")

    # The well behind the wheels is dark, because they are the outline of the tractor.
    well = defs.radial("well", PAD_CENTER, 13.8, (
        (0.88, DEEP_SLATE, 0.7), (0.94, SLATE.shadow, 0.6), (1, SLATE.shadow, 0)))
    mount = rounded_slate_pad(defs, 16.1, 8.8) + svg.circle(*PAD_CENTER, 13.8, well)

    # A fender is pressed sheet metal in three flat tones, highest above the axle of its wheel.
    rear_axle, front_axle = -5.2, 6.6
    fender_paint = ridge_paint(defs, "fender", (rear_axle, 0), (rear_axle + 4.6, 0), (
        (0, green.light), (0.24, green.light), (0.26, green.mid), (0.74, green.mid),
        (0.76, mix(green.mid, green.shadow, 0.55)), (1, mix(green.mid, green.shadow, 0.55))))
    sides = defs.mirrored_shape("sides", (
        tractor_tire(defs, "rear-tire", rear_axle, 5.1, 5.6, 10.5, 3)
        + tractor_tire(defs, "front-tire", front_axle, 3.1, 5.4, 9.2, 2)
        + edged_rect((rear_axle - 4.4, 2.2), (8.8, 5), fender_paint, INK, green.light, 1.5, 0.7,
                     0.4)))

    front_beam = svg.rect(front_axle - 0.9, -6, 1.8, 12, STEEL.shadow, **ink_line(INK, 0.6))
    hitch = edged_rect((-13.4, -1.3), (3.6, 2.6), STEEL.mid, INK, STEEL.light, 0.9, 0.8, 0.4)
    deck = svg.rect(-11, -3.8, 11.6, 7.6, green.shadow, 1.4, **ink_line(INK, 0.8))
    hood = edged_outline(
        symmetric_outline([(10.4, -3.4), (9.2, -4.5), (0.2, -5), (-0.9, -3.9)]),
        ridge_paint(defs, "hood", (0, 0), (0, 5), (
            (0.5, green.shadow), (0.62, green.shadow), (0.64, green.mid), (1, green.mid))),
        INK, green.light, 0.8, 0.5)
    # Stays empty in front of the hood while the rule is back.
    barrel_rest = svg.rect(9, -1.7, 5.2, 3.4, SLATE.mid, 0.5, **ink_line(INK, 0.8))
    body = defs.shape("body", (
        front_beam + hitch + deck + svg.use(sides) + barrel_rest + hood))
    seat = edged_rect((-10.8, -2.5), (3.6, 5), SLATE.light, INK, STEEL.mid, 1.4, 0.6, 0.45)
    steering = defs.shape("steering", (
        seat + svg.circle(-4.2, 0, 2.9, SLATE.shadow, **ink_line(INK, 0.8))
        + svg.circle(-4.2, 0, 2.5, "none", stroke=IVORY.light, stroke_width=0.8)
        + svg.path("M-6.2 0H-2.2", "none", stroke=IVORY.light, stroke_width=1.5,
                   stroke_linecap="butt")))

    rule_paint = metal_bar(defs, "rule", Ramp(IVORY.mid, IVORY.light, lighten(IVORY.light, 0.7)), 2.1)
    ticks = "".join(f"M{svg.numbers((2.2 + 2.3 * index, -2.1))}v{1 if index % 2 else 1.5}"
                    for index in range(5))
    rule = defs.shape("rule-bar", (
        edged_rect((-1, -2.1), (13, 4.2), rule_paint, INK, lighten(IVORY.light, 0.4), 0.5, 0.8, 0.4)
        + mirrored_pair(svg.path(ticks, "none", stroke=mix(IVORY.shadow, INK, 0.35), stroke_width=0.8,
                                 stroke_linecap="butt"))
        + edged_rect((11.7, -2.9), (3.3, 5.8), palette.CHALK, INK, "#fff", 0.8, 0.8, 0.4)
        + svg.path("M13.9-1.8V1.8", "none", stroke=INK, stroke_width=0.8)))

    star = [(15.2, 0), (12.3, -1.8), (12.9, -4.8), (10.2, -3), (8.2, -5.7), (7.3, -2.6), (4.2, -2.6),
            (5.6, 0)]
    star_core = [(13.8, 0), (11.4, -1.3), (11.7, -3.2), (9.9, -2.1), (8.5, -3.9), (8, -1.8),
                 (6, -1.7), (6.8, 0)]
    flash = (svg.polygon(symmetric_outline(star), "#d9ff5e", **ink_line(INK, 0.8))
             + svg.polygon(symmetric_outline(star_core), "#fff"))

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -4.4, "settle": -2.8}[state]
        return (svg.use(body) + svg.use(rule, svg.translate(recoil) or None) + svg.use(steering)
                + (flash if state == "discharge" else ""))

    shot = (svg.rect(-13.8, -4.8, 27.6, 9.6, color, 2.4, **ink_line(INK, 1.8))
            + svg.rect(-12, -3, 24, 6, "#fffaf0", 1))
    return tower_record(defs, color, mount, turret, shot)


def unbounded_vector() -> dict[str, Any]:
    """From above: a long gold arrow that has burst out of a steel ring. The arrow with its ivory
    fletching, and the ring that opens outward in front, have to survive at 24 pixels and without
    the mount."""
    defs, color = UnitDefs(WORLD, "sniper"), palette.TOWER_COLORS["sniper"]
    gold = Ramp(mix(color, "#6b3a08", 0.62), color, lighten(color, 0.55))

    pad_radius, dial = 15.6, 13
    ticks = defs.shape("ticks", svg.path(radial_ticks(PAD_CENTER, dial, 48, 1.1, 2.3, 4), None))
    mount = (rounded_slate_pad(defs, pad_radius, pad_radius)
             + svg.circle(*PAD_CENTER, 9.6, SLATE.mid, stroke=SLATE.shadow, stroke_width=0.6)
             + svg.use(ticks, stroke=INK, stroke_width=1.1)
             + svg.use(ticks, stroke=IVORY.mid, stroke_width=0.6)
             + svg.path("M18 8.7V27.3M8.7 18H27.3", "none", stroke=SLATE.shadow, stroke_width=0.6))

    # The ring is open in front, and both ends sweep outward like the arms of a lyre.
    ring_radius, tip = 8.3, (9.7, 9)
    bend = polar(ring_radius, 72)
    curl = ((bend[0] + 3, bend[1] - 1), (tip[0] - 2.2, tip[1] - 2.9), tip)
    ring_path = (f"M{svg.numbers((tip[0], -tip[1]))}"
                 + "C" + svg.numbers(value for point_x, point_y in (curl[1], curl[0], bend)
                                     for value in (point_x, -point_y))
                 + f"A{ring_radius} {ring_radius} 0 1 0 {svg.numbers(bend)}"
                 + "C" + svg.numbers(value for point in curl for value in point))
    ring_steel = mix(STEEL.shadow, STEEL.mid, 0.65)
    knob = (svg.circle(*tip, 1.6, STEEL.mid, **ink_line(INK, 0.9))
            + svg.circle(*tip, 0.75, STEEL.light))
    ring = defs.shape("ring", (
        svg.path(ring_path, None, stroke=INK, stroke_width=4.4)
        + "".join(svg.path(ring_path, None, stroke=paint, stroke_width=width) for paint, width in (
            (STEEL.shadow, 2.6), (ring_steel, 1.9), (STEEL.light, 0.5))) + mirrored_pair(knob)))
    yoke = (svg.rect(-1.6, -7.4, 3.2, 14.8, STEEL.shadow, **ink_line(INK, 0.7))
            + svg.rect(-1, -7.4, 2, 14.8, ring_steel))
    # The channel that guides the arrow lies open after the shot, up to the pusher at its rear end.
    channel = (edged_rect((-12.6, -2.4), (17.2, 4.8), DEEP_SLATE, INK, STEEL.mid, 0.9, 0.8, 0.8)
               + edged_rect((-12.6, -2.4), (3, 4.8), gold.mid, INK, gold.light, 0.9, 0.8, 0.5))
    frame = defs.shape("frame", yoke + svg.group(svg.use(ring), None, fill="none") + channel)

    vane = [(-4.6, -1.2), (-7.4, -4.9), (-12.7, -4.9), (-10.2, -1.2)]
    fletching = mirrored_pair(
        edged_outline(vane, defs.linear("vane", (0, -4.9), (0, -1.2), (
            (0, IVORY.light), (0.5, IVORY.light), (1, IVORY.shadow))), INK, lighten(IVORY.light, 0.5),
                      0.8, 0.4)
        + svg.path("M-7.5-4.2l1.8 2.4M-9.6-4.2l1.8 2.4", "none", stroke=IVORY.shadow,
                   stroke_width=0.5))
    shaft_outline = symmetric_outline([(9, -1.5), (3, -1.5), (3, -2.3), (-3.4, -2.3), (-3.4, -1.7),
                                       (-13.4, -1.7)])
    shaft = defs.shape("shaft", (
        contact_shadow("M-3.4-2.3H9V2.3H-3.4Z", 1.2, 0.45) + fletching
        + svg.polygon(shaft_outline, metal_bar(defs, "gold", gold, 2.3), **ink_line(INK, 0.9))
        + svg.path("M3-2V2M-3.4-2V2", "none", stroke=INK, stroke_width=0.6)
        + svg.path("M1.8-2V2M-2.2-2V2", "none", stroke=gold.shadow, stroke_width=0.5)))
    head_outline = symmetric_outline([(15, 0), (5, -5.9), (7.4, -1.4)])
    head = defs.shape("head", (
        svg.polygon(head_outline, gold.light, **ink_line(INK, 0.9))
        + mirrored_pair(svg.polygon([(14.1, 0), (6.2, -4.8), (8.2, -0.8), (8.2, 0)], color)
                        + svg.polygon([(9.8, -2.6), (6.2, -4.8), (8.2, -0.8), (8.2, 0), (9.3, 0)],
                                      mix(color, gold.shadow, 0.3)))
        + svg.polygon(symmetric_outline([(13.4, 0), (8.6, -1.5)]), gold.light)))

    arrow = defs.shape("arrow", svg.use(shaft) + svg.use(head))

    burst = [(15.2, 0), (12, -2.1), (10.4, -6.6), (8.2, -2.6), (2.6, 0)]
    burst_core = [(13.8, 0), (11.2, -1.4), (10.2, -4.5), (8.8, -1.8), (4.6, 0)]
    flash = (svg.polygon(symmetric_outline(burst), color, **ink_line(INK, 0.8))
             + svg.polygon(symmetric_outline(burst_core), "#fff"))

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -2.4, "settle": -1.2}[state]
        load = {"rest": svg.use(arrow), "discharge": flash, "settle": ""}[state]
        return svg.use(frame, svg.translate(recoil) or None) + load

    shot = (svg.polygon(symmetric_outline([(14.4, 0), (1, -7.4), (3.6, -2.4), (-13.8, -2.4)]), color,
                        **ink_line(INK, 1.6))
            + svg.polygon(symmetric_outline([(12, 0), (3.6, -4.8), (5.2, -1), (-13, -1)]), gold.light))
    return tower_record(defs, color, mount, turret, shot)


def graph_pad(defs: UnitDefs, half_size: float, corner_radius: float) -> str:
    """A slate pad laid out as the first quadrant of a graph. Two thin axes meet in the south-west,
    and a few measured points lie where the turret seldom covers them, all of it darker than the
    weapon."""
    low, high = PAD_CENTER[0] - half_size, PAD_CENTER[0] + half_size
    arc_center = (high - corner_radius, low + corner_radius)
    outline = [(low, high), (low, low + 2.4), (low + 2.4, low),
               *(polar(corner_radius, degrees, arc_center) for degrees in range(-90, 1, 9)),
               (high, high - 2.4), (high - 2.4, high)]
    axis_x, axis_y = low + 4.1, high - 4.1
    axes = f"M{svg.numbers((axis_x, low + 3.8))}V{svg.number(axis_y)}H{svg.number(high - 3.8)}"
    points = [(9.8, 13.6), (10.8, 8.4), (15.4, 6.8), (22, 26.6), (26.8, 25.4), (29, 20.4)]
    dots = "".join(svg.circle(*point, 1.15, None) for point in points)
    return (slate_pad(defs, outline)
            + svg.path(axes, "none", stroke=mix(STEEL.shadow, STEEL.mid, 0.55), stroke_width=0.8)
            + svg.group(dots, None, fill=mix(COPPER.shadow, COPPER.mid, 0.45)))


def scatter_plot() -> dict[str, Any]:
    """From above: five separate copper barrels that spread from one steel breech, under the ivory
    arc of a protractor. The five fingers with their pale ends have to survive at 24 pixels."""
    defs, color = UnitDefs(WORLD, "shotgunTank"), palette.TOWER_COLORS["shotgunTank"]
    copper = Ramp("#8a4526", mix(color, "#c4662f", 0.55), "#ffe6d0")
    mount = graph_pad(defs, 15.6, 15)

    # The barrels point away from the breech, and their ends lie on a curve around the pivot. From
    # the outside to the middle, so that both sides overlap in the same way.
    breech: Point = (-11.6, 0)
    spread = 20.5
    barrel_angles = [spread * step for step in (-2, 2, -1, 1, 0)]

    def reach(degrees: float) -> float:
        """The length of a barrel. The outer ones are shorter, because their ends stand at an angle
        to the circle that a turret must not leave."""
        turn, radius = math.radians(degrees), 14.7 - 0.03 * abs(degrees)
        return math.sqrt(radius ** 2 - (breech[0] * math.sin(turn)) ** 2) - breech[0] * math.cos(turn)

    def tube(rear: float, front: float, rear_half: float, front_half: float) -> str:
        """A copper tube that gets wider toward the front, with one narrow highlight along its
        top."""
        return "".join(
            svg.polygon(symmetric_outline([(front, -front_half * share), (rear, -rear_half * share)]),
                        paint, **ink) for share, paint, ink in (
                (1, copper.shadow, ink_line(INK, 0.8)), (0.72, copper.mid, {}),
                (0.18, copper.light, {})))

    # The arc covers the place where the rear part, which stays, meets the front part, which recoils.
    root = defs.shape("root", tube(4, 11.5, 1.2, 1.75))
    barrel = defs.shape("barrel", (
        tube(-15, -2, 1.5, 2.6)
        + edged_rect((-3.5, -2.9), (3.5, 5.8), IVORY.light, INK, "#fffaf0", 0.6, 0.8, 0.45)
        + svg.rect(-1.5, -2, 0.85, 4, INK)))

    def along_barrels(part: str, shift: float = 0) -> str:
        return "".join(
            svg.use(part, svg.translate(*breech) + svg.rotate(degrees)
                    + svg.translate(reach(degrees) + shift)) for degrees in barrel_angles)

    def band(inner_radius: float, outer_radius: float, half_angle: float) -> str:
        start, end = polar(inner_radius, half_angle, breech), polar(inner_radius, -half_angle, breech)
        return (arc_path(outer_radius, -half_angle, half_angle, breech) + f"L{svg.numbers(start)}"
                f"A{svg.numbers((inner_radius, inner_radius))} 0 0 0 {svg.numbers(end)}Z")

    # Darkness between the barrels where they come out of the breech.
    bed = defs.shape("bed", svg.path(band(5, 10.6, 47), INK) + "".join(
        svg.use(root, svg.translate(*breech) + svg.rotate(degrees)) for degrees in barrel_angles))
    ticks = radial_ticks(breech, 13.2, 9, 1.3, 2.2, 2, -2 * spread, 4.5 * spread)
    protractor = defs.shape("protractor", (
        contact_shadow(band(9.7, 13.2, 51), 1.6, 0.45)
        + svg.path(band(9.7, 13.2, 51), "#fffaf0", **ink_line(INK, 0.8))
        + svg.path(band(9.7, 12.7, 50), mix(IVORY.mid, IVORY.light, 0.5))
        + svg.path(band(9.7, 10.5, 50), mix(IVORY.shadow, IVORY.mid, 0.5))
        + svg.path(ticks, "none", stroke=mix(IVORY.shadow, INK, 0.5), stroke_width=0.8,
                   stroke_linecap="butt")))

    block = symmetric_outline([(-6.4, -4.4), (-8, -5.6), (-13, -4.9), (-14.6, -3.2)])
    breech_block = defs.shape("breech", (
        edged_outline(block, metal_axle(defs, "steel", STEEL, -10.5, 4.2), INK, STEEL.light, 0.9, 0.5)
        + svg.rect(-12, -3.1, 3, 6.2, INK, 0.7)))
    shells = svg.rect(-11.4, -2.5, 1.8, 5, copper.light, 0.4)

    def drop(front: float, half_width: float, tail: float) -> str:
        """A flame that bulges out of a muzzle at the tail and ends in a point."""
        shoulder = tail + (front - tail) * 0.4
        return (f"M{svg.numbers((front, 0))}"
                f"Q{svg.numbers((shoulder + 1.4, half_width, shoulder - 0.6, half_width))}"
                f"Q{svg.numbers((tail, half_width * 1.1, tail, 0))}"
                f"Q{svg.numbers((tail, -half_width * 1.1, shoulder - 0.6, -half_width))}"
                f"Q{svg.numbers((shoulder + 1.4, -half_width, front, 0))}Z")

    flame = defs.shape("flame", (
        svg.path(drop(0.4, 3, -7.8), "#ffb02e", **ink_line(INK, 0.8))
        + svg.path(drop(-1, 1.9, -6.7), palette.CHALK)))

    def turret(state: str) -> str:
        recoil = {"rest": 0.0, "discharge": -3.8, "settle": -1.8}[state]
        front = {"rest": shells, "discharge": along_barrels(flame), "settle": ""}[state]
        return (along_barrels(barrel, recoil) + svg.use(bed) + svg.use(protractor)
                + svg.use(breech_block) + front)

    cluster = [(10.4, 0.4), (2.2, -7.4), (3.4, 7), (-7.8, -3.2), (-6.7, 8)]
    shot = "".join(svg.circle(*place, 3.9, copper.mid, **ink_line(INK, 1.4)) for place in cluster)
    shot += svg.group("".join(svg.circle(*place, 2.8, None) for place in cluster), None, fill=color)
    shot += svg.group("".join(svg.circle(*place, 1.3, None) for place in cluster), None,
                      fill="#fff3e0")
    return tower_record(defs, color, mount, turret, shot)
