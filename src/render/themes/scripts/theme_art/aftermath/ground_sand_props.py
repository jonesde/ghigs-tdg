"""What people and cattle left on the dried sea coast of Sand and Regret. Most props come in several
drawings that differ in shape and heading, so that a board does not show the same one again and again."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import prop_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs, painted_shadow
from ..svg import Point
from . import palette
from .ground_marks import (CENTER, INK, PROP_LINE_WIDTH, WORLD, Outline, outline_path, outline_paths,
                           placed, prop_line, shifted)

ASPHALT_LIGHT = "#8f8674"


def both_sides(half: Outline) -> list[Point]:
    """Closes one half of an outline, from top to bottom at x >= 0, with its mirror image."""
    return [*half, *((-point_x, point_y) for point_x, point_y in reversed(half) if point_x != 0)]


def sand_bank(defs: UnitDefs, fill: str, crest: Outline, foot: Outline, middle: Point, reach: float) -> str:
    """Sand that the wind heaped over one part of a prop. It meets the prop along the crest, and runs out in
    the ground on all other sides, `reach` away from its middle."""
    last = len(crest) - 1
    sand = defs.radial("bank", middle, reach, ((0.62, fill), (1, fill, 0)))

    def edge(width: float) -> str:
        widths = [0.1 + width * math.sin(math.pi * index / last) ** 0.6 for index in range(last + 1)]
        return svg.smooth_path(tapered_stroke(crest, widths))

    return (svg.path(edge(2), mix(fill, INK, 0.7), opacity=0.4)
            + svg.path(svg.smooth_path([*crest, *foot]), sand)
            + svg.path(edge(0.7), mix(fill, "#fff6e0", 0.55)))


def lit_across(turn: float, reach: float, center: Point) -> tuple[Point, Point]:
    """The two sides of a long prop, the one toward the light first."""
    sides = [polar(offset, turn + 90, center) for offset in (-reach, reach)]
    return tuple(sorted(sides, key=sum))


def cattle_skull(fill: str, unit: str, center: Point = (17.5, 18), turn: float = -17, size: float = 1,
                 broken_horn: bool = False, is_buried: bool = False) -> str:
    """A bleached cattle skull that lies where the animal gave up. One lost a horn, and one is half buried
    in sand."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    bone = Ramp(mix(palette.BONE.shadow, fill, 0.15), mix(palette.BONE.light, fill, 0.25), "#f6efdd")
    # Of a buried skull, only what the bank leaves free is drawn.
    half = [(0, -5.3), (2.4, -5.9), (4.2, -4.8), (5, -1.8), (4, 0.4), (2.7, 3.6), (2.5, 6.4), (2.7, 8),
            (1.4, 9.4)][:7 if is_buried else 9]
    head = placed(both_sides(half), center, turn, size)
    whole = tapered_stroke([(3, -4.5), (5.8, -4.1), (8.3, -4.5), (10, -5.9), (10.5, -7.7)],
                           [2.8, 2.6, 2.1, 1.3, 0.3])
    stub = [(3, -5.9), (6.2, -5.5), (6.9, -4.6), (6.2, -4), (6.6, -3), (3, -3.1)]
    horns = [placed([(-point_x, point_y) for point_x, point_y in whole], center, turn, size),
             placed(stub if broken_horn else whole, center, turn, size)]
    if broken_horn:
        tip = tapered_stroke([(-3, 0.3), (0, -0.4), (3, 0.7)], [2, 1.4, 0.2])
        horns.append(placed(tip, placed([(8.6, 4.2)], center, turn, size)[0], turn + 27, size))
    holes = [placed([(side * point_x, point_y) for point_x, point_y in hole], center, turn, size)
             for side in (1, -1) for hole in (
                 [(2, -2.7), (3.3, -3.1), (4.3, -1.9), (3.7, -0.5), (2.3, -0.8)],
                 [(0.5, 5.2), (1.4, 6.8), (1.2, 8.2), (0.5, 7.4)])]
    face = defs.linear("face", (13, 12), (22, 24), ((0, bone.light), (0.5, bone.mid), (1, bone.shadow)))
    horn = defs.linear("horn", (16, 10), (19, 18), ((0, mix(bone.mid, "#8a7a5c", 0.25)), (1, "#6f6044")))
    crack = placed([(-0.6, -5), (0.3, -3.6), (-0.5, -2.2), (0.2, -0.6)], center, turn, size)
    ridge = placed([(-1.1, 0.4), (-0.9, 2.6), (-0.8, 4.4)], center, turn, size)
    horn_shape = defs.shape("horns", svg.path("".join(svg.smooth_path(points) for points in horns), None))
    head_shape = defs.shape("head", svg.path(svg.smooth_path(head), None))
    content = (svg.group(svg.use(horn_shape) + svg.use(head_shape), "translate(1 1.4)", opacity=0.33)
               + svg.group(svg.use(horn_shape, None, fill=horn) + svg.use(head_shape, None, fill=face),
                           None, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.path(outline_paths(holes, True), mix(INK, fill, 0.12))
               + svg.polyline(crack, line, 0.35) + svg.polyline(ridge, "#fff", 0.6, opacity=0.6))
    if is_buried:
        crest = [(-7.4, -1), (-5, 1.8), (-1.6, 2.6), (1.4, 4.6), (4.2, 4.4), (6.6, 7)]
        content += sand_bank(defs, fill, placed(crest, center, turn, size),
                             placed([(4.4, 13), (-0.6, 13), (-5.6, 11), (-8.4, 4)], center, turn, size),
                             placed([(-0.6, 5.4)], center, turn, size)[0], 7 * size)
    return prop_image(content, defs.markup)


# Center, direction of the toe, and whether the strap has torn out of the toe hole.
Shoe = tuple[Point, float, bool]


def flip_flops(fill: str, unit: str, shoes: Sequence[Shoe] = (((11.4, 19.4), -15, False),
                                                              ((23.4, 16.8), 33, True))) -> str:
    """A lost pair of flip-flops. The strap of one has torn out of its toe hole, which is the regret."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    coral, teal = mix("#c9735c", fill, 0.2), mix("#4f8f8c", fill, 0.2)
    sole = [(0.2, -6.3), (2.1, -5.4), (2.6, -2.6), (1.7, 1), (2, 4.2), (0.9, 6.2), (-0.9, 6.2), (-2, 3.8),
            (-1.6, 0.8), (-2.2, -2.8), (-1.7, -5.4)]
    strap_whole = [(-2.2, 1.3), (-1.7, -1.4), (0.1, -4), (1.8, -1.5), (2.2, 1.3)]
    strap_torn = [(-2.2, 1.3), (-2.2, -0.9), (-0.9, -2.9), (1.4, -2.6), (3.2, -1.2), (2.2, 1.3)]
    paint = defs.linear("sole", (10, 12), (24, 25), ((0, mix(coral, "#ffffff", 0.3)), (0.5, coral),
                                                     (1, mix(coral, INK, 0.2))))
    soles, straps, holes, worn = "", "", "", ""
    for center, degrees, is_torn in shoes:
        soles += svg.smooth_path(placed(sole, center, degrees))
        strap = strap_torn if is_torn else strap_whole
        straps += svg.smooth_path(placed(strap, center, degrees), closed=False)
        toe_hole, ball, heel = placed([(0.1, -4), (0.3, -3.6), (0, 4)], center, degrees)
        holes += svg.circle(*toe_hole, 0.5, None)
        worn += svg.circle(*ball, 1.5, None) + svg.circle(*heel, 1.2, None)
    foam, band = defs.shape("soles", svg.path(soles, None)), defs.shape("straps", svg.path(straps, "none"))
    content = (svg.use(foam, "translate(.8 1.1)", stroke="#000", stroke_width=1.6, opacity=0.33)
               + svg.use(foam, None, stroke=line, stroke_width=2.2)
               + svg.use(foam, None, fill=paint, stroke=mix(coral, INK, 0.4), stroke_width=1.1)
               + svg.group(worn, None, fill=mix(coral, INK, 0.5), opacity=0.3)
               + svg.group(holes, None, fill=line)
               + svg.use(band, "translate(.5 .7)", stroke="#000", stroke_width=1.3, opacity=0.25)
               + svg.use(band, None, stroke=mix(teal, INK, 0.55), stroke_width=1.7)
               + svg.use(band, None, stroke=teal)
               + svg.use(band, "translate(-.2 -.3)", stroke=mix(teal, "#ffffff", 0.6), stroke_width=0.3))
    return prop_image(content, defs.markup)


def bottle_glass(defs: UnitDefs, fill: str, turn: float, center: Point) -> tuple[Ramp, str]:
    glass = Ramp(mix("#3f5b48", fill, 0.15), mix("#7d9c82", fill, 0.2), "#c9dcc4")
    return glass, defs.linear("glass", *lit_across(turn, 4, center),
                              ((0, glass.light), (0.2, glass.mid),
                               (0.6, mix(glass.mid, glass.shadow, 0.4)), (1, glass.shadow)))


NECK_AND_SHOULDER = [(1, -4), (2.9, -3.4), (4.4, -1.9), (8, -1.6), (8.2, -2.2), (9.7, -2.2), (9.7, 2.2),
                     (8.2, 2.2), (8, 1.6), (4.4, 1.9), (2.9, 3.4), (1, 4)]


def message_bottle(fill: str, unit: str, center: Point = (17, 18.6), turn: float = -28) -> str:
    """A corked bottle with a rolled letter that nobody ever read. Sand has covered its foot."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    glass, paint = bottle_glass(defs, fill, turn, center)
    body = svg.polygon_path(placed([(-5.8, -4), *NECK_AND_SHOULDER, (-5.8, 4)], center, turn))
    cork = placed([(9.4, -1.3), (12, -1.5), (12, 1.5), (9.4, 1.3)], center, turn)
    letter = placed([(-5.6, -2), (1.2, -1.7), (1.2, 1.5), (-5.6, 1.9)], center, turn)
    ribbon = placed([(-1.2, -1.8), (0, -1.8), (0, 1.6), (-1.2, 1.6)], center, turn)
    lit_side = 1 if math.cos(math.radians(turn + 90)) + math.sin(math.radians(turn + 90)) < 0 else -1
    shine = [placed([(point_x, lit_side * point_y) for point_x, point_y in points], center, turn)
             for points in ([(-5.2, 2.8), (1.6, 2.6)], [(4.6, 0.8), (7.6, 0.7)])]
    content = (painted_shadow(body + svg.polygon_path(cork), 1.7)
               + svg.polygon(cork, mix("#a07c50", fill, 0.2), stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.path(body, paint, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.polygon(shifted(letter, 0.4, 0.6), glass.shadow, opacity=0.5)
               + svg.polygon(letter, mix(palette.BONE.light, glass.light, 0.3))
               + svg.polygon(ribbon, mix("#a4523f", glass.mid, 0.3))
               + svg.polyline(placed([(1.2, -1.6), (0.5, -0.1), (1.2, 1.4)], center, turn),
                              palette.BONE.shadow, 0.5)
               + svg.path("".join(svg.polygon_path(points, closed=False) for points in shine), "none",
                          stroke="#fff", stroke_width=0.8, opacity=0.65)
               + sand_bank(defs, fill,
                           placed([(-7, -6), (-4, -3), (-5.2, 0), (-3, 3), (-5, 6)], center, turn),
                           placed([(-9.6, 6.4), (-11.6, 3), (-11.6, -3), (-9.6, -6)], center, turn),
                           placed([(-5.4, 0)], center, turn)[0], 6.6))
    return prop_image(content, defs.markup)


def broken_bottle(fill: str, unit: str, center: Point = (18, 17.6), turn: float = 24) -> str:
    """The same bottle after somebody lost patience: the foot, the neck with its cork, and a few shards."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    glass, paint = bottle_glass(defs, fill, turn, center)
    foot = placed([(-10.4, -3.2), (-9.6, -4), (-3.6, -4), (-4.8, -1.8), (-2.2, -0.8), (-4.4, 0.9),
                   (-3, 2.2), (-5.6, 4), (-9.6, 4), (-10.4, 3.2)], center, turn)
    hollow = placed([(-9, -2.6), (-4.6, -2.8), (-5.4, -1.6), (-3.4, -0.7), (-5.2, 0.9), (-4.2, 2.1),
                     (-6, 2.8), (-9, 2.6)], center, turn)
    neck = placed([(-0.4, -3.6), *NECK_AND_SHOULDER[1:-1], (1, 3.6), (1.8, 1.4), (0.2, 0.4), (1.6, -1.2)],
                  (center[0] + 1.6, center[1] - 1), turn - 34)
    shards = [placed(points, spot, turn) for points, spot in (
        ([(-1.8, -0.9), (1.7, -1.5), (0.4, 1.5)], (17.4, 25.4)),
        ([(-1.4, 0.8), (0.2, -1.3), (1.5, 1)], (21, 22)),
        ([(-1, -0.6), (0.9, -0.3), (-0.3, 1)], (12.6, 24.6)))]
    pieces = "".join(svg.polygon_path(points) for points in (foot, neck, *shards))
    lit_side = placed([(-8.6, -3.1), (-5, -3.1)], center, turn)
    content = (painted_shadow(pieces, 0.9)
               + svg.path(pieces, paint, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.polygon(hollow, glass.shadow, opacity=0.45)
               + svg.polyline(lit_side, "#fff", 0.8, opacity=0.7)
               + svg.polyline(placed([(3.8, -1.2), (7.4, -1)], (center[0] + 1.6, center[1] - 1), turn - 34),
                              "#fff", 0.7, opacity=0.65)
               + svg.path("".join(svg.polygon_path(points[:2], closed=False) for points in shards), "none",
                          stroke=glass.light, stroke_width=0.5))
    return prop_image(content, defs.markup)


def prickly_pear(fill: str, unit: str, turn: float = 0, pad_count: int = 5) -> str:
    """A prickly pear that sprawls over the ground. Flat oval pads grow out from under the oldest one, small
    ones out of them, and a few ripe fruits sit on the rims."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    green = Ramp(mix("#4d6b52", fill, 0.22), mix("#7d9c76", fill, 0.22), mix("#adc49c", fill, 0.2))
    line = mix("#26382c", fill, 0.15)
    paint = defs.linear("pad", (0.1, 0.05), (0.9, 0.95), (
        (0, green.light), (0.45, green.mid), (1, green.shadow)), box_relative=True)

    def pad(foot: Point, degrees: float, length: float) -> tuple[Point, float, float]:
        return foot, degrees, length

    ring = [pad(polar(2.6, 360 * index / pad_count + turn, CENTER),
                360 * index / pad_count + turn + source.uniform(-16, 16), source.uniform(5.7, 7.4))
            for index in range(pad_count)]
    young = [pad(polar(length * 0.86, degrees + side * 11, foot), degrees + side * 38, 3.8)
             for (foot, degrees, length), side in zip(ring[::2], (1, -1))]
    oldest = pad(polar(-4.4, turn + 25, CENTER), turn + 25, 8.8)
    outlines, spines = [], ""
    for foot, degrees, length in [*young, *ring, oldest]:
        outlines.append(outline_path(placed([
            (-0.04, 0), (0.34, -0.42), (0.98, -0.52), (1.16, 0.02), (0.96, 0.54), (0.34, 0.4)],
            foot, degrees, length), True))
        for spot in placed([(0.3, 0), (0.55, -0.22), (0.55, 0.22), (0.8, 0), (0.84, -0.3), (0.84, 0.3)][
                :6 if length > 5 else 2], foot, degrees, length):
            spines += f"M{svg.numbers(spot, 1)}h0"
    fruits = [spot for foot, degrees, length in ring[1::2]
              for spot in placed([(1, -0.2), (0.96, 0.14)], foot, degrees, length)[:source.choice((1, 2))]]
    berries = "".join(svg.circle(*spot, 1.1, None) for spot in fruits)
    shine = "".join(f"M{svg.numbers((spot[0] - 0.3, spot[1] - 0.3), 1)}h0" for spot in fruits)
    bodies = [svg.path(outline, paint) for outline in outlines]
    content = (svg.path("".join(outlines), "#000", opacity=0.3, transform="translate(1 1.3)")
               + svg.group("".join(bodies[:-1]) + svg.path(outlines[-1], "#000", opacity=0.3, stroke="none",
                                                           transform="translate(.8 1)") + bodies[-1], None,
                           stroke=line, stroke_width=0.5)
               + svg.path(spines, "none", stroke="#e6ead0", stroke_width=0.5)
               + svg.group(berries, None, fill=mix("#b04a55", fill, 0.1), stroke=line, stroke_width=0.4)
               + svg.path(shine, "none", stroke="#e2a09c", stroke_width=0.6))
    return prop_image(content, defs.markup)


# Center and reach of a tumbleweed.
Ball = tuple[Point, float]


def tumbleweed(fill: str, unit: str, balls: Sequence[Ball] = (((18, 18), 9.4),)) -> str:
    """Tumbleweeds that came to rest: loose balls of dry stems that curl to all sides, with a few broken ends
    that stick out."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    straw = Ramp("#35291a", "#7d623a", "#c4a872")
    stems, reach = "", 9.4
    for index in range(14):
        degrees, side = 26 * index + source.uniform(-14, 14), source.choice((-1, 1))
        # Every second stem runs around the ball, the others across it.
        sweep = side * (source.uniform(70, 120) if index % 2 else source.uniform(140, 200))
        start = polar(reach * source.uniform(0.6, 1), degrees)
        knee = polar(reach * (source.uniform(0.9, 1.3) if index % 2 else source.uniform(0.1, 0.7)),
                     degrees + sweep * 0.5)
        tip = polar(reach * source.uniform(0.6, 1.02), degrees + sweep)
        stems += f"M{svg.numbers(start)}Q{svg.numbers((*knee, *tip))}"
        if index % 3 == 0:
            stems += (f"M{svg.numbers(polar(reach * 0.7, degrees))}L"
                      f"{svg.numbers(polar(reach * source.uniform(1.08, 1.22), degrees + side * 14))}")
    bundle = defs.shape("stems", svg.path(stems, "none"))
    core = defs.radial("core", (0.6, 0.8), reach, ((0, straw.shadow, 0.8), (0.65, straw.shadow, 0.5),
                                                   (1, straw.shadow, 0)))
    layers = ((0.9, 1.2, 0, 1, "#000", 0.8, 0.28), (0.1, 0.2, 200, 0.98, straw.shadow, 0.75, 1),
              (0, 0, 0, 0.98, straw.mid, 0.6, 1), (-0.3, -0.4, 115, 0.86, straw.mid, 0.55, 1),
              (-0.7, -0.9, 260, 0.8, straw.light, 0.5, 1))
    ball = defs.shape("ball", svg.circle(0.6, 0.8, reach, core) + "".join(
        svg.use(bundle, svg.translate(step_x, step_y) + svg.rotate(degrees) + svg.scale(size), stroke=paint,
                stroke_width=width, opacity=opacity)
        for step_x, step_y, degrees, size, paint, width, opacity in layers))
    return prop_image("".join(svg.use(ball, svg.translate(*center) + svg.scale(own_reach / reach))
                              for center, own_reach in balls), defs.markup)


def flattened_cone(fill: str, unit: str, center: Point = (16.6, 18.6), turn: float = -32) -> str:
    """A traffic cone that trucks have rolled flat, with a tread mark across it."""
    line = mix(INK, fill, 0.15)
    orange, band = mix("#c4673b", fill, 0.2), mix("#d8cdb6", fill, 0.2)
    foot = placed([(-9, -6.6), (-1.6, -7.2), (-0.9, -1), (-1.4, 5.8), (-8.6, 6.8), (-9.4, 1)], center, turn)
    body = placed([(-5.8, -5), (-3, -5.4), (1.6, -4.1), (6.6, -2.7), (11.4, -1.5), (12, 0.1), (11, 1.4),
                   (6.4, 2.3), (1.4, 3.5), (-3, 4.7), (-5.8, 4.5), (-6.4, 0)], center, turn)
    bands = [placed(points, center, turn) for points in (
        [(0.6, -4.4), (3.6, -3.5), (3.9, -0.3), (3.4, 3), (0.4, 3.8), (1, -0.2)],
        [(6.4, -2.8), (8.6, -2.2), (8.8, -0.2), (8.4, 1.9), (6.2, 2.4), (6.7, -0.1)])]
    folds = [placed(points, center, turn) for points in (
        [(-5, -2.2), (0.8, -1.4), (6.4, -1.1), (11, -0.4)], [(-4.6, 2.2), (1, 1.4), (5.6, 1)])]
    tread = [placed([(-5 + 0.5 * row, -5.6 + 2.2 * row), (-3.2 + 0.5 * row, -4.7 + 2.2 * row),
                     (-1.2 + 0.5 * row, -5.4 + 2.2 * row)], center, turn) for row in range(6)]
    content = (svg.path(svg.polygon_path(foot) + svg.polygon_path(body), "#000", opacity=0.35,
                        transform="translate(.6 .8)")
               + svg.group(svg.polygon(foot, mix(orange, INK, 0.45)) + svg.polygon(body, orange), None,
                           stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.path("".join(svg.polygon_path(points) for points in bands), band)
               + svg.path("".join(svg.polygon_path(points, closed=False) for points in folds), "none",
                          stroke=line, stroke_width=0.45, opacity=0.8)
               + svg.path("".join(svg.polygon_path(points, closed=False) for points in tread), "none",
                          stroke=fill, stroke_width=0.9, opacity=0.55)
               + svg.polyline(body[1:5], mix(orange, "#ffffff", 0.45), 0.4, opacity=0.6))
    return prop_image(content)


def pothole(fill: str, unit: str) -> str:
    """A pothole that the wind has filled with pale sand. The asphalt broke off in a ragged step around it, and
    a few lumps lie beside the hole."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, pale = mix(fill, "#000000", 0.62), mix(fill, ASPHALT_LIGHT, 0.6)
    hole = irregular_outline(source, (17, 17.4), 10.6, 8.6, 17, 0.32)

    def inner(share: float, shift: float) -> list[Point]:
        """The outline of the hole further down. The bottom lies toward the lit side of the hole."""
        return [(17 + shift + (point_x - 17) * (share + source.uniform(-0.05, 0.05)),
                 17.4 + shift + (point_y - 17.4) * (share + source.uniform(-0.05, 0.05)))
                for point_x, point_y in hole]

    step, sand = inner(0.92, 0.3), inner(0.82, 0.9)
    bed = defs.linear("bed", (11, 11), (24, 25), ((0, mix(fill, "#c4a876", 0.25)),
                                                  (0.55, mix(fill, "#c4a876", 0.6)),
                                                  (1, mix(fill, "#d8bf8e", 0.68))))
    ripples = [[(12.6, 19.4), (15.4, 17.8), (18.4, 17.8), (21, 16.4)], [(15, 22.4), (18, 20.8), (22, 20.2)]]
    stones = [irregular_outline(source, spot, size, size * 0.8, 6, 0.3)
              for spot, size in (((21.6, 19.8), 1.2), ((19.8, 21.6), 0.8), ((14.4, 16.6), 0.9))]
    lumps = [irregular_outline(source, spot, size, size * 0.8, 6, 0.3)
             for spot, size in (((28.2, 20.8), 1.8), ((25.8, 25), 1.2), ((9.6, 25), 1.5))]
    rubble = defs.shape("rubble", svg.path(outline_paths([*stones, *lumps]), None))
    content = (svg.path(outline_path(shifted(hole, 0.7, 0.9)), pale)
               + svg.path(outline_path(hole), dark) + svg.path(outline_path(step), mix(fill, "#000000", 0.3))
               + svg.path(outline_path(sand, True), bed)
               + svg.path("".join(svg.smooth_path(ripple, closed=False) for ripple in ripples), "none",
                          stroke=mix(fill, "#ecd9ae", 0.72), stroke_width=0.5)
               + svg.use(rubble, "translate(.5 .7)", fill="#000", opacity=0.5)
               + svg.use(rubble, None, fill=pale))
    return prop_image(content, defs.markup)
