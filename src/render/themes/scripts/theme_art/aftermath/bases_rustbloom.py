"""The base of Rustbloom Wastes: a grain silo that fills an old pickup, in a plank yard."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, mix
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .bases_parts import (INK, TRANSPOSED, WORLD, cast_shadow, finished_base, glow, ink, plank_floor,
                          sentry_pads)
from .towers_parts import arc_path, layered_line

STEEL = palette.STEEL
RUST = palette.RUST
WOOD = palette.SCRAP_WOOD
CONCRETE = palette.CONCRETE
GLINT = palette.STEEL_HIGHLIGHT
GRAIN = Ramp("#a8641a", "#efb43a", "#ffe88f")
STRAW = Ramp("#96702f", "#c9a452", "#e6cb82")
YARD_WOOD = Ramp("#6f6557", "#a19683", "#c4baa7")
TEAL = Ramp("#23605e", "#46a097", "#a5e0d0")
BEAM_WOOD = Ramp(WOOD.mid, WOOD.light, mix(WOOD.light, palette.BONE.light, 0.45))
YARD_OUTLINE = "M12.6 3.4H95.4L104.6 12.6V95.4L95.4 104.6H12.6L3.4 95.4V12.6Z"

# The silo is drawn around the origin.
SILO_CENTER: Point = (49.4, 48)
SILO_SCALE = 0.94
ROOF_RADIUS = 19.6
SHEET_COUNT = 20
SHEET_DEGREES = 360 / SHEET_COUNT
PICKUP_PLACE = "translate(65.4 71.6)rotate(-2)scale(.93)"
# The end of the grain tube over the bed of the pickup, seen from the middle of the silo.
TUBE_END: Point = (7, 24)


def spoke(inner: float, outer: float, degrees: float) -> str:
    return svg.polygon_path([polar(inner, degrees), polar(outer, degrees)], False)


def roof_section(inner: float, outer: float, start: float, end: float) -> str:
    """A piece of the silo roof between two radii and two angles, with straight sides like sheet iron."""
    return svg.polygon_path([polar(inner, start), polar(outer, start), polar(outer, end), polar(inner, end)])


def timber_fence(defs: UnitDefs) -> str:
    """Heavy beams on all four sides, held by iron straps, and rusty plates over the cut corners."""
    beam_paint = defs.linear("beam", (0, 3.4), (0, 8), (
        (0, BEAM_WOOD.light), (0.18, BEAM_WOOD.light), (0.3, BEAM_WOOD.mid), (1, BEAM_WOOD.shadow)))
    grain = "M16 5.6 24 5.2 33 5.7M40 6.4 47 6 52 6.5M57 5.3 66 5.8M76 6.3 85 5.9 92 6.4"
    beam = defs.shape("beam-side", (
        svg.path("M12 3.4H96V8H12Z", beam_paint, **ink(0.6))
        + svg.path(grain, "none", stroke=mix(BEAM_WOOD.shadow, BEAM_WOOD.mid, 0.2), stroke_width=0.35)
        + svg.path("M35 2.9H38V8.5H35ZM70 2.9H73V8.5H70Z", STEEL.mid, **ink(0.5))
        + layered_line("M35 3.3H38M70 3.3H73", (STEEL.light, 0.6))
        + layered_line("M36.5 6h0M71.5 6h0", (STEEL.shadow, 1.2))))
    beams = "".join(svg.use(beam, place) for place in (
        svg.translate(0, 96.6), TRANSPOSED, "translate(96.6)" + TRANSPOSED, ""))
    plate = defs.shape("corner", (
        svg.path("M3.4 16V12.6L12.6 3.4H16L16 5 5 16Z", RUST.mid, **ink(0.7))
        + layered_line("M5.7 12.7h0M12.7 5.7h0", (RUST.shadow, 1.7), (palette.BONE.mid, 0.8))))
    edge = layered_line("M4 15.6V12.9L12.9 4H15.6M94.6 4H95.2L104 12.9V15.6M4 95.3 12.6 104", (RUST.light, 0.7))
    return beams + "".join(svg.use(plate, place) for place in (
        "", "translate(108)scale(-1 1)", "translate(0 108)scale(1 -1)", "translate(108 108)scale(-1)")) + edge


def silo_roof(defs: UnitDefs) -> str:
    """A cone of steel sheets. Every sheet has the brightness of its own direction, brightest where it
    faces the light, so the roof reads as a cone and not as a disc."""
    tones = (mix(STEEL.shadow, STEEL.mid, 0.3), mix(STEEL.shadow, STEEL.mid, 0.85), STEEL.light, "#eef2f5")
    sheets = ""
    for index in range(SHEET_COUNT):
        start = index * SHEET_DEGREES
        facing = (1 + math.cos(math.radians(start + SHEET_DEGREES / 2 - 225))) / 2
        place = min(facing * 3, 2.999)
        tone = mix(tones[int(place)], tones[int(place) + 1], place % 1)
        corners = [(0, 0), polar(ROOF_RADIUS, start), polar(ROOF_RADIUS, start + SHEET_DEGREES)]
        sheets += svg.polygon(corners, tone, 1)
    height = defs.radial("height", (0, 0), ROOF_RADIUS, (
        (0.24, INK, 0.45), (0.42, INK, 0), (0.86, INK, 0), (1, INK, 0.35)))
    seam = defs.shape("seams", svg.path("".join(
        spoke(5, ROOF_RADIUS, index * SHEET_DEGREES) for index in range(SHEET_COUNT)), "none", 1))
    return (svg.circle(0, 0, ROOF_RADIUS, STEEL.mid, **ink(1)) + sheets
            + svg.circle(0, 0, ROOF_RADIUS, height)
            + svg.use(seam, "translate(.4 .5)", stroke="#1a120e99", stroke_width=0.6)
            + svg.use(seam, None, stroke=GLINT, stroke_width=0.3)
            + layered_line(arc_path((0, 0), 19.3, 19.3, 145, 305), ("#fff", 0.7)))


def grain_hatch(defs: UnitDefs) -> str:
    """An opening on the dark side of the cone with the lit grain below, and its flat lid beside it."""
    opening = defs.shape("opening", svg.path(roof_section(8, 16.8, -6, 27), None))
    lid = roof_section(8.6, 16.4, -42, -13)
    center = polar(12.8, 10.5)
    grain = defs.radial("grain", center, 6.6, (
        (0, "#fffbe0"), (0.35, GRAIN.light), (0.75, GRAIN.mid), (1, GRAIN.shadow)))
    return (glow(defs, center, 1.35) + svg.use(opening, None, **ink(1.7))
            + svg.use(opening, None, fill=grain, stroke=GLINT, stroke_width=1.4)
            + cast_shadow(lid, 1.2, "#0007") + svg.path(lid, STEEL.mid, **ink(0.7))
            + layered_line(svg.polygon_path([polar(9.2, -15), polar(9.2, -40), polar(15.8, -40.6)], False),
                           (GLINT, 0.7)))


def kernels(defs: UnitDefs, center: Point, size: float) -> str:
    """Single grains in two tones, spread over a circle of about 4 units times `size`."""
    source = seeded_random(WORLD, "kernels")
    dark, light = ("".join(
        f"M{svg.numbers(polar(3.8 * math.sqrt(source.random()), source.uniform(0, 360)), 1)}h0"
        for _ in range(9)) for _ in range(2))
    grains = defs.shape("kernels", (
        svg.path(dark, "none", 1, stroke=GRAIN.shadow, stroke_width=0.9)
        + svg.path(light, "none", 1, stroke=GRAIN.light, stroke_width=0.8)))
    return svg.use(grains, svg.translate(*center) + svg.scale(size))


def pickup(defs: UnitDefs) -> str:
    """An old farm truck with its nose to the right, its bed heaped with grain and its lamps on."""
    body = ("M-15.4-6.4H8Q14.4-6.2 15.4-3.6V3.6Q14.4 6.2 8 6.4H-15.4Z"
            "M-12.4-7.3H-6.2V7.3H-12.4ZM7-7H12.4L12 7H7Z")
    heap = "M-14.2-4-11.6-5-8-4.6-5.4-5.2-2.2-4.6-1.8 0-2.2 4.6-6 5.2-9.4 4.7-12.4 5.1-14.2 3.6Z"
    grain = defs.radial("heap", (-8, 1), 8.6, ((0, "#fff6c4"), (0.5, GRAIN.mid), (1, GRAIN.shadow)))
    shade = defs.linear("body", (0, -7), (0, 7), (
        (0, TEAL.light), (0.2, TEAL.mid), (0.65, TEAL.mid), (1, TEAL.shadow)))
    beam = "M15.4-5.6 22-8.4V8.4L15.4 5.6Z"
    light = defs.linear("beam-light", (15, 0), (22, 0), ((0, "#ffe08a", 0.75), (1, "#ffb84a", 0)))
    on_ground = svg.path(beam, light, transform=PICKUP_PLACE) + cast_shadow(body, 3, "#0007", PICKUP_PLACE)
    return on_ground + svg.group(
        svg.path(body, shade, **ink(0.9))
        + svg.path("M-14.6-5.4H-1.4V5.4H-14.6Z", "#4b2d14", stroke=INK, stroke_width=0.8)
        + svg.path(heap, grain) + kernels(defs, (-8.6, 1.4), 1)
        # Cab: rear window, roof and windshield, then the folds of the hood and the lamps.
        + svg.path("M-1.2-5.6H8.2L7.6 5.6H-1.2Z", "#21343a", stroke=INK, stroke_width=0.8)
        + svg.rect(0, -5.7, 5.4, 11.4, TEAL.mid, 1.2, **ink(0.5))
        + layered_line("M.8-4.9H4.6M.7-4.8V3.6", (TEAL.light, 0.8))
        + layered_line("M6.6-4.4 6.9-1.4", ("#d8f0ee", 0.8))
        + layered_line("M9.4-3.4H14M9.4 3.4H14", (TEAL.shadow, 0.6))
        + svg.path("M10-2.4H13.6V.4L11.8 1.6 10 .8Z", RUST.mid)
        + layered_line("M15-4.6V-3.4M15 3.4V4.6", (INK, 2.6), ("#fff0b0", 1.5)), PICKUP_PLACE)


def grain_tube(defs: UnitDefs) -> str:
    """The vent on the top of the cone, and the tube that fills the pickup from it."""
    tube = svg.polygon_path([(0, 0), TUBE_END], False)
    dome = defs.lit_dome("cap", Ramp(STEEL.mid, STEEL.light, "#fff"), (0, 0), 4.6)
    return (svg.path(tube, "none", stroke="#0007", stroke_width=2.8, transform="translate(2 2)")
            + layered_line(tube, (INK, 3.8), (STEEL.mid, 2.3), (GLINT, 0.8))
            + svg.circle(*TUBE_END, 2.7, STEEL.light, **ink(0.7)) + svg.circle(*TUBE_END, 1.2, STEEL.mid)
            + svg.circle(1.2, 1.6, 5.2, "#0007")
            + svg.circle(0, 0, 4.6, dome, **ink(0.9))
            + svg.circle(0, 0, 1.4, STEEL.mid, stroke=INK, stroke_width=0.6))


def grain_silo(defs: UnitDefs) -> str:
    footing = (svg.circle(0, 0, 20.8, CONCRETE.mid, **ink(0.7))
               + layered_line(arc_path((0, 0), 20.5, 20.5, 145, 305), (palette.BONE.light, 0.6))
               + silo_roof(defs) + grain_hatch(defs))
    shadow = "M-14.6 14.6 14.6-14.6 23.6-2.6A20.6 20.6 0 0 1-5.6 26.6Z"
    place = svg.translate(*SILO_CENTER) + svg.scale(SILO_SCALE)
    return (svg.path(shadow, "#0006", transform=place) + pickup(defs) + svg.group(footing, place)
            + svg.group(grain_tube(defs), place))


def yard_props(defs: UnitDefs) -> str:
    """Bales of straw, and hens at the grain that fell from the pickup."""
    bale = defs.shape("bale", (
        svg.rect(-3.6, -2, 9.8, 6.8, "#0006", 0.6)
        + svg.path("M-5-3.4H5V3.4H-5Z", STRAW.mid, **ink(0.7))
        + layered_line("M-5-2.9H5M-4.5-3.4V3.4", (STRAW.light, 1))
        + layered_line("M-3.4-1.2-.4-1.6M.6-.3 3.6-.7M-3.8 1.4-.8 1M.8 2.2 3.8 1.8M-1.6-.2.2 0",
                       (STRAW.shadow, 0.45))
        + layered_line("M-2.2-3.4V3.4M2.2-3.4V3.4", (RUST.shadow, 0.6))))
    hen = defs.shape("hen", (
        svg.path("M-5.4 0Q-5-1.3-3.6-1.3-2-3 .2-2.7 2.2-2.4 2.8-1.1A1.5 1.4 0 1 1 2.8 1.1"
                 "Q2.2 2.4 .2 2.7-2 3-3.6 1.3-5 1.3-5.4 0Z", None, **ink(0.7))
        + svg.path("M2-1.6Q-1.2.6-4-1.1-2-3 .2-2.7 1.4-2.5 2-1.6ZM2 1.6Q-1.2-.6-4 1.1-2 3 .2 2.7 1.4 2.5 2 1.6Z"
                   "M-3.6-.4H-5.2V.4H-3.6Z", "#6b431e55")
        + svg.path("M5.2-.7 6.8 0 5.2 .7Z", palette.HAZARD, stroke=INK, stroke_width=0.6)
        + layered_line("M3 0H4.8", ("#d8341f", 1.2))))
    bales = "".join(svg.use(bale, place) for place in (
        "translate(74.4 28.6)" + TRANSPOSED, "translate(77.4 37.4)rotate(12)",
        "translate(92.4 72)" + TRANSPOSED))
    hens = "".join(
        svg.ellipse(center_x + 0.9, center_y + 1.2, 3.4, 3, "#0005")
        + svg.use(hen, svg.translate(center_x, center_y) + svg.rotate(turn), fill=paint)
        for center_x, center_y, turn, paint in ((33, 79, -40, "#fbf4e6"), (31.6, 68.6, 34, RUST.light)))
    return kernels(defs, (40.6, 73.6), 1.3) + bales + hens


def grain_yard() -> str:
    """From above: a calm cone of steel sheets with a lit hatch, whose tube fills the bed of a teal
    pickup with golden grain, in a yard of planks behind heavy beams. The bright cone, the teal truck and the
    gold have to survive when the board is small."""
    defs = UnitDefs(WORLD, "base0")
    # The first and the last row are shorter, because the corners of the yard are cut.
    rows = [(9.6, 98.4), *[(7.0, 101.0)] * 11, (9.6, 98.4)]
    floor = plank_floor(defs, seeded_random(WORLD, "grain-yard"), YARD_WOOD, 7, 94 / 13, rows, (20, 52))
    yard = defs.shape("yard", svg.path(YARD_OUTLINE, None))
    content = (svg.use(yard, "translate(2.2 2.9)", fill="#0007") + svg.use(yard, None, **ink(1))
               + floor + timber_fence(defs) + sentry_pads(defs) + grain_silo(defs) + yard_props(defs))
    return finished_base(content, defs)
