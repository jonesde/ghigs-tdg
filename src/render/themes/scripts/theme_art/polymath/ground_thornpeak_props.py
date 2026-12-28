"""Props of the Thornpeak Wilds: plants, lichen, stones and what lies on the scree. The painters take
the unit name for their ids and the fill of the surface."""

from __future__ import annotations

import math

from .. import svg
from ..color import Ramp, mix
from ..images import DETAIL_SIZE, prop_image
from ..outline import irregular_outline, polar, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from .ground_brushes import (CAST_SHADOW_OPACITY, GOLDEN_TURN, INK, MIDDLE, BrushMarks, cast_offset,
                             contour, flat_place, leaf_rosette, light_share, muted, prop_parts)


def wooden_shape(defs: UnitDefs, ground: str, wood: Ramp, outline: str, lit_lines: str, height: float,
                 lit_width: float = 0.5) -> str:
    """Branches as one body: their shadow, a dark contour around all of them and a light line on top."""
    body = defs.shape("wood", svg.path(outline, None))
    return (svg.use(body, cast_offset(height), fill="#000", opacity=CAST_SHADOW_OPACITY)
            + svg.use(body, fill=wood.mid, stroke=contour(ground, 0.75), stroke_width=0.9,
                      paint_order="stroke")
            + svg.path(lit_lines, "none", stroke=wood.light, stroke_width=lit_width,
                       transform=svg.translate(-0.15, -0.25)))


def twig(start: Point, tip: Point, width: float) -> str:
    """A straight thin branch that ends in a point. It turns the same way as the outlines of
    tapered_stroke, or the two would cancel out where they overlap in one path."""
    degrees = math.degrees(math.atan2(tip[1] - start[1], tip[0] - start[0]))
    return svg.polygon_path([polar(width / 2, degrees + 90, start), tip,
                             polar(width / 2, degrees - 90, start)])


def bramble_arcs(unit: str, ground: str) -> str:
    """Three thorny canes that arch over each other, with leaves in threes and a few red berries."""
    source, defs = prop_parts(unit)
    wood = muted(Ramp("#3f2028", "#8a4650", "#cf9088"), ground, 0.1)
    turn, outline, lit, leaves, berries = source.uniform(0, 360), "", "", "", ""
    leaf = defs.shape("leaf", (
        svg.path("M0 0C.7-2.1 3-2.4 5 0 3 2.4.7 2.1 0 0z", None)
        + svg.path("M.6 0H4", "none", stroke=mix(ground, "#1c2f1c", 0.8), stroke_width=0.35)))
    three_leaves = defs.shape("leaves", svg.use(leaf, "rotate(-62)scale(.8)")
                              + svg.use(leaf, "rotate(54)scale(.84)") + svg.use(leaf))
    greens = [mix(ground, green, 0.86) for green in ("#4a7340", "#5f8c4c", "#7da860")]
    for index, (reach, bow) in enumerate(((11.6, 3.4), (10.8, -3), (10.6, 4.2))):
        heading = turn + 62 * index + source.uniform(-8, 8)
        start, end = polar(reach, heading + 180, MIDDLE), polar(reach, heading, MIDDLE)
        middle = polar(bow, heading + 90, MIDDLE)
        cane = []
        for step in range(6):
            share = step / 5
            cane.append(tuple((1 - share) ** 2 * first + 2 * share * (1 - share) * between
                              + share * share * last
                              for first, between, last in zip(start, middle, end)))
        outline += svg.smooth_path(tapered_stroke(cane, [2, 1.9, 1.7, 1.5, 1.2, 0.4]))
        lit += svg.smooth_path([(point_x - 0.2, point_y - 0.25) for point_x, point_y in cane[:-1]],
                               closed=False)
        for step in range(1, 5):
            along = heading + (72 if step % 2 else -72)
            outline += twig(cane[step], polar(2.4, along, cane[step]), 1.3)
        for step in (1, 4):
            side = heading + (90 if (step + index) % 2 else -90) + source.uniform(-16, 16)
            paint = greens[min(2, max(0, round(1 + light_share(side) + source.uniform(-0.4, 0.4))))]
            leaves += svg.use(three_leaves, flat_place(polar(0.8, side, cane[step]), round(side),
                                                       source.uniform(0.86, 1.02)), fill=paint)
    berry = defs.shape("berry", (
        svg.circle(0, 0, 1.35, mix(ground, "#b02a4a", 0.92), stroke=mix(ground, "#4a1020", 0.85),
                   stroke_width=0.5) + svg.circle(-0.4, -0.45, 0.4, "#f6d4d4")))
    for reach, degrees in ((3.2, 20), (4.9, 52), (3.4, 88), (4.6, 236), (3.4, 268)):
        berries += svg.use(berry, svg.translate(*polar(reach, turn + degrees, MIDDLE)))
    content = (wooden_shape(defs, ground, wood, outline, lit, 1.3, 0.45)
               + svg.group(leaves, None, stroke=contour(ground, 0.72), stroke_width=0.45) + berries)
    return prop_image(content, defs.markup)


