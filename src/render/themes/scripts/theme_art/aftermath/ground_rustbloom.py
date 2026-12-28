"""Ground of the Rustbloom Wastes: dry clay, old furrows, peeling rust and iron crust around a road of
oiled cinders."""

from __future__ import annotations

import math
import random
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..images import DETAIL_SIZE, detail_image, prop_image
from ..outline import irregular_outline, polar, regular_polygon, seeded_random, tapered_stroke
from ..shading import UnitDefs, painted_shadow
from ..svg import Point
from . import palette
from .ground_marks import (CENTER, INK, PROP_LINE_WIDTH, WORLD, Noise, Outline, grit, noise_areas,
                           outline_path, outline_paths, periodic_cells, periodic_noise, plate_bevel,
                           prop_line, random_places, region_record, sculpted, shifted, soft_patches,
                           soft_tone, spaced_centers, turned, without_flat_corners, wrapped_marks,
                           wrapped_offsets, wrapped_plate)


def cracked_clay(fill: str, unit: str) -> str:
    """Dry clay: plates of very different size. The cracks open in some areas and close under blown
    dust in others."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, palette.RUST.shadow, 0.55), mix(fill, palette.BONE.light, 0.75)
    dryness = periodic_noise(source, 2)
    centers = spaced_centers(source, 60, lambda point_x, point_y: 17 + 9 * dryness(point_x, point_y))
    cells = periodic_cells(centers)
    cracks, dark_plates, light_plates = [], [], []

    def crack_between(start: Point, end: Point) -> Outline | None:
        """Wide at the junctions, narrow between them, and it runs out where the clay is moist."""
        openings = (dryness(*start) + 0.45, dryness(*end) + 0.45)
        if max(openings) <= 0:
            return None
        delta_x, delta_y = end[0] - start[0], end[1] - start[1]
        length = math.hypot(delta_x, delta_y)
        step_count = max(2, round(length / 4.5))
        line, widths = [], []
        for step in range(step_count + 1):
            share = step / step_count
            opening = openings[0] + (openings[1] - openings[0]) * share
            if opening <= 0:
                continue
            bend = 0 if step in (0, step_count) else source.uniform(-0.9, 0.9) / length
            line.append((start[0] + delta_x * share - delta_y * bend,
                         start[1] + delta_y * share + delta_x * bend))
            widths.append(min(1.25, 0.25 + 0.8 * opening) * (1 - 0.35 * math.sin(math.pi * share)))
        return tapered_stroke(line, widths) if len(line) > 1 else None

    for index, cell in enumerate(cells):
        corners = [corner for corner, _neighbor in cell]
        middle_x = sum(corner[0] for corner in corners) / len(corners)
        middle_y = sum(corner[1] for corner in corners) / len(corners)
        shade = source.random()
        if shade < 0.55:
            (dark_plates if shade < 0.28 else light_plates).append(
                [(middle_x + (point_x - middle_x) * 0.93, middle_y + (point_y - middle_y) * 0.93)
                 for point_x, point_y in corners])
        for position, (start, neighbor) in enumerate(cell):
            # Two cells share each edge, and one of them draws it.
            if index <= neighbor:
                crack = crack_between(start, cell[(position + 1) % len(cell)][0])
                if crack:
                    cracks.append(without_flat_corners(crack, 0.18))
    pebbles = grit(source, 60, periodic_noise(source, 3), (0.4, 1.1), 0.35)
    dust = random_places(source, 9, 38, (16, 34))
    content = (svg.path(wrapped_marks(dark_plates, True), dark, opacity=0.1)
               + svg.path(wrapped_marks(light_plates, True), light, opacity=0.22)
               + sculpted(defs, "cracks", wrapped_marks(cracks), dark, light, 0.5, 0.4, 0.6)
               + soft_patches(defs, "dust", mix(fill, light, 0.4), 0.8, dust)
               + sculpted(defs, "pebbles", wrapped_marks(pebbles), light, dark, 0.3, 0.6))
    return detail_image(content, defs.markup)


def tilled_soil(fill: str, unit: str) -> str:
    """An old field that wind and rain took back: patches of slanting furrows that bend and break
    off, with clods along their ridges and bare soil between the patches."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, palette.RUST.shadow, 0.6), mix(fill, palette.CANVAS.light, 0.75)
    clod = mix(fill, light, 0.35)
    slope, kept = periodic_noise(source, 1, 4), periodic_noise(source, 3, 8)
    crumble = periodic_noise(source, 22, 14)
    # A furrow that leaves at the right edge enters again at the left, `rows_per_width` rows on.
    row_count, rows_per_width, step_length = 13, 6, 7.5
    spacing, step_count = DETAIL_SIZE / row_count, round(DETAIL_SIZE / step_length)

    def row_point(row: float, point_x: float) -> Point:
        point_y = (row + point_x * rows_per_width / DETAIL_SIZE) * spacing
        return point_x, point_y + 9 * slope(point_x, point_y)

    furrows = []
    for row in range(row_count):
        first = source.randrange(6)
        while first < step_count:
            length = source.randint(4, 10)
            line, widths = [], []
            for step in range(first, first + length):
                point_x, point_y = row_point(row, step * step_length)
                depth = min(1, 0.6 + 1.5 * kept(point_x, point_y))
                if depth > 0:
                    line.append((point_x, point_y + 1.1 * crumble(point_x, point_y)))
                    widths.append((1.8 + 3.2 * depth) * (1 + 0.5 * crumble(point_y, point_x)))
            first += length + source.choice((0, 0, 1, 2))
            if len(line) > 3:
                widths = [0.3, widths[1] * 0.8, *widths[2:-2], widths[-2] * 0.8, 0.3]
                furrows.append(tapered_stroke(line, widths))
    crumbs, clods = [], []
    for center in spaced_centers(source, 150, 9):
        if kept(*center) + source.uniform(-0.3, 0.6) < -0.05:
            continue
        radius = 0.7 + 2.3 * source.random() ** 2.4
        corner_count = 5 if radius < 2 else 7
        flat = irregular_outline(source, (0, 0), radius * 1.2, radius * 0.8, corner_count, 0.35)
        (clods if radius > 1.5 else crumbs).append(turned(flat, center, source.uniform(0, math.pi)))
    content = (soft_patches(defs, "damp", dark, 0.16, random_places(source, 7, 45, (24, 44)))
               + sculpted(defs, "furrows", wrapped_marks(furrows, True), dark, light, 0.36, 0.26, 1.6)
               + sculpted(defs, "crumbs", wrapped_marks(crumbs), light, dark, 0.35, 0.35, 0.5)
               + sculpted(defs, "clods", wrapped_marks(clods, True), clod, dark, 0.4, 0.85, 0.8))
    return detail_image(content, defs.markup)


