"""Where the ink of a picture lands: its box, and its reach from the origin.

Curves are walked in small steps instead of being solved, transforms are applied, `<use>` is
followed, a clip path limits what it clips, and a stroke grows a shape by half its width. That
last rule is exact only for round joins and caps, which every wrapper in images.py sets.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from typing import NamedTuple

from .svg import Point

Matrix = tuple[float, float, float, float, float, float]
Box = tuple[float, float, float, float]
Element = ElementTree.Element

IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
PATH_COMMAND = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")
TRANSFORM_OPERATION = re.compile(r"(\w+)\s*\(([^)]*)\)")
CLIP_REFERENCE = re.compile(r"url\(#([^)]+)\)")
ARGUMENT_COUNTS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
CURVE_STEPS = 48
NOT_DRAWN_TAGS = {"defs", "linearGradient", "radialGradient", "clipPath", "pattern", "mask", "symbol"}

# Below this opacity a player cannot see where a shape ends.
FAINT_OPACITY = 0.04


class Paint(NamedTuple):
    fill: str = "#000"
    stroke: str = "none"
    stroke_width: float = 1.0
    opacity: float = 1.0

    def inherited_by(self, node: Element) -> Paint:
        return Paint(node.get("fill", self.fill), node.get("stroke", self.stroke),
                     float(node.get("stroke-width", self.stroke_width)),
                     self.opacity * float(node.get("opacity", 1)))


class InkShape(NamedTuple):
    """One shape after its transforms: points on its outline, the growth its stroke adds, and
    the box its clip path leaves."""

    points: list[Point]
    growth: float
    clip_box: Box | None

    @property
    def box(self) -> Box:
        box = _bounds(self.points, self.growth)
        return box if self.clip_box is None else _intersection(box, self.clip_box)

    @property
    def reach(self) -> float:
        return max(math.hypot(*point) for point in self.points) + self.growth


def frame_ink_box(markup: str, defs: str = "") -> Box:
    """(minimum x, minimum y, maximum x, maximum y) in the units of the image's own box."""
    boxes = [shape.box for shape in ink_shapes(markup, defs)]
    if not boxes:
        raise ValueError("the picture has no measurable ink")
    return (min(box[0] for box in boxes), min(box[1] for box in boxes),
            max(box[2] for box in boxes), max(box[3] for box in boxes))


def frame_ink_reach(markup: str, defs: str = "") -> float:
    """The largest distance of ink from the origin, which is what a turning part sweeps. A clip
    path is ignored here, so clipped ink can be reported too far out, never too near."""
    return max((shape.reach for shape in ink_shapes(markup, defs)), default=0.0)


def ink_shapes(markup: str, defs: str = "") -> list[InkShape]:
    root = ElementTree.fromstring(f"<svg><defs>{defs}</defs>{markup}</svg>")
    named = {node.get("id", ""): node for node in root.iter() if node.get("id")}
    shapes: list[InkShape] = []
    _collect(root, IDENTITY, Paint(), None, named, shapes)
    return shapes


def _collect(node: Element, outer: Matrix, outer_paint: Paint, clip_box: Box | None,
             named: dict[str, Element], shapes: list[InkShape]) -> None:
    if node.tag in NOT_DRAWN_TAGS:
        return
    matrix = _multiply(outer, _matrix_from(node.get("transform", "")))
    paint = outer_paint.inherited_by(node)
    clip_reference = CLIP_REFERENCE.search(node.get("clip-path", ""))
    if clip_reference and clip_reference[1] in named:
        own_box = _clip_box(named[clip_reference[1]], matrix)
        clip_box = own_box if clip_box is None else _intersection(own_box, clip_box)

    if node.tag == "use":
        target = named.get(node.get("href", "").lstrip("#"))
        if target is None:
            raise ValueError(f"use refers to {node.get('href')!r}, which is not defined")
        placed = _multiply(matrix, (1.0, 0.0, 0.0, 1.0, _value(node, "x"), _value(node, "y")))
        _collect(target, placed, paint, clip_box, named, shapes)
        return

    has_ink = paint.opacity >= FAINT_OPACITY and (paint.fill, paint.stroke) != ("none", "none")
    points = _outline_points(node) if has_ink else []
    if points:
        growth = 0.0 if paint.stroke == "none" else paint.stroke_width / 2 * _largest_scale(matrix)
        shapes.append(InkShape([_apply(matrix, point) for point in points], growth, clip_box))
    for child in node:
        _collect(child, matrix, paint, clip_box, named, shapes)


