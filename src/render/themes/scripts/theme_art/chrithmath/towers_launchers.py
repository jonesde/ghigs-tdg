"""Towers that throw something solid: the Nutcracker, the marzipan mortar and the jimmie blaster."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import tower_record
from ..outline import polar, regular_polygon, symmetric_outline, tapered_stroke
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .towers_parts import (INK, MOUNT_CENTER, WORLD, chocolate_pad, floor_paint, muzzle_flash, outline_shape,
                           own_definitions)

CHOCOLATE, ICING, GOLD, RED = palette.CHOCOLATE, palette.ICING, palette.GOLD, palette.PEPPERMINT
GINGER, WOOD, FIR = palette.GINGERBREAD, palette.WOOD, palette.FIR


# The Nutcracker

HAT_CENTER, HAT_RADIUS = (-10.1, 0), 4.4
SHOULDER_X, EPAULETTE_Y = -8.4, -8.5
# Both jaws turn around this pin, which sits on the gun in front of the walnut.
JAW_PIN = (4.2, 0)
JAW = [(4.9, -0.3), (3.4, -2.9), (0.9, -4.8), (-2.4, -5.7), (-5.6, -5.8)]
WALNUT_CENTER = (0.1, 0)


def nutcracker() -> dict[str, Any]:
    """From above: a toy soldier. Red shoulders with gold epaulettes lie across the axis, a round black hat
    on them, and only the tips of a white moustache in front of it. Two wooden jaws clamp a walnut in the
    breech of a long gun and snap shut when it fires. Shoulders, hat and gun have to survive."""
    defs, color = UnitDefs(WORLD, "sniper"), palette.TOWER_COLORS["sniper"]
    stock = defs.shape("stock", gun_stock(defs))
    barrel = defs.shape("barrel", ringed_gun_barrel(defs, color))
    jaw = defs.shape("jaw", wooden_jaw())
    nut = defs.shape("nut", walnut(defs))
    soldier = defs.shape("soldier", (
        shoulders(defs) + mirrored_pair(svg.use(defs.shape("epaulette", epaulette())))
        + moustache() + shako(defs)))
    pin = svg.circle(*JAW_PIN, 1.1, GOLD.mid, **ink_line(INK, 0.6))

    def turret(state: str) -> str:
        recoil, closing = {"rest": (0, 0), "discharge": (-4, 21), "settle": (-2, 8)}[state]
        jaws = mirrored_pair(svg.use(jaw, svg.rotate(-closing, *JAW_PIN)))
        load = svg.use(nut, svg.translate(*WALNUT_CENTER)) if state == "rest" else ""
        flash = muzzle_flash((10.1, 0), ((0, 5), (-40, 4.6), (-85, 5), (-130, 4), (-180, 3)), 2.3
                             ) if state == "discharge" else ""
        return (svg.use(stock) + svg.use(barrel, svg.translate(recoil)) + load + jaws + pin
                + svg.use(soldier) + flash)

    return tower_record(defs, color, felt_stage(), turret, walnut_dart(defs))


def gun_stock(defs: UnitDefs) -> str:
    """The wooden body of the gun with the dark hollow that takes the walnut."""
    dark_wood = Ramp(mix(GINGER.shadow, CHOCOLATE.mid, 0.5), GINGER.shadow, GINGER.mid)
    outline = symmetric_outline([(10.4, 0), (10, -2.7), (4, -3.4), (-7, -3.6), (-7, 0)])
    return (svg.polygon(outline, defs.height_barrel("stock-wood", dark_wood, 3.4), **ink_line(INK, 0.9))
            + svg.ellipse(*WALNUT_CENTER, 3.9, 3.3, mix(CHOCOLATE.shadow, INK, 0.5)))


def ringed_gun_barrel(defs: UnitDefs, color: str) -> str:
    """A long bright barrel with a gold ring and a gold collar at its muzzle."""
    steel = defs.height_barrel("steel", Ramp(color, mix(color, ICING.light, 0.65), "#fff"), 1.8)
    gold = defs.height_barrel("gold", GOLD, 2.5)
    return (svg.rect(14, -1.3, 1.7, 2.6, INK, 0.5)
            + svg.rect(6.2, -1.6, 7.8, 3.2, steel, **ink_line(INK, 0.7))
            + svg.rect(8.9, -2, 1, 4, gold, 0.4, **ink_line(INK, 0.4))
            + svg.rect(13.1, -2.5, 1.9, 5, gold, 0.7, **ink_line(INK, 0.8)))


def wooden_jaw() -> str:
    """The upper jaw: a thick lever that bends around the walnut."""
    wood = Ramp(mix(GINGER.shadow, CHOCOLATE.mid, 0.4), mix(GINGER.shadow, WOOD.mid, 0.25), WOOD.light)
    outline = svg.smooth_path(tapered_stroke(JAW, (2.2, 3.1, 3.3, 3, 2.6)), tension=0.8)
    ridge = svg.smooth_path(JAW[1:], closed=False)
    return (svg.path(outline, wood.mid, stroke=INK, stroke_width=1.8, paint_order="stroke")
            + svg.path(outline, "none", stroke=wood.shadow, stroke_width=0.5)
            + svg.path(ridge, "none", stroke=wood.light, stroke_width=0.7))


def shoulders(defs: UnitDefs) -> str:
    cloth = defs.linear("cloth", (SHOULDER_X - 5.3, 0), (SHOULDER_X + 5.3, 0), (
        (0, RED.shadow), (0.3, RED.mid), (0.5, RED.light), (0.7, RED.mid), (1, RED.shadow)))
    return svg.ellipse(SHOULDER_X, 0, 5.3, 10.6, cloth, **ink_line(INK, 0.9))


def epaulette() -> str:
    """A gold board at the end of the upper shoulder, with a thick fringe around its outer half."""
    center = (SHOULDER_X, EPAULETTE_Y)
    fringe = [polar(2.9, turn, center) for turn in range(-190, 11, 25)]
    outline = "M" + svg.numbers(fringe[0]) + "".join(
        f"A.72 .72 0 0 1 {svg.numbers(point)}" for point in fringe[1:]) + "Z"
    gaps = "".join(svg.polygon_path([polar(1.8, turn, center), polar(2.9, turn, center)], closed=False)
                   for turn in range(-165, -14, 25))
    return (svg.path(outline, GOLD.mid, **ink_line(INK, 0.8))
            + svg.path(gaps, None, stroke=GOLD.shadow, stroke_width=0.45)
            + svg.ellipse(*center, 2, 1.7, GOLD.light, stroke=GOLD.shadow, stroke_width=0.5))


def moustache() -> str:
    """The two white tips that look out from under the peak of the hat."""
    tip = tapered_stroke([(-4.2, -1.4), (-3.3, -3.1), (-3.3, -5), (-4.7, -7)], (2, 2.4, 2.2, 0.4))
    return mirrored_pair(svg.path(svg.smooth_path(tip), ICING.light, **ink_line(INK, 0.7)))


def shako(defs: UnitDefs) -> str:
    """A tall black hat from above: a broad glossy peak in front, a thin gold band around the foot of the
    crown, and the flat top with a gold button."""
    black, sheen = mix(CHOCOLATE.shadow, "#101018", 0.6), mix(palette.TIN.shadow, INK, 0.35)
    center_x = HAT_CENTER[0]
    top = defs.radial("hat-top", HAT_CENTER, HAT_RADIUS - 0.7, (
        (0.7, mix(sheen, black, 0.7)), (0.88, mix(sheen, black, 0.4)), (1, mix(sheen, ICING.mid, 0.15))))
    root, front = center_x + 1, center_x + 9.2
    peak = f"M{root}-4.9C{front}-4.4 {front} 4.4 {root} 4.9Z"
    gloss = f"M{center_x + 5.4}-2.9Q{center_x + 7} 0 {center_x + 5.4} 2.9"
    return (svg.circle(root, 0, HAT_RADIUS + 1.7, INK, opacity=0.3)
            + svg.path(peak, black, **ink_line(INK, 0.8))
            + svg.path(gloss, "none", stroke=mix(sheen, ICING.mid, 0.3), stroke_width=0.8)
            + svg.circle(center_x, 0, HAT_RADIUS, GOLD.mid, **ink_line(INK, 0.9))
            + svg.circle(center_x, 0, HAT_RADIUS - 0.7, top, stroke=INK, stroke_width=0.4)
            + svg.circle(center_x, 0, 1.2, GOLD.mid, stroke=GOLD.shadow, stroke_width=0.5))


def walnut(defs: UnitDefs) -> str:
    """A whole walnut around the origin, its seam along X."""
    shell = Ramp(WOOD.shadow, mix(WOOD.light, GOLD.light, 0.3), mix(WOOD.light, ICING.light, 0.7))
    paint = defs.height_dome("walnut", shell, (0, 0), 3.2)
    wrinkles = "M-1.8-1.3Q-.9-.7 0-1.4T1.8-1.2M-1.2-2.1Q-.3-1.7.6-2.1"
    return (svg.ellipse(0, 0, 3.2, 3, paint, **ink_line(INK, 0.6))
            + svg.path("M-3 0H3", None, stroke=mix(shell.shadow, INK, 0.5), stroke_width=0.6)
            + mirrored_pair(svg.path(wrinkles, "none", stroke=shell.shadow, stroke_width=0.45)))


def walnut_dart(defs: UnitDefs) -> str:
    """The shot: a walnut with a brass point and two red fins."""
    point = symmetric_outline([(14, 0), (4, -5), (4, 0)])
    brass = (svg.polygon(point, GOLD.shadow, **ink_line(INK, 1.2))
             + svg.polygon(symmetric_outline([(13.4, 0), (4, -3.6), (4, 0)]), GOLD.mid)
             + svg.line(5, 0, 11.6, 0, GOLD.light, 1.1))
    fins = mirrored_pair(svg.path("M-8 0-13.4-5.8H-8.6L-4-2Z", RED.mid, **ink_line(INK, 1.2))
                         + svg.line(-11.6, -4.8, -7, -1.6, RED.light, 0.9))
    return fins + brass + svg.use(defs.prefix + "nut", svg.translate(-1) + svg.scale(2.1))


def stage_path(inset: float) -> str:
    """A square with a round notch at each corner."""
    near, far = 1.2 + inset, 34.8 - inset
    radius = 5 + inset
    reach = math.sqrt(radius * radius - inset * inset)
    size = svg.number(radius)
    low, high = svg.number(1.2 + reach), svg.number(34.8 - reach)
    near_text, far_text = svg.number(near), svg.number(far)
    return (f"M{low} {near_text}H{high}A{size} {size} 0 0 0 {far_text} {low}V{high}"
            f"A{size} {size} 0 0 0 {high} {far_text}H{low}A{size} {size} 0 0 0 {near_text} {high}V{low}"
            f"A{size} {size} 0 0 0 {low} {near_text}Z")


def felt_stage() -> str:
    """A square stage of chocolate, laid out with dark green felt inside a thin gold line, and a small gold
    stud in the notch of each corner."""
    own_defs = UnitDefs(WORLD, "sniper")
    pad = chocolate_pad(own_defs, stage_path(0), stage_path(0.7))
    felt = Ramp(mix(FIR.shadow, INK, 0.6), mix(FIR.shadow, INK, 0.4), mix(FIR.shadow, INK, 0.1))
    gold = own_defs.lit_dome("stud", Ramp(mix(GOLD.shadow, INK, 0.2), GOLD.shadow, GOLD.mid), (4.4, 4.4), 1.8)
    stud = own_defs.shape("corner-stud", svg.circle(4.4, 4.4, 1.2, gold, **ink_line(INK, 0.6)))
    studs = "".join(svg.use(stud, svg.translate(*shift))
                    for shift in ((0, 0), (27.2, 0), (0, 27.2), (27.2, 27.2)))
    cloth = svg.path(stage_path(2.7), floor_paint(own_defs, felt), stroke=INK, stroke_width=1.7)
    line = svg.path(stage_path(2.7), "none", stroke=mix(GOLD.shadow, GOLD.mid, 0.45), stroke_width=0.7)
    return own_definitions(own_defs) + pad + cloth + line + studs


# Marzipan Mortar

TUBE_HALF_WIDTH = 7.4
# The tube points a little upward, so from above every circle around it is a flat ellipse, whose upper half
# bows to the rear.
TILT, REAR_TILT = 0.34, 0.6
REAR_END = -7.4
MOUTH = (7.2, 0)
CANDY_BANDS = (-6.4, 2.2)


def marzipan_mortar() -> dict[str, Any]:
    """From above: a short, very thick tube of pale marzipan that lies along the axis, pressed with diamonds
    and held by two red candied bands. A marzipan orange sticks out of its wide, flat mouth. Tube, mouth and
    orange have to survive."""
    defs, color = UnitDefs(WORLD, "cannon"), palette.TOWER_COLORS["cannon"]
    marzipan = Ramp(mix(color, GINGER.shadow, 0.45), mix(ICING.mid, GOLD.light, 0.35),
                    mix(ICING.light, GOLD.light, 0.2))
    cheeks = defs.shape("cheeks", mirrored_pair(chocolate_cheek(defs)))
    tube = defs.shape("tube", marzipan_tube(defs, marzipan))
    fruit = defs.shape("fruit", marzipan_orange(defs))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3.2, "settle": -1.6}[state]
        load = {"rest": svg.use(fruit, svg.translate(MOUTH[0] + 2.9)), "settle": "",
                "discharge": muzzle_flash((8.4, 0), ((0, 6.6), (-34, 6), (-72, 6.4), (-112, 4.6), (-180, 3.4)),
                                          3.4)}[state]
        return svg.use(cheeks) + svg.use(tube, svg.translate(recoil)) + load

    return tower_record(defs, color, almond_mount(color), turret,
                        svg.use(fruit, svg.translate(1.2) + svg.scale(2.45)))


def chocolate_cheek(defs: UnitDefs) -> str:
    """The upper side plate that carries the tube, with a round biscuit as its bolt."""
    milk = Ramp(CHOCOLATE.light, mix(CHOCOLATE.light, GINGER.shadow, 0.5),
                mix(GINGER.shadow, GINGER.mid, 0.5))
    biscuit = defs.height_dome("biscuit", Ramp(GINGER.shadow, GINGER.light, GOLD.light), (-2.4, -9.9), 2)
    return (svg.rect(-9.6, -12.2, 14.4, 6, milk.shadow, 1.6, **ink_line(INK, 0.9))
            + svg.rect(-9, -11.6, 13.2, 5, milk.mid, 1.1, stroke=milk.light, stroke_width=0.4)
            + svg.circle(-2.4, -9.9, 1.8, biscuit, **ink_line(INK, 0.6))
            + svg.path("M-3-9.9h0M-1.8-9.9h0", None, stroke=GINGER.shadow, stroke_width=0.6))


def tube_section(center_x: float, half_width: float = TUBE_HALF_WIDTH, tilt: float = TILT) -> str:
    """The visible half of a circle around the tube, from its upper to its lower side."""
    radii = svg.numbers((half_width * tilt, half_width))
    return f"{svg.numbers((center_x, -half_width))}A{radii} 0 0 0 {svg.numbers((center_x, half_width))}"


def pressed_diamonds() -> str:
    """Lines that wind around the tube in both directions. They lie closer together at its sides."""
    path_data = ""
    for turn in (-1, 1):
        for start_x in range(-18, 18, 4):
            line = []
            for degrees in range(-72, 73, 24):
                angle = math.radians(degrees)
                half_width, rise = TUBE_HALF_WIDTH * math.sin(angle), TUBE_HALF_WIDTH * math.cos(angle)
                left = start_x + 5.6 * turn * angle - TILT * rise
                if 0.6 - rise * REAR_TILT < left - REAR_END < 14:
                    line.append((left, half_width))
            if len(line) > 1:
                path_data += svg.smooth_path(line, closed=False)
    return path_data


def marzipan_tube(defs: UnitDefs, marzipan: Ramp) -> str:
    paint = defs.height_barrel("marzipan", marzipan, TUBE_HALF_WIDTH)
    red = defs.height_barrel("candied", RED, TUBE_HALF_WIDTH)
    grid = outline_shape(defs, "grid", pressed_diamonds())
    body = f"M{tube_section(REAR_END, tilt=REAR_TILT)}H7V-{TUBE_HALF_WIDTH}Z"
    bands = "".join(f"M{tube_section(left, 7.7)}h2A{svg.numbers((7.7 * TILT, 7.7))} 0 0 1 "
                    f"{svg.numbers((left + 2, -7.7))}Z" for left in CANDY_BANDS)
    lip = Ramp(marzipan.mid, marzipan.light, ICING.light)
    return (svg.path(body, paint, **ink_line(INK, 0.9))
            + svg.group(svg.use(grid, svg.translate(0.3), stroke=ICING.light, stroke_width=0.5, opacity=0.8)
                        + svg.use(grid, stroke=mix(marzipan.shadow, marzipan.mid, 0.4), stroke_width=0.5), None,
                        fill="none")
            + svg.path(bands, red, **ink_line(mix(RED.shadow, INK, 0.7), 0.5))
            + svg.ellipse(*MOUTH, 3.4, 9, defs.height_barrel("lip", lip, 9), **ink_line(INK, 0.9))
            + svg.ellipse(*MOUTH, 2.3, 7.2, CHOCOLATE.shadow, stroke=marzipan.shadow, stroke_width=0.5))


def marzipan_orange(defs: UnitDefs) -> str:
    """An orange of colored marzipan around the origin, with one small leaf on its axis."""
    orange = Ramp(mix(RED.shadow, GINGER.shadow, 0.4), mix(GOLD.mid, RED.mid, 0.5),
                  mix(GOLD.light, GOLD.mid, 0.5))
    peel = defs.radial("peel", (0, 0), 4.8, ((0, orange.light), (0.5, orange.mid), (1, orange.shadow)))
    return (svg.circle(0, 0, 4.7, peel, **ink_line(INK, 0.8))
            + svg.path("M2-2.6h0M2 2.6h0M3.4-.9h0M3.4.9h0M.2-3.6h0M.2 3.6h0", None, stroke=orange.shadow,
                       stroke_width=0.6, opacity=0.7)
            + svg.path("M-.6 0C-2-2.1-4.6-2-6 0-4.6 2-2 2.1-.6 0Z", FIR.mid, **ink_line(INK, 0.5))
            + svg.path("M-1.4 0H-5", None, stroke=FIR.light, stroke_width=0.5))


def almond_path(length: float, width: float) -> str:
    """An almond around the origin with its point toward +X."""
    half, side = length / 2, width / 2

    def flank(sign: int) -> str:
        bend = [(half * 0.5, side * 0.9), (-half * 0.1, side * 1.18), (-half * 0.5, side * 0.94)]
        heel = [(-half * 0.86, side * 0.73), (-half, side * 0.4), (-half, 0)]
        return "".join(f"C{svg.numbers(value for point in curve for value in (point[0], point[1] * sign))}"
                       for curve in (bend, heel))

    start = f"M{svg.numbers((half, 0))}"
    return start + flank(-1) + start + flank(1)


def almond_mount(color: str) -> str:
    """A plain chocolate octagon. A blanched almond lies at the middle of each diagonal side."""
    own_defs = UnitDefs(WORLD, "cannon")
    milk = Ramp(CHOCOLATE.light, mix(CHOCOLATE.light, GINGER.shadow, 0.5), GINGER.mid)
    pad = chocolate_pad(own_defs, svg.polygon_path(regular_polygon(MOUNT_CENTER, 17, 8, 22.5)),
                        svg.polygon_path(regular_polygon(MOUNT_CENTER, 16.2, 8, 22.5)), milk)
    floor = svg.polygon(regular_polygon(MOUNT_CENTER, 15.2, 8, 22.5), floor_paint(own_defs, CHOCOLATE),
                        stroke=INK, stroke_width=0.6)
    almond = own_defs.shape("almond", (
        svg.path(almond_path(5.2, 3), color, **ink_line(INK, 0.6))
        + svg.path(almond_path(4.2, 2), ICING.light)))
    almonds = "".join(svg.use(almond, svg.translate(*polar(13.2, turn, MOUNT_CENTER)) + svg.rotate(turn + 90))
                      for turn in (45, 135, 225, 315))
    return own_definitions(own_defs) + pad + floor + almonds


# Jimmie Blaster

HOPPER, HOPPER_RADIUS = (-10, 0), 4.7
# The cone from its narrow end under the hopper to the middle of its rolled rim: place and half width.
CONE_REAR, CONE_FRONT = (-9, 2.2), (7.4, 9.2)
JIMMIES = (RED.mid, GOLD.light, mix(FIR.mid, "#46c06a", 0.5), ICING.light, RED.light)
# Where the five large jimmies end, as directions from the middle of the turret.
FAN = (-41, -21, 0, 21, 41)
# The middle and the turn of the loose jimmies in the hopper. The first half is left after a shot.
HEAP = (((-8.2, 1.8), 35), ((-12, -1.2), 70), ((-9.2, -2.2), 10), ((-11.4, 2), 150), ((-9.9, 0), 110))


def jimmie_blaster() -> dict[str, Any]:
    """From above: a round waffle cone lies on its side and flares toward the front, its narrow end dipped
    into chocolate. Five large jimmies stick out under its rolled rim, and a bowl of jimmies feeds it from
    behind. Cone and jimmies have to survive."""
    defs, color = UnitDefs(WORLD, "shotgunTank"), palette.TOWER_COLORS["shotgunTank"]
    waffle = Ramp(mix(GINGER.shadow, CHOCOLATE.light, 0.15), color, mix(color, GOLD.light, 0.85))
    cone = defs.shape("cone", waffle_cone(defs, waffle) + chocolate_dip())
    rim = defs.shape("rim", rolled_rim(waffle))
    loaded = defs.shape("loaded", painted_jimmies([(polar(11.6, turn), turn) for turn in FAN], 2.4, 2.5))
    left_over, heap = (defs.shape(name, painted_jimmies(places, 0.9, 1.5))
                       for name, places in (("left-over", HEAP[:2]), ("heap", HEAP[2:])))
    hopper = defs.shape("hopper", hopper_bowl() + svg.use(left_over))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3, "settle": -1.5}[state]
        load, filling, burst = svg.use(loaded), svg.use(heap), ""
        if state != "rest":
            load = filling = ""
        if state == "discharge":
            burst = muzzle_flash((9.2, 0), ((0, 5.8), (-36, 5), (-76, 6.6), (-125, 5), (-180, 4)), 3.3) + (
                painted_jimmies([(polar(12.9, turn), turn) for turn in (-64, -39, 39, 64)], 1.3, 2.3))
        return (load + svg.group(svg.use(cone) + svg.use(rim), svg.translate(recoil)) + svg.use(hopper)
                + filling + burst)

    return tower_record(defs, color, caramel_slab(), turret, three_jimmies(color))


def cone_half_width(left: float) -> float:
    (rear_x, rear_half), (front_x, front_half) = CONE_REAR, CONE_FRONT
    return rear_half + (front_half - rear_half) * (left - rear_x) / (front_x - rear_x)


def cone_outline(share: float, front: float = CONE_FRONT[0]) -> list[Point]:
    """The cone from its narrow end to `front`, with `share` of its width."""
    return symmetric_outline([(front, -share * cone_half_width(front)), (CONE_REAR[0], -share * CONE_REAR[1])])


def waffle_lines() -> str:
    """Ridges that wind around the cone in both directions. They spread toward the front and lie closer
    together at its sides, which is what makes it look round."""
    path_data = ""
    for turn in (-1, 1):
        for start_degrees in range(-208, 209, 52):
            line = []
            for step in range(7):
                left = CONE_REAR[0] + 3 + (CONE_FRONT[0] - CONE_REAR[0] - 3) * step / 6
                degrees = start_degrees + turn * 21 * step
                if abs(degrees) < 82:
                    line.append((left, cone_half_width(left) * math.sin(math.radians(degrees))))
            if len(line) > 1:
                path_data += svg.smooth_path(line, closed=False)
    return path_data


def waffle_cone(defs: UnitDefs, waffle: Ramp) -> str:
    """The baked cone: dark flanks and a light band along its top, which narrow toward the rear with it."""
    grid = defs.shape("grid", svg.path(waffle_lines(), None, digits=1))
    bands = "".join(svg.polygon(cone_outline(share), paint) for share, paint in (
        (0.92, mix(waffle.shadow, waffle.mid, 0.5)), (0.8, waffle.mid),
        (0.62, mix(waffle.mid, waffle.light, 0.5)), (0.42, waffle.light)))
    return (svg.polygon(cone_outline(1), waffle.shadow, **ink_line(INK, 0.9)) + bands
            + svg.group(svg.use(grid, svg.translate(0.45), stroke=ICING.light, stroke_width=0.5, opacity=0.6)
                        + svg.use(grid, stroke=mix(waffle.shadow, waffle.mid, 0.25), stroke_width=0.8), None,
                        fill="none"))


def chocolate_dip() -> str:
    """The coat of chocolate over the narrow half of the cone, which ends in thick drops."""
    edge = [(-3.4, -cone_half_width(-3.4)), (-2.2, -2.9), (-2.8, -1.5), (-1.2, 0)]
    coat = symmetric_outline([(CONE_REAR[0], 0), (CONE_REAR[0], -CONE_REAR[1]), *edge][::-1])
    gloss = symmetric_outline([(-2.2, 0), (-3, -0.7), (-6, -0.7)])
    milk = mix(CHOCOLATE.light, GINGER.shadow, 0.35)
    return (svg.path(svg.smooth_path(coat, tension=0.7), milk, **ink_line(INK, 0.6))
            + svg.path(svg.smooth_path(gloss), mix(milk, GINGER.light, 0.5)))


def rolled_rim(waffle: Ramp) -> str:
    """The thick rolled edge across the whole front, and before it the dark slot of the mouth."""
    roll = "M6.8-9.6Q8.4 0 6.8 9.6"
    layers = ((INK, 4.4), (waffle.shadow, 2.8), (mix(waffle.mid, waffle.light, 0.5), 2.1),
              (mix(waffle.light, ICING.light, 0.5), 0.9))
    notches = mirrored_pair(svg.path("M6.3-7l1.6.6M6.7-3.2l1.6.5", None, stroke=waffle.shadow,
                                     stroke_width=0.6))
    return svg.group("".join(svg.path(roll, None, stroke=paint, stroke_width=width) for paint, width in layers),
                     None, fill="none") + notches


def hopper_bowl() -> str:
    """A round bowl of white sugar from above."""
    return (svg.circle(*HOPPER, HOPPER_RADIUS, ICING.mid, **ink_line(INK, 0.9))
            + svg.circle(*HOPPER, HOPPER_RADIUS - 0.4, "none", stroke=ICING.light, stroke_width=0.6)
            + svg.circle(*HOPPER, HOPPER_RADIUS - 1.2, CHOCOLATE.mid, stroke=ICING.shadow, stroke_width=0.5))


def painted_jimmies(places: Sequence[tuple[Point, float]], reach: float, width: float) -> str:
    """Round sticks of sugar, each given by its middle and its turn. They take the colors in order."""
    markup = ""
    for index, (center, turn) in enumerate(places):
        stick = svg.polygon_path([polar(reach, turn, center), polar(reach, turn + 180, center)], closed=False)
        paint = JIMMIES[index % len(JIMMIES)]
        markup += (svg.path(stick, None, stroke=INK, stroke_width=width + 1.2)
                   + svg.path(stick, None, stroke=paint, stroke_width=width)
                   + svg.path(stick, None, stroke=mix(paint, "#ffffff", 0.5), stroke_width=width * 0.3))
    return markup


def three_jimmies(color: str) -> str:
    """The shot: a gold jimmy ahead of a red and a green one, each round and glossy."""
    markup = ""
    for center_x, center_y, paint, foot in ((-5.4, -6.2, RED.mid, RED.shadow), (4.6, 0, color, GOLD.shadow),
                                            (-5.4, 6.2, JIMMIES[2], FIR.shadow)):
        layers = ((INK, 8.8, 4), (foot, 6.6, 4), (paint, 4.8, 4), (mix(paint, "#ffffff", 0.6), 1.2, 3))
        markup += "".join(svg.line(center_x - reach, center_y, center_x + reach, center_y, tone, width)
                          for tone, width, reach in layers)
    return markup


def caramel_slab() -> str:
    """A thick slab of chocolate around a sunken floor of dark caramel."""
    own_defs = UnitDefs(WORLD, "shotgunTank")
    caramel = Ramp(mix(CHOCOLATE.light, GINGER.shadow, 0.15), mix(CHOCOLATE.light, GINGER.shadow, 0.45),
                   mix(CHOCOLATE.light, GINGER.shadow, 0.8))
    wall = own_defs.linear("floor-wall", (6, 6), (30, 30), ((0, CHOCOLATE.shadow), (0.5, caramel.shadow),
                                                            (1, GINGER.mid)))
    slab = (chocolate_pad(own_defs, rounded_square(1.2, 9), rounded_square(2.6, 8))
            + svg.path(rounded_square(4.4, 6.8), wall, stroke=INK, stroke_width=0.6)
            + svg.path(rounded_square(5.3, 6), floor_paint(own_defs, caramel)))
    return own_definitions(own_defs) + slab


def rounded_square(inset: float, radius: float) -> str:
    low, high, size = svg.number(inset + radius), svg.number(36 - inset - radius), svg.number(radius)
    near, far = svg.number(inset), svg.number(36 - inset)
    return (f"M{low} {near}H{high}A{size} {size} 0 0 1 {far} {low}V{high}A{size} {size} 0 0 1 {high} {far}"
            f"H{low}A{size} {size} 0 0 1 {near} {high}V{low}A{size} {size} 0 0 1 {low} {near}Z")