def rust_scale(fill: str, unit: str) -> str:
    """Ground under a crust of rust that peels: wide sheets with ragged edges, bare orange earth
    where they broke away, and loose scales in between."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, palette.RUST.shadow, 0.85), mix(fill, palette.COPPER.light, 0.55)
    orange = mix(fill, palette.COPPER.mid, 0.75)
    broad, ragged = periodic_noise(source, 5, 14), periodic_noise(source, 17, 20)

    def crust(point_x: float, point_y: float) -> float:
        return broad(point_x, point_y) + 0.55 * ragged(point_x, point_y)

    sheet_outlines = [without_flat_corners(outline, 0.25) for outline in noise_areas(crust, 0.12, 3.6)]
    sheets = defs.shape("sheets", svg.path(outline_paths(sheet_outlines), None, fill_rule="evenodd"))
    scales = ""
    for center in spaced_centers(source, 90, 10):
        if crust(*center) > 0.05:
            continue
        radius = 1.6 + 4.6 * source.random() ** 1.4
        flat = irregular_outline(source, (0, 0), radius, radius * source.uniform(0.45, 0.8), 6, 0.45)
        outline = turned(flat, center, source.uniform(0, math.pi))
        face = mix(fill, source.choice((dark, dark, light, orange)), source.uniform(0.08, 0.25))
        scales += wrapped_plate(outline, face)
    specks = grit(source, 90, lambda point_x, point_y: -crust(point_x, point_y), (0.4, 1.1), 0)
    content = (soft_patches(defs, "damp", dark, 0.2, random_places(source, 5, 55, (28, 46)))
               + soft_patches(defs, "bloom", orange, 0.45, random_places(source, 9, 38, (16, 34)))
               + svg.use(sheets, "translate(1 1.3)", fill=dark, opacity=0.4)
               + svg.use(sheets, "translate(-.5-.6)", fill=light, opacity=0.4)
               + svg.use(sheets, None, fill=mix(fill, dark, 0.12), opacity=0.85)
               + svg.path(wrapped_marks(specks), light, opacity=0.4)
               + svg.group(scales, None, stroke=plate_bevel(defs, light, dark, 0.7), stroke_width=0.9))
    return detail_image(content, defs.markup)


def iron_crust(fill: str, unit: str) -> str:
    """Flaking iron: thin plates in layers that lie on each other, each with a lit and a shaded
    edge, and red powder between them."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, INK, 0.6), mix(fill, palette.RUST.light, 0.6)
    turning = periodic_noise(source, 1, 4)
    plates = ""
    for center in spaced_centers(source, 62, 17):
        radius = 6 + 19 * source.random() ** 1.3
        turn = math.radians(80 * turning(*center) + source.uniform(-30, 30))
        flat = irregular_outline(source, (0, 0), radius, radius * source.uniform(0.5, 0.85),
                                 7 + round(radius / 4), 0.3)
        outline = turned(flat, center, turn)
        face = mix(fill, source.choice((dark, light)), source.uniform(0.02, 0.13))
        plates += wrapped_plate(outline, face)
    flakes = grit(source, 110, periodic_noise(source, 3), (0.5, 1.7), 0.15)
    powder = random_places(source, 9, 40, (20, 36))
    content = (soft_patches(defs, "powder", mix(fill, palette.RUST.mid, 0.8), 0.5, powder)
               + svg.group(plates, None, stroke=plate_bevel(defs, light, dark, 0.6), stroke_width=1.1)
               + sculpted(defs, "flakes", wrapped_marks(flakes), light, dark, 0.6, 0.5, 0.5))
    return detail_image(content, defs.markup)


