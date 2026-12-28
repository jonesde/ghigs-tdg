"""The buildings beside the armory. Each one has an outline of its own: a crate with a cartridge, a mast
on four footings, a round furnace with cast bars, a roof on its corner and an eight-sided cage."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, darken, mix
from ..images import tile_image
from ..outline import polar, regular_polygon
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .sites_parts import BONE, INK, RUST, STEEL, WORLD, slab, standing, turned_shadow
from .towers_parts import BRASS, FADED_RED, arc_path, layered_line

COPPER = palette.COPPER


def magazine() -> str:
    """From above: an open steel crate full of upright cartridges, and one cartridge lying across its
    corner, which explains the round heads. The grid of brass dots and the diagonal round have to
    survive at 24 pixels. The round points away from the resting direction of the tower barrels."""
    defs = UnitDefs(WORLD, "site-magazine")
    ground = slab(defs, [(3.2, 9), (4.4, 7), (30.6, 6.4), (32.2, 8), (33.2, 20), (32.6, 21.4), (33.4, 23),
                         (33.2, 31), (31.4, 33), (10, 33.4), (6.8, 31.2), (3, 30.4), (2, 28)],
                  "M29.4 6.8 30.2 11 29 13M2.6 21 5 21.6M27 32.6 27.6 30 30 28.6")

    box = "M6.4 2.6H25.6Q27 2.6 27 4V23.6Q27 25 25.6 25H6.4Q5 25 5 23.6V4Q5 2.6 6.4 2.6Z"
    rim = defs.linear("rim", (5, 3), (27, 25), (
        (0, palette.STEEL_HIGHLIGHT), (0.35, STEEL.light), (0.6, STEEL.mid),
        (1, mix(STEEL.shadow, STEEL.mid, 0.55))))
    well = defs.linear("well", (6, 4), (26, 24), ((0, "#000"), (0.5, INK), (1, "#3a2c22")))
    handles = layered_line("M5 9H2.6V18.6H5M27 9H29.6V18.6H27", (INK, 2.6), (STEEL.light, 1.1))
    rust = ("M5 15.6 6.8 16.8 6.6 20.4 5.8 21 6.8 23.4 10 23.3 12 25H6.4Q5 25 5 23.6Z"
            "M19 2.6 20.4 4.4H25.2V8L27 9.6V4Q27 2.6 25.6 2.6Z")
    crate = (handles + standing(box, rim, 2.2) + svg.path(rust, RUST.mid, opacity=0.85)
             + svg.rect(6.9, 4.5, 18.2, 18.6, well, 0.6, stroke=INK, stroke_width=0.6))

    side = defs.linear("side", (-2.1, -2.1), (2.1, 2.1), (
        (0, BRASS.light), (0.45, BRASS.mid), (1, BRASS.shadow)))
    face = defs.linear("face", (-1.5, -1.5), (1.5, 1.5), ((0, BRASS.mid), (1, BRASS.light)))
    head = defs.shape("head", (
        svg.circle(0, 0, 2.75, side, **ink_line(INK, 0.45))
        + svg.circle(0, 0, 1.95, face, stroke=BRASS.shadow, stroke_width=0.35)
        + svg.circle(0, 0, 0.95, COPPER.shadow, stroke=INK, stroke_width=0.25)))
    heads = "".join(svg.use(head, svg.translate(10.1 + 5.9 * column, 7.9 + 5.9 * row))
                    for row in range(3) for column in range(3) if (row, column) != (0, 2))
    hollow = defs.linear("hollow", (20, 6), (24, 10), ((0.3, "#000"), (1, "#5a4636")))
    empty = svg.circle(21.9, 7.9, 2.6, hollow, stroke=STEEL.shadow, stroke_width=0.5)
    shell = defs.shape("shell", (
        svg.circle(0.8, 1.1, 2.6, "#000", opacity=0.4) + svg.circle(0, 0, 2.2, side, **ink_line(INK, 0.6))
        + svg.circle(0, 0, 1.3, INK)))
    spent = svg.use(shell, svg.translate(6.4, 28.2)) + svg.use(shell, svg.translate(11.2, 30.4))

    case = ("M-11.2-3.1H-9.7L-9.5-2.6H-8.8L-8.4-3 2.6-2.8 4.6-2H7V2H4.6L2.6 2.8-8.4 3-8.8 2.6H-9.5"
            "L-9.7 3.1H-11.2Z")
    bullet = "M6.8-1.9Q10-1.7 11.8-.3 12 0 11.8 .3 10 1.7 6.8 1.9Z"
    brass = defs.linear("brass", (0, -3), (0, 3), (
        (0, BRASS.mid), (0.2, BRASS.light), (0.3, "#fff"), (0.4, BRASS.light), (0.62, BRASS.mid),
        (1, BRASS.shadow)))
    copper = defs.linear("copper", (0, -2), (0, 2), (
        (0, COPPER.mid), (0.3, "#ffe2c0"), (0.5, COPPER.light), (1, COPPER.shadow)))
    whole, place, turn = case + bullet, (24.6, 23.6), svg.rotate(135) + "scale(.95 -.95)"
    cartridge = turned_shadow(whole, place, turn, 1.2) + svg.group(
        svg.path(whole, INK, **ink_line(INK, 0.8)) + svg.path(case, brass) + svg.path(bullet, copper)
        + svg.path("M2.6-2.8V2.8M4.6-2V2M-9.1-2.5V2.5M6.9-1.9V1.9", "none", stroke=BRASS.shadow,
                   stroke_width=0.4), svg.translate(*place) + turn)
    return tile_image(ground + crate + empty + heads + spent + cartridge, defs.markup)


def beacon() -> str:
    """From above: a searchlight on a mast with four red and white lattice legs, which throws one beam to
    each side. The bright lens, the beams and the striped legs have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "site-beacon")
    middle: Point = (18, 18)
    footings: list[Point] = [
        (3, 1.8), (10.6, 1.8), (12.4, 6.4), (23.6, 6.4), (25.4, 1.8), (33, 1.8), (34.2, 3), (34.2, 10.4),
        (29.6, 12.4), (29.6, 23.6), (34.2, 25.4), (34.2, 31), (31.6, 31.6), (31, 34), (25.4, 34.2),
        (23.6, 29.6), (12.4, 29.6), (10.6, 34.2), (3, 34.2), (1.8, 33), (1.8, 25.4), (6.4, 23.6),
        (6.4, 12.4), (1.8, 10.6), (1.8, 3)]
    ground = slab(defs, footings, "M2.2 7.4 5 8M26 33.6 27 31M33.8 27.4 31.6 28.6 31 27.4", height=1.5)

    leg = defs.shape("leg", (
        svg.path("M-19.4-3.2H-16.6V3.2H-19.4Z", STEEL.mid, **ink_line(INK, 0.6))
        + svg.path("M-17.8-2.6-6-1.6V1.6L-17.8 2.6Z", INK)
        + layered_line("M-15.6 2-12.6-1.8M-12.2 1.8-9.6-1.4", (STEEL.mid, 0.7))
        + layered_line("M-17.4-2.3-6-1.5M-17.4 2.3-6 1.5", (INK, 2.8), (FADED_RED.mid, 1.7))
        + svg.path("M-15.4-2.2-12.7-2M-15.4 2.2-12.7 2", "none", stroke=BONE.light, stroke_width=1.7,
                   stroke_linecap="butt")))
    mast = (svg.path("M6 6 30 30M30 6 6 30", "none", stroke="#000", stroke_width=4, opacity=0.35,
                     transform=svg.translate(1.4, 1.8))
            + "".join(svg.use(leg, svg.translate(*middle) + svg.rotate(turn))
                      for turn in (45, 135, 225, 315)))
    halo = defs.radial("halo", middle, 14.4, ((0.6, "#ffe06a", 0.75), (1, "#ffd84d", 0)))
    edge = defs.radial("edge", middle, 17.6, ((0.5, "#f0a820"), (0.8, "#f0a820", 0.8), (1, "#f0a820", 0)))
    core = defs.radial("core", middle, 17.6, ((0.5, "#fff"), (0.8, "#fff6c8", 0.9), (1, "#ffe06a", 0)))
    beams = "".join(
        svg.polygon([(18, 18 - near), (end, 18 - far), (end, 18 + far), (18, 18 + near)], paint)
        for paint, near, far in ((edge, 3, 6), (core, 1.8, 4.4)) for end in (0.4, 35.6))

    chrome = defs.linear("chrome", (11, 11), (25, 25), (
        (0, "#fff"), (0.3, palette.STEEL_HIGHLIGHT), (0.5, STEEL.mid), (0.62, STEEL.shadow),
        (0.8, STEEL.mid), (1, STEEL.light)))
    amber = mix(palette.HAZARD, COPPER.mid, 0.45)
    glass = defs.radial("glass", (16.6, 16.4), 9.6, (
        (0, "#fff"), (0.3, "#fff"), (0.55, "#fff0b8"), (0.8, "#f9d45c"), (1, amber)))
    patch = svg.group(
        svg.rect(-3, -1.9, 6, 3.8, RUST.mid, 0.4, **ink_line(INK, 0.6))
        + layered_line("M-1.9 0h0M1.9 0h0", (INK, 1.5), (RUST.light, 0.8)),
        svg.translate(*polar(8.2, 62, middle)) + svg.rotate(-28))
    lamp = (svg.circle(20.4, 21.2, 9, "#000", opacity=0.4)
            + svg.circle(*middle, 9.1, chrome, **ink_line(INK, 0.9))
            + svg.circle(*middle, 7.4, glass, stroke=INK, stroke_width=0.7)
            + svg.path("M14.4 12.2V23.8M18 11.2V24.8M21.6 12.2V23.8", "none", stroke=amber,
                       stroke_width=0.6, opacity=0.8)
            + svg.path(arc_path(middle, 6.3, 6.3, 190, 250), "none", stroke="#fff", stroke_width=1.1)
            + patch)
    return tile_image(ground + svg.circle(*middle, 14.4, halo) + mast + beams + lamp, defs.markup)


