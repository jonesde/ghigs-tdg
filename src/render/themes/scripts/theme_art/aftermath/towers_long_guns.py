"""The two towers with a stock and a barrel: a pirate's silver rifle and a sawed-off double barrel."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, darken, mix
from ..frames import tower_record
from ..outline import inset_outline, polar, symmetric_outline
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .towers_parts import (BRASS, FADED_RED, INK, MOUNT_CENTER, STEEL, WORLD, arc_path, layered_line,
                           muzzle_flash, raised_bar, raised_plate, shiny_barrel, steel_pad)

SILVER = Ramp(mix(STEEL.shadow, palette.TOWER_COLORS["sniper"], 0.4), palette.TOWER_COLORS["sniper"],
              palette.STEEL_HIGHLIGHT)
FELT_HAT = Ramp("#2a2227", "#463b41", "#776a70")


def crows_nest(defs: UnitDefs) -> str:
    """The lookout of a ship: a plank floor, and a rope that hangs between six posts. The slack rope gives
    this mount its outline of a star with six points."""
    posts = [polar(15.4, 30 + 60 * index, MOUNT_CENTER) for index in range(6)]
    slack = [polar(12.6, 60 * index, MOUNT_CENTER) for index in range(6)]
    rail = f"M{svg.numbers(posts[-1])}" + "".join(
        f"Q{svg.numbers((*middle, *post))}" for middle, post in zip(slack, posts))
    wood = palette.SCRAP_WOOD
    floor = defs.linear("floor", (6, 6), (30, 30), (
        (0, mix(wood.mid, wood.light, 0.35)), (0.5, wood.mid), (1, mix(wood.mid, wood.shadow, 0.4))))
    seams = "".join(svg.polygon_path([polar(1, 60 * index, MOUNT_CENTER),
                                      polar(13, 60 * index, MOUNT_CENTER)], closed=False)
                    for index in range(6))
    knobs = "".join(f"M{svg.numbers(post)}h0" for post in posts)
    return (svg.path(rail, floor, **ink_line(INK, 1.7))
            + svg.path(seams, "none", stroke=wood.shadow, stroke_width=0.6)
            + svg.circle(*MOUNT_CENTER, 9.4, "none", stroke=wood.shadow, stroke_width=1.3)
            + svg.path(arc_path(MOUNT_CENTER, 9.4, 9.4, 160, 290), "none", stroke=STEEL.mid,
                       stroke_width=0.6)
            + layered_line(rail, (INK, 2.7), (palette.MOUNT_EDGE, 1.6))
            + svg.path(rail, "none", stroke=palette.BONE.shadow, stroke_width=1.6,
                       stroke_dasharray="0.4 1.1", stroke_linecap="butt")
            + layered_line(knobs, (INK, 4.6), (wood.light, 3), (palette.BONE.light, 1.1)))


def longshot_silver() -> dict[str, Any]:
    """From above: a pirate in a faded red coat and a wide three-cornered hat aims a long silver rifle
    with a brass spyglass. The bright barrel, the hat and the red shoulders have to survive at 24
    pixels."""
    defs = UnitDefs(WORLD, "sniper")
    mount = crows_nest(defs)

    cloth = defs.radial("cloth", (-8.6, 0), 13, (
        (0.35, FADED_RED.shadow), (0.6, FADED_RED.mid), (0.8, FADED_RED.light), (1, FADED_RED.mid)))
    sleeve = svg.smooth_path([(-12.4, 1), (-12.4, -5.8), (-10.8, -10), (-7.4, -11.7), (-3.2, -10),
                              (2, -6.4), (0.8, -3.2), (-4, -4.6), (-6, 1)])
    hand, cuff, epaulette = "M3.2-4.4 5-3.6", "M.2-5.9 1.4-3.6", "M-9-9.6H-6.4"
    pirate = defs.mirrored_shape("pirate", (
        layered_line(hand, (INK, 4), (palette.CANVAS.mid, 2.5), (palette.CANVAS.light, 0.9))
        + svg.path(sleeve, cloth, **ink_line(INK, 0.9))
        + layered_line(cuff, (INK, 3.6), (palette.BONE.light, 2.2))
        + layered_line(epaulette, (BRASS.shadow, 2.8), (BRASS.light, 1.8))))

    silver = shiny_barrel(defs, "silver", SILVER, 2.4, "#fff")
    brass = shiny_barrel(defs, "brass", BRASS, 1.9, "#fff")
    walnut = shiny_barrel(defs, "walnut", palette.SCRAP_WOOD, 2.8, palette.CANVAS.light)
    rifle = defs.shape("rifle", (
        raised_bar(-5, 7.4, 2.9, walnut, palette.SCRAP_WOOD.light, 0.9, 0.8, 0.4)
        + raised_bar(4, 13.6, 2.1, silver, "#fff", 0.3, 0.9, 0.3)
        + raised_bar(12.8, 15, 2.8, silver, "#fff", 0.5, 0.8, 0.3)
        + svg.rect(14.1, -1.6, 0.7, 3.2, INK, 0.3)
        + raised_bar(-4, 2, 1.4, brass, BRASS.light, 0.3, 0.6, 0.35)
        + raised_bar(1, 4.6, 2, brass, BRASS.light, 0.5, 0.7, 0.4)))
    breech = svg.rect(6.4, -1.4, 4, 2.8, INK, 0.6, stroke=SILVER.shadow, stroke_width=0.5)

    felt, middle = FELT_HAT, -8.6
    brim = svg.smooth_path(symmetric_outline([
        (-0.2, 0), (-2.8, -1.2), (-5.4, -4), (-8.4, -5.7), (-10.6, -6.3), (-12.4, -7.4), (-12.6, -5),
        (-13.5, -2.6), (-13.7, 0)]))
    trough = svg.smooth_path(symmetric_outline([
        (-1.8, 0), (-4.6, -1.8), (-7, -4.2), (-9.4, -4.7), (-11.6, -5.9), (-11.5, -3.8), (-12.1, 0)]))
    paint = defs.radial("felt", (middle, 0), 8.4, ((0.5, felt.mid), (1, felt.light)))
    crown = defs.radial("crown", (middle, 0), 4, (
        (0, mix(felt.light, palette.BONE.mid, 0.3)), (0.7, felt.light), (1, felt.mid)))
    hat = defs.shape("hat", (
        svg.path(brim, "none", stroke=INK, stroke_width=3, opacity=0.35)
        + svg.path(brim, paint, **ink_line(INK, 0.9))
        + svg.path(brim, "none", stroke=palette.BONE.light, stroke_width=0.6)
        + svg.path(trough, felt.shadow)
        + svg.circle(middle, 0, 3.9, crown, stroke=INK, stroke_width=0.6)
        + svg.path("M-8.8-2.4A2.4 2.4 0 0 1-8.8 2.4L-11 1.5V-1.5Z", palette.BONE.light, stroke=INK,
                   stroke_width=0.4)
        + svg.path("M-8.2-1h0M-8.2 1h0", "none", stroke=INK, stroke_width=1.3)))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -5, "settle": -2.5}[state]
        gun, flame = svg.use(rifle), ""
        if state == "settle":
            gun += breech
        if state == "discharge":
            flame = muzzle_flash([(15.2, 0), (12.2, -1.7), (9.8, -2.5), (9.4, -4.8), (7.6, -3), (5.4, -3),
                                  (6.2, -1)], 7.6)
        return svg.use(pirate) + svg.group(gun, svg.translate(recoil)) + flame + svg.use(hat)

    bullet = symmetric_outline([(5.6, 0), (4.6, -1.4), (3.6, -1.8), (2.5, -2), (-2, -2), (-2.3, -1.6)])
    trail = svg.polygon([(-15.6, 0), (-4, -3.6), (-4, 3.6)], palette.BONE.light, opacity=0.8)
    shot = trail + svg.group(
        raised_plate(bullet, silver, palette.STEEL_HIGHLIGHT, 0.4, 0.7, 0.35, 0)
        + svg.path("M-.6-1.7V1.7", "none", stroke=SILVER.shadow, stroke_width=0.5), svg.scale(2.5))
    return tower_record(defs, palette.TOWER_COLORS["sniper"], mount, turret, shot)


def crawler_hull(defs: UnitDefs) -> str:
    """The hull of a crawler tractor that points north. Its two tracks are longer than the deck, so the
    outline of this mount is the letter H. The links are light and dusty, the deck is cold and dark."""
    link = Ramp("#5e554c", "#85796b", "#b8ab98")
    links = defs.linear("links", (0, 1.8), (0, 5.85), (
        (0, link.light), (0.14, link.mid), (0.62, link.mid), (0.74, link.shadow), (0.76, INK),
        (1, INK)), spread="repeat")
    dusk = defs.linear("dusk", (0, 1.8), (0, 34.2), (
        (0, INK, 0.3), (0.1, INK, 0), (0.6, INK, 0), (1, INK, 0.45)))
    tracks = "".join(svg.rect(left, 1.8, 8.4, 32.4, links, 2, **ink_line(INK, 0.9))
                     + svg.rect(left, 1.8, 8.4, 32.4, dusk, 2) for left in (3, 24.6))
    deck: list[Point] = [(13.6, 3.4), (22.4, 3.4), (26, 7), (26, 29.4), (23.4, 32), (12.6, 32),
                         (10, 29.4), (10, 7)]
    lamps = "M14 6.6h0M22 6.6h0"
    return (tracks + steel_pad(defs, deck)
            + layered_line(lamps, (INK, 3.4), (STEEL.light, 2.2), (palette.BONE.light, 1.2)))


def shotgun_tank() -> dict[str, Any]:
    """From above: a light copper turret plate with two long sawed-off barrels in front, a walnut stock
    behind and two big red shells on each flank. The two bright barrels, the copper plate and the red
    shells have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "shotgunTank")
    mount = crawler_hull(defs)
    color = palette.TOWER_COLORS["shotgunTank"]
    tan = Ramp(darken(color, 0.35), color, mix(color, palette.BONE.light, 0.55))

    walnut = defs.radial("walnut", (-10, 0), 6, ((0.3, "#8a5a34"), (0.8, "#6e4426"), (1, "#4e2f1b")))
    grain = "M-9-1.2Q-12-1.6-14-.7M-9 0H-14.4M-9 1.2Q-12 1.6-14 .7"
    stock = defs.shape("stock", (
        svg.path("M-7-3-11-2.7Q-15-2.4-15 0T-11 2.7L-7 3Z", walnut, **ink_line(INK, 0.9))
        + svg.path(grain, "none", stroke="#3f2616", stroke_width=0.4)))

    gun_metal = Ramp(mix(STEEL.shadow, STEEL.mid, 0.5), STEEL.light, palette.STEEL_HIGHLIGHT)
    tube = shiny_barrel(defs, "tube", gun_metal, 2.6, "#fff", -2.9)
    # One rectangle holds the ink of both barrels, or the second one would cover the edge of the first.
    ink_block = svg.rect(-2.9, -6.3, 17.7, 12.6, INK, 1)
    barrels = defs.mirrored_shape("barrels", (
        svg.rect(-2, -5.4, 14, 4.9, tube)
        + svg.rect(4.6, -5.9, 1.9, 5.9, palette.COPPER.mid, stroke=INK, stroke_width=0.7)
        + svg.rect(4.95, -3.7, 1.2, 1.7, palette.COPPER.light)
        + svg.rect(11.2, -5.8, 2.9, 5.5, palette.STEEL_HIGHLIGHT, 0.4, stroke=INK, stroke_width=0.6)
        + svg.rect(11.9, -5.5, 1.9, 4.9, tube, 0.2) + svg.rect(12.8, -4.9, 0.8, 3.7, INK, 0.3)))

    # Fresh shells are the brightest red of this world.
    red = defs.height_barrel("red", Ramp(FADED_RED.shadow, "#d1402f", FADED_RED.light), 1.8)
    shell = defs.shape("shell", (
        svg.rect(-2.8, -1.8, 5.6, 3.6, red, 0.5, **ink_line(INK, 0.7))
        + svg.rect(-2.8, -1.8, 1.7, 3.6, palette.HAZARD, 0.4)
        + svg.path("M-1.1-1.8V1.8", "none", stroke=INK, stroke_width=0.4)))

    middle = -3.8
    outline = symmetric_outline([(2, -3.2), (-0.4, -5.8), (-7.2, -5.8), (-9.4, -3.4)])
    top = defs.radial("top", (middle, 0), 7, (
        (0.3, tan.light), (0.7, mix(tan.mid, tan.light, 0.4)), (1, tan.mid)))
    bolts = "M-.4-3.9h0M-.4 3.9h0M-7.2-3.9h0M-7.2 3.9h0"
    plate = defs.shape("plate", (
        raised_plate(outline, mix(tan.mid, tan.shadow, 0.45), tan.light, 1)
        + svg.polygon(inset_outline(outline, 1.5), top, stroke=tan.shadow, stroke_width=0.4)
        + layered_line(bolts, (tan.shadow, 1.5), (tan.light, 0.7))
        + svg.circle(middle, 0, 2.9, tan.shadow, stroke=INK, stroke_width=0.7)
        + svg.circle(middle, 0, 2, tan.mid)
        + layered_line(f"M{middle}-1.1V1.1", (INK, 1.8), (palette.STEEL_HIGHLIGHT, 0.8))))

    def flanks(*places: tuple[float, float, float]) -> str:
        """The same shells (center x, center y, turn) on both sides."""
        return "".join(svg.use(shell, svg.translate(center_x, side * center_y) + svg.rotate(side * turn))
                       for center_x, center_y, turn in places for side in (-1, 1))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -5, "settle": -2.5}[state]
        guns = svg.group(ink_block + svg.use(barrels), svg.translate(recoil))
        fire, shells = "", flanks((-7.2, 7.4, 0), (-0.6, 7.4, 0))
        if state == "discharge":
            fire = muzzle_flash([(12, 0), (14.8, -3.1), (12.4, -4.6), (12, -8.4), (9.6, -6.6),
                                 (6.6, -8)], 9)
        if state == "settle":
            # The two spent shells fly off to the sides.
            shells = flanks((-7.2, 7.4, 0), (5, 11.2, 55))
        return svg.use(stock) + fire + guns + shells + svg.use(plate)

    brass = defs.radial("pellet", (0, 0), 4, ((0, "#fff"), (0.4, BRASS.light), (1, BRASS.shadow)))
    pellet = defs.shape("pellet-shape", svg.circle(0, 0, 3.9, brass, **ink_line(INK, 1.4)))
    shot = "".join(svg.use(pellet, svg.translate(*place)) for place in (
        (10, 0), (1.6, -7), (1.6, 7), (-8.4, -4.7), (-8.4, 4.7)))
    return tower_record(defs, color, mount, turret, shot)
