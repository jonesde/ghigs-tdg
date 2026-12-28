"""Gradients, outlines and light.

Two families of helpers, and the choice between them is the light rule of MapThemeHowTo.md:

- `height_*` is for parts that rotate (turrets, shots, enemies, flying chips). Brightness follows
  height alone, so the picture is the same at every heading.
- `lit_*` is for parts that never rotate (mounts, bases, sites, spawns, decorations). Their light
  comes from the north-west.
"""

from __future__ import annotations

from collections.abc import Sequence

from . import svg
from .color import Ramp
from .outline import inset_outline, signed_area
from .svg import Point
from .worlds import id_prefix

GradientStop = tuple[float, str] | tuple[float, str, float]

# The renderer casts every shadow in this direction, so painted shadows inside a picture that
# never rotates have to match it.
SHADOW_DIRECTION = (0.6, 0.8)
SHADOW_OPACITY = 0.35


class UnitDefs:
    """The gradients and shared shapes of one unit. Ids start with the world and the unit, because the
    page holds all units of a theme at once. The markup goes into the unit's `defs` field, or into the
    image for kinds that have no such field."""

    def __init__(self, world_folder: str, unit: str) -> None:
        self.prefix = id_prefix(world_folder, unit)
        self._entries: dict[str, str] = {}

    @property
    def markup(self) -> str:
        return "".join(self._entries.values())

    def _store(self, name: str, tag: str, attributes: dict[str, object], content: str) -> str:
        identifier = self.prefix + name
        entry = svg.element(tag, {"id": identifier, **attributes}, content)
        if self._entries.setdefault(identifier, entry) != entry:
            raise ValueError(f"{identifier} is defined twice with different content")
        return identifier

    def _gradient(self, name: str, tag: str, geometry: dict[str, object],
                  stops: Sequence[GradientStop]) -> str:
        content = "".join(
            svg.element("stop", {"offset": stop[0], "stop_color": stop[1],
                                 "stop_opacity": stop[2] if len(stop) > 2 else None})
            for stop in stops)
        return f"url(#{self._store(name, tag, geometry, content)})"

    def linear(self, name: str, start: Point, end: Point, stops: Sequence[GradientStop],
               spread: str | None = None, box_relative: bool = False) -> str:
        """Coordinates are those of the shape that uses the gradient. With `box_relative` they are shares
        of its box, so one gradient shades many shapes of any size. A `spread` of "repeat" or "reflect"
        goes on beyond both ends, for corrugated iron or planks."""
        geometry = {"gradientUnits": None if box_relative else "userSpaceOnUse", "x1": start[0],
                    "y1": start[1], "x2": end[0], "y2": end[1], "spreadMethod": spread}
        return self._gradient(name, "linearGradient", geometry, stops)

    def radial(self, name: str, center: Point, radius: float, stops: Sequence[GradientStop],
               focus: Point | None = None, spread: str | None = None) -> str:
        geometry = {"gradientUnits": "userSpaceOnUse", "cx": center[0], "cy": center[1], "r": radius,
                    "fx": focus[0] if focus else None, "fy": focus[1] if focus else None,
                    "spreadMethod": spread}
        return self._gradient(name, "radialGradient", geometry, stops)

    def height_dome(self, name: str, ramp: Ramp, center: Point, radius: float) -> str:
        """A rounded top: light in the middle, dark at the rim."""
        return self.radial(name, center, radius, ((0, ramp.light), (0.55, ramp.mid), (1, ramp.shadow)))

    def height_barrel(self, name: str, ramp: Ramp, half_width: float) -> str:
        """A round bar that lies along X, centered on the axis."""
        return self.linear(name, (0, -half_width), (0, half_width),
                           ((0, ramp.shadow), (0.3, ramp.mid), (0.5, ramp.light), (0.7, ramp.mid),
                            (1, ramp.shadow)))

    def height_axle(self, name: str, ramp: Ramp, center_x: float, half_length: float) -> str:
        """A round bar that lies across X."""
        return self.linear(name, (center_x - half_length, 0), (center_x + half_length, 0),
                           ((0, ramp.shadow), (0.5, ramp.light), (1, ramp.shadow)))

    def height_slope(self, name: str, ramp: Ramp, low_x: float, high_x: float) -> str:
        """A surface that rises along X from `low_x` to `high_x`."""
        return self.linear(name, (low_x, 0), (high_x, 0),
                           ((0, ramp.shadow), (0.6, ramp.mid), (1, ramp.light)))

    def lit_dome(self, name: str, ramp: Ramp, center: Point, radius: float) -> str:
        focus = (center[0] - radius * 0.4, center[1] - radius * 0.4)
        return self.radial(name, center, radius, ((0, ramp.light), (0.5, ramp.mid), (1, ramp.shadow)),
                           focus)

    def lit_plate(self, name: str, ramp: Ramp, origin: Point, size: Point) -> str:
        """A flat plate, slightly brighter at its north-west corner."""
        return self.linear(name, origin, (origin[0] + size[0], origin[1] + size[1]),
                           ((0, ramp.light), (0.35, ramp.mid), (1, ramp.shadow)))

    def shape(self, name: str, markup: str) -> str:
        """Shares one drawing between the frames of a unit. Returns the id for svg.use, which is
        the cheapest way to keep an enemy with 11 frames inside its byte budget."""
        return self._store(name, "g", {}, markup)

    def mirrored_shape(self, name: str, upper_half: str) -> str:
        """`shape` for a part that is symmetric about the X axis: one half is stored once and placed
        twice. Leave the paint out of `upper_half` and give it to svg.use, then the ink, the edge line and
        the fill of the part share one outline."""
        half = self.shape(name + "-half", upper_half)
        return self.shape(name, svg.use(half) + svg.use(half, "scale(1 -1)"))

    def placed_pair(self, name: str, markup: str) -> str:
        """A part and its mirror image, written once inside the frame itself. All frames of a unit are on
        the page at once, so `name` has to be different in every frame: add Pose.name or the fire state."""
        identifier = self.prefix + name
        return svg.group(markup, None, id=identifier) + svg.use(identifier, "scale(1 -1)")

    def clip(self, name: str, markup: str) -> str:
        """Returns the value for a `clip_path` attribute."""
        return f"url(#{self._store(name, 'clipPath', {}, markup)})"