def foundry() -> str:
    """From above: a round brick furnace in an iron hoop, open and full of molten metal in which a gear
    melts, and two cast ingots, one still hot. The bowl with the gear and the ingots have to survive at 24
    pixels, also without the glow."""
    defs = UnitDefs(WORLD, "site-foundry")
    ground = slab(defs, [(5, 9), (28, 5.4), (32.8, 8.4), (32.4, 17), (33.8, 19), (33.8, 32),
                         (32, 34), (9, 34), (7.6, 31.8), (4, 31.6), (2.4, 29)],
                  "M29.6 6.4 28.8 10 30.8 12.4M2.8 27.6 5.6 28.4")
    middle: Point = (15.4, 14.4)
    clay = Ramp("#64291b", "#a24a2c", "#d98a5e")
    brick = defs.linear("brick", (6, 5), (25, 24), ((0, clay.light), (0.45, clay.mid), (1, clay.shadow)))
    joints = arc_path(middle, 9.5, 9.5, 0, 359)
    for index in range(14):
        for inner, outer, shift in ((8, 9.5, 0), (9.5, 11, 0.5)):
            turn = 360 * (index + shift) / 14
            ends = polar(inner, turn, middle), polar(outer, turn, middle)
            joints += svg.polygon_path(ends, closed=False)
    hoop = defs.linear("hoop", (6, 5), (25, 24), (
        (0, palette.STEEL_HIGHLIGHT), (0.3, STEEL.light), (0.6, STEEL.mid), (1, STEEL.shadow)))
    metal = defs.radial("metal", (17, 17), 9, (
        (0, "#fff8cc"), (0.45, "#ffdf70"), (0.8, "#ffb040"), (1, "#f58a28")))
    # Pieces of skin on the metal: distance from the middle and angle of each corner.
    crust = "".join(svg.polygon_path([polar(distance, turn, middle) for distance, turn in piece])
                    for piece in (
        ((7, 128), (7, 150), (7, 168), (5, 172), (4.2, 150), (5.2, 132)),
        ((7, 182), (7, 204), (5.4, 200), (5.2, 186)),
        ((7, 28), (7, 50), (7, 78), (5.6, 76), (4.6, 54), (5.2, 36))))
    furnace = (svg.circle(middle[0] + 1.6, middle[1] + 2.1, 12.6, "#000", opacity=0.35)
               + svg.circle(*middle, 12.4, hoop, **ink_line(INK, 0.8))
               + svg.path(arc_path(middle, 11.7, 11.7, 188, 226), "none", stroke=RUST.mid, stroke_width=1.2)
               + svg.circle(*middle, 11, brick, stroke=INK, stroke_width=0.6)
               + svg.path(joints, "none", stroke=mix(clay.shadow, INK, 0.5), stroke_width=0.6)
               + svg.circle(*middle, 7.6, metal, stroke=INK, stroke_width=1.3)
               + svg.path(arc_path(middle, 8.5, 8.5, 10, 95), "none", stroke="#ffb44a", stroke_width=0.8)
               + svg.path(crust, "#6e2a18", stroke="#ff8a2a", stroke_width=0.5))
    teeth = "".join(f"M0 0L{svg.numbers(polar(5.4, 40 * index - 90))}" for index in range(-2, 3))
    steel = defs.linear("steel", (-4, -4), (4, 3), (
        (0, palette.STEEL_HIGHLIGHT), (0.5, STEEL.mid), (1, STEEL.shadow)))
    # Only the northern half of the gear still looks out of the metal.
    gear = svg.group(
        layered_line(teeth, (INK, 3.2), (steel, 2)) + svg.path("M-4.3 0A4.3 4.3 0 0 1 4.3 0Z", steel)
        + svg.path("M-5.6 0Q-3-.9 0 .1 3 .9 5.6-.1", "none", stroke="#ff8a2a", stroke_width=1.1)
        + svg.path("M-1.7 .2A1.7 1.7 0 0 1 1.7 .3Z", INK), svg.translate(15, 13.4) + svg.rotate(-14))

    outline = "M-5.9-3.3H5.9V3.3H-5.9Z"
    # Sloping sides around a flat top. The sides toward the light are brighter than the top.
    ingot = defs.shape("ingot", (
        svg.path(outline, None, **ink_line(INK, 0.8))
        + svg.path("M-5.9-3.3H5.9L4.1-1.7H-4.1Z", "#fff", opacity=0.6)
        + svg.path("M-5.9-3.3-4.1-1.7V1.5L-5.9 3.3Z", "#fff", opacity=0.3)
        + svg.path("M-5.9 3.3H5.9L4.1 1.5H-4.1Z", "#000", opacity=0.5)
        + svg.path("M5.9-3.3 4.1-1.7V1.5L5.9 3.3Z", "#000", opacity=0.35)))
    hot = defs.radial("hot", (0, 0), 6.4, ((0, "#ffe78c"), (0.45, "#ffae3a"), (1, "#d9481a")))
    bars = ""
    for place, degrees, paint in (((13.8, 30.2), 5, STEEL.light), ((27, 28.4), -14, hot)):
        turn = svg.rotate(degrees)
        bars += (turned_shadow(outline, place, turn, 1.5)
                 + svg.use(ingot, svg.translate(*place) + turn, fill=paint))
    return tile_image(ground + furnace + gear + bars, defs.markup)


