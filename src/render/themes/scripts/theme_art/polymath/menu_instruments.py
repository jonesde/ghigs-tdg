"""The drafting instruments and glass solids that lie on the cutting mat of the main menu. They never
rotate, so their light comes from the north-west."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import darken, mix
from ..outline import inset_outline, polar, rounded_path
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from . import palette

INK = palette.INK
SHADOW = "#02100c"
Solid = tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]


def soft_shadow(shape: str, height: float, transform: str = "", strength: float = 0.2) -> str:
    """The shadow of a shared shape, in three steps that grow fainter with their distance. `transform` is
    that of the shape itself, so that a turned part still casts its shadow to the south-east."""
    steps = "".join(
        svg.use(shape, svg.translate(*(round(height * share * part) for part in SHADOW_DIRECTION)) + transform,
                stroke_width=round(1 + height * share * 0.5), opacity=strength)
        for share in (0.35, 0.75, 1.2))
    return svg.group(steps, None, fill=SHADOW, stroke=SHADOW)


def logarithmic_ticks(length: float, reach: float) -> str:
    """The scale of a slide rule, from 1 to 10. `reach` is the length of the longest tick, and negative
    ones point up."""
    ticks = ""
    for index in range(100, 1001, 5):
        value = index / 100
        is_whole, is_half, is_tenth = index % 100 == 0, index % 50 == 0, index % 10 == 0
        if not (is_whole or is_half or (is_tenth and value < 5) or value < 2):
            continue
        share = 1 if is_whole else 0.72 if is_half else 0.48 if is_tenth else 0.3
        ticks += f"M{svg.number(length * math.log10(value), 1)} 0v{svg.number(reach * share, 1)}"
    return ticks


def slide_rule(defs: UnitDefs, place: str) -> str:
    """Two ivory rails, a violet slide between them, and a glass cursor. It lies along X from 0 to 860 and
    is 104 wide."""
    ivory, violet = palette.IVORY, mix(palette.TOWER_COLORS["railgun"], "#8a7a98", 0.35)
    rail = defs.linear("rail", (0, -52), (0, 52), (
        (0, ivory.light), (0.05, ivory.mid), (0.29, mix(ivory.mid, ivory.shadow, 0.25)), (0.3, ivory.shadow),
        (0.7, ivory.light), (0.72, ivory.mid), (0.95, mix(ivory.mid, ivory.shadow, 0.35)),
        (1, ivory.shadow)))
    slide = defs.linear("slide", (0, -20), (0, 20), (
        (0, mix(violet, INK, 0.72)), (0.1, mix(violet, INK, 0.5)), (0.35, mix(violet, INK, 0.22)),
        (0.8, mix(violet, INK, 0.42)), (1, mix(violet, INK, 0.62))))
    glass = defs.linear("glass", (430, -60), (520, 60), (
        (0, "#ffffff", 0.5), (0.35, "#dff6ff", 0.16), (0.36, "#dff6ff", 0.3), (0.55, "#dff6ff", 0.12),
        (1, "#bfe6f2", 0.26)))
    body = defs.shape("rule", svg.rect(0, -52, 860, 104, None, 7))
    tongue = defs.shape("tongue", svg.rect(64, -20, 860, 40, None, 3))
    cursor = defs.shape("cursor", svg.rect(428, -62, 96, 124, None, 6))
    scale = defs.shape("scale", svg.path(logarithmic_ticks(780, -11), "none"))
    steel = palette.STEEL
    rails = "".join(
        svg.rect(436, side, 80, 11, steel.mid, 3, stroke=INK, stroke_width=1.6)
        + svg.line(441, side + 3, 511, side + 3, steel.light, 1.8)
        + "".join(svg.circle(center, side + 5.5, 2.6, steel.shadow) for center in (446, 506))
        for side in (-67, 56))
    return (soft_shadow(body, 16, place) + svg.group(
        svg.use(body, fill=rail, stroke=INK, stroke_width=3)
        + svg.path("M6-49.5H854", "none", stroke="#fffaf0", stroke_width=1.6, opacity=0.8)
        + svg.rect(0, -21.5, 860, 43, mix(ivory.shadow, INK, 0.7))
        + svg.use(tongue, fill=slide, stroke=INK, stroke_width=1.6)
        + svg.line(70, -17, 918, -17, "#f0dcff", 1.2, opacity=0.7)
        + svg.use(scale, "translate(34 -23.5)", stroke=mix(INK, ivory.shadow, 0.25), stroke_width=1.3)
        + svg.use(scale, "translate(34 23.5)scale(1 -1)", stroke=mix(INK, ivory.shadow, 0.25),
                  stroke_width=1.3)
        + svg.use(scale, "translate(98 -18.5)scale(1 -.8)", stroke="#fbf2ff", stroke_width=1.3,
                  opacity=0.85)
        + svg.line(10, -40, 850, -40, ivory.shadow, 1) + svg.line(10, 41, 850, 41, ivory.shadow, 1)
        + svg.use(cursor, "translate(6 -2)", fill=SHADOW, opacity=0.3)
        + svg.use(cursor, fill=glass, stroke=mix(steel.light, INK, 0.2), stroke_width=1.6) + rails
        + svg.line(476, -56, 476, 56, "#c8323c", 1.5), place))


def compass(defs: UnitDefs, hinge: Point, needle_tip: Point, pencil_tip: Point) -> str:
    """A pair of compasses that lies open: two steel legs, a brass head and a brass bow between them."""
    steel, brass = palette.STEEL, palette.BRASS

    def turned(tip: Point) -> tuple[float, str]:
        delta_x, delta_y = tip[0] - hinge[0], tip[1] - hinge[1]
        return math.hypot(delta_x, delta_y), (
            svg.translate(*hinge) + svg.rotate(math.degrees(math.atan2(delta_y, delta_x))))

    length, needle_place = turned(needle_tip)
    pencil_length, pencil_place = turned(pencil_tip)
    polished = defs.linear("steel", (0, -13), (0, 13), (
        (0, steel.shadow), (0.18, steel.mid), (0.36, "#e6edf0"), (0.46, steel.light), (0.52, steel.shadow),
        (0.8, steel.mid), (1, darken(steel.shadow, 0.35))))
    gold = defs.linear("brass", (0, -16), (0, 16), (
        (0, brass.shadow), (0.25, brass.mid), (0.4, "#fbeab4"), (0.55, brass.mid), (1, brass.shadow)))
    waist, end = svg.number(length * 0.62), svg.number(length - 62)
    outline = f"M0-12H{waist}L{end}-7V7L{waist} 12H0Z"
    leg = defs.shape("leg", svg.path(outline, None))
    collar = length - 78

    def limb(place: str, tip: str) -> str:
        return soft_shadow(leg, 13, place) + svg.group(
            tip + svg.use(leg, fill=polished, stroke=INK, stroke_width=2.4)
            + svg.line(40, 0, length * 0.55, 0, steel.shadow, 5, opacity=0.7)
            + svg.line(40, 2.4, length * 0.55, 2.4, steel.light, 1.2, opacity=0.7)
            + svg.rect(collar, -13, 26, 26, gold, 4, stroke=INK, stroke_width=2.2)
            + svg.path(f"M{svg.number(collar + 8)}-12v24m9-24v24", "none", stroke=brass.shadow,
                       stroke_width=1.6), place)

    needle = svg.path(f"M{svg.number(length - 64)}-4L{svg.number(length)} 0 {svg.number(length - 64)} 4z",
                      steel.light, stroke=INK, stroke_width=2)
    wood_end, lead_end = pencil_length - 26, pencil_length
    pencil = (svg.rect(length - 68, -11, wood_end - length + 70, 22, "#a8402f", 2, stroke=INK,
                       stroke_width=2)
              + svg.rect(length - 68, -7, wood_end - length + 69, 5, "#e58a6a")
              + svg.path(f"M{svg.number(wood_end)}-11L{svg.number(lead_end)} 0 {svg.number(wood_end)} 11z",
                         "#e2c08c", stroke=INK, stroke_width=2)
              + svg.path(f"M{svg.number(lead_end - 9)}-3.8L{svg.number(lead_end)} 0 "
                         f"{svg.number(lead_end - 9)} 3.8z", INK))
    first, second = (tuple(hinge[axis] + (tip[axis] - hinge[axis]) * 0.42 for axis in (0, 1))
                     for tip in (needle_tip, pencil_tip))
    # The bow is an arc around the hinge, with its screw in the middle.
    middle = polar(length * 0.42, math.degrees(math.atan2(
        first[1] + second[1] - 2 * hinge[1], first[0] + second[0] - 2 * hinge[0])), hinge)
    reach = svg.number(length * 0.42)
    bow = defs.shape("bow", svg.path(
        f"M{svg.numbers(first)}A{reach} {reach} 0 0 1 {svg.numbers(second)}", "none"))
    head = defs.shape("head", svg.circle(*hinge, 34, None))
    knob = defs.radial("knob", hinge, 30, ((0, "#fff2c4"), (0.4, brass.light), (0.75, brass.mid),
                                          (1, brass.shadow)), (hinge[0] - 11, hinge[1] - 13))
    return (
        svg.use(bow, "translate(6 9)", stroke=SHADOW, stroke_width=9, opacity=0.35)
        + limb(needle_place, needle) + limb(pencil_place, pencil)
        + svg.use(bow, stroke=INK, stroke_width=10) + svg.use(bow, stroke=brass.mid, stroke_width=6)
        + svg.use(bow, "translate(-.8 -1.5)", stroke="#fbeab4", stroke_width=1.6)
        + svg.circle(*middle, 13, brass.shadow, stroke=INK, stroke_width=2.4, stroke_dasharray="3 2")
        + svg.circle(middle[0] - 1, middle[1] - 1.5, 8.5, brass.light)
        + soft_shadow(head, 14) + svg.use(head, fill=brass.shadow, stroke=INK, stroke_width=2.6)
        + svg.circle(*hinge, 28, knob)
        + svg.circle(*hinge, 13, brass.mid, stroke=brass.shadow, stroke_width=2.4)
        + svg.line(*polar(8, 35, hinge), *polar(8, 215, hinge), mix(brass.shadow, INK, 0.6), 4))


def set_square(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """A thick triangle of clear glass with a window in it. `corners` starts with the right angle, then the
    end of the long leg, which carries the scale."""
    window = inset_outline(corners, 52)
    plate = defs.shape("square", svg.path(rounded_path(corners, 14) + rounded_path(window, 12), None,
                                          fill_rule="evenodd"))
    inner_edge = defs.shape("bevel", svg.path(rounded_path(inset_outline(corners, 6), 9), "none"))
    right_angle, far, _short = corners
    glass = defs.linear("square-glass", right_angle, (right_angle[0] + 330, right_angle[1] - 250), (
        (0, "#a8e6f4", 0.36), (0.3, "#8fd4e6", 0.24), (0.31, "#e4faff", 0.44), (0.4, "#e4faff", 0.36),
        (0.41, "#8fd4e6", 0.22), (0.72, "#8fd4e6", 0.26), (0.73, "#e4faff", 0.4), (0.77, "#c9f1ff", 0.3),
        (1, "#a8e6f4", 0.3)))
    ticks = ""
    for index in range(4, int(math.dist(right_angle, far) / 10) - 14):
        ticks += f"M{10 * index}-8v-{22 if index % 10 == 4 else 15 if index % 5 == 4 else 9}"
    along_leg = svg.translate(*right_angle) + svg.rotate(math.degrees(math.atan2(
        far[1] - right_angle[1], far[0] - right_angle[0])))
    return (soft_shadow(plate, 17)
            + svg.use(plate, "translate(3 4)", fill="#5fa9b4", stroke="#0a2a2c", stroke_width=2, opacity=0.5)
            + svg.use(plate, fill=glass, stroke="#0c2f33", stroke_width=4.4)
            + svg.use(plate, fill="none", stroke="#c4eef6", stroke_width=2)
            + svg.use(inner_edge, stroke="#f2fdff", stroke_width=1.4, opacity=0.5)
            + svg.path(ticks, "none", stroke="#f2fdff", stroke_width=1.6, opacity=0.8,
                       transform=along_leg))


GOLDEN_RATIO = (1 + math.sqrt(5)) / 2


def _five_rings(rings: Sequence[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    """Corners on five-fold rings: the radius, the height and the turn of each."""
    return [(*polar(radius, turn + 72 * index), height) for radius, height, turn in rings
            for index in range(5)]


def dodecahedron() -> Solid:
    """Seen on one of its faces. The lower half is out of sight."""
    top, waist = 1 / GOLDEN_RATIO, 1.0
    corners = _five_rings(((top, 0.81, 0), (waist, 0.19, 0), (waist, -0.19, 36)))
    faces = [tuple(range(5))]
    for index in range(5):
        after = (index + 1) % 5
        faces.append((index, after, 5 + after, 10 + index, 5 + index))
    return corners, faces


def icosahedron() -> Solid:
    """Seen on one of its corners."""
    corners = [(0.0, 0.0, 1.12), *_five_rings(((1, 0.5, 0), (1, -0.5, 36)))]
    faces: list[tuple[int, ...]] = []
    for index in range(5):
        after = (index + 1) % 5
        faces += [(0, 1 + index, 1 + after), (1 + index, 6 + index, 1 + after)]
    return corners, faces


def tetrahedron() -> Solid:
    corners = [(0.0, 0.0, 1.1), *((*polar(1, 120 * index), -0.3) for index in range(3))]
    return corners, [(0, 1, 2), (0, 2, 3), (0, 3, 1)]


def glass_solid(defs: UnitDefs, name: str, solid: Solid, center: Point, radius: float, turn: float,
                color: str) -> str:
    """A cut solid from above. Every facet is as bright as it faces the light, and the edges
    shine."""
    corners, faces = solid
    cosine, sine = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    turned = [(x_place * cosine - y_place * sine, x_place * sine + y_place * cosine, height)
              for x_place, y_place, height in corners]
    flat = [(center[0] + radius * x_place, center[1] + radius * y_place)
            for x_place, y_place, _height in turned]
    light = (-0.52, -0.6, 0.61)
    facets, used = "", set()
    for face in faces:
        first, second, third = (turned[index] for index in face[:3])
        edges = [[other[axis] - first[axis] for axis in range(3)] for other in (second, third)]
        normal = [edges[0][(axis + 1) % 3] * edges[1][(axis + 2) % 3]
                  - edges[0][(axis + 2) % 3] * edges[1][(axis + 1) % 3] for axis in range(3)]
        size = math.copysign(math.hypot(*normal), normal[2])
        facing = sum(part / size * ray for part, ray in zip(normal, light))
        paint = (mix(color, "#ffffff", 0.62 * (facing - 0.55) / 0.45) if facing > 0.55
                 else mix(color, darken(mix(color, "#0a1430", 0.4), 0.45), min((0.55 - facing) / 1.0, 1)))
        facets += svg.polygon([flat[index] for index in face], paint)
        used.update(face)
    hull = sorted((index for index in used if math.dist(flat[index], center) > radius * 0.98),
                  key=lambda index: math.atan2(flat[index][1] - center[1], flat[index][0] - center[0]))
    outline = [flat[index] for index in hull]
    body = defs.shape(name, svg.polygon(outline, None))
    gleam = defs.radial(name + "-gleam", (center[0] - radius * 0.35, center[1] - radius * 0.4), radius, (
        (0, "#ffffff", 0.3), (0.5, "#ffffff", 0.05), (1, "#000020", 0.16)))
    return (soft_shadow(body, radius * 0.3)
            + svg.group(facets, None, stroke=mix(color, "#ffffff", 0.3))
            + svg.use(body, fill=gleam, stroke=INK, stroke_width=2.6))
