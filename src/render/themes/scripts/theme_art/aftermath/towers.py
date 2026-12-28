"""Welded junk on dark steel pads with a worn bone edge."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import mix
from ..frames import tower_record
from ..outline import polar, symmetric_outline
from ..shading import UnitDefs, edged_outline, ink_line, mirrored_pair
from . import palette
from .towers_heavy import bastion_wall, railroad_line_driver
from .towers_household import cryo_me_a_river, ten_miss_blaster, tesla_foil_hat
from .towers_long_guns import longshot_silver, shotgun_tank
from .towers_parts import (BRASS, FADED_RED, INK, MOUNT_CENTER, RUBBER, STEEL, WORLD, layered_line,
                           muzzle_flash, rivets, round_pad, shiny_barrel)


def tractor_tire(defs: UnitDefs) -> str:
    """A tire lying flat, so its sidewall is on top and the blocks of the tread reach over its shoulder.
    Each block has the tone its direction gets from the light in the north-west."""
    rubber = mix(STEEL.shadow, palette.CANVAS.shadow, 0.3)
    tones = (mix(rubber, INK, 0.45), mix(rubber, INK, 0.15), mix(rubber, palette.CANVAS.mid, 0.12),
             mix(rubber, palette.CANVAS.mid, 0.4))
    blocks: dict[str, str] = dict.fromkeys(tones, "")
    count = 14
    for index in range(count):
        middle = 360 * index / count
        facing_light = (1 + math.cos(math.radians(middle - 225))) / 2
        tone = tones[min(int(facing_light * len(tones)), len(tones) - 1)]
        blocks[tone] += svg.polygon_path([
            polar(radius, middle + offset, MOUNT_CENTER)
            for radius, offset in ((13.9, -7), (16.6, -8.6), (17.4, -7), (17.4, 7), (16.6, 9.4),
                                   (13.9, 8))])
    tread = "".join(svg.path(path_data, tone) for tone, path_data in blocks.items())
    light = defs.linear("light", (7, 7), (29, 29), (
        (0, STEEL.light, 0.4), (0.4, STEEL.light, 0), (0.6, INK, 0), (1, INK, 0.6)))
    return (svg.circle(*MOUNT_CENTER, 16.8, INK) + svg.group(tread, None, stroke=INK, stroke_width=1)
            + svg.circle(*MOUNT_CENTER, 13.6, RUBBER.mid, stroke=INK, stroke_width=0.6)
            + svg.circle(*MOUNT_CENTER, 13.6, light))


def gear_path(outer_radius: float, root_radius: float, tooth_count: int) -> str:
    """A cogwheel around the origin, with one tooth on the X axis."""
    pitch = 360 / tooth_count
    return svg.polygon_path([polar(radius, pitch * (index + share)) for index in range(tooth_count)
                             for radius, share in ((root_radius, -0.32), (outer_radius, -0.2),
                                                   (outer_radius, 0.2), (root_radius, 0.32))])


def junk_cannon() -> dict[str, Any]:
    """From above: a fat oil drum in rusty yellow lies on a tractor tire. Its lid is gone, and out of the
    dark mouth behind a flared steel rim stick a big gear, two cans and a bent fork. The yellow drum, the
    black mouth and the bright gear have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "cannon")
    color, rust = palette.TOWER_COLORS["cannon"], palette.RUST
    bolts = "".join(svg.circle(*polar(10, degrees, MOUNT_CENTER), 0.9, None)
                    for degrees in range(30, 390, 60))
    mount = (tractor_tire(defs) + round_pad(defs, MOUNT_CENTER, 12.3)
             + svg.group(bolts, None, fill=STEEL.mid, stroke=INK, stroke_width=0.5))

    shade = mix(rust.shadow, STEEL.shadow, 0.4)
    paint = defs.linear("paint", (0, 0), (0, 8.4), (
        (0, mix(color, palette.BONE.light, 0.35)), (0.2, color), (0.6, mix(color, rust.mid, 0.08)),
        (0.92, mix(color, shade, 0.55)), (1, mix(color, shade, 0.4))), spread="reflect")
    body = "M2.6-8.2-9.8-7.6Q-11.8-7.4-11.8-5.4V5.4Q-11.8 7.4-9.8 7.6L2.6 8.2Z"
    area = defs.clip("drum-area", svg.path(body, None))
    patches = mirrored_pair(
        svg.path("M-12 3.4Q-10.6 2-10.2 4.8-8.2 4.6-8 6.4-6 6.4-6.4 8.2H-12Z"
                 "M-4 9Q-4 6.8-2.4 6.8-2 5.4-.6 5.8T2 4.6V9Z", rust.mid)
        + svg.path("M-12 5.4Q-11 5-10.6 6.6-9 6.6-9.4 8.2H-12ZM-2 9Q-2 7.6-.4 7.6T2 6.6V9Z", rust.shadow))
    stencil = "M-7.4-4.6H-5.4L-3.4 0-5.4 4.6H-7.4L-5.4 0Z"
    drum = defs.shape("drum", (
        svg.path(body, "none", stroke=INK, stroke_width=3.4, opacity=0.35)
        + svg.path(body, paint, **ink_line(INK, 0.9))
        + svg.group(svg.path(stencil, INK, opacity=0.4) + patches
                    + layered_line("M-9.4-9V9M-1.8-9V9", (shade, 1.7), (color, 0.9)), None,
                    clip_path=area)))

    rim_metal = shiny_barrel(defs, "rim", STEEL, 9.4, palette.STEEL_HIGHLIGHT)
    mouth = defs.radial("mouth", (4, 0), 8, ((0.4, "#000"), (1, "#2c211b")))
    opening = defs.shape("opening", (
        svg.ellipse(3.6, 0, 4.8, 9.6, rim_metal, **ink_line(INK, 0.9))
        + svg.ellipse(3.8, 0, 3.5, 8.2, mouth, stroke=INK, stroke_width=0.5)))
    lip = defs.shape("lip", layered_line("M3.6-8.9A4.1 8.9 0 0 0 3.6 8.9", (INK, 2.6), (rim_metal, 1.3)))

    metal = defs.radial("metal", (0, 0), 5, (
        (0.4, STEEL.light), (0.62, palette.STEEL_HIGHLIGHT), (1, "#fff")))
    cog = defs.shape("cog", svg.path(gear_path(4.7, 3.4, 8), metal, **ink_line(INK, 0.8))
                     + svg.circle(0, 0, 1.4, INK))
    label = defs.height_barrel("label", FADED_RED, 1.9)
    can = defs.shape("can", (
        svg.rect(-3, -1.9, 5.8, 3.8, label, 0.6, **ink_line(INK, 0.7))
        + svg.rect(1.7, -1.9, 1.1, 3.8, palette.STEEL_HIGHLIGHT, 0.4)))
    fork = defs.shape("fork", layered_line(
        "M0 0H4.6M4.4-2.4Q1.4-2.6 1 0 1.4 2.6 4.4 2.4", (INK, 2.4), (BRASS.light, 1.1)))
    cheeks = symmetric_outline([(0.6, 0), (0.6, -10), (-1, -11.4), (-7, -11.4), (-8.6, -10), (-8.6, 0)])
    cradle = defs.shape("cradle", (
        edged_outline(cheeks, mix(STEEL.shadow, STEEL.mid, 0.55), INK, STEEL.light, 0.9, 0.55)
        + rivets([(-6.4, -10), (-1.6, -10), (-6.4, 10), (-1.6, 10)], 0.7, STEEL)))

    def turret(state: str) -> str:
        if state == "rest":
            cans = "".join(svg.use(can, svg.translate(6.4, side * 5.9) + svg.rotate(side * 14))
                           for side in (-1, 1))
            return (svg.use(cradle) + svg.use(drum) + svg.use(opening) + cans
                    + svg.use(fork, svg.translate(8.8)) + svg.use(cog, svg.translate(6.9)) + svg.use(lip))
        burst, recoil = "", -1.6
        if state == "discharge":
            recoil = -3.2
            burst = muzzle_flash([(15.2, 0), (10.8, -1.6), (13, -5.6), (8.6, -4.6), (7.6, -9.8),
                                  (3.4, -7.4), (0, -6.6), (-1.6, -3)], 3)
        # The rear of the drum has no room to move, so the front slides over it.
        return (svg.use(cradle) + svg.use(drum, svg.translate(recoil / 3))
                + svg.use(opening, svg.translate(recoil)) + burst + svg.use(lip, svg.translate(recoil)))

    prongs = "M4 0H14.4M14.2-3H10.4Q7.4-3 6.4 0 7.4 3 10.4 3H14.2"
    shot = (svg.use(cog, svg.translate(-5) + svg.scale(1.8))
            + svg.path(prongs, "none", stroke=INK, stroke_width=3)
            + svg.path(prongs, "none", stroke=palette.STEEL_HIGHLIGHT, stroke_width=1.5)
            + svg.use(can, svg.translate(0.4) + svg.scale(2)))
    return tower_record(defs, color, mount, turret, shot)


def build() -> dict[str, Any] | None:
    return {"towers": {
        "basic": ten_miss_blaster(), "ice": cryo_me_a_river(), "sniper": longshot_silver(),
        "cannon": junk_cannon(), "lightning": tesla_foil_hat(), "railgun": railroad_line_driver(),
        "sturdyWall": bastion_wall(), "shotgunTank": shotgun_tank(),
    }}
