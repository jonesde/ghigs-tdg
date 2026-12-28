"""The base of the Icon Snows: a church with five domes in a candlelit court, behind a wall with eight towers."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import base_image
from ..outline import polar
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .bases_parts import (BASE_CENTER, INK, PAD_CENTERS, WORLD, ground_shadow, inner_shadow, placed,
                          polygon_shadow, sentry_pads)
from .sites_parts import slope_tone

ICING, GOLD, RED = palette.ICING, palette.GOLD, palette.PEPPERMINT
ICE, CRUST, PACKED, NIGHT = palette.REGIONS[2].terrain
STONE = Ramp(mix(palette.FLAGSTONE.shadow, NIGHT, 0.45), mix(palette.FLAGSTONE.light, CRUST, 0.45),
             mix(ICING.light, ICE, 0.35))
ROOF_BLUE = Ramp(mix(NIGHT, INK, 0.25), mix(NIGHT, PACKED, 0.6), mix(CRUST, ICE, 0.2))
SHADE = mix(palette.REGIONS[2].cliff, INK, 0.2)
COURT = (21.0, 21.0, 87.0, 87.0)
CORNERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))

# The church around its middle: half the width of an arm, the corner bays, and the length of an arm.
ARM, BAY, REACH = 9.4, 17.6, 24.6
SMALL_DOME_DISTANCE = 14.7


def icon_snows_base() -> str:
    defs = UnitDefs(WORLD, "base2")
    court = walled_court(defs) + church_shadow() + candles(defs) + towers(defs)
    return base_image(court + church(defs), defs.markup)


# Court

def walled_court(defs: UnitDefs) -> str:
    left, top, right, bottom = COURT
    corners = [(left, top), (right, top), (right, bottom), (left, bottom)]
    outline = defs.shape("outline", svg.rect(14.6, 14.6, 78.8, 78.8, None)
                         + "".join(svg.circle(*center, 11.2, None) for center in PAD_CENTERS))
    clip = defs.clip("court", svg.rect(left, top, right - left, bottom - top, None))
    floor = defs.linear("floor", (left, top), (right, bottom),
                        ((0, mix(ICE, "#ffffff", 0.45)), (1, mix(ICE, CRUST, 0.35))))
    joint = mix(ICE, CRUST, 0.75)
    rings = "".join(svg.circle(*BASE_CENTER, radius, "none") for radius in (29, 36, 43))
    rays = "".join(svg.polygon_path([polar(24, degrees, BASE_CENTER), polar(48, degrees, BASE_CENTER)], closed=False)
                   for degrees in range(15, 375, 30))
    paving = svg.group(rings + svg.path(rays, None, 1), None, stroke=joint, stroke_width=0.5, opacity=0.7,
                       clip_path=clip)
    wall = (svg.rect(18, 18, 72, 72, "none", stroke=INK, stroke_width=8.6)
            + svg.rect(18, 18, 72, 72, "none", stroke=STONE.mid, stroke_width=6.8)
            + svg.path("M15.2 90V15.2H90M87.2 20.8V87.2H20.8", "none", stroke=STONE.light, stroke_width=0.9)
            + svg.path("M20.8 88V20.8H88M92.8 18V92.8H18", "none", stroke=STONE.shadow, stroke_width=0.9)
            + svg.rect(16.8, 16.8, 74.4, 74.4, "none", stroke=STONE.light, stroke_width=2,
                       stroke_dasharray="2.6 1.6", stroke_linecap="butt"))
    return (ground_shadow(outline, 4, "#000", 0.5) + svg.rect(left, top, right - left, bottom - top, floor)
            + paving + snow_drifts(defs) + inner_shadow(corners, 4.6, clip, 0.3) + wall)


def towers(defs: UnitDefs) -> str:
    """Round towers of the wall. Their flat tops are the pads of the sentries: joined stones around a gold
    stud, with snow left in the lee of the north-west battlements."""
    joint = mix(STONE.mid, STONE.shadow, 0.12)
    joints = "".join(svg.polygon_path([polar(1.8, degrees), polar(near, degrees)], closed=False)
                     for degrees, near in ((45 * index + 22.5, 5.6) for index in range(8)))
    courses = "".join(svg.polygon_path([polar(5.6, degrees), polar(8.4, degrees)], closed=False)
                      for degrees in range(0, 360, 45))
    snow = "M-8.3-1.4C-7.6-6.4-3-8.8 2.4-8 .4-7.7-1-6.9-2.8-7.1-4.4-7.2-4.8-5.8-6.1-5.3-7.4-4.6-7.2-2.8-8.3-1.4Z"
    ornament = (svg.circle(0, 0, 9.4, "none", stroke=STONE.light, stroke_width=1,
                           stroke_dasharray="3 1.92", stroke_linecap="butt")
                + svg.group(svg.circle(0, 0, 5.6, None) + svg.path(joints + courses, None), None, fill="none",
                            stroke=joint, stroke_width=0.5, opacity=0.8)
                + svg.path(snow, mix(ICING.light, ICE, 0.2))
                + svg.circle(0, 0, 1, mix(GOLD.mid, GOLD.shadow, 0.3), **ink_line(INK, 0.4)))
    rim = Ramp(STONE.shadow, mix(STONE.mid, STONE.shadow, 0.4), mix(STONE.mid, STONE.shadow, 0.15))
    floor = (mix(STONE.mid, STONE.light, 0.35), mix(STONE.mid, STONE.light, 0.15))
    return sentry_pads(defs, rim, floor, SHADE, ornament)


def candles(defs: UnitDefs) -> str:
    """Two broad beeswax candles in every bay of the court. From above a candle is a ring of wax around a
    glowing pool, and the draft of the court leans every flame toward the south-east."""
    halo = defs.radial("halo", (0, 0), 7.5, ((0, "#ffe9a8"), (0.45, "#ffc14d", 0.7), (1, GOLD.mid, 0)))
    flame = "M-1.1-1.1C.4-1.7 1.9-.6 2.6 2.1 .2 1.9-1.7.6-1.1-1.1Z"
    candle = defs.shape("candle", svg.circle(0, 0, 7.5, halo) + svg.circle(1, 1.4, 3, SHADE, opacity=0.5)
                        + svg.circle(0, 0, 2.8, ICING.light, **ink_line(INK, 0.7))
                        + svg.circle(0, 0, 2.05, "#ffb84a")
                        + svg.path(flame, "#fffbe0", stroke="#e8761f", stroke_width=0.5))
    return placed(candle, [(54 + across * near, 54 + along * far)
                           for across, along in CORNERS for near, far in ((17.4, 26.6), (26.6, 17.4))])


def snow_drifts(defs: UnitDefs) -> str:
    """Snow that the wind has left along the two walls in the light."""
    drift = defs.shape("drift", svg.path("M27 87C28.4 83.6 31 84.8 33.4 83.4S38 81.8 40 84 44.6 84.4 45.6 87Z", None))
    turns = ("", "translate(36)", "rotate(-90 54 54)", "translate(0 -36) rotate(-90 54 54)")
    layers = ((mix(CRUST, ICE, 0.5), "translate(-.3 -.8)"), (ICING.light, ""))
    return "".join(svg.use(drift, shift + turn or None, fill=paint) for paint, shift in layers for turn in turns)


# Church

def church_corners() -> list[Point]:
    """A cross with square bays between its arms, around the origin."""
    quarter = [(ARM, -REACH), (ARM, -BAY), (BAY, -BAY), (BAY, -ARM), (REACH, -ARM)]
    corners: list[Point] = []
    for turn in range(4):
        cosine, sine = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]
        corners += [(across * cosine - along * sine, across * sine + along * cosine) for across, along in quarter]
    return corners


def church_shadow() -> str:
    return svg.group(polygon_shadow(church_corners(), 7, SHADE, 0.7), svg.translate(*BASE_CENTER))


def church(defs: UnitDefs) -> str:
    """Four gabled arms under blue roofs, a small dome on each bay and the great one in the middle."""
    inner, trim = ARM - 1.4, REACH - 1.5
    walls = svg.polygon(church_corners(), ICING.light, **ink_line(INK, 1))
    bays = "".join(svg.rect(across * (BAY + inner) / 2 - 4.6, along * (BAY + inner) / 2 - 4.6, 9.2, 9.2,
                            mix(ROOF_BLUE.mid, ROOF_BLUE.shadow, 0.35 + 0.15 * (across + along)))
                   for across, along in CORNERS)
    rows = defs.shape("rows", svg.path("".join(
        f"M{svg.numbers((-inner, -trim + 3 * row))}h{svg.number(inner)}" for row in (1, 2, 3)), None))
    arms = ""
    for turn in range(4):
        near, far = (slope_tone(ROOF_BLUE, 90 * turn + side, 0.95) for side in (180, 0))
        arms += svg.group(
            svg.path(f"M0-8V{-trim}H{-inner}V-8Z", near) + svg.path(f"M0-8V{-trim}H{inner}V-8Z", far)
            + svg.use(rows, stroke=mix(near, ROOF_BLUE.shadow, 0.55), stroke_width=0.55)
            + svg.use(rows, svg.scale(-1, 1), stroke=mix(far, ROOF_BLUE.shadow, 0.55), stroke_width=0.55)
            + svg.path(f"M{-inner}-8V{-trim}H{inner}V-8", "none", stroke=INK, stroke_width=0.6),
            svg.rotate(90 * turn))
    small = "".join(swirl_dome(defs, (SMALL_DOME_DISTANCE * across, SMALL_DOME_DISTANCE * along),
                               is_red=across == along) for across, along in CORNERS)
    return svg.group(walls + bays + arms + roof_snow(defs) + small + gold_dome(defs, 10.9),
                     svg.translate(*BASE_CENTER))


def roof_snow(defs: UnitDefs) -> str:
    """Snow on the gables and eaves that face north and west, and a thin uneven line along every ridge."""
    edge, side = ARM - 1.4, REACH - 1.5
    drift = defs.shape("eave-snow", svg.path(
        "M-7.7 0H7.7V.9C6.4 1.9 5 .7 3.4 1.2S1.2 2.4-.6 1.8-2.8.7-4.4 1.3-7 2.2-7.7 1.4Z", None))
    ridge = defs.shape("ridge-snow", svg.path(
        "M-.6-22.6.5-22.8.9-19.4.4-16.6 1-13.6.6-9H-.6L-1-12-.4-15-.9-18.4Z", None))
    west_side = svg.rotate(-90)
    gables = [svg.translate(0, -side), west_side + svg.translate(0, -side)]
    eaves = [svg.translate(side - 5, -edge), west_side + svg.translate(5 - side, -edge)]
    places = gables + [eave + svg.scale(0.6) for eave in eaves]
    pieces = "".join(svg.use(drift, place) for place in places) + "".join(
        svg.use(ridge, svg.rotate(90 * turn)) for turn in range(4))
    snow = defs.shape("roof-snow", pieces)
    return (svg.use(snow, "translate(.5 .7)", fill=ROOF_BLUE.shadow, opacity=0.6)
            + svg.use(snow, fill=mix(ICE, "#ffffff", 0.6)))


def lobed_circle(radius: float, lobe_count: int) -> str:
    corners = [polar(radius, 360 * index / lobe_count) for index in range(lobe_count)]
    bulge = svg.number(radius * math.pi / lobe_count * 1.25)
    return f"M{svg.numbers(corners[-1])}" + "".join(
        f"A{bulge} {bulge} 0 0 1 {svg.numbers(corner)}" for corner in corners) + "Z"


def dome_gores(radius: float, count: int, tones: Sequence[str]) -> str:
    """The panels between the ribs, each half turned a little further, from the light to the shade."""
    panels = {tone: "" for tone in tones}
    for index in range(2 * count):
        middle = 180 * (index + 0.5) / count
        shade = (1 + math.cos(math.radians(middle + (16 if index % 2 else -16) - 53))) / 2
        start, end = (polar(radius, 180 * (index + part) / count) for part in (0, 1))
        panels[tones[min(len(tones) - 1, int(shade * len(tones)))]] += svg.polygon_path([(0, 0), start, end])
    return "".join(svg.path(path_data, tone, 1) for tone, path_data in panels.items() if path_data)


def gold_dome(defs: UnitDefs, radius: float) -> str:
    """An onion dome around the origin: sixteen ribs that rise over a wide bulge to a steep tip."""
    count, bright = 16, mix(GOLD.light, "#ffffff", 0.35)
    outline = defs.prefix + "dome"
    clip = defs.clip("dome-area", svg.path(lobed_circle(radius, count), None, id=outline))
    gores = dome_gores(radius + 0.6, count, (
        bright, GOLD.light, mix(GOLD.light, GOLD.mid, 0.35), mix(GOLD.light, GOLD.mid, 0.8), GOLD.mid,
        mix(GOLD.mid, GOLD.shadow, 0.4)))
    tip_gores = dome_gores(3.6, count // 2, (bright, GOLD.light, GOLD.mid, GOLD.shadow))
    bulge = defs.radial("bulge", (0, 0), radius + 1, (
        (0.32, GOLD.shadow, 0.6), (0.5, GOLD.shadow, 0), (0.75, GOLD.shadow, 0), (1, GOLD.shadow, 0.8)))
    ribs = "".join(f"M0 0L{svg.numbers(polar(radius, 360 * index / count))}" for index in range(count))
    shine = "".join(svg.polygon_path([polar(radius * 0.62, degrees), polar(radius * 0.82, degrees)], closed=False)
                    for degrees in (195, 225, 255))
    drum = defs.shape("drum", svg.circle(0, 0, 13.2, None))
    dome = (ground_shadow(drum, 3.5, SHADE, 0.7) + svg.use(drum, fill=ICING.light, **ink_line(INK, 0.8))
            + svg.use(outline, "translate(.7 .9)", fill=SHADE, opacity=0.6)
            + svg.use(outline, fill=GOLD.shadow, **ink_line(INK, 0.9))
            + svg.group(gores + svg.circle(0, 0, radius + 1, bulge)
                        + svg.path(ribs, None, stroke=GOLD.shadow, stroke_width=0.45),
                        None, clip_path=clip)
            + svg.path(shine, None, stroke="#fffbe8", stroke_width=1.1))
    tip = (svg.path("M-1.6 3.2L6 8 3.2-1.4Z", INK, opacity=0.3) + tip_gores
           + svg.circle(0, 0, 3.6, "none", stroke=mix(GOLD.shadow, INK, 0.4), stroke_width=0.5)
           + svg.circle(0, 0, 1.6, GOLD.light, **ink_line(INK, 0.6)) + svg.circle(-0.4, -0.5, 0.7, "#fff"))
    return dome + tip


def swirl_dome(defs: UnitDefs, center: Point, is_red: bool) -> str:
    """A small onion dome whose ribs wind up to the tip, striped like a peppermint."""
    radius, count = 5.6, 6
    blades = ""
    for index in range(count):
        start = 360 * index / count
        rim_start, rim_end = polar(radius, start), polar(radius, start + 30)
        blades += (f"M0 0Q{svg.numbers((*polar(3.2, start - 42), *rim_start))}"
                   f"A{radius} {radius} 0 0 1 {svg.numbers(rim_end)}Q{svg.numbers((*polar(3.2, start - 12), 0, 0))}Z")
    winding = defs.shape("winding", svg.path(blades, None))
    light = defs.radial("swirl-light", (-2, -2.4), 8.8, (
        (0, "#ffffff", 0.7), (0.3, "#ffffff", 0), (0.45, NIGHT, 0), (0.75, NIGHT, 0.4), (1, INK, 0.8)))
    under = defs.shape("under", svg.circle(1.6, 2.1, 6.3, SHADE, opacity=0.65)
                       + svg.circle(0, 0, 6.1, ICING.light, **ink_line(INK, 0.8))
                       + svg.circle(0, 0, radius, ICING.light, stroke=ICING.shadow, stroke_width=0.5))
    over = defs.shape("over", svg.circle(0, 0, radius, light)
                      + svg.path("M-4.2-1C-3.8-2.8-2.8-3.8-1.2-4.2", "none", stroke="#fff", stroke_width=1)
                      + svg.circle(0, 0, 1.3, GOLD.mid, **ink_line(INK, 0.5))
                      + svg.circle(-0.3, -0.4, 0.55, "#fff8dc"))
    stripe = RED.mid if is_red else mix(palette.FIR.mid, palette.MINT_ICE.shadow, 0.6)
    return svg.group(svg.use(under) + svg.use(winding, fill=stripe) + svg.use(over), svg.translate(*center))