def clocktower() -> str:
    """From above: a hip roof that stands on its corner, patched with rusty sheet, and a big bone clock
    dial lying on it. A wrench and a nail are the hands. The dark diamond and the pale dial with its
    hands have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "site-clocktower")
    ground = slab(defs, [(6.4, 5.2), (29, 4.8), (30.8, 6.6), (30.4, 23), (28, 24.4), (28.8, 26.8),
                         (25.8, 27.4), (25.4, 30.6), (7, 30.8), (4.8, 28.8), (5.2, 6.6)],
                  "M5.4 10 7.8 10.6M26 5.2 25.4 8M9 30.4 9.4 27.4", "M27.4 25.6 31.4 27 31.8 29.4")
    center: Point = (17.8, 17.4)
    half = 16
    slate = Ramp("#2c323d", "#566072", "#8d98a8")
    corners = [polar(half, turn, center) for turn in (180, 270, 0, 90)]
    roof = standing(svg.polygon_path(corners), slate.mid, 3)
    # The shingles of one slope, with the eaves at the top and the peak of the roof at the origin.
    rows, joints = "", ""
    for row in range(2):
        top = -11 + 2.7 * row
        rows += f"M{svg.numbers((top + 2.7, top + 2.7))}H{svg.number(-top - 2.7)}"
        joints += "".join(f"M{svg.numbers((2.9 * index + 1.45 * row, top + 0.4))}v2.2"
                          for index in range(-3, 4) if abs(2.9 * index + 1.45 * row) < -top - 2)
    shingles = defs.shape("shingles", svg.path(rows + joints, "none"))
    tones = (mix(slate.mid, slate.light, 0.75), mix(slate.mid, slate.light, 0.1), slate.shadow,
             mix(slate.shadow, slate.mid, 0.4))
    for index, tone in enumerate(tones):
        roof += svg.polygon((corners[index], corners[(index + 1) % 4], center), tone)
        roof += svg.use(shingles, svg.translate(*center) + svg.rotate(90 * index - 45),
                        stroke=darken(tone, 0.45), stroke_width=0.55)
    sheet = defs.linear("sheet", (0, 0), (2.1, 0), (
        (0, RUST.shadow), (0.45, RUST.light), (1, RUST.shadow)), spread="repeat")
    patch = svg.group(
        svg.path("M-5.4-11.8 4.4-12.2 5.2-4 -5.8-4.4Z", sheet, **ink_line(INK, 0.7))
        + layered_line("M-4.2-10.6h0M3.4-11h0M4-8h0", (INK, 1.5), (BONE.light, 0.7)),
        svg.translate(*center) + svg.rotate(-135))
    hips = "".join(svg.polygon_path((polar(half - 1.4, turn, center), center), closed=False)
                   for turn in (180, 270, 0, 90))
    roof += layered_line(hips, (INK, 1.9), (STEEL.light, 0.9)) + patch

    face = defs.linear("face", (12, 11), (24, 24), ((0, "#fffdf2"), (0.6, "#fff6dc"), (1, BONE.light)))
    bezel = defs.linear("bezel", (11, 10), (25.5, 25.5), (
        (0, "#fff0c0"), (0.25, BRASS.light), (0.5, BRASS.mid), (1, BRASS.shadow)))
    marks = {turn: svg.polygon_path((polar(6.4 if turn % 90 else 5.8, turn, center),
                                     polar(7, turn, center)), closed=False) for turn in range(0, 360, 30)}
    dial = (svg.circle(center[0] + 1.3, center[1] + 1.7, 9.8, "#000", opacity=0.4)
            + svg.circle(*center, 9.3, bezel, **ink_line(INK, 0.8))
            + svg.circle(*center, 7.9, face, stroke=INK, stroke_width=0.6)
            + "".join(svg.path("".join(mark for turn, mark in marks.items() if (turn % 90 == 0) == main),
                               "none", stroke="#4a3322", stroke_width=width)
                      for main, width in ((False, 0.7), (True, 1.5))))
    nail = "M-1.6-.9 4.6-.8 7 0 4.6 .8-1.6 .9Z"
    wrench = ("M-1.4-.8H2.6Q2.9-2.1 4.4-2.3L6.4-2.1 6.5-1.3 4.7-.9V.9L6.5 1.3 6.4 2.1 4.4 2.3"
              "Q2.9 2.1 2.6 .8H-1.4Z")
    hands = "".join(svg.path(outline, INK, transform=svg.translate(*center) + svg.rotate(turn))
                    for outline, turn in ((wrench, 28), (nail, -90)))
    return tile_image(ground + roof + dial + hands + svg.circle(*center, 0.7, BRASS.light), defs.markup)


def aviary() -> str:
    """From above: an eight-sided cage of old copper whose bars meet in a ring, and a hawk that sits on
    its south-west side with spread wings. The bright bars over the dark inside and the pale bird have
    to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "site-aviary")
    middle: Point = (18.4, 17.4)
    ground = slab(defs, regular_polygon(middle, 16.6, 8, 22.5), "M3.6 12 6.4 13M25 2.8 24.2 5")
    patina = Ramp("#2f5f52", "#5fa48c", "#a5d8c2")
    cage_corners = regular_polygon(middle, 13.8, 8, 22.5)
    inside = defs.radial("inside", middle, 14, ((0, "#2a4038"), (0.6, "#10201d"), (1, "#070d0c")))
    bars = "".join(f"M{svg.numbers(middle)}L{svg.numbers(corner)}" for corner in cage_corners)
    hoop = svg.polygon_path(regular_polygon(middle, 8.2, 8, 22.5))
    frame = svg.polygon_path(cage_corners)
    copper = defs.linear("copper", (6, 5), (30, 30), (
        (0, "#c4ecdc"), (0.45, "#8fd9c0"), (1, patina.mid)))
    rust_chips = "".join(
        svg.polygon_path([tuple(start + (end - start) * share for start, end in zip(
            cage_corners[side], cage_corners[side - 1])) for share in shares], closed=False)
        for side, shares in ((0, (0.3, 0.6)), (6, (0.1, 0.3)), (5, (0.5, 0.85))))
    cage = (standing(frame, inside, 2.4)
            + layered_line(hoop, (INK, 1.8), (patina.mid, 0.9))
            + layered_line(bars, (INK, 2.4), (copper, 1.4))
            + svg.circle(*middle, 2.6, inside, stroke=INK, stroke_width=2.8)
            + svg.circle(*middle, 2.6, "none", stroke=copper, stroke_width=1.5)
            + layered_line(frame, (INK, 3.4), (patina.shadow, 2.4), (copper, 1.5))
            + svg.path(rust_chips, "none", stroke=RUST.mid, stroke_width=1.6))

    wing = defs.shape("wing", svg.path(
        "M0-6Q4.4-9.6 8.4-9.4L15-9.6 15.8-8.8 12.4-7 16-6.2 16-5.2 12-4.4 14.8-2.6 14.4-1.7 10.8-2.2"
        " 12.4 .2 11.6 1 8.6-.4 8.8 2 7.8 2.4 4.6 .8 0 1.6Z", None))
    coverts = defs.shape("coverts", svg.path(
        "M0-6Q4.4-9.6 8.4-9.4L11-9.2Q11.4-6.8 9.4-6 9.4-4 7.2-3.6 6.6-1.8 4.4-1.8 3.4-.4 0-.4Z", None))
    tail = defs.shape("tail", svg.path("M-1.4 3-4.4 10.2-2.4 11.4-1.6 10.6 0 12 1.6 10.6 2.4 11.4 4.4 10.2"
                                       " 1.4 3Z", None))
    wings = defs.shape("wings", svg.use(wing) + svg.use(wing, "scale(-1 1)"))
    body = ("M-1.9-8.4Q-1.9-11 0-11T1.9-8.4Q1.9-7.4 1.5-6.8 3.6-5 3-.6 2.6 3 1.2 5.4H-1.2"
            "Q-2.6 3-3-.6-3.6-5-1.5-6.8-1.9-7.4-1.9-8.4Z")
    down = defs.linear("down", (-3, 0), (3, 0), ((0, "#fff"), (0.6, "#fdf4de"), (1, BONE.light)))
    bird = (svg.group(svg.use(tail) + svg.use(wings), None, fill=INK, stroke=INK, stroke_width=2.4)
            + svg.use(tail, None, fill=RUST.light)
            + svg.use(wings, None, fill=palette.CANVAS.mid)
            + svg.group(svg.use(coverts) + svg.use(coverts, "scale(-1 1)"), None, fill="#fdf4de")
            + svg.path(body, down, stroke=BONE.shadow, stroke_width=0.6)
            + svg.path("M-1.1-10.3Q-.9-12.6 .3-13.6 1-12 1.1-10.3Z", palette.HAZARD, **ink_line(INK, 0.6))
            + svg.path("M-1.3-9.2h0M1.3-9.2h0", "none", stroke=INK, stroke_width=1.1))
    pose = svg.rotate(38) + svg.scale(0.76)
    shadow = svg.group(svg.use(tail) + svg.use(wings), svg.translate(12, 27.2) + pose, opacity=0.45)
    return tile_image(ground + cage + shadow + svg.group(bird, svg.translate(10.4, 25.2) + pose),
                      defs.markup)
