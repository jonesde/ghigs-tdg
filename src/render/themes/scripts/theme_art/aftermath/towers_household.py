"""Towers made of things from the house and the garden: a tennis ball gun, a freezer and a hat."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import tower_record
from ..outline import polar, seeded_random, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .towers_parts import (FADED_RED, FLASH, INK, MOUNT_CENTER, RUBBER, STEEL, TREAD, WORLD,
                           layered_line, muzzle_flash, raised_bar, raised_plate, round_pad,
                           shiny_barrel, steel_pad)

ICE = Ramp("#1d6590", palette.TOWER_COLORS["ice"], "#cdf2ff")
ENAMEL = Ramp("#7a838a", "#a4acb1", "#c3c9cc")
DRAB = Ramp("#4b4430", "#6f6547", "#9a8f68")
FELT = Ramp("#7c8c28", "#c4d340", "#f0f6a0")
OILED_WOOD = Ramp(mix(palette.SCRAP_WOOD.shadow, INK, 0.45),
                  mix(palette.SCRAP_WOOD.shadow, palette.SCRAP_WOOD.mid, 0.6), palette.SCRAP_WOOD.mid)


def pallet_on_wheels(defs: UnitDefs) -> str:
    """A pallet of oiled planks on four old tires. The tires stand upright under the corners and stick out
    at both sides, which gives this mount its outline of a cart."""
    tread = defs.linear("tread", (0, 0.7), (0, 3.1), (
        (0, TREAD.light), (0.25, TREAD.mid), (0.5, TREAD.mid), (0.6, TREAD.shadow), (1, TREAD.shadow)),
        spread="repeat")
    shade = defs.linear("shade", (0, 0), (8, 0), (
        (0, INK, 0.55), (0.35, INK, 0), (0.5, INK, 0), (1, INK, 0.7)))
    tire = defs.shape("tire", (
        svg.rect(0, 0, 8, 11, tread, 2.4, **ink_line(INK, 0.9)) + svg.rect(0, 0, 8, 11, shade, 2.4)))
    tires = "".join(svg.use(tire, svg.translate(column, row)) for row in (3.6, 21.4)
                    for column in (1.6, 26.4))
    corners: list[Point] = [(8.4, 4), (27.6, 4), (30, 6.4), (30, 29.6), (27.6, 32), (8.4, 32), (6, 29.6),
                            (6, 6.4)]
    wood = OILED_WOOD
    boards = defs.linear("boards", (0, 6.4), (0, 11.04), (
        (0, wood.light), (0.09, wood.light), (0.14, wood.mid), (0.8, mix(wood.mid, wood.shadow, 0.6)),
        (0.88, wood.shadow), (0.89, INK), (1, INK)), spread="repeat")
    nails = "".join(f"M{column} {svg.number(8.4 + 4.64 * row)}h0" for row in range(5)
                    for column in (10, 26))
    return (tires + steel_pad(defs, corners) + svg.rect(8.2, 6.2, 19.6, 23.4, boards, 0.6)
            + layered_line(nails, (INK, 1.2), (STEEL.mid, 0.7)))


def ten_miss_blaster() -> dict[str, Any]:
    """From above: a round basket with seven big tennis balls behind a fat copper pipe, the next ball in a
    slot of the pipe and one more looking out of the muzzle. The yellow-green cluster and the bright pipe
    have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "basic")
    copper = Ramp(palette.COPPER.shadow, mix(palette.COPPER.mid, palette.COPPER.light, 0.45),
                  mix(palette.COPPER.light, palette.BONE.light, 0.4))
    mount = pallet_on_wheels(defs)
    basket: Point = (-6.2, 0)

    felt = defs.radial("felt", (0, 0), 2.6, (
        (0, FELT.light), (0.3, mix(FELT.light, FELT.mid, 0.6)), (0.7, FELT.mid), (1, FELT.shadow)))
    ball = defs.shape("ball", (
        svg.circle(0, 0, 2.5, felt, **ink_line(INK, 0.5))
        + svg.path("M.9-2.2Q-.6 0 .9 2.2", "none", stroke="#fff", stroke_width=0.55)))
    pipe = shiny_barrel(defs, "pipe", copper, 4.6, "#fff")
    flange = shiny_barrel(defs, "flange", copper, 5.6, "#fff")
    barrel = defs.shape("barrel", (
        raised_bar(-2, 11.6, 4.3, pipe, copper.light, 0.3, contact=0.8)
        + svg.path("M9-3.8V3.8", "none", stroke=copper.shadow, stroke_width=0.4)
        + svg.rect(2.4, -2.9, 5.9, 5.8, INK, 2.9, stroke=copper.light, stroke_width=0.4)
        + raised_bar(9.8, 12.4, 5.3, flange, copper.light, 0.8)))
    ring = defs.shape("ring", (
        svg.circle(0, 0, 9.5, INK, opacity=0.35) + svg.circle(0, 0, 9.4, INK)
        + svg.circle(0, 0, 7.85, "none", stroke=palette.COPPER.mid, stroke_width=1.4)
        + svg.circle(0, 0, 8.1, "none", stroke=copper.light, stroke_width=0.6)
        + svg.circle(0, 0, 7.9, "none", stroke=STEEL.light, stroke_width=1.8,
                     stroke_dasharray="0.7 2.055", stroke_linecap="butt", transform=svg.rotate(-2.5))))

    places = [((0, 0), 180), *((polar(4.95, 60 * index), 60 * index) for index in range(6))]

    def cluster(missing: int | None) -> str:
        balls = "".join(svg.use(ball, svg.translate(*place) + svg.rotate(turn))
                        for index, (place, turn) in enumerate(places) if index != missing)
        return svg.group(svg.use(ring) + balls, svg.translate(*basket))

    def turret(state: str) -> str:
        if state == "rest":
            return (svg.use(ball, svg.translate(12.6)) + svg.use(barrel)
                    + svg.use(ball, svg.translate(5.4)) + cluster(None))
        if state == "settle":
            return svg.use(barrel, svg.translate(-1.8)) + cluster(1)
        burst = muzzle_flash([(15.2, 0), (12, -1.5), (13.6, -4.8), (10.6, -3.8), (9.8, -7), (6.4, -5)],
                             9.2)
        return burst + svg.use(barrel, svg.translate(-3.6)) + cluster(None)

    # Two seams face each other, as on every tennis ball. The rim is a ring of short hairs.
    shot = (svg.circle(0, 0, 13, INK) + svg.circle(0, 0, 10.3, "none", stroke=FELT.mid, stroke_width=1.9,
                                                   stroke_dasharray="1.5 0.35", stroke_linecap="butt")
            + svg.circle(0, 0, 2.55, felt, transform=svg.scale(4.2))
            + svg.path("M-8.2-6.2Q-1.4 0-8.2 6.2M8.2-6.2Q1.4 0 8.2 6.2", "none", stroke="#fff",
                       stroke_width=1.9))
    return tower_record(defs, palette.TOWER_COLORS["basic"], mount, turret, shot)


