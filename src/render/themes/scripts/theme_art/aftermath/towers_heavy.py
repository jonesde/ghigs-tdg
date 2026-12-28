"""Towers built from big iron: a railroad gun on a turntable and a wall of sandbags in a steel frame."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import tower_record
from ..outline import (inset_outline, irregular_outline, polar, regular_polygon, seeded_random,
                       symmetric_outline)
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette
from .towers_parts import (FADED_RED, INK, MOUNT_CENTER, STEEL, WORLD, layered_line, muzzle_flash,
                           raised_bar, raised_plate, round_pad, shiny_barrel)

CHARGE = Ramp("#14684f", palette.TOWER_COLORS["railgun"], "#c4ffe9")


def railway_turntable(defs: UnitDefs) -> str:
    """The pit of a railway turntable: a flat ring of ballast, an iron rim, and four short stubs of track
    that stick out toward the neighbors and give this mount its outline."""
    timber = defs.linear("timber", (4, 4), (32, 32), (
        (0, palette.SCRAP_WOOD.light), (0.4, palette.SCRAP_WOOD.mid), (1, palette.SCRAP_WOOD.shadow)))
    metal = defs.linear("stub", (4, 4), (32, 32), ((0, palette.STEEL_HIGHLIGHT), (1, STEEL.mid)))
    sleepers = ("M11.6 1.4H24.4V4.4H11.6ZM11.6 31.6H24.4V34.6H11.6ZM1.4 11.6H4.4V24.4H1.4Z"
                "M31.6 11.6H34.6V24.4H31.6Z")
    rails = "M14.4 1.7V34.3M21.6 1.7V34.3M1.7 14.4H34.3M1.7 21.6H34.3"
    source = seeded_random("turntable ballast")
    stones = {"#6b645c": "", "#857d72": ""}
    for index in range(22):
        turn = 360 / 22 * (index + source.uniform(-0.3, 0.3))
        place, size = polar(source.uniform(9.9, 11.4), turn, MOUNT_CENTER), source.uniform(0.8, 1.6)
        stones[source.choice(list(stones))] += svg.polygon_path(
            irregular_outline(source, place, size, size, 5, 0.4))
    return (svg.path(sleepers, timber, **ink_line(INK, 0.8))
            + layered_line(rails, (INK, 2.8), (metal, 1.4))
            + round_pad(defs, MOUNT_CENTER, 14)
            + svg.circle(*MOUNT_CENTER, 10.6, "none", stroke="#48423d", stroke_width=3.8)
            + "".join(svg.path(path_data, paint, 1, stroke=INK, stroke_width=0.4)
                      for paint, path_data in stones.items())
            + svg.circle(*MOUNT_CENTER, 8.3, "none", stroke=INK, stroke_width=2)
            + svg.circle(*MOUNT_CENTER, 8.3, "none", stroke=palette.RUST.mid, stroke_width=1))


def railroad_line_driver() -> dict[str, Any]:
    """From above: a piece of railroad track as a gun. A wide glowing teal bed lies between two polished
    rails, a big spike on it points forward, and a red handcar stands behind. The glow, the two rails and
    the red block have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "railgun")
    mount = railway_turntable(defs)
    wood, red = palette.SCRAP_WOOD, FADED_RED
    timber = defs.linear("sleeper", (0, -9), (0, 9), (
        (0, wood.light), (0.12, palette.CANVAS.mid), (0.3, wood.light), (0.7, wood.light),
        (0.88, palette.CANVAS.mid), (1, wood.light)))
    sleeper = defs.shape("sleeper-shape", (
        raised_bar(-1.3, 1.3, 8.6, timber, palette.CANVAS.mid, 0.4, 0.7, 0.35)))
    # The foot of the rail, a dark gap and the polished head. Its inner edge catches the glow of the bed.
    rail = (svg.rect(-13, -7, 26.4, 3.1, STEEL.mid, 0.4, **ink_line(INK, 0.8))
            + svg.rect(-13, -4.4, 26.4, 0.6, CHARGE.mid) + svg.rect(-13, -6.5, 26.4, 1.9, STEEL.shadow)
            + svg.rect(-13, -6.3, 26.4, 1.5, STEEL.light)
            + svg.rect(-13, -5.9, 26.4, 0.7, palette.STEEL_HIGHLIGHT))
    strip = defs.linear("strip", (0, -3.8), (0, 3.8), (
        (0, CHARGE.shadow), (0.12, CHARGE.mid), (0.5, CHARGE.light), (0.88, CHARGE.mid),
        (1, CHARGE.shadow)))
    track = defs.shape("track", (
        "".join(svg.use(sleeper, svg.translate(center)) for center in (-2, 2.8, 7.4, 11.4))
        + svg.rect(-7, -3.9, 20.7, 7.8, strip, 0.6)
        + svg.use(defs.mirrored_shape("rails", rail))))
    iron = Ramp(palette.RUST.mid, mix(palette.RUST.light, palette.COPPER.light, 0.6), palette.BONE.light)
    spike_outline = symmetric_outline([(11.6, 0), (8.2, -1.1), (-0.4, -1.1), (-0.6, -2.1), (-2.4, -2.1)])
    shine = shiny_barrel(defs, "iron", iron, 2.8, "#fff")
    spike = defs.shape("spike", (
        raised_plate(spike_outline, shine, palette.COPPER.light, 0.5, 0.6, 0.35, 0)
        + svg.path("M-.5-1.7V1.7", "none", stroke=palette.RUST.shadow, stroke_width=0.6)))

    deck = defs.linear("deck", (0, 0), (0, 5), ((0, red.mid), (0.6, red.mid), (1, red.shadow)),
                       spread="reflect")
    wheels = "M-12.1-5.8H-11.6M-7-5.8H-6.2M-12.1 5.8H-11.6M-7 5.8H-6.2"
    handcar = defs.shape("handcar", (
        layered_line(wheels, (INK, 4.4), (STEEL.shadow, 2.8), (STEEL.mid, 1.2))
        + raised_bar(-13.6, -4.6, 5, deck, red.light, 0.8, 0.9, 0.6, 0.8)
        + svg.path("M-13-1.7H-5.2M-13 1.7H-5.2", "none", stroke=red.shadow, stroke_width=0.5)
        + layered_line("M-9.2-6.4V6.4", (INK, 3), (palette.STEEL_HIGHLIGHT, 1.5))
        + layered_line("M-9.2-6.4V-4.4M-9.2 6.4V4.4", (INK, 3.4), (palette.BONE.light, 1.9))
        + svg.circle(-9.2, 0, 1.9, STEEL.mid, stroke=INK, stroke_width=0.9)))

    def turret(state: str) -> str:
        if state == "discharge":
            blaze = [(15.2, 0), (12, -1.8), (13.2, -5.4), (9.8, -3.9), (7.6, -6), (6, -2.6), (-6, -2.2)]
            return (svg.use(track) + svg.rect(-7, -3.9, 20.7, 7.8, CHARGE.light, 0.6, opacity=0.6)
                    + muzzle_flash(blaze, 8.4, Ramp(CHARGE.shadow, CHARGE.light, "#fff")) + svg.use(handcar))
        load = svg.use(spike) if state == "rest" else svg.path(
            "M-3 0H11", "none", stroke="#fff", stroke_width=1.8, opacity=0.8)
        return svg.use(track) + load + svg.use(handcar)

    nail = symmetric_outline([(14.6, 0), (9.6, -2.4), (-0.4, -2.4), (-0.8, -5.2), (-4.2, -5.2)])
    shot = (svg.path("M-15.6 0-2-5.2V5.2Z", CHARGE.mid) + svg.path("M-13 0-2-2.4V2.4Z", CHARGE.light)
            + raised_plate(nail, defs.height_barrel("nail", iron, 4.4), palette.COPPER.light, 0.6, 1.3, 0.9,
                           0))
    return tower_record(defs, palette.TOWER_COLORS["railgun"], mount, turret, shot)