def ink_line(ink: str, width: float = 1.0) -> dict[str, object]:
    """Paint attributes for a dark line of this width around any shape, outside its own outline:
    `svg.path(outline, fill, **ink_line(INK))`."""
    return {"stroke": ink, "stroke_width": width * 2, "paint_order": "stroke"}


def edged_outline(points: Sequence[Point], fill: str, ink: str, edge: str, ink_width: float = 1.0,
                  edge_width: float = 0.7, smooth: bool = False) -> str:
    """A body with a dark line outside and a light line directly inside it. The light line is what
    shows the silhouette on a dark lane, where ink alone has no contrast.

    `points` is the border between ink and edge, so the picture reaches `ink_width` further."""
    write = svg.smooth_path if smooth else svg.polygon_path
    return (svg.path(write(points), edge, **ink_line(ink, ink_width))
            + svg.path(write(inset_outline(points, edge_width)), fill))


def edged_ellipse(center: Point, radius_x: float, radius_y: float, fill: str, ink: str, edge: str,
                  ink_width: float = 1.0, edge_width: float = 0.7) -> str:
    return (svg.ellipse(*center, radius_x, radius_y, edge, **ink_line(ink, ink_width))
            + svg.ellipse(*center, radius_x - edge_width, radius_y - edge_width, fill))


def edged_rect(origin: Point, size: Point, fill: str, ink: str, edge: str, radius: float = 0,
               ink_width: float = 1.0, edge_width: float = 0.7) -> str:
    return (svg.rect(*origin, *size, edge, radius, **ink_line(ink, ink_width))
            + svg.rect(origin[0] + edge_width, origin[1] + edge_width, size[0] - 2 * edge_width,
                       size[1] - 2 * edge_width, fill, max(radius - edge_width, 0)))


def lit_edges(points: Sequence[Point], light: str, shadow: str, width: float = 0.8) -> str:
    """The bevel of a raised plate, directly inside its outline: edges that face north or west
    are light, the others dark."""
    inner = inset_outline(points, width)
    count = len(points)
    turn = 1 if signed_area(points) > 0 else -1
    colors = []
    for index in range(count):
        start, end = points[index], points[(index + 1) % count]
        outward_x, outward_y = (end[1] - start[1]) * turn, (start[0] - end[0]) * turn
        colors.append(light if outward_x + outward_y < 0 else shadow)
    # Starts where the color changes, so that each color is one band without inner borders.
    first = next((index for index in range(count) if colors[index] != colors[index - 1]), 0)
    markup = ""
    band_start = first
    for step in range(first + 1, first + count + 1):
        if step < first + count and colors[step % count] == colors[band_start % count]:
            continue
        band = [index % count for index in range(band_start, step + 1)]
        outline = [points[index] for index in band] + [inner[index] for index in reversed(band)]
        markup += svg.polygon(outline, colors[band_start % count])
        band_start = step
    return markup


def painted_shadow(path_data: str, height: float, opacity: float = SHADOW_OPACITY) -> str:
    """The shadow one part casts on another inside a picture that never rotates. Unit shadows are
    cast by the renderer and are never painted."""
    offset = svg.translate(SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height)
    return svg.path(path_data, "#000", opacity=opacity, transform=offset)


def mirrored_pair(markup: str) -> str:
    """A part and its mirror image about the X axis, such as two wheels. The markup is written twice. For
    a long one use UnitDefs.mirrored_shape, or placed_pair when it differs in every frame."""
    return markup + svg.group(markup, "scale(1 -1)")