def dead_bush(unit: str, ground: str) -> str:
    """A dry bush that has rolled itself into a ball: short twigs in all directions over a dark core."""
    source, defs = prop_parts(unit)
    wood = muted(Ramp("#43342c", "#86694f", "#c4a684"), ground, 0.2)
    turn = source.uniform(0, 360)
    outline = []
    for index in range(44):
        reach = source.uniform(9.4, 11.4) if index % 2 else source.uniform(7, 8)
        outline.append(polar(reach, turn + 360 * (index + source.uniform(-0.2, 0.2)) / 44, MIDDLE))
    body = defs.shape("body", svg.polygon(outline, None))
    layers = [BrushMarks() for _layer in range(3)]
    # In the middle of a texture, so that no twig gets a copy.
    center = (DETAIL_SIZE / 2, DETAIL_SIZE / 2)
    for index in range(46):
        degrees, distance = turn + 360 * GOLDEN_TURN * index, 7.4 * math.sqrt((index + 0.5) / 46)
        root = polar(distance, degrees, center)
        tone = 0.7 * light_share(degrees) * distance / 7.4 + source.uniform(-0.5, 0.5) + 0.15
        heading = degrees + source.uniform(-50, 50)
        length = min(source.uniform(3, 5.6), 10.6 - distance)
        marks = layers[0 if tone < -0.2 else 1 if tone < 0.35 else 2]
        marks.line(root, length, heading, source.uniform(-24, 24))
        marks.line(polar(length * 0.4, heading, root), length * 0.5,
                   heading + source.choice((-42, 42)))
    paints = (mix(wood.shadow, wood.mid, 0.35), wood.mid, wood.light)
    twigs = "".join(marks.drawn(paint, width, 1) for marks, paint, width
                    in zip(layers, paints, (0.9, 0.8, 0.7)))
    content = (svg.use(body, cast_offset(2), fill="#000", opacity=CAST_SHADOW_OPACITY)
               + svg.use(body, fill=mix(wood.shadow, INK, 0.3), stroke=contour(ground, 0.75),
                         stroke_width=0.6)
               + svg.group(twigs, svg.translate(MIDDLE[0] - center[0], MIDDLE[1] - center[1])))
    return prop_image(content, defs.markup)


