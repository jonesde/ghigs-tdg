"""The large flyers: a tumbler doll under a dome, a tin star, and a goose that carries a nest of soldiers.
Drawn in world units, facing +X."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import Pose, enemy_record
from ..outline import polar, regular_polygon, seeded_random
from ..shading import UnitDefs, ink_line, mirrored_pair
from . import palette
from .enemies_materials import INK, WORLD, edged_shape, mirrored_outline, ribbon_bow

DOME_CENTER, DOME_RADIUS, BALL_RADIUS = 1.2, 9.2, 7.8
HEAD_CENTER, HUB_CENTER = 2.6, -5.6
BLADE_LENGTH = 10


def roly_poly() -> dict[str, Any]:
    """A fir green tumbler doll with a gold belt under a clear dome. She wears a cream hood around her
    wooden head and holds both mittens out in front. On her back turns a rotor with two wide striped blades,
    which pass beneath the hood."""
    defs = UnitDefs(WORLD, "aegis")
    color = palette.ENEMY_COLORS["aegis"]
    icing, gold, red, fir = palette.ICING, palette.GOLD, palette.PEPPERMINT, palette.FIR
    mint = palette.MINT_ICE

    lacquer = defs.radial("lacquer", (0, 0), BALL_RADIUS, (
        (0.4, color), (0.72, mix(fir.mid, color, 0.45)), (0.9, fir.mid), (1, fir.shadow)))
    belt = "M1.4-7.7Q-1.4 0 1.4 7.7"
    ball = defs.shape("ball", (
        svg.circle(0, 0, DOME_RADIUS, mint.light, **ink_line(INK, 1))
        + svg.circle(0, 0, DOME_RADIUS - 0.7, mix(mint.shadow, fir.shadow, 0.45))
        + svg.circle(0, 0, BALL_RADIUS, lacquer)
        + svg.path(belt, "none", stroke=fir.shadow, stroke_width=2.8, stroke_linecap="butt")
        + svg.path(belt, "none", stroke=gold.mid, stroke_width=2, stroke_linecap="butt")
        + svg.path(belt, "none", stroke=gold.light, stroke_width=0.7, stroke_linecap="butt")
        + mirrored_pair(svg.path("M-4.8-6A7.7 7.7 0 0 1 .2-7.7 8.3 8.3 0 0 0-4.8-6Z", icing.light,
                                 stroke=icing.light, stroke_width=0.7))))
    head = defs.shape("head", hooded_head(defs))
    mitten = defs.shape("mitten", (
        svg.path("M-3 0H0", None, stroke=INK, stroke_width=5.6)
        + svg.path("M-3 0H0", None, stroke=fir.light, stroke_width=3.8)
        + svg.path("M0-2.1 1.3-2.4C1.6-4.2 3.6-4 3.3-2.3 4.9-1.8 5.3-.8 5.2.4 5 2.4 3.4 2.7 0 2.3Z",
                   icing.light, **ink_line(INK, 0.9))
        + svg.rect(-1, -2.5, 1.8, 5, red.mid, 0.7, **ink_line(INK, 0.7))))
    blade = defs.shape("blade", rotor_blade())
    rotor = defs.shape("rotor", (
        svg.use(blade) + svg.use(blade, "scale(-1)")
        + svg.circle(0, 0, 2, gold.mid, **ink_line(INK, 0.7)) + svg.circle(0, 0, 1, gold.light)))

    def draw(pose: Pose) -> str:
        punch, wind_up = max(pose.reach, 0), -min(pose.reach, 0)
        mittens = ""
        for side, lag in ((1, 0), (-1, 150)):
            place = svg.translate(6.4 + 0.8 * pose.stride(lag) + 1.4 * punch - 8 * wind_up,
                                  side * (5 - 2.2 * punch + 4 * wind_up))
            mittens += svg.use(mitten, place + svg.scale(1, side))
        turned = 45 + 22.5 * pose.index if pose.action == "walk" else (90, 20, 35)[pose.index]
        lean = 0.6 * pose.stride(60) + 1.2 * punch - 2 * wind_up
        return svg.group(
            svg.use(ball) + mittens + svg.use(rotor, svg.translate(HUB_CENTER) + svg.rotate(turned))
            + svg.use(head, svg.translate(HEAD_CENTER + lean) + svg.scale(0.95)),
            svg.translate(DOME_CENTER - 11 * wind_up + 0.2 * punch))

    return enemy_record("aegis", defs, color, draw)


def hooded_head(defs: UnitDefs) -> str:
    """A wooden doll's head from above: the hood around it, painted hair that runs out from the crown, and
    in front of the hair the brow with two red cheeks."""
    icing, wood, ginger = palette.ICING, palette.WOOD, palette.GINGERBREAD
    skin = mix(wood.light, icing.light, 0.5)
    hood = defs.radial("hood", (0, 0), 5.3, ((0.7, icing.shadow), (0.88, icing.light), (1, icing.mid)))
    hair = defs.radial("hair", (-1, 0), 4.6, (
        (0, ginger.shadow), (0.5, mix(ginger.shadow, palette.CHOCOLATE.light, 0.4)),
        (1, palette.CHOCOLATE.light)))
    strands = "M-1.2-.6Q.2-.8 1.4-1.8M-1.7-.9Q-1.3-2-.2-3"
    return (svg.circle(-0.3, 0, 6.4, INK, opacity=0.35)
            + svg.circle(0, 0, 5.2, hood, **ink_line(INK, 0.7))
            + svg.circle(1.3, 0, 4.3, skin, **ink_line(INK, 0.5))
            + mirrored_pair(svg.circle(4, -2, 1.05, palette.PEPPERMINT.mid))
            + svg.path("M1-3.9Q2.5-2.2 2.3 0 2.5 2.2 1 3.9A3.9 3.9 0 1 1 1-3.9Z", hair)
            + mirrored_pair(svg.path(strands, "none", stroke=ginger.mid, stroke_width=0.45)))


def rotor_blade() -> str:
    """A wide paddle along X with two red stripes."""
    icing, red = palette.ICING, palette.PEPPERMINT
    end = BLADE_LENGTH
    paddle = f"M0-.9 4-1.8 {end - 1.6}-2.2Q{end}-2.1 {end} 0 {end} 2.1 {end - 1.6} 2.2L4 1.8 0 .9Z"
    return (svg.path(paddle, icing.light, **ink_line(INK, 0.9))
            + svg.path("M3-1.6 5-1.9V1.9L3 1.6ZM7-2.1 9-2.2V2.2L7 2.1Z", red.mid))


NAVY = "#1c2a5c"
STAR_CENTER = -1


def frost_star() -> dict[str, Any]:
    """A massive tin treetop star that flies: four icy blue points swept back as wings, a long one in front
    that is dipped in gold, three short ones between them, and a round gold and white keep in the middle."""
    defs = UnitDefs(WORLD, "skyhold")
    color = palette.ENEMY_COLORS["skyhold"]
    frost = Ramp(mix(color, NAVY, 0.45), color, mix(color, palette.ICING.light, 0.62))
    wing = defs.shape("wing", star_wing(defs, "wing", 17.4, 4.7, 3, frost))
    deep = Ramp(mix(NAVY, color, 0.25), frost.shadow, color)
    short = defs.shape("short", star_wing(defs, "short", 15, 4.2, 0, deep))
    ram = defs.shape("ram", golden_ram(defs, frost))
    keep = defs.shape("keep", round_keep(defs, frost))

    def draw(pose: Pose) -> str:
        thrust, wind_up = max(pose.reach, 0), -min(pose.reach, 0)
        front = 52 + 7 * pose.stride() + 44 * thrust - 18 * wind_up
        rear = 132 + 7 * pose.stride(100) + 10 * wind_up
        between = (front + rear) / 2 + 1 + 5 * thrust
        places = [(short, svg.rotate(180))]
        places += [(point, svg.scale(1, side) + svg.rotate(degrees))
                   for point, degrees in ((short, between), (wing, rear), (wing, front))
                   for side in (1, -1)]
        places.append((ram, svg.translate(1.4 * thrust - 11 * wind_up)))
        return svg.group("".join(svg.use(point, place) for point, place in places)
                         + svg.use(keep, svg.rotate(5.625 * pose.index if pose.action == "walk" else 0)),
                         svg.translate(STAR_CENTER - thrust - 3 * wind_up))

    return enemy_record("skyhold", defs, color, draw)


def star_wing(defs: UnitDefs, name: str, length: float, half_width: float, sweep: float,
              ramp: Ramp) -> str:
    """A point of the star along X, folded from tin along one ridge. The slope of negative y is the light
    one, and it lies in front once the point is turned to the side. `sweep` bends the tip to the rear."""
    tip, front, rear = (length, sweep), (6, -half_width), (6, half_width)
    outline = svg.polygon_path([tip, front, (0, 0), rear])
    lit = defs.linear(name + "-lit", (5, 0), tip, ((0, ramp.mid), (0.45, ramp.light), (1, ramp.light)))
    dim = defs.linear(name + "-dim", (5, 0), tip, ((0, ramp.shadow), (1, mix(ramp.shadow, ramp.mid, 0.45))))
    return (svg.path(outline, None, stroke=INK, stroke_width=3.2)
            + svg.path(outline, ramp.light, stroke=ramp.light, stroke_width=1.3)
            + svg.polygon([tip, front, (0, 0)], lit) + svg.polygon([tip, (0, 0), rear], dim)
            + svg.path(f"M5 {5 * sweep / length}L{length - 1} {sweep * (length - 1) / length}", None,
                       stroke=palette.ICING.light, stroke_width=0.45))


def golden_ram(defs: UnitDefs, ramp: Ramp) -> str:
    """The front point of the star, twice as heavy as the others, with its two slopes dipped in gold."""
    gold = palette.GOLD
    outline = "M17.8 0 6-5.6 0 0 6 5.6Z"
    dipped = "M17.8 0 9.6-3.9 11.4 0 9.6 3.9Z"
    slope = defs.linear("slope", (0, 0), (0, 5.6), ((0, ramp.light), (1, ramp.mid)), "reflect")
    leaf = defs.linear("leaf", (0, 0), (0, 3.9), (
        (0, gold.light), (0.25, gold.mid), (1, gold.shadow)), "reflect")
    return (svg.path(outline, None, stroke=INK, stroke_width=3.2)
            + svg.path(outline, ramp.light, stroke=ramp.light, stroke_width=1.3) + svg.path(outline, slope)
            + svg.path(dipped, gold.light, stroke=gold.light, stroke_width=1.3) + svg.path(dipped, leaf)
            + svg.path("M6 0H16.6", None, stroke=palette.ICING.light, stroke_width=0.5))


def round_keep(defs: UnitDefs, ramp: Ramp) -> str:
    """The keep of the star from above: a heavy round gold wall around a white roof with eight slopes."""
    gold, icing = palette.GOLD, palette.ICING
    wall = defs.radial("wall", (0, 0), 7.4, ((0.66, gold.shadow), (0.76, gold.mid), (0.86, gold.light),
                                             (0.92, gold.mid), (1, gold.shadow)))
    roof = regular_polygon((0, 0), 4.8, 8, 22.5)
    slopes = "".join(svg.polygon([(0, 0), roof[index - 1], roof[index]], ramp.light)
                     for index in range(0, 8, 2))
    return (svg.circle(0, 0, 9, INK, opacity=0.3)
            + svg.circle(0, 0, 7.4, wall, **ink_line(INK, 0.8))
            + svg.polygon(roof, icing.light, **ink_line(INK, 0.6)) + slopes
            + svg.circle(0, 0, 1.3, gold.mid, **ink_line(gold.shadow, 0.5)))


NEST_CENTER = -4.2
SEATS = ((3, 0), (-3.1, 3.5), (-3.1, -3.5))


def ginger_brood() -> dict[str, Any]:
    """A gingerbread goose in flight with an icing line along her feathered wings and a gold bill on a long
    neck. In the dark nest on her back sit three soldiers, of whom only the big red hats show."""
    defs = UnitDefs(WORLD, "broodwing")
    color = palette.ENEMY_COLORS["broodwing"]
    icing, gold = palette.ICING, palette.GOLD
    ginger = Ramp(palette.GINGERBREAD.shadow, color, mix(color, palette.GINGERBREAD.light, 0.7))

    wing = defs.shape("wing", iced_cookie(defs, "wing", (
        "M5.2 1.5C6.8-3.4 6.2-9 1.8-13.4Q0-14.8-1.3-13.4L-2-11.8Q-5-12.6-4.9-9.2-7.8-9.4-7.4-6.2"
        "-10-5.8-8.8-2.6L-7.4 1.5Z"), ginger)
        + svg.path("M1.6-10.4Q2.4-7 .8-3.4M-2-9.2Q-1.2-6.4-2.6-3.4", "none", stroke=icing.light,
                   stroke_width=0.9)
        + svg.path("M3.2-7v.1M2.8-2v.1M-.4-6v.1M-.2-11v.1M-4.4-6.6v.1M-5.6-4v.1", None, stroke=ginger.shadow,
                   stroke_width=0.7))
    tail = defs.shape("tail", iced_cookie(defs, "tail", (
        "M2-2.6-4-5.6Q-7-6-6.4-2.8-8.4 0-6.4 2.8-7 6-4 5.6L2 2.6Z"), ginger))
    neck = mirrored_outline(defs, "neck", (
        "M13.6 0C13.6-1.8 12.4-3.1 10.6-3.1 9-3.1 8.6-1.9 7.6-1.7 5.4-1.6 3.4-2.6 1-4.7L-2.6-6.8V0"))
    crumb = defs.radial("crumb", (0, 0), 13, ((0.4, ginger.mid), (0.8, ginger.light), (1, ginger.mid)))
    bill = "M11.8-2.7Q15-2 17.4-1.2 18 0 17.4 1.2 15 2 11.8 2.7Z"
    head = defs.shape("head", (
        svg.path(bill, gold.mid, **ink_line(INK, 0.8))
        + svg.path("M14 0H16.4", None, stroke=gold.light, stroke_width=1.2)
        + edged_shape(neck, crumb, icing.light, 0.9, 0.55)
        + mirrored_pair(svg.circle(11, -2, 0.9, INK) + svg.circle(11.2, -2.2, 0.3, icing.light))
        + svg.ellipse(5.3, 0, 1.6, 2.6, INK, opacity=0.25)
        + svg.group(ribbon_bow(palette.FIR), "translate(5.6)scale(1.1)")))
    nest = defs.shape("nest", dark_nest(defs))
    hat = defs.shape("hat", soldier_hat(defs))

    def draw(pose: Pose) -> str:
        reach = pose.reach
        peck, wind_up = max(reach, 0), -min(reach, 0)
        turn = math.radians(pose.cycle())
        span = 0.86 + 0.14 * math.cos(turn) if pose.action == "walk" else 0.98 - 0.45 * wind_up
        sweep = 10 * math.sin(turn) if pose.action == "walk" else 22 * peck - 24 * wind_up
        wings = "".join(svg.use(wing, svg.scale(1, side) + svg.translate(0, -4) + svg.rotate(-sweep)
                                + svg.scale(1, span)) for side in (1, -1))
        hats = "".join(
            svg.use(hat, svg.translate(NEST_CENTER + place_x + 0.4 * pose.stride(lag), place_y)
                    + svg.scale(0.96 + 0.1 * pose.lift(lag) - 0.25 * wind_up + 0.12 * peck))
            for (place_x, place_y), lag in zip(SEATS, (0, 120, 240)))
        fan = 1 + 0.12 * pose.stride(60) + 0.25 * peck
        return (svg.use(tail, svg.translate(-10.4) + svg.scale(1, fan)) + wings
                + svg.use(head, svg.translate(0.5 * pose.stride(90) + 1.1 * peck - 9 * wind_up - 0.9))
                + svg.use(nest, svg.translate(NEST_CENTER)) + hats)

    return enemy_record("broodwing", defs, color, draw)


def iced_cookie(defs: UnitDefs, name: str, outline: str, dough: Ramp) -> str:
    """A flat piece of gingerbread with a baked edge and one icing line that follows it."""
    icing = palette.ICING
    inside = defs.clip(name + "-inside", svg.path(outline, None))
    shape = defs.shape(name + "-outline", svg.path(outline, None))
    bands = ((dough.shadow, 6.4), (icing.shadow, 5.6), (icing.light, 4.8), (dough.mid, 1.9),
             (dough.light, 0.7))
    return (svg.use(shape, stroke=INK, stroke_width=1.8)
            + svg.group(svg.use(shape, fill=dough.mid) + "".join(
                svg.use(shape, fill="none", stroke=paint, stroke_width=width) for paint, width in bands),
                None, clip_path=inside))


def dark_nest(defs: UnitDefs) -> str:
    """A round nest of chocolate twigs around a hollow that is nearly black."""
    chocolate, wood = palette.CHOCOLATE, palette.WOOD
    random_source = seeded_random(WORLD, "nest")
    twigs = ""
    for index in range(13):
        degrees = 360 * index / 13 + random_source.uniform(-6, 6)
        start, bend, end = polar(6.9, degrees), polar(8.1, degrees + 11), polar(7.9, degrees + 25)
        twigs += f"M{svg.numbers(start)}Q{svg.numbers((*bend, *end))}"
    return (svg.circle(0, 0, 9.6, INK, opacity=0.3)
            + svg.circle(0, 0, 8.2, chocolate.light, **ink_line(INK, 0.9))
            + svg.path(twigs, "none", 1, stroke=mix(wood.shadow, wood.mid, 0.5), stroke_width=0.9)
            + svg.circle(0, 0, 6.8, chocolate.shadow))


def soldier_hat(defs: UnitDefs) -> str:
    """The tall red hat of a toy soldier from above: a black visor with gold trim in front, the round red top
    and a gold button."""
    red, gold = palette.PEPPERMINT, palette.GOLD
    felt = defs.radial("felt", (0, 0), 2.9, (
        (0.6, red.mid), (0.8, mix(red.mid, red.light, 0.5)), (1, red.shadow)))
    return (svg.path("M.4-2.9C5.2-2.7 5.2 2.7 .4 2.9Z", INK, stroke=INK, stroke_width=1.9)
            + svg.path("M.4-2.9C5.2-2.7 5.2 2.7 .4 2.9Z", INK, stroke=gold.mid, stroke_width=0.8)
            + svg.circle(0, 0, 2.9, felt, **ink_line(INK, 0.6))
            + svg.circle(0, 0, 1, gold.mid, **ink_line(red.shadow, 0.4))
            + svg.circle(0, 0, 0.55, gold.light))


HEAVY_FLYERS: dict[str, Callable[[], dict[str, Any]]] = {
    "aegis": roly_poly, "skyhold": frost_star, "broodwing": ginger_brood}
