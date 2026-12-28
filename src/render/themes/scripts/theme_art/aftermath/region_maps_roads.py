"""The roads of the region maps: worn asphalt with a pale edge, and cracks. At
every level marker the road widens into a turnout of the same asphalt."""

from __future__ import annotations

import math
import random
from collections.abc import Iterable, Sequence
from typing import NamedTuple

from .. import svg
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from .region_maps_parts import WORLD, dots, stroke_layers

TENSION = 0.6
TURNOUT_RADIUS = 39


class RoadTones(NamedTuple):
    shade: str
    edge: str
    asphalt: str
    worn: str


def curve_places(points: Sequence[Point], spacing: float,
                 tension: float = TENSION) -> list[tuple[Point, float]]:
    """Places on the curve that svg.smooth_path draws, with the direction in degrees at each of them."""
    fine: list[Point] = [points[0]]
    for index in range(len(points) - 1):
        before, start = points[max(index - 1, 0)], points[index]
        end, after = points[index + 1], points[min(index + 2, len(points) - 1)]
        first = [start[axis] + (end[axis] - before[axis]) * tension / 6 for axis in (0, 1)]
        second = [end[axis] - (after[axis] - start[axis]) * tension / 6 for axis in (0, 1)]
        for step in range(1, 21):
            share = step / 20
            rest = 1 - share
            fine.append(tuple(rest ** 3 * start[axis] + 3 * rest * rest * share * first[axis]
                              + 3 * rest * share * share * second[axis] + share ** 3 * end[axis]
                              for axis in (0, 1)))
    places, travelled, wanted = [], 0.0, 0.0
    for start, end in zip(fine, fine[1:]):
        length = math.dist(start, end)
        while length and wanted <= travelled + length:
            share = (wanted - travelled) / length
            places.append(((start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share),
                           math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))))
            wanted += spacing
        travelled += length
    return places


def beside(place: Point, degrees: float, along: float, across: float) -> Point:
    """The point this far along a direction and to the right of it."""
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return place[0] + along * cosine - across * sine, place[1] + along * sine + across * cosine


def sand_tongue(place: Point, degrees: float, half_width: float, length: float, reach: float,
                side: int, lean: float = 0.0) -> list[Point]:
    """A drift that starts at one side of a road and tapers to nothing at both ends."""
    return [beside(place, degrees, along * length, side * (half_width - share * reach))
            for along, share in ((-0.5, -0.1), (-0.22 + lean / 2, 0.55), (lean, 1), (0.24 + lean / 2, 0.5),
                                 (0.5, -0.1))]


def cracks_across(source: random.Random, places: Iterable[tuple[Point, float]], half_width: float) -> str:
    path_data = ""
    for place, degrees in places:
        lean = source.uniform(-7, 7)
        joints = [beside(place, degrees, lean * share + source.uniform(-2, 2), share * half_width)
                  for share in (-0.95, -0.2, source.uniform(0.4, 0.95))]
        path_data += svg.polygon_path(joints, False)
        if source.random() < 0.6:
            path_data += svg.polygon_path([joints[1], beside(joints[1], degrees, source.choice((-13, 12)),
                                                             source.uniform(-4, 4))], False)
    return path_data


def road_flares(nodes: Iterable[Point], roads: Sequence[tuple[Sequence[Point], float]],
                reach: int) -> str:
    """What joins the round turnout of a node to each road that leaves it: the edge swings in to the road's
    own width within `reach`, without a corner. `roads` holds lines with their widths."""
    curves = [(curve_places(line, 1), width) for line, width in roads]
    path_data = ""
    for node in nodes:
        for places, width in curves:
            middle = min(range(len(places)), key=lambda index: math.dist(places[index][0], node))
            if math.dist(places[middle][0], node) > 3:
                continue
            for direction in (-1, 1):
                if not 0 <= middle + direction * reach < len(places):
                    continue
                far, far_degrees = places[middle + direction * reach]
                away = math.degrees(math.atan2(far[1] - node[1], far[0] - node[0]))
                along = far_degrees if direction > 0 else far_degrees + 180
                left, right = ([beside(far, along, 0, side * width / 2),
                                beside(node, away, reach * 0.6, side * width * 0.62),
                                polar(TURNOUT_RADIUS, away + side * 52, node)]
                               for side in (1, -1))
                path_data += (f"M{svg.numbers(left[0], 0)}Q{svg.numbers((*left[1], *left[2]), 0)}"
                              f"L{svg.numbers(right[2], 0)}Q{svg.numbers((*right[1], *right[0]), 0)}Z")
    return path_data


def worn_roads(defs: UnitDefs, seed: str, main: Sequence[Point], lanes: Sequence[Sequence[Point]],
               nodes: Sequence[Point], tones: RoadTones, width: float = 27, lane_width: float = 18,
               reach: int = 78) -> str:
    """The main road and its side lanes, with a turnout at each of the `nodes`. All edges come before all
    surfaces, so the junctions stay open."""
    source = seeded_random(WORLD, seed, "road")
    road = defs.shape("road", svg.path(svg.smooth_path(main, False, TENSION), "none", 0))
    lane = defs.shape("lane", svg.path("".join(svg.smooth_path(line, False, TENSION) for line in lanes),
                                       "none", 0))
    places = curve_places(main, 1)
    crack_places = []
    position = 24.0
    while position < len(places):
        crack_places.append(places[int(position)])
        position += source.uniform(140, 210)
    crack = defs.shape("rifts", svg.path(cracks_across(source, crack_places, width / 2), "none", 0))
    flares = defs.shape("flares", svg.path(
        road_flares(nodes, [(main, width), *((line, lane_width) for line in lanes)], reach), None, 0))
    turnout = defs.shape("turnouts", svg.path(dots(nodes), None, 0))

    def ground_layer(tone: str, extra: float) -> str:
        """Lanes, road and turnouts as one area, a little wider than the asphalt."""
        return svg.group(svg.use(lane, stroke_width=lane_width + extra)
                         + svg.use(road, stroke_width=width + extra)
                         + svg.use(flares, fill=tone, stroke_width=extra)
                         + svg.use(turnout, stroke_width=2 * TURNOUT_RADIUS + extra),
                         None, stroke=tone)

    # The painted edge line is what stays of a wider dashed line when the asphalt covers its middle.
    paint = svg.use(road, stroke=tones.edge, stroke_width=width - 4.5, opacity=0.5, stroke_linecap="butt",
                    stroke_dasharray="34 9 12 22 50 30 7 16")
    return (ground_layer(tones.edge, 3.6) + ground_layer(tones.asphalt, 0) + paint
            + svg.use(road, stroke=tones.asphalt, stroke_width=width - 6.5)
            + svg.use(turnout, stroke=tones.asphalt, stroke_width=2 * TURNOUT_RADIUS)
            + stroke_layers(road, ((tones.worn, width * 0.5, 0.42),))
            + stroke_layers(lane, ((tones.worn, lane_width * 0.5, 0.42),))
            + stroke_layers(crack, ((tones.shade, 1.4, 0.7), (tones.edge, 0.6, 0.3, 0.9, 1.1))))