def integral_root(unit: str, ground: str) -> str:
    """A root that the rain has washed out, bent like the sign for an integral. It forks, thins out and
    dives into the ground, once in the middle and at every end."""
    source, defs = prop_parts(unit)
    wood = muted(Ramp("#43322c", "#977760", "#d4ba9b"), ground, 0.1)
    # Each part is a line with its width at every point.
    parts = (
        ((9, -11.6), (6.8, -11.6), (4.2, -10.2), (2.7, -7.4), (2.2, -4.2), (1.5, -1.4)),
        (0.6, 3.2, 3.9, 3.4, 3, 2.4),
        ((0.7, 1.4), (-0.4, 4.4), (-1.2, 7.4), (-3.6, 10.2), (-7, 11.4)), (2.4, 2.2, 1.8, 1.2, 0.1),
        ((3.2, -8.4), (-0.4, -7.6), (-3.6, -8.4), (-7, -7.2)), (2.1, 1.6, 1, 0.1),
        ((-3.4, -8.3), (-5.6, -10.2), (-6.4, -11.6)), (1, 0.7, 0.1),
        ((2.1, -4.4), (4.8, -1.6), (6.2, 1.6), (9.4, 3.8)), (1.9, 1.5, 1.1, 0.1),
        ((6, 1.2), (6, 4.6), (7.2, 7)), (1, 0.7, 0.1),
        ((-0.4, 4.6), (2.6, 7), (3.4, 10.4)), (1.5, 1, 0.1),
        ((-1, 6.4), (-4.6, 5.4), (-7.6, 6.4)), (1.2, 0.8, 0.1))
    outline, lights = "", ""
    for line, widths in zip(parts[::2], parts[1::2]):
        line = [line[0], *((point_x + source.uniform(-0.5, 0.5), point_y + source.uniform(-0.4, 0.4))
                           for point_x, point_y in line[1:])]
        outline += svg.smooth_path(tapered_stroke(line, widths), tension=0.85)
        lights += svg.smooth_path([(point_x - 0.16 * width, point_y - 0.12 * width)
                                   for (point_x, point_y), width in zip(line[:-1], widths)], False)
    lean = source.uniform(-4, 20)
    place = svg.translate(*MIDDLE) + svg.rotate(lean) + svg.scale(0.85)
    body = defs.shape("root", svg.path(outline, None))
    soil = "M-1.2-.6Q.6-2.4 3.6-.9M-1.4 1.1Q.4 2.6 3-.2"
    content = (svg.use(body, svg.translate(18.7, 19) + svg.rotate(lean) + svg.scale(0.85), fill="#000",
                       opacity=CAST_SHADOW_OPACITY)
               + svg.group(svg.use(body, fill=wood.mid, stroke=contour(ground, 0.72), stroke_width=1,
                                   paint_order="stroke")
                           + svg.path(lights, "none", stroke=wood.light, stroke_width=0.6)
                           + svg.path("M6.4-10.2Q3.6-8.4 3-4.6T2-1.8M.6 2.6-.6 6.4", "none",
                                      stroke=wood.shadow, stroke_width=0.4)
                           + svg.path(soil, "none", stroke=mix(ground, INK, 0.45), stroke_width=0.7),
                           place))
    return prop_image(content, defs.markup)


def lichen_crust(unit: str, ground: str) -> str:
    """A flat crust of lichen with a lobed pale edge and dark fruit dots, a smaller one in rust that
    grows against it, and two young ones."""
    source, defs = prop_parts(unit)
    turn, content = source.uniform(0, 360), ""
    yellow, rust = mix(ground, "#aeb25e", 0.72), mix(ground, "#b06b46", 0.7)
    # Paint, place, size, lobes and fruit dots.
    crusts = ((rust, polar(7, turn + 158, MIDDLE), 3.6, 9, 4),
              (yellow, polar(2, turn, MIDDLE), 6.8, 17, 12),
              (yellow, polar(10.2, turn + 86, MIDDLE), 0.9, 4, 0),
              (rust, polar(9.8, turn - 84, MIDDLE), 0.5, 3, 0))
    for index, (paint, center, radius, lobe_count, dot_count) in enumerate(crusts):
        stretch = source.uniform(0.7, 0.85)
        tips = []
        for lobe in range(lobe_count):
            tip_x, tip_y = polar(radius * source.uniform(0.74, 1.08),
                                 360 * (lobe + source.uniform(-0.25, 0.25)) / lobe_count)
            tips.append(polar(math.hypot(tip_x, tip_y * stretch),
                              math.degrees(math.atan2(tip_y * stretch, tip_x)) + turn, center))
        # The round caps of short lines from the middle make the lobes.
        crust = defs.shape(f"crust{index}", svg.path("".join(
            svg.polygon_path([center, tip], closed=False) for tip in tips), "none"))
        breadth = 1.7 + 0.13 * radius
        content += (svg.use(crust, "translate(.4 .5)", stroke="#000", stroke_width=breadth + 1.6,
                            opacity=0.24)
                    + svg.use(crust, stroke=mix(paint, "#fbf6d8", 0.44), stroke_width=breadth + 1.5)
                    + svg.use(crust, stroke=mix(paint, INK, 0.16), stroke_width=breadth + 0.3)
                    + svg.use(crust, stroke=paint, stroke_width=breadth - 0.2))
        dots = ""
        for dot in range(dot_count):
            reach = 0.66 * radius * math.sqrt((dot + 0.5) / dot_count)
            dots += f"M{svg.numbers(polar(reach, 360 * GOLDEN_TURN * dot, center))}h.1"
        if dots:
            content += svg.path(dots, "none", stroke=mix(paint, INK, 0.5), stroke_width=1.1)
    return prop_image(content, defs.markup)


