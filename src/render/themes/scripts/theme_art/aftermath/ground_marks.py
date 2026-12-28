"""What the ground textures of all three wastelands are painted with.

Noise that repeats with the texture, brush marks that continue at the opposite edges, shapes that gather
where the noise is high, and the record of a region.
"""

from __future__ import annotations

import cmath
import math
import random
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .. import svg
from ..color import mix
from ..images import DETAIL_SIZE, TONE_SIZE, tone_image
from ..outline import irregular_outline, polar, seeded_random, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..worlds import SURFACES
from . import palette

WORLD = "aftermath"
INK = palette.INK
CENTER: Point = (18, 18)
Outline = Sequence[Point]
Noise = Callable[[float, float], float]
# Takes the fill of the surface and the unit name for ids, and returns an image.
Painter = Callable[[str, str], str]
# Center x, center y, radius, flatness and turn in degrees.
Place = tuple[float, float, float, float, float]

# Marks this far outside the texture are kept, because their lit or shaded copy lies beside them.
EDGE_MARGIN = 1.5
PROP_LINE_WIDTH = 0.55

# The Ashen Highs are gray. The glow that is left in the ground is their only warm color.
COAL = "#1b1c1e"
EMBER = "#b8481a"
EMBER_CORE = "#ffa34a"


def periodic_noise(source: random.Random, highest_wave: int, wave_count: int = 7,
                   size: float = DETAIL_SIZE) -> Noise:
    """Smooth values of about -1 to 1 that repeat with the texture. They decide where marks are
    dense, strong or missing, so that the marks form areas instead of an even pattern."""
    waves = []
    while len(waves) < wave_count:
        wave_x = source.randint(-highest_wave, highest_wave)
        wave_y = source.randint(-highest_wave, highest_wave)
        if (wave_x, wave_y) != (0, 0):
            waves.append((wave_x, wave_y, source.uniform(0, 2 * math.pi), source.uniform(0.6, 1)))
    total = sum(wave[3] for wave in waves) * 0.55

    def value(point_x: float, point_y: float) -> float:
        return sum(weight * math.sin(2 * math.pi * (wave_x * point_x + wave_y * point_y) / size + phase)
                   for wave_x, wave_y, phase, weight in waves) / total

    return value


def noise_areas(noise: Noise, threshold: float, step: float = 5,
                size: float = DETAIL_SIZE) -> list[Outline]:
    """The outlines of all areas where the noise is above the threshold (marching squares). They
    have the uneven shapes of puddles and drifts, and they repeat because the noise does."""
    count = round(size / step) + 4
    last = count - 1

    def level(column: int, row: int) -> float:
        # Low values all around close every area outside the visible texture.
        if column in (0, last) or row in (0, last):
            return -1.0
        return noise((column - 2) * step, (row - 2) * step) - threshold

    levels = [[level(column, row) for column in range(count)] for row in range(count)]

    def crossing(first: tuple[int, int], second: tuple[int, int]) -> Point:
        inside, outside = levels[first[1]][first[0]], levels[second[1]][second[0]]
        share = inside / (inside - outside)
        return ((first[0] + (second[0] - first[0]) * share - 2) * step,
                (first[1] + (second[1] - first[1]) * share - 2) * step)

    following: dict[frozenset, tuple[frozenset, Point]] = {}
    for row in range(last):
        for column in range(last):
            corners = [(column, row), (column + 1, row), (column + 1, row + 1), (column, row + 1)]
            inside = [levels[corner_y][corner_x] > 0 for corner_x, corner_y in corners]
            for entry in range(4):
                if inside[entry] or not inside[(entry + 1) % 4]:
                    continue
                leaving = next(index % 4 for index in range(entry + 1, entry + 5)
                               if inside[index % 4] and not inside[(index + 1) % 4])
                enter_edge = (corners[(entry + 1) % 4], corners[entry])
                leave_edge = (corners[leaving], corners[(leaving + 1) % 4])
                following[frozenset(leave_edge)] = (frozenset(enter_edge), crossing(*leave_edge))
    outlines = []
    while following:
        edge, outline = next(iter(following)), []
        while edge in following:
            edge, point = following.pop(edge)
            outline.append(point)
        if len(outline) > 4:
            outlines.append(outline)
    return outlines


