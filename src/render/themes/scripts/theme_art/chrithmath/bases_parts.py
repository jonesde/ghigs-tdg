"""What the three bases of this world share: the places of the sentry pads, soft shadows on the ground, light from
windows, slopes of tiles and piped icing. Nothing here rotates, so all light comes from the north-west."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from random import Random

from .. import svg
from ..color import Ramp, mix
from ..outline import polar, signed_area
from ..shading import SHADOW_DIRECTION, UnitDefs, ink_line
from ..svg import Point
from . import palette

WORLD = "chrithmath"
INK = palette.INK
BASE_CENTER = (54.0, 54.0)
PAD_CENTERS = tuple((center_x, center_y) for center_y in (18, 54, 90) for center_x in (18, 54, 90)
                    if (center_x, center_y) != BASE_CENTER)


def placed(shape: str, places: Sequence[Point], **paint: object) -> str:
    return "".join(svg.use(shape, svg.translate(*place), **paint) for place in places)


def dots(places: Iterable[Point], digits: int = 2) -> str:
    """Path data for round marks: lines without length, which a round pen draws as dots."""
    return "".join(f"M{svg.numbers(place, digits)}h0" for place in places)


def ground_shadow(shape: str, height: float, color: str, opacity: float) -> str:
    """The area that a part of this height covers on its way to the south-east, in one even tone. The copies
    lie close enough for a scalloped or small outline. One with long straight edges needs `polygon_shadow`."""
    copy_count = max(1, math.ceil(height / 2.2))
    copies = "".join(svg.use(shape, svg.translate(SHADOW_DIRECTION[0] * reach, SHADOW_DIRECTION[1] * reach))
                     for reach in (height * index / copy_count for index in range(1, copy_count + 1)))
    return svg.group(copies, None, fill=color, opacity=opacity)


def polygon_shadow(corners: Sequence[Point], height: float, color: str, opacity: float) -> str:
    """`ground_shadow` without stairs: every edge of the outline sweeps its own area. `corners` run clockwise."""
    moved = [(point_x + SHADOW_DIRECTION[0] * height, point_y + SHADOW_DIRECTION[1] * height)
             for point_x, point_y in corners]
    path_data = svg.polygon_path(moved)
    for index, start in enumerate(corners):
        following = (index + 1) % len(corners)
        area = [start, corners[following], moved[following], moved[index]]
        path_data += svg.polygon_path(area if signed_area(area) > 0 else area[::-1])
    return svg.path(path_data, color, 1, opacity=opacity)


def inner_shadow(corners: Sequence[Point], depth: float, clip: str, opacity: float = 0.4) -> str:
    """The shadow that a raised border throws into the area inside `corners`, along its north and west sides."""
    shifted = [(point_x + SHADOW_DIRECTION[0] * depth, point_y + SHADOW_DIRECTION[1] * depth)
               for point_x, point_y in corners]
    return svg.path(svg.polygon_path(corners) + svg.polygon_path(shifted), INK, 1, fill_rule="evenodd",
                    clip_path=clip, opacity=opacity)


def window_light(defs: UnitDefs) -> str:
    """The id of the light that a window with two panes throws on the ground. It falls toward +Y and widens."""
    glow = defs.linear("window", (0, 0), (0, 7), ((0, "#ffc23c"), (0.6, "#ffd768", 0.85), (1, "#ffe9a0", 0)))
    return defs.shape("window-light", svg.path("M-2.6 0H-.3L-.5 7H-4.4ZM.3 0H2.6L4.4 7H.5Z", glow))


def sentry_pads(defs: UnitDefs, rim: Ramp, floor: tuple[str, str], shade: str, ornament: str) -> str:
    """The eight pads. All bases share the ink, the broad rim and the plain floor, and each has its own
    quiet `ornament`, so that a pad without a sentry looks finished."""
    rim_paint = defs.linear("pad-rim", (-7, -7), (7, 7), ((0, rim.light), (0.5, rim.mid), (1, rim.shadow)))
    floor_paint = defs.linear("pad-floor", (-6, -6), (6, 6), ((0, floor[0]), (1, floor[1])))
    pad = defs.shape("pad", svg.circle(1.7, 2.3, 10.4, shade, opacity=0.45)
                     + svg.circle(0, 0, 9.9, rim_paint, **ink_line(INK, 0.8))
                     + svg.circle(0, 0, 8.5, floor_paint, stroke=mix(rim.shadow, INK, 0.25), stroke_width=0.5)
                     + ornament)
    return placed(pad, PAD_CENTERS)


def dripping_outline(corners: Sequence[Point], spacing: float, depths: tuple[float, float],
                     random_source: Random) -> str:
    """An outline whose edges bulge outward in uneven drops, like icing that runs over an edge. `corners`
    run clockwise."""
    path_data = f"M{svg.numbers(corners[0])}"
    for index, start in enumerate(corners):
        end = corners[(index + 1) % len(corners)]
        length = math.dist(start, end)
        out_x, out_y = (end[1] - start[1]) / length, (start[0] - end[0]) / length
        drop_count = max(1, round(length / spacing))
        cuts = [(drop + random_source.uniform(-0.22, 0.22) * (0 < drop < drop_count)) / drop_count
                for drop in range(drop_count + 1)]
        for before, after in zip(cuts, cuts[1:]):
            depth = random_source.uniform(*depths) * 1.33
            points = [(start[0] + (end[0] - start[0]) * share + out_x * reach,
                       start[1] + (end[1] - start[1]) * share + out_y * reach)
                      for share, reach in ((before, depth), (after, depth), (after, 0))]
            path_data += "C" + svg.numbers(value for point in points for value in point)
    return path_data + "Z"


def ring_segment(center: Point, inner: float, outer: float, start: float, end: float, twist: float = 0) -> str:
    """A piece of a flat ring. `twist` turns its outer edge, as on a stick of candy that was twisted."""
    points = [polar(radius, degrees, center) for radius, degrees in (
        (inner, start), (outer, start + twist), (outer, end + twist), (inner, end))]
    sizes = [f"{svg.number(radius)} {svg.number(radius)}" for radius in (outer, inner)]
    return (f"M{svg.numbers((*points[0], *points[1]))}A{sizes[0]} 0 0 1 {svg.numbers(points[2])}"
            f"L{svg.numbers(points[3])}A{sizes[1]} 0 0 0 {svg.numbers(points[0])}Z")
