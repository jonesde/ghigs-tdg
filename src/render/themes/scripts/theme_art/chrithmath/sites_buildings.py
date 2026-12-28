"""The six buildings of the village, each with an outline of its own: a square workshop, a wide candy crate, a
round roof with four beams of light, a round kettle with a mold at its corner, a clock on a diamond, and a
six-sided dovecote under a dove."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, lighten, mix
from ..images import tile_image
from ..outline import polar, regular_polygon
from ..shading import UnitDefs, ink_line, painted_shadow
from ..svg import Point
from . import palette
from .sites_parts import (CENTER, INK, WORLD, cut_rectangle, flagstone_apron, fluff, laid_part, laid_tool,
                          round_shadow, slope_tone)


# Roofs

def biscuit_roof(defs: UnitDefs, left: float, top: float, width: float, half_depth: float) -> str:
    """A gable roof from above, its ridge along X. Each slope has two courses of large round biscuit
    tiles, the north one in the light, and piped icing hangs over both eaves."""
    ginger, icing, chocolate = palette.GINGERBREAD, palette.ICING, palette.CHOCOLATE
    ridge, tile, course_depth = top + half_depth, width / 5, (half_depth - 1.5) / 2
    radius, first = svg.number(tile / 2), svg.number(left - tile / 2)
    arcs = " ".join(f"{radius} {radius} 0 0 1 {svg.number(tile)} 0" for _tile in range(6))
    course = defs.shape("course", svg.path(
        f"M{first} 0a{arcs}v{svg.number(course_depth + 0.3)}H{first}Z", None))
    baked = mix(ginger.shadow, chocolate.light, 0.35)
    seam = mix(baked, chocolate.mid, 0.45)
    slopes = ""
    lit, shaded = (ginger.shadow, ginger.mid), (baked, chocolate.light)
    for flip, (near, far), tones in ((1, lit, (0.45, 0.15)), (-1, shaded, (0.1, 0.4))):
        for index, tone in enumerate(tones):
            offset = half_depth - tile / 2 - 0.4 - index * course_depth
            place = svg.translate(tile / 2 * (index % 2), ridge - flip * offset)
            slopes += svg.use(course, place + (svg.scale(1, -1) if flip < 0 else ""),
                              fill=mix(near, far, tone))
    clip = defs.clip("roof", svg.rect(left, top, width, 2 * half_depth, None))
    body = svg.rect(left, top, width, 2 * half_depth, seam, stroke=INK, stroke_width=1.8)

    def eave(edge: float, inward: float) -> str:
        """Icing with one drip per tile over the edge, and a straight inner side."""
        drips = " ".join([f"{radius} 0"] * 9)
        return (f"M{svg.numbers((left, edge))}q{svg.numbers((tile / 4, -1.8, tile / 2, 0))}t{drips}"
                f"v{svg.number(inward)}H{svg.number(left)}z")

    eaves = defs.shape("eaves", svg.path(eave(top + 0.4, 0.6) + eave(top + 2 * half_depth - 0.4, -0.6), None))
    border = "".join(svg.use(eaves, shift, fill=paint, stroke=paint, stroke_width=line_width)
                     for paint, line_width, shift in ((INK, 3, None), (icing.shadow, 1.6, None),
                                                      (icing.light, 0.8, "translate(-.2 -.25)")))
    crest = "".join(svg.line(left + 0.6, ridge + shift, left + width - 0.6, ridge + shift, paint, line_width)
                    for paint, line_width, shift in ((seam, 2.2, 0.2), (ginger.mid, 1, -0.2)))
    return (body + svg.group(slopes, None, clip_path=clip, stroke=seam, stroke_width=0.45) + crest
            + border)


def icing_eaves(defs: UnitDefs, center: Point, radius: float, drip_count: int) -> str:
    """Piped icing that hangs in round drips over the edge of a round roof. The slopes go on top."""
    icing = palette.ICING
    drips = defs.shape("drips", svg.path(fluff(center, radius, drip_count), None))
    return (svg.use(drips, "translate(.9 1.2)", opacity=0.35)
            + svg.use(drips, fill=icing.light, **ink_line(INK, 0.9)))


# Buildings

def toy_workshop() -> str:
    """Damage: a gingerbread roof with a peppermint mallet and a toy sword crossed on it."""
    defs = UnitDefs(WORLD, "site-armory")
    apron = flagstone_apron(defs, "armory", cut_rectangle(1, 1, 34, 34, 2.4))
    roof = painted_shadow("M4 4H32V32H4Z", 2.8) + biscuit_roof(defs, 4, 4.4, 28, 13.6)
    sword = defs.shape("sword", svg.path("M-2.8-14.2 0-18.6 2.8-14.2V6.4H5V9.4H1.6V17H-1.6V9.4H-5V6.4H-2.8Z",
                                         None))
    mallet = defs.shape("mallet", svg.path("M-7.4-14.4V-16H7.4V-7H1.8V17.4H-1.8V-7H-7.4Z", None))
    tools = (laid_tool(sword, (17.2, 17.2), -45, toy_sword())
             + laid_tool(mallet, (17.8, 19.1), 45, toy_mallet(defs)))
    return tile_image(apron + roof + tools, defs.markup)


def toy_sword() -> str:
    """Points along -Y, to be turned to the north-west."""
    tin, green, gold = palette.TIN, palette.FIR, palette.GOLD
    blade = (svg.path("M-2.8-14.2 0-18.6 2.8-14.2V7H-2.8Z", palette.ICING.light)
             + svg.path("M0-18.6V7H-2.8V-14.2Z", mix(tin.mid, tin.shadow, 0.35)))
    grip = (svg.path("M-1.6 9H1.6V15H-1.6Z", green.mid)
            + svg.path("M-1.4 11.6 1.4 10.6M-1.4 13.6 1.4 12.6", None, stroke=green.shadow, stroke_width=0.6))
    pommel = svg.circle(0, 16, 2, gold.mid, **ink_line(INK, 0.9)) + svg.circle(0, 15.2, 0.6, gold.light)
    guard = svg.rect(-5, 6.4, 10, 3, gold.mid, 0.6) + svg.line(-4.2, 7.3, 4.2, 7.3, gold.light, 0.7)
    return pommel + blade + grip + guard


def toy_mallet(defs: UnitDefs) -> str:
    """A peppermint head on a candy cane. The head lies toward -Y, to be turned to the north-east. Its
    lit end is then the one at -X."""
    red, icing = palette.PEPPERMINT, palette.ICING
    deep, bright = mix(red.shadow, palette.CHOCOLATE.mid, 0.2), mix(red.mid, red.shadow, 0.3)
    head = defs.linear("head", (0, -16), (0, -7), ((0, deep), (0.3, bright), (0.45, red.light),
                                                   (0.62, bright), (1, deep)))
    cane = defs.linear("cane", (-1.8, 0), (1.8, 0), ((0, icing.light), (0.5, icing.mid), (1, icing.shadow)))
    stripes = "".join(f"M-1.8 {svg.number(top)}l3.6-2.4v3.2l-3.6 2.4z" for top in (-3.4, 2.8, 9, 15.2))
    return (svg.rect(-1.8, -8, 3.6, 25.4, cane, 0.8) + svg.path(stripes, red.mid)
            + svg.rect(-7.4, -16, 14.8, 9, head, 0.8)
            + svg.path("M-5.8-15.7h2v8.4h-2z", icing.light) + svg.path("M3.8-15.7h2v8.4h-2z", icing.shadow))


# Magazine

# The plain fir green disappears in a dark crate.
GUMDROP = Ramp(palette.FIR.shadow, mix(palette.FIR.mid, palette.MINT_ICE.shadow, 0.6), palette.MINT_ICE.mid)


def candy_pantry() -> str:
    """Faster fire: an open crate of jars, each with one round candy, in rows like cartridges in their box.
    A large peppermint shell lies across it."""
    defs = UnitDefs(WORLD, "site-magazine")
    wood, chocolate, glass = palette.WOOD, palette.CHOCOLATE, palette.MINT_ICE
    apron = flagstone_apron(defs, "magazine", cut_rectangle(1.2, 4.6, 33, 26, 2.4), 1.8)
    crate = (painted_shadow("M3.6 7H32.4V29H3.6Z", 1.6)
             + svg.rect(3.6, 7, 28.8, 22, mix(wood.mid, wood.light, 0.6), 0.6, **ink_line(INK, 0.9))
             + svg.path("M32 7.6V28.6H4.2", "none", stroke=wood.shadow, stroke_width=0.8)
             + svg.path("M4 28.4V7.4H31.9", "none", stroke=lighten(wood.light, 0.35), stroke_width=0.7)
             + svg.rect(5.7, 9.1, 24.6, 17.8, chocolate.mid, 0.4, stroke=INK, stroke_width=0.7)
             + svg.path("M6 26.6V9.4H30V11.4H8V26.6Z", mix(chocolate.shadow, INK, 0.5)))
    jar = defs.shape("jar", svg.circle(0.7, 0.9, 4, "#000", opacity=0.45)
                     + svg.circle(0, 0, 3.8, glass.light, **ink_line(INK, 0.5)))
    shade = defs.radial("candy-shade", (0, 0), 3.4, ((0.45, INK, 0), (1, INK, 0.5)), (-1.1, -1.2))
    gloss = defs.shape("gloss", svg.circle(0, 0, 3, shade)
                       + svg.path("M-1.9-.3Q-1.7-1.7-.3-1.9", "none", stroke="#fff", stroke_width=0.9))
    jars = ""
    red, gold = palette.PEPPERMINT, palette.GOLD
    for index, candy in enumerate((red, gold, GUMDROP, GUMDROP, red)):
        place = svg.translate(10 + 8 * (index % 3), 13.7 + 8.6 * (index // 3))
        jars += svg.group(svg.use(jar) + svg.circle(0, 0, 3, candy.mid, stroke=candy.shadow, stroke_width=0.5)
                          + svg.use(gloss), place)
    return tile_image(apron + crate + jars + peppermint_shell(defs, (25, 19.6), 27), defs.markup)


def peppermint_shell(defs: UnitDefs, center: Point, degrees: float) -> str:
    """A striped candy with a point, in a base of gold foil. It points toward -Y before it is turned."""
    red, icing, gold = palette.PEPPERMINT, palette.ICING, palette.GOLD
    outline = defs.shape("shell", svg.path(
        "M-4.3 12.4V10.8H-3.7V9.8H-4.3V-3.4C-4.3-8.2-2.2-11.8 0-13.4 2.2-11.8 4.3-8.2 4.3-3.4V9.8H3.7V10.8H4.3"
        "V12.4Z", None))
    body = defs.linear("shell-light", (-4.3, 0), (4.3, 0), (
        (0, icing.mid), (0.3, "#fff"), (0.6, icing.mid), (1, icing.shadow)))
    brass = defs.linear("brass", (-4.3, 0), (4.3, 0), (
        (0, gold.mid), (0.25, gold.light), (0.5, gold.mid), (1, gold.shadow)))
    shade = defs.linear("shell-shade", (0, 0), (4.3, 0), ((0.3, red.shadow, 0), (1, red.shadow, 0.8)))
    stripes = ("M-4.3 1.6 4.3-2.6V1.4L-4.3 5.6ZM-3.9-6.2 2.9-9.4Q3.8-7.8 4-6.2L-4.2-2.2Z"
               "M-2.4-10.8 0-13.4 1.6-12Z")
    paint = (svg.use(outline, fill=body) + svg.path(stripes, red.mid) + svg.use(outline, fill=shade)
             + svg.path("M-4.3 12.4V10.8H-3.7V9.8H-4.3V4.4H4.3V9.8H3.7V10.8H4.3V12.4Z", brass, stroke=INK,
                        stroke_width=0.7))
    return laid_tool(outline, center, degrees, paint)


# Beacon

# Well baked gingerbread, dark enough for white icing and golden light.
BAKED = Ramp(mix(palette.GINGERBREAD.shadow, palette.CHOCOLATE.light, 0.55),
             mix(palette.GINGERBREAD.shadow, palette.CHOCOLATE.light, 0.1), palette.GINGERBREAD.mid)


def lit_steeple() -> str:
    """More range: the gingerbread roof of a tower under a large lantern of golden sugar. Its light falls on
    the roof and goes out to all four corners."""
    defs = UnitDefs(WORLD, "site-beacon")
    gold, icing = palette.GOLD, palette.ICING
    eaves, lantern = regular_polygon(CENTER, 12, 8, 22.5), regular_polygon(CENTER, 6.8, 8, 22.5)
    apron = flagstone_apron(defs, "beacon", regular_polygon(CENTER, 15.8, 8, 22.5), 1)
    slopes = "".join(svg.polygon([CENTER, eaves[index], eaves[(index + 1) % 8]],
                                 slope_tone(BAKED, 45 * (index + 1))) for index in range(8))
    roof = icing_eaves(defs, CENTER, 11.9, 16) + slopes

    reach = 20.2

    def light(name: str, paint: str, strength: float) -> str:
        return defs.radial(name, CENTER, reach, ((0.3, paint, strength), (0.6, paint, strength * 0.8),
                                              (1, paint, 0)))

    def beam(half_angle: float, paint: str) -> str:
        """Four sectors, one toward each corner of the tile."""
        sectors = "".join(f"M18 18L{svg.numbers(polar(reach, 45 + turn - half_angle, CENTER))}"
                          f"A{reach} {reach} 0 0 1 {svg.numbers(polar(reach, 45 + turn + half_angle, CENTER))}Z"
                          for turn in (0, 90, 180, 270))
        return svg.path(sectors, paint)

    beams = beam(17, light("beam", gold.mid, 0.85)) + beam(11, light("core", gold.light, 1))
    halo = svg.circle(*CENTER, 10.6, defs.radial("halo", CENTER, 10.6, ((0.6, gold.light, 0.8),
                                                                        (1, gold.mid, 0))))
    sugar = defs.radial("sugar", CENTER, 6.6, ((0.3, "#fff"), (0.62, gold.light), (1, gold.mid)))
    ribs = "".join(svg.polygon_path([polar(4.2, 22.5 + 45 * index, CENTER), lantern[index]], closed=False)
                   for index in range(8))
    lamp = (svg.polygon(lantern, sugar, **ink_line(INK, 0.9))
            + svg.path(ribs, None, stroke=gold.shadow, stroke_width=0.6)
            + svg.polygon(lantern, "none", stroke=icing.light, stroke_width=0.7))
    return tile_image(apron + roof + halo + beams + lamp, defs.markup)


# Foundry

COPPER = Ramp(mix(palette.GINGERBREAD.shadow, palette.PEPPERMINT.shadow, 0.35),
              mix(palette.GINGERBREAD.light, palette.PEPPERMINT.light, 0.45),
              mix(palette.GINGERBREAD.light, palette.ICING.light, 0.6))
KETTLE = (16.4, 17.4)


def caramel_kettle() -> str:
    """Heavier effects: a copper kettle of glowing caramel on red embers, and a mold with a finished bar."""
    defs = UnitDefs(WORLD, "site-foundry")
    red, wood, tin, gold, icing = (palette.PEPPERMINT, palette.WOOD, palette.TIN, palette.GOLD, palette.ICING)
    # A circle with one square corner, under the mold.
    corners = [polar(15.2, 90 + 30 * index, KETTLE) for index in range(10)]
    corners += [(34.4, 17.6), (35, 19.8), (35, 33.0), (33, 35.0), (18.6, 35.0)]
    apron = flagstone_apron(defs, "foundry", corners, corner_joints=True)
    ember = defs.shape("ember", svg.path("M-3 .5-2.1-1.9 .8-2.4 3-.6 2.2 1.9-.8 2.3Z", red.mid, stroke=INK,
                                         stroke_width=0.6)
                       + svg.path("M-.8-.1.8-.3", "none", stroke=mix(red.light, gold.light, 0.6),
                                  stroke_width=1.9))
    embers = (svg.circle(*KETTLE, 13.6, mix(red.shadow, INK, 0.7), stroke=INK, stroke_width=0.8)
              + "".join(svg.use(ember, svg.translate(*polar(11.7, degrees, KETTLE)) + svg.rotate(degrees + 90))
                        for degrees in range(88, 392, 32)))
    rim = defs.linear("rim", (8, 9), (25, 26), ((0, COPPER.light), (0.4, COPPER.mid), (1, COPPER.shadow)))
    glow = defs.radial("glow", KETTLE, 8, ((0, "#fff"), (0.35, gold.light), (0.75, gold.mid),
                                           (1, mix(gold.mid, red.mid, 0.45))), (15, 15.6))
    kettle = (round_shadow(KETTLE, 10, 1.6, 0.45) + svg.circle(*KETTLE, 10, rim, **ink_line(INK, 0.9))
              + svg.circle(*KETTLE, 8, glow, stroke=INK, stroke_width=0.8)
              + svg.path("M7.4 17.4A9 9 0 0 1 16.4 8.4", "none", stroke=icing.light, stroke_width=0.8)
              + svg.path("M10 16.2C9.4 21.4 15.4 25.4 20.8 21.8M12 12.8 13.2 11.8",
                         "none", stroke=icing.light, stroke_width=1.1, opacity=0.85))
    paddle = defs.shape("paddle", svg.path(
        "M-1.3-8.6Q0-10 1.3-8.6V0C2 1.6 2.6 3 2.6 5V10H-2.6V5C-2.6 3-2 1.6-1.3 0Z", None))
    shaft = defs.linear("shaft", (-2.6, 0), (2.6, 0), (
        (0.1, lighten(wood.light, 0.6)), (0.5, lighten(wood.light, 0.25)), (1, wood.mid)))
    # The caramel closes over the end of the paddle.
    ripple = (svg.path("M-4.4 9.6C-3.6 6.9 3.6 6.9 4.4 9.6 3.4 12.4-3.4 12.4-4.4 9.6Z",
                       mix(gold.mid, gold.light, 0.35))
              + svg.path("M-3.6 8.6C-1.6 7 1.6 7 3.6 8.6", "none", stroke=icing.light, stroke_width=0.8))
    tool = laid_tool(paddle, (26.2, 7.6), 50, svg.use(paddle, fill=shaft) + ripple)
    bar = Ramp(gold.mid, mix(gold.mid, gold.light, 0.6), mix(gold.light, icing.light, 0.5))
    mold = (svg.rect(22.2, 22.8, 12.4, 12.4, "#000", 1.6, opacity=0.4)
            + svg.rect(21.2, 21.6, 12.6, 12.6, defs.lit_plate("mold", tin, (21.2, 21.6), (15, 15)), 1.6,
                       **ink_line(INK, 0.9))
            + svg.rect(23.2, 23.6, 8.6, 8.6, defs.lit_plate("bar", bar, (23.2, 23.6), (8.6, 8.6)), 0.8,
                       stroke=INK, stroke_width=0.8)
            + svg.path("M27.5 24V31.8M23.6 27.9H31.4", None, stroke=gold.shadow, stroke_width=0.8)
            + svg.path("M24.2 26.6V24.6H26.2M28.8 24.6H30.6M24.2 30.6V29.2", "none", stroke="#fff",
                       stroke_width=0.7))
    return tile_image(apron + embers + kettle + tool + mold, defs.markup)


# Clocktower

def jingle_clock() -> str:
    """Time: a clock on the red hipped roof of a square tower, a jingle bell at each corner."""
    defs = UnitDefs(WORLD, "site-clocktower")
    red, icing, gold, chocolate = palette.PEPPERMINT, palette.ICING, palette.GOLD, palette.CHOCOLATE
    # A diamond with blunt tips, which leaves room for a large dial inside the box.
    apron = flagstone_apron(defs, "clocktower", cut_rectangle(1, 1, 34, 34, 13.6))

    def diamond(reach: float) -> list[Point]:
        return regular_polygon(CENTER, reach, 4, -90)

    eaves = diamond(16.5)
    outline = svg.polygon_path(eaves)
    slopes = "".join(
        svg.polygon([CENTER, eaves[index], eaves[(index + 1) % 4]], slope_tone(red, 90 * index - 45, 1.15))
        for index in range(4))
    seam = mix(red.shadow, chocolate.mid, 0.5)
    roof = (painted_shadow(outline, 1.8) + svg.path(outline, None, **ink_line(INK, 0.9)) + slopes
            + svg.path(svg.polygon_path(diamond(14.2)) + svg.polygon_path(diamond(11.8)), "none", stroke=seam,
                       stroke_width=0.5)
            + svg.path("M2.2 18 18 2.2", None, stroke=lighten(red.light, 0.4), stroke_width=0.8)
            + svg.path("M18 2V34M2 18H34", None, stroke=seam, stroke_width=1.7)
            + svg.path("M17.8 2V34M2 17.8H34", None, stroke=red.light, stroke_width=0.8))
    ticks = "M18 12.8V11.7M18 23.2V24.3M12.8 18H11.7M23.2 18H24.3"
    clock = (round_shadow(CENTER, 8.8, 3.2, 0.45)
             + svg.circle(18.6, 18.8, 8.6, gold.shadow, **ink_line(INK, 0.8))
             + svg.circle(18, 18, 8.6, defs.lit_plate("bezel", gold, (11, 11), (14, 14)), **ink_line(INK, 0.7))
             + svg.circle(18, 18, 7.1, icing.light, stroke=INK, stroke_width=0.6)
             + svg.path("M13.2 22.8A6.8 6.8 0 0 1 22.8 13.2 8.4 8.4 0 0 0 13.2 22.8Z",
                        mix(icing.shadow, icing.light, 0.3))
             + svg.path(ticks, None, stroke=chocolate.mid, stroke_width=1.3))
    pointers = defs.shape("hands", svg.path("M18 18 15 15.2", None, stroke_width=1.9)
                          + svg.path("M18 18 21.9 13.7", None, stroke_width=1.4))
    hands = (svg.use(pointers, "translate(.6 .8)", stroke="#000", opacity=0.25) + svg.use(pointers, stroke=INK)
             + svg.circle(18, 18, 1.2, red.mid, stroke=INK, stroke_width=0.6))
    leaf = defs.shape("leaf", svg.path(
        "M0 0C1.4-1.9 1.9-1.5 2.6-2.5 3-1.6 4.1-1.8 4.6-1.9 4.9-1 5.6-.5 6.4 0 5.6.5 4.9 1 4.6 1.9 4.1 1.8 3 1.6"
        " 2.6 2.5 1.9 1.5 1.4 1.9 0 0Z", palette.FIR.mid, **ink_line(INK, 0.5))
        + svg.line(1, 0, 5.4, 0, palette.FIR.light, 0.4))
    bell = defs.shape("bell", svg.circle(0.5, 0.7, 2.9, "#000", opacity=0.35)
                      + svg.circle(0, 0, 2.6, defs.lit_dome("dome", gold, (0, 0), 2.7), **ink_line(INK, 0.7))
                      + svg.path("M-1.5-.5A1.6 1.6 0 0 1-.5-1.5", "none", stroke=icing.light, stroke_width=0.7))
    corners = (0, 90, 180, 270)
    bells = "".join(svg.use(leaf, svg.translate(*polar(14.6, degrees, CENTER)) + svg.rotate(degrees + side)
                            + svg.scale(0.85)) for degrees in corners for side in (128, 232))
    bells += "".join(svg.use(bell, svg.translate(*polar(14.2, degrees, CENTER))) for degrees in corners)
    return tile_image(apron + roof + bells + clock + hands, defs.markup)


# Aviary

# The right half of the dove, from beak to tail, with the long feathers at the tip of its wing. The halves overlap
# on the axis, or a hairline would show.
DOVE = ("M-.2-11.6H0C1.5-11.6 2.1-10.4 2-9 1.9-7.8 1.6-7 2.4-6.2 4.4-8 7.4-9.4 10-8 12.4-6.6 13.6-3.6 13.8-.2"
        " 13.7 1 12.4 1 12 0 12 2 10.4 2 9.8.8 9.7 2.8 8.1 2.8 7.5 1.6 7.3 3.6 5.8 3.6 5.2 2.6 4.6 4 3.2 4 2.2 3.6"
        " 1.9 5 2 6 2.6 7L4.4 10C3.8 11.2 2.7 11.2 2 10.6 1.6 11.6.7 11.8 0 11.6H-.2Z")
FEATHERS = "M5.2 2.6 5.6-.6M7.5 1.6 7.6-2M9.8.8 9.4-3.2M12 0 10.8-4M2 10.6 1 7.4"


def dove_stable() -> str:
    """Better against flyers: a gingerbread dovecote with a round hole in its roof, and a white dove over it."""
    defs = UnitDefs(WORLD, "site-aviary")
    icing, chocolate = palette.ICING, palette.CHOCOLATE
    apron = flagstone_apron(defs, "aviary", regular_polygon(CENTER, 17, 6), corner_joints=True)
    eaves = regular_polygon(CENTER, 13.7, 6)
    slopes = "".join(svg.polygon([CENTER, eaves[index], eaves[(index + 1) % 6]],
                                 slope_tone(BAKED, 60 * index + 30, 1.1)) for index in range(6))
    courses = "".join(svg.polygon_path(regular_polygon(CENTER, reach, 6)) for reach in (9.6, 5.8))
    # Every edge is five drops long.
    drops = defs.shape("drops", svg.polygon(eaves, "none", stroke_dasharray="0 2.74"))
    roof = (painted_shadow(svg.polygon_path(eaves), 1.6) + svg.polygon(eaves, None, stroke=INK, stroke_width=3.4)
            + slopes + svg.path(courses, "none", stroke=BAKED.shadow, stroke_width=0.6)
            + svg.use(drops, stroke=INK, stroke_width=4.2)
            + svg.use(drops, stroke=icing.mid, stroke_width=3))
    hole = (svg.circle(19, 26, 3.4, icing.light, **ink_line(INK, 0.6))
            + svg.circle(19, 26, 2.3, chocolate.shadow, stroke=INK, stroke_width=0.6))
    return tile_image(apron + roof + hole + flying_dove(defs, (17, 14.9), -52), defs.markup)


def flying_dove(defs: UnitDefs, center: Point, degrees: float) -> str:
    """A white dove from above with spread wings, its head toward -Y before it is turned."""
    icing, tin = palette.ICING, palette.TIN
    half = defs.shape("dove-half", svg.path(DOVE, None))
    whole = defs.shape("dove", svg.use(half) + svg.use(half, "scale(-1 1)"))
    marks = defs.shape("feathers", svg.path(FEATHERS, "none"))
    white = defs.linear("white", (0, -8), (0, 11), ((0.3, icing.light), (0.6, tin.light), (1, tin.mid)))
    beak = svg.path("M-1-11.2H1L0-14Z", palette.GOLD.mid, stroke=INK, stroke_width=0.6)
    paint = (svg.use(whole, fill=white)
             + svg.group(svg.use(marks) + svg.use(marks, "scale(-1 1)"), None, stroke=tin.shadow,
                         stroke_width=0.5, opacity=0.8)
             + svg.path("M-2-6C-3.4-2 -2.4 4 0 7.4 2.4 4 3.4-2 2-6Z", icing.light)
             + svg.path("M-1.6-9.7v-.3M1.6-9.7v-.3", None, stroke=INK, stroke_width=0.8))
    return svg.group(laid_part(whole, (0, 0), degrees, beak + paint, 2.4, 2),
                     svg.translate(*center) + svg.scale(0.81))