def outline_path(points: Outline, smooth: bool = False) -> str:
    """A closed outline. A smooth one uses the points as controls of a quadratic curve through the edge
    middles."""
    if not smooth:
        return svg.polygon_path(points)
    middles = [((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
               for start, end in zip(points, [*points[1:], points[0]])]
    curves = "".join(f"Q{svg.numbers((*control, *middle))}" for control, middle in zip(points, middles))
    return f"M{svg.numbers(middles[-1])}{curves}Z"


def open_curve(points: Outline) -> str:
    """A line that runs through the edge middles like a smooth outline, so it covers the edge of a
    band with the same points."""
    middles = [((start[0] + end[0]) / 2, (start[1] + end[1]) / 2) for start, end in zip(points, points[1:])]
    curves = "".join(f"Q{svg.numbers((*control, *middle))}"
                     for control, middle in zip(points[1:], middles[1:]))
    return f"M{svg.numbers(middles[0])}{curves}"


def outline_paths(outlines: Sequence[Outline], smooth: bool = False) -> str:
    return "".join(outline_path(outline, smooth) for outline in outlines)


def without_flat_corners(points: Outline, tolerance: float) -> list[Point]:
    """Leaves out corners that lie almost on the line between their neighbors, never two in a row."""
    kept = []
    is_after_gap = False
    for index, (point_x, point_y) in enumerate(points):
        before, after = points[index - 1], points[(index + 1) % len(points)]
        delta_x, delta_y = after[0] - before[0], after[1] - before[1]
        length = math.hypot(delta_x, delta_y) or 1.0
        distance = abs(delta_y * (point_x - before[0]) - delta_x * (point_y - before[1])) / length
        is_after_gap = not is_after_gap and 0 < index < len(points) - 1 and distance < tolerance
        if not is_after_gap:
            kept.append((point_x, point_y))
    return kept


def shifted(points: Outline, step_x: float, step_y: float) -> list[Point]:
    return [(point_x + step_x, point_y + step_y) for point_x, point_y in points]


def turned(points: Outline, center: Point, radians: float) -> list[Point]:
    """An outline around the origin, turned and moved to its center."""
    cosine, sine = math.cos(radians), math.sin(radians)
    return [(center[0] + point_x * cosine - point_y * sine, center[1] + point_x * sine + point_y * cosine)
            for point_x, point_y in points]


def placed(points: Outline, center: Point, degrees: float, size: float = 1) -> list[Point]:
    """An outline that was made around the origin, scaled, turned and moved to its place in a prop."""
    return turned([(point_x * size, point_y * size) for point_x, point_y in points], center,
                  math.radians(degrees))


def wrapped_offsets(points: Outline, size: float = DETAIL_SIZE) -> list[Point]:
    """Where copies of a mark have to lie so that it continues at the opposite edges."""
    left, right = min(point[0] for point in points), max(point[0] for point in points)
    top, bottom = min(point[1] for point in points), max(point[1] for point in points)
    return [(offset_x, offset_y) for offset_y in (-size, 0, size) for offset_x in (-size, 0, size)
            if right + offset_x > -EDGE_MARGIN and left + offset_x < size + EDGE_MARGIN
            and bottom + offset_y > -EDGE_MARGIN and top + offset_y < size + EDGE_MARGIN]


def wrapped_marks(outlines: Sequence[Outline], smooth: bool = False) -> str:
    """Many marks as the data of one path, so that overlapping ones do not add up."""
    return "".join(outline_path(shifted(outline, *offset), smooth)
                   for outline in outlines for offset in wrapped_offsets(outline))


def wrapped_plate(outline: Outline, paint: str | None) -> str:
    """One mark with a paint of its own, repeated at the opposite edges."""
    return "".join(svg.path(outline_path(shifted(outline, *offset)), paint)
                   for offset in wrapped_offsets(outline))


def spaced_centers(source: random.Random, count: int, distance: float | Noise,
                   size: float = DETAIL_SIZE) -> list[Point]:
    """Random centers that keep their distance across the edges too. The distance is a number, or
    depends on the place. Returns fewer than `count` when the texture is full."""
    centers: list[Point] = []
    for _attempt in range(count * 60):
        if len(centers) == count:
            break
        candidate = (source.uniform(0, size), source.uniform(0, size))
        needed = distance(*candidate) if callable(distance) else distance
        gaps = (math.hypot(*(min(abs(own - other), size - abs(own - other))
                             for own, other in zip(candidate, center))) for center in centers)
        if all(gap >= needed for gap in gaps):
            centers.append(candidate)
    return centers


def periodic_cells(centers: Sequence[Point], size: float = DETAIL_SIZE) -> list[list[tuple[Point, int]]]:
    """Voronoi cells that repeat with the texture. Each corner carries the index of the center on
    the other side of the edge that starts there."""
    copies = [(center_x + offset_x, center_y + offset_y, index)
              for index, (center_x, center_y) in enumerate(centers)
              for offset_x in (-size, 0, size) for offset_y in (-size, 0, size)]
    cells = []
    for center_x, center_y in centers:
        cell = [((center_x + corner_x * size, center_y + corner_y * size), -1)
                for corner_x, corner_y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        others = sorted((math.hypot(other_x - center_x, other_y - center_y), other_x, other_y, index)
                        for other_x, other_y, index in copies)[1:40]
        for distance, other_x, other_y, index in others:
            normal_x, normal_y = (other_x - center_x) / distance, (other_y - center_y) / distance

            def beyond(point: Point) -> float:
                return (point[0] - center_x) * normal_x + (point[1] - center_y) * normal_y - distance / 2

            clipped = []
            for position, (corner, neighbor) in enumerate(cell):
                following = cell[(position + 1) % len(cell)][0]
                here, there = beyond(corner), beyond(following)
                if here <= 0:
                    clipped.append((corner, neighbor))
                if (here <= 0) != (there <= 0):
                    share = here / (here - there)
                    crossing = (corner[0] + (following[0] - corner[0]) * share,
                                corner[1] + (following[1] - corner[1]) * share)
                    clipped.append((crossing, index if here <= 0 else neighbor))
            cell = clipped
        cells.append(cell)
    return cells


def random_places(source: random.Random, count: int, spacing: float, radii: Point,
                  size: float = DETAIL_SIZE) -> list[Place]:
    return [(center_x, center_y, source.uniform(*radii), source.uniform(0.55, 0.9), source.uniform(0, 180))
            for center_x, center_y in spaced_centers(source, count, spacing, size)]


def soft_patches(defs: UnitDefs, name: str, color: str, opacity: float, places: Sequence[Place],
                 size: float = DETAIL_SIZE) -> str:
    """Areas that fade out at the rim."""
    glow = defs.radial(f"{name}-glow", (0, 0), 10, (
        (0, color, opacity), (0.45, color, opacity * 0.75), (1, color, 0)))
    spot = defs.shape(name, svg.circle(0, 0, 10, glow))
    markup = ""
    for center_x, center_y, radius, flatness, turn in places:
        box = [(center_x - radius, center_y - radius), (center_x + radius, center_y + radius)]
        for offset_x, offset_y in wrapped_offsets(box, size):
            markup += svg.use(spot, svg.translate(center_x + offset_x, center_y + offset_y)
                              + svg.rotate(turn) + svg.scale(radius / 10, radius / 10 * flatness))
    return markup


def wash(color: str, opacity: float) -> str:
    """Shifts the hue of a whole surface a little."""
    return svg.rect(0, 0, DETAIL_SIZE, DETAIL_SIZE, color, opacity=opacity)


def glowing_seams(defs: UnitDefs, seams: Sequence[tuple[Outline, Sequence[float]]], glow: float) -> str:
    """Cracks in which the ember still shows. Each is a line with its width at every point. Only where a crack
    is wide enough, a bright core shows, and a soft glow lies on the rock around it."""
    def drawn(share: float, change: float, narrowest: float = 0) -> str:
        outlines = [tapered_stroke(line, [max(0.05, width * share + change * min(1, width))
                                          for width in widths])
                    for line, widths in seams if max(widths) > narrowest]
        return wrapped_marks(outlines)

    halos = []
    for line, widths in seams:
        (start_x, start_y), (end_x, end_y) = line[0], line[-1]
        length = math.dist(line[0], line[-1])
        if max(widths) > 1.4:
            halos.append((round(sum(point[0] for point in line) / len(line)),
                          round(sum(point[1] for point in line) / len(line)), min(24, round(0.6 * length)), 0.4,
                          round(math.degrees(math.atan2(end_y - start_y, end_x - start_x)))))
    return (soft_patches(defs, "halo", EMBER, glow, halos) + svg.path(drawn(1, 1.1), COAL, opacity=0.85)
            + svg.path(drawn(0.85, -0.1), EMBER) + svg.path(drawn(0.5, -0.5, 1.4), EMBER_CORE))


def sculpted(defs: UnitDefs, name: str, path_data: str, body: str, edge: str, edge_opacity: float,
             body_opacity: float, height: float = 0.5) -> str:
    """Marks with a second tone beside them, toward the south-east: the shade of a raised mark, or
    the lit far wall of a groove."""
    marks = defs.shape(name, svg.path(path_data, None))
    return (svg.use(marks, svg.translate(height * 0.8, height), fill=edge, opacity=edge_opacity)
            + svg.use(marks, None, fill=body, opacity=body_opacity))


def ripple_field(source: random.Random, wave: tuple[int, int], spread: int,
                 wave_count: int) -> Callable[[float, float], complex]:
    """Several plane waves of nearly the same direction and length. Their sum repeats with the texture.
    Its phase counts the ripples, which bend and fork like blown sand, and its size says how strong they
    are at a place."""
    waves = [(*wave, source.uniform(0, 2 * math.pi), 1.0)]
    while len(waves) < wave_count:
        wave_x, wave_y = (count + source.randint(-spread, spread) for count in wave)
        waves.append((wave_x, wave_y, source.uniform(0, 2 * math.pi), source.uniform(0.35, 0.75)))
    total = math.sqrt(sum(weight * weight for *_wave, weight in waves))

    def value(point_x: float, point_y: float) -> complex:
        return sum(cmath.rect(weight, 2 * math.pi * (wave_x * point_x + wave_y * point_y) / DETAIL_SIZE
                              + phase)
                   for wave_x, wave_y, phase, weight in waves) / total

    return value


def torus_distance(first: Point, second: Point) -> float:
    return math.hypot(*(min(abs(own - other) % DETAIL_SIZE, DETAIL_SIZE - abs(own - other) % DETAIL_SIZE)
                        for own, other in zip(first, second)))


def crest_lines(source: random.Random, field: Callable[[float, float], complex], lowest: float,
                step: float, spacing: float, step_counts: tuple[int, int]) -> list[list[Point]]:
    """Walks along the crests of a ripple field, where its phase is 0, as long as the ripples are
    stronger than `lowest` and no other crest is nearer than `spacing`. A crest gets a random number of
    steps to each side."""

    def on_crest(point: Point) -> Point:
        for _round in range(4):
            delta = 0.2
            here = field(*point)
            slope_x = (cmath.phase(field(point[0] + delta, point[1]) / here)) / delta
            slope_y = (cmath.phase(field(point[0], point[1] + delta) / here)) / delta
            steepness = slope_x * slope_x + slope_y * slope_y or 1.0
            shift = max(-3.0, min(3.0, cmath.phase(here) / math.sqrt(steepness))) / math.sqrt(steepness)
            point = (point[0] - slope_x * shift, point[1] - slope_y * shift)
        return point

    walked: list[Point] = []
    lines = []

    def walk(start: Point, heading: float) -> list[Point]:
        line, point = [], start
        for _step in range(source.randint(*step_counts)):
            following = on_crest(polar(step, heading, point))
            heading_now = math.degrees(math.atan2(following[1] - point[1], following[0] - point[0]))
            turn = (heading_now - heading + 180) % 360 - 180
            if abs(turn) > 50 or not step * 0.4 < math.dist(point, following) < step * 1.8:
                break
            if abs(field(*following)) < lowest or any(torus_distance(following, other) < spacing
                                                      for other in walked):
                break
            line.append(following)
            point, heading = following, heading_now
        return line

    for _attempt in range(900):
        start = on_crest((source.uniform(0, DETAIL_SIZE), source.uniform(0, DETAIL_SIZE)))
        if abs(field(*start)) < lowest or abs(cmath.phase(field(*start))) > 0.1:
            continue
        if any(torus_distance(start, other) < spacing for other in walked):
            continue
        here, right = field(*start), field(start[0] + 0.2, start[1])
        below = field(start[0], start[1] + 0.2)
        along = math.degrees(math.atan2(cmath.phase(below / here), cmath.phase(right / here))) + 90
        line = [*reversed(walk(start, along + 180)), start, *walk(start, along)]
        if len(line) > 3:
            lines.append(line)
            walked += line
    return lines


def crack_line(source: random.Random, start: Point, end: Point, step: float, wander: float) -> list[Point]:
    """A ragged line between two points that both keep their place."""
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    length = math.hypot(delta_x, delta_y) or 1.0
    step_count = max(1, round(length / step))
    line = []
    for index in range(step_count + 1):
        share = index / step_count
        offset = 0 if index in (0, step_count) else source.uniform(-wander, wander) / length
        line.append((start[0] + delta_x * share - delta_y * offset,
                     start[1] + delta_y * share + delta_x * offset))
    return line


def one_sided_stroke(line: Sequence[Point], widths: Sequence[float]) -> Outline:
    """A band that has the line as its one edge. Negative widths lie on the other side of the line."""
    outer = []
    for index, (point_x, point_y) in enumerate(line):
        before, after = line[max(index - 1, 0)], line[min(index + 1, len(line) - 1)]
        delta_x, delta_y = after[0] - before[0], after[1] - before[1]
        length = math.hypot(delta_x, delta_y) or 1.0
        outer.append((point_x - delta_y / length * widths[index],
                      point_y + delta_x / length * widths[index]))
    return [*line, *reversed(outer)]


def grit(source: random.Random, count: int, density: Noise, radii: Point,
         threshold: float = 0) -> list[Outline]:
    """Small angular chips that gather where the density is high."""
    chips: list[Outline] = []
    for _attempt in range(count * 30):
        if len(chips) == count:
            break
        center = (source.uniform(0, DETAIL_SIZE), source.uniform(0, DETAIL_SIZE))
        if density(*center) + source.uniform(-0.35, 0.35) < threshold:
            continue
        radius = source.uniform(*radii) * (0.6 + 0.4 * source.random())
        chips.append(irregular_outline(source, center, radius, radius * source.uniform(0.55, 0.9),
                                       source.choice((4, 5)), 0.35))
    return chips


def plate_bevel(defs: UnitDefs, light: str, dark: str, strength: float) -> str:
    """Light from the north-west over the box of whatever uses it, so that one gradient shades the
    edges of all plates of a texture."""
    return defs.linear("bevel", (0.15, 0), (0.85, 1), (
        (0, light, strength * 0.75), (0.4, light, strength * 0.15), (0.6, dark, strength * 0.3),
        (1, dark, strength)), box_relative=True)


def prop_line(fill: str) -> str:
    """Props get a softer and thinner outline than units, so that nobody takes them for something to
    click."""
    return mix(INK, fill, 0.4)


def soft_tone(unit: str, shade: str, sun: str, strengths: Point = (0.15, 0.055),
              places: Sequence[Place] = ()) -> str:
    """Large areas in the colors `shade` and `sun` over the whole board, in turn, with an opacity for
    each."""
    defs = UnitDefs(WORLD, unit)
    places = places or random_places(seeded_random(WORLD, unit), 9, 62, (48, 84), TONE_SIZE)
    content = (soft_patches(defs, "shade", shade, strengths[0], places[::2], TONE_SIZE)
               + soft_patches(defs, "sun", sun, strengths[1], places[1::2], TONE_SIZE))
    return tone_image(content, defs.markup)


def region_record(region_id: int, textures: Mapping[str, Painter],
                  props: Mapping[str, Mapping[str, Painter]], tone: Callable[[str], str]) -> dict[str, Any]:
    """`textures` and `props` are keyed by surface. The name of a prop becomes part of its ids. `tone`
    takes the unit name for its ids."""
    region = palette.REGIONS[region_id]
    surfaces = {}
    for surface in SURFACES:
        fill, unit = region.fill(surface), f"ground{region_id}-{surface}"
        surfaces[surface] = {
            "fill": fill, "detail": textures[surface](fill, unit),
            "decorations": [draw(fill, f"{unit}-{name}") for name, draw in props[surface].items()]}
    return {"id": region_id, "ground": {
        "surfaces": surfaces, "tone": tone(f"ground{region_id}-tone"), "cliff": region.cliff,
        "rim": region.rim, "track": region.track, "void": region.void}}
