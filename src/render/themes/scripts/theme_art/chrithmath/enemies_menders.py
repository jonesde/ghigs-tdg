"""The two enemies that heal others. Both carry the same badge, a white cross on a dark disc. Drawn in world
units, facing +X."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import polar, rounded_path
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .enemies_materials import INK, WORLD, mirrored_outline, repainted_path, scalloped_circle


def healing_badge(defs: UnitDefs, radius: float) -> str:
    """A thick cross of piped icing on a dark disc around the origin."""
    chocolate, icing = palette.CHOCOLATE, palette.ICING
    disc = defs.radial("disc", (0, 0), radius, (
        (0, mix(palette.HEALING_DISC, chocolate.light, 0.35)), (0.7, palette.HEALING_DISC),
        (1, chocolate.shadow)))
    reach, half_width = radius * 0.78, radius * 0.27
    corners = [(reach, -half_width), (reach, half_width), (half_width, half_width), (half_width, reach),
               (-half_width, reach), (-half_width, half_width), (-reach, half_width),
               (-reach, -half_width), (-half_width, -half_width), (-half_width, -reach),
               (half_width, -reach), (half_width, -half_width)]
    cross = defs.shape("cross", svg.path(rounded_path(corners, 0.8), None))
    return (svg.circle(0, 0, radius, disc)
            + svg.use(cross, stroke=chocolate.shadow, stroke_width=1.6, opacity=0.8)
            + svg.use(cross, fill=icing.shadow) + svg.use(cross, "scale(.88)", fill=palette.HEALING_CROSS))


def music_box() -> dict[str, Any]:
    """A heart-shaped music box that dances along in two ballet slippers while its big key runs down: a rose
    lacquer lid in a gold rim over dark rose walls, a note inlaid on each lobe, and the badge in the middle."""
    defs = UnitDefs(WORLD, "healer")
    color = palette.ENEMY_COLORS["healer"]
    red, gold, icing = palette.PEPPERMINT, palette.GOLD, palette.ICING
    rose = Ramp(mix(color, red.shadow, 0.55), color, mix(color, icing.light, 0.55))
    raspberry = mix(rose.shadow, INK, 0.25)

    heart = mirrored_outline(
        defs, "heart", "M11.5 0Q11.4-.5 11-.9L5.6-6.7C3.1-9.4-2-10.6-4.7-8.2-7.2-5.6-6-2-2.7 0")
    lacquer = defs.radial("lacquer", (0, 0), 11.5, ((0.45, rose.light), (0.65, color), (1, color)))
    note = "M-4-5.2V-7.7L-1.4-8.4V-6"
    inlay = (svg.path(note, "none", stroke=raspberry, stroke_width=0.7)
             + svg.path("M-4-7.4-1.4-8.1", None, stroke=raspberry, stroke_width=1.2)
             + svg.ellipse(-4.6, -5.1, 1, 0.8, raspberry) + svg.ellipse(-2, -5.9, 1, 0.8, raspberry))
    box = defs.shape("box", (
        svg.use(heart, stroke=INK, stroke_width=3.9) + svg.use(heart, stroke=gold.mid, stroke_width=2.2)
        + svg.use(heart, stroke=raspberry, stroke_width=1.2) + svg.use(heart, fill=gold.light)
        + svg.use(heart, svg.translate(0.1) + svg.scale(0.94, 0.94), fill=rose.shadow)
        + svg.use(heart, svg.translate(0.15) + svg.scale(0.9, 0.9), fill=lacquer)
        + mirrored_pair(svg.path("M1.4-8.1Q3.2-7.4 4.8-5.6", "none", stroke=icing.light, stroke_width=0.8)
                        + inlay)
        + svg.circle(1.4, 0, 6, rose.shadow)
        + svg.group(healing_badge(defs, 5.5), svg.translate(1.4))))
    slipper = defs.shape("slipper", satin_slipper())
    collar = defs.shape("collar", svg.rect(-8, -2, 5, 4, gold.mid, 0.8, **ink_line(INK, 0.7))
                        + svg.path("M-7.1-1.2V1.2", None, stroke=gold.light, stroke_width=0.8))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        kick, wind_up = max(reach, 0), -min(reach, 0)
        slippers = ""
        for side, lag in ((1, 0), (-1, 160)):
            place = svg.translate(3 + 4.4 * pose.stride(lag) + 4.6 * kick - 10 * wind_up,
                                  side * (9 - 4.6 * kick))
            slippers += svg.use(slipper, place + svg.rotate(side * (12 - 14 * kick)) + svg.scale(1, side))
        turned = 20 + 45 * pose.index if pose.action == "walk" else 20 - 60 * reach
        glow = svg.circle(1.4, 0, 6, "none", stroke=gold.light, stroke_width=1.2) if kick == 1 else ""
        # The box leans back over its key, or the shoes would leave the picture when they kick.
        return (slippers + clockwork_key(defs, pose.name, turned) + svg.use(collar)
                + svg.group(svg.use(box) + glow, svg.translate(-3 * kick - 4 * wind_up) + svg.rotate(4 * pose.stride(20))))

    return enemy_record("healer", defs, color, draw)


def clockwork_key(defs: UnitDefs, frame_name: str, degrees: float) -> str:
    """The key behind the box. It turns around the X axis, so its two loops look narrow when they stand on
    edge."""
    gold = palette.GOLD
    width = abs(math.cos(math.radians(degrees)))
    rim, middle = 1.3 + 6 * width, 1.1 + 3.3 * width
    loop = (f"M-8.2 0V-1.1Q-9.2-1.3-8.8{-middle:.2f}-8.6{-rim:.2f}-10.7{-rim:.2f}"
            f"-12.8{-rim:.2f}-12.6{-middle:.2f}-12.2-1.3-11.4-1V0Z")
    markup = svg.path(loop, gold.mid, **ink_line(INK, 0.8))
    if width > 0.3:
        markup += (svg.path(f"M-11.8{-middle:.2f}Q-11.9{0.7 - rim:.2f}-10.7{0.7 - rim:.2f}", "none",
                            stroke=gold.light, stroke_width=0.7)
                   + svg.ellipse(-10.6, -middle, 0.75, 1.5 * width, INK))
    return (svg.path("M-5 0H-9", None, stroke=INK, stroke_width=3.8)
            + defs.placed_pair("key" + frame_name, markup)
            + svg.path("M-5 0H-11.2", None, stroke=gold.light, stroke_width=1.3))


def satin_slipper() -> str:
    """A ballet slipper from above: the light round toe, and the cream trim around the opening for the
    foot."""
    red, icing = palette.PEPPERMINT, palette.ICING
    shoe = "M5 0C5-1.9 3-2.8.6-2.8-2-2.8-4.6-2.4-4.6 0-4.6 2.4-2 2.8.6 2.8 3 2.8 5 1.9 5 0Z"
    return (svg.path(shoe, red.mid, **ink_line(INK, 0.9))
            + svg.path("M4.7 0C4.7-1.4 3.6-2 2.5-2.1V2.1C3.6 2 4.7 1.4 4.7 0Z", red.light)
            + svg.ellipse(-1.2, 0, 2.6, 1.7, red.shadow, stroke=icing.light, stroke_width=0.9))


FLUTE_COUNT = 18
TIN_CENTER = -5.2


def mince_pie() -> dict[str, Any]:
    """A mince pie in its fluted mint tin that pulls itself along with two red oven mitts on striped arms. The
    crimped crust leaves a round hole for the dark filling with the badge."""
    defs = UnitDefs(WORLD, "mender")
    color = palette.ENEMY_COLORS["mender"]
    icing, crust = palette.ICING, palette.GINGERBREAD
    mint = Ramp(mix(color, palette.FIR.shadow, 0.5), color, mix(color, icing.light, 0.5))
    golden = mix(crust.light, palette.GOLD.mid, 0.45)

    def dashes(radius: float, length: float, paint: str, width: float) -> str:
        """One short radial line at every flute, as the dashes of a circle."""
        gap = svg.number(2 * math.pi * radius / FLUTE_COUNT - length)
        return svg.circle(0, 0, radius, "none", stroke=paint, stroke_width=width, stroke_linecap="butt",
                          stroke_dasharray=f"{length:g} {gap}", stroke_dashoffset=length / 2)

    rim = defs.shape("rim", svg.path(scalloped_circle(9.9, FLUTE_COUNT), None))
    enamel = defs.radial("enamel", (0, 0), 11, (
        (0.73, mint.shadow), (0.8, color), (0.89, mint.light), (1, color)))
    baked = defs.radial("baked", (0, 0), 8, (
        (0.62, crust.shadow), (0.68, crust.mid), (0.83, golden), (0.92, crust.light), (1, crust.mid)))
    sugar = "".join(svg.circle(*polar(radius, degrees), size, icing.light) for radius, degrees, size in (
        (6.3, 25, 0.5), (6.1, 52, 0.35), (6.4, 84, 0.5), (6.1, 112, 0.35), (6.4, 145, 0.5)))
    tin = defs.shape("tin", svg.use(rim, stroke=INK, stroke_width=1.8) + svg.use(rim, fill=enamel)
                     + dashes(9.3, 0.4, mint.shadow, 2.6)
                     + svg.path(scalloped_circle(7.3, FLUTE_COUNT), baked, **ink_line(INK, 0.5))
                     + dashes(7.5, 0.5, crust.shadow, 1) + mirrored_pair(sugar)
                     + svg.circle(0, 0, 5.4, INK) + healing_badge(defs, 5.2))
    mitt = defs.shape("mitt", oven_mitt(defs, palette.PEPPERMINT))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        clap, wind_up = max(reach, 0), -min(reach, 0)
        center = TIN_CENTER + clap
        arms, mitts = "", ""
        for side, lag in ((1, 0), (-1, 160)):
            stride = pose.stride(lag)
            wrist_x = 6 + 1.8 * stride + 2.2 * clap - 3 * wind_up
            wrist_y = side * (7 + 3 * wind_up)
            arms += f"M{center + 6:.2f} {side * 6}L{wrist_x:.2f} {wrist_y:.2f}"
            mitts += svg.use(mitt, svg.translate(wrist_x, wrist_y) + svg.rotate(
                side * (60 * wind_up - 30 * clap)) + svg.scale(0.92, 0.92 * side))
        striped = repainted_path(defs, "arms" + pose.name, arms, (
            {"stroke": INK, "stroke_width": 4.6}, {"stroke": icing.light, "stroke_width": 3},
            {"stroke": palette.FIR.mid, "stroke_width": 3, "stroke_dasharray": "1 1.2",
             "stroke_linecap": "butt"}))
        return striped + mitts + svg.use(tin, svg.translate(center) + svg.rotate(6 * pose.stride(15)))

    return enemy_record("mender", defs, color, draw)


def oven_mitt(defs: UnitDefs, cloth: Ramp) -> str:
    """The quilted back of a mitt, fingers forward and the thumb toward the X axis, with a cream cuff at its
    wrist, which is the origin."""
    icing = palette.ICING
    hand = defs.shape("hand", svg.path(
        "M0-2.7 1-2.8C1.4-4.4 2.4-5.9 3.9-5.5 5.2-5.1 4.9-3.7 4.2-2.5 6.7-3 8.7-1.9 8.7.6 8.7 3.5 6.5 4.1"
        " 4 3.9L0 3.3Z", None))
    padding = defs.radial("padding", (4.6, 0.6), 5.4, (
        (0, cloth.light), (0.45, cloth.mid), (1, mix(cloth.mid, cloth.shadow, 0.7))))
    return (svg.use(hand, stroke=INK, stroke_width=2.4) + svg.use(hand, stroke=cloth.light, stroke_width=0.8)
            + svg.use(hand, fill=padding)
            + svg.path("M3-.8 6.4 3.2M5.2-1.6 8.1 2M2.8 2.4 6.2-1.6M4.8 3.4 7.8-.4", None,
                       stroke=cloth.shadow, stroke_width=0.35)
            + svg.rect(-1.4, -3.5, 2.6, 7.4, icing.light, 1.1, **ink_line(INK, 0.8))
            + svg.path("M.7-2.8V3.2", None, stroke=icing.shadow, stroke_width=0.7))


MENDERS: dict[str, Callable[[], dict[str, Any]]] = {"healer": music_box, "mender": mince_pie}
