"""Materials and motions that all enemies of Polymath share: solids with ink and light edges, facets
whose shadows keep their hue, chalk and glass."""

from __future__ import annotations

from collections.abc import Sequence

from .. import svg
from ..color import lighten, mix, relative_luminance
from ..frames import ATTACK_REACH, Pose
from ..outline import inset_outline
from ..shading import UnitDefs, ink_line
from ..svg import Point
from . import palette
from .palette import FacetColors

INK = palette.INK


class TintedFacets(FacetColors):
    """FacetColors whose dark facets lean toward a second hue. They stay exactly as bright as the
    facet rule wants them, but do not turn gray. `seam` is for the lines where facets meet in a
    fold, `glint` for the lines along raised edges."""

    def __init__(self, color: str, shadow_hue: str) -> None:
        super().__init__(color)
        self.outer = tinted_shade(color, shadow_hue, relative_luminance(self.outer))
        self.rear = tinted_shade(color, shadow_hue, relative_luminance(self.rear))
        self.seam = mix(shadow_hue, INK, 0.25)
        self.glint = lighten(color, 0.68)


def tinted_shade(color: str, shadow_hue: str, luminance: float) -> str:
    """The mix of both colors that has this luminance."""
    low, high = 0.0, 1.0
    for _ in range(12):
        middle = (low + high) / 2
        if relative_luminance(mix(color, shadow_hue, middle)) > luminance:
            low = middle
        else:
            high = middle
    return mix(color, shadow_hue, high)


def closed_solid(points: Sequence[Point], paint: str, ink_width: float = 1.0) -> str:
    """The lowest layer of a part: its fill with the ink line outside."""
    return svg.polygon(points, paint, **ink_line(INK, ink_width))


def edge_line(points: Sequence[Point], shades: FacetColors, width: float = 0.5) -> str:
    """The light line directly inside the ink, which shows the outline on a dark lane. Draw it
    after the facets."""
    return svg.polygon(inset_outline(points, width / 2), "none", stroke=shades.edge,
                       stroke_width=width)


def contact_shadow(points: Sequence[Point], growth: float, opacity: float = 0.35,
                   paint: str = INK) -> str:
    """Darkens what lies directly beneath a raised part, equally on all sides. It must not reach
    past the body, because the renderer casts the shadow on the ground."""
    return svg.polygon(points, paint, stroke=paint, stroke_width=growth * 2, opacity=opacity)


def faceted_solid(outline: Sequence[Point], facets: str, shades: FacetColors,
                  ink_width: float = 1.0) -> str:
    """A part with its ink line outside, its light line inside, and the markup of its facets."""
    return closed_solid(outline, shades.edge, ink_width) + facets + edge_line(outline, shades)


def slope_paint(defs: UnitDefs, name: str, high: Point, low: Point, high_paint: str,
                low_paint: str) -> str:
    """A facet that falls from `high` to `low`. It stays nearly flat and only turns darker close to
    its lower edge, as a cut face does."""
    return defs.linear(name, high, low, ((0, high_paint), (0.62, mix(high_paint, low_paint, 0.4)),
                                         (1, low_paint)))


def edged_facets(outline: Sequence[Point], apex: Point, paints: Sequence[str], shades: FacetColors,
                 ink_width: float = 0.95, edge_width: float = 0.45) -> str:
    """A pyramid from above: one paint for the facet behind each edge of the outline, in the order
    of its points. The light line runs into sharp corners, which a stroke cannot do."""
    inner = inset_outline(outline, edge_width)
    return closed_solid(outline, shades.edge, ink_width) + "".join(
        svg.polygon([inner[index], inner[(index + 1) % len(inner)], apex], paint)
        for index, paint in enumerate(paints))


def beveled_solid(outline: Sequence[Point], table: Sequence[Point], bevel_paints: Sequence[str],
                  table_paint: str, shades: FacetColors, ink_width: float = 0.95,
                  edge_width: float = 0.45, ridge: str = "none") -> str:
    """A cut solid from above: a flat table, and a sloping facet between each edge of the outline
    and the same edge of the table. Outline, table and paints run in the same order. `ridge` is the
    paint of the line around the table."""
    inner = inset_outline(outline, edge_width)
    count = len(inner)
    bevels = "".join(
        svg.polygon([inner[index], inner[(index + 1) % count], table[(index + 1) % count],
                     table[index]], paint)
        for index, paint in enumerate(bevel_paints))
    return (closed_solid(outline, shades.edge, ink_width) + bevels
            + svg.polygon(table, table_paint, stroke=ridge, stroke_width=0.35))


def lines(*strokes: Sequence[Point]) -> str:
    """Several open lines as the data of one path."""
    return "".join(svg.polygon_path(points, closed=False) for points in strokes)


def mirrored_lines(*strokes: Sequence[Point]) -> str:
    """`lines` for both sides of the X axis."""
    return lines(*strokes, *([(point_x, -point_y) for point_x, point_y in points]
                             for points in strokes))


def chalk_tip(tip_x: float, base_x: float, half_width: float, ink_width: float = 0.95) -> str:
    """The front mark of an enemy: a chalk point whose sides are a little lower than its ridge.
    Draw it before the body, so that the ink of the body closes it off."""
    chalk, ridge = palette.CHALK, half_width * 0.3
    side = mix(chalk, palette.IVORY.mid, 0.45)
    return (closed_solid([(tip_x, 0), (base_x, -half_width), (base_x, half_width)], side, ink_width)
            + svg.polygon([(tip_x, 0), (base_x, -ridge), (base_x, ridge)], chalk))


def attack_travel(pose: Pose, ahead: float, back: float) -> float:
    """How far a striking part is from its place at rest: `back` units behind it at the windup,
    `ahead` units before it at the strike."""
    reach = pose.reach
    return ahead * reach if reach > 0 else back * reach / -ATTACK_REACH[0]


def glass_plate(outline: Sequence[Point], shades: FacetColors, rim_paint: str, panes: str,
                ink_width: float = 0.9) -> str:
    """Thick glass from above: ink outside, a bright cut edge, a rim, and the markup of its clear
    middle, which starts 0.95 inside the outline."""
    return (closed_solid(outline, shades.edge, ink_width)
            + svg.polygon(inset_outline(outline, 0.4), rim_paint) + panes)