def _clip_box(clip_node: Element, matrix: Matrix) -> Box:
    points = [_apply(_multiply(matrix, _matrix_from(child.get("transform", ""))), point)
              for child in clip_node.iter() for point in _outline_points(child)]
    return _bounds(points, 0.0)


def _bounds(points: Sequence[Point], growth: float) -> Box:
    horizontal = [point[0] for point in points]
    vertical = [point[1] for point in points]
    return (min(horizontal) - growth, min(vertical) - growth,
            max(horizontal) + growth, max(vertical) + growth)


def _intersection(first: Box, second: Box) -> Box:
    left, top = max(first[0], second[0]), max(first[1], second[1])
    return left, top, max(left, min(first[2], second[2])), max(top, min(first[3], second[3]))


def _value(node: Element, name: str) -> float:
    return float(node.get(name, 0))


def _outline_points(node: Element) -> list[Point]:
    if node.tag == "path":
        return path_points(node.get("d", ""))
    if node.tag in ("polygon", "polyline"):
        values = [float(value) for value in NUMBER.findall(node.get("points", ""))]
        return list(zip(values[::2], values[1::2]))
    if node.tag == "line":
        return [(_value(node, "x1"), _value(node, "y1")), (_value(node, "x2"), _value(node, "y2"))]
    if node.tag == "circle":
        return _ellipse_outline(node, _value(node, "r"), _value(node, "r"))
    if node.tag == "ellipse":
        return _ellipse_outline(node, _value(node, "rx"), _value(node, "ry"))
    if node.tag == "rect":
        return _rect_outline(node)
    return []


def _ellipse_outline(node: Element, radius_x: float, radius_y: float) -> list[Point]:
    center_x, center_y = _value(node, "cx"), _value(node, "cy")
    step = math.pi / CURVE_STEPS
    return [(center_x + radius_x * math.cos(step * index), center_y + radius_y * math.sin(step * index))
            for index in range(CURVE_STEPS * 2)]


def _rect_outline(node: Element) -> list[Point]:
    left, top = _value(node, "x"), _value(node, "y")
    width, height = _value(node, "width"), _value(node, "height")
    radius = min(_value(node, "rx"), width / 2, height / 2)
    points = []
    for center_x, center_y, start in ((left + width - radius, top + height - radius, 0),
                                      (left + radius, top + height - radius, 90),
                                      (left + radius, top + radius, 180),
                                      (left + width - radius, top + radius, 270)):
        for degrees in range(start, start + 91, 10):
            radians = math.radians(degrees)
            points.append((center_x + radius * math.cos(radians), center_y + radius * math.sin(radians)))
    return points


def path_points(path_data: str) -> list[Point]:
    points: list[Point] = []
    position = subpath_start = (0.0, 0.0)
    # The last control point, which S and T mirror. None when the last command was no curve of
    # the same kind.
    control: tuple[str, Point] | None = None
    for letter, argument_text in PATH_COMMAND.findall(path_data):
        command, relative = letter.upper(), letter.islower()
        if command == "Z":
            position, control = subpath_start, None
            continue
        values = [float(value) for value in NUMBER.findall(argument_text)]
        width = ARGUMENT_COUNTS[command]
        if not values or len(values) % width:
            raise ValueError(f"path command {letter} has {len(values)} numbers")
        for first in range(0, len(values), width):
            arguments = _absolute(command, values[first:first + width], position, relative)
            if command == "M" and first == 0:
                subpath_start = (arguments[0], arguments[1])
            if command == "A":
                points += _arc_outline(position, arguments)
                position, control = (arguments[5], arguments[6]), None
                continue
            controls = [(arguments[index], arguments[index + 1]) for index in range(0, len(arguments), 2)]
            if command in ("S", "T"):
                kind = "C" if command == "S" else "Q"
                mirrored = position
                if control and control[0] == kind:
                    mirrored = (2 * position[0] - control[1][0], 2 * position[1] - control[1][1])
                controls.insert(0, mirrored)
            if len(controls) > 1:
                points += _bezier_outline([position, *controls])
                control = ("C" if len(controls) == 3 else "Q", controls[-2])
            else:
                points.append(controls[0])
                control = None
            position = controls[-1]
    return points


def _absolute(command: str, values: list[float], position: Point, relative: bool) -> list[float]:
    """Arguments as absolute coordinates. H and V become a full point."""
    offset_x, offset_y = position if relative else (0.0, 0.0)
    if command == "H":
        return [values[0] + offset_x, position[1]]
    if command == "V":
        return [position[0], values[0] + offset_y]
    if command == "A":
        return [*values[:5], values[5] + offset_x, values[6] + offset_y]
    return [value + (offset_y if index % 2 else offset_x) for index, value in enumerate(values)]


