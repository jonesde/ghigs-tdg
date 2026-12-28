"""SVG primitives with compact number formatting.

Paint goes into keyword arguments that become attributes: `stroke_width=1` is written as
stroke-width='1'. A value of None leaves the attribute out, so `fill=None` inherits the fill
of the surrounding group.

Path data may have any form. `path` and everything that draws with it write the shortest relative
form, so there is nothing to gain from writing path data by hand in a short way. `digits` is the
number of decimals: two for units, one for large faint marks. The image wrappers of ground, region maps
and menus round to one decimal by themselves.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from .path_data import NUMBER, compact_path, grid_step, grid_text

Point = tuple[float, float]

OFFSET_ONLY = re.compile(rf"translate\(({NUMBER.pattern})(?:[ ,]?({NUMBER.pattern}))?\)")


def number(value: float, digits: int = 2) -> str:
    return grid_text(grid_step(value, 10 ** digits), digits)


def numbers(values: Iterable[float], digits: int = 2) -> str:
    """Coordinates in a row. A minus sign separates them as well as a space does."""
    text = ""
    for value in values:
        formatted = number(value, digits)
        text += formatted if not text or formatted.startswith("-") else " " + formatted
    return text


def element(name: str, attributes: dict[str, object], content: str = "") -> str:
    """A theme file stores its pictures as JSON strings, where every double quote costs a second
    character. So all attributes stand in single quotes, except the ids, which the tests look for."""
    parts = [f"<{name}"]
    for key, value in attributes.items():
        if value is None or key == "transform" and not value:
            continue
        text = number(value) if isinstance(value, (int, float)) else str(value)
        quote = '"' if key == "id" else "'"
        parts.append(f" {key.replace('_', '-')}={quote}{text}{quote}")
    parts.append(f">{content}</{name}>" if content else "/>")
    return "".join(parts)


def group(content: str, transform: str | None = None, **paint: object) -> str:
    if not content:
        return ""
    return element("g", {"transform": transform, **paint}, content)


def ellipse(center_x: float, center_y: float, radius_x: float, radius_y: float,
            fill: str | None, **paint: object) -> str:
    return element("ellipse", {"cx": center_x or None, "cy": center_y or None, "rx": radius_x,
                               "ry": radius_y, "fill": fill, **paint})


def circle(center_x: float, center_y: float, radius: float, fill: str | None,
           **paint: object) -> str:
    return element("circle", {"cx": center_x or None, "cy": center_y or None, "r": radius,
                              "fill": fill, **paint})


def rect(origin_x: float, origin_y: float, width: float, height: float, fill: str | None,
         radius: float = 0, **paint: object) -> str:
    return element("rect", {"x": origin_x or None, "y": origin_y or None, "width": width,
                            "height": height, "rx": radius or None, "fill": fill, **paint})


def path(path_data: str, fill: str | None, digits: int = 2, **paint: object) -> str:
    return element("path", {"d": compact_path(path_data, digits), "fill": fill, **paint})


def line(start_x: float, start_y: float, end_x: float, end_y: float, stroke: str | None,
         stroke_width: float | None, digits: int = 2, **paint: object) -> str:
    return path(polygon_path([(start_x, start_y), (end_x, end_y)], closed=False), None, digits,
                stroke=stroke, stroke_width=stroke_width, **paint)


def polygon(points: Sequence[Point], fill: str | None, digits: int = 2, **paint: object) -> str:
    return path(polygon_path(points), fill, digits, **paint)


def polyline(points: Sequence[Point], stroke: str | None, stroke_width: float | None,
             digits: int = 2, **paint: object) -> str:
    return path(polygon_path(points, closed=False), "none", digits, stroke=stroke,
                stroke_width=stroke_width, **paint)


def polygon_path(points: Sequence[Point], closed: bool = True) -> str:
    first, *rest = points
    path_data = f"M{numbers(first)}L{numbers(value for point in rest for value in point)}"
    return path_data + "Z" if closed else path_data


def smooth_path(points: Sequence[Point], closed: bool = True, tension: float = 1.0) -> str:
    """A curve through every point (Catmull-Rom, written as cubic segments). `tension` 0 gives
    straight edges."""
    count = len(points)
    segments = [f"M{numbers(points[0])}"]
    curve_values: list[float] = []
    for index in range(count if closed else count - 1):
        if closed:
            before, start = points[index - 1], points[index]
            end, after = points[(index + 1) % count], points[(index + 2) % count]
        else:
            before, start = points[max(index - 1, 0)], points[index]
            end, after = points[index + 1], points[min(index + 2, count - 1)]
        curve_values += [
            start[0] + (end[0] - before[0]) * tension / 6, start[1] + (end[1] - before[1]) * tension / 6,
            end[0] - (after[0] - start[0]) * tension / 6, end[1] - (after[1] - start[1]) * tension / 6,
            end[0], end[1],
        ]
    segments.append("C" + numbers(curve_values))
    return "".join(segments) + ("Z" if closed else "")


def use(identifier: str, transform: str | None = None, **paint: object) -> str:
    offset = OFFSET_ONLY.fullmatch(transform or "")
    if not offset:
        return element("use", {"href": f"#{identifier}", "transform": transform, **paint})
    place = {"x": float(offset[1]) or None, "y": float(offset[2] or 0) or None}
    return element("use", {"href": f"#{identifier}", **place, **paint})


# A step that changes nothing is an empty string, which leaves the attribute out.

def translate(offset_x: float, offset_y: float = 0) -> str:
    horizontal, vertical = number(offset_x), number(offset_y)
    if vertical == "0":
        return "" if horizontal == "0" else f"translate({horizontal})"
    return f"translate({horizontal} {vertical})"


def rotate(degrees: float, pivot_x: float = 0, pivot_y: float = 0) -> str:
    turn = number(degrees)
    pivot = f" {number(pivot_x)} {number(pivot_y)}" if pivot_x or pivot_y else ""
    return "" if turn == "0" else f"rotate({turn}{pivot})"


def scale(factor_x: float, factor_y: float | None = None) -> str:
    # The sign stays out of the rounding, so a mirrored part gets exactly the size of its twin.
    horizontal, vertical = (("-" if factor < 0 else "") + number(abs(factor))
                            for factor in (factor_x, factor_x if factor_y is None else factor_y))
    if horizontal == vertical:
        return "" if horizontal == "1" else f"scale({horizontal})"
    return f"scale({horizontal} {vertical})"


def rounded_markup(markup: str, digits: int) -> str:
    """The same picture with `digits` decimals in all paths and offsets. Scales and sizes keep theirs."""
    markup = re.sub(r" d='([^']*)'", lambda found: f" d='{compact_path(found[1], digits)}'", markup)
    markup = re.sub(r" ([xy])='([^']*)'",
                    lambda found: f" {found[1]}='{number(float(found[2]), digits)}'", markup)
    return re.sub(
        r"(translate|rotate)\(([^)]*)\)",
        lambda found: f"{found[1]}({_joined(NUMBER.findall(found[2]), digits)})", markup)


def _joined(values: Iterable[str], digits: int) -> str:
    return " ".join(number(float(value), digits) for value in values)