def tire_track(source: random.Random, wear: Noise, position: float, along_y: bool) -> str:
    """The prints of two wheels that cross the whole texture in a slight bend, gone where later feet
    wore them away. The result is path data for strokes: one chevron for every lug of the tread."""
    path_data, lug_count = "", 56
    bend, phase = source.uniform(4, 8), source.uniform(0, 2 * math.pi)
    for index in range(lug_count):
        travelled, angle = DETAIL_SIZE * index / lug_count, 2 * math.pi * index / lug_count + phase
        heading = math.degrees(math.atan(2 * math.pi * bend / DETAIL_SIZE * math.cos(angle)))
        for wheel in (-7, 7):
            center = polar(wheel, heading + 90, (travelled, position + bend * math.sin(angle)))
            chevron = [polar(reach, heading + turn, center)
                       for reach, turn in ((2.6, 112), (0.6, 0), (2.6, -112))]
            if along_y:
                chevron = [(point_y, point_x) for point_x, point_y in chevron]
            if wear(*chevron[1]) < source.uniform(-0.35, 0.05):
                continue
            for offset in wrapped_offsets(chevron):
                left, middle, right = shifted(chevron, *offset)
                path_data += f"M{svg.numbers(left, 1)}L{svg.numbers((*middle, *right), 1)}"
    return path_data