def teardrop(radius: float, length: float) -> str:
    """A drop around the origin whose point trails behind it on the X axis."""
    to_head = (-0.62 * length, -0.05 * radius, -0.8 * radius, -radius, 0, -radius)
    to_point = (-0.8 * radius, radius, -0.62 * length, 0.05 * radius, -length, 0)
    return (f"M{svg.number(-length)} 0C{svg.numbers(to_head)}"
            f"A{svg.numbers((radius, radius))} 0 0 1 0 {svg.number(radius)}C{svg.numbers(to_point)}Z")


def frozen_drain_pan(defs: UnitDefs) -> str:
    """A round steel pan with a dark river frozen in it. In one place the water froze on its way over the
    rim, and those three icicles break the round outline of this mount."""
    light, dark = "", ""
    for turn, reach, width in ((150, 16.2, 8), (180, 16.2, 8), (165, 17.5, 10)):
        tip, ridge = polar(reach, turn, MOUNT_CENTER), polar(10.6, turn, MOUNT_CENTER)
        # Each icicle has two facets. The light one looks to the north-west.
        lit_side = 1 if math.sin(math.radians(225 - turn)) > 0 else -1
        light += svg.polygon_path([tip, ridge, polar(11.2, turn + lit_side * width, MOUNT_CENTER)])
        dark += svg.polygon_path([tip, ridge, polar(11.2, turn - lit_side * width, MOUNT_CENTER)])
    water = defs.radial("water", (15, 15), 14, (
        (0, mix(ICE.shadow, INK, 0.15)), (0.6, mix(ICE.shadow, INK, 0.5)),
        (1, mix(ICE.shadow, INK, 0.75))))
    cracks = ("M9 13.4 12 14.8 13.6 12.2M12 14.8 11.2 18.6M27.2 21 24 20.8 22.6 24.4 23.8 26.4"
              "M22.6 24.4 19.4 25.6")
    bolts = "".join(f"M{svg.numbers(polar(13.4, turn, MOUNT_CENTER))}h0" for turn in (45, 135, 225, 315))
    return (round_pad(defs, MOUNT_CENTER, 15.3)
            + layered_line(bolts, (INK, 2.4), (STEEL.mid, 1.4), (palette.STEEL_HIGHLIGHT, 0.6))
            + svg.path(light + dark, INK, stroke=INK, stroke_width=1.6)
            + svg.path(light, mix(ICE.mid, ICE.light, 0.5)) + svg.path(dark, mix(ICE.shadow, ICE.mid, 0.5))
            + svg.circle(*MOUNT_CENTER, 11.8, water, stroke=mix(ICE.mid, STEEL.light, 0.4), stroke_width=0.7)
            + svg.path(cracks, "none", stroke=mix(ICE.shadow, ICE.mid, 0.6), stroke_width=0.4))


