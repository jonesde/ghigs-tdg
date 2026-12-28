"""The base of Sand and Regret: a stranded tour bus with a beach terrace."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, mix
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .bases_parts import (INK, TRANSPOSED, WORLD, cast_shadow, finished_base, ink, plank_floor,
                          row_outline, sentry_pads)
from .towers_parts import layered_line

STEEL = palette.STEEL
RUST = palette.RUST
BONE = palette.BONE
DECK_WOOD = Ramp("#9c7a4b", "#c9a873", "#e2c898")
DRIFTWOOD = Ramp("#85775f", "#b0a187", "#d6cbb0")
SAND = Ramp("#b98f58", "#e4c48b", "#f8e7ba")
SAGE = Ramp("#3f6f5e", "#7fb598", "#cdeacb")
CORAL = Ramp("#a8452f", "#e2745a", "#f7a88c")
GLASS = "#1d2f3a"
CREAM = "#f7ecd2"

BUS_PLACE = "translate(55.6 40.4)rotate(-10)"
UMBRELLA_CENTER: Point = (66.4, 68)


def beach_deck(defs: UnitDefs) -> str:
    """Honey-colored boards of unequal length. They are drawn transposed, so they run north to south."""
    source = seeded_random(WORLD, "beach-deck")
    rows = [(source.choice((2, 2.9, 3.8)), 108 - source.choice((3, 3.9, 4.8))) for _ in range(13)]
    top, width = 2.2, 102.6 / 13
    outline = row_outline(defs, top, width, rows)
    floor = plank_floor(defs, source, DECK_WOOD, top, width, rows, (34, 70))
    shadow = svg.use(outline, "translate(2 1.6)", fill="#0007")
    return svg.group(shadow + svg.use(outline, None, **ink(0.9)) + floor, TRANSPOSED)


def rope_fence(defs: UnitDefs) -> str:
    """A slack rope from post to post around the deck, clear of the pads."""
    side = "M5.6 5.6Q21 2.6 36 4.9 54 2.6 72 4.9 87 2.6 102.4 5.6"
    rope = defs.shape("rope", svg.path(side, "none"))
    turns = ("", "translate(0 108)scale(1 -1)", TRANSPOSED, "translate(108)rotate(90)")
    strands = "".join(svg.use(rope, turn) for turn in turns)
    # The dashes are the twist of the rope.
    twist = {"stroke": mix(BONE.shadow, BONE.mid, 0.3), "stroke_dasharray": ".5 .9", "stroke_linecap": "butt"}
    lines = (svg.group(strands, "translate(.8 1.2)", stroke="#0005", stroke_width=1.8)
             + svg.group(strands, None, stroke=INK, stroke_width=2.7)
             + svg.group(strands, None, stroke=BONE.light, stroke_width=1.6)
             + svg.group(strands, None, stroke_width=1.6, **twist))
    post = defs.shape("post", (
        svg.circle(1.2, 1.6, 2.7, "#0005") + svg.circle(0, 0, 2.2, DRIFTWOOD.light, **ink(0.7))
        + svg.circle(0, 0, 1, "none", stroke=DRIFTWOOD.shadow, stroke_width=0.6)))
    places = [(across, along) for across in (5.6, 102.4) for along in (5.6, 102.4)]
    for along in (36, 72):
        for across in (4.9, 103.1):
            places += [(along, across), (across, along)]
    return lines + "".join(svg.use(post, svg.translate(*place)) for place in places)


def tour_bus(defs: UnitDefs) -> str:
    """Lies along X with its nose at the left, 20 units wide and 54 long. The roof fills the view. The glass
    leans inward, so the windshield shows as a broad strip at the nose and the side windows as a narrow one."""
    body = "M-22.4-10H22V10H-22.4Q-26.4 9.6-27 5.4-27.7 0-27-5.4-26.4-9.6-22.4-10Z"
    windshield = "M-19.2-9.2Q-24-9-25.2-5.2-26 0-25.2 5.2-24 9-19.2 9.2-20 0-19.2-9.2Z"
    windows = "M-16.6-9H22M-16.6 9H22"
    roof = "M-17-8.2H22V8.2H-17Q-19.6 0-17-8.2Z"
    mirrors = "M-22.6-9.4Q-24.4-12.8-27-12.8M-22.6 9.4Q-24.4 12.8-27 12.8"
    shade = defs.linear("shade", (0, -8.2), (0, 8.2), (
        (0, "#fff", 0.55), (0.1, "#fff", 0.3), (0.3, "#fff", 0), (0.62, INK, 0), (1, INK, 0.4)))
    paint = defs.linear("side", (0, -10), (0, 10), ((0.5, SAGE.mid), (1, mix(SAGE.mid, SAGE.shadow, 0.8))))
    shadow = "M-22.4-10H16V10H-22.4Q-27.7 9-27 0-27.7-9-22.4-10Z"
    return cast_shadow(shadow, 5, "#0007", BUS_PLACE) + svg.group(
        layered_line(mirrors, (INK, 2.8), (STEEL.light, 1.2))
        + svg.path("M-28.4-14.8H-26V-11.2H-28.4ZM-28.4 14.8H-26V11.2H-28.4Z", STEEL.light, **ink(0.8))
        + layered_line("M-26.6-7.4Q-28.6 0-26.6 7.4", (INK, 4), (STEEL.light, 2.2))
        + svg.path(body, paint, **ink(1))
        + svg.path(windows, "none", stroke=GLASS, stroke_width=1.3, stroke_dasharray="6 1.2",
                   stroke_linecap="butt")
        + svg.path(windshield, GLASS, stroke=INK, stroke_width=0.6)
        + layered_line("M-23.2-5.4-21.8 .8", ("#d9eef2", 1.3))
        + layered_line("M-26.6-6.6V-5M-26.6 5V6.6", (INK, 3), ("#fff6cf", 1.9))
        + svg.path(roof, SAGE.mid, stroke=INK, stroke_width=0.8)
        + svg.path("M-17.4-6H22V6H-17.4Q-19 0-17.4-6Z", CREAM)
        + svg.path("M-17.6-4.9H22V4.9H-17.6Q-18.7 0-17.6-4.9Z", CORAL.mid)
        + svg.path(roof, shade) + roof_hatches(defs) + svg.group(luggage_rack(), "translate(-1.7)"), BUS_PLACE)


def roof_hatches(defs: UnitDefs) -> str:
    """Two raised lids of pale sheet metal."""
    lid = defs.shape("hatch", (
        svg.rect(-2, -1.8, 6.2, 6.6, "#0006", 1.2) + svg.rect(-3, -3.2, 6, 6.4, CREAM, 1.3, **ink(0.7))
        + svg.rect(-1.8, -1.9, 3.6, 3.8, mix(CREAM, STEEL.light, 0.6), 0.6)
        + layered_line("M-1.5-1.6H1.5M-1.5-1.6V1.6", (STEEL.mid, 0.6))))
    return svg.use(lid, svg.translate(-13.6)) + svg.use(lid, svg.translate(9))


def luggage_rack() -> str:
    """Two strapped suitcases between the rails of a steel rack."""
    rails = "M-7-6.4H5.6V6.4H-7ZM-.6-6.4V6.4"
    cases = ((svg.rect(-6, -5.4, 5, 10.6, RUST.mid, 1, **ink(0.7)), "M-5.2-4.6V4.4", RUST.light,
              "M-6-2.6H-1M-6 2.4H-1", palette.COPPER.light),
             (svg.rect(0.2, -4.2, 4.6, 8.6, palette.HAZARD, 1, **ink(0.7)), "M1-3.4V3.6", "#f6e08a",
              "M.2-1.8H4.8M.2 2H4.8", RUST.mid))
    return (svg.path("M-5.6-5H7.4V8.4H-5.6Z", "#0006") + svg.path("M-7-6.4H5.6V6.4H-7Z", "#1a120e99")
            + layered_line(rails, (INK, 2.2), (STEEL.light, 1))
            + "".join(case + layered_line(edge, (light, 0.8)) + layered_line(straps, (strap, 0.9))
                      for case, edge, light, straps, strap in cases))


def sand_drift(defs: UnitDefs) -> str:
    """A dune has buried the last quarter of the bus. Its front runs out in three broad lobes, and the slope
    behind its one crest lies in the shade."""
    front = ("C75.5 22.6 70.6 24.4 70.2 28 70 30 71 30.4 70.6 31.6 68.6 34 68 37.8 69.4 40.8"
             " 70.4 43 70.2 43.6 69.8 45.4 69 49.6 71.6 53.2 75.2 52.6")
    back = ("C78.4 52 77.8 49 80 46.4 82.6 43 88 41.4 94.4 39.8 99.4 38.2 99.4 34 94.4 33"
            " 88 32 84.4 28.8 80 24.4Z")
    crest = "M80 24.4C77.4 28.6 80.4 31.8 79.2 35.6 77.8 39.4 74.8 41 75 45 75.2 47.6 76.2 49.6 75.2 52.6"
    ridge = "M79.2 26C78.2 29.4 80.2 32 79.2 35.6 77.8 39.4 74.8 41 75 45 75.1 47.6 75.9 49 75.6 51.4"
    ripples = "M75.6 27.6Q74.4 30.4 75.2 33M73.6 34.8Q72.2 37 73 39.4M73 44.6Q71.8 47 72.8 49.6"
    heap = defs.shape("drift", svg.path("M80 24.4" + front + back, None, 1))
    slope = defs.linear("slope", (77, 36), (90, 42), (
        (0, SAND.shadow), (0.45, mix(SAND.mid, SAND.shadow, 0.5)), (1, SAND.mid)))
    lit = defs.linear("lit-slope", (68, 34), (79, 38), ((0, SAND.mid), (1, SAND.light)))
    return (svg.use(heap, "translate(1.4 2)", fill="#0006") + svg.use(heap, None, fill=lit, **ink(0.9))
            + svg.path(crest + back, slope, 1) + layered_line(ridge, (SAND.light, 1))
            + layered_line(ripples, (mix(SAND.mid, SAND.shadow, 0.7), 0.6)))


def umbrella(defs: UnitDefs) -> str:
    """Eight panels, each with the brightness of its own direction."""
    radius = 12
    panels = rim = ""
    for index in range(8):
        start, end = 22.5 + 45 * index, 67.5 + 45 * index
        facing = math.cos(math.radians(start + 22.5 - 225))
        color, shade = (CREAM, "#8f7f68") if index % 2 else (CORAL.mid, CORAL.shadow)
        color = mix(color, "#fff8e8", 0.35 * facing) if facing > 0 else mix(color, shade, -0.62 * facing)
        bend = (*polar(radius * 0.88, start + 22.5), *polar(radius, end))
        edge = f"L{svg.numbers(polar(radius, start))}Q{svg.numbers(bend)}"
        panels += svg.path(f"M0 0{edge}Z", color)
        rim += edge if index else "M" + edge[1:]
    ribs = "".join(svg.polygon_path([(0, 0), polar(radius, 22.5 + 45 * index)], False) for index in range(8))
    outline = defs.shape("umbrella", svg.path(rim + "Z", None))
    return (svg.use(outline, svg.translate(UMBRELLA_CENTER[0] + 3, UMBRELLA_CENTER[1] + 4), fill="#0006")
            + svg.group(svg.use(outline, None, **ink(1)) + panels
                        + layered_line(ribs, ("#7a2f1f", 0.4))
                        + svg.circle(0.5, 0.7, 2, "#0006")
                        + svg.circle(0, 0, 1.5, palette.HAZARD, **ink(0.6)), svg.translate(*UMBRELLA_CENTER)))


def sunbeds(defs: UnitDefs) -> str:
    """Two loungers with towels and pillows."""
    lounger = defs.shape("lounger", (
        svg.rect(-2.2, -6.2, 7, 15.4, "#0006", 1)
        + svg.rect(-3.4, -7.8, 6.8, 15.6, DRIFTWOOD.light, 1, **ink(0.8))
        + layered_line("M-2.8-3.4H2.8M-2.8 6.4H2.8", (DRIFTWOOD.shadow, 0.6))))
    towel = "M-2.6-2.6H2.6V5.4H-2.6Z"
    pillow = svg.rect(-2.4, -7, 4.8, 3, CREAM, 1, stroke=INK, stroke_width=0.8)
    return "".join(
        svg.group(svg.use(lounger) + svg.path(towel, base)
                  + layered_line("M-1.3-2.6V5.4M1.3-2.6V5.4", (stripe, 0.9)) + pillow, place)
        for place, base, stripe in (("translate(36.4 69.6)rotate(-8)", CORAL.mid, CREAM),
                                    ("translate(47 68.8)rotate(4)", CREAM, SAGE.shadow)))


def bus_terrace() -> str:
    """From above: a long sage bus with a coral stripe and luggage on its roof, its tail under a sand drift,
    and a striped umbrella beside it on a honey-colored deck. The long bus with its dark windshield and the
    coral umbrella have to survive when the board is small."""
    defs = UnitDefs(WORLD, "base1")
    content = (beach_deck(defs) + rope_fence(defs) + sentry_pads(defs) + tour_bus(defs) + sand_drift(defs)
               + sunbeds(defs) + umbrella(defs))
    return finished_base(content, defs)
