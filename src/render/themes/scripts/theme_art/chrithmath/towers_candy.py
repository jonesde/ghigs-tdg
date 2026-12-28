"""Towers made of boiled sugar: the cane coil, the floss cloud and the peppermint rails."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import tower_record
from ..outline import inset_outline, polar, regular_polygon, symmetric_outline, tapered_stroke
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .towers_parts import (INK, MOUNT_CENTER, WORLD, chocolate_pad, chocolate_well, floor_paint, muzzle_flash,
                           outline_shape, own_definitions)

CHOCOLATE, ICING, GOLD = palette.CHOCOLATE, palette.ICING, palette.GOLD
MINT, RED, TIN = palette.MINT_ICE, palette.PEPPERMINT, palette.TIN
WATER_BLUE = palette.ENEMY_COLORS["shielded"]
DEEP_BLUE = palette.REGIONS[2].terrain[3]
# Mint ice shifted toward the blue of cold water, so that it says frost and not peppermint.
ICE = Ramp(mix(MINT.shadow, palette.ENEMY_COLORS["skyhold"], 0.4), mix(MINT.mid, WATER_BLUE, 0.7),
           mix(MINT.light, "#ffffff", 0.4))
GUNMETAL = Ramp(mix(TIN.shadow, INK, 0.72), mix(TIN.shadow, INK, 0.3), TIN.mid)


# Candy Cane Coil

# The upper cane: the middle of its hook, the radius of its center line and half its thickness.
HOOK_CENTER, HOOK_RADIUS, CANE_HALF_WIDTH = (-5, -7.1), 3.9, 2.3
HOOK_TIP = -2.7
STEM_Y = HOOK_CENTER[1] + HOOK_RADIUS
WEDGE_COUNT = 7


def candy_cane_coil() -> dict[str, Any]:
    """From above: two candy canes side by side, their hooks curling outward at the rear, three turns of ice
    around the stems, and one long icicle that grows out of the coil as the muzzle. Striped hooks and icicle
    have to survive."""
    defs, color = UnitDefs(WORLD, "ice"), palette.TOWER_COLORS["ice"]
    canes = defs.mirrored_shape("canes", candy_cane())
    turn = defs.shape("turn", ice_turn(defs))
    icicle = defs.shape("icicle", icicle_muzzle())

    def turret(state: str) -> str:
        pitch = {"rest": 3.2, "discharge": 2.5, "settle": 2.9}[state]
        coil = "".join(svg.use(turn, svg.translate(-2.4 + pitch * index)) for index in range(3))
        tip = {"rest": svg.use(icicle), "settle": svg.use(icicle, svg.scale(0.7, 0.8)),
               "discharge": muzzle_flash((8.9, 0), (
                   (0, 6.2), (-32, 5), (-62, 6.9), (-98, 5), (-135, 5.4), (-180, 4)), 2.6, ICE.mid, DEEP_BLUE,
                                         0.66)}[state]
        return svg.use(canes) + tip + coil

    return tower_record(defs, color, ice_mount(), turret, broken_hook(color))


def hook_wedges(center: Point, inner_radius: float, outer_radius: float, start: float, wedge: float,
                count: int) -> str:
    """Every second one of `count` equal wedges of a bend, from the direction `start` on. All edges point to
    the center of the bend."""
    path_data = ""
    for index in range(0, count, 2):
        first, last = start + wedge * index, start + wedge * (index + 1)
        arcs = [(radius, svg.numbers(polar(radius, near, center)), svg.numbers(polar(radius, far, center)))
                for radius, near, far in ((outer_radius, first, last), (inner_radius, last, first))]
        outer, inner = (f"{begin}A{svg.number(radius)} {svg.number(radius)} 0 0 {sweep} {end}"
                        for sweep, (radius, begin, end) in zip((1, 0), arcs))
        path_data += f"M{outer}L{inner}Z"
    return path_data


def candy_cane() -> str:
    """The upper cane: white sugar with seven even wedges around its hook, and round ends."""
    center_x, center_y = HOOK_CENTER
    size = svg.number(HOOK_RADIUS)
    line = f"M.6 {STEM_Y}H{center_x}A{size} {size} 0 0 1 {center_x} {center_y - HOOK_RADIUS}H{HOOK_TIP}"
    inner, outer = HOOK_RADIUS - CANE_HALF_WIDTH, HOOK_RADIUS + CANE_HALF_WIDTH
    wedges = hook_wedges(HOOK_CENTER, inner, outer, 90, 180 / WEDGE_COUNT, WEDGE_COUNT)
    sides = "".join(f"M{HOOK_TIP} {center_y - radius}H{center_x}A{radius} {radius} 0 0 0 {center_x} "
                    f"{center_y + radius}H1" for radius in (outer - 0.55, inner + 0.55))

    def along(paint: str, width: float, **extra: object) -> str:
        return svg.path(line, None, stroke=paint, stroke_width=width, **extra)

    return svg.group(
        along(INK, 2 * CANE_HALF_WIDTH + 1.8) + along(ICING.light, 2 * CANE_HALF_WIDTH)
        + svg.path(wedges, RED.mid) + svg.path(sides, None, stroke=INK, stroke_width=1.1, opacity=0.2)
        + along("#fff", 0.8, opacity=0.6), None, fill="none")


def ice_turn(defs: UnitDefs) -> str:
    """One thick turn of the coil around both canes, with rime along its top."""
    body = defs.height_barrel("ice", ICE, 7)
    return (svg.rect(-1.1, -6.6, 2.2, 13.2, body, 1.1, **ink_line(INK, 0.5))
            + svg.path("M0-4.8V4.8", None, stroke=ICE.light, stroke_width=0.8))


def icicle_muzzle() -> str:
    """A long pointed icicle along X, as wide at its root as both stems, with a bright ridge."""
    outline = [(15, 0), (11, -2), (7.6, -4.4), (4.4, -5.4), (3, -5.4)]
    ridge = [(13.8, 0), (10.4, -1), (6.6, -2.5), (3, -3.2)]
    side = mix(ICE.mid, WATER_BLUE, 0.6)
    return (svg.path(svg.smooth_path(symmetric_outline(outline), tension=0.6), side, **ink_line(INK, 0.9))
            + svg.path(svg.smooth_path(symmetric_outline(ridge), tension=0.6), "#fff")
            + mirrored_pair(svg.path("M12.4-1 8.4-3.4 5.4-4.7", "none", stroke=ICE.light, stroke_width=0.6)))


def broken_hook(color: str) -> str:
    """The shot: the bend of a cane flies ahead, with a point of ice frozen through it."""
    center, radius, half = (-4.6, 0), 6.8, 3.4
    wedges = hook_wedges(center, radius - half, radius + half, -90, 180 / 5, 5)
    ends = mirrored_pair(svg.rect(-8, -radius - half, 1.7, 2 * half, color))
    sides = "".join(f"M-8-{size}H{center[0]}A{size} {size} 0 0 1 {center[0]} {size}H-8"
                    for size in (radius + half - 0.7, radius - half + 0.7))
    ice = symmetric_outline([(14.6, 0), (4, -4.8), (-6, -2.4), (-13.6, 0)])

    def along(cut: float, paint: str, width: float, **extra: object) -> str:
        line = f"M{cut}-{radius}H{center[0]}A{radius} {radius} 0 0 1 {center[0]} {radius}H{cut}"
        return svg.path(line, "none", stroke=paint, stroke_width=width, stroke_linecap="butt", **extra)

    return (svg.polygon(ice, ICE.mid, **ink_line(INK, 1.2))
            + svg.polygon([(left * 0.9, top * 0.45) for left, top in ice], "#fff")
            + along(-9, INK, 2 * half + 2.4) + along(-8, ICING.light, 2 * half)
            + svg.path(wedges, color) + ends
            + svg.path(sides, "none", stroke=INK, stroke_width=1.4, opacity=0.18, stroke_linecap="butt")
            + along(-8, "#fff", 1.4, opacity=0.5))


def ice_mount() -> str:
    """A chocolate hexagon with one deep pond behind a narrow rim of frost, and a dull crystal at three of
    its corners."""
    own_defs = UnitDefs(WORLD, "ice")
    pad = chocolate_pad(own_defs, svg.polygon_path(regular_polygon(MOUNT_CENTER, 17.2, 6)),
                        svg.polygon_path(regular_polygon(MOUNT_CENTER, 16.4, 6)))
    deep = Ramp(mix(DEEP_BLUE, INK, 0.45), mix(DEEP_BLUE, INK, 0.2), mix(DEEP_BLUE, ICE.shadow, 0.25))
    pond = svg.polygon(regular_polygon(MOUNT_CENTER, 14.4, 6), floor_paint(own_defs, deep),
                       stroke=mix(ICE.shadow, DEEP_BLUE, 0.25), stroke_width=1)
    dull = Ramp(mix(DEEP_BLUE, INK, 0.3), mix(ICE.shadow, DEEP_BLUE, 0.6), mix(ICE.shadow, DEEP_BLUE, 0.15))
    crystals = ""
    for corner in (120, 240, 300):
        tip, root = polar(16.4, corner, MOUNT_CENTER), polar(11.6, corner, MOUNT_CENTER)
        left, right = (polar(13.8, corner + side * 8, MOUNT_CENTER) for side in (-1, 1))
        crystals += (svg.polygon([tip, left, root, right], dull.shadow, **ink_line(INK, 0.6))
                     + svg.polygon([tip, left, root], dull.light) + svg.polygon([tip, right, root], dull.mid))
    return own_definitions(own_defs) + pad + pond + crystals


# Cotton Candy Cloud

# Center and radius of the lobes, from the rear to the smallest in front, in the order in which they lie on
# top of each other. Those off the X axis have a twin on the other side.
FLOSS_LOBES = ((-4, 0, 4.6), (-1.6, -6.7, 6.6), (5.4, -5.2, 5), (3, 0, 5), (9.8, -2.2, 3.4), (11.9, 0, 2.6))
SWIRL_CENTER = (1.8, 0)
# Direction where a strand starts, how far it turns, its share of the way to the edge at both ends, and how
# many degrees of the edge it averages. An outer strand follows the lobes, an inner one is round.
STRANDS = ((172, 236, 0.86, 0.76, 6), (48, 250, 0.7, 0.5, 20), (-78, 150, 0.56, 0.4, 30),
           (-14, 120, 0.86, 0.78, 6), (82, 84, 0.87, 0.85, 6))
BOLT = [(-7.4, 0.5), (4.8, -3.2), (3.7, -0.8), (14.8, -0.5), (2.6, 3.2), (3.7, 0.8)]


def cotton_candy_cloud() -> dict[str, Any]:
    """From above: a pink cloud of spun sugar whose lobes get smaller toward the front, on its striped paper
    cone, which lies flat to the rear. One bolt runs along the axis. Cloud, cone and bolt have to survive."""
    defs, color = UnitDefs(WORLD, "lightning"), palette.TOWER_COLORS["lightning"]
    violet = palette.ENEMY_COLORS["jet"]
    floss = Ramp(mix(mix(RED.mid, violet, 0.5), color, 0.35), color, mix(color, "#ffffff", 0.7))
    cone = defs.shape("cone", paper_cone(defs))
    cloud = defs.shape("cloud", floss_cloud(defs, floss))
    bolt = outline_shape(defs, "bolt", svg.polygon_path(BOLT))
    plum = mix(floss.shadow, INK, 0.75)

    def turret(state: str) -> str:
        lit = state == "discharge"
        spark = (svg.use(bolt, svg.translate(1.4) + svg.scale(0.55) if state == "settle" else None,
                         stroke=plum, stroke_width=2.2)
                 + svg.use(bolt, svg.translate(1.4) + svg.scale(0.55) if state == "settle" else None,
                           fill="#fff" if lit else BOLT_YELLOW))
        flash = muzzle_flash((9.7, 0), ((0, 5.4), (-42, 5), (-85, 6.2), (-130, 4.6), (-180, 5)), 2.8,
                             edge=plum) if lit else ""
        return svg.use(cone) + svg.use(cloud) + spark + flash

    return tower_record(defs, color, floss_pan(defs), turret)


BOLT_YELLOW = mix(GOLD.light, "#fff27a", 0.7)


def cloud_reach(degrees: float) -> float:
    """The distance from the middle of the swirl to the edge of the cloud in one direction."""
    unit_x, unit_y = polar(1, degrees)
    reach = 0.0
    for center_x, center_y, radius in FLOSS_LOBES:
        for side in (1, -1):
            delta_x, delta_y = center_x - SWIRL_CENTER[0], center_y * side - SWIRL_CENTER[1]
            along = delta_x * unit_x + delta_y * unit_y
            under_root = radius * radius - (delta_x * delta_x + delta_y * delta_y - along * along)
            if under_root > 0:
                reach = max(reach, along + math.sqrt(under_root))
    return reach


def swirl_strands() -> str:
    """Long soft strands that wind inward around the cloud and run out thin at both ends."""
    path_data = ""
    for start, length, outer, inner, average in STRANDS:
        points, widths = [], []
        for step in range(11):
            share = step / 10
            degrees = start + length * share
            reach = sum(cloud_reach(degrees + turn) for turn in (-average, 0, average)) / 3
            points.append(polar(reach * (outer + (inner - outer) * share), degrees, SWIRL_CENTER))
            widths.append(0.3 + 1.2 * math.sin(math.pi * share))
        path_data += svg.smooth_path(tapered_stroke(points, widths))
    return path_data


def floss_cloud(defs: UnitDefs, floss: Ramp) -> str:
    """Soft lobes of spun sugar with one swirl of long strands over all of them."""
    lobes = defs.shape("lobes", "".join(
        svg.circle(center_x, center_y, radius, None)
        + (svg.circle(center_x, -center_y, radius, None) if center_y else "")
        for center_x, center_y, radius in FLOSS_LOBES))
    puff = defs.radial("puff", (0, 0), 1, ((0, floss.light), (0.6, floss.mid),
                                           (0.88, mix(floss.mid, floss.shadow, 0.45)),
                                           (1, mix(floss.mid, floss.shadow, 0.8))))
    disc = defs.shape("puff-disc", svg.circle(0, 0, 1, puff))
    heaps = "".join(svg.use(disc, svg.translate(center_x, center_y * side) + svg.scale(radius))
                    for center_x, center_y, radius in FLOSS_LOBES for side in ((1, -1) if center_y else (1,)))
    strands = defs.shape("strands", svg.path(swirl_strands(), None, digits=1))
    ink = mix(INK, floss.shadow, 0.12)
    return (svg.use(lobes, fill=ink, stroke=ink, stroke_width=1.8) + heaps
            + svg.use(strands, stroke=floss.shadow, stroke_width=0.8, opacity=0.5)
            + svg.use(strands, fill=floss.light))


def paper_cone(defs: UnitDefs) -> str:
    """The rolled paper that holds the floss, striped red. It lies flat, its thin end to the rear."""
    paper = defs.height_barrel("paper", ICING, 4.6)
    outline = symmetric_outline([(-6, 0), (-6, -5.2), (-14.9, -1.3), (-14.9, 0)])
    chevrons = "M-14.2-1.6-12.6-2.3-11.4 0-12.6 2.3-14.2 1.6-13 0ZM-11-3-9.4-3.7-8.2 0-9.4 3.7-11 3-9.8 0Z"
    return svg.polygon(outline, paper, **ink_line(INK, 0.9)) + svg.path(chevrons, RED.mid)


def floss_pan(defs: UnitDefs) -> str:
    """The round steel pan of a floss machine: an even tin rim held by four clamps around a dark floor."""
    rim = defs.linear("rim", (5, 5), (31, 31), ((0, TIN.light), (0.5, TIN.mid), (1, TIN.shadow)))
    wall = defs.linear("wall", (6, 6), (30, 30), ((0, INK), (0.5, GUNMETAL.shadow), (1, TIN.shadow)))
    floor = defs.radial("floor", (18, 18), 12.6, (
        (0, GUNMETAL.shadow), (0.75, GUNMETAL.mid), (1, GUNMETAL.shadow)))
    clamp = defs.shape("clamp", svg.rect(13.6, -2.6, 3.9, 5.2, mix(TIN.shadow, INK, 0.25), 1,
                                         **ink_line(INK, 0.7)))
    clamps = "".join(svg.use(clamp, svg.translate(*MOUNT_CENTER) + svg.rotate(turn))
                     for turn in (45, 135, 225, 315))
    return (clamps + svg.circle(*MOUNT_CENTER, 16.2, rim, **ink_line(INK, 0.8))
            + svg.circle(*MOUNT_CENTER, 14.4, wall, stroke=INK, stroke_width=0.6)
            + svg.circle(*MOUNT_CENTER, 12.6, floor))


# Peppermint Railgun

# Deeper than the fir green of felt and leaves, so that the stripes hold against green ground.
PEPPERMINT_GREEN = Ramp("#0f5c36", "#1f8a4c", "#6cc08c")
RAIL_MIDDLE, RAIL_HALF_WIDTH = 3.9, 2.4
RAIL_FRONT, RAIL_REAR = 14.2, -9
MINT_SWIRL_BLADES = 4
MINT_CENTER, MINT_RADIUS = (-8.8, -8.4), 2.9


def peppermint_railgun() -> dict[str, Any]:
    """From above: two long round sticks of white sugar, each with three broad green stripes, and a dark slot
    between them. A chocolate breech closes them behind, with a small swirl mint on each side. The rails and
    the slot have to survive."""
    defs, color = UnitDefs(WORLD, "railgun"), palette.TOWER_COLORS["railgun"]
    rails = defs.mirrored_shape("rails", striped_rail(defs, color))
    mint = defs.shape("mint", swirl_mint(defs))
    breech = defs.shape("breech-block", mirrored_pair(svg.use(mint)) + chocolate_breech(defs))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3.6, "settle": -1.8}[state]
        slot = {"rest": "", "discharge": slot_beam(-5, 10),
                "settle": svg.line(-5, 0, 9, 0, MINT.shadow, 0.9)}[state]
        flash = muzzle_flash((9.3, 0), ((0, 5.8), (-42, 5), (-85, 6.6), (-130, 4.6), (-180, 5)), 2.9,
                             MINT.light, PEPPERMINT_GREEN.shadow, 0.72) if state == "discharge" else ""
        channel = svg.rect(-6, -2.2, 18.6, 4.4, INK, 1)
        return svg.group(channel + svg.use(rails), svg.translate(recoil)) + slot + svg.use(breech) + flash

    return tower_record(defs, color, outrigger_mount(), turret, sharpened_lance(color))


def striped_rail(defs: UnitDefs, color: str) -> str:
    """The upper rail: a round stick of white sugar with green stripes and a cap of icing at its front."""
    low, high = -RAIL_MIDDLE - RAIL_HALF_WIDTH, -RAIL_MIDDLE + RAIL_HALF_WIDTH
    # Darker at both sides of the stick, over sugar and stripes alike.
    round_side = defs.linear("rail-side", (0, low), (0, high), (
        (0, INK, 0.5), (0.25, INK, 0), (0.75, INK, 0), (1, INK, 0.5)))
    length = RAIL_FRONT - RAIL_REAR
    return (svg.rect(RAIL_REAR, low, length, 2 * RAIL_HALF_WIDTH, color, 1.8, **ink_line(INK, 0.9))
            + svg.path(rail_stripes(low, high), PEPPERMINT_GREEN.mid)
            + svg.rect(RAIL_REAR, low, length, 2 * RAIL_HALF_WIDTH, round_side, 1.8)
            + svg.rect(RAIL_REAR, -RAIL_MIDDLE - 0.5, length - 1, 0.8, "#fff", opacity=0.6)
            + svg.rect(RAIL_FRONT - 2.6, low - 0.3, 2.8, 2 * RAIL_HALF_WIDTH + 0.6, ICING.light, 1.3,
                       **ink_line(INK, 0.6)))


def rail_stripes(outer: float, inner: float) -> str:
    """Three broad stripes that wind around the upper rail. Each lies further ahead at its outer end."""
    path_data = ""
    for front in (10.4, 4, -2.4):
        rear = front - 3.2
        path_data += (f"M{front - 1.4:.1f} {inner}Q{front - 0.8:.1f} {-RAIL_MIDDLE} {front + 1.4:.1f} {outer}"
                      f"H{rear + 1.4:.1f}Q{rear - 0.8:.1f} {-RAIL_MIDDLE} {rear - 1.4:.1f} {inner}Z")
    return path_data


def slot_beam(rear: float, front: float) -> str:
    """The charge that fills the slot from the breech to the flash."""
    return "".join(svg.line(rear, 0, front, 0, paint, width) for paint, width in (
        (PEPPERMINT_GREEN.shadow, 4.4), (MINT.mid, 3), ("#fff", 1.7)))


def sharpened_lance(color: str) -> str:
    """The shot: a stick of white sugar with bold green chevrons and a point of mint."""
    outline = symmetric_outline([(14.8, 0), (6, -5.8), (-14, -4.6), (-11.4, 0)])
    chevrons = "".join(svg.polygon_path(symmetric_outline(
        [(tip, 0), (tip - 3, -reach), (tip - 7.4, -reach), (tip - 4.4, 0)]))
        for tip, reach in ((3.4, 5.4), (-5.4, 4.9)))
    return (svg.polygon(outline, color, **ink_line(INK, 1.2)) + svg.path(chevrons, PEPPERMINT_GREEN.mid)
            + svg.polygon(symmetric_outline([(14.8, 0), (6, -5.8), (8, 0)]), MINT.mid)
            + svg.line(-10.4, 0, 12, 0, "#fff", 1.6, opacity=0.8))


def swirl_mint(defs: UnitDefs) -> str:
    """A round mint from above: green blades that turn around the middle, a bright domed top."""
    blades = ""
    for index in range(MINT_SWIRL_BLADES):
        start = 360 * index / MINT_SWIRL_BLADES
        rim_start, rim_end = (polar(MINT_RADIUS, start + turn, MINT_CENTER) for turn in (0, 36))
        turn_out, turn_back = polar(2.4, start - 28, MINT_CENTER), polar(2.6, start + 12, MINT_CENTER)
        blades += (f"M{svg.numbers(MINT_CENTER)}Q{svg.numbers((*turn_out, *rim_start))}"
                   f"L{svg.numbers(rim_end)}Q{svg.numbers((*turn_back, *MINT_CENTER))}Z")
    dome = defs.radial("mint-dome", MINT_CENTER, MINT_RADIUS, ((0, "#fff", 0.6), (0.45, "#fff", 0),
                                                               (0.75, INK, 0), (1, INK, 0.38)))
    return (svg.circle(*MINT_CENTER, MINT_RADIUS, ICING.light, **ink_line(INK, 0.9))
            + svg.path(blades, PEPPERMINT_GREEN.mid) + svg.circle(*MINT_CENTER, MINT_RADIUS, dome))


def chocolate_breech(defs: UnitDefs) -> str:
    """The block of chocolate that closes the rails, with a line of icing along its edge and a gold contact
    on its axis."""
    block = symmetric_outline(
        [(-5.4, 0), (-5.4, -5.7), (-6.3, -6.6), (-11.8, -6.6), (-14.4, -4), (-14.4, 0)])
    paint = defs.height_barrel("breech", Ramp(CHOCOLATE.mid, CHOCOLATE.light,
                                              mix(CHOCOLATE.light, palette.GINGERBREAD.mid, 0.45)), 7)
    icing = svg.polygon_path(inset_outline(block, 1.1))
    return (svg.polygon(block, paint, **ink_line(INK, 0.9))
            + svg.path(icing, "none", stroke=ICING.shadow, stroke_width=0.6)
            + svg.circle(-9.9, 0, 1.4, GOLD.shadow, **ink_line(INK, 0.6))
            + svg.circle(-9.9, 0, 0.8, GOLD.mid))


def outrigger_path(center_radius: float, arm_width: float, foot_distance: float) -> str:
    """A round plate with four arms toward the corners of the tile, each with a round end."""
    half = arm_width / 2
    lean = math.degrees(math.asin(half / center_radius))
    plate_arc, end_arc = (f"A{svg.number(radius)} {svg.number(radius)} 0 0 1 "
                          for radius in (center_radius, half))
    arms = []
    for diagonal in (45, 135, 225, 315):
        end = polar(foot_distance, diagonal, MOUNT_CENTER)
        near_side, far_side = (svg.numbers(polar(half, diagonal + turn, end)) for turn in (-90, 90))
        near_root, far_root = (svg.numbers(polar(center_radius, diagonal + turn, MOUNT_CENTER))
                               for turn in (-lean, lean))
        arms.append((near_root, f"L{near_side}{end_arc}{far_side}L{far_root}"))
    outline = plate_arc.join(root + arm for root, arm in arms)
    return f"M{outline}{plate_arc}{arms[0][0]}Z"


def outrigger_mount() -> str:
    """Arms of milk chocolate in X shape around a round plate, each held by a dull screw."""
    ginger, own_defs = palette.GINGERBREAD, UnitDefs(WORLD, "railgun")
    milk = Ramp(CHOCOLATE.mid, mix(CHOCOLATE.light, ginger.mid, 0.2), mix(CHOCOLATE.light, ginger.mid, 0.5))
    pad = chocolate_pad(own_defs, outrigger_path(14, 8, 17.6), outrigger_path(13.4, 6.8, 17.6), milk)
    dull = Ramp(mix(TIN.shadow, INK, 0.6), mix(TIN.shadow, INK, 0.3), mix(TIN.shadow, INK, 0.05))
    head = own_defs.lit_dome("screw-head", dull, (0, 0), 1.8)
    screw = own_defs.shape("screw", svg.circle(0, 0, 1.7, head, **ink_line(INK, 0.6))
                           + svg.line(-0.9, 0.9, 0.9, -0.9, INK, 0.6))
    screws = "".join(svg.use(screw, svg.translate(*polar(17.8, diagonal, MOUNT_CENTER)))
                     for diagonal in (45, 135, 225, 315))
    well = chocolate_well(own_defs, 12)
    return own_definitions(own_defs) + pad + screws + well