def cryo_me_a_river() -> dict[str, Any]:
    """From above: a big chrome shower head that widens to the front, two blue tear-shaped tanks beside
    its neck and a small gray compressor with a fan behind it. The two blue tears and the bright wide
    front have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "ice")
    mount = frozen_drain_pan(defs)

    blue = Ramp(mix(ICE.shadow, INK, 0.1), mix(ICE.mid, ICE.shadow, 0.12), "#d9f5ff")
    drop = teardrop(4.2, 13.4)
    metal = defs.linear("tank", (0, -4.2), (0, 4.2), (
        (0, blue.shadow), (0.3, blue.mid), (0.7, blue.mid), (1, blue.shadow)))
    tank = defs.shape("tank-shape", (
        svg.path(drop, metal, **ink_line(INK, 0.9))
        + svg.path(drop, "none", stroke=blue.mid, stroke_width=0.6)
        + svg.path("M-9 0Q-3-1.3 1.6-1 2.4 0 1.6 1-3 1.3-9 0Z", blue.light)))
    tanks = defs.shape("tanks", layered_line("M-1.4-9V9", (INK, 4), (STEEL.mid, 2.2)) + "".join(
        svg.use(tank, svg.translate(1, side * 9.3) + svg.rotate(side * 7)) for side in (-1, 1)))

    middle = -8.2
    enamel = defs.radial("enamel", (middle, 0), 7.4, (
        (0.5, ENAMEL.light), (0.8, ENAMEL.mid), (1, ENAMEL.shadow)))
    compressor = defs.shape("compressor", (
        raised_plate([(-3.6, -4.7), (-3.6, 4.7), (-12.9, 4.7), (-12.9, -4.7)], enamel,
                     palette.STEEL_HIGHLIGHT, 1.4)
        + svg.circle(middle, 0, 3.9, INK, stroke=STEEL.mid, stroke_width=0.6)))
    blade = "M0-.6Q-1.6-1.8-1.3-3.2 0-3.7 1.3-3.2 1-1.8 0-.6Z"
    blades = "".join(svg.path(blade, STEEL.light, transform=svg.rotate(30 + 60 * index))
                     for index in range(6))
    fan = defs.shape("fan", blades + svg.circle(0, 0, 1, palette.STEEL_HIGHLIGHT, stroke=INK,
                                                stroke_width=0.5))

    dome = "M.6-2.1Q4.4-2.6 7-4.8T10.4-7.3Q12.9-4 12.9 0T10.4 7.3Q9.4 7 7 4.8T.6 2.1Z"
    area = defs.clip("dome-area", svg.path(dome, None))
    chrome = defs.radial("chrome", (-3, 0), 16, (
        (0.2, STEEL.mid), (0.45, STEEL.light), (0.75, palette.STEEL_HIGHLIGHT), (0.92, STEEL.mid)))
    dark_bands = mirrored_pair(svg.path("M-3 0 14-3.6 13-6.4ZM-2.4-1.4 8-9 11-8.2Z", "#4f5860"))
    shower_head = defs.shape("shower-head", (
        layered_line("M-5 0H2", (INK, 5.4), (palette.COPPER.mid, 4), (palette.COPPER.light, 1.2))
        + svg.path(dome, INK, stroke=INK, stroke_width=1.8)
        + svg.group(svg.rect(0, -7.4, 13, 14.8, chrome) + dark_bands
                    + svg.path("M-3 0 14-1.8V1.8Z", "#fff"), None, clip_path=area)
        + layered_line("M10.6-6.7Q12.6-3.8 12.6 0T10.6 6.7", (INK, 3.4), (STEEL.light, 1.9),
                       ("#fff", 0.8))))
    droplet = teardrop(0.95, 2.6)
    droplets = defs.shape("droplets", "".join(
        svg.path(droplet, ICE.light, transform=svg.translate(*place) + svg.rotate(turn),
                 **ink_line(INK, 0.5))
        for place, turn in (((14.35, 0), 0), ((13.6, -4), -14), ((13.6, 4), 14))))

    def turret(state: str) -> str:
        recoil, spin = {"rest": (-0.7, 0), "discharge": (-5, 30), "settle": (-2.8, 15)}[state]
        spray = svg.use(droplets) if state == "rest" else ""
        if state == "discharge":
            spray = muzzle_flash([(15.2, 0), (12.6, -1.5), (14.4, -4.6), (11.4, -4), (11.4, -8.6),
                                  (7, -6.6)], 8.8, Ramp(ICE.mid, ICE.light, "#fff"))
        return (svg.use(tanks) + spray + svg.use(shower_head, svg.translate(recoil))
                + svg.use(compressor) + svg.use(fan, svg.translate(middle) + svg.rotate(spin)))

    glaze = defs.radial("glaze", (1.4, 0), 14, (
        (0, "#fff"), (0.3, ICE.light), (0.7, ICE.mid), (1, ICE.shadow)))
    specks = "M-8.4-6.4h0M-8.4 6.4h0M-3-9.6h0M-3 9.6h0"
    shot = (svg.path(teardrop(7.6, 18.4), ICE.light, transform=svg.translate(5.4), **ink_line(INK, 2))
            + svg.path(teardrop(6.2, 14.4), glaze, transform=svg.translate(5.4))
            + svg.path("M8.9-3.4Q10.8 0 8.9 3.4", "none", stroke="#fff", stroke_width=1.5)
            + svg.path(specks, "none", stroke="#fff", stroke_width=1.8))
    return tower_record(defs, palette.TOWER_COLORS["ice"], mount, turret, shot)


def battery_tray(defs: UnitDefs) -> str:
    """Four car batteries on a tray, with a red and a black clamp on each and dark copper cables that run
    to the middle. The gaps between the batteries cut into the outline of this mount from all sides."""
    corners: list[Point] = []
    side_corners = ((-16.4, -13.8), (-13.8, -16.4), (-2.7, -16.4), (-2.7, -13.4), (2.7, -13.4),
                    (2.7, -16.4))
    for turn in range(4):
        for point_x, point_y in side_corners:
            for _ in range(turn):
                point_x, point_y = -point_y, point_x
            corners.append((18 + point_x, 18 + point_y))
    case = Ramp(RUBBER.shadow, mix(RUBBER.mid, STEEL.mid, 0.2), mix(STEEL.mid, STEEL.light, 0.1))
    lid = defs.linear("lid", (3, 3), (16, 16), ((0, case.light), (0.3, case.mid), (1, case.shadow)))
    battery = defs.shape("battery", (
        svg.rect(3.3, 3.3, 11.6, 11.6, lid, 1.2, **ink_line(INK, 0.6))
        + svg.rect(3.9, 3.9, 10.4, 10.4, "none", 0.8, stroke=STEEL.mid, stroke_width=0.35)))
    batteries = "".join(svg.use(battery, svg.translate(column, row)) for column in (0, 17.8)
                        for row in (0, 17.8))
    red_poles = "M6.6 6.6h0M29.4 6.6h0M6.6 29.4h0M29.4 29.4h0"
    black_poles = "M12 6.2h0M24 6.2h0M12 29.8h0M24 29.8h0"
    cables = "M6.6 6.6Q12 8 18 18M29.4 6.6Q27 12 18 18M6.6 29.4Q9 24 18 18M29.4 29.4Q24 28 18 18"
    return (steel_pad(defs, corners) + batteries
            + layered_line(cables, (INK, 1.9), (mix(palette.COPPER.shadow, INK, 0.15), 1))
            + layered_line(black_poles, (STEEL.mid, 2.8), (INK, 2.2), (STEEL.mid, 0.8))
            + layered_line(red_poles, (INK, 4.4), (FADED_RED.mid, 3), (FADED_RED.light, 1.1)))


def between(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def tesla_foil_hat() -> dict[str, Any]:
    """From above: somebody in a drab coat wears a cone of crumpled tin foil whose long folds run from
    the tip down to a wide brim. A small copper coil sits on the tip, and two long rabbit-ear antennas
    with forked ends stick out in front. The bright crown on the gray brim and the wide fork have to
    survive at 24 pixels."""
    defs = UnitDefs(WORLD, "lightning")
    mount = battery_tray(defs)
    yellow, copper = palette.TOWER_COLORS["lightning"], palette.COPPER
    middle, tip = (-4, 0), (-5.6, 0)
    glint, bright, gray, dark = "#dfe7ea", "#c4ced4", "#a2aeb6", "#84919b"

    # The brim: twelve facets around the crown, in the upper half from the front to the rear. The first
    # and the last one cross the axis. The uneven edge and the dents make it crumpled.
    source = seeded_random("tin foil hat")
    turns = [-15 - 30 * index + source.uniform(-7, 7) for index in range(6)]
    edge = [polar(10.3 if index % 2 else 9.2, turn, middle) for index, turn in enumerate(turns)]
    foot = [polar(5, turn, middle) for turn in turns]
    facets = symmetric_outline([edge[0], foot[0]]), symmetric_outline([edge[5], foot[5]])
    tones = {gray: svg.polygon_path(facets[0]), dark: svg.polygon_path(facets[1]), glint: ""}
    for index, tone in enumerate((dark, gray, None, dark, gray)):
        corners = edge[index], edge[index + 1]
        if tone:
            tones[tone] += svg.polygon_path([*corners, foot[index + 1], foot[index]])
        dent = between(*corners, 0.65 if index % 2 else 0.35)
        tones[glint] += svg.polygon_path([dent, corners[index % 2], between(dent, middle, 0.31)])
    brim = svg.polygon_path(symmetric_outline(edge))
    crumples = defs.mirrored_shape("crumples", "".join(svg.path(path_data, tone)
                                                       for tone, path_data in tones.items()))

    # The crown: unequal triangles from the tip to the foot of the cone. Each has the direction and the
    # length of its first edge, and one tone.
    folds = ((0, 6.35, "#fff"), (14, 6.6, "#8a969f"), (40, 6, "#fff"), (54, 6.5, "#cfd7dc"),
             (80, 6.1, "#6b7882"), (97, 6.6, "#fff"), (122, 6, "#8a969f"), (138, 6.45, "#cfd7dc"),
             (163, 5.9, "#6b7882"))
    hem = [*(polar(reach, -turn, middle) for turn, reach, _tone in folds), (middle[0] - 6.1, 0)]
    cone = svg.polygon_path(symmetric_outline(hem))
    crown = defs.mirrored_shape("crown", "".join(
        svg.polygon([tip, hem[index], hem[index + 1]], tone, stroke=tone, stroke_width=0.15)
        for index, (_turn, _reach, tone) in enumerate(folds)))
    hat = defs.shape("hat", (
        svg.path(brim, "none", stroke=INK, stroke_width=2.6, opacity=0.35)
        + svg.path(brim, bright, **ink_line(INK, 0.9)) + svg.use(crumples)
        + svg.path(brim, "none", stroke="#fff", stroke_width=0.5)
        + svg.path(cone, "none", stroke=INK, stroke_width=2.6, opacity=0.45)
        + svg.path(cone, INK, **ink_line(INK, 0.55)) + svg.use(crown)))
    coil = defs.shape("coil", (
        svg.circle(*tip, 2.1, INK) + svg.circle(*tip, 1.6, "none", stroke=copper.light, stroke_width=0.7)
        + svg.circle(*tip, 0.7, bright, stroke=copper.mid, stroke_width=0.6)))

    cloth = defs.radial("cloth", (-5, 0), 14.4, (
        (0.55, DRAB.shadow), (0.78, DRAB.mid), (0.93, DRAB.light), (1, DRAB.mid)))
    sleeve = svg.smooth_path([(-11.6, 1), (-11.6, -5.8), (-9.8, -10.8), (-6, -13.4), (-1.4, -12.8),
                              (2.6, -9.6), (3.6, -6), (1, -4), (-4, 1)])
    coat = defs.mirrored_shape("coat", svg.path(sleeve, cloth, **ink_line(INK, 0.9)))

    rod, fork, joint = "M0-2.4 8.8-7.5", "M8.8-7.5 12.3-7.2M8.8-7.5 10-10.6", "M8.8-7.5h0"
    antennas = defs.mirrored_shape("antennas", (
        layered_line(rod + fork, (INK, 2.7), (STEEL.light, 1.3), ("#fff", 0.5))
        + layered_line(joint, (INK, 3.7), (palette.HAZARD, 2.3))))
    glow = defs.mirrored_shape("glow", (
        layered_line(fork, (FLASH.shadow, 1.7), (FLASH.mid, 1.2))
        + layered_line(joint, (FLASH.shadow, 2.7), ("#fff", 1.8))))

    def turret(state: str) -> str:
        kick, recoil = {"rest": (0, 0), "discharge": (-0.4, -2.6), "settle": (-0.2, -1.3)}[state]
        markup = (svg.use(coat) + svg.use(hat, svg.translate(kick))
                  + svg.use(antennas, svg.translate(recoil)) + svg.use(coil, svg.translate(kick)))
        if state != "rest":
            markup += svg.use(glow, svg.translate(recoil))
        if state == "discharge":
            bolts = "M6.6-7.4 11-7.2 9.4-4.4M6.6 7.4 11 7.2 9.4 4.4"
            markup += layered_line(bolts, (INK, 3.7), (FLASH.shadow, 2.5), (FLASH.mid, 1.9),
                                   ("#fff", 0.8))
            markup += muzzle_flash([(15.2, 0), (12, -1.6), (13, -4.8), (10.2, -3.6), (8, -6), (7.8, -2.8),
                                    (5, -1.6), (6.4, 0)], 9.8, Ramp(FLASH.shadow, yellow, "#fff"))
        return markup

    return tower_record(defs, yellow, mount, turret)
