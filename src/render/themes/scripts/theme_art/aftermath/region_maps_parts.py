"""Cliffs, cracks, roofs, dead trees, long shadows and soft light that the region maps and the menu share.

All of it is lit from the north-west by a low evening sun. Whatever repeats is one path, or one stored
line that is drawn several times in different widths."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from .. import svg
from ..color import mix
from ..outline import polar, seeded_random
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from . import palette

WORLD = "aftermath"
INK = palette.INK


def smooth_step(value: float, low: float, high: float) -> float:
    share = min(max((value - low) / (high - low), 0), 1)
    return share * share * (3 - 2 * share)


def distance_to_line(place: Point, line: Sequence[Point]) -> tuple[float, float]:
    """The distance to a polyline, and how far along it the nearest place lies, from 0 to 1."""
    nearest, position = math.inf, 0.0
    for index in range(len(line) - 1):
        start, end = line[index], line[index + 1]
        delta_x, delta_y = end[0] - start[0], end[1] - start[1]
        share = ((place[0] - start[0]) * delta_x + (place[1] - start[1]) * delta_y) / (delta_x ** 2
                                                                                       + delta_y ** 2)
        share = min(max(share, 0), 1)
        distance = math.hypot(place[0] - start[0] - share * delta_x, place[1] - start[1] - share * delta_y)
        if distance < nearest:
            nearest, position = distance, (index + share) / (len(line) - 1)
    return nearest, position


def soft_spot(defs: UnitDefs, name: str, color: str, opacity: float,
              middle: float = 0.5) -> Callable[..., str]:
    """A round glow or haze without an edge. Returns a function that places it at any size."""
    paint = defs.radial(name, (0, 0), 100, ((0, color, opacity), (middle, color, opacity * 0.45),
                                            (1, color, 0)))
    disc = defs.shape(name + "-d", svg.circle(0, 0, 100, paint))

    def place(center: Point, radius_x: float, radius_y: float | None = None, turn: float = 0,
              opacity: float | None = None) -> str:
        sizes = f"scale({svg.number(radius_x / 100)} {svg.number((radius_y or radius_x) / 100)})"
        return svg.use(disc, svg.translate(*center) + svg.rotate(turn) + sizes, opacity=opacity)

    return place


def stroke_layers(identifier: str, layers: Sequence[tuple]) -> str:
    """One stored line drawn several times: (color, width, opacity, offset x, offset y)."""
    markup = ""
    for color, width, opacity, *offset in layers:
        markup += svg.use(identifier, svg.translate(*offset) if offset else None, stroke=color,
                          stroke_width=width, opacity=None if opacity == 1 else opacity)
    return markup


def convex_hull(points: Sequence[Point]) -> list[Point]:
    ordered = sorted(set(points))

    def half(places: Sequence[Point]) -> list[Point]:
        chain: list[Point] = []
        for place in places:
            while len(chain) > 1 and (
                    (chain[-1][0] - chain[-2][0]) * (place[1] - chain[-2][1])
                    - (chain[-1][1] - chain[-2][1]) * (place[0] - chain[-2][0])) <= 0:
                chain.pop()
            chain.append(place)
        return chain[:-1]

    return half(ordered) + half(ordered[::-1])


def cast_shadow(points: Sequence[Point], height: float, color: str = INK, opacity: float = 0.4,
                soft: bool = True) -> str:
    """The shadow of an upright body in the evening light. Two lengths give it a soft end."""
    markup = ""
    for length, share in ((height, 0.55), (height * 0.86, 0.6)) if soft else ((height, 0.85),):
        moved = [(place[0] + SHADOW_DIRECTION[0] * length, place[1] + SHADOW_DIRECTION[1] * length)
                 for place in points]
        markup += svg.polygon(convex_hull([*points, *moved]), color, 1, opacity=opacity * share)
    return markup


def turned(points: Sequence[Point], center: Point, degrees: float) -> list[Point]:
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(center[0] + place[0] * cosine - place[1] * sine, center[1] + place[0] * sine
             + place[1] * cosine)
            for place in points]


def slope_tone(shadow: str, light: str, facing_degrees: float) -> str:
    """The color of a roof slope that faces this direction."""
    lit = (1 + math.cos(math.radians(facing_degrees + 127))) / 2
    return mix(shadow, light, lit)


def gable_roof(center: Point, size: Point, turn: float, shadow: str, light: str, height: float = 5) -> str:
    """A roof with its ridge along the first side of `size`, and its shadow on the ground."""
    half_length, half_width = size[0] / 2, size[1] / 2
    corners = turned([(-half_length, -half_width), (half_length, -half_width), (half_length, half_width),
                      (-half_length, half_width)], center, turn)
    ridge = turned([(-half_length, 0), (half_length, 0)], center, turn)
    slopes = "".join(svg.polygon([first, second, ridge[1], ridge[0]], slope_tone(shadow, light, facing), 1)
                     for first, second, facing in ((corners[0], corners[1], turn - 90),
                                                   (corners[3], corners[2], turn + 90)))
    edge = svg.polygon(corners, "none", 1, stroke=mix(shadow, INK, 0.6), stroke_width=1)
    crest = svg.polyline(ridge, mix(light, "#ffffff", 0.15), 0.7, 1, opacity=0.7)
    return cast_shadow(corners, height, soft=False) + edge + slopes + crest


def crack_network(source: random.Random, box: tuple[float, float, float, float], cell: float,
                  keep: Callable[[float, float], float]) -> str:
    """Joints between the plates of a dry crust: an uneven honeycomb. `keep` is the chance from 0 to 1 that
    a joint near a place is drawn, so a field of cracks fades out at its border."""
    left, top, width, height = box
    row_height = cell * 0.87
    moved: dict[tuple[int, int, int], Point] = {}

    def corner(column: int, row: int, kind: int) -> Point:
        if (column, row, kind) not in moved:
            middle_x = left + (column + (row % 2) / 2) * cell
            middle_y = top + row * row_height
            offset = (0, -cell * 0.577) if kind == 0 else (cell / 2, -cell * 0.289)
            moved[column, row, kind] = (middle_x + offset[0] + source.uniform(-0.24, 0.24) * cell,
                                        middle_y + offset[1] + source.uniform(-0.24, 0.24) * cell)
        return moved[column, row, kind]

    neighbors: dict[Point, list[Point]] = {}
    for row in range(math.ceil(height / row_height)):
        for column in range(math.ceil(width / cell)):
            shift = row % 2
            joints = ((corner(column, row, 0), corner(column, row, 1)),
                      (corner(column, row, 0), corner(column - 1, row, 1)),
                      (corner(column, row, 1), corner(column + shift, row + 1, 0)))
            for start, end in joints:
                if source.random() < keep((start[0] + end[0]) / 2, (start[1] + end[1]) / 2):
                    neighbors.setdefault(start, []).append(end)
                    neighbors.setdefault(end, []).append(start)
    # Joints that meet become one long line, which needs fewer bytes than single ones.
    path_data = ""
    while neighbors:
        place = min(neighbors, key=lambda candidate: (len(neighbors[candidate]) % 2 == 0, candidate))
        line = [place]
        while place in neighbors:
            following = neighbors[place].pop()
            neighbors[following].remove(place)
            for touched in (place, following):
                if not neighbors[touched]:
                    del neighbors[touched]
            place = following
            line.append(place)
        path_data += svg.polygon_path(line, False)
    return path_data


def scattered(source: random.Random, box: tuple[float, float, float, float], count: int, distance: float,
              allowed: Callable[[float, float], bool]) -> list[Point]:
    places: list[Point] = []
    for _attempt in range(count * 60):
        if len(places) == count:
            break
        place = (source.uniform(box[0], box[0] + box[2]), source.uniform(box[1], box[1] + box[3]))
        if allowed(*place) and all(math.hypot(place[0] - other[0], place[1] - other[1]) > distance
                                   for other in places):
            places.append(place)
    return places


def dune_shapes(defs: UnitDefs, light: str, shade: str, strength: float = 1,
                crest_line: bool = True) -> list[str]:
    """The ids of three dunes, 300 units long, with the crest near the X axis. The wind side above it is broad,
    brightest at the crest, and fades into the ground without an edge. The steep side below is short and dark
    and begins exactly at the crest. Turn them by about -30 degrees, so that the wind side faces the light."""
    lit = defs.radial("dune-lit", (0, 0), 150, ((0, light, 0.64 * strength), (0.45, light, 0.34 * strength),
                                                (1, light, 0)))
    dark = defs.linear("dune-dark", (0, -12), (0, 30), ((0, shade, 0.68 * strength),
                                                        (0.6, shade, 0.42 * strength),
                                                        (1, shade, 0.2 * strength)))
    identifiers = []
    for index, (crest, depths) in enumerate((
            (((-150, 8), (-96, -5), (-44, 3), (8, -8), (70, 1), (150, -10)), (0, 14, 24, 27, 17, 0)),
            (((-150, -2), (-88, 4), (-20, -9), (40, -4), (92, -11), (150, 2)), (0, 19, 27, 18, 12, 0)),
            (((-150, 2), (-70, -10), (4, 2), (62, -4), (150, 8)), (0, 23, 19, 21, 0)))):
        foot = [(place_x + 4, place_y + depth) for (place_x, place_y), depth in zip(crest, depths)]
        line = svg.smooth_path(crest, False)
        # The glow is a circle that is pressed flat, so it runs out along the crest as well as across it.
        wind_side = svg.smooth_path([(place_x, place_y * 2.4) for place_x, place_y in crest], False)
        steep_side = line + "L" + svg.smooth_path(foot[::-1], False)[1:] + "Z"
        edge = svg.path(line, "none", 0, stroke=light, stroke_width=1.6, opacity=0.6 * strength)
        identifiers.append(defs.shape(f"dune{index}", (
            svg.path(wind_side + "V-150H-150Z", lit, 0, transform=svg.scale(1, 1 / 2.4))
            + svg.path(steep_side, dark, 0) + (edge if crest_line else ""))))
    return identifiers


def bare_tree(source: random.Random, center: Point, size: float) -> str:
    """The branches of a dead tree from above, as lines: five limbs, each with a fork."""
    path_data = ""
    turn = source.uniform(0, 72)
    for index in range(5):
        degrees = turn + index * 72 + source.uniform(-16, 16)
        length = size * source.uniform(0.75, 1.05)
        elbow = polar(length * 0.52, degrees, center)
        path_data += svg.polygon_path([center, elbow, polar(length, degrees + 15, center)], False)
        path_data += svg.polygon_path([elbow, polar(length * 0.86, degrees - 24, center)], False)
    return path_data


def rust_bloom(defs: UnitDefs, outline_width: float = 3) -> str:
    """The id of a rosette of rusted sheet, 60 units from the middle to a tip. Each ring of petals lies on
    the one below it, and the petals that face the light are the bright ones."""
    source = seeded_random(WORLD, "bloom")
    petals = {"#7d3d27": "", "#a35534": "", "#c9764a": ""}
    tones = list(petals)
    flower = ""
    for ring, count, size in ((0, 8, 3), (22, 6, 2), (0, 4, 1.2)):
        tips = ""
        for index in range(count):
            degrees = ring + index * 360 / count + source.uniform(-6, 6)
            lit = (1 + math.cos(math.radians(degrees + 127))) / 2
            tone = tones[min(int(lit * 2.2 + (3 - size) * 0.4), 2)]
            left, right = (polar(17 * size, degrees + side * 34) for side in (-1, 1))
            petals[tone] += (f"M0 0Q{svg.numbers((*left, *polar(21 * size, degrees)), 0)}"
                             f"Q{svg.numbers(right, 1)} 0 0")
            tips += svg.polygon_path([polar(13 * size, degrees), polar(18 * size, degrees)], False)
        # Each ring lies on the one below it.
        flower += "".join(svg.path(path_data, tone, 0) for tone, path_data in petals.items() if path_data)
        flower += svg.path(tips, "none", 0, stroke="#efa468", stroke_width=3.6, opacity=0.55)
        petals = dict.fromkeys(tones, "")
    bloom = defs.shape("bloom", (
        svg.circle(18, 24, 54, "#210", opacity=0.42)
        + svg.group(flower, stroke="#371a10", stroke_width=outline_width)))
    return bloom


def clipped_shape(defs: UnitDefs, name: str, path_data: str) -> tuple[str, str]:
    """One outline that is both a shape for svg.use and a clip path, stored once. Returns the id of the
    shape and the value for `clip_path`."""
    identifier = defs.prefix + name + "-outline"
    return identifier, defs.clip(name, svg.path(path_data, None, 0, id=identifier))


def dots(places: Sequence[Point]) -> str:
    """Points of a line without length: drawn with a round pen they are round stones."""
    return "".join(f"M{svg.numbers(place, 0)}h0" for place in sorted(places))


def long_shadows(feet: Sequence[Point], length: float, width: float, opacity: float,
                 color: str = INK) -> str:
    """The shadows of many slender upright things as one path."""
    path_data = "".join(f"M{svg.numbers(foot, 1)}l{svg.numbers((SHADOW_DIRECTION[0] * length,
                                                                SHADOW_DIRECTION[1] * length), 1)}"
                        for foot in feet)
    return svg.path(path_data, "none", 1, stroke=color, stroke_width=width, opacity=opacity)


def sunken_area(defs: UnitDefs, name: str, path_data: str, floor: str, wall: tuple[str, str], rim: str,
                shade: str, width: float, content: str = "", dashes: str = "4 13 2 7 6 19 3 9 2 15") -> str:
    """Ground that lies deeper than its surroundings. The wall that faces the light is bright, the other
    one throws its shadow on the floor. `wall` is its color at the top and at the foot. `content` lies on the
    floor."""
    outline, inside = clipped_shape(defs, name, path_data)
    # Dashes across the wide line are the flutes and gullies of the wall.
    flutes = svg.use(outline, stroke=shade, stroke_width=width * 2, opacity=0.17, stroke_linecap="butt",
                     stroke_dasharray=dashes)
    walls = stroke_layers(outline, ((wall[0], width * 2, 1),
                                    (wall[1], width, 0.7, width * 0.15, width * 0.2)))
    shadows = stroke_layers(outline, ((shade, width * 1.9, 0.35, width * 0.55, width * 0.75),
                                      (shade, width * 1.2, 0.6, width * 0.36, width * 0.48)))
    return svg.group(svg.use(outline, svg.translate(-1.4, -1.8), stroke=rim, stroke_width=1.4, opacity=0.4)
                     + svg.group(svg.use(outline, fill=floor) + content + walls + flutes + shadows,
                                 None, clip_path=inside), None, fill="none")


def raised_area(defs: UnitDefs, name: str, path_data: str, top: str, cliff: str, rim: str, shade: str,
                height: float) -> str:
    """A table of higher ground: its shadow, the strip of cliff at its south-east side, and the lit rim."""
    outline = defs.shape(name, svg.path(path_data, None, 0))

    def moved(length: float) -> str:
        return svg.translate(SHADOW_DIRECTION[0] * length, SHADOW_DIRECTION[1] * length)

    return (svg.use(outline, moved(height * 1.9), fill=shade, stroke=shade, stroke_width=3, opacity=0.42)
            + svg.use(outline, moved(height * 0.8), fill=cliff, stroke=cliff, stroke_width=2)
            + svg.use(outline, moved(height * 0.55), fill="none", stroke=shade, stroke_width=height * 0.5,
                      opacity=0.35, stroke_linecap="butt", stroke_dasharray="4 11 2 7 6 17 3 9")
            + svg.use(outline, fill=top, stroke=rim, stroke_width=1.8, stroke_opacity=0.6))


def sheet_roof(center: Point, radius: float, tones: Sequence[str], sheet_count: int, edge: str) -> str:
    """The cone of a silo: each steel sheet has the brightness of its own direction."""
    paths: dict[str, str] = {}
    for index in range(sheet_count):
        start = index * 360 / sheet_count
        lit = (1 + math.cos(math.radians(start + 180 / sheet_count - 233))) / 2
        uneven = 0.5 if index % 3 == 0 else 0
        tone = tones[min(int(lit * (len(tones) - 0.01) + uneven), len(tones) - 1)]
        paths[tone] = paths.get(tone, "") + svg.polygon_path([
            center, *((center[0] + radius * math.cos(math.radians(turn)), center[1]
                       + radius * math.sin(math.radians(turn)))
                      for turn in (start, start + 360 / sheet_count))])
    return (svg.circle(*center, radius, tones[1], stroke=edge, stroke_width=1.6)
            + "".join(svg.path(path_data, tone, 1) for tone, path_data in paths.items()))


class RoofGroup:
    """Many small roofs, drawn with one path for each tone instead of six elements for each roof."""

    def __init__(self, outline: str = INK) -> None:
        self.outline = outline
        self.shadows = self.edges = ""
        self.slopes: dict[str, str] = {}

    def add(self, center: Point, size: Point, turn: float, tones: Sequence[str], height: float,
            hip: float = 0) -> None:
        """`tones` runs from the slope that is turned away from the light to the one that faces it. With
        `hip` the ridge is shorter than the roof, and two slopes in the middle tone close its ends."""
        half_length, half_width = size[0] / 2, size[1] / 2
        corners = self._ground_plan(center, size, turn, height)
        ridge_end = half_length - hip * half_width
        ridge = turned([(-ridge_end, 0), (ridge_end, 0)], center, turn)
        for first, second, facing in ((corners[0], corners[1], turn - 90),
                                      (corners[3], corners[2], turn + 90)):
            lit = (1 + math.cos(math.radians(facing + 127))) / 2
            self._paint(tones[min(int(lit * len(tones)), len(tones) - 1)],
                        (first, second, ridge[1], ridge[0]))
        if hip:
            for first, second, end in ((corners[1], corners[2], ridge[1]),
                                       (corners[3], corners[0], ridge[0])):
                self._paint(tones[len(tones) // 2], (first, second, end))

    def add_arched(self, center: Point, size: Point, turn: float, tones: Sequence[str],
                   height: float) -> None:
        """A roof that is bent along its length, as on barns and wagons: one strip for each of the `tones`,
        from the lit long side to the dark one."""
        self._ground_plan(center, size, turn, height)
        lit_first = math.cos(math.radians(turn - 90 + 127)) > 0
        limits = [-math.cos(math.pi * index / len(tones)) * size[1] / 2 for index in range(len(tones) + 1)]
        for tone, upper, lower in zip(tones if lit_first else tones[::-1], limits, limits[1:]):
            self._paint(tone, turned([(-size[0] / 2, upper), (size[0] / 2, upper), (size[0] / 2, lower),
                                      (-size[0] / 2, lower)], center, turn))

    def _ground_plan(self, center: Point, size: Point, turn: float, height: float) -> list[Point]:
        half_length, half_width = size[0] / 2, size[1] / 2
        corners = turned([(-half_length, -half_width), (half_length, -half_width),
                          (half_length, half_width), (-half_length, half_width)], center, turn)
        moved = [(place[0] + SHADOW_DIRECTION[0] * height, place[1] + SHADOW_DIRECTION[1] * height)
                 for place in corners]
        self.shadows += svg.polygon_path(convex_hull([*corners, *moved]))
        self.edges += svg.polygon_path(corners)
        return corners

    def _paint(self, tone: str, outline: Sequence[Point]) -> None:
        self.slopes[tone] = self.slopes.get(tone, "") + svg.polygon_path(outline)

    @property
    def markup(self) -> str:
        return (svg.path(self.shadows, self.outline, 0, opacity=0.5)
                + svg.path(self.edges, None, 0, stroke=self.outline, stroke_width=1.6)
                + "".join(svg.path(path_data, tone, 0) for tone, path_data in self.slopes.items()))