def stone_pile(unit: str, ground: str) -> str:
    """Round stones that somebody has piled up to mark a trail, from straight above: a ring of large
    ones, a lighter one in the middle on top of them, and a small one on that."""
    source, defs = prop_parts(unit)
    stone = muted(Ramp("#57534f", "#8b877f", "#d2cec2"), ground, 0.2)
    shapes = []
    for index in range(3):
        outline = defs.shape(f"o{index}", svg.path(svg.smooth_path(
            irregular_outline(source, (0, 0), 4.8, 3.8, 7, 0.2), tension=0.5), None, 1))
        body = mix(stone.mid, stone.light, (0, 0.08, 0.34)[index])
        shapes.append((outline, defs.shape(f"s{index}", (
            svg.use(outline, fill=mix(body, stone.shadow, 0.6), stroke=contour(ground, 0.75),
                    stroke_width=0.6)
            + svg.use(outline, "translate(-.3 -.4)scale(.86)", fill=body)
            + svg.use(outline, "translate(-.8 -1)scale(.5)", fill=mix(body, stone.light, 0.4))))))
    turn, content = source.uniform(0, 360), ""
    # Kind, place, size and height. Uneven steps around the middle, or the pile would look like a
    # flower.
    stones = [(kind, polar(reach, turn + degrees + source.uniform(-8, 8), MIDDLE), size, height)
              for kind, reach, degrees, size, height in (
                  (0, 10, 58, 0.5, 0.8), (1, 5.4, 0, 1.3, 1.3), (0, 5.8, 112, 1.2, 1.3),
                  (1, 6.4, 178, 0.84, 1.2), (0, 6.2, 252, 1.16, 1.3), (2, 1.4, 70, 1.14, 1.5),
                  (2, 1.8, 200, 0.62, 1.2))]
    for kind, place, size, height in stones:
        outline, body = shapes[kind]
        content += (svg.use(outline, svg.translate(place[0] + 0.6 * height, place[1] + 0.8 * height)
                            + svg.scale(round(size, 2)), fill="#000", opacity=0.36)
                    + svg.use(body, svg.translate(*place) + svg.scale(round(size, 2))))
    return prop_image(content, defs.markup)


def mountain_thistle(unit: str, ground: str) -> str:
    """A thistle without a stem: toothed leaves flat on the ground, and the flower in the middle."""
    source, defs = prop_parts(unit)
    paints = Ramp(mix(ground, "#24332f", 0.72), mix(ground, "#6d8a74", 0.66),
                  mix(ground, "#c4dab6", 0.7))
    leaf = ("M0-1L2.2-1.7 2.7-3 4.4-1.7 5.6-2.7 6.7-1.2 8.2-1.8 12 0 "
            "8.2 1.8 6.7 1.2 5.6 2.7 4.4 1.7 2.7 3 2.2 1.7 0 1z")
    leaves = leaf_rosette(source, defs, ground, leaf, "M2-.4L4.4-1.2 5.6-1.8 6.8-.8 11 0 2 .3z", paints,
                          10, 0.05)
    florets = "".join(twig(polar(0.8, 28 * index), polar(3.3 - 0.7 * (index % 2), 28 * index + 8), 1.1)
                      for index in range(13))
    flower = svg.group(svg.circle(0, 0, 2.3, mix(ground, "#4a3560", 0.75),
                                  stroke=contour(ground, 0.75), stroke_width=0.6)
                       + svg.path(florets, mix(ground, "#9a78b8", 0.7))
                       + svg.circle(-0.2, -0.3, 0.9, mix(ground, "#c4a6d8", 0.65)),
                       svg.translate(*MIDDLE))
    return prop_image(leaves + flower, defs.markup)


