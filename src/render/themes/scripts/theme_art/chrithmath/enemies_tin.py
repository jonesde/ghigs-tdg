"""Tin plate and enamel: the soldier and the locomotive. Drawn in world units, facing +X."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import irregular_outline, seeded_random
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .enemies_materials import (BRIGHT_FIR, INK, WORLD, across_axis, edged_shape, mirrored_outline,
                                part_shadow)

SHOULDER_X = -3.5


def tin_soldier() -> dict[str, Any]:
    """He marches with his musket at the charge: a tin blue coat with gold epaulettes and white belts
    that cross on the back, a tall black shako with its plume, and black boots that step out in front
    and behind."""
    defs = UnitDefs(WORLD, "minion")
    color = palette.ENEMY_COLORS["minion"]
    tin, icing = palette.TIN, palette.ICING
    cloth = Ramp(mix(tin.shadow, color, 0.45), color, tin.light)

    boot = defs.shape("boot", marching_boot())
    coat = mirrored_outline(defs, "coat", "M2.6 0V-5.6Q2.5-8.4 .2-8.4H-1.4Q-3.3-8.4-3.7-5.8L-4.4-2.6V0")
    back = defs.clip("back", svg.path("M2.6-6H-3.6L-4.4-2.6V2.6L-3.6 6H2.6Z", None))
    enamel = defs.linear("enamel", (-4.4, 0), (2.6, 0), (
        (0, cloth.shadow), (0.3, cloth.mid), (0.5, cloth.light), (0.64, icing.light), (0.76, cloth.mid),
        (1, cloth.shadow)))
    straps = "M3.2-6.4-5.4 1.9M3.2 6.4-5.4-1.9"
    belts = svg.group("".join(svg.path(straps, None, stroke=paint, stroke_width=width)
                              for paint, width in ((cloth.shadow, 2.5), (icing.light, 1.6))),
                      clip_path=back)
    torso = defs.shape("torso", part_shadow(coat, 1.1, 0.35)
                       + edged_shape(coat, enamel, cloth.light, 0.9, 0.4) + belts
                       + mirrored_pair(fringed_epaulette()))
    sleeve = defs.shape("sleeve", svg.path("M-.4-6.2Q4-6.6 5.8-1.8", "none"))
    arm = defs.shape("arm", "".join(
        svg.use(sleeve, stroke=paint, stroke_width=width)
        for paint, width in ((INK, 4.4), (cloth.mid, 3), (cloth.light, 1.1)))
        + svg.circle(6, -0.8, 1.3, icing.light, **ink_line(INK, 0.6)))
    musket = defs.shape("musket", bayonet_musket())
    shako = defs.shape("shako", black_shako(defs))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        lunge = (0.9 if reach > 0 else 3.6) * reach
        thrust = (0.7 if reach > 0 else 5) * reach
        boots = arms = ""
        for side, lag in ((1, -60), (-1, 105)):
            step = 4.6 * pose.stride(lag) if pose.action == "walk" else side * (1.5 + 2.6 * abs(reach))
            boots += svg.use(boot, svg.translate(SHOULDER_X + 1 + step, side * 4.9)
                             + svg.scale(1 + 0.08 * pose.lift(lag)))
            arms += svg.use(arm, svg.translate(1.1) + svg.scale(1, side))
        return (boots + svg.group(
            svg.group(svg.use(musket) + arms, svg.translate(thrust)) + svg.use(torso)
            + svg.use(shako, svg.translate(0.3)),
            svg.translate(SHOULDER_X + lunge) + svg.rotate(-7 * pose.stride(-50))))

    return enemy_record("minion", defs, color, draw)


def marching_boot() -> str:
    """The broad black toe and the heel, seen past the coat."""
    leather, shine = mix(INK, palette.TIN.shadow, 0.35), mix(palette.TIN.shadow, palette.TIN.mid, 0.6)
    sole = "M-2.6-1.5Q-1-1.4 .4-1.8 3.7-2.3 3.8 0 3.7 2.3 .4 1.8-1 1.4-2.6 1.5-4 1.4-4 0-4-1.4-2.6-1.5Z"
    return (svg.path(sole, shine, **ink_line(INK, 0.8))
            + svg.path(sole, leather, transform="scale(.88 .78)")
            + svg.path("M2.2-.7Q2.7 0 2.2 .7", "none", stroke=shine, stroke_width=0.7))


def fringed_epaulette() -> str:
    """A gold pad on the end of the shoulder, whose fringe hangs over the edge."""
    gold = palette.GOLD
    fringe = "M-2.7-7.5-2.6-9.5Q0-10.6 2.6-9.5L2.7-7.5Z"
    strands = "M-2.2-7.6V-9.2M-1.1-7.6V-9.6M0-7.6V-9.7M1.1-7.6V-9.6M2.2-7.6V-9.2"
    return (svg.path(fringe, gold.shadow, **ink_line(INK, 0.8))
            + svg.path(strands, None, stroke=gold.mid, stroke_width=0.75)
            + svg.ellipse(0, -7.2, 2.9, 1.5, gold.light, stroke=gold.shadow, stroke_width=0.5))


def bayonet_musket() -> str:
    """The stock and a small blade at the muzzle. The origin is the middle of the shoulders."""
    wood, tin = palette.WOOD, palette.TIN
    return (svg.path("M9-.6H11.2L13.2 0 11.2 .6H9Z", tin.light, **ink_line(INK, 0.7))
            + svg.path("M1-1H10V1H1Z", wood.mid, **ink_line(INK, 0.7))
            + svg.path("M2 0H9.6", None, stroke=wood.light, stroke_width=0.8))


def black_shako(defs: UnitDefs) -> str:
    """A tall hat from above: the lacquered top in its lace edge, the gold plate and the peak in front,
    and the red plume that leans back."""
    red, gold, tin = palette.PEPPERMINT, palette.GOLD, palette.TIN
    black, gleam = mix(INK, tin.shadow, 0.12), mix(INK, tin.shadow, 0.6)
    top = defs.radial("felt", (1, 0), 3.2, ((0, gleam), (0.75, black), (1, INK)))
    plume = ("M3.8 0Q2.8-1.1 .8-1.3L-2.3-1.6-1.6-.8-3-.6-2.3 0-3 .6-1.6 .8-2.3 1.6 .8 1.3"
             "Q2.8 1.1 3.8 0Z")
    return (svg.circle(1.2, 0, 4.5, INK, opacity=0.3)
            + svg.path("M2.2-3.4Q5.8-3.2 5.8 0 5.8 3.2 2.2 3.4Z", black, **ink_line(INK, 0.5))
            + svg.path("M4.8-1.8Q5.4-.8 5.4 0 5.4 .8 4.8 1.8", "none", stroke=gleam, stroke_width=0.7)
            + svg.circle(1, 0, 3.6, tin.mid, **ink_line(INK, 0.6)) + svg.circle(1, 0, 3.2, top)
            + svg.path("M3.4-1.4H4.6L5.2 0 4.6 1.4H3.4Z", gold.light, **ink_line(INK, 0.4))
            + svg.path(plume, red.mid, **ink_line(INK, 0.4))
            + svg.path("M2.8 0H-1", None, stroke=red.light, stroke_width=0.7))


COUPLING = -7.5


def toy_locomotive() -> dict[str, Any]:
    """A long brass boiler with one big chimney, the red cowcatcher ahead, the green cab roof, and a
    tender full of coal that swings behind. Bright rods push the wheels at both sides."""
    defs = UnitDefs(WORLD, "runner")
    color = palette.ENEMY_COLORS["runner"]
    tin, gold = palette.TIN, palette.GOLD
    brass = Ramp(mix(color, gold.shadow, 0.7), color, mix(gold.light, palette.ICING.light, 0.3))

    wheel = defs.shape("wheel", svg.rect(-2.2, -1.7, 4.4, 3.4, tin.shadow, 1, **ink_line(INK, 0.7)))
    rod_line = "M-3 0H3"
    rod = defs.shape("rod", "".join(
        svg.path(rod_line, None, stroke=paint, stroke_width=width)
        for paint, width in ((INK, 2.7), (tin.light, 1.5))) + "".join(
            svg.circle(place, 0, 0.45, tin.shadow) for place in (-3, 3)))
    catcher = defs.shape("catcher", cowcatcher(defs))
    ram = defs.shape("ram", mirrored_pair("".join(
        svg.path("M2-2.2H8", None, stroke=paint, stroke_width=width)
        for paint, width in ((INK, 2.8), (tin.mid, 1.5)))))
    engine = defs.shape("engine", engine_body(defs, brass))
    tender = defs.shape("tender", coal_tender(defs, brass))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        surge = (0.6 if reach > 0 else 4) * reach + 0.3 * pose.stride(90)
        thrust = (1.7 if reach > 0 else 3) * reach - 0.5
        rolled = 2.2 * (pose.index % 4) / 4
        running_gear = treads = ""
        for wheel_x, wheel_y in ((-1.6, 5.2), (3.9, 5.2), (-1.6, -5.2), (3.9, -5.2)):
            running_gear += svg.use(wheel, svg.translate(wheel_x, wheel_y))
            for tread_x in (wheel_x + rolled - 1.9, wheel_x + rolled + 0.3):
                treads += f"M{svg.numbers((tread_x, wheel_y - 1.2))}v2.4"
        running_gear += svg.path(treads, None, stroke=tin.mid, stroke_width=0.8)
        for side, lag in ((1, 0), (-1, 110)):
            running_gear += svg.use(
                rod, svg.translate(1.2 + 2.2 * pose.stride(lag) + 2 * reach, side * 6.6))
        tender_place = (svg.translate(COUPLING - 0.3 * pose.stride(90) + 0.6 * min(reach, 0))
                        + svg.rotate(7 * pose.stride(40)))
        return (svg.use(tender, tender_place)
                + svg.group(svg.use(ram) + svg.use(catcher, svg.translate(thrust)) + running_gear
                            + svg.use(engine), svg.translate(surge)))

    return enemy_record("runner", defs, color, draw)


def cowcatcher(defs: UnitDefs) -> str:
    """A red wedge of bars that spread from the beam to its edge."""
    red = palette.PEPPERMINT
    wedge = mirrored_outline(defs, "wedge",
                             "M10.8 0Q10.7-1 10.1-1.7L7.6-5.2Q6.9-6 6-5.8 5.1-5.6 5.1-4.7V0")
    bars = "M6.6-3.8 7.9-3.5M7-1.7 9.4-1.5M7 1.7 9.4 1.5M6.6 3.8 7.9 3.5"
    return (edged_shape(wedge, red.mid, red.light, 0.8, 0.6)
            + svg.path(bars, None, stroke=mix(red.shadow, INK, 0.4), stroke_width=1))


def engine_body(defs: UnitDefs, brass: Ramp) -> str:
    fir = BRIGHT_FIR
    green = Ramp(fir.mid, mix(fir.mid, fir.light, 0.55), fir.light)
    boiler = mirrored_outline(defs, "boiler", "M6.2 0V-2.6Q6.1-3.9 4.8-4H-4.4V0")
    barrel = across_axis(defs, "boiler-brass", 4, (
        (0.06, palette.ICING.light), (0.2, brass.light), (0.38, brass.mid), (0.75, brass.mid),
        (1, mix(brass.mid, brass.shadow, 0.7))))
    cab_shadow = svg.rect(-4.2, -3.8, 1.8, 7.6, INK, opacity=0.35)
    chimney = (svg.circle(3.1, 0, 3.5, INK, opacity=0.35)
               + svg.circle(3.1, 0, 2.8, brass.light, **ink_line(INK, 0.6))
               + svg.circle(3.1, 0, 2.2, brass.mid) + svg.circle(3.1, 0, 1.7, INK))
    dome = (svg.circle(-1.7, 0, 1.8, INK, opacity=0.25)
            + svg.circle(-1.7, 0, 1.1, brass.light, **ink_line(brass.shadow, 0.5)))
    lamp = svg.path("M6.2-1.6Q8-1.4 8 0 8 1.4 6.2 1.6Z", palette.ICING.light, **ink_line(INK, 0.5))
    roof = mirrored_outline(defs, "roof", "M-4 0V-5.3Q-4.1-6.3-5-6.4H-6.8Q-7.7-6.3-7.7-5.3V0")
    roof_paint = across_axis(defs, "roof-green", 6.2, (
        (0, green.light), (0.3, green.mid), (0.75, green.mid), (1, green.shadow)))
    return (edged_shape(boiler, barrel, brass.light, 0.7, 0.35) + cab_shadow + chimney + dome + lamp
            + edged_shape(roof, roof_paint, green.light, 0.8, 0.5)
            + svg.path("M-5.8-4.4V4.4", None, stroke=green.shadow, stroke_width=0.6))


def coal_tender(defs: UnitDefs, brass: Ramp) -> str:
    """Drawn behind the coupling, which is its origin."""
    black, glint = mix(INK, palette.TIN.shadow, 0.2), mix(INK, palette.TIN.shadow, 0.75)
    box = mirrored_outline(defs, "box", "M-.4 0V-3.9Q-.5-4.7-1.4-4.8H-3.7Q-4.5-4.7-4.5-3.9V0")
    random_source = seeded_random(WORLD, "coal")
    coal = ""
    for center_x, center_y, radius in ((-3.1, -2.6, 1), (-1.9, -2, 1), (-3, -0.4, 1.1),
                                       (-1.8, 0.4, 1), (-3.1, 1.7, 1), (-2, 2.6, 1)):
        lump = irregular_outline(random_source, (center_x, center_y), radius, radius, 6, 0.2)
        coal += svg.polygon(lump, black, 1, stroke=INK, stroke_width=0.35)
        coal += svg.polygon([lump[0], lump[1], (center_x, center_y), lump[5]], glint, 1)
    return (svg.line(1.4, 0, -2, 0, INK, 2.4) + svg.line(1.4, 0, -2, 0, palette.TIN.mid, 1)
            + edged_shape(box, brass.mid, brass.light, 0.9, 0.4)
            + svg.rect(-3.6, -3.9, 2.5, 7.8, INK, 0.7) + coal)
