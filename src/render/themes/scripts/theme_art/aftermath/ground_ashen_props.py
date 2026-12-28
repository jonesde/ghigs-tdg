"""What the eruption left standing, lying or broken on the Ashen Highs. Most props come in several drawings
that differ in shape and heading, so that a board does not show the same one again and again."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import prop_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs, painted_shadow
from ..svg import Point
from .ground_marks import (CENTER, COAL, EMBER, EMBER_CORE, PROP_LINE_WIDTH, WORLD, Outline, outline_path,
                           outline_paths, placed)


def charred_stump(fill: str, unit: str, turn: float = 0, radius: float = 6.2) -> str:
    """The stump of a burnt tree: the gray-brown face of the trunk with its rings and one deep split, a ragged
    ring of black bark, and roots that fork, thin out and run into the ground."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    char = Ramp(*(mix(shade, fill, 0.1) for shade in ("#232427", "#3f4145", "#7b7d81")))
    line = mix(COAL, fill, 0.2)
    middle = 17.6, 17.5
    roots, ridges = [], ""
    # Direction, length beyond the bark, and width where the root leaves the trunk.
    for direction, reach, width in ((-168, 6.2, 4), (-104, 3.4, 3), (-52, 5.4, 3.8), (4, 6, 3.2),
                                    (47, 3.2, 3.6), (98, 6, 4), (146, 3.8, 3)):
        degrees = turn + direction + source.uniform(-8, 8)
        bend = source.choice((-1, 1)) * source.uniform(8, 17)
        knee = polar(radius + reach * 0.45, degrees + bend * 0.2, middle)
        tip = polar(radius + reach, degrees + bend, middle)
        roots.append(tapered_stroke([polar(radius * 0.6, degrees, middle), polar(radius + 0.3, degrees, middle),
                                     knee, tip], [width * 1.8, width, width * 0.55, 0.3]))
        if reach > 5:
            roots.append(tapered_stroke([polar(radius, degrees, middle), knee,
                                         polar(radius + reach * 0.85, degrees - bend * 1.1, middle)],
                                        [width * 0.5, width * 0.4, 0.2]))
        ridges += svg.polygon_path([polar(radius + reach * share, degrees + bend * share * 0.6 - 4, middle)
                                    for share in (0.2, 0.5, 0.75)], closed=False)
    # Runs against the clock like the roots, because outlines of opposite directions cancel each other.
    trunk = irregular_outline(source, middle, radius + 1.2, radius + 1.2, 17, 0.17)[::-1]
    face = irregular_outline(source, (17.4, 17.2), radius - 0.1, radius - 0.1, 12, 0.09)
    # The oldest ring lies off the middle, as in a tree that stood in the wind.
    rings = [[(16.6 + (point_x - 16.6) * share, 16.6 + (point_y - 16.6) * share) for point_x, point_y in face]
             for share in (0.78, 0.55, 0.3)]
    split = placed(tapered_stroke([(-0.8, 0), (2, 0.6), (4, -0.4), (radius + 0.6, 0.4)], [0.2, 0.8, 1.1, 2.2]),
                   (16.6, 16.6), turn + 40)
    wood = defs.linear("wood", (12, 12), (23, 23), ((0, "#c6b9a7"), (0.55, "#9c8d7d"), (1, "#6e6459")))
    coal = defs.linear("coal", (9, 9), (27, 27), ((0, char.light), (0.45, char.mid), (1, char.shadow)))
    foot = defs.shape("foot", svg.path(outline_paths([*roots, trunk]), None))
    content = (svg.use(foot, "translate(1 1.3)", fill="#000", opacity=0.3)
               + svg.use(foot, None, stroke=line, stroke_width=1) + svg.use(foot, None, fill=coal)
               + svg.path(ridges, "none", stroke=mix(char.light, "#ffffff", 0.2), stroke_width=0.45,
                          opacity=0.65)
               + svg.path(outline_path(face, True), wood, stroke=char.shadow, stroke_width=0.8)
               + svg.path(outline_paths(rings, True), "none", stroke="#5d5347", stroke_width=0.45,
                          opacity=0.7)
               + svg.polygon(split, char.shadow))
    return prop_image(content, defs.markup)


