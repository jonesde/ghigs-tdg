"""Candy defends: every tower but the floss machine and the wall stands on a chocolate pad. Some pads carry a
colored floor of felt, ice or caramel, which sets the turret off and tells the towers apart."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, darken, mix
from ..frames import tower_record
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .towers_candy import candy_cane_coil, cotton_candy_cloud, peppermint_railgun
from .towers_launchers import jimmie_blaster, marzipan_mortar, nutcracker
from .towers_parts import (INK, MOUNT_CENTER, WORLD, chocolate_pad, chocolate_well, circle_path, fluted_circle,
                           icing_line, muzzle_flash, own_definitions, part_shadow, piped_border, upper_curve,
                           upper_wave)
from .towers_wall import stollen_bastion

# Darker and redder than gingerbread, so the sticks stay apart from the arms that hold them.
CINNAMON = Ramp(mix(palette.CHOCOLATE.light, palette.PEPPERMINT.shadow, 0.45),
                mix(palette.GINGERBREAD.shadow, palette.PEPPERMINT.mid, 0.4),
                mix(palette.GINGERBREAD.light, palette.PEPPERMINT.light, 0.35))


def gingerbread_mount(defs: UnitDefs) -> str:
    """A round chocolate biscuit with a fluted rim and a scalloped line of icing."""
    own_defs = UnitDefs(WORLD, "basic")
    pad = chocolate_pad(defs, fluted_circle(MOUNT_CENTER, 16, 24), circle_path(MOUNT_CENTER, 15.6))
    well = chocolate_well(own_defs, 12.4)
    icing = piped_border(defs, fluted_circle(MOUNT_CENTER, 13.8, 24), 1.2)
    return own_definitions(own_defs) + pad + well + icing


# The upper half of the line on which the icing lies. The edge of the biscuit runs 1.3 units outside.
GINGERBREAD_MAN = [(6.8, 0), (5.8, -3.1), (2.7, -4.5), (-0.4, -3.5), (-2.2, -1.9), (-3.2, -3),
                   (-3, -6), (-2.6, -9.2), (-3.4, -10.8), (-5.1, -10.9), (-6.1, -9.4), (-6.4, -6.2),
                   (-6.9, -4.2), (-8.3, -3.8), (-9.8, -4.9), (-11.3, -5.5), (-12.6, -4.6), (-12.7, -3),
                   (-11.6, -1.4), (-10, 0)]
# The middle of each barrel, and where its muzzle ends.
BARREL_Y, MUZZLE_X = 5.2, 13.8
BISCUIT_RIM = 1.3


def gingerbread_barrage() -> dict[str, Any]:
    defs = UnitDefs(WORLD, "basic")
    man = defs.mirrored_shape("man", svg.path(upper_curve(GINGERBREAD_MAN), None))
    wave = defs.mirrored_shape("wave", svg.path(upper_wave(GINGERBREAD_MAN, 0.4, 38), None))
    body = defs.shape("body", part_shadow(man, BISCUIT_RIM + 1.2) + gingerbread_dough(defs, man)
                      + icing_line(wave, 0.9) + candy_buttons() + festive_hat(defs))
    stick = defs.shape("cinnamon", cinnamon_barrel(defs))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3.8, "settle": -1.9}[state]
        barrels = mirrored_pair(svg.use(stick, svg.translate(recoil, BARREL_Y)))
        flashes = "".join(muzzle_flash((10, side * 5.7), (
            (0, 4), (-42, 3.6), (-85, 4.6), (-130, 3.8), (-180, 3.6)), 2.2) for side in (-1, 1))
        return barrels + svg.use(body) + (flashes if state == "discharge" else "")

    color = palette.TOWER_COLORS["basic"]
    shot = (svg.use(man, stroke=INK, stroke_width=6.2)
            + svg.use(man, stroke=palette.ICING.mid, stroke_width=3)
            + svg.use(man, fill=mix(color, palette.GINGERBREAD.light, 0.4), stroke=color, stroke_width=1.2)
            + svg.path("M4.8-5.5Q11-4.4 12.6 0 11 4.4 4.8 5.5Z", palette.PEPPERMINT.mid, **ink_line(INK, 1))
            + svg.path("M4.8-5.2V5.2", None, stroke=palette.ICING.light, stroke_width=1.8))
    shot = svg.group(shot, svg.translate(0.2) + svg.scale(0.96))
    return tower_record(defs, color, gingerbread_mount(defs), turret, shot)


def gingerbread_dough(defs: UnitDefs, man: str) -> str:
    """The biscuit from the ink inward: a light edge line, the darker baked rim, the pale top that rises
    toward the middle, and the grain of the dough."""
    ginger = palette.GINGERBREAD
    top = defs.radial("dough", (-4, 0), 13, ((0, mix(ginger.mid, ginger.light, 0.95)),
                                             (0.55, mix(ginger.mid, ginger.light, 0.6)), (1, ginger.mid)))
    baked = mix(ginger.shadow, palette.CHOCOLATE.light, 0.3)
    rims = ((INK, BISCUIT_RIM + 1), (ginger.light, BISCUIT_RIM), (baked, BISCUIT_RIM - 0.4))
    dark_crumbs = mirrored_pair(svg.path("M-3.4-8.2h0M-4.6-5.4h0M-10.4-3.2h0M-7.4-1.6h0M1.6-2.4h0M4-1.2h0"
                                         "M-1.4-.8h0", None))
    light_crumbs = mirrored_pair(svg.path("M-4.2-7h0M-3-3.2h0M-8.8-2.8h0M-5-.8h0M2.8-3h0", None))
    return ("".join(svg.use(man, stroke=color, stroke_width=spread * 2) for color, spread in rims)
            + svg.use(man, fill=top, stroke=mix(baked, ginger.mid, 0.3), stroke_width=1.7)
            + svg.line(-9, 0, 6, 0, top, 1)
            + svg.group(dark_crumbs, None, stroke=ginger.shadow, stroke_width=0.7, opacity=0.8)
            + svg.group(light_crumbs, None, stroke=mix(ginger.light, palette.ICING.light, 0.4),
                        stroke_width=0.6))


def candy_buttons() -> str:
    """Three glossy candies down the back of the biscuit."""
    red, green = palette.PEPPERMINT, palette.FIR
    foot = ink_line(mix(palette.GINGERBREAD.shadow, INK, 0.5), 0.5)
    return "".join(svg.circle(center_x, 0, 1.3, paint.mid, **foot)
                   + svg.circle(center_x, 0, 0.6, paint.light)
                   for center_x, paint in ((-1.6, red), (-5, green), (-8.4, red)))


def festive_hat(defs: UnitDefs) -> str:
    """Red felt on the crown of the head, white fur across the back of it, the bobble in front."""
    red, fur = palette.PEPPERMINT, palette.ICING
    felt = defs.height_barrel("felt", red, 3.4)
    cone = svg.path("M4-3.4C6.6-3.6 9.2-1.8 10 0 9.2 1.8 6.6 3.6 4 3.4Z", felt, **ink_line(INK, 0.9))
    band_line = "M3.4-3.2Q4.6 0 3.4 3.2"
    band = "".join(svg.path(band_line, "none", stroke=color, stroke_width=width)
                   for color, width in ((INK, 3.1), (fur.shadow, 1.9), (fur.light, 1.3)))
    bobble = (svg.circle(10.4, 0, 1.5, fur.shadow, **ink_line(INK, 0.9))
              + svg.circle(10.4, 0, 1.1, fur.light))
    return cone + band + bobble


def cinnamon_barrel(defs: UnitDefs) -> str:
    """A rolled stick along X with its two curls, and a gold ring at its muzzle."""
    dark, mid, light = CINNAMON
    bark = defs.linear("bark", (0, -2.3), (0, 2.3), ((0, dark), (0.22, light), (0.42, mid), (0.5, dark),
                                                     (0.58, mid), (0.78, light), (1, dark)))
    gold = defs.height_barrel("gold", palette.GOLD, 2.5)
    return (svg.rect(-8, -2.2, MUZZLE_X + 6, 4.4, bark, 1, **ink_line(INK, 0.9))
            + svg.line(-7, 0, MUZZLE_X - 4, 0, darken(dark, 0.35), 0.5)
            + svg.rect(MUZZLE_X - 1.6, -1.7, 1.6, 3.4, INK, 0.6)
            + svg.rect(MUZZLE_X - 3.2, -2.5, 2.4, 5, gold, 0.6, **ink_line(INK, 0.5)))


TOWERS = {
    "basic": gingerbread_barrage,
    "ice": candy_cane_coil,
    "sniper": nutcracker,
    "cannon": marzipan_mortar,
    "lightning": cotton_candy_cloud,
    "railgun": peppermint_railgun,
    "sturdyWall": stollen_bastion,
    "shotgunTank": jimmie_blaster,
}


def build() -> dict[str, Any] | None:
    return {"towers": {tower_id: draw() for tower_id, draw in TOWERS.items()}}
