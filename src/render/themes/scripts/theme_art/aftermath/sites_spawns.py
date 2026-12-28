"""The hatch in the road from which the enemies come: closed, half open and open."""

from __future__ import annotations

from .. import svg
from ..color import darken, lighten, mix
from ..images import tile_image
from ..outline import polar
from ..shading import UnitDefs, ink_line, lit_edges
from ..svg import Point
from . import palette
from .sites_parts import BONE, INK, RUST, STEEL, WORLD
from .towers_parts import layered_line

CENTER: Point = (19.2, 19.2)
SHAFT_RADIUS = 10.4
TOXIC = "#8adf6a"
# How far the lid has turned up on its hinge: the share of its depth that shows from above, the distance
# of its middle from the middle of the shaft, and how much of its edge shows on the open side.
LID_VIEWS = {"closed": (1.0, 0.0, 0.0), "transition": (0.58, 5, 1.9), "open": (0.2, 14.6, 2.2)}


def road_plate(defs: UnitDefs) -> str:
    corners: list[Point] = [(4.6, 1.8), (31.4, 1.8), (34.2, 4.6), (34.2, 31.4), (31.4, 34.2), (4.6, 34.2),
                            (1.8, 31.4), (1.8, 4.6)]
    iron = lighten(mix(STEEL.shadow, palette.SCRAP_WOOD.mid, 0.4), 0.14)
    face = defs.linear("plate", (2, 2), (34, 34), (
        (0, mix(iron, STEEL.light, 0.3)), (0.5, iron), (1, darken(iron, 0.3))))
    bar = defs.shape("bar", (
        svg.path("M-3.4-1.3H2.6L3.4-.5 2.8 1.3H-3.4Z", palette.HAZARD, **ink_line(INK, 0.6))
        + svg.path("M-1.9-1.2-.9 1.2M.7-1.2 1.7 1.2", "none", stroke=INK, stroke_width=0.9)))
    bars = "".join(svg.use(bar, svg.translate(*place) + svg.rotate(turn))
                   for place, turn in (((29.3, 6.7), 45), ((29.9, 29.9), 135), ((6.7, 29.3), 225)))
    return (svg.polygon(corners, face, **ink_line(INK, 0.8))
            + lit_edges(corners, STEEL.light, INK, 1.1)
            + svg.path("M5 14.6Q6.4 18 5.4 24 4.6 21 4 24.6 3.4 19 5 14.6ZM15 31Q19 30 25 31.4 21 31.6 23 32.6"
                       " 17 32.4 15 31Z", RUST.mid, opacity=0.8)
            + layered_line("M5 14.6h0M15 31.2h0", (INK, 2), (STEEL.light, 1.1)) + bars)


def shaft(defs: UnitDefs, state: str) -> str:
    """The rungs come closer together and shorter on the way down. Only the open hatch shows them."""
    collar = defs.linear("collar", (10, 10), (28, 28), (
        (0, STEEL.light), (0.5, STEEL.mid), (1, STEEL.shadow)))
    ring = svg.circle(*CENTER, SHAFT_RADIUS + 1.2, collar, **ink_line(INK, 0.7))
    if state == "closed":
        return ring
    if state == "transition":
        depth = defs.radial("shaft", CENTER, SHAFT_RADIUS, (
            (0.72, "#000"), (0.9, darken(TOXIC, 0.75)), (1, darken(TOXIC, 0.1))))
        return ring + svg.circle(*CENTER, SHAFT_RADIUS, depth, stroke=INK, stroke_width=0.6)
    halo = defs.radial("halo", CENTER, 15.4, ((0.72, TOXIC, 0.5), (1, TOXIC, 0)))
    depth = defs.radial("shaft", CENTER, SHAFT_RADIUS, (
        (0, "#000"), (0.5, "#000"), (0.78, darken(TOXIC, 0.6)), (0.9, TOXIC), (1, "#d2ffb0")))
    rungs = "".join(f"M{svg.numbers((CENTER[0] - width, CENTER[1] + place))}h{svg.number(2 * width)}"
                    for place, width in ((7.4, 3.6), (4.6, 2.8), (2.3, 2.1), (0.5, 1.5)))
    rails = (f"M{svg.numbers((CENTER[0] - 4.2, CENTER[1] + 9.6))}l2.9-10.4"
             f"M{svg.numbers((CENTER[0] + 4.2, CENTER[1] + 9.6))}l-2.9-10.4")
    steel = defs.linear("ladder", (0, CENTER[1] + 9), (0, CENTER[1] - 1), (
        (0, palette.STEEL_HIGHLIGHT), (0.45, STEEL.light), (1, "#20281e")))
    return (svg.circle(*CENTER, 15.4, halo) + ring
            + svg.circle(*CENTER, SHAFT_RADIUS, depth, stroke=INK, stroke_width=0.6)
            + layered_line(rails + rungs, ("#050805", 2.6), (steel, 1.3)))


def lid(defs: UnitDefs, state: str) -> str:
    """The lid around the origin with its hinge at -X, narrowed by the view, then turned to the
    north-west."""
    share, distance, edge = LID_VIEWS[state]
    place = svg.translate(*polar(distance, 225, CENTER)) + svg.rotate(45)
    narrowed = svg.scale(share, 1)
    # The raised lid leans toward the light in the north-west.
    paint = {"closed": (RUST.light, RUST.mid, mix(RUST.shadow, RUST.mid, 0.3)),
             "transition": (mix(RUST.light, BONE.light, 0.4), RUST.light, RUST.mid),
             "open": (RUST.light, RUST.mid, RUST.shadow)}[state]
    rust = defs.linear("lid", (-10, 0), (10, 0), ((0, paint[0]), (0.4, paint[1]), (1, paint[2])))
    disc = svg.circle(0, 0, 10.4, RUST.light, **ink_line(INK, 0.8)) + svg.circle(0, 0, 9.7, rust)
    if state == "open":
        disc += svg.circle(0, 0, 7.2, RUST.shadow, stroke=INK, stroke_width=0.7)
    else:
        bolts = "".join(f"M{svg.numbers(polar(8.4, 45 * index + 22.5))}h0" for index in range(8))
        spokes = "".join(f"M0 0L{svg.numbers(polar(6, 72 * index - 45))}" for index in range(5))
        disc += (layered_line(bolts, (INK, 1.9), (RUST.light, 1))
                 + svg.circle(0.8, 0, 6.2, INK, opacity=0.35)
                 + layered_line(spokes + "M0-4.6a4.6 4.6 0 1 0 .01 0Z", (INK, 2.9), (BONE.shadow, 1.7),
                                (BONE.light, 1.1))
                 + svg.circle(0, 0, 1.6, BONE.light, stroke=INK, stroke_width=0.5))
    # The thickness of the lid shows on the side that has come up.
    side = svg.group(svg.circle(0, 0, 10.4, RUST.shadow, **ink_line(INK, 0.8)),
                     svg.translate(edge) + narrowed) if edge else ""
    cast = svg.circle(0, 0, 11, "#000", opacity=0.5, transform=(
        svg.translate(1.6, 2.2) + place + svg.translate(edge) + narrowed)) if edge else ""
    hinge = (layered_line("M7.4 12.6 12.6 7.4", (INK, 5.4), (STEEL.mid, 3.8), (STEEL.light, 1.6))
             if state != "open" else "")
    return cast + hinge + svg.group(side + svg.group(disc, narrowed), place)


def spawn_hatch(state: str) -> str:
    defs = UnitDefs(WORLD, f"spawn-{state}")
    return tile_image(road_plate(defs) + shaft(defs, state) + lid(defs, state), defs.markup)
