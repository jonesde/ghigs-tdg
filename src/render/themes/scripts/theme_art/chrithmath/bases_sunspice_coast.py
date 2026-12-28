"""The base of the Sunspice Coast: a veranda house with light bulbs along its eaves, on a sandstone terrace."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import Ramp, lighten, mix
from ..images import base_image
from ..outline import inset_outline, polar, seeded_random, star_points
from ..shading import UnitDefs, ink_line, lit_edges
from ..svg import Point
from . import palette
from .bases_parts import INK, WORLD, dots, ground_shadow, placed, sentry_pads, window_light
from .sites_parts import cut_rectangle

GINGER, ICING, CHOCOLATE, GOLD = palette.GINGERBREAD, palette.ICING, palette.CHOCOLATE, palette.GOLD
RED, MINT, WOOD = palette.PEPPERMINT, palette.MINT_ICE, palette.WOOD
SAND, SAFFRON, _OLIVE, CINNAMON = palette.REGIONS[1].terrain
SANDSTONE = Ramp(mix(SAFFRON, CINNAMON, 0.35), mix(SAND, SAFFRON, 0.4), mix(SAND, ICING.light, 0.3))
TERRACOTTA = Ramp(mix(RED.shadow, GINGER.shadow, 0.5), mix(RED.mid, GINGER.mid, 0.55),
                  mix(RED.light, GINGER.light, 0.6))
SHADE = mix(CHOCOLATE.mid, CINNAMON, 0.25)

CLAY = mix(SAFFRON, TERRACOTTA.light, 0.45)
TEAL = mix(MINT.shadow, palette.FIR.mid, 0.35)

# The striped veranda roof runs around the house, one step below the tiles.
VERANDA = (30.4, 32.4, 77.6, 75.6)
STRIPES_ACROSS, STRIPES_ALONG, SCALLOP_DEPTH = 11, 9, 1.4
TILES = (37.4, 40.72, 70.6, 67.28)
TILE_WIDTH = 3.32


def sunspice_coast_base() -> str:
    defs = UnitDefs(WORLD, "base1")
    yard = (terrace(defs) + house_shadow(defs) + pads(defs) + mango_tree(defs, (90, 35.8)) + flower_pots(defs)
            + surfboard(defs, (36, 89.6), -64) + pavlova_table(defs, (72, 89.6)))
    return base_image(yard + veranda(defs) + tiled_roof(defs) + light_bulbs(defs), defs.markup)


def rectangle(edges: Sequence[float]) -> list[Point]:
    left, top, right, bottom = edges
    return [(left, top), (right, top), (right, bottom), (left, bottom)]


def house_shadow(defs: UnitDefs) -> str:
    left, top, right, bottom = VERANDA
    light = window_light(defs)
    pools = ((36.3, top, 180), (71.7, top, 180), (36.3, bottom, 0), (71.7, bottom, 0))
    return ground_shadow(veranda_outline(defs), 6, SHADE, 0.65) + "".join(
        svg.use(light, svg.translate(place_x, place_y) + svg.rotate(degrees)) for place_x, place_y, degrees in pools)


def veranda_outline(defs: UnitDefs) -> str:
    """The id of the hem: one scallop for each stripe."""
    left, top, right, bottom = VERANDA
    across, along = (right - left) / STRIPES_ACROSS, (bottom - top) / STRIPES_ALONG
    path_data = f"M{svg.numbers((left, top))}"
    for count, step_x, step_y in ((STRIPES_ACROSS, across, 0), (STRIPES_ALONG, 0, along),
                                  (STRIPES_ACROSS, -across, 0), (STRIPES_ALONG, 0, -along)):
        radii = svg.numbers((abs(step_x) / 2 or SCALLOP_DEPTH, abs(step_y) / 2 or SCALLOP_DEPTH))
        path_data += f"a{radii} 0 0 1 {svg.numbers((step_x, step_y))}" * count
    return defs.shape("veranda", svg.path(path_data + "Z", None))


# Terrace

def terrace(defs: UnitDefs) -> str:
    """Clay paving inside a sandstone curb and a mosaic of teal and cream tiles."""
    corners = cut_rectangle(5, 5, 98, 98, 8)
    outline = defs.shape("terrace", svg.polygon(corners, None))
    stone = defs.linear("stone", (5, 5), (103, 103), (
        (0, SANDSTONE.light), (0.5, SANDSTONE.mid), (1, mix(SANDSTONE.mid, SANDSTONE.shadow, 0.5))))
    mosaic = defs.shape("mosaic", svg.polygon(inset_outline(corners, 6), "none"))
    joint = mix(CLAY, TERRACOTTA.shadow, 0.4)
    random_source = seeded_random(WORLD, "base1", "paving")
    lines = ""
    for row in range(7):
        top = 13 + 11.7 * row
        lines += f"M13 {svg.number(top)}H95" if row else ""
        for column in range(5):
            left = 13 + 18 * column + 9 * (row % 2) + random_source.uniform(-2, 2)
            lines += f"M{svg.numbers((left, top), 1)}v11.7" if 14 < left < 94 else ""
    return (ground_shadow(outline, 4, "#000", 0.5) + svg.use(outline, fill=stone, **ink_line(INK, 1))
            + lit_edges(corners, lighten(SANDSTONE.light, 0.4), SANDSTONE.shadow, 0.9)
            + svg.polygon(inset_outline(corners, 8), CLAY)
            + svg.path(lines, None, 1, stroke=joint, stroke_width=0.6)
            + svg.use(mosaic, stroke=mix(TERRACOTTA.shadow, INK, 0.3), stroke_width=5)
            + svg.use(mosaic, stroke=mix(SANDSTONE.light, SANDSTONE.mid, 0.4), stroke_width=4)
            + svg.use(mosaic, stroke=TEAL, stroke_width=4, stroke_dasharray="4 4", stroke_linecap="butt"))


def pads(defs: UnitDefs) -> str:
    """Drums of sandstone in a terracotta ring, each inlaid with a pale slice of an orange."""
    peel = mix(SAFFRON, RED.mid, 0.2)
    spokes = "".join(f"M0 0L{svg.numbers(polar(5.6, 45 * index + 22.5))}" for index in range(8))
    floor = (mix(ICING.light, SAND, 0.65), mix(SAND, SANDSTONE.mid, 0.2))
    orange = (svg.circle(0, 0, 5.8, peel, opacity=0.3) + svg.path(spokes, None, stroke=floor[0], stroke_width=0.8)
              + svg.circle(0, 0, 7, "none", stroke=peel, stroke_width=0.8, opacity=0.4))
    return sentry_pads(defs, TERRACOTTA, floor, SHADE, orange)


def mango_tree(defs: UnitDefs, center: Point) -> str:
    """A round crown of leaf tufts, lighter toward the north-west, with ripe fruit between them."""
    fir = palette.FIR
    tuft = defs.shape("tuft", svg.polygon(star_points((0, 0), 3.4, 1.9, 8), None))
    crown = defs.shape("crown", "".join(
        svg.use(tuft, svg.translate(*polar(4.3, 60 * index)) + svg.rotate(17 * index)) for index in range(6)))
    tones = ((125, fir.mid), (5, mix(fir.shadow, fir.mid, 0.4)), (65, mix(fir.shadow, fir.mid, 0.2)), (305, fir.mid),
             (185, mix(fir.mid, fir.light, 0.5)), (245, mix(fir.mid, fir.light, 0.7)))
    tufts = "".join(svg.use(tuft, svg.translate(*polar(4, degrees)) + svg.rotate(degrees) + svg.scale(0.95),
                            fill=paint) for degrees, paint in tones)
    fruit = defs.shape("fruit", svg.path("".join(
        f"M{svg.numbers(polar(4.6, 90 * index + 35), 1)}l.7.9" for index in range(4)), None))
    fruits = "".join(svg.use(fruit, shift, stroke=paint, stroke_width=width) for paint, width, shift in (
        (INK, 3.4, None), (mix(GOLD.mid, RED.mid, 0.35), 2.3, None), (GOLD.light, 0.8, "translate(-.4 -.5)")))
    return svg.group(ground_shadow(crown, 4, SHADE, 0.6) + svg.use(crown, fill=fir.shadow, **ink_line(INK, 0.8))
                     + svg.group(tufts, None, stroke=mix(fir.shadow, INK, 0.4), stroke_width=0.35)
                     + svg.use(tuft, "scale(.7)", fill=fir.light) + fruits, svg.translate(*center) + svg.scale(0.93))


def flower_pots(defs: UnitDefs) -> str:
    """Two poinsettias in terracotta pots."""
    petals = defs.shape("petals", svg.polygon(star_points((0, 0), 4.3, 1.9, 6, 0), None))
    plant = defs.shape("plant", svg.circle(1.1, 1.5, 4, SHADE, opacity=0.5)
                       + svg.use(petals, "rotate(30) scale(1.1)", fill=palette.FIR.mid, stroke=INK, stroke_width=0.6)
                       + svg.use(petals, fill=RED.mid, stroke=INK, stroke_width=0.6)
                       + svg.circle(0, 0, 1.3, GOLD.light, stroke=RED.shadow, stroke_width=0.6))
    return svg.use(plant, "translate(16 69.6)") + svg.use(plant, "translate(23.4 75.4) rotate(20) scale(.8)")


# House

def pavlova_table(defs: UnitDefs, center: Point) -> str:
    """A meringue cake with berries on a round table between two stools."""
    stool = defs.shape("stool", svg.circle(0.8, 1.1, 2, SHADE, opacity=0.6)
                       + svg.circle(0, 0, 1.9, MINT.mid, **ink_line(INK, 0.7)))
    berries = dots(polar(1.7, 72 * index - 20) for index in range(5))
    return svg.group(
        placed(stool, ((-5.4, 4), (5.4, -4))) + svg.circle(1.5, 2, 5.2, SHADE, opacity=0.6)
        + svg.circle(0, 0, 4.9, WOOD.light, **ink_line(INK, 0.8))
        + svg.circle(0, 0, 3.6, ICING.light, stroke=ICING.shadow, stroke_width=0.9, stroke_dasharray="1.6 .66")
        + svg.path(berries, None, stroke=RED.mid, stroke_width=1.8)
        + svg.path("M0 0h0", None, stroke=palette.FIR.mid, stroke_width=1.6), svg.translate(*center))


def surfboard(defs: UnitDefs, center: Point, degrees: float) -> str:
    board = defs.shape("board", svg.path("M-9 0C-7-2.9 5-3.5 9.4 0 5 3.5-7 2.9-9 0Z", None))
    return svg.group(svg.use(board, svg.translate(*polar(1.7, 53 - degrees)), fill=SHADE, opacity=0.6)
                     + svg.use(board, fill=ICING.light, **ink_line(INK, 0.8))
                     + svg.path("M-8 0H8.4", None, stroke=TEAL, stroke_width=1.4)
                     + svg.path("M-4.4-2.1V2.1M-2-2.4V2.4", None, stroke=RED.mid, stroke_width=1.3),
                     svg.translate(*center) + svg.rotate(degrees))


def veranda(defs: UnitDefs) -> str:
    """The low roof around the house: broad candy stripes that run down to a scalloped hem."""
    left, top, right, bottom = VERANDA
    corners, inner = rectangle(VERANDA), rectangle(TILES)
    outline = veranda_outline(defs)
    cream = ICING.light
    bands = ((0, TEAL), (0.5, TEAL), (0.5, cream), (1, cream))
    across = defs.linear("stripes", (left, 0), (left + 2 * (right - left) / STRIPES_ACROSS, 0), bands, "repeat")
    along = defs.linear("stripes-side", (0, top), (0, top + 2 * (bottom - top) / STRIPES_ALONG), bands, "repeat")
    middle = ((left + right) / 2, (top + bottom) / 2)
    east_west = defs.clip("sides", svg.polygon([(left - 3, top - 3), middle, (left - 3, bottom + 3)], None)
                          + svg.polygon([(right + 3, top - 3), middle, (right + 3, bottom + 3)], None))

    hips = "".join(svg.polygon_path([corner, near], closed=False) for corner, near in zip(corners, inner))
    dark_sides = svg.polygon_path([corners[1], corners[2], corners[3], inner[3], inner[2], inner[1]])
    return (svg.use(outline, fill=across, **ink_line(INK, 1)) + svg.use(outline, fill=along, clip_path=east_west)
            + svg.path(dark_sides, SHADE, opacity=0.3) + svg.path(hips, None, stroke=SHADE, stroke_width=0.8))


def tile_course(inset: float) -> str:
    """One row of tiles along the north and east slopes: every tile ends in a curve toward its eave. Turned by
    180 degrees it is the row of the other two slopes."""
    left, top, right, bottom = TILES
    across, along = (round((far - near - 2 * inset) / TILE_WIDTH) for near, far in ((left, right), (top, bottom)))
    half, depth = TILE_WIDTH / 2, 1.3
    return (f"M{svg.numbers((left + inset, top + inset))}" + f"a{half} {depth} 0 0 1 {TILE_WIDTH} 0" * across
            + f"a{depth} {half} 0 0 1 0 {TILE_WIDTH}" * along)


def tiled_roof(defs: UnitDefs) -> str:
    """A hipped roof of round terracotta tiles that run down to all four sides."""
    left, top, right, bottom = TILES
    corners = rectangle(TILES)
    middle, reach = (top + bottom) / 2, (bottom - top) / 2
    west_end, east_end = (left + reach, middle), (right - reach, middle)
    outline = defs.shape("tiles", svg.polygon(corners, None))
    north, west, south, east = (svg.polygon_path(points) for points in (
        [corners[0], corners[1], east_end, west_end], [corners[0], west_end, corners[3]],
        [corners[3], corners[2], east_end, west_end], [corners[1], corners[2], east_end]))
    slopes = "".join(svg.path(area, mix(TERRACOTTA.mid, target, share)) for area, target, share in (
        (north, TERRACOTTA.light, 0.7), (west, TERRACOTTA.light, 0.4),
        (south, TERRACOTTA.shadow, 0.6), (east, TERRACOTTA.shadow, 0.9)))
    curve = ((0, INK, 0.45), (0.25, INK, 0), (0.45, "#fff", 0.22), (0.75, INK, 0), (1, INK, 0.45))
    rounds = defs.linear("rounds", (left, 0), (left + TILE_WIDTH, 0), curve, "repeat")
    side_rounds = defs.linear("side-rounds", (0, top), (0, top + TILE_WIDTH), curve, "repeat")
    relief = svg.path(north + south, rounds) + svg.path(west + east, side_rounds)
    half = defs.shape("half-rows", svg.path("".join(tile_course(TILE_WIDTH * row) for row in (1, 2, 3)), "none"))
    rows = svg.use(half) + svg.use(half, svg.rotate(180, (left + right) / 2, middle))
    courses = svg.group(rows, None, stroke=mix(TERRACOTTA.shadow, INK, 0.55), stroke_width=0.75, opacity=0.8)
    hips = defs.shape("hips", svg.path("".join(svg.polygon_path(points, closed=False) for points in (
        [corners[0], west_end, east_end, corners[1]], [corners[3], west_end], [corners[2], east_end])), None))
    pale = mix(TERRACOTTA.light, ICING.light, 0.4)
    caps = (svg.use(hips, stroke=INK, stroke_width=3.6) + svg.use(hips, stroke=TERRACOTTA.light, stroke_width=2.4)
            + svg.use(hips, "translate(-.2 -.3)", stroke=pale, stroke_width=1.1)
            + svg.use(hips, stroke=TERRACOTTA.shadow, stroke_width=2.4, stroke_dasharray=".5 2.8",
                      stroke_linecap="butt"))
    return (ground_shadow(outline, 2, SHADE, 0.6) + svg.use(outline, fill=TERRACOTTA.mid, **ink_line(INK, 0.9))
            + slopes + relief + courses + svg.group(caps, None, fill="none") + winter_hat(defs, (62.4, 49), 30))


def winter_hat(defs: UnitDefs, center: Point, degrees: float) -> str:
    """A red hat that somebody has thrown on the roof. It lies flat, with its tip folded over."""
    band = "M0-5V5"
    felt = defs.shape("felt", svg.path(
        "M0-5.2C6-5.4 11.4-3.4 13.2 3.4L10.4 5.6C9.4 3.2 8 2.8 6.4 3.6 4.4 4.6 2 5.2 0 5.2Z", None))
    ball = svg.circle(11.8, 6, 2.6, ICING.light, **ink_line(INK, 0.8))
    outline = defs.shape("hat", svg.use(felt) + svg.path(band, None, stroke_width=4) + svg.circle(11.8, 6, 2.6, None))
    return svg.group(
        svg.use(outline, svg.translate(*polar(1.8, 53 - degrees)), fill=INK, stroke=INK, opacity=0.5)
        + svg.use(felt, fill=RED.mid, **ink_line(INK, 0.9))
        + svg.path("M3-3.4C7-3.4 9.8-1.6 11.4 2", "none", stroke=RED.light, stroke_width=1.3)
        + svg.path("M3 3.6C6 3 8 1.4 10.6 3.8", "none", stroke=RED.shadow, stroke_width=1.1)
        + svg.path(band, None, stroke=INK, stroke_width=5.4)
        + svg.path(band, None, stroke=ICING.shadow, stroke_width=3.8)
        + svg.path(band, None, stroke=ICING.light, stroke_width=2.8, transform="translate(-.3 -.2)") + ball,
        svg.translate(*center) + svg.rotate(degrees) + svg.scale(0.88))


def light_bulbs(defs: UnitDefs) -> str:
    """Sugar bulbs along the eaves, each in its own small glow."""
    left, top, right, bottom = VERANDA
    places = [(left + (right - left) * step / 4, edge) for edge in (top, bottom) for step in range(5)]
    places += [(edge, top + (bottom - top) * step / 4) for edge in (left, right) for step in range(1, 4)]
    sets = [defs.shape(f"bulbs{first}", svg.path(dots(places[first::3]), None)) for first in range(3)]
    bulbs = defs.shape("bulbs", "".join(svg.use(third) for third in sets))
    glow = "".join(svg.use(bulbs, stroke=paint, stroke_width=width, opacity=opacity) for paint, width, opacity in (
        ("#ffb83e", 6.4, 0.35), ("#ffdf80", 5, 0.5)))
    glass = "".join(svg.use(third, stroke=paint, stroke_width=2.4)
                    for third, paint in zip(sets, (RED.mid, GOLD.light, MINT.mid)))
    return (glow + svg.use(bulbs, stroke=INK, stroke_width=3.7) + glass
            + svg.use(bulbs, "translate(-.5 -.55)", stroke="#fff", stroke_width=0.9))
