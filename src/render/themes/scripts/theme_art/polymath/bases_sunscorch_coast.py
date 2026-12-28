"""Sunscorch Coast: a round sandstone fort whose keep is a sundial."""

from __future__ import annotations

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..outline import polar
from ..shading import SHADOW_DIRECTION, UnitDefs, ink_line
from . import palette
from .bases_shared import (CORNER_PLACES, FORT_HEIGHT, LAMP_AMBER, MIDDLE, PAD_RADIUS,
                           centered_base, dashed_ring, gem_setting, keep_shadow, light_axis,
                           raised_part, sentry_pads)
from .sites_shared import INK, circle_path, curved_bevel, spoke

BRASS, IVORY = palette.BRASS, palette.IVORY
SANDSTONE = Ramp("#a27c49", "#dcc08a", "#f6e6c0")
CLAY = Ramp("#7f4335", "#b8694f", "#d99176")
LAGOON = Ramp("#0f4a5c", "#1f8a99", "#7fdcdc")
PALM_GREEN = Ramp("#2c6a4a", "#4f9a52", "#a9d06f")
# Shadows on the pale dial lean toward violet, like the shadows on the roofs of the sites.
DIAL_SHADE = "#4a3646"

WALL_RADIUS = 48.2
YARD_RADIUS = 38.6
WATER_RADIUS = 28.6
DIAL_RADIUS = 24.2
FACE_RADIUS = 21.4
SCALE_RADIUS = 19.2
GNOMON_HEADING, GNOMON_HEIGHT = -45, 19
# The ridge of the gnomon runs from its toe up to its peak, and the shadow of the peak falls to the tip.
GNOMON_TOE, GNOMON_PEAK = polar(SCALE_RADIUS, GNOMON_HEADING), polar(7.9, GNOMON_HEADING)
SHADOW_TIP = (GNOMON_PEAK[0] + SHADOW_DIRECTION[0] * GNOMON_HEIGHT,
              GNOMON_PEAK[1] + SHADOW_DIRECTION[1] * GNOMON_HEIGHT)


def round_fort(defs: UnitDefs) -> str:
    """The round fort from above: a parapet with merlons, the walk behind it, a yard of red
    clay and a ring of sea water around the dial."""
    footing = circle_path(MIDDLE, WALL_RADIUS) + "".join(
        circle_path(place, PAD_RADIUS + 0.9) for place in CORNER_PLACES)
    stone = defs.linear("stone", *light_axis(34), (
        (0, SANDSTONE.light), (1, mix(SANDSTONE.mid, SANDSTONE.shadow, 0.25))))
    clay = defs.linear("clay", *light_axis(27), (
        (0, lighten(CLAY.mid, 0.12)), (1, darken(CLAY.mid, 0.08))))
    water = defs.radial("water", MIDDLE, WATER_RADIUS, (
        (0.82, LAGOON.shadow), (0.92, LAGOON.mid), (1, LAGOON.light)))
    coping = curved_bevel(defs, "coping", Ramp(
        SANDSTONE.shadow, SANDSTONE.mid, lighten(SANDSTONE.light, 0.5)), MIDDLE, 29)
    return (raised_part(defs, "footing", footing, stone, FORT_HEIGHT)
            + svg.circle(0, 0, 46.6, "none", stroke=mix(SANDSTONE.shadow, INK, 0.25), stroke_width=3.2)
            + dashed_ring(46.6, 2.5, 50, 4.1, stone)
            + svg.circle(0, 0, 44.4, "none", stroke=INK, stroke_width=1.2, opacity=0.3)
            + dashed_ring(41.6, 5.8, 40, 0.45, SANDSTONE.shadow, opacity=0.8)
            + svg.circle(0, 0, YARD_RADIUS, clay, stroke=INK, stroke_width=0.7)
            + svg.circle(0, 0, YARD_RADIUS - 1.2, "none", stroke=INK, stroke_width=1.8, opacity=0.25)
            + svg.circle(0, 0, WATER_RADIUS, water, stroke=INK, stroke_width=0.6)
            + svg.circle(0, 0, WATER_RADIUS + 0.8, "none", stroke=coping, stroke_width=1.3))


def palm(defs: UnitDefs) -> str:
    """The id of a palm from above: nine bent fronds with cut edges, the upper ones in the light."""
    frond = defs.shape("frond", svg.path(
        "M0-.4Q3.6-2.6 7.4 1.2L5.7.9L5.3 1.6L4.2.8L3.6 1.3L2.4.6Q1 .8 0 .4z", None))
    rib = defs.shape("rib", svg.path("M.8-.1Q3.6-1.1 6 .4", None))
    # Heading, size, and the side toward which the frond bends.
    lower = ((20, 0.98, 1), (104, 0.9, -1), (148, 1, 1), (228, 0.95, 1), (310, 0.92, -1))
    upper = ((62, 0.86, 1), (184, 0.9, -1), (268, 0.84, 1), (344, 0.88, -1))
    shadow = fronds = ""
    for whorl, paint, light in ((lower, mix(PALM_GREEN.shadow, PALM_GREEN.mid, 0.3), PALM_GREEN.mid),
                                (upper, PALM_GREEN.mid, PALM_GREEN.light)):
        for degrees, size, side in whorl:
            place = f"{svg.rotate(degrees)} {svg.scale(size, size * side)}"
            shadow += svg.use(frond, place)
            fronds += (svg.use(frond, place, fill=paint, **ink_line(INK, 0.4))
                       + svg.use(rib, place, fill="none", stroke=light, stroke_width=0.45))
    return defs.shape("palm", (
        svg.group(shadow, svg.translate(1.5, 2), opacity=0.35) + fronds
        + svg.circle(0, 0, 0.9, SANDSTONE.shadow, stroke=INK, stroke_width=0.4)))