def boulder_faces(defs: UnitDefs, name: str, fill: str, foot: Outline, top: Outline) -> str:
    """A rock from straight above: a flat top, and around it steep sides that are lit or dark by the way they
    face. `foot` and `top` have the same number of corners."""
    line = mix(COAL, fill, 0.2)
    sides = ""
    for index, start in enumerate(foot):
        following = (index + 1) % len(foot)
        end = foot[following]
        # The outline runs clockwise, so the outside of an edge lies on its left.
        facing = math.atan2(-(end[0] - start[0]), end[1] - start[1])
        light = 0.5 + 0.5 * math.cos(facing + math.radians(127))
        sides += svg.polygon([start, end, top[following], top[index]],
                             mix(mix("#33353a", "#c0bfbb", light ** 1.3), fill, 0.12))
    face = defs.linear(name, (0.1, 0), (0.9, 1), (
        (0, mix("#a5a5a4", fill, 0.15)), (1, mix("#7b7d80", fill, 0.15))), box_relative=True)
    return (svg.polygon(foot, line, stroke=line, stroke_width=PROP_LINE_WIDTH * 2) + sides
            + svg.polygon(top, face))


# Center, radius along and across, the direction it points, and the number of corners.
Rock = tuple[Point, float, float, float, int]


def ash_boulder(fill: str, unit: str, rocks: Sequence[Rock] = (((17.4, 17.4), 9.6, 7, -28, 7),)) -> str:
    """Broken rocks that the mountain threw here, each with uneven faces and a sharp end. Ash still lies on the
    flat top."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    line = mix(COAL, fill, 0.2)
    feet, stones, ash = [], "", []
    for index, (center, radius_x, radius_y, turn, corner_count) in enumerate(rocks):
        foot = placed(irregular_outline(source, (0, 0), radius_x, radius_y, corner_count, 0.3), center, turn)
        # The top leans toward the light, so the dark sides show wider than the lit ones.
        top = [(center[0] - 0.09 * radius_x + (point_x - center[0]) * share,
                center[1] - 0.11 * radius_x + (point_y - center[1]) * share)
               for point_x, point_y in foot for share in (source.uniform(0.4, 0.8),)]
        middle_x = sum(point[0] for point in top) / len(top)
        middle_y = sum(point[1] for point in top) / len(top)
        ash.append([(middle_x + (point_x - middle_x) * share, middle_y + (point_y - middle_y) * share)
                    for point_x, point_y in top for share in (source.uniform(0.35, 0.85),)])
        feet.append(foot)
        stones += boulder_faces(defs, f"face{index}", fill, foot, top)
    chips = [irregular_outline(source, spot, reach, reach * 0.8, 5, 0.3)
             for spot, reach in (((26.6, 24), 1.3), ((9.4, 24.8), 1), ((23.8, 26.2), 0.7))]
    content = (painted_shadow(outline_paths(feet) + outline_paths(chips), 1.9) + stones
               + svg.path(outline_paths(ash), mix("#d6d2ca", fill, 0.1), opacity=0.62)
               + svg.path(outline_paths(chips), "#8a8b8c", stroke=line, stroke_width=0.45))
    return prop_image(content, defs.markup)


def burnt_branch(fill: str, unit: str, turn: float = -37, side: int = 1, is_broken: bool = False) -> str:
    """A thick limb that the blast tore off and burnt. Its side branches end in broken tips, thin ash lies
    along it, and in a few places the ember is not out yet. One broke in two."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    line = mix(COAL, fill, 0.1)

    def lying(points: Outline) -> list[Point]:
        if is_broken and points[0][0] > 0:
            points = placed(points, (1.3, 1.6), 13)
        return placed([(point_x, side * point_y) for point_x, point_y in points], (17.6, 17.4), turn, 0.93)

    if is_broken:
        limbs = [tapered_stroke([(-12, 1.7), (-7, 0.5), (-0.6, 0.6)], [3.5, 3.2, 2.5]),
                 tapered_stroke([(0.4, 0.4), (5, -0.8), (8.6, -0.6), (12, -2.2)], [2.4, 1.9, 1.3, 0.3])]
    else:
        limbs = [tapered_stroke([(-12, 1.7), (-7, 0.5), (-1, 0.6), (5, -0.8), (8.6, -0.6), (12, -2.2)],
                                [3.5, 3.2, 2.8, 2, 1.3, 0.3])]
    embers = []
    # Where it leaves the trunk, its direction, and its length.
    for foot, degrees, length in (((-7.6, 0.4), -46, 8.4), ((-3.4, 0.6), 42, 10.5), ((1.2, 0), -40, 10),
                                  ((4.4, -0.6), 36, 7), ((7.2, -0.7), -34, 4)):
        length *= source.uniform(0.85, 1.05)
        degrees += source.uniform(-7, 7)
        bend = polar(length * 0.5, degrees, foot)
        tip = polar(length * 0.55, degrees - math.copysign(24, degrees), bend)
        limbs.append(tapered_stroke([foot, bend, tip], [1.7, 1.1, 0.2]))
        if length > 8:
            twig = polar(length * 0.36, degrees + math.copysign(26, degrees), bend)
            limbs.append(tapered_stroke([bend, twig], [0.8, 0.2]))
        embers.append(lying([foot, polar(length * 0.2, degrees - math.copysign(24, degrees), bend)])[1])
    body = defs.shape("limb", svg.path(outline_paths([lying(limb) for limb in limbs]), None))
    char = defs.linear("char", (0.1, 0), (0.9, 1), ((0, "#707277"), (0.5, "#484a4e"), (1, "#2b2c2f")),
                       box_relative=True)
    radians = math.radians(turn)
    lit_side = 1 if side * (math.cos(radians) - math.sin(radians)) > 0 else -1
    ash = [[(point_x, middle - lit_side * offset) for point_x, middle, offset in streak]
           for streak in (((-11, 1.4, 0.9), (-7, 0.5, 0.9), (-2, 0.6, 0.7)), ((1.8, 0, 0.5), (5, -0.8, 0.5),
                                                                             (8.4, -0.6, 0.3)))]
    stub = lying([(-12.2, 3.2), (-13, 2.2), (-12, 1.7), (-12.8, 0.8), (-11.8, 0), (-11, 1.6)])
    glowing = [(embers[1], 1.2), (embers[2], 1), (lying([(4.4, -0.2)])[0], 0.9), (lying([(-5, 1.3)])[0], 0.7)]
    dots = "".join(svg.circle(*spot, round(radius * share, 2), paint)
                   for share, paint in ((1, EMBER), (0.55, EMBER_CORE)) for spot, radius in glowing)
    content = (svg.use(body, "translate(.9 1.2)", fill="#000", opacity=0.3)
               + svg.use(body, None, stroke=line, stroke_width=1) + svg.use(body, None, fill=char)
               + svg.polygon(stub, "#8d7a66", stroke=line, stroke_width=0.4)
               + svg.path("".join(svg.smooth_path(lying(streak), closed=False) for streak in ash), "none",
                          stroke="#c9c5bd", stroke_width=0.6, opacity=0.9) + dots)
    return prop_image(content, defs.markup)