def oiled_cinders(fill: str, unit: str) -> str:
    """The road: trodden cinder dirt with old tire tracks, dry cracks, dark soaked areas and single
    stones."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, light = mix(fill, "#000000", 0.6), mix(fill, palette.CANVAS.mid, 0.45)
    stone = mix(fill, light, 0.4)
    wear, drift = periodic_noise(source, 4, 9), periodic_noise(source, 5, 9)
    tracks = defs.shape("tracks", svg.path(
        "".join(tire_track(source, wear, position, along_y)
                for position, along_y in ((60, False), (45, True), (142, True))), "none"))
    cracks = []
    for start in spaced_centers(source, 8, 50):
        heading, line = source.uniform(0, 360), [start]
        for _step in range(source.randint(6, 11)):
            heading += source.uniform(-15, 15)
            line.append(polar(source.uniform(2.5, 5), heading + source.uniform(-50, 50), line[-1]))
        cracks.append(tapered_stroke(line, [0.15, *(source.uniform(0.5, 1) for _point in line[2:]), 0.1]))
    stones = [irregular_outline(source, center, radius, radius * source.uniform(0.6, 0.9), 6, 0.3)
              for center in spaced_centers(source, 60, 15)
              for radius in (0.6 + 1.7 * source.random() ** 2.5,)]
    dust = grit(source, 130, drift, (0.3, 0.9), -0.1)[:118]
    content = (soft_patches(defs, "soaked", dark, 0.2, random_places(source, 7, 52, (26, 44)))
               + soft_patches(defs, "worn", light, 0.1, random_places(source, 7, 52, (26, 44)))
               + svg.use(tracks, "translate(.5 .7)", stroke=light, opacity=0.16)
               + svg.use(tracks, None, stroke=dark, stroke_width=1.2, opacity=0.24)
               + sculpted(defs, "cracks", wrapped_marks(cracks), dark, light, 0.3, 0.5, 0.5)
               + svg.path(wrapped_marks(dust), light, opacity=0.45)
               + sculpted(defs, "stones", wrapped_marks(stones), stone, dark, 0.55, 0.8, 0.6))
    return detail_image(content, defs.markup)


def rust_flower(fill: str, unit: str) -> str:
    """A flower cut from sheet iron and bolted together, rusted through."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    rust = Ramp(*(mix(shade, fill, 0.32) for shade in (
        palette.RUST.shadow, mix(palette.RUST.mid, palette.RUST.light, 0.3), palette.RUST.light)))
    source = seeded_random(WORLD, unit)
    outer = defs.linear("outer", (10, 10), (26, 26), ((0, rust.light), (0.5, rust.mid), (1, rust.shadow)))
    inner = defs.linear("inner", (13, 13), (23, 23), (
        (0, rust.light), (0.6, mix(rust.light, rust.mid, 0.4)), (1, rust.mid)))

    def petals(count: int, reach: float, width: float, start: float) -> str:
        path_data = ""
        for index in range(count):
            degrees = start + 360 * index / count + source.uniform(-5, 5)
            length = reach * source.uniform(0.88, 1.04)
            tip_left, tip_right, side_left, side_right = (
                polar(length * share, degrees + offset, CENTER)
                for share, offset in ((1, -7), (0.94, 8), (0.66, -width), (0.66, width)))
            path_data += (f"M{svg.numbers(CENTER)}Q{svg.numbers((*side_left, *tip_left))}"
                          f"L{svg.numbers(tip_right)}Q{svg.numbers((*side_right, *CENTER))}Z")
        return path_data

    turn = source.uniform(0, 50)
    large, small = petals(7, 9.6, 33, turn), petals(6, 6, 38, turn + 24)
    nut = mix(palette.RUST.shadow, palette.STEEL.mid, 0.45)
    creases = "".join(f"M{svg.numbers(polar(3, degrees, CENTER))}L{svg.numbers(polar(7.6, degrees, CENTER))}"
                      for degrees in (turn + 360 * index / 7 for index in range(7)))
    content = (painted_shadow(large, 1.5)
               + svg.path(large, outer, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.path(creases, "none", stroke=rust.shadow, stroke_width=0.45, opacity=0.8)
               + painted_shadow(small, 0.9)
               + svg.path(small, inner, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.circle(18.3, 18.4, 1.9, "#000", opacity=0.3)
               + svg.polygon(regular_polygon(CENTER, 1.7, 6, 12), nut, stroke=line, stroke_width=0.45)
               + svg.circle(17.8, 17.8, 0.7, rust.shadow))
    return prop_image(content, defs.markup)


def buried_hubcap(fill: str, unit: str) -> str:
    """A dented chrome hubcap whose south-east third lies under blown earth."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    steel = Ramp(mix(palette.STEEL.mid, fill, 0.2), mix(palette.STEEL.light, fill, 0.25),
                 palette.STEEL_HIGHLIGHT)
    center: Point = (18.6, 18.6)
    dome = defs.lit_dome("dome", steel, center, 5.4)
    dish = defs.linear("dish", (11.6, 11.6), (25.6, 25.6), (
        (0, steel.shadow), (0.5, steel.mid), (1, steel.light)))
    slots = "".join(svg.ellipse(6.3, 0, 0.7, 1.1, line,
                                transform=svg.translate(*center) + svg.rotate(degrees))
                    for degrees in range(0, 360, 36))
    bank = "27.4 14.6Q25 15.2 24.6 17.6 24.2 20 22.4 20.4 19.6 21 19 23.6 18.6 26.2 15.4 27.4"
    visible = defs.clip("visible", svg.path(f"M0 0H36V12L{bank}L0 36Z", None))
    source = seeded_random(WORLD, unit)
    crumbs = outline_paths([irregular_outline(source, spot, reach, reach * 0.8, 5, 0.3)
                            for spot, reach in (((25.4, 21), 0.9), ((21.6, 24.4), 1.1), ((23.4, 23.2), 0.6),
                                                ((27.6, 17.4), 0.7))])
    disc = (svg.circle(*center, 8.8, steel.light, stroke=line, stroke_width=PROP_LINE_WIDTH)
            + svg.circle(*center, 7.7, dish) + slots
            + svg.circle(*center, 4.8, dome, stroke=steel.shadow, stroke_width=0.5)
            + svg.circle(18, 18, 1.8, steel.mid, stroke=steel.shadow, stroke_width=0.4)
            + svg.path("M12.4 15.6A7.2 7.2 0 0 1 16 12.1", "none", stroke="#fff", stroke_width=0.7,
                       opacity=0.7)
            + svg.path(f"M{bank}", "none", stroke=mix(fill, INK, 0.7), stroke_width=2.2, opacity=0.35))
    content = (svg.group(disc, None, clip_path=visible)
               + svg.path(f"M{bank}", "none", stroke=mix(fill, palette.BONE.light, 0.35), stroke_width=1.1)
               + svg.path(crumbs, mix(fill, INK, 0.35), opacity=0.6))
    return prop_image(content, defs.markup)


def plough_disc(fill: str, unit: str) -> str:
    """The notched blade of a disc harrow, rusted, with a square hole for its axle."""
    defs = UnitDefs(WORLD, unit)
    line = prop_line(fill)
    iron = Ramp(*(mix(wood, rust, 0.45) for wood, rust in zip(palette.SCRAP_WOOD, palette.RUST)))
    rim = f"M{svg.numbers(polar(9, -13, CENTER))}"
    for degrees in range(0, 360, 40):
        notch = (*polar(6.6, degrees + 20, CENTER), *polar(9, degrees + 27, CENTER))
        rim += f"A9 9 0 0 1 {svg.numbers(polar(9, degrees + 13, CENTER))}Q{svg.numbers(notch)}"
    rim += "Z"
    edge = defs.linear("edge", (10, 10), (26, 26), ((0, iron.light), (0.55, iron.mid), (1, iron.shadow)))
    hollow = defs.linear("hollow", (11, 11), (25, 25), ((0, iron.shadow), (0.45, iron.mid), (1, iron.light)))
    stains = [irregular_outline(seeded_random(WORLD, unit, spot), spot, reach, reach * 0.7, 9, 0.35)
              for spot, reach in (((21.6, 14.6), 2), ((14, 20.6), 2.4), ((20.4, 22.6), 1.5))]
    content = (painted_shadow(rim, 1.5) + svg.path(rim, edge, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.circle(*CENTER, 6.5, hollow, stroke=iron.shadow, stroke_width=0.4)
               + svg.path(outline_paths(stains, True), palette.RUST.light, opacity=0.5)
               + svg.circle(*CENTER, 2.8, iron.mid, stroke=iron.shadow, stroke_width=0.5)
               + svg.rect(16.8, 16.8, 2.4, 2.4, line, 0.3))
    return prop_image(content, defs.markup)


def corn_stubble(fill: str, unit: str) -> str:
    """A tuft of dead corn: dry blades that have fallen outward in all directions."""
    source = seeded_random(WORLD, unit)
    straw = Ramp(mix(palette.CANVAS.shadow, fill, 0.15), mix(palette.CANVAS.light, palette.BONE.shadow, 0.5),
                 mix(palette.CANVAS.light, palette.BONE.light, 0.35))
    line = mix(palette.CANVAS.shadow, INK, 0.45)

    def blades(count: int, reach: Point, width: float, start: float) -> list[Outline]:
        fallen = []
        for index in range(count):
            degrees = start + 360 * index / count + source.uniform(-12, 12)
            length, bend = source.uniform(*reach), source.choice((-1, 1)) * source.uniform(8, 30)
            center_line = [polar(length * share, degrees + bend * share * share, CENTER)
                           for share in (0.08, 0.4, 0.75, 1)]
            fallen.append(tapered_stroke(center_line, [width * 0.5, width, width * 0.8, 0.1]))
        return fallen

    under, over = blades(10, (7.4, 10.8), 1.9, 0), blades(8, (6, 9.6), 1.7, 17)
    top = blades(5, (3.4, 6), 1.3, 30)
    cast_shadow = outline_paths([shifted(blade, 0.8, 1.1) for blade in under + over])
    content = svg.path(cast_shadow, "#000", opacity=0.24) + svg.circle(*CENTER, 3, line)
    for layer, paint in ((under, straw.shadow), (over, straw.mid), (top, straw.light)):
        content += svg.group("".join(svg.path(outline_path(blade), None) for blade in layer), None,
                             fill=paint, stroke=line, stroke_width=0.35)
    return prop_image(content)


def fence_post(fill: str, unit: str) -> str:
    """A broken fence post on the ground. The barbed wire that was wound around it trails off in an
    open bend."""
    defs = UnitDefs(WORLD, unit)
    source = seeded_random(WORLD, unit)
    line = prop_line(fill)
    gray_wood = Ramp(*(mix(shade, palette.CONCRETE.shadow, 0.35) for shade in palette.SCRAP_WOOD))
    post = "M8 21.6 9.8 20.6 8.6 18.8 23.4 8.6 25.8 10.2 26 11.8 11.8 22 10.6 21.8 9.6 23.4 9.8 22Z"
    wood = defs.linear("wood", (15, 13.4), (17.6, 17.4), (
        (0, gray_wood.light), (0.45, mix(gray_wood.light, gray_wood.mid, 0.6)), (1, gray_wood.shadow)))
    grain = "M12.4 18.4 21.6 11.8M13.6 19.2 17.6 16.4M19.6 14.8 24.6 11.2"
    center_line = [(14.2, 14.4), (15, 17.6), (16.4, 19), (16.6, 16.4), (15.8, 13.2), (17, 12.4),
                   (18.4, 14.6), (19.6, 17.6), (22, 20.2), (25, 20.4), (27, 22.6), (25.6, 25.6),
                   (22.4, 26), (20, 24.4)]
    barbs = ""
    for point_x, point_y in center_line[6::2]:
        for turn in (35, 125):
            offset_x, offset_y = polar(1.5, turn + source.uniform(-20, 20))
            barbs += (f"M{svg.numbers((point_x - offset_x, point_y - offset_y), 1)}"
                      f"L{svg.numbers((point_x + offset_x, point_y + offset_y), 1)}")
    strand = defs.shape("strand", svg.path(svg.smooth_path(center_line, closed=False) + barbs, "none"))
    wire = mix(palette.STEEL.light, palette.CANVAS.light, 0.45)
    content = (painted_shadow(post, 1.7)
               + svg.path(post, wood, stroke=line, stroke_width=PROP_LINE_WIDTH)
               + svg.path(grain, "none", stroke=gray_wood.shadow, stroke_width=0.35, opacity=0.8)
               + svg.use(strand, svg.translate(0.8, 1.1), stroke="#000", stroke_width=0.8, opacity=0.32)
               + svg.use(strand, None, stroke=line, stroke_width=1.1)
               + svg.use(strand, None, stroke=wire, stroke_width=0.55))
    return prop_image(content, defs.markup)


def oil_spill(fill: str, unit: str) -> str:
    """A flat puddle of old oil with a cold sheen and two lost nuts. Units walk over it."""
    source = seeded_random(WORLD, unit)
    defs = UnitDefs(WORLD, unit)
    dark, steel = mix(fill, "#000000", 0.7), mix(palette.STEEL.mid, fill, 0.35)
    puddle = irregular_outline(source, CENTER, 10.4, 7.6, 13, 0.3)
    glow = defs.radial("sheen", (15.4, 15.4), 8.6, (
        (0, mix(palette.STEEL.mid, fill, 0.25), 0.75),
        (0.45, mix(palette.STEEL.mid, palette.COPPER.mid, 0.3), 0.3), (0.75, palette.STEEL.mid, 0.22),
        (1, dark, 0)))
    sheen = [(18 + (point_x - 18) * 0.84, 18 + (point_y - 18) * 0.82) for point_x, point_y in puddle]
    drops = "".join(svg.circle(*center, radius, None)
                    for center, radius in (((28.4, 21.6), 1.1), ((9, 13), 0.8), ((26.6, 24.4), 0.7)))
    nuts = "".join(svg.polygon(shifted(regular_polygon(center, 1.7, 6, 17), 0.4, 0.5), "#000", opacity=0.4)
                   + svg.polygon(regular_polygon(center, 1.6, 6, 17), steel, stroke=prop_line(fill),
                                 stroke_width=0.4)
                   + svg.circle(*center, 0.7, dark) for center in ((22.6, 15.8), (14.2, 21.2)))
    content = (svg.group(svg.path(outline_path(puddle, True), None) + drops, None, fill=dark, opacity=0.85)
               + svg.path(outline_path(sheen, True), glow) + nuts)
    return prop_image(content, defs.markup)


def crushed_can(fill: str, unit: str) -> str:
    """A tin can flattened by the traffic."""
    line = mix(INK, fill, 0.15)
    tin, label = mix(palette.STEEL.mid, fill, 0.35), mix(palette.RUST.mid, fill, 0.3)
    body = ("M12.6 14.6 17.4 13.2 18.8 14 23.8 12.8 24.6 17.6 23.4 19 24.4 22 19.2 23.2 17.6 22.4 13.4 23.4"
            " 12 19.4 13.2 17.8Z")
    band = "M15.4 13.8 17.4 13.2 18.8 14 21.6 13.4 22.4 22.4 19.2 23.2 17.6 22.4 15.8 22.8Z"
    folds = "M13.2 17.8 16.4 18.6 20 17.2 23.4 19M17.4 13.2 17 15.6M19.2 23.2 19.8 20.6"
    lit_folds = "M13 14.9 17.3 13.7M19 14.4 23.4 13.4M13.6 18.5 16.4 19.2 19.8 17.9"
    lid = (svg.ellipse(0, 0, 1.5, 4.3, mix(tin, palette.STEEL.light, 0.25), stroke=line, stroke_width=0.6)
           + svg.ellipse(0, 0, 0.8, 2.9, "none", stroke=mix(tin, INK, 0.4), stroke_width=0.35))
    content = (svg.path(body, "#000", opacity=0.35, transform="translate(.5 .6)")
               + svg.path(body, tin, stroke=line, stroke_width=PROP_LINE_WIDTH) + svg.path(band, label)
               + svg.path(folds, "none", stroke=line, stroke_width=0.45)
               + svg.path(lit_folds, "none", stroke=palette.STEEL.light, stroke_width=0.35, opacity=0.6)
               + svg.group(lid, svg.translate(24.4, 17.4) + svg.rotate(-10)))
    return prop_image(content)


def rustbloom_wastes() -> dict[str, Any]:
    return region_record(0, {
        "path": oiled_cinders, "terrain1": cracked_clay, "terrain2": tilled_soil, "terrain3": rust_scale,
        "terrain4": iron_crust,
    }, {
        "path": {"oil-spill": oil_spill, "crushed-can": crushed_can},
        "terrain1": {"buried-hubcap": buried_hubcap, "corn-stubble": corn_stubble},
        "terrain2": {"corn-stubble": corn_stubble, "plough-disc": plough_disc},
        "terrain3": {"rust-flower": rust_flower, "fence-post": fence_post},
        "terrain4": {"fence-post": fence_post, "rust-flower": rust_flower},
    }, lambda unit: soft_tone(unit, palette.RUST.shadow, palette.BONE.light))
