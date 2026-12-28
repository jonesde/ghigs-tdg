"""SVG primitives with compact number formatting.

Paint goes into keyword arguments that become attributes: `stroke_width=1` is written as
stroke-width="1". A value of None leaves the attribute out, so `fill=None` inherits the fill
of the surrounding group.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

Point = tuple[float, float]


def number(value: float, digits: int = 2) -> str:
    text = f"{round(float(value), digits):.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        return "0"
    if text.startswith("0."):
        return text[1:]
    if text.startswith("-0."):
        return "-" + text[2:]
    return text


def numbers(values: Iterable[float], digits: int = 2) -> str:
    """Coordinates in a row. A minus sign separates them as well as a space does."""
    text = ""
    for value in values:
        formatted = number(value, digits)
        text += formatted if not text or formatted.startswith("-") else " " + formatted
    return text


def element(name: str, attributes: dict[str, object], content: str = "") -> str:
    parts = [f"<{name}"]
    for key, value in attributes.items():
        if value is None:
            continue
        text = number(value) if isinstance(value, (int, float)) else str(value)
        parts.append(f' {key.replace("_", "-")}="{text}"')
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


def path(path_data: str, fill: str | None, **paint: object) -> str:
    return element("path", {"d": path_data, "fill": fill, **paint})


def line(start_x: float, start_y: float, end_x: float, end_y: float, stroke: str | None,
         stroke_width: float | None, **paint: object) -> str:
    return element("path", {"d": f"M{numbers((start_x, start_y))}L{numbers((end_x, end_y))}",
                            "stroke": stroke, "stroke_width": stroke_width, **paint})


def polygon(points: Sequence[Point], fill: str | None, **paint: object) -> str:
    return path(polygon_path(points), fill, **paint)


def polyline(points: Sequence[Point], stroke: str | None, stroke_width: float | None,
             **paint: object) -> str:
    return element("path", {"d": polygon_path(points, closed=False), "fill": "none",
                            "stroke": stroke, "stroke_width": stroke_width, **paint})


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
    return element("use", {"href": f"#{identifier}", "transform": transform, **paint})


def translate(offset_x: float, offset_y: float = 0) -> str:
    return f"translate({number(offset_x)} {number(offset_y)})"


def rotate(degrees: float, pivot_x: float = 0, pivot_y: float = 0) -> str:
    pivot = f" {number(pivot_x)} {number(pivot_y)}" if pivot_x or pivot_y else ""
    return f"rotate({number(degrees)}{pivot})"


def scale(factor_x: float, factor_y: float | None = None) -> str:
    return f"scale({number(factor_x)}{'' if factor_y is None else ' ' + number(factor_y)})"
