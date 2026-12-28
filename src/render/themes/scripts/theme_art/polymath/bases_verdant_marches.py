"""Verdant Marches: a timber fort whose keep is an abacus."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..outline import irregular_outline, rounded_path, seeded_random
from ..shading import UnitDefs, ink_line, lit_edges
from . import palette
from .bases_shared import (FORT_HEIGHT, LAMP_AMBER, LAMP_DUSK, MIDDLE, PAD_PLACES, PAD_RADIUS,
                           centered_base, gem_setting, keep_shadow, light_axis, raised_part,
                           sentry_pads)
from .sites_shared import INK, circle_path, curved_bevel, rectangle

BRASS, STONE, WALNUT, COPPER = palette.BRASS, palette.LIMESTONE, palette.WALNUT, palette.COPPER
# Walnut that hands have polished for years.
POLISHED_WALNUT = Ramp(mix(WALNUT.shadow, BRASS.shadow, 0.3),
                       mix(mix(WALNUT.mid, COPPER.mid, 0.35), BRASS.mid, 0.25),
                       mix(mix(WALNUT.light, COPPER.light, 0.4), BRASS.light, 0.4))
BEAD_GREEN = Ramp("#23803f", "#4cba5e", "#a6ea8c")
BEAD_IVORY = Ramp("#a9824f", "#efdcb2", "#fffaf0")
# Logs and planks bleached by the sun, clearly lighter than the loam of the path.
PALE_TIMBER = Ramp("#6d492c", "#b98a5c", "#e6bd8a")
WELL_WATER = "#17394a"

KEEP_HALF = 23.8
BEAM_WIDTH = 4.4
ROD_SPACING = 7.7
BEAD_WIDTH = 4.6
# Rod, counted from the middle, and how many beads lie at its western and at its eastern end. In between
# the rod is bare, which also keeps the beads clear of the gem.
ROD_COUNTS = ((-2, 4, 2), (-1, 2, 3), (0, 2, 2), (1, 3, 2), (2, 2, 4))


def square_path(half_size: float) -> str:
    return svg.polygon_path(rectangle((-half_size, -half_size), (2 * half_size, 2 * half_size)))


def timber_wall(defs: UnitDefs) -> str:
    """The fort seen from above: a stone footing, a palisade of upright logs, a plank walk behind it and
    the lawn inside. Logs and planks are the dashes of one line each."""
    meadow = palette.REGIONS[0].terrain
    footing = square_path(45) + "".join(circle_path(place, PAD_RADIUS + 0.9) for place in PAD_PLACES)
    stone = curved_bevel(defs, "stone", Ramp(STONE.mid, STONE.light, lighten(STONE.light, 0.3)),
                         MIDDLE, 50)
    lawn = defs.linear("lawn", *light_axis(28), ((0, lighten(meadow[0], 0.12)), (1, meadow[1])))
    walk = defs.shape("walk", svg.path(square_path(35.2), None))
    logs = defs.shape("logs", svg.path(square_path(40.2), None))
    planks = {"fill": "none", "stroke_linecap": "butt", "stroke_dasharray": "2.6 .4"}
    round_logs = {"fill": "none", "stroke_dasharray": "0 4.02"}
    pale, dark = PALE_TIMBER.light, PALE_TIMBER.shadow
    return (raised_part(defs, "footing", footing, stone, FORT_HEIGHT)
            + svg.path(square_path(41.6), INK)
            + svg.use(walk, None, fill=lawn, stroke=PALE_TIMBER.shadow, stroke_width=7.4)
            + svg.use(walk, None, stroke=PALE_TIMBER.mid, stroke_width=6.6, **planks)
            + svg.path("M-31 32V-31H32", "none", stroke=INK, stroke_width=1.8, opacity=0.35)
            + svg.use(logs, None, stroke=INK, stroke_width=5.2, **round_logs)
            + svg.use(logs, None, stroke=PALE_TIMBER.mid, stroke_width=4, **round_logs)
            + svg.use(logs, "translate(-.3 -.4)", stroke=pale, stroke_width=2.5, **round_logs)
            + svg.use(logs, "translate(-.2 -.2)", stroke=dark, stroke_width=0.6, **round_logs))


def garden(defs: UnitDefs) -> str:
    """The yard between wall and keep: three beds planted in rows and columns, a well with a
    bucket, a bush and a stair to the wall. The rest is lawn."""
    region = palette.REGIONS[0]
    leaf = Ramp(region.terrain[3], region.terrain[1], "#b9d97e")
    rows = defs.shape("rows", svg.path("M-3.9-1.4h8M-3.9 1.5h8", None))
    heads = {"fill": "none", "stroke_dasharray": "0 2.6"}
    bed = defs.shape("bed", (
        svg.rect(-5.7, -2.9, 11.4, 5.8, region.track, 0.8, stroke=darken(region.path, 0.3),
                 stroke_width=0.5)
        + svg.use(rows, None, stroke=leaf.mid, stroke_width=2.3, **heads)
        + svg.use(rows, "translate(-.2 -.25)", stroke=leaf.light, stroke_width=1.1, **heads)))
    beds = "".join(svg.use(bed, place) for place in (
        svg.translate(-18, -27.7), svg.translate(27.7, -18) + svg.rotate(90),
        svg.translate(-27.7, 18) + svg.rotate(90)))

    crown = svg.smooth_path(irregular_outline(
        seeded_random("polymath", "base0-bush"), (18, -27.6), 3.6, 3.6, 9, 0.2))
    bush = (svg.path(crown, INK, opacity=0.35, transform="translate(1.2 1.6)")
            + svg.path(crown, defs.lit_dome("bush", leaf, (18, -27.6), 4),
                       stroke=darken(leaf.shadow, 0.3), stroke_width=0.6))
    well = (svg.circle(-26.9, -16.8, 4, INK, opacity=0.35)
            + svg.circle(-27.7, -18, 3.9, STONE.light, stroke=INK, stroke_width=0.6)
            + svg.circle(-27.7, -18, 2.5, WELL_WATER, stroke=STONE.shadow, stroke_width=0.7)
            + svg.circle(-28.6, -18.8, 0.6, "#8fd3e0")
            + svg.circle(-29.6, -14.4, 1.5, PALE_TIMBER.mid, stroke=INK, stroke_width=0.6)
            + svg.circle(-29.6, -14.4, 0.8, WELL_WATER))
    stair = (svg.path("M-21.6 32V25h7.2V32z", PALE_TIMBER.shadow, stroke=INK, stroke_width=0.6)
             + svg.path("M-18 25.4V32", "none", stroke=PALE_TIMBER.light, stroke_width=6.4,
                        stroke_linecap="butt", stroke_dasharray="1.2 .45"))
    return beds + bush + well + stair


def bead_shape(defs: UnitDefs) -> str:
    """The id of a bead without its paint: a disc of turned wood on a rod, seen on its edge. It is wide
    across the rod and short along it."""
    half, reach = BEAD_WIDTH / 2 - 0.1, 3.3
    outline = rounded_path([(-half, -1.7), (-0.9, -reach), (0.9, -reach), (half, -1.7), (half, 1.7),
                            (0.9, reach), (-0.9, reach), (-half, 1.7)], 1.2)
    return defs.shape("bead", (
        svg.path(outline, INK, opacity=0.4, transform="translate(.8 1.1)")
        + svg.path(outline, None, **ink_line(INK, 0.5))
        + svg.path("M1.5-1.6V1.5L.6 2.7H-.9", "none", stroke=INK, stroke_width=0.9, opacity=0.25)
        + svg.path("M-1.1-.6V-1.7L-.6-2.2", "none", stroke="#fff", stroke_width=0.8, opacity=0.75)))


def beads(defs: UnitDefs, inside: float) -> str:
    """Green beads at the western end of the rods and ivory ones at the eastern end, as they were
    pushed for a sum."""
    bead = bead_shape(defs)
    west = east = ""
    for row, west_count, east_count in ROD_COUNTS:
        height = ROD_SPACING * row
        for index in range(west_count):
            west += svg.use(bead, svg.translate(BEAD_WIDTH * (index + 0.6) - inside, height))
        for index in range(east_count):
            east += svg.use(bead, svg.translate(inside - BEAD_WIDTH * (index + 0.6), height))
    paints = (defs.linear(name, (0, -3.3), (0, 3.3), (
        (0, ramp.light), (0.45, ramp.mid), (1, ramp.shadow)))
              for name, ramp in (("green", BEAD_GREEN), ("ivory", BEAD_IVORY)))
    return "".join(svg.group(content, None, fill=paint) for content, paint in zip((west, east), paints))


def corner_plates(defs: UnitDefs) -> str:
    """Brass angles over the joints of the frame, with one stud each."""
    size, width = 8.2, 2.8
    stud_place = KEEP_HALF - width
    angle = ((0, 0), (size, 0), (size, width), (width, size), (0, size))
    paint = defs.linear("plate", *light_axis(KEEP_HALF), (
        (0.05, BRASS.light), (0.2, BRASS.mid), (0.8, BRASS.mid),
        (0.95, mix(BRASS.mid, BRASS.shadow, 0.5))))
    head = defs.lit_dome("stud-dome", Ramp(BRASS.shadow, BRASS.light, "#fff3cf"), MIDDLE, 1.15)
    stud = defs.shape("stud", svg.circle(0, 0, 1.15, head, stroke=BRASS.shadow, stroke_width=0.5))
    markup = ""
    for column, row in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        corners = [(column * (KEEP_HALF - point_x), row * (KEEP_HALF - point_y))
                   for point_x, point_y in angle]
        markup += (svg.polygon(corners, paint, stroke=INK, stroke_width=0.7)
                   + svg.use(stud, svg.translate(column * stud_place, row * stud_place)))
    return markup


def abacus(defs: UnitDefs) -> str:
    """The roof of the keep: a heavy frame with five brass rods. Lamplight from the hall below shines
    between the beads."""
    wood, inside = POLISHED_WALNUT, KEEP_HALF - BEAM_WIDTH
    keep = rectangle((-KEEP_HALF, -KEEP_HALF), (2 * KEEP_HALF, 2 * KEEP_HALF))
    hall = defs.radial("hall", MIDDLE, 27, (
        (0.3, LAMP_AMBER.light), (0.5, LAMP_AMBER.mid), (0.78, LAMP_AMBER.shadow), (1, LAMP_DUSK)))
    beam = defs.linear("beam", (0, -BEAM_WIDTH / 2), (0, BEAM_WIDTH / 2), (
        (0, lighten(wood.light, 0.25)), (0.14, wood.light), (0.5, wood.mid),
        (0.85, mix(wood.mid, wood.shadow, 0.6)), (1, wood.shadow)))
    timber = defs.shape("timber", (
        svg.rect(-KEEP_HALF, -BEAM_WIDTH / 2, 2 * KEEP_HALF, BEAM_WIDTH, beam)
        + svg.path("M-20-.9q12 .8 21 .2t19 .5M-14 .9q13-.6 27 .1", "none", stroke=wood.shadow,
                   stroke_width=0.35, opacity=0.8)))
    offset, upright = KEEP_HALF - BEAM_WIDTH / 2, " rotate(-90) scale(-1 1)"
    frame = "".join(svg.use(timber, place) for place in (
        svg.translate(-offset) + upright, svg.translate(offset) + upright,
        svg.translate(0, -offset), svg.translate(0, offset)))
    rods = defs.shape("rods", svg.path("".join(
        f"M{-inside} {svg.number(ROD_SPACING * row)}h{2 * inside}" for row, *_counts in ROD_COUNTS),
        None))
    return (svg.polygon(keep, wood.shadow, **ink_line(INK, 1.1))
            + svg.path(square_path(inside), hall)
            + svg.path("M-19 19V-19H19", "none", stroke=INK, stroke_width=4, opacity=0.4)
            + svg.use(rods, "translate(1 1.4)", stroke=INK, stroke_width=1.7, opacity=0.4)
            + svg.use(rods, None, stroke=INK, stroke_width=1.9)
            + svg.use(rods, None, stroke=BRASS.mid, stroke_width=1.1)
            + svg.use(rods, "translate(0 -.2)", stroke=lighten(BRASS.light, 0.3), stroke_width=0.35)
            + beads(defs, inside) + frame
            + svg.path(square_path(inside), "none", stroke=INK, stroke_width=0.7)
            + corner_plates(defs) + lit_edges(keep, lighten(BRASS.light, 0.35), WALNUT.shadow, 0.55))


def abacus_fort() -> str:
    """From above: a square fort of timber with eight round sentry towers. Its keep is an abacus, green
    and ivory beads on brass rods over a lit hall, with the gem in the middle. The beaded square with the
    cyan gem has to survive at 1.25 pixels per unit."""
    defs = UnitDefs("polymath", "base0")
    return centered_base(timber_wall(defs) + garden(defs) + keep_shadow(defs, square_path(KEEP_HALF))
                         + sentry_pads(defs, STONE, 12) + abacus(defs)
                         + gem_setting(defs, 5.2, 1), defs)
