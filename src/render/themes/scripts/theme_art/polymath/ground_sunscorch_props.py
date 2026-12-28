"""Props of the Sunscorch Coast: shells, animals, driftwood, stones and plants. The painters take the
unit name for their ids and the fill of the surface."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, mix
from ..images import prop_image
from ..outline import irregular_outline, polar, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from . import palette
from .ground_brushes import (CAST_SHADOW_OPACITY, INK, MIDDLE, cast_offset, contour, flat_place,
                             grass_blades, leaf_rosette, light_share, muted, prop_parts)


# --- Shells -------------------------------------------------------------------------------------

WHORL_GROWTH = 3.1


def spiral_point(outer_radius: float, turn: float, share: float = 1) -> Point:
    """On a logarithmic spiral that ends at `outer_radius` after `turn` 0. Earlier turns are
    negative."""
    return polar(outer_radius * share * WHORL_GROWTH ** turn, 360 * turn)


def spiral_shell(unit: str, ground: str) -> str:
    """A nautilus that lies on its side: each whorl three times as wide as the last."""
    source, defs = prop_parts(unit)
    shell = muted(Ramp(palette.IVORY.shadow, palette.IVORY.mid, palette.IVORY.light), ground, 0.2)
    stripe = mix(palette.COPPER.shadow, ground, 0.25)
    reach, heading = 10.6, round(source.uniform(0, 360))
    outline = [spiral_point(reach, -index / 14) for index in range(15)]
    lip = [(outline[-1][0] * 1.15, outline[-1][1] - 0.6), (outline[0][0] * 0.72, -1.1)]
    body = defs.shape("body", svg.path(svg.smooth_path([*outline, *lip]), None))
    ribs = ""
    for index in range(10):
        turn = -0.05 - index * 0.068
        inner, bend, outer = (spiral_point(reach, turn - back, share)
                              for back, share in ((0.03, 0.4), (0.012, 0.72), (0, 0.985)))
        ribs += svg.polygon_path(tapered_stroke([inner, bend, outer],
                                                [0.1, 0.75, 1.5 if index % 2 else 1]))
    seam = svg.smooth_path([spiral_point(reach, -1 - index / 9) for index in range(17)], closed=False)
    inner_light = svg.smooth_path([spiral_point(reach, -0.97 - index / 9, 1.22) for index in range(11)],
                                  closed=False)
    # The light stays in the north-west while the shell lies at any angle.
    light_x, light_y = polar(5, 225 - heading)
    paint = defs.radial("shell", (-1.6 + light_x, light_y), 13,
                        ((0, shell.light), (0.5, shell.mid), (1, shell.shadow)))
    turned = [polar(math.hypot(*point), math.degrees(math.atan2(point[1], point[0])) + heading)
              for point in outline]
    middle_x, middle_y = ((min(values) + max(values)) / 2 for values in zip(*turned))
    place_x, place_y = 17.7 - middle_x, 17.6 - middle_y
    content = (svg.use(body, svg.translate(place_x + 0.9, place_y + 1.2) + svg.rotate(heading),
                       fill="#000", opacity=CAST_SHADOW_OPACITY)
               + svg.group(svg.use(body, fill=paint, stroke=contour(ground), stroke_width=0.7)
                           + svg.path(ribs, stripe, opacity=0.72)
                           + svg.path(inner_light, "none", stroke=shell.light, stroke_width=0.6,
                                      opacity=0.6)
                           + svg.path(seam, "none", stroke=mix(shell.shadow, INK, 0.35),
                                      stroke_width=0.55),
                           svg.translate(place_x, place_y) + svg.rotate(heading)))
    return prop_image(content, defs.markup)


def layered_stone(source: random.Random, defs: UnitDefs, name: str, center: Point, radius_x: float,
                  radius_y: float, turn: float, stone: Ramp, ground: str, height: float) -> str:
    """A worn stone in three tones: its dark side, the body, and the top, which lies toward the light."""
    outline = [polar(math.hypot(*point), math.degrees(math.atan2(point[1], point[0])) + turn)
               for point in irregular_outline(source, (0, 0), radius_x, radius_y, 7, 0.2)]
    shape = defs.shape(name, svg.path(svg.smooth_path(outline, tension=0.36), None))
    place, reach = svg.translate(*center), min(radius_x, radius_y)
    return (svg.use(shape, svg.translate(center[0] + 0.6 * height, center[1] + 0.8 * height),
                    fill="#000", opacity=CAST_SHADOW_OPACITY)
            + svg.use(shape, place, fill=stone.shadow, stroke=contour(ground), stroke_width=0.7)
            + svg.use(shape, svg.translate(center[0] - 0.07 * reach, center[1] - 0.1 * reach)
                      + svg.scale(0.87), fill=stone.mid)
            + svg.use(shape, svg.translate(center[0] - 0.17 * reach, center[1] - 0.22 * reach)
                      + svg.scale(0.56), fill=stone.light))


def slab_ramp(ground: str) -> Ramp:
    """Bedrock that lies on this ground, a little paler than it."""
    return muted(Ramp("#5c5048", "#94867a", "#c8b9a4"), ground, 0.42)


def ammonite(stone: Ramp, center: Point, radius: float, heading: float) -> str:
    """A fossil that lies flat in its stone: whorls of nearly the same width, with strong ribs."""
    shell, groove = mix(stone.mid, "#6e3f28", 0.6), mix(stone.shadow, "#2e1c16", 0.55)
    ribs = ""
    for index in range(26):
        degrees, outer = 25 * index, 5.9 - 0.13 * index
        ribs += svg.polygon_path([polar(outer - 0.3, degrees), polar(outer - 1.3, degrees + 8)],
                                 closed=False)
    spiral = svg.smooth_path([polar(5.9 - 0.156 * index, 30 * index) for index in range(33)], False)
    return svg.group(svg.circle(0, 0, 6.3, mix(stone.mid, stone.shadow, 0.6))
                     + svg.circle(0, 0, 5.8, shell)
                     + svg.path(ribs, "none", stroke=mix(shell, stone.light, 0.7), stroke_width=0.8)
                     + svg.path(spiral, "none", stroke=groove, stroke_width=0.6),
                     flat_place(center, heading, radius / 6.3))


def broken_slab(source: random.Random, corners: Sequence[Point], turn: float) -> list[Point]:
    """The outline of a slab around the origin."""
    return [polar(math.hypot(*corner) * source.uniform(0.93, 1.03),
                  math.degrees(math.atan2(corner[1], corner[0])) + turn) for corner in corners]


def fossil_slab(unit: str, ground: str) -> str:
    """An ammonite in a broken slab of bedrock."""
    (source, defs), stone = prop_parts(unit), slab_ramp(ground)
    turn = source.uniform(-30, 40)
    slab = broken_slab(source, (
        (-11.6, -1.6), (-9.2, -7), (-3, -8.6), (0.6, -7.2), (7.4, -8), (10.8, -3.4), (9.6, 0.6),
        (11.6, 4.4), (6, 7.6), (2.4, 6.4), (-3.6, 8.8), (-8.8, 5.4)), turn)
    chip = irregular_outline(source, polar(12.4, turn + 62), 1.7, 1.3, 5, 0.3)
    content = (flat_stone(defs, slab, stone, ground)
               + svg.polygon(chip, stone.mid, stroke=contour(ground), stroke_width=0.6)
               + ammonite(stone, polar(2.6, turn + 170), 6.3, source.randrange(360)))
    return prop_image(svg.group(content, svg.translate(17.8, 17.6) + svg.scale(0.92)), defs.markup)


def broken_fossil(unit: str, ground: str) -> str:
    """Half an ammonite: the slab has broken right through it, and the other half is gone."""
    (source, defs), stone = prop_parts(unit), slab_ramp(ground)
    turn = 196
    slab = broken_slab(source, (
        (-6.6, -9), (-1, -10.4), (4.6, -8.6), (7.8, -3.2), (6.6, 2.6), (7.4, 6.4), (2.6, 10),
        (-4.4, 9.2), (-3.2, 5.4), (-4.8, 2), (-3.4, -1.6), (-5.2, -5)), turn)
    chips = "".join(
        svg.polygon(irregular_outline(source, polar(reach, turn + degrees), size, size * 0.7, 5, 0.3),
                    stone.mid, stroke=contour(ground), stroke_width=0.6)
        for reach, degrees, size in ((8.4, 172, 1.7), (9.6, 200, 1)))
    inner_edge = [(0.95 * point_x, 0.95 * point_y) for point_x, point_y in slab]
    content = (flat_stone(defs, slab, stone, ground) + chips
               + svg.group(ammonite(stone, polar(3.6, turn + 176), 7, 140), None,
                           clip_path=defs.clip("inside", svg.polygon(inner_edge, None))))
    return prop_image(svg.group(content, svg.translate(16.4, 17.4)), defs.markup)


def fossil_pair(unit: str, ground: str) -> str:
    """Two small ammonites side by side in a long slab."""
    (source, defs), stone = prop_parts(unit), slab_ramp(ground)
    turn = 128
    slab = broken_slab(source, (
        (-12.6, -2.4), (-8, -5), (-2.4, -4.2), (3, -5.6), (9.4, -4.4), (12.4, 0.4), (9.6, 4.4),
        (3.4, 4), (-2, 5.4), (-8.8, 4.2)), turn)
    content = (flat_stone(defs, slab, stone, ground)
               + ammonite(stone, polar(5.6, turn + 178), 3.9, source.randrange(360))
               + ammonite(stone, polar(4.6, turn - 3), 2.9, source.randrange(360)))
    return prop_image(svg.group(content, svg.translate(17.6, 17.4)), defs.markup)


def flat_stone(defs: UnitDefs, outline: Sequence[Point], ramp: Ramp, ground: str) -> str:
    """A plate that lies on the ground, with its cast shadow, its contour and two bright edges."""
    shape = defs.shape("slab", svg.polygon(outline, None))
    return (svg.use(shape, cast_offset(1.1), fill="#000", opacity=CAST_SHADOW_OPACITY)
            + svg.use(shape, fill=ramp.light, stroke=contour(ground, 0.52), stroke_width=1.1,
                      paint_order="stroke")
            + svg.use(shape, "translate(.4 .5)scale(.94)", fill=ramp.mid))


def fan_shells(unit: str, ground: str) -> str:
    """Three ribbed shells, opened by the birds and left."""
    source, defs = prop_parts(unit)
    shell = muted(Ramp(palette.COPPER.shadow, mix(palette.COPPER.light, palette.IVORY.mid, 0.5),
                       palette.IVORY.light), ground, 0.2)
    lobe_count = 7
    rim = [polar(7.3, -90 + (index - (lobe_count - 1) / 2) * 21) for index in range(lobe_count)]
    outline = "M-1.7.9L-1.5-.4"
    for point_x, point_y in rim:
        angle = math.degrees(math.atan2(point_y, point_x))
        first, second = polar(7, angle - 10.5), polar(7, angle + 10.5)
        outline += f"L{svg.numbers(first)}Q{svg.numbers((*polar(8.9, angle), *second))}"
    outline += "L1.5-.4L1.7.9Q0 2-1.7.9Z"
    base = defs.shape("base", svg.path(outline, None))
    paint = defs.radial("fan", (0, 0), 8, ((0, shell.mid), (0.45, shell.shadow), (0.7, shell.light),
                                           (1, shell.mid)))
    grooves = "".join(svg.polygon_path([polar(reach, -90 + (index - 2.5) * 21) for reach in (1.6, 6.9)],
                                       closed=False)
                      for index in range(6))
    fan = defs.shape("fan-shell", (
        svg.use(base, fill=paint, stroke=contour(ground), stroke_width=0.6)
        + svg.path(grooves, "none", stroke=shell.shadow, stroke_width=0.5)
        + svg.path("M-4.6-3.6Q0-6 4.6-3.6", "none", stroke=shell.shadow, stroke_width=0.4,
                   opacity=0.6)))
    content, arrangement = "", source.uniform(0, 360)
    for index, size in enumerate((0.94, 0.76, 0.6)):
        center = polar((5.2, 6.4, 7.4)[index],
                       arrangement + 122 * index + source.uniform(-12, 12), MIDDLE)
        turn = source.uniform(0, 360)
        content += svg.use(base, flat_place((center[0] + 0.7, center[1] + 0.95), turn, size),
                           fill="#000", opacity=CAST_SHADOW_OPACITY)
        content += svg.use(fan, flat_place(center, turn, size))
    return prop_image(content, defs.markup)


def sand_dollars(unit: str, ground: str) -> str:
    """One whole sand dollar and one that broke, both half full of sand."""
    source, defs = prop_parts(unit)
    crust = muted(palette.IVORY, ground, 0.3)
    disc = defs.shape("disc",
                      svg.path(svg.smooth_path(irregular_outline(source, (0, 0), 6.7, 6.5, 10, 0.07)),
                               None))
    paint = defs.lit_dome("dollar", crust, (0, 0), 7.4)
    ray = defs.shape("ray", (
        svg.path("M0-.7C-1.1-1.7-1.2-3.4 0-4.4 1.2-3.4 1.1-1.7 0-.7z", "none", stroke=crust.shadow,
                 stroke_width=0.45)
        + svg.path("M2.9-4l.6-.8", "none", stroke=contour(ground, 0.5), stroke_width=0.8)))
    turn = round(source.uniform(0, 72))
    rays = "".join(svg.use(ray, svg.rotate(72 * index)) for index in range(5))
    whole = defs.shape("whole", (
        svg.use(disc, fill=paint, stroke=contour(ground, 0.55), stroke_width=0.6)
        + svg.group(rays, svg.rotate(turn))))
    broken_edge = [(-7.4, 1.2), (-4, -0.6), (-1.8, 1), (0.6, -0.4), (3, 1.4), (7.4, 0.2)]
    half = defs.clip("half", svg.polygon([(-9, -9), (9, -9), *reversed(broken_edge)], None))
    first, second = (14.6, 15.6), (23.4, 23.2)
    piece = (svg.use(whole, clip_path=half)
             + svg.polyline(broken_edge[1:5], contour(ground, 0.55), 0.7))
    content = (svg.use(disc, svg.translate(first[0] + 0.7, first[1] + 0.9), fill="#000",
                       opacity=CAST_SHADOW_OPACITY)
               + svg.use(whole, svg.translate(*first))
               + svg.group(piece, flat_place(second, 152, 0.8)))
    return prop_image(content, defs.markup)


# --- Animals and driftwood ----------------------------------------------------------------------

def starfish(unit: str, ground: str) -> str:
    """Five arms with round tips, each bent its own way."""
    source, defs = prop_parts(unit)
    skin = muted(Ramp("#7c3f2c", "#b86a4a", "#e0a27c"), ground, 0.2)
    turn, outline, ridges, bumps = source.uniform(0, 72), "", "", ""
    for index in range(5):
        degrees = turn + 72 * index + source.uniform(-7, 7)
        length, curl = source.uniform(8.6, 10.2), source.choice((-1, 1)) * source.uniform(12, 30)
        line = [(0.0, 0.0), polar(length * 0.34, degrees)]
        line.append(polar(length * 0.34, degrees + curl * 0.4, line[1]))
        line.append(polar(length * 0.34, degrees + curl, line[2]))
        # The half circle at the end of the outline is the round tip.
        tip_radius = 1.05
        first, last = (polar(tip_radius, degrees + curl + side, line[3]) for side in (90, -90))
        outline += (svg.smooth_path(tapered_stroke(line, [5, 4, 3, 2 * tip_radius]))
                    + f"M{svg.numbers(first)}A{tip_radius} {tip_radius} 0 0 0 {svg.numbers(last)}Z")
        ridges += svg.smooth_path([*line[:3], polar(1.2, degrees + curl, line[2])], closed=False)
        for share in (1, 1.9):
            start, end = line[int(share)], line[int(share) + 1]
            for offset in (-1, 1):
                along = [own + (other - own) * (share % 1) for own, other in zip(start, end)]
                bump = polar(offset * (1.75 - 0.48 * share), degrees + curl * share / 3 + 90, along)
                bumps += f"M{svg.numbers(bump, 1)}h.01"
    body = defs.shape("body", svg.path(outline, None))
    ridge = defs.shape("ridge", svg.path(ridges, "none"))
    content = (svg.use(body, "translate(.7 .9)", fill="#000", opacity=CAST_SHADOW_OPACITY)
               + svg.use(body, fill=skin.mid, stroke=contour(ground), stroke_width=1.3,
                         paint_order="stroke")
               + svg.use(ridge, stroke=mix(skin.mid, skin.shadow, 0.5), stroke_width=1.5)
               + svg.use(ridge, svg.translate(-0.3, -0.4), stroke=skin.light, stroke_width=0.6)
               + svg.path(bumps, "none", stroke=skin.light, stroke_width=0.6))
    return prop_image(svg.group(content, svg.translate(*MIDDLE)), defs.markup)


def driftwood_branch(ground: str, wood: Ramp, line: list[Point], widths: list[float],
                     height: float) -> str:
    """A bleached branch with a few long cracks in its grain."""
    outline = svg.smooth_path(tapered_stroke(line, widths), tension=0.8)
    grain, light_grain = "", ""
    for share, first, last in ((0.28, 0, 3), (-0.25, 1, 4), (0.02, 2, 5)):
        points = line[first:last]
        if len(points) < 2:
            continue
        shifted = tapered_stroke(points, [abs(share) * 2 * width for width in widths[first:last]])
        grain += svg.smooth_path(shifted[:len(points)] if share > 0 else shifted[len(points):],
                                 closed=False)
    for index in range(len(line) - 1):
        start, end = line[index], line[index + 1]
        degrees = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
        side = 1 if light_share(degrees + 90) > 0 else -1
        near, far = (polar(side * widths[place] * 0.27, degrees + 90, line[place])
                     for place in (index, index + 1))
        light_grain += svg.polygon_path([near, far], closed=False)
    return (svg.path(outline, "#000", opacity=CAST_SHADOW_OPACITY, transform=cast_offset(height))
            + svg.path(outline, wood.mid, stroke=contour(ground), stroke_width=0.7)
            + svg.path(light_grain, "none", stroke=wood.light, stroke_width=0.8)
            + svg.path(grain, "none", stroke=wood.shadow, stroke_width=0.35))


def driftwood_angle(unit: str, ground: str) -> str:
    """Two bleached branches that enclose an angle. Somebody has drawn its arc into the sand, with
    marks like those of a protractor."""
    source, defs = prop_parts(unit)
    wood = muted(Ramp("#6f6454", "#a99c86", "#d6ccb8"), ground, 0.22)
    heading, opening, radius = source.uniform(-12, 2), source.uniform(48, 66), 9.4
    vertex = (9.6, 24)
    first, last = polar(radius, heading, vertex), polar(radius, heading - opening, vertex)
    scale = f"M{svg.numbers(first)}A{radius} {radius} 0 0 0 {svg.numbers(last)}"
    marks = "".join(
        svg.polygon_path([polar(radius + reach, heading - opening * step / 8, vertex)
                          for reach in (0.6, 2.8 if step == 4 else 1.8)], closed=False)
        for step in range(1, 8))
    content = (svg.path(scale, "none", stroke=mix(ground, "#fff1c8", 0.4), stroke_width=0.7,
                        transform=svg.translate(0.35, 0.45))
               + svg.path(scale, "none", stroke=mix(ground, INK, 0.45), stroke_width=0.65)
               + svg.path(marks, "none", stroke=mix(ground, INK, 0.4), stroke_width=0.4))
    for degrees, length, height, widths in ((heading, 19.4, 1.1, (1.7, 2.7, 2.3, 2.1, 1.1)),
                                            (heading - opening, 17.2, 1.8, (1.2, 2.3, 1.9, 1.6, 0.7))):
        line = [polar(length * (index / 4) - 2.2, degrees, vertex) for index in range(5)]
        line = [polar(source.uniform(-0.55, 0.55), degrees + 90, point) for point in line]
        content += driftwood_branch(ground, wood, line, list(widths), height)
    return prop_image(content, defs.markup)


# --- Stones and plants --------------------------------------------------------------------------

def cracked_boulder(unit: str, ground: str) -> str:
    """A boulder that the wind has rounded, with a crack from the last frost."""
    source, defs = prop_parts(unit)
    stone = muted(Ramp("#5a5048", "#8d8172", "#bcae97"), ground, 0.24)
    turn = source.uniform(0, 180)
    content = layered_stone(source, defs, "boulder", (17.6, 17), 9.8, 7.8, turn, stone, ground, 1.8)
    crack = [polar(7.4, 338, (18, 16.8)), (21, 15.8), (19.2, 17)]
    branch = [crack[1], (20.2, 18.8)]
    content += svg.path(svg.polygon_path(tapered_stroke(crack, [0.9, 0.7, 0.1]))
                        + svg.polygon_path(tapered_stroke(branch, [0.7, 0.1])),
                        mix(stone.shadow, INK, 0.3))
    pebble = polar(11, source.uniform(20, 44), (17, 17.6))
    content += layered_stone(source, defs, "pebble", pebble, 2.2, 1.7, turn, stone, ground, 0.7)
    return prop_image(content, defs.markup)


def compass_grass(unit: str, ground: str) -> str:
    """Marram grass in a steady wind from the north-west. Its longest blades have scratched an arc
    into the sand, as a pair of compasses would."""
    source, defs = prop_parts(unit)
    radius, first, last = 12.2, source.uniform(-14, 4), source.uniform(92, 112)
    groove = (f"M{svg.numbers(polar(radius, first), 1)}A{radius} {radius} 0 0 1 "
              f"{svg.numbers(polar(radius, last), 1)}")
    paints = Ramp(mix(ground, "#39401f", 0.76), mix(ground, "#7f8240", 0.76),
                  mix(ground, "#d2c97e", 0.78))
    tuft = grass_blades(source, defs, "tuft", 22, 12, paints, 45)
    content = (svg.path(groove, "none", stroke=mix(ground, "#fff1c8", 0.22), stroke_width=0.7,
                        transform=svg.translate(0.4, 0.5))
               + svg.path(groove, "none", stroke=mix(ground, INK, 0.32), stroke_width=0.55)
               + svg.group(svg.use(tuft), "translate(.8 1.1)", opacity=CAST_SHADOW_OPACITY)
               + svg.group(svg.use(tuft), None, stroke=contour(ground, 0.7), stroke_width=0.6,
                           paint_order="stroke"))
    return prop_image(svg.group(content, "translate(16.2 16.2)"), defs.markup)


def pebble_sundial(unit: str, ground: str) -> str:
    """A stick that somebody has put upright into the ground. Its shadow points at one of the pebbles
    that lie around it in an arc."""
    source, defs = prop_parts(unit)
    stone = muted(Ramp("#5f574e", "#a0968a", "#d2c8b6"), ground, 0.22)
    foot, shadows, pebbles = (13.4, 13), "", ""
    outline = defs.shape("outline", svg.path(svg.smooth_path(
        irregular_outline(source, (0, 0), 1.9, 1.6, 7, 0.2)), None))
    pebble = defs.shape("pebble", (
        svg.use(outline, fill=stone.mid, stroke=contour(ground), stroke_width=0.6)
        + svg.use(outline, "translate(-.25 -.35)scale(.5)", fill=stone.light)))
    for index in range(7):
        place = polar(11.1 + source.uniform(-0.2, 0.2),
                      53 + 27 * (index - 3) + source.uniform(-1, 1), foot)
        shape = svg.rotate(source.randrange(-40, 40)) + svg.scale(1.3 if index == 3 else 0.8)
        shadows += svg.use(outline, svg.translate(place[0] + 0.5, place[1] + 0.7) + shape)
        pebbles += svg.use(pebble, svg.translate(*place) + shape)
    shadow = tapered_stroke([foot, polar(5, 52, foot), polar(9.6, 53, foot)], [1.7, 1.4, 0.7])
    wood = muted(palette.WALNUT, ground, 0.1)
    end = polar(4.6, 208, foot)
    stick = svg.polygon_path(tapered_stroke([polar(0.4, 28, foot), polar(2.6, 212, foot), end],
                                            [1.4, 1.6, 2]))
    content = (svg.polygon(shadow, "#000", opacity=0.4)
               + svg.group(shadows, None, opacity=CAST_SHADOW_OPACITY) + pebbles
               + svg.path(stick, wood.mid, stroke=contour(ground), stroke_width=1.2,
                          paint_order="stroke")
               + svg.ellipse(*end, 0.8, 1, mix(wood.light, palette.IVORY.mid, 0.5),
                             stroke=wood.shadow, stroke_width=0.35, transform=svg.rotate(28, *end)))
    return prop_image(content, defs.markup)


def agave_rosette(unit: str, ground: str) -> str:
    """Thick pointed leaves, each a golden turn from the last."""
    source, defs = prop_parts(unit)
    paints = Ramp(mix(ground, "#1c3b38", 0.7), mix(ground, "#6d9484", 0.64),
                  mix(ground, "#cfe4c4", 0.7))
    leaf = "M0-1.4C3-2.9 7.4-2.4 12 0 7.4 2.4 3 2.9 0 1.4z"
    leaves = leaf_rosette(source, defs, ground, leaf, "M1.5-.9Q6.4-2 11 0 6 .4 1.5.2z", paints, 14,
                          0.052)
    return prop_image(leaves, defs.markup)


# --- Flat things on the tidal path --------------------------------------------------------------

def gull_tracks(unit: str, ground: str) -> str:
    """Webbed prints of a gull that walked across. A film of water stands in them and mirrors the
    sky."""
    source, defs = prop_parts(unit)
    toes = "M0 0L-4.8-2.2M0 0L-5.6.1M0 0L-4.7 2.4M0 0L1.3-.1"
    web = "M0 0L-4.6-2.1Q-3.4-1-5 .1-3.4 1-4.5 2.3z"
    heading = round(source.uniform(-38, -24))
    # All prints point nearly the same way, so the shaded edge of each may turn with it.
    shade_x, shade_y = polar(0.6, 233 - heading - 180)
    step = defs.shape("print", (
        svg.path(web + toes, "none", stroke=mix(ground, "#050b10", 0.7), stroke_width=1.1,
                 transform=svg.translate(shade_x, shade_y))
        + svg.path(web, mix(ground, "#8fb0b4", 0.34))
        + svg.path(toes, "none", stroke=mix(ground, "#c4d8d4", 0.58), stroke_width=0.85)))
    content = ""
    for index in range(5):
        center = polar(2.5 if index % 2 else -2.5, heading + 90,
                       polar(-6.6 + index * 3.5, heading, MIDDLE))
        content += svg.use(step, svg.translate(*center)
                           + svg.rotate(round(heading + 180 + source.uniform(-6, 6)
                                              + (6 if index % 2 else -6))) + "scale(.88)")
    return prop_image(content, defs.markup)


def seaweed_strand(unit: str, ground: str) -> str:
    """A flat strand of bladder wrack that forks and forks again."""
    source, defs = prop_parts(unit)
    weed = Ramp(mix(ground, "#0c1408", 0.75), "#6f7540", "#abaa6c")
    lines, bladders = "", ""

    def grow(start: Point, degrees: float, length: float, depth: int) -> None:
        nonlocal lines, bladders
        middle = polar(length * 0.5, degrees + source.uniform(-16, 16), start)
        end = polar(length * 0.55, degrees, middle)
        lines += svg.smooth_path([start, middle, end], closed=False)
        if depth in (1, 2):
            bladders += f"M{svg.numbers(middle)}h.01"
        for side in (-1, 1) if depth else ():
            grow(end, degrees + side * source.uniform(20, 36), length * source.uniform(0.66, 0.86),
                 depth - 1)

    grow((8.6, 24.2), -34, 7.2, 3)
    strand = defs.shape("strand", svg.path(lines, "none"))
    content = (svg.use(strand, "translate(.5 .7)", stroke="#000", stroke_width=2.6, opacity=0.35)
               + svg.use(strand, stroke=weed.shadow, stroke_width=3)
               + svg.use(strand, stroke=mix(weed.mid, weed.light, 0.45), stroke_width=2)
               + svg.use(strand, "translate(.2 .3)", stroke=weed.mid, stroke_width=1.5)
               + svg.path(bladders, "none", stroke=weed.shadow, stroke_width=2.4)
               + svg.path(bladders, "none", stroke=weed.light, stroke_width=1.4))
    return prop_image(content, defs.markup)
