"""What the towers of Polymath have in common: slate pads with a pale rim, and a few materials."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from .. import svg
from ..color import Ramp, lighten, mix
from ..outline import inset_outline, polar, signed_area
from ..shading import UnitDefs, ink_line, lit_edges
from ..svg import Point
from . import palette

INK = palette.INK
STEEL = palette.STEEL
SLATE = palette.SLATE
IVORY = palette.IVORY
COPPER = palette.COPPER
PAD_CENTER: Point = (18, 18)
PAD_RIM_WIDTH = 1.7
# Contact shadows and grooves on slate.
DEEP_SLATE = mix(SLATE.shadow, INK, 0.75)


def accent_ramp(color: str) -> Ramp:
    """The declared color of a tower as enamel. The shadow turns toward red-brown, not black."""
    return Ramp(mix(color, "#7a2410", 0.55), color, lighten(color, 0.38))


def slate_paint(defs: UnitDefs) -> str:
    return defs.linear("pad-plate", (4, 4), (32, 32), (
        (0, lighten(SLATE.light, 0.16)), (0.5, SLATE.light), (1, mix(SLATE.mid, SLATE.light, 0.55))))


def slate_pad(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """The pad under every turret: a pale rim that stands above a sunken slate plate, lit from the
    north-west. `corners` is the border between ink and rim."""
    rim_stone = palette.LIMESTONE
    plate_corners = inset_outline(corners, PAD_RIM_WIDTH)
    rim = (svg.polygon(corners, palette.SLATE_RIM, **ink_line(INK, 0.9))
           + lit_edges(corners, rim_stone.light, rim_stone.shadow, 0.65))
    surface = svg.polygon(plate_corners, slate_paint(defs), stroke=INK, stroke_width=0.5)
    # The rim shades the plate along its north-west edges, so this bevel is the reverse of a raised
    # one.
    return rim + surface + lit_edges(plate_corners, SLATE.shadow, lighten(SLATE.light, 0.12), 0.7)


def rounded_slate_pad(defs: UnitDefs, half_size: float, radius: float) -> str:
    """The same pad with round corners, or as a disc when `radius` is `half_size`. The light runs
    around the curves, so both bevels are gradients instead of single edges."""
    rim_stone = palette.LIMESTONE
    middle = PAD_CENTER[0]
    # A corner that is round reaches less far toward the light than a sharp one.
    reach = half_size - radius * 0.3
    start, end = (middle - reach, middle - reach), (middle + reach, middle + reach)
    raised = defs.linear("rim-bevel", start, end, ((0.42, rim_stone.light), (0.58, rim_stone.shadow)))
    sunken = defs.linear("plate-bevel", start, end, (
        (0.4, SLATE.shadow), (0.6, lighten(SLATE.light, 0.12))))

    def square(inset: float, fill: str, **paint: object) -> str:
        return svg.rect(middle - half_size + inset, middle - half_size + inset,
                        2 * (half_size - inset), 2 * (half_size - inset), fill, radius - inset, **paint)

    return (square(0, palette.SLATE_RIM, **ink_line(INK, 0.9))
            + square(0.33, "none", stroke=raised, stroke_width=0.66)
            + square(PAD_RIM_WIDTH, slate_paint(defs), stroke=INK, stroke_width=0.5)
            + square(PAD_RIM_WIDTH + 0.55, "none", stroke=sunken, stroke_width=0.6))


def turned_edges(points: Sequence[Point], light: str, neutral: str, shadow: str, width: float) -> str:
    """The bevel of a raised plate with edges at 45 degrees. Edges that run along the light, facing
    north-east or south-west, take the neutral tone."""
    inner = inset_outline(points, width)
    turn = 1 if signed_area(points) > 0 else -1
    bands = {light: "", neutral: "", shadow: ""}
    for index, start in enumerate(points):
        following = (index + 1) % len(points)
        end = points[following]
        toward_shadow = ((end[1] - start[1]) + (start[0] - end[0])) * turn
        length = abs(end[0] - start[0]) + abs(end[1] - start[1])
        tone = neutral if abs(toward_shadow) < 0.3 * length else shadow if toward_shadow > 0 else light
        bands[tone] += svg.polygon_path([start, end, inner[following], inner[index]])
    return "".join(svg.path(path_data, tone) for tone, path_data in bands.items() if path_data)


def contact_shadow(path_data: str, spread: float = 1.1, opacity: float = 0.4) -> str:
    """The dark copy under a part that lies on another part of the same turret. It is centered,
    because a turret turns."""
    return svg.path(path_data, DEEP_SLATE, stroke=DEEP_SLATE, stroke_width=2 * spread, opacity=opacity)


def boxes_path(boxes: Iterable[tuple[float, float, float, float]]) -> str:
    """Rectangles (x, y, width, height) as one path, which is shorter than one element each."""
    return "".join(f"M{svg.numbers((left, top))}h{svg.number(width)}v{svg.number(height)}"
                   f"h{svg.number(-width)}z" for left, top, width, height in boxes)


def arc_path(radius: float, start_degrees: float, end_degrees: float, center: Point = (0, 0)) -> str:
    """Part of a circle, clockwise on screen from the first angle to the second."""
    large = 1 if end_degrees - start_degrees > 180 else 0
    return (f"M{svg.numbers(polar(radius, start_degrees, center))}A{svg.numbers((radius, radius))} 0 "
            f"{large} 1 {svg.numbers(polar(radius, end_degrees, center))}")


def radial_ticks(center: Point, outer_radius: float, count: int, short: float, long: float,
                 long_every: int, start_degrees: float = 0, sweep_degrees: float = 360) -> str:
    """Path data for the divisions of a dial, inward from `outer_radius`."""
    ticks = ""
    for index in range(count):
        degrees = start_degrees + sweep_degrees * index / count
        length = short if index % long_every else long
        ticks += svg.polygon_path([polar(outer_radius - length, degrees, center),
                                   polar(outer_radius, degrees, center)], closed=False)
    return ticks


def ridge_paint(defs: UnitDefs, name: str, start: Point, end: Point,
                stops: Sequence[tuple[float, str]]) -> str:
    """A gradient from the ridge of a part at `start` to its edge at `end`, and the same on the
    other side of the ridge."""
    return defs.linear(name, start, end, stops, spread="reflect")


def metal_stops(ramp: Ramp) -> Sequence[tuple[float, str]]:
    """Polished metal from the ridge outward: a narrow bright line, then a dark band."""
    return ((0, ramp.light), (0.1, ramp.light), (0.24, mix(ramp.mid, ramp.shadow, 0.35)),
            (0.55, ramp.mid), (1, ramp.shadow))


def metal_bar(defs: UnitDefs, name: str, ramp: Ramp, half_width: float) -> str:
    """A polished bar along X."""
    return ridge_paint(defs, name, (0, 0), (0, half_width), metal_stops(ramp))


def metal_axle(defs: UnitDefs, name: str, ramp: Ramp, center_x: float, half_length: float) -> str:
    """A polished bar across X."""
    return ridge_paint(defs, name, (center_x, 0), (center_x + half_length, 0), metal_stops(ramp))


def hexagon_bolts(centers: Sequence[Point], radius: float) -> str:
    """Bolt heads on a mount: a steel cap with a lit north-west half."""
    feet = "".join(svg.circle(*center, radius, None) for center in centers)
    glints = "".join(arc_path(radius * 0.55, 170, 280, center) for center in centers)
    return (svg.group(feet, None, fill=STEEL.mid, stroke=INK, stroke_width=0.6)
            + svg.path(glints, "none", stroke=lighten(STEEL.light, 0.4), stroke_width=0.45))
