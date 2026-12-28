"""The base of Ashen Highs: a mountain lodge inside a circle of standing stones."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .bases_parts import (CENTER, INK, TRANSPOSED, WORLD, cast_shadow, finished_base, glow, ink, sentry_pads,
                          swept_outline)
from .towers_parts import arc_path, layered_line

RUST = palette.RUST
WOOD = palette.SCRAP_WOOD
STONE = Ramp("#66635f", "#b3aea5", "#ece8dd")
PAVING = Ramp("#4a4e57", "#6a6f79", "#8b909a")
TIMBER = Ramp(WOOD.mid, WOOD.light, mix(WOOD.light, palette.BONE.light, 0.5))
TIN = Ramp("#2f6660", "#5fa79c", "#b4dccf")
# Each slope has one tone of its own, so the two sides of a ridge stay apart when the board is small.
NORTH_SLOPE, WEST_SLOPE, SOUTH_SLOPE, EAST_SLOPE = "#cb8b55", "#b3764a", "#7d4c33", "#613a29"

TERRACE_RADIUS = 46.5
BASTION_RADIUS = 11.2
STONE_CIRCLE_RADIUS = 41
# How far across and how far along the circle the corners of a stone lie from its middle.
STONE_CORNERS = ((-2, -5.8), (0.6, -6.6), (2.4, -4.6), (3, 0), (2.2, 5), (0, 6.4), (-2.3, 4.6), (-2.9, -1))
LODGE = "M30 31H78V61H77.2V78H54.8V61H30Z"
ROOF_CORNERS = (((30, 31), (78, 31), (78, 61), (30, 61)), ((54.8, 50), (77.2, 50), (77.2, 78), (54.8, 78)))


def terrace_outline() -> str:
    """A round terrace and a round bastion under every corner pad. All circles turn the same way, so they
    fill as one shape, and the strokes inside of it are covered by the fill."""
    circles = [(CENTER, TERRACE_RADIUS), *(((across, along), BASTION_RADIUS)
                                           for across in (18, 90) for along in (18, 90))]
    return "".join(f"M{svg.numbers((center[0] - radius, center[1]))}a{svg.numbers((radius, radius))} 0 1 1"
                   f"{svg.numbers((2 * radius, 0))}a{svg.numbers((radius, radius))} 0 1 1"
                   f"{svg.numbers((-2 * radius, 0))}"
                   for center, radius in circles)


def stone_terrace(defs: UnitDefs) -> str:
    """The low wall of cut blocks and the paving inside. The dashes of the stroke are the blocks."""
    outline = defs.shape("terrace", svg.path(terrace_outline(), None))
    joints = {"stroke_linecap": "butt", "stroke_dasharray": ".8 8 .8 5.4 .8 9.6 .8 6.6"}
    wall = mix(STONE.mid, STONE.shadow, 0.35)
    return (svg.use(outline, "translate(2 2.7)", fill="#0007", stroke="#0007", stroke_width=7)
            + svg.use(outline, None, stroke=INK, stroke_width=8)
            + svg.use(outline, None, stroke=wall, stroke_width=6.4)
            + svg.use(outline, "translate(-.5 -.7)", stroke=STONE.light, stroke_width=4.6)
            + svg.use(outline, "translate(.1 .1)", stroke=wall, stroke_width=4)
            + svg.use(outline, None, stroke=mix(STONE.shadow, INK, 0.5), stroke_width=6.4, **joints)
            + svg.use(outline, None, fill=PAVING.mid, stroke=INK, stroke_width=1.2) + ring_paving(defs))


def ring_paving(defs: UnitDefs) -> str:
    """Slabs in two rings around the lodge, which draw the circle that the standing stones follow."""
    source = seeded_random(WORLD, "ring-paving")
    joints = dark = light = ""
    for inner, outer, count in ((17, 34, 15), (34, TERRACE_RADIUS, 24)):
        spokes = [360 * (index + source.uniform(-0.2, 0.2)) / count for index in range(count)]
        for start, end in zip(spokes, [*spokes[1:], spokes[0] + 360]):
            corners = [polar(radius, degrees, CENTER) for radius, degrees in (
                (inner, start), (outer, start), (outer, end), (inner, end))]
            joints += svg.polygon_path(corners[:2], False)
            tone = source.random()
            slab = (f"M{svg.numbers((*corners[0], *corners[1]))}A{svg.numbers((outer, outer))} 0 0 1"
                    f"{svg.numbers(corners[2])}L{svg.numbers(corners[3])}Z")
            if tone < 0.28:
                dark += slab
            elif tone > 0.74:
                light += slab
    circle = arc_path(CENTER, 34, 34, 0, 180) + arc_path(CENTER, 34, 34, 180, 360)
    lines = defs.shape("joints", svg.path(joints + circle, "none", 1))
    return (svg.path(dark, PAVING.shadow, 1, opacity=0.4) + svg.path(light, PAVING.light, 1, opacity=0.4)
            + svg.use(lines, "translate(.5 .6)", stroke=PAVING.light, stroke_width=0.5)
            + svg.use(lines, None, stroke=mix(PAVING.shadow, INK, 0.45), stroke_width=0.75))


def standing_stones() -> str:
    """Seven tall slabs seen on their narrow tops, each with its broad side to the lodge, and one that has
    fallen toward it."""
    source = seeded_random(WORLD, "standing-stones")
    shadows = stones = ""
    for index, degrees in enumerate((26, 64, 154, 206, 244, 296, 334)):
        center = polar(STONE_CIRCLE_RADIUS, degrees, CENTER)
        corners = [(across + source.uniform(-0.6, 0.6), along + source.uniform(-0.8, 0.8))
                   for across, along in STONE_CORNERS]
        foot = [slab_corner(center, degrees, *corner) for corner in corners]
        # The narrow top leans to the light, so more of the broad sides shows in the south-east.
        inner, top = narrowed(foot, center, 0.88, 0.3), narrowed(foot, center, 0.58, 0.7)
        shadows += svg.polygon(swept_outline(foot, 9), None, 1)
        stones += (svg.polygon(foot, STONE.shadow, 1, **ink(0.8)) + svg.polygon(inner, STONE.mid, 1)
                   + svg.polygon(top, STONE.light, 1, stroke=STONE.light, stroke_width=1)
                   + layered_line(svg.polygon_path([foot[index], top[index]], False), (STONE.shadow, 0.7)))
    return svg.group(shadows, None, fill="#0007") + stones + fallen_stone()


def slab_corner(center: Point, degrees: float, across: float, along: float) -> Point:
    """`across` points away from the lodge, `along` follows the circle."""
    return polar(along, degrees + 90, polar(across, degrees, center))


def narrowed(outline: Sequence[Point], center: Point, share: float, shift: float) -> list[Point]:
    """The outline shrunk to `share` of its size and moved to the north-west by `shift` on both axes."""
    return [(center[0] + (point_x - center[0]) * share - shift, center[1] + (point_y - center[1]) * share - shift)
            for point_x, point_y in outline]


def fallen_stone() -> str:
    pieces = "M-4.4-7.6 3-8.2 4.4-1.4.6-.2-4-1.6ZM-4-.2.4 1.4 4.6 0 3.4 7.4-3.4 8.2Z"
    faces = "M-3.6-6.8 2.2-7.4 2.8-1.8.4-1-3.4-2.2ZM-3.2.8.2 2.2 3.2 1.2 2.2 6.4-2.8 7.2Z"
    place = svg.translate(*polar(42, 114.5, CENTER)) + "rotate(68)"
    return (cast_shadow(pieces, 1.8, "#0007", place)
            + svg.group(svg.path(pieces, STONE.shadow, **ink(0.8)) + svg.path(faces, STONE.mid)
                        + layered_line("M-3.4-6.6 2-7.2M-3 1.2.2 2.6", (STONE.light, 0.8)), place))


def shingle_paints(defs: UnitDefs) -> tuple[str, dict[str, str]]:
    """Wooden shingles in courses with uneven ends, as one pattern that lies on each slope in its own
    direction: its definition, and the paint of every slope."""
    name = defs.prefix + "shingles"
    ends = "M0 3.1H3.2V3.6H5.7V2.9H9V3.4H11.4V3.1H14M0 6.8H1.7V7.2H4.6V6.6H7.4V7H10.2V6.7H13V6.8H14"
    joints = "M3.2 0V3.4M5.7 0V3.3M9 0V3.2M11.4 0V3.2M1.7 3.7V7M4.6 3.7V7M7.4 3.7V6.8M10.2 3.7V6.8M13 3.7V6.7"
    content = (svg.path("M3.2 0H5.7V3.6H3.2ZM10.2 3.7H13V6.7H10.2Z", "#ffe0b433")
               + svg.path("M9 0H11.4V3.4H9ZM1.7 3.7H4.6V7.2H1.7Z", "#1a120e2b")
               + layered_line(joints, ("#1a120e66", 0.35))
               + svg.path(ends, "none", stroke="#1a120ea8", stroke_width=0.7)
               + svg.path(ends, "none", stroke="#ffe0b455", stroke_width=0.35, transform="translate(0 -.5)"))
    markup = svg.element("pattern", {"id": name, "width": 14, "height": 7.5, "patternUnits": "userSpaceOnUse"},
                         content)
    paints = {}
    for slope, turn in (("south", "translate(0 46)"), ("north", "translate(0 46)scale(1 -1)"),
                        ("west", "translate(66)rotate(90)"), ("east", "translate(66)rotate(-90)scale(-1 1)")):
        markup += svg.element("pattern", {"id": name + slope, "href": f"#{name}", "patternTransform": turn})
        paints[slope] = f"url(#{name}{slope})"
    return markup, paints


def lodge(defs: UnitDefs) -> str:
    """The main roof runs west to east, and one wing joins it from the south."""
    patterns, paints = shingle_paints(defs)
    slopes = (("M30 31H78V46H30Z", NORTH_SLOPE, "north"), ("M30 46H78V61H30Z", SOUTH_SLOPE, "south"),
              ("M54.8 61 66 49.8V78H54.8Z", WEST_SLOPE, "west"),
              ("M77.2 61 66 49.8V78H77.2Z", EAST_SLOPE, "east"))
    roof = "".join(svg.path(slope, tone) + svg.path(slope, paints[side]) for slope, tone, side in slopes)
    shadow = "".join(svg.polygon_path(swept_outline(corners, 6)) for corners in ROOF_CORNERS)
    valleys = "M54.8 61 66 49.8 77.2 61"
    ridges = "M28.6 46H79.4M66 49.8V79.4"
    boards = "M30.5 31.4V60.6M77.5 31.4V60.6M55.2 77.5H76.8"
    return (patterns + svg.path(shadow, "#0007") + svg.path(LODGE, SOUTH_SLOPE, **ink(1.1)) + roof
            + layered_line(valleys, ("#1a120ecc", 0.9))
            + layered_line(boards, (TIMBER.mid, 1.5), (TIMBER.light, 0.6))
            + tin_patch(defs)
            + layered_line(ridges, (INK, 3.6), (TIMBER.mid, 2.2), (TIMBER.light, 0.9))
            + road_sign() + skylight(defs, "translate(41.6 53.8)")
            + skylight(defs, "translate(71.8 69)" + TRANSPOSED)
            + chimney(defs))


def tin_patch(defs: UnitDefs) -> str:
    """A corrugated sheet nailed over a hole in the lit slope. Its folds run down the slope."""
    sheet = "M32.6 29.6 48.8 30.4 48.2 43.4 32 42.8Z"
    folds = defs.linear("folds", (32, 0), (34.3, 0), (
        (0, TIN.shadow), (0.3, TIN.mid), (0.55, TIN.light), (0.8, TIN.mid), (1, TIN.shadow)), spread="repeat")
    return (cast_shadow(sheet, 1.2, "#0007") + svg.path(sheet, folds, **ink(0.7))
            + svg.path("M43.6 30.1 48.8 30.4 48.6 35 46.8 38.6 45.9 34 44.4 34.6Z", RUST.mid, opacity=0.8)
            + layered_line("M34.4 41.2h0M40 41.4h0M46.4 41.6h0M34.6 31.6h0M40.4 31.8h0", (INK, 1.3)))


def road_sign() -> str:
    """A blank warning sign closes another hole."""
    plate = "M0-5.4 5.4 0 0 5.4-5.4 0Z"
    place = "translate(59.8 70.4)rotate(9)scale(.85)"
    return cast_shadow(plate, 1, "#0007", place) + svg.group(
        svg.path(plate, palette.HAZARD, **ink(0.8))
        + svg.path("M0-3.7 3.7 0 0 3.7-3.7 0Z", "none", stroke=INK, stroke_width=0.6)
        + svg.path("M1.8 3.6 5.4 0 3.6-1.8 3 .6Z", RUST.mid, opacity=0.7), place)


def skylight(defs: UnitDefs, place: str) -> str:
    """A pane in a raised frame that lies in the slope, longer down the slope than along it."""
    pane = defs.shape("skylight", (
        glow(defs, (0, 0), 1.05) + svg.rect(-3.1, -3.9, 8, 9.6, "#0007", 0.6)
        + svg.rect(-3.9, -4.7, 7.8, 9.4, STONE.mid, 0.8, **ink(0.8))
        + svg.path("M-2.5-3.3H2.5V3.3H-2.5Z", "#ffbf42", stroke=INK, stroke_width=0.8)
        + svg.path("M-2.5-.4V2.6L2.5-2.4V-3.3H.4Z", "#fff2bd")
        + layered_line("M-3.3-3.9H3.2M-3.3-3.9V3.8", (STONE.light, 0.6))))
    return svg.use(pane, place)


def chimney(defs: UnitDefs) -> str:
    center: Point = (69.4, 37)
    fire = defs.radial("flue", center, 3.4, ((0, "#ffdf8a"), (0.45, "#f0751e"), (1, "#3a1408")))
    return (svg.path("M65.2 41 73.4 33 80 41 73.4 47Z", "#0006")
            + svg.circle(*center, 5.6, STONE.shadow, **ink(0.9))
            + svg.circle(center[0] - 0.2, center[1] - 0.3, 4.4, "none", stroke=STONE.mid, stroke_width=1.8,
                         stroke_linecap="butt", stroke_dasharray="4 .6")
            + layered_line(arc_path(center, 5, 5, 160, 290), (STONE.light, 0.9))
            + svg.circle(*center, 3, fire, stroke=INK, stroke_width=1.1))


def fire_pit(defs: UnitDefs) -> str:
    """The lit hearth in the yard, with two benches of split logs."""
    bench = defs.shape("bench", (
        svg.rect(-5, -0.4, 11.6, 4, "#0006", 1.4)
        + svg.rect(-5.8, -1.8, 11.6, 3.8, TIMBER.mid, 1.4, **ink(0.8))
        + layered_line("M-5-1H4.8", (TIMBER.light, 0.9))))
    flame = "M-3.4 1.6-2.6-.8-3.2-2.6-.9-1.6.4-4.2 1.2-1.4 3.4-2 2.2.2 3.6 2 .8 1.6-.4 3.4-1.2 1.4Z"
    pit = (glow(defs, (0, 0), 1.5) + svg.circle(1.2, 1.6, 6, "#0005")
           + svg.circle(0, 0, 5.6, STONE.shadow, **ink(0.7))
           + svg.circle(-0.2, -0.3, 4.8, "none", stroke=STONE.light, stroke_width=1.4, stroke_linecap="butt",
                        stroke_dasharray="3.1 .65")
           + svg.circle(0, 0, 3.9, "#1c1210", stroke=INK, stroke_width=0.6)
           + svg.path(flame, "#f0751e", transform="scale(1.05)")
           + svg.path(flame, "#ffd257", transform="scale(.7)")
           + svg.circle(0, 0, 1.1, "#fff6cf"))
    return (svg.use(bench, "translate(30.2 72)rotate(82)") + svg.use(bench, "translate(39.4 81)rotate(6)")
            + svg.group(pit, "translate(41.6 70.6)scale(1.15)"))


def lodge_yard() -> str:
    """From above: a brown shingle roof with a wing, patched with tin, two lit skylights and a glowing chimney,
    on a round terrace inside a circle of pale stones. The bright and dark slopes, the ring of stones and the
    fire have to survive when the board is small."""
    defs = UnitDefs(WORLD, "base2")
    content = (stone_terrace(defs) + standing_stones() + sentry_pads(defs) + fire_pit(defs) + lodge(defs))
    return finished_base(content, defs)