# --- Flat things on the scree -------------------------------------------------------------------

def raven_feather(unit: str, ground: str) -> str:
    """One feather, its vane split in two places."""
    source, defs = prop_parts(unit)
    vane = Ramp(mix(ground, "#0d0b14", 0.7), mix(ground, "#8f95ac", 0.68),
                mix(ground, "#d6dae6", 0.76))
    upper = "M-8 0C-6.6-2.6-3-3.6 1-3.5L2.2-2.3 3.4-3.4C7-3 10-1.6 12 .4 8 .5-4 .3-8 0z"
    lower = "M-8 0C-6 2.2-3.4 2.9-2 2.8L-1 1.6.6 2.9C5 2.8 9.6 2 12 .4 8 .5-4 .3-8 0z"
    barbs = "".join(f"M{svg.number(start_x)}-.1l2-2.5M{svg.number(start_x)} .4l1.8 1.9"
                    for start_x in (-5.6, -3.4, 0.2, 2.6, 5, 7.2))
    turned = flat_place((17, 18), source.uniform(-40, -24), 0.98)
    content = (svg.path(upper + lower, "#000", opacity=0.24, transform=svg.translate(0.5, 0.7) + turned)
               + svg.group(svg.path(upper, vane.mid, stroke=vane.shadow, stroke_width=0.55)
                           + svg.path(lower, mix(vane.mid, vane.shadow, 0.45), stroke=vane.shadow,
                                      stroke_width=0.55)
                           + svg.path(barbs, "none", stroke=vane.shadow, stroke_width=0.3, opacity=0.7)
                           + svg.path("M-12-.5Q-4 .3 11 .4", "none", stroke=vane.light,
                                      stroke_width=0.7), turned))
    return prop_image(content, defs.markup)


def slate_shards(unit: str, ground: str) -> str:
    """A small heap of slate shards. The one on top shows a pale fresh face."""
    source, defs = prop_parts(unit)
    slate = Ramp(mix(ground, "#08060c", 0.6), mix(ground, "#8b8fa0", 0.42), mix(ground, "#d4d6e0", 0.55))
    content, turn = "", source.uniform(0, 360)
    # Distance, direction, half the length and how pale the face is.
    for index, (reach, degrees, size, paleness) in enumerate((
            (6.4, 0, 5.4, 0), (5.8, 128, 6, 0.16), (6.2, 238, 5, 0.05), (1, 40, 5.6, 0.6),
            (11, 62, 1.8, 0.3), (10.6, 186, 1.3, 0.1))):
        lean, (center_x, center_y) = source.uniform(0, 180), polar(reach, turn + degrees, MIDDLE)
        outline = [polar(math.hypot(*corner), math.degrees(math.atan2(corner[1], corner[0])) + lean)
                   for corner in irregular_outline(source, (0, 0), size, 0.66 * size, 6, 0.28)]
        shape = defs.shape(f"shard{index}", svg.polygon(outline, None))
        content += (svg.use(shape, svg.translate(center_x + 0.7, center_y + 0.9), fill="#000",
                            opacity=0.42)
                    + svg.use(shape, svg.translate(center_x, center_y), fill=slate.light,
                              stroke=slate.shadow, stroke_width=1, paint_order="stroke")
                    + svg.use(shape, svg.translate(center_x + 0.07 * size, center_y + 0.09 * size)
                              + svg.scale(0.88), fill=mix(slate.mid, "#c4c0be", paleness)))
    return prop_image(content, defs.markup)