def bastion_wall() -> dict[str, Any]:
    """From above: a course of sandbags around a riveted steel lid with a blank red stop sign, all in a
    dark steel frame. The frame reaches the edge of the tile, so the frames of two walls form one beam,
    and the corner plates of four walls form one bolted joint."""
    defs = UnitDefs(WORLD, "sturdyWall")
    canvas = palette.CANVAS
    steel = Ramp(STEEL.shadow, mix(STEEL.shadow, STEEL.mid, 0.3), mix(STEEL.shadow, STEEL.mid, 0.75))
    frame = (svg.rect(0, 0, 36, 36, INK) + svg.rect(0.35, 0.35, 35.3, 35.3, steel.mid)
             + svg.rect(1.05, 1.05, 33.9, 33.9, "none", stroke=steel.light, stroke_width=0.4)
             + svg.rect(2.1, 2.1, 31.8, 31.8, INK, 1))
    quarter = defs.shape("joint", (
        svg.path("M.35.35H6.2L.35 6.2Z", steel.light, stroke=INK, stroke_width=0.7)
        + svg.circle(2.1, 2.1, 1, INK) + svg.circle(2.1, 2.1, 0.65, STEEL.light)))
    joints = "".join(svg.use(quarter, svg.rotate(turn, 18, 18)) for turn in (0, 90, 180, 270))

    # The light comes from the north-west for bags in both directions, so each has a bag of its own.
    def sack(name: str, outline: str, stitches: str, reach: Point) -> str:
        paint = defs.linear(name + "-paint", (-reach[0], -reach[1]), reach, (
            (0, mix(canvas.light, "#ffffff", 0.45)), (0.4, canvas.light), (0.75, canvas.mid),
            (1, mix(canvas.mid, canvas.shadow, 0.7))))
        return defs.shape(name, (
            svg.path(outline, paint, **ink_line(INK, 0.45))
            + svg.path(stitches, "none", stroke=canvas.shadow, stroke_width=0.45)))

    lying = sack(
        "lying", "M-3.6-2.5Q0-3 3.6-2.5 4.2-2.4 4-1.8 3.6 0 4 1.8 4.2 2.4 3.6 2.5 0 3-3.6 2.5-4.2 2.4"
        "-4 1.8-3.6 0-4-1.8-4.2-2.4-3.6-2.5Z", "M2.6-2.2Q2.1 0 2.6 2.2M2.2-.6H.8M2.2 .8H1.3", (2.3, 2.9))
    standing = sack(
        "standing", "M-2.5-3.6Q-2.4-4.2-1.8-4 0-3.6 1.8-4 2.4-4.2 2.5-3.6 3 0 2.5 3.6 2.4 4.2 1.8 4"
        " 0 3.6-1.8 4-2.4 4.2-2.5 3.6-3 0-2.5-3.6Z", "M-2.2-2.6Q0-2.1 2.2-2.6M-.6-2.2V-.8M.8-2.2V-1.3",
        (2.9, 2.3))
    # Laid by hand: some bags lie askew, and old ones let the dark ground shine through.
    askew, old = {0: 4, 3: -5, 7: 5, 10: -4}, (1, 6, 9)
    course = ""
    for index in range(12):
        side, along = (1, -1)[index // 6], (-11.2, -2.8, 5.6)[index % 6 // 2]
        bag, place = ((lying, (18 + side * along, 18 - side * 12.8)) if index % 2 == 0
                      else (standing, (18 + side * 12.8, 18 + side * along)))
        course += svg.use(bag, svg.translate(*place) + svg.rotate(askew.get(index, 0)),
                          opacity=0.72 if index in old else None)

    lid = [(10, 8.4), (26, 8.4), (27.6, 10), (27.6, 26), (26, 27.6), (10, 27.6), (8.4, 26), (8.4, 10)]
    plate = defs.linear("plate", (8, 8), (28, 28), (
        (0, mix(STEEL.mid, STEEL.light, 0.6)), (0.4, STEEL.mid), (1, mix(STEEL.mid, STEEL.shadow, 0.5))))
    bolts = "M10.6 10.6h0M18 10h0M25.4 10.6h0M10 18h0M26 18h0M10.6 25.4h0M18 26h0M25.4 25.4h0"
    sign = regular_polygon(MOUNT_CENTER, 6.7, 8, 22.5)
    # Duller than the red on the guns, so that a row of walls stays behind them.
    red = Ramp(*(mix(tone, STEEL.mid, 0.15) for tone in FADED_RED))
    paint = defs.linear("sign", (12, 12), (24, 24), ((0, red.light), (0.4, red.mid), (1, red.shadow)))
    scratches = "M13.6 15.6 16.8 14.2M14.2 16.7 16.2 15.9M19.6 23.4 22.4 22.2"
    holes = "M15.6 20.6h0M20.8 17h0"
    cracks = ("M13.8 21.4 15.6 20.6 16.2 22.6M15.6 20.6 17.3 19.8"
              "M22.6 17.6 20.8 17 20 15.2M20.8 17 19.4 18.2")
    mount = (frame + joints + svg.use(defs.shape("course", course))
             + painted_shadow(svg.polygon_path(lid), 2, 0.6)
             + svg.polygon(lid, plate, **ink_line(INK, 0.8))
             + lit_edges(lid, STEEL.light, STEEL.shadow, 0.6)
             + layered_line(bolts, (STEEL.shadow, 1.9), (STEEL.light, 1))
             + painted_shadow(svg.polygon_path(sign), 1)
             + svg.polygon(sign, palette.BONE.mid, **ink_line(INK, 0.55))
             + svg.polygon(inset_outline(sign, 0.95), paint)
             + svg.path(scratches, "none", stroke=STEEL.light, stroke_width=0.45)
             + svg.path(cracks, "none", stroke=red.shadow, stroke_width=0.4)
             + layered_line(holes, (STEEL.light, 2.1), (INK, 1.5)))
    return tower_record(defs, palette.TOWER_COLORS["sturdyWall"], mount, None)