# Center, radius and height from 0 to 1 of a column that still stands.
Column = tuple[float, float, float, float]


def basalt_cluster(fill: str, unit: str, standing: Sequence[Column] = (
        (12.6, 12.4, 3.6, 0.3), (18.9, 11, 3.5, 0.75), (17, 16.9, 3.7, 1), (10.9, 18.6, 3.2, 0.1)),
                   fallen_place: tuple[Point, float] = ((20.8, 24), -31)) -> str:
    """What is left of a group of basalt columns: a few that still stand, each broken off at its own height,
    and one that fell over."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    line = mix(COAL, fill, 0.3)
    shadow, tops = "", ""
    for center_x, center_y, radius, height in sorted(standing, key=lambda column: column[3]):
        corners = [polar(radius * source.uniform(0.9, 1.06), 60 * index + 13 + source.uniform(-6, 6),
                         (center_x, center_y)) for index in range(6)]
        middle = [(center_x + (point_x - center_x) * 0.8, center_y + (point_y - center_y) * 0.8)
                  for point_x, point_y in corners]
        shadow += svg.polygon_path(corners)
        face = mix(mix("#414750", "#949ba4", height), fill, 0.25)
        tops += (painted_shadow(svg.polygon_path(corners), 0.6 + 1.5 * height, 0.35)
                 + svg.polygon(corners, mix(face, COAL, 0.35), stroke=line, stroke_width=0.5)
                 + svg.polygon([*corners[2:6], *reversed(middle[2:6])], mix(face, "#ffffff", 0.25))
                 + svg.polygon(middle, face))
    sides = [placed(points, *fallen_place) for points in (
        [(-5, -2.3), (5, -2.1), (5.8, -0.9), (-4.4, -1)], [(-4.4, -1), (5.8, -0.9), (5.6, 0.9), (-4.6, 1)],
        [(-4.6, 1), (5.6, 0.9), (4.7, 2.2), (-5.4, 2.3)])]
    fallen = placed([(-5, -2.3), (5, -2.1), (5.8, -0.9), (5.6, 0.9), (4.7, 2.2), (-5.4, 2.3), (-6, 0.7),
                     (-5.7, -1.3)], *fallen_place)
    lying = "".join(svg.polygon(side, mix(color, fill, 0.25))
                    for side, color in zip(sides, ("#9fa5ad", "#70767e", "#464b53")))
    cracks = placed([(-1.3, -2.2), (-0.9, -0.8), (-1.5, 0.9), (-1.1, 2.2)], *fallen_place)
    chips = [irregular_outline(source, spot, 0.9, 0.7, 5, 0.3) for spot in ((25, 15.6), (13, 24.4))]
    content = (painted_shadow(shadow + svg.polygon_path(fallen), 1.8, 0.3) + tops
               + svg.polygon(fallen, mix("#565b63", fill, 0.3), stroke=line,
                             stroke_width=PROP_LINE_WIDTH * 2)
               + lying + svg.polyline(cracks, line, 0.4)
               + svg.path(outline_paths(chips), "#6a6f76", stroke=line, stroke_width=0.4))
    return prop_image(content, defs.markup)


# The line of a crack and its width at every point.
Strand = tuple[Outline, Sequence[float]]
FORKED_CRACK: tuple[Strand, ...] = (
    ([(-12.6, 3.4), (-9, 1.4), (-6, 2.2), (-2, -0.8), (2.4, 0.4), (6, -2.4), (9, -1.6), (12.4, -4)],
     [0.2, 1.6, 2.4, 3.6, 3.2, 2.5, 1.4, 0.1]),
    ([(2.4, 0.4), (4.4, 3.8), (3.8, 6.2), (6.4, 9)], [2.4, 1.8, 1.2, 0.1]))
SHORT_CRACK: tuple[Strand, ...] = (
    ([(-9, -5.4), (-5.6, -4.4), (-3, -1), (1, -0.4), (3.4, 3), (7.6, 3.8), (9.8, 6.8)],
     [0.1, 1.6, 2.6, 3.8, 3.2, 1.7, 0.1]),)
STAR_CRACK: tuple[Strand, ...] = (
    ([(-10.4, 4.6), (-7, 1.8), (-3.6, 1.6), (0, -0.4), (2, -4.2), (5.6, -6), (6.4, -9.6)],
     [0.1, 1.5, 2.3, 3.6, 2.5, 1.5, 0.1]),
    ([(0, -0.4), (3.8, 1.6), (5.2, 4.6), (9.4, 6.2)], [2.8, 2.1, 1.4, 0.1]),
    ([(-3.6, 1.6), (-3, 5), (-4.6, 7.6)], [1.6, 1.1, 0.1]))


def ember_crack(fill: str, unit: str, strands: Sequence[Strand] = FORKED_CRACK, turn: float = -8) -> str:
    """A crack in the lava road, with the glow that is left deep inside. Units walk over it."""
    defs = UnitDefs(WORLD, unit)

    def drawn(share: float, extra: float) -> str:
        return outline_paths([placed(tapered_stroke(path_line, [width * share + extra for width in widths]),
                                     CENTER, turn) for path_line, widths in strands])

    glow = defs.radial("glow", (18.4, 18), 10, ((0, EMBER_CORE), (0.45, EMBER, 0.9), (1, EMBER, 0.1)))
    halo = defs.radial("halo", (18.4, 18), 10, ((0, EMBER, 0.3), (0.5, EMBER, 0.1), (1, EMBER, 0)))
    content = (svg.circle(18.4, 18, 10, halo)
               + svg.path(drawn(1.2, 0.5), mix(fill, "#a5a7ab", 0.2), transform="translate(.4 .6)")
               + svg.path(drawn(1, 0.2), "#121214")
               + svg.path(drawn(0.5, 0), EMBER, opacity=0.75) + svg.path(drawn(0.22, 0), glow))
    return prop_image(content, defs.markup)


def snapped_skis(fill: str, unit: str, turn: float = -24, side: int = 1) -> str:
    """The powder was not snow. Two long skis with light pointed tips lie crossed where somebody fell, one of
    them snapped in front of its binding, and a pole with a round basket lies beside them."""
    defs = UnitDefs(WORLD, unit)
    line = mix(COAL, fill, 0.1)
    red, light = mix("#b54a34", fill, 0.06), mix("#f0e6d4", fill, 0.05)

    def lying(points: Outline, place: Point, degrees: float) -> list[Point]:
        spots = placed(points, place, degrees)
        return placed([(point_x, side * point_y) for point_x, point_y in spots], (17.6, 17.4), turn, 0.93)

    # A ski lies along X, its tip at x = 12.6. The broken one has two parts, each with a place of its own.
    whole, rear, front = ((-0.2, -0.4), -13), ((-0.6, 1.6), 13), ((0.8, 0.4), 25)
    shovel = [(8, -1.25), (10, -1.15), (12.6, 0), (10, 1.15), (8, 1.25)]
    tail = [(-12.4, 1.1), (-12.8, 0), (-12.4, -1.1)]
    outlines = [lying([*tail, (0, -0.95), *shovel, (0, 0.95)], *whole),
                lying([*tail, (4.6, -1), (4, -0.4), (5.6, 0), (4.4, 0.5), (5.2, 1)], *rear),
                lying([(6.4, -1.1), *shovel, (5.8, 1.1), (6.8, 0.4), (5.4, -0.1)], *front)]
    stripes = [lying(points, *place) for points, place in (
        ([(-11, 0), (-5.6, 0)], whole), ([(1, 0), (7.4, 0)], whole), ([(-11, 0), (-5.6, 0)], rear),
        ([(1, 0), (3, 0)], rear))]
    bindings = [lying([(-4.6, -1.35), (-0.2, -1.35), (-0.2, 1.35), (-4.6, 1.35)], *place)
                for place in (whole, rear)]
    toes = [lying([(point_x, -0.8), (point_x, 0.8)], *place) for place in (whole, rear)
            for point_x in (-3.9, -1)]
    beside = (0.6, -8), -9
    pole, grip = lying([(-9, 0), (9, 0)], *beside), lying([(-9, 0), (-6.6, 0)], *beside)
    basket = lying([(6.4, 0)], *beside)[0]
    strap = lying([(-8.8, 0), (-9.8, 1.6), (-7.8, 2.2), (-7.2, 0.3)], *beside)
    paint = defs.linear("ski", (0.1, 0), (0.9, 1), ((0, mix(red, "#ffffff", 0.2)), (0.6, red),
                                                    (1, mix(red, COAL, 0.25))), box_relative=True)
    boards = defs.shape("boards", svg.path(outline_paths(outlines), None))
    stick = defs.shape("stick", svg.polyline(pole, None, None) + svg.circle(*basket, 1.9, "none"))
    content = svg.group(svg.use(boards, None, fill="#000")
                        + svg.use(stick, None, fill="none", stroke="#000", stroke_width=1), "translate(.8 1.1)",
                        opacity=0.32)
    for parts, tip in (((1, 2), front), ((0,), whole)):
        content += (svg.path(outline_paths([outlines[part] for part in parts]), paint, stroke=line,
                             stroke_width=1, paint_order="stroke")
                    + svg.polygon(lying(shovel, *tip), light))
    content += (svg.path("".join(svg.polygon_path(stripe, closed=False) for stripe in stripes), "none",
                         stroke=light, stroke_width=0.5)
                + svg.path(outline_paths(bindings), "#3c3f44", stroke=line, stroke_width=0.4)
                + svg.path("".join(svg.polygon_path(toe, closed=False) for toe in toes), "none",
                           stroke="#b7bbbf", stroke_width=0.6)
                + svg.path(svg.smooth_path(strap, closed=False), "none", stroke=line, stroke_width=0.45)
                + svg.use(stick, None, fill="none", stroke=line, stroke_width=1.4)
                + svg.use(stick, None, fill="none", stroke="#c9cdd0", stroke_width=0.6)
                + svg.polyline(grip, line, 1.9) + svg.polyline(grip, red, 1))
    return prop_image(content, defs.markup)