def fire_bowl(defs: UnitDefs) -> str:
    """The id of a brass bowl with the evening fire, and its light on the paving."""
    glow = defs.radial("fire", MIDDLE, 5.4, (
        (0.2, "#fff0c2"), (0.34, LAMP_AMBER.mid), (0.38, LAMP_AMBER.mid, 0.5), (1, LAMP_AMBER.mid, 0)))
    return defs.shape("fire-bowl", (svg.circle(0, 0, 2.7, BRASS.mid, stroke=INK, stroke_width=0.7)
                                    + svg.circle(0, 0, 5.4, glow)))


def gnomon(defs: UnitDefs) -> str:
    """A brass fin on the dial. It rises from its toe at the hour scale to its full height at the gem, and
    falls off to both sides of its ridge: one face in the light, the other dark."""
    left, right = (polar(5.4, GNOMON_HEADING + side * 90, polar(5, GNOMON_HEADING)) for side in (-1, 1))
    shade = defs.linear("shade", GNOMON_PEAK, SHADOW_TIP, (
        (0, DIAL_SHADE, 0.72), (1, DIAL_SHADE, 0.5)))
    light_face = defs.linear("fin", GNOMON_TOE, GNOMON_PEAK, (
        (0, mix(BRASS.mid, BRASS.light, 0.6)), (1, lighten(BRASS.light, 0.15))))
    return (svg.polygon([GNOMON_TOE, MIDDLE, SHADOW_TIP], shade)
            + svg.polygon([GNOMON_TOE, left, right], None, **ink_line(INK, 0.8))
            + svg.polygon([GNOMON_TOE, left, MIDDLE], light_face)
            + svg.polygon([GNOMON_TOE, right, MIDDLE], mix(BRASS.shadow, BRASS.mid, 0.15))
            + svg.line(*GNOMON_TOE, *GNOMON_PEAK, "#fff8e0", 0.6))


def hour_scale() -> str:
    """Path data for the scale: a band with a long mark across it for every hour and a short one for every
    half. The tip of the shadow touches an hour. The toe of the gnomon covers one short mark."""
    marks = "".join(
        spoke(MIDDLE, GNOMON_HEADING + 15 * index, 16.2 if index % 2 else 17.8, SCALE_RADIUS)
        for index in range(1, 24))
    return circle_path(MIDDLE, SCALE_RADIUS) + circle_path(MIDDLE, 16.2) + marks


def sundial(defs: UnitDefs) -> str:
    """The roof of the keep: an ivory dial in an amber rim, with an engraved hour scale and the gnomon."""
    paper = defs.linear("face", *light_axis(15), (
        (0, "#fffaf0"), (0.5, IVORY.light), (1, IVORY.mid)))
    amber = curved_bevel(defs, "amber", Ramp(
        mix(LAMP_AMBER.shadow, LAMP_AMBER.mid, 0.35), LAMP_AMBER.mid, LAMP_AMBER.light), MIDDLE,
        DIAL_RADIUS)
    scale = defs.shape("scale", svg.path(hour_scale(), "none", stroke_width=0.8))
    return (svg.circle(0, 0, DIAL_RADIUS, BRASS.mid, **ink_line(INK, 1.1))
            + svg.circle(0, 0, 22.8, "none", stroke=amber, stroke_width=2.3)
            + svg.circle(0, 0, FACE_RADIUS, paper, stroke=INK, stroke_width=0.7)
            + svg.use(scale, svg.translate(0.4, 0.5), stroke="#fff", opacity=0.8)
            + svg.use(scale, None, stroke=mix(BRASS.shadow, IVORY.shadow, 0.25))
            + svg.circle(1.4, 1.9, 7.8, DIAL_SHADE, opacity=0.45)
            + gnomon(defs))


def sundial_fort() -> str:
    """From above: a round sandstone fort with four corner bastions. Its keep is a sundial in a ring of
    sea water, with the gem in the middle. The pale dial with the brass fin and its long triangular
    shadow has to survive."""
    defs = UnitDefs("polymath", "base1")
    tree, bowl = palm(defs), fire_bowl(defs)
    yard = (svg.use(tree, svg.translate(*polar(31.6, -45)))
            + svg.use(tree, svg.translate(*polar(31.6, 135)) + svg.rotate(70))
            + svg.use(bowl, svg.translate(*polar(33.4, 45)))
            + svg.use(bowl, svg.translate(*polar(33.4, 225))))
    return centered_base(round_fort(defs) + keep_shadow(defs, circle_path(MIDDLE, DIAL_RADIUS)) + yard
                         + sentry_pads(defs, SANDSTONE, 12) + sundial(defs) + gem_setting(defs, 5.2, 1),
                         defs)