def _bezier_outline(controls: list[Point]) -> list[Point]:
    outline = []
    for step in range(CURVE_STEPS + 1):
        ratio = step / CURVE_STEPS
        level = controls
        while len(level) > 1:
            level = [(start[0] + (end[0] - start[0]) * ratio, start[1] + (end[1] - start[1]) * ratio)
                     for start, end in zip(level, level[1:])]
        outline.append(level[0])
    return outline


def _arc_outline(start: Point, arguments: list[float]) -> list[Point]:
    """Endpoint to center conversion as in the SVG implementation notes."""
    radius_x, radius_y, tilt_degrees, large_arc, sweep, end_x, end_y = arguments
    end = (end_x, end_y)
    if start == end or not radius_x or not radius_y:
        return [start, end]
    cosine, sine = math.cos(math.radians(tilt_degrees)), math.sin(math.radians(tilt_degrees))
    half_x, half_y = (start[0] - end_x) / 2, (start[1] - end_y) / 2
    local_x, local_y = cosine * half_x + sine * half_y, cosine * half_y - sine * half_x
    excess = (local_x / radius_x) ** 2 + (local_y / radius_y) ** 2
    if excess > 1:
        radius_x, radius_y = radius_x * math.sqrt(excess), radius_y * math.sqrt(excess)
        excess = 1.0
    factor = math.sqrt(max(1 / excess - 1, 0.0)) * (-1 if bool(large_arc) == bool(sweep) else 1)
    prime_x, prime_y = factor * radius_x * local_y / radius_y, -factor * radius_y * local_x / radius_x
    center_x = cosine * prime_x - sine * prime_y + (start[0] + end_x) / 2
    center_y = sine * prime_x + cosine * prime_y + (start[1] + end_y) / 2
    start_angle = math.atan2((local_y - prime_y) / radius_y, (local_x - prime_x) / radius_x)
    end_angle = math.atan2((-local_y - prime_y) / radius_y, (-local_x - prime_x) / radius_x)
    span = end_angle - start_angle
    if sweep and span < 0:
        span += 2 * math.pi
    if not sweep and span > 0:
        span -= 2 * math.pi
    outline = []
    for step in range(CURVE_STEPS * 2 + 1):
        angle = start_angle + span * step / (CURVE_STEPS * 2)
        along_x, along_y = radius_x * math.cos(angle), radius_y * math.sin(angle)
        outline.append((center_x + cosine * along_x - sine * along_y,
                        center_y + sine * along_x + cosine * along_y))
    return outline


def _multiply(left: Matrix, right: Matrix) -> Matrix:
    return (left[0] * right[0] + left[2] * right[1], left[1] * right[0] + left[3] * right[1],
            left[0] * right[2] + left[2] * right[3], left[1] * right[2] + left[3] * right[3],
            left[0] * right[4] + left[2] * right[5] + left[4],
            left[1] * right[4] + left[3] * right[5] + left[5])


def _apply(matrix: Matrix, point: Point) -> Point:
    return (matrix[0] * point[0] + matrix[2] * point[1] + matrix[4],
            matrix[1] * point[0] + matrix[3] * point[1] + matrix[5])


def _largest_scale(matrix: Matrix) -> float:
    return max(math.hypot(matrix[0], matrix[1]), math.hypot(matrix[2], matrix[3]))


def _matrix_from(transform: str) -> Matrix:
    matrix = IDENTITY
    for name, argument_text in TRANSFORM_OPERATION.findall(transform):
        values = [float(value) for value in NUMBER.findall(argument_text)]
        if name == "translate":
            step = (1.0, 0.0, 0.0, 1.0, values[0], values[1] if len(values) > 1 else 0.0)
        elif name == "scale":
            step = (values[0], 0.0, 0.0, values[1] if len(values) > 1 else values[0], 0.0, 0.0)
        elif name == "rotate":
            cosine, sine = math.cos(math.radians(values[0])), math.sin(math.radians(values[0]))
            pivot = (values[1], values[2]) if len(values) > 2 else (0.0, 0.0)
            step = (cosine, sine, -sine, cosine, pivot[0] - cosine * pivot[0] + sine * pivot[1],
                    pivot[1] - sine * pivot[0] - cosine * pivot[1])
        elif name == "matrix":
            step = tuple(values)
        else:
            raise ValueError(f"transform {name} is not measured")
        matrix = _multiply(matrix, step)
    return matrix
