"""The wall: a full tile of stollen that joins its neighbors."""

from __future__ import annotations

from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..frames import tower_record
from ..shading import UnitDefs, ink_line
from . import palette
from .towers_parts import INK, WORLD

ICING, GINGER, CHOCOLATE = palette.ICING, palette.GINGERBREAD, palette.CHOCOLATE
# The north side of the sugar coat. The other three sides are turned copies of it.
COAT_SIDE = ((8, 8), (11.8, 6.3), (16.4, 6), (20, 5.6), (24.6, 6.4))
# The north half of the dough is folded over the south half. Both edges of the bare strip between them, from
# west to east.
FOLD_NORTH = ((0, 12.6), (6, 13.8), (11.4, 13.8), (16.4, 15.2), (21, 18), (26, 20.4), (31, 21), (36, 21.6))
FOLD_SOUTH = ((0, 14.4), (6, 15.8), (11, 17), (15.4, 19.4), (20.4, 22), (26, 23.2), (31, 23), (36, 23.4))
STONE_SIZE = 8.2
STONE_PLACES = ((1.1, 1.1), (26.7, 1.1), (1.1, 26.7), (26.7, 26.7))


def stollen_bastion() -> dict[str, Any]:
    """From above: one solid loaf of stollen that fills the tile. A thick coat of sugar lies over its dark
    crust, folded over along its back as in every stollen, with bare dough and fruit below the edge of the
    fold. Square stones of gingerbread with a line of icing hold the corners. Loaf and stones have to
    survive."""
    defs, color = UnitDefs(WORLD, "sturdyWall"), palette.TOWER_COLORS["sturdyWall"]
    crust = Ramp(mix(GINGER.shadow, CHOCOLATE.mid, 0.65), mix(GINGER.shadow, CHOCOLATE.light, 0.3),
                 mix(color, GINGER.mid, 0.5))
    mount = loaf(defs, crust) + sugar_coat(defs, crust, color) + candied_fruit(defs)
    return tower_record(defs, color, mount + corner_stones(defs), None)


def loaf(defs: UnitDefs, crust: Ramp) -> str:
    """A dark chocolate line around the tile, equally wide on all sides, so two neighbors share one cut. Inside
    it the crust, light toward the north-west and dark toward the south-east."""
    side = defs.linear("crust", (4, 4), (32, 32), ((0, crust.light), (0.45, crust.mid), (1, crust.shadow)))
    return (svg.rect(0, 0, 36, 36, CHOCOLATE.mid) + svg.rect(1.1, 1.1, 33.8, 33.8, crust.shadow, 1)
            + svg.rect(2, 2, 32, 32, side, 2))


def sugar_coat(defs: UnitDefs, crust: Ramp, dough: str) -> str:
    """The thick coat in two halves: dusted over the crust at its edge, bright on top, darker where it falls
    off toward the south-east. The upper half throws a shadow on the strip of dough below it."""
    side, outline = COAT_SIDE, []
    for _turn in range(4):
        outline += side
        side = [(36 - top, left) for left, top in side]
    coat_path = svg.smooth_path(outline)
    coat = defs.shape("coat", svg.path(coat_path, None, digits=1))
    inside = defs.clip("coat-edge", svg.path(coat_path, None, digits=1))
    sugar = defs.linear("sugar", (9, 9), (28, 28), ((0, "#fff"), (0.5, ICING.light), (1, ICING.mid)))
    dusting = "".join(svg.use(coat, stroke=ICING.mid, stroke_width=width, opacity=opacity)
                      for width, opacity in ((4, 0.25), (2, 0.45)))
    south, north = (svg.smooth_path(edge, closed=False) + "V0H0Z" for edge in (FOLD_SOUTH, FOLD_NORTH))
    fold = defs.shape("fold", svg.path(north, None, digits=1))
    layers = (svg.use(coat, fill=ICING.shadow) + svg.use(coat, svg.translate(-0.7, -0.9), fill=ICING.mid)
              + svg.use(coat, svg.translate(-1.5, -2), fill=sugar)
              + svg.path(south, dough, digits=1, stroke="#fff", stroke_width=1.6,
                         paint_order="stroke")
              + svg.use(fold, svg.translate(0.5, 1.7), fill=crust.shadow, opacity=0.75)
              + svg.use(fold, fill=ICING.shadow) + svg.use(fold, svg.translate(-0.2, -1), fill=sugar))
    return dusting + svg.group(layers, clip_path=inside)


def candied_fruit(defs: UnitDefs) -> str:
    """Cherries, green peel and raisins, half of them in the dough below the fold."""
    red, green = palette.PEPPERMINT, palette.FIR
    cherry = defs.shape("cherry", svg.circle(0.3, 0.5, 2.3, INK, opacity=0.25)
                        + svg.circle(0, 0, 1.9, red.shadow) + svg.circle(-0.2, -0.25, 1.45, red.mid)
                        + svg.circle(-0.6, -0.7, 0.45, "#fff"))
    peel = defs.shape("peel", svg.rect(-1.1, -0.9, 2.9, 2.9, INK, 0.6, opacity=0.25)
                      + svg.rect(-1.4, -1.4, 2.7, 2.7, green.shadow, 0.5)
                      + svg.rect(-1.4, -1.4, 2.1, 2.1, green.mid, 0.4))
    places = ((cherry, 17.4, 18.6, 0), (cherry, 23, 11.8, 0), (peel, 19, 10.4, 24), (peel, 13, 24.6, -18))
    raisins = svg.path("M11 16l1.1.3M22.6 21.6l1.1.4M16.4 26.4l1 .2", None, stroke=CHOCOLATE.mid,
                       stroke_width=1.7)
    return raisins + "".join(svg.use(piece, svg.translate(left, top) + svg.rotate(turn))
                             for piece, left, top, turn in places)


def corner_stones(defs: UnitDefs) -> str:
    """A square block of gingerbread at each corner, with a line of icing around its top."""
    top = defs.linear("stone", (0, 0), (STONE_SIZE, STONE_SIZE), (
        (0, mix(GINGER.mid, GINGER.light, 0.5)), (0.5, GINGER.mid), (1, GINGER.shadow)))
    inset, inner = 1.3, STONE_SIZE - 2.6
    stone = defs.shape("corner-stone", (
        svg.rect(0.8, 1, STONE_SIZE, STONE_SIZE, INK, 1, opacity=0.4)
        + svg.rect(0, 0, STONE_SIZE, STONE_SIZE, top, 0.8, **ink_line(mix(CHOCOLATE.mid, INK, 0.5), 0.7))
        + svg.rect(inset, inset, inner, inner, "none", 0.8, stroke=GINGER.shadow, stroke_width=1.3)
        + svg.rect(inset, inset, inner, inner, "none", 0.8, stroke=ICING.mid, stroke_width=0.8)))
    return "".join(svg.use(stone, svg.translate(*place)) for place in STONE_PLACES)
