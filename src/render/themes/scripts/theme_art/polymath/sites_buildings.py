"""The six buildings of Polymath. Each has an outline of its own: a square, an oblong, a disc with
four beams, an L beside a disc, an octagon, and a square with round corners."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..images import tile_image
from ..outline import inset_outline, polar, regular_polygon
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette
from .sites_shared import (INK, between, circle_path, curved_bevel, facing_tone, hipped_roof,
                           limestone_apron, rectangle, roof_ramp, shadow_place, spoke, turned)

BRASS, IVORY, SLATE, STEEL, STONE = (
    palette.BRASS, palette.IVORY, palette.SLATE, palette.STEEL, palette.LIMESTONE)
CENTER: Point = (18, 18)
# The hot metal that marks the building which raises tower damage.
HOT_TIP = palette.TOWER_COLORS["cannon"]
HOT_METAL = "#ffa53c"


def drafting_dividers(defs: UnitDefs, hinge: Point, tips: tuple[Point, Point]) -> str:
    """An open pair of dividers with its shadow. Both legs have their lit side in the west, and
    their points are red-hot."""
    steel, brass, head_radius = palette.STEEL, palette.BRASS, 3
    legs, lit_halves, hot_points = "", "", ""
    for tip in tips:
        length = math.dist(hinge, tip)
        west_x, west_y = (hinge[1] - tip[1]) / length, (tip[0] - hinge[0]) / length
        half_widths = ((0, 1.5), (0.5, 1.9), (0.56, 1.25), (0.84, 0.95), (1, 0.1))
        axis = [between(hinge, tip, share) for share, _half_width in half_widths]
        west, east = ([(point_x + side * half_width * west_x, point_y + side * half_width * west_y)
                       for (point_x, point_y), (_share, half_width) in zip(axis, half_widths)]
                      for side in (1, -1))
        legs += svg.polygon_path([*west, *reversed(east)])
        lit_halves += svg.polygon_path([*west, *reversed(axis)])
        hot_points += svg.polygon_path([*west[3:], *reversed(east[3:])])
    grip = (hinge[0] - 1.3, hinge[1] - 6, 2.6, 5)
    outline = defs.shape("dividers", (
        svg.path(legs, None) + svg.circle(*hinge, head_radius, None) + svg.rect(*grip, None, 0.8)))
    grip_paint = defs.linear("grip", (grip[0], 0), (grip[0] + grip[2], 0), (
        (0, brass.mid), (0.3, brass.light), (1, brass.shadow)))
    head_paint = defs.lit_dome("head", brass, hinge, head_radius)
    knurls = "".join(f"M{svg.numbers((grip[0] + 0.4, grip[1] + 1 + 0.9 * index))}h1.8"
                     for index in range(3))
    return (svg.use(outline, "translate(1.2 1.6)", opacity=0.35)
            + svg.use(outline, None, fill=INK, stroke=INK, stroke_width=1.8)
            + svg.path(legs, mix(steel.mid, steel.shadow, 0.3))
            + svg.path(lit_halves, lighten(steel.light, 0.35))
            + svg.path(hot_points, HOT_TIP, stroke=INK, stroke_width=0.35)
            + svg.rect(*grip, grip_paint, 0.8)
            + svg.path(knurls, "none", stroke=brass.shadow, stroke_width=0.35)
            + svg.circle(*hinge, head_radius, head_paint, stroke=INK, stroke_width=0.6)
            + svg.circle(*hinge, 1, steel.light, stroke=INK, stroke_width=0.5))


def armory() -> str:
    """A large pair of dividers with hot points, laid open over the ridge of a hipped roof."""
    defs = UnitDefs("polymath", "site-armory")
    apron = limestone_apron(defs, [(3.4, 3.4), (32.6, 3.4), (32.6, 32.6), (3.4, 32.6)],
                            "M10.7 4v28M18 4v28M25.3 4v28M4 10.7h28M4 18h28M4 25.3h28")
    eaves = [(6.2, 6.2), (29.8, 6.2), (29.8, 29.8), (6.2, 29.8)]
    roof = painted_shadow(svg.polygon_path(eaves), 2.4) + hipped_roof(
        defs, eaves, ((18, 14), (18, 22)), roof_ramp(palette.BUILDING_COLORS["armory"]))
    dividers = drafting_dividers(defs, (18, 8), ((5.6, 33.6), (30.4, 33.6)))
    return tile_image(apron + roof + dividers, defs.markup)


def cartridge_base(defs: UnitDefs, ramp: Ramp) -> str:
    """A cartridge that stands in the tray, seen from above: flange, face, and the copper primer."""
    copper, radius = palette.COPPER, 3.5
    flange = curved_bevel(defs, "flange", ramp, (0, 0), radius)
    face = defs.linear("face", (-2.4, -2.4), (2.4, 2.4), (
        (0, ramp.light), (0.45, mix(ramp.light, ramp.mid, 0.5)), (1, ramp.mid)))
    return defs.shape("cartridge", (
        svg.circle(0, 0, radius, flange, stroke=INK, stroke_width=0.7)
        + svg.circle(0, 0, 2.5, face, stroke=mix(ramp.shadow, ramp.mid, 0.4), stroke_width=0.35)
        + svg.circle(0, 0, 1.2, copper.mid, stroke=mix(copper.shadow, INK, 0.6), stroke_width=0.5)
        + svg.circle(-0.35, -0.35, 0.4, lighten(copper.light, 0.4))))


def loose_cartridge(defs: UnitDefs, ramp: Ramp, position: Point, degrees: float) -> str:
    """The sixth cartridge, which lies across the corner of the tray: flange, case and copper bullet."""
    copper = palette.COPPER
    case = defs.linear("case", (0, -2.9), (0, 2.9), (
        (0, ramp.mid), (0.25, lighten(ramp.light, 0.4)), (0.5, ramp.mid), (1, ramp.shadow)))
    bullet = defs.linear("bullet", (0, -2.4), (0, 2.4), (
        (0, copper.mid), (0.3, lighten(copper.light, 0.3)), (0.55, copper.mid), (1, copper.shadow)))
    case_outline = "M-9.4-3H-7.4V-2.5H2L3.4-2V2L2 2.5H-7.4V3H-9.4Z"
    bullet_outline = "M3.4-2Q7.6-1.9 9.8 0Q7.6 1.9 3.4 2Z"
    outline = case_outline + bullet_outline
    turn = svg.rotate(degrees)
    return (svg.path(outline, INK, opacity=0.45, transform=f"{shadow_place(position, 2.6)} {turn}")
            + svg.group(
                svg.path(case_outline, case, **ink_line(INK, 0.8))
                + svg.path(bullet_outline, bullet, **ink_line(INK, 0.8))
                + svg.path("M-7.4-2.5V2.5M3.4-2V2", "none", stroke=INK, stroke_width=0.5),
                f"{svg.translate(*position)} {turn}"))


def magazine() -> str:
    """Six cartridges for an ochre tray. Five stand in it, and one lies across its corner. The south wall
    of the tray is an ivory scale rule."""
    defs = UnitDefs("polymath", "site-magazine")
    ochre = roof_ramp(palette.BUILDING_COLORS["magazine"])
    apron = limestone_apron(defs, rectangle((2, 4.4), (31.2, 26.6)),
                            "M12.7 5v25.4M23.2 5v25.4M2.6 17.7h30")
    corners = rectangle((4.4, 6.6), (26.4, 22.2))
    wall = defs.linear("wall", (6, 6), (29, 29), (
        (0, lighten(ochre.mid, 0.2)), (0.5, ochre.mid), (1, darken(ochre.mid, 0.2))))
    compartment = rectangle((6.2, 8.4), (22.8, 15.6))
    walls_shadow = "M6.2 24V8.4H29V10.4H8V24Z"
    scale_rule = rectangle((5.5, 24.9), (24.2, 2.9))
    ticks = "".join(f"M{svg.number(7.4 + 2.05 * index)} 25.1v{1.9 if index % 5 == 0 else 1.1}"
                    for index in range(11))
    tray = (painted_shadow(svg.polygon_path(corners), 3)
            + svg.polygon(corners, wall, **ink_line(INK, 0.9))
            + lit_edges(corners, lighten(ochre.light, 0.4), ochre.shadow, 0.55)
            + svg.polygon(compartment, "#2a2018", stroke=INK, stroke_width=0.6)
            + svg.path(walls_shadow, "#000", opacity=0.45)
            + svg.polygon(scale_rule, IVORY.light, stroke=INK, stroke_width=0.5)
            + svg.path(ticks, "none", stroke=INK, stroke_width=0.55))
    brass = Ramp(BRASS.shadow, ochre.mid, "#ffe79a")
    cartridge = cartridge_base(defs, brass)
    places = ((10.2, 12.4), (17.6, 12.4), (25, 12.4), (10.2, 20.1), (17.6, 20.1))
    rounds = "".join(svg.use(cartridge, svg.translate(*place)) for place in places)
    return tile_image(apron + tray + rounds + loose_cartridge(defs, brass, (25.6, 23), -33), defs.markup)


def beacon() -> str:
    """A round tower top. Its blue lens throws four broad beams over the parapet and the ground, and the
    longer pair gives the lamp a direction."""
    defs = UnitDefs("polymath", "site-beacon")
    floor = defs.linear("floor", (8, 8), (28, 28), (
        (0, mix(STONE.light, STONE.mid, 0.6)), (0.5, mix(STONE.mid, STONE.shadow, 0.35)),
        (1, darken(STONE.shadow, 0.12))))
    parapet = curved_bevel(defs, "parapet", Ramp(darken(STONE.shadow, 0.2), STONE.mid,
                                                 lighten(STONE.light, 0.5)), CENTER, 13)
    # Every second one of the twelve blocks is darker.
    block = math.tau * 10.4 / 12
    joints = "".join(spoke(CENTER, 30 * index, 8, 12.4) for index in range(12))
    tower = (painted_shadow(circle_path(CENTER, 13.4), 2.8)
             + svg.circle(*CENTER, 13.4, floor, **ink_line(INK, 0.9))
             + svg.circle(*CENTER, 10.4, "none", stroke=STONE.shadow, stroke_width=4, opacity=0.45,
                          stroke_dasharray=svg.number(block), stroke_linecap="butt")
             + svg.path(joints, "none", stroke=darken(STONE.shadow, 0.35), stroke_width=0.45)
             + svg.circle(*CENTER, 12.9, "none", stroke=parapet, stroke_width=1.1)
             + painted_shadow(circle_path(CENTER, 8), 2))
    # At this length and spread the corners of a long beam just stay inside the box.
    length = 20.8
    amber = defs.radial("amber", (0, 0), length, (
        (0.35, "#ffc23c"), (0.65, "#ffb52e", 0.92), (1, "#ffa81e", 0.12)))
    white = defs.radial("white", (0, 0), length, (
        (0.35, "#fff"), (0.65, palette.CHALK, 0.95), (1, "#ffe9a0", 0.1)))
    beam = ""
    for half_spread, paint in ((14.6, amber), (7.5, white)):
        start, end = (svg.numbers(polar(length, turn)) for turn in (-half_spread, half_spread))
        inner_start, inner_end = (svg.numbers(polar(5, 2 * turn)) for turn in (-half_spread, half_spread))
        beam += svg.path(f"M{inner_start}L{start}A{length} {length} 0 0 1 {end}L{inner_end}Z", paint)
    beam = defs.shape("beam", beam)
    beams = "".join(
        svg.use(beam, f"{svg.translate(*CENTER)} {svg.rotate(degrees)} {svg.scale(size)}".strip())
        for degrees, size in ((-45, 1), (135, 1), (45, 0.83), (225, 0.83)))
    return tile_image(tower + beams + faceted_lens(defs), defs.markup)


def faceted_lens(defs: UnitDefs) -> str:
    """Blue glass cut into three rings of facets, in a brass mounting. The lamp shows through the flat
    middle."""
    blue = roof_ramp(palette.BUILDING_COLORS["beacon"])
    rim, table = (regular_polygon(CENTER, radius, 8, 22.5) for radius in (6.4, 2.4))
    middle = [polar(4.9, 45 * index, CENTER) for index in range(8)]
    outer = kites = inner = ""
    for index in range(8):
        following = (index + 1) % 8
        tone = facing_tone(blue, 45 * following)
        outer += svg.polygon([rim[index], rim[following], middle[following]], tone)
        kites += svg.polygon([rim[index], middle[following], table[index], middle[index]],
                             facing_tone(blue, 45 * index + 22.5))
        inner += svg.polygon([table[index], middle[following], table[following]], lighten(tone, 0.25))
    lamp = defs.radial("lamp", CENTER, 5.6, (
        (0.4, "#fff6d0"), (0.62, "#ffe9a8", 0.7), (0.95, "#ffe9a8", 0)))
    mounting = curved_bevel(defs, "mounting", BRASS, CENTER, 7.8)
    return (svg.circle(*CENTER, 7.8, mounting, stroke=INK, stroke_width=0.8)
            + svg.polygon(rim, blue.mid, stroke=INK, stroke_width=0.8) + outer + kites + inner
            + svg.circle(*CENTER, 5.6, lamp) + svg.polygon(table, "#fff"))


def foundry() -> str:
    """Two roof wings that form an L around a yard. There a crucible pours molten metal into a mold,
    which stands at the end of the south wing."""
    defs = UnitDefs("polymath", "site-foundry")
    pit = (24.6, 11.8)
    stone = defs.linear("yard", (17, 4), (33, 20), (
        (0, STONE.light), (0.6, STONE.mid), (1, STONE.shadow)))
    edge = curved_bevel(defs, "yard-edge", STONE, pit, 9)
    yard = (painted_shadow(circle_path(pit, 9.4), 2)
            + svg.circle(*pit, 9.4, stone, **ink_line(INK, 0.9))
            + svg.circle(*pit, 9.1, "none", stroke=edge, stroke_width=0.6))
    apron = limestone_apron(
        defs, [(2, 2.4), (15, 2.4), (15, 20.4), (33.4, 20.4), (33.4, 33), (2, 33)],
        "M2.6 11h11.8M2.6 19h11.8M24 21v11.4")
    return tile_image(yard + apron + angled_roof(defs) + casting_mold(defs)
                      + molten_crucible(defs, pit), defs.markup)


def angled_roof(defs: UnitDefs) -> str:
    """The tiled roof of the foundry with its square chimney. The ridge follows the L, with a hip at both
    ends, and the eaves that face the crucible shine in its light."""
    red = Ramp("#642427", palette.BUILDING_COLORS["foundry"], "#e2805c")
    eaves = [(4.4, 4.8), (12.8, 4.8), (12.8, 22.6), (23.2, 22.6), (23.2, 31), (4.4, 31)]
    northwest, inner_north, inner, inner_east, southeast, southwest = eaves
    north, corner, east = (8.6, 9), (8.6, 26.8), (19, 26.8)
    # Eave, ridge, and the direction in which the slope falls.
    slopes = (((northwest, inner_north), (north, north), 270),
              ((southwest, northwest), (corner, north), 180),
              ((inner, inner_east), (corner, east), 270),
              ((inner_north, inner), (north, corner), 0),
              ((inner_east, southeast), (east, east), 0),
              ((southeast, southwest), (east, corner), 90))
    surfaces = courses = ""
    for eave, ridge, degrees in slopes:
        surfaces += svg.polygon([*eave, *ridge[::-1]], facing_tone(red, degrees))
        for share in (0.33, 0.67):
            courses += svg.polygon_path([between(eave[side], ridge[side], share) for side in (0, 1)],
                                        closed=False)
    ridges = (svg.polygon_path([northwest, north, inner_north], closed=False)
              + svg.polygon_path([north, corner, east, inner_east], closed=False))
    flue = rectangle((5.3, 23.4), (6.8, 6.8))
    embers = defs.radial("embers", (8.9, 27), 2.6, ((0, "#ffd84d"), (0.35, "#ff8a4d"), (1, "#5a1c12")))
    chimney = (painted_shadow(svg.polygon_path(flue), 3)
               + svg.polygon(flue, STONE.mid, stroke=INK, stroke_width=0.9)
               + lit_edges(flue, lighten(STONE.light, 0.4), STONE.shadow, 0.9)
               + svg.polygon(inset_outline(flue, 1.7), embers, stroke=INK, stroke_width=0.9))
    return (painted_shadow(svg.polygon_path(eaves), 2.4)
            + svg.polygon(eaves, red.shadow, **ink_line(INK, 0.9)) + surfaces
            + svg.path(courses, "none", stroke=red.shadow, stroke_width=0.4, opacity=0.55)
            + svg.path(ridges, "none", stroke=lighten(red.light, 0.25), stroke_width=0.8)
            + lit_edges(eaves, lighten(red.light, 0.3), darken(red.shadow, 0.25), 0.6)
            + svg.polyline([(12.5, 6), (12.5, 22.9), (22.8, 22.9)], HOT_TIP, 0.7) + chimney)


def casting_mold(defs: UnitDefs) -> str:
    """A dark steel block with a triangular form full of glowing metal."""
    block = rectangle((25.2, 22.6), (7, 8.6))
    steel = defs.linear("mold", block[0], block[2], ((0, STEEL.mid), (1, SLATE.mid)))
    return (painted_shadow(svg.polygon_path(block), 1.6)
            + svg.polygon(block, steel, stroke=INK, stroke_width=0.9)
            + lit_edges(block, STEEL.light, SLATE.shadow, 0.6)
            + svg.path("M26.7 24.3h4l-2 5z", HOT_METAL, stroke=INK, stroke_width=0.8))


def molten_crucible(defs: UnitDefs, center: Point) -> str:
    """A round steel pot from above. Its metal runs over a short lip down into the mold."""
    left, top = center
    metal = defs.radial("metal", (left - 0.8, top - 0.8), 7, (
        (0, palette.CHALK), (0.35, "#ffe066"), (0.8, "#ff8a3c"), (1, HOT_METAL)))
    steel = defs.lit_plate("pot", STEEL, (left - 7, top - 7), (13, 13))
    turn = svg.rotate(64, left, top)
    lip = svg.rect(left + 5, top - 3, 5, 6, steel, 0.6, transform=turn, **ink_line(INK, 0.8))
    channel = f"M{svg.numbers((left + 4, top - 1.5))}h6.2v3h-6.2z"
    stream = svg.path("M27.5 20.8L30.2 19.6Q30.2 22.4 29.6 25.6H27.9Q28.2 23 27.5 20.8Z", HOT_METAL,
                      **ink_line(INK, 0.5))
    crust = (f"M{svg.numbers((left + 0.6, top - 5.2))}q3.4.2 4.4 3.4q.3 1.6-.6 2.6"
             "q-1.2-.6-1.2-2.4q-.4-1.4-1.8-1.4q-1.2-.8-.8-2.2z")
    return (painted_shadow(circle_path(center, 7.8), 2.4, 0.45) + lip
            + svg.circle(left, top, 7.7, steel, **ink_line(INK, 0.9))
            + svg.circle(left, top, 7.3, "none", stroke=lighten(STEEL.light, 0.4), stroke_width=0.6,
                         stroke_dasharray="17 28.87", transform=svg.rotate(158, left, top))
            + svg.circle(left, top, 5.8, INK, stroke=INK, stroke_width=1)
            + svg.path(channel, INK, stroke=INK, stroke_width=1, transform=turn)
            + stream + svg.circle(left, top, 5.8, metal) + svg.path(channel, HOT_METAL, transform=turn)
            + svg.path(crust, "#a8341f", opacity=0.8))


def clocktower() -> str:
    """An octagonal roof around a large dial that lies flat on top. Four brass balls stand on its apron."""
    defs = UnitDefs("polymath", "site-clocktower")
    color = palette.BUILDING_COLORS["clocktower"]
    violet = Ramp("#43285f", color, "#d8b2f4")
    ball = defs.shape("ball", (
        svg.circle(0, 0, 2.6, STONE.mid, **ink_line(INK, 0.9))
        + painted_shadow(circle_path((0, 0), 1.6), 0.9)
        + svg.circle(0, 0, 1.7, defs.lit_dome("brass", BRASS, (0, 0), 1.9), stroke=INK, stroke_width=0.6)))
    balls = "".join(svg.use(ball, svg.translate(*polar(17, degrees, CENTER)))
                    for degrees in (45, 135, 225, 315))
    apron = limestone_apron(defs, regular_polygon(CENTER, 16.8, 8, 22.5), "M18 3v30M3 18h30")
    eaves, top = (regular_polygon(CENTER, radius, 8, 22.5) for radius in (14.4, 9))
    slopes = ribs = courses = ""
    for index in range(8):
        following = (index + 1) % 8
        slopes += svg.polygon([eaves[index], eaves[following], top[following], top[index]],
                              facing_tone(violet, 45 * following))
        ribs += svg.polygon_path([eaves[index], top[index]], closed=False)
        for share in (0.35, 0.68):
            courses += svg.polygon_path(
                [between(eaves[side], top[side], share) for side in (index, following)], closed=False)
    roof = (painted_shadow(svg.polygon_path(eaves), 2.4)
            + svg.polygon(eaves, violet.shadow, **ink_line(INK, 0.9)) + slopes
            + svg.path(courses, "none", stroke=violet.shadow, stroke_width=0.35, opacity=0.6)
            + svg.path(ribs, "none", stroke=violet.shadow, stroke_width=0.6, transform="translate(.3 .35)")
            + svg.path(ribs, "none", stroke=lighten(violet.light, 0.35), stroke_width=0.5)
            + lit_edges(eaves, lighten(violet.light, 0.3), darken(violet.shadow, 0.2), 0.5))
    return tile_image(balls + apron + balls + roof + clock_dial(defs), defs.markup)


def clock_dial(defs: UnitDefs) -> str:
    """A pale dial in a raised brass ring, with twelve ticks. Its hands show ten past ten, so they stay
    apart at any size."""
    paint = defs.linear("dial", (11, 11), (25, 25), (
        (0, palette.CHALK), (0.6, IVORY.light), (1, IVORY.mid)))
    bezel = curved_bevel(defs, "bezel", BRASS, CENTER, 10)
    hub = defs.lit_dome("hub", BRASS, CENTER, 1.6)
    ticks = "".join(spoke(CENTER, 30 * index, 6.7 if index % 3 else 6, 7.4) for index in range(12))
    minute_hand = turned([(17.1, 19.6), (17.2, 12.6), (18, 11.2), (18.8, 12.6), (18.9, 19.6)], 60, CENTER)
    hour_hand = turned([(16.8, 18), (17, 14.2), (18, 12.8), (19, 14.2), (19.2, 18)], 305, CENTER)
    hands = svg.polygon_path(minute_hand) + svg.polygon_path(hour_hand)
    return (painted_shadow(circle_path(CENTER, 10.2), 3, 0.45)
            + svg.circle(*CENTER, 10, bezel, stroke=INK, stroke_width=0.9)
            + svg.circle(*CENTER, 8.2, paint, stroke=INK, stroke_width=0.6)
            + svg.path("M10.3 19.6A7.8 7.8 0 0 1 22.6 11.7", "none", stroke=IVORY.shadow, stroke_width=0.7,
                       opacity=0.5)
            + svg.path(ticks, "none", stroke=INK, stroke_width=0.8)
            + painted_shadow(hands, 1.2, 0.3) + svg.path(hands, INK)
            + svg.circle(*CENTER, 1.6, hub, stroke=INK, stroke_width=0.5))


class PaperBird:
    """A white bird with spread wings, folded from paper. It flies toward +X."""

    def __init__(self, defs: UnitDefs) -> None:
        wing = [(3.2, -1.4), (4, -5.2), (-2.6, -10.4), (-1.8, -5.2), (-2.4, -1.4)]
        body = [(7, 0), (5.6, -1.6), (4, -1.7), *wing, (-7, -3), (-5.4, 0)]
        self.outline = defs.shape("bird", svg.polygon(
            [*body, *[(point_x, -point_y) for point_x, point_y in reversed(body[1:-1])]], None))
        self.wing = defs.shape("wing", svg.polygon(wing, None))
        self.markings = defs.shape("markings", (
            svg.path("M-2.4 1.4L-7 3L-5.4 0H7L4 1.7Z", "#d3dee4")
            + svg.path("M3.2-1.4H-2.4M3.2 1.4H-2.4M4-5.2L-1.8-5.2M4 5.2L-1.8 5.2",
                       "none", stroke="#7d929d", stroke_width=0.45)
            + svg.path("M6.2-1.1L9 0L6.2 1.1Z", "#ffab2e", stroke=INK, stroke_width=0.6)))

    def shadow(self, position: Point, heading: float, size: float) -> str:
        """The shadow on the floor, far enough from the bird to lift it."""
        return svg.use(self.outline, f"{shadow_place(position, 4.4)} {svg.rotate(heading)} {svg.scale(size)}",
                       fill="#000", opacity=0.55)

    def drawn(self, position: Point, heading: float, size: float) -> str:
        """The wing that lies in the south-east is shaded."""
        right_wing_is_shaded = math.cos(math.radians(heading + 90 - 45)) > 0
        return svg.group(
            svg.use(self.outline, None, fill="#fff", **ink_line(INK, 1.2))
            + svg.use(self.wing, "scale(1 -1)" if right_wing_is_shaded else None, fill="#b7c7d1")
            + svg.use(self.markings),
            f"{svg.translate(*position)} {svg.rotate(heading)} {svg.scale(size)}")


def cage_apron(inset: float) -> str:
    """Path data for the slab of the aviary: a square with a round foot at each corner and a step in
    the south."""
    data = "".join(circle_path((column, row), 4 - inset)
                   for column in (6.4, 29.6) for row in (5.6, 28.4))
    for left, top, width, height in ((4.2, 3.4, 27.6, 27.2), (12, 24, 12, 10.4)):
        data += svg.polygon_path(rectangle((left + inset, top + inset),
                                           (width - 2 * inset, height - 2 * inset)))
    return data


def aviary() -> str:
    """A square cage under five straight wires, with its door folded down in the south. Two birds fly
    over it, and their shadows lie on the floor beneath the wires."""
    defs = UnitDefs("polymath", "site-aviary")
    teal = roof_ramp(palette.BUILDING_COLORS["aviary"])
    stone = defs.linear("apron", (3, 3), (33, 33), (
        (0, STONE.light), (0.6, STONE.mid), (1, mix(STONE.mid, STONE.shadow, 0.5))))
    edge = curved_bevel(defs, "edge", STONE, CENTER, 16)
    apron = (painted_shadow(cage_apron(0), 2) + svg.path(cage_apron(0), edge, **ink_line(INK, 0.9))
             + svg.path(cage_apron(0.6), stone))
    frame = rectangle((6.4, 5.6), (23.2, 22.8))
    inside = inset_outline(frame, 1.8)
    floor = defs.linear("floor", (7, 7), (28, 28), (
        (0, mix(teal.mid, teal.shadow, 0.5)), (1, mix(teal.mid, teal.shadow, 0.15))))
    door = rectangle((13.6, 28.6), (8.8, 4.2))
    cage = (painted_shadow(svg.polygon_path(frame), 2.4)
            + svg.polygon(frame, teal.mid, **ink_line(INK, 0.9))
            + lit_edges(frame, lighten(teal.light, 0.3), teal.shadow, 0.7)
            + svg.polygon(inside, floor, stroke=INK, stroke_width=0.7)
            + painted_shadow(svg.polygon_path(door), 1)
            + svg.polygon(door, teal.shadow, stroke=INK, stroke_width=0.9)
            + svg.path("M14.4 29.2v3H21.6v-3M16.9 29.2v3M19.2 29.2v3", "none", stroke=teal.light,
                       stroke_width=0.9))
    wire_lines = "".join(f"M{svg.number(18 + 3.9 * step)} 7.4v19.2" for step in range(-2, 3))
    wires = (svg.path(wire_lines, "none", stroke=teal.shadow, stroke_width=0.8, opacity=0.4,
                      transform="translate(.9 .6)")
             + svg.path(wire_lines, "none", stroke=lighten(teal.light, 0.45), stroke_width=0.8))
    knob = defs.lit_dome("knob", BRASS, (0, 0), 2)
    post = defs.shape("post", svg.circle(0, 0, 2, knob, stroke=INK, stroke_width=0.8))
    posts = "".join(svg.use(post, svg.translate(*corner)) for corner in frame)
    bird = PaperBird(defs)
    flights = (((21.6, 11.6), -30, 0.7), ((12.9, 21), -58, 0.7))
    shadows = svg.group("".join(bird.shadow(*flight) for flight in flights),
                        clip_path=defs.clip("cage", svg.polygon(inside, None)))
    birds = "".join(bird.drawn(*flight) for flight in flights)
    return tile_image(apron + cage + shadows + wires + posts + birds, defs.markup)


BUILDINGS = {
    "armory": armory,
    "magazine": magazine,
    "beacon": beacon,
    "foundry": foundry,
    "clocktower": clocktower,
    "aviary": aviary,
}
