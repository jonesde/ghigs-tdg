"""Scrap that flies: a rocket made of a soda bottle, and a can under a tin parachute."""

from __future__ import annotations

import math
from typing import Any

from .. import svg
from ..color import mix
from ..frames import Pose, enemy_record
from ..outline import polar
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_parts import (BOTH_SIDES, CORAL, EMBER, INK, WORLD, dots, hide_ramp, mirrored_outline,
                            raised, rivet_heads, rounded_paint)

STEEL = palette.STEEL
RUST = palette.RUST


def bottle_rocket() -> dict[str, Any]:
    """From above: a red soda bottle that flies bottom first, with a small nose cone, two fins cut from
    scrap sheet, and a flame out of its long neck. The bottle with its neck and pale label, and the two
    broad fins, have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "jet")
    red = hide_ramp(palette.ENEMY_COLORS["jet"], "#4a0c14", "#ffd9b8")
    dusk = mix(red.mid, red.shadow, 0.5)

    fin_paint = defs.linear("tin", (-1, -3), (-7.4, -12.4), (
        (0, STEEL.mid), (0.3, STEEL.light), (0.62, STEEL.mid), (0.68, palette.STEEL_HIGHLIGHT),
        (1, STEEL.light)))
    sheet = "M4.4-3-7.4-12.6-12.8-13-13-9.4-9.8-8.2-10.4-6.6-7.8-6-3.6-2Z"
    fin = defs.shape("fin", (
        svg.path(sheet, fin_paint, **ink_line(INK, 0.8))
        + svg.path("M-7.4-12.6-12.8-13-13-9.4-11.6-8.9-5-10.7Z", red.mid)
        + svg.path("M-13-9.4-12.8-13-11.2-12.9Z", RUST.mid)
        + svg.path("M-5-10.7-11.6-8.9M.4-3.4-6.6-7.4", "none", stroke=STEEL.shadow, stroke_width=0.4)
        + svg.path("M3.4-3.4-7.4-12.2-11.4-12.5", "none", stroke=palette.STEEL_HIGHLIGHT,
                   stroke_width=0.55)
        + rivet_heads([(1, -4.4), (-1.8, -6.7), (-4.4, -8.8)], 0.5, STEEL)))

    bottle = mirrored_outline(defs, "bottle", (
        "M9.2.1V-3.6Q9.2-4.6 8.4-4.6H1.6Q-1-4.6-2.4-2.6-3.2-1.5-4.4-1.5H-7.6V.1Z"))
    glass = rounded_paint(defs, "glass", 4.6, (
        (0, mix(red.mid, red.light, 0.45)), (0.4, red.mid), (0.8, dusk), (1, red.shadow)))
    paper = rounded_paint(defs, "paper", 4.6, (
        (0, "#fff"), (0.55, palette.BONE.light), (1, palette.BONE.shadow)))
    # The soda ends behind the label, and the empty glass of shoulder and neck is pale. Glass shines on
    # both sides alike, because the bottle turns.
    body = defs.shape("body", (
        raised(bottle, glass, 0.9)
        + svg.path("M.4-4.3Q-1.2-4-2.2-2.4-3-1.3-4.4-1.3H-7.6V1.3H-4.4Q-3 1.3-2.2 2.4-1.2 4 .4 4.3"
                   "-.6 0 .4-4.3Z", "#ffd9c4", opacity=0.75)
        + svg.path("M.4-4.3Q-.6 0 .4 4.3", "none", stroke=red.shadow, stroke_width=0.5)
        + svg.path("M1.5-4.6H5.7V4.6H1.5Z", paper, stroke=red.shadow, stroke_width=0.45)
        + svg.path("M1.9-2.6 3.8 0 1.9 2.6H3.4L5.3 0 3.4-2.6Z", red.mid)
        + mirrored_pair(svg.path("M6.3-3.2H7.3M.6-3Q-.8-2.9-1.8-1.7-2.6-.8-4.2-.8H-7", "none",
                                 stroke="#fff", stroke_width=0.6, opacity=0.9))
        + svg.rect(-8.6, -2.1, 1.5, 4.2, STEEL.light, 0.6, **ink_line(INK, 0.65))
        + svg.path("M-7.9-1.6V1.6", None, stroke="#fff", stroke_width=0.4)))
    cone = "M8.6-4.6Q11-4 12.9 0 11 4 8.6 4.6Z"
    cone_paint = rounded_paint(defs, "enamel", 4.7, (
        (0, red.light), (0.2, mix(red.mid, red.light, 0.4)), (0.6, red.mid), (1, dusk)))
    nose = defs.shape("nose", (
        svg.path(cone, cone_paint, **ink_line(INK, 0.85))
        + svg.path("M11.3-2.6Q12.3-1.4 12.9 0 12.3 1.4 11.3 2.6 11 0 11.3-2.6Z", STEEL.light)
        + rivet_heads([(9.7, -2.8), (9.7, 0), (9.7, 2.8)], 0.45, STEEL)))

    def flame(length: float, width: float) -> str:
        """Three tongues inside each other. `length` is how far the outer one reaches behind the neck."""
        markup = ""
        for share, paint, ink in ((1, EMBER, ink_line(INK, 0.6)), (0.74, palette.HAZARD, {}),
                                  (0.46, "#fff", {})):
            reach, half, belly = -8.6 - length * share, width * share, -8.6 - length * share * 0.4
            markup += svg.path(
                f"M-8-{half * 0.6:.2f}C{belly:.2f}-{half * 1.7:.2f} {belly - 1:.2f}-{half * 0.5:.2f} "
                f"{reach:.2f} 0 {belly - 1:.2f} {half * 0.5:.2f} {belly:.2f} {half * 1.7:.2f}-8 "
                f"{half * 0.6:.2f}Z", paint, **ink)
        return markup

    def draw(pose: Pose) -> str:
        length, width = 3.4 + 1.2 * pose.stride(20), 2.2 + 0.4 * pose.stride(200)
        spread, sweep, push = 2.4 * pose.stride(200), 0, 0
        if pose.action == "attack":
            length, width, spread, sweep, push = (
                (1.6, 1.6, 5, 0, -0.7), (4.7, 4.6, -12, 2.2, 0.2), (4.4, 2.8, -5, 0.8, 0))[pose.index]
        # The bubbles start again where they came from after one cycle, so the walk has no jump.
        drift = pose.cycle() / 360
        fizz = [(-0.9 - (index * 1.8 + drift * 5.4) % 5.4, across)
                for index, across in enumerate((0.4, -0.5, 0))]
        fizz += [(7.5 - (index * 0.6 + drift * 1.2) % 1.2, across)
                 for index, across in enumerate((-1.4, 1.2))]
        bubbles = "".join(svg.path(dots(fizz), None, stroke=paint, stroke_width=thickness)
                          for paint, thickness in (("#fff", 1.5), (red.mid, 0.8)))
        # The rocket rolls a little around its axis: one fin looks longer while the other looks shorter.
        fins = "".join(svg.use(fin, svg.scale(1, side * (0.94 + side * 0.06 * pose.stride(90)))
                               + svg.translate(sweep) + svg.rotate(spread, 0, -3))
                       for side in BOTH_SIDES)
        return flame(length, width) + fins + svg.use(body) + bubbles + svg.use(nose, svg.translate(push))

    return enemy_record("jet", defs, palette.ENEMY_COLORS["jet"], draw)


def tin_canopy() -> dict[str, Any]:
    """From above: a tin can that hangs under a round canopy of six blue sheets with a ring-pull as its
    crown. The calm blue disc with its bright rim, and the long bright nose with the wide propeller in
    front of it, have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "aegis")
    blue = hide_ramp(palette.ENEMY_COLORS["aegis"], "#1c2f36", "#f4ffff")
    # Old paint on tin: only the lit fold keeps the declared blue, the rest has faded toward the metal.
    faded, worn = mix(blue.mid, STEEL.light, 0.5), mix(blue.mid, STEEL.mid, 0.55)
    lit = mix(blue.mid, blue.light, 0.6)
    middle, radius = -3.8, 9.3
    corner_x, corner_y = polar(radius, 30)

    def between_ribs(first: Point, second: Point) -> str:
        """The transform that lays the two outer corners of a sheet, drawn at -30 and 30 degrees, on the
        ends of two ribs. Neighbors meet at every rib, however far each of them swells."""
        steps = ((first[0] + second[0]) / (2 * corner_x), (first[1] + second[1]) / (2 * corner_x),
                 (second[0] - first[0]) / (2 * corner_y), (second[1] - first[1]) / (2 * corner_y))
        return f"matrix({' '.join(svg.number(step, 3) for step in steps)} 0 0)"

    corners = f"{corner_x:.2f}", f"{corner_y:.2f}"
    rim = f"M{corners[0]}-{corners[1]}Q12.3 0 {corners[0]} {corners[1]}"
    fold = rounded_paint(defs, "fold", 5.2, (
        (0, lit), (0.13, lit), (0.16, blue.mid), (0.32, faded), (1, worn)))
    # The dome falls toward the rim and is darkest right inside it.
    slope = defs.radial("slope", (0, 0), 10.6, (
        (0.3, "#fff", 0.35), (0.55, "#fff", 0), (0.6, INK, 0), (0.86, INK, 0.35)))

    def sheet(name: str, rust: str = "") -> str:
        """One sheet of the canopy, pointing along +X from the crown."""
        return defs.shape(name, (
            svg.path(rim, "none", stroke=INK, stroke_width=1.8)
            + svg.path(f"{rim}L0 0Z", fold, stroke=blue.shadow, stroke_width=0.45) + rust
            + svg.path(f"{rim}L0 0Z", slope)
            + svg.path(rim, "none", stroke=mix(blue.light, "#fff", 0.4), stroke_width=1.1)))

    def rust_patch(path_data: str) -> str:
        return svg.path(path_data, RUST.light, stroke=RUST.mid, stroke_width=0.5)

    clean = sheet("clean")
    # Rust sits on the seam between these two, a flake on each, and at the rim of the second.
    front_side = sheet("front-side", rust_patch("M4.4 2.5 4.8 1.4 5.8 1.7 6.4 1 7.2 2.4 7.2 3.2 7.6 4.3Z"))
    rear_side = sheet("rear-side", (
        rust_patch("M3.4-2 4.4-1.4 5-2 5.8-1.8 6.6-3.8Z")
        + rust_patch("M9.6 .2 8.4-.6 7.8.6 6.6.9 7.2 2.4 6.8 3.4 8 4.2 9 3Z")))

    lid = defs.shape("lid", (
        svg.circle(0, 0, 4.3, INK, opacity=0.35)
        + svg.circle(0, 0, 3.4, defs.radial("lid-paint", (0, 0), 3.4, (
            (0, STEEL.light), (0.6, palette.STEEL_HIGHLIGHT), (0.7, STEEL.mid),
            (0.84, palette.STEEL_HIGHLIGHT), (1, STEEL.light))), **ink_line(INK, 0.6))))
    pull = defs.shape("pull", (
        svg.path("M-1.9 0Q-1.9-1.1-.6-1.1.4-1.7 1.6-1.7 3.2-1.5 3.2 0"
                 "Q3.2 1.5 1.6 1.7.4 1.7-.6 1.1-1.9 1.1-1.9 0Z", palette.STEEL_HIGHLIGHT, stroke=INK,
                 stroke_width=0.55)
        + svg.circle(1.6, 0, 0.85, INK) + svg.circle(-0.8, 0, 0.4, STEEL.mid)))

    can_paint = rounded_paint(defs, "can-paint", 4.2, (
        (0, "#fff"), (0.4, palette.STEEL_HIGHLIGHT), (1, STEEL.light)))
    can = defs.shape("can", (
        svg.path("M0-4H9.6Q11.8-3.8 12.4-1.8V1.8Q11.8 3.8 9.6 4H0Z", can_paint, **ink_line(INK, 0.85))
        + svg.path("M9.8-3.8V3.8", None, stroke=STEEL.mid, stroke_width=0.6)
        + svg.circle(13, 0, 1.5, palette.HAZARD, **ink_line(INK, 0.6))))
    fin_paint = defs.linear("fin-paint", (-8, 0), (-15, 0), (
        (0, STEEL.shadow), (0.3, STEEL.mid), (0.8, STEEL.light), (1, palette.STEEL_HIGHLIGHT)))
    fin = defs.shape("fin", (
        svg.path("M-6-5-13.2-11.6-14-11V-3.8L-12.4-2.4-6-1Z", fin_paint, **ink_line(INK, 0.8))
        + svg.path("M-11.2-9.8-13.2-11.6-14-11V-8Z", CORAL.mid)))

    def draw(pose: Pose) -> str:
        sheets, rib_ends = "", {}
        for shape, first, second in ((clean, 150, 210), (rear_side, 90, 150), (rear_side, -90, -150),
                                     (front_side, 30, 90), (front_side, -30, -90), (clean, -30, 30)):
            ends = []
            for degrees, inward in ((first, 1), (second, -1)):
                length = 1 + 0.06 * pose.stride(min(abs(degrees), 360 - degrees) * 1.4)
                if pose.action == "attack":
                    length = (0.82, 1.12, 1.03)[pose.index]
                    degrees += inward * (0, 7, 1)[pose.index] * (1 if second > first else -1)
                ends.append(polar(radius * length, degrees))
                rib_ends[degrees % 360] = ends[-1]
            sheets += svg.use(shape, between_ribs(*ends))
        # The propeller turns around the X axis, so from above only the length of its blades changes.
        turn = math.cos(math.radians(pose.cycle() + 22.5))
        half = abs(turn) * 9.4
        blade = (f"M12.6-1Q{12.6 - 0.5 * turn:.2f}-{half * 0.6:.2f} 12.2-{half:.2f}L14.2-{half + 0.3:.2f}"
                 f"Q14.9-{half * 0.6:.2f} 14-1Z")
        blades = mirrored_pair(
            svg.path(blade, palette.SCRAP_WOOD.light, **ink_line(INK, 0.6))
            + svg.path(f"M13.4-2V-{half - 1:.2f}", None, stroke=palette.CANVAS.light, stroke_width=0.6)
            + svg.path(f"M12.3-{half * 0.94:.2f}H14.2", None, stroke=palette.HAZARD, stroke_width=1.1))
        tail = "".join(svg.use(fin, svg.scale(1, side) + svg.rotate(5 * pose.stride(90), -8, -4))
                       for side in BOTH_SIDES)
        glow = (svg.circle(0, 0, 9.8, palette.HAZARD, **ink_line(INK, 0.6))
                if pose.name == "attack1" else "")
        bolts = "".join(svg.path(dots(list(rib_ends.values())), None, 1, stroke=paint, stroke_width=width)
                        for paint, width in ((INK, 2.4), (palette.STEEL_HIGHLIGHT, 1.4)))
        canopy = glow + sheets + bolts + svg.use(lid) + svg.use(
            pull, svg.translate(1.4 * max(pose.reach, 0)) + svg.rotate(4 * pose.stride(60)))
        return tail + blades + svg.use(can) + svg.group(canopy, svg.translate(middle + 1.5 * pose.reach))

    return enemy_record("aegis", defs, palette.ENEMY_COLORS["aegis"], draw)
