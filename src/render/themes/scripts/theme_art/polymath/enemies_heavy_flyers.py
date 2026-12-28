"""The large flyers: shielded, armored, and carrying a brood."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .. import svg
from ..color import lighten, mix
from ..frames import Pose, enemy_record
from ..outline import inset_outline, polar, regular_polygon, symmetric_outline
from ..shading import UnitDefs, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_materials import (INK, TintedFacets, attack_travel, beveled_solid, chalk_tip,
                                closed_solid, edged_facets, lines, mirrored_lines)

CHALK = palette.CHALK
CHALK_SIDE = mix(CHALK, palette.IVORY.mid, 0.6)


def aegis() -> dict[str, Any]:
    """From above: a pale kite that hovers in the dark hollow of a round glass dome. The thick rim of the
    dome is cut into triangles, the chalk nose of the kite sticks out in front, and two blades beat
    outside. The kite inside its round shell has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "aegis"), palette.ENEMY_COLORS["aegis"]
    shades = TintedFacets(color, "#2b1d9c")
    pale, hollow = "#e6ebff", "#343092"
    dome_x, dome_radius, window_radius, pane_count = -1.6, 9.9, 7.4, 9

    # Drawn backward from its hinge at the origin, so that it can beat there.
    blade_outline: list[Point] = [(3.4, 1.5), (2.6, -2.2), (-3.4, -4.3), (-12.6, -2), (-4.6, 2.5)]
    rim = inset_outline(blade_outline, 0.45)
    blade = defs.shape("blade", (
        closed_solid(blade_outline, shades.edge, 0.95)
        + svg.polygon([*rim[1:4], (0, -1)], lighten(color, 0.55))
        + svg.polygon([rim[3], rim[4], rim[0], rim[1], (0, -1)], shades.rear)
        + svg.path(lines([rim[1], (0, -1), rim[3]]), "none", stroke=pale, stroke_width=0.4)))

    kite_outline = symmetric_outline([(5.2, -1.7), (0, -4.9), (-7.4, 0)])
    kite = defs.shape("kite", (
        chalk_tip(13.2, 7.4, 3.3, 0.9)
        + edged_facets(kite_outline, (-0.4, 0), (lighten(color, 0.62), color, color,
                                                 lighten(color, 0.62), pale), shades, 0.7)
        + svg.path(lines([(-7, 0), (4.4, 0)], [(0, -4.5), (-0.4, 0), (0, 4.5)]), "none",
                   stroke=pale, stroke_width=0.45)))

    def on_dome(radius: float, step: float) -> Point:
        return polar(radius, 360 / pane_count * step, (dome_x, 0))

    floor = defs.shape("floor", (
        svg.circle(dome_x, 0, dome_radius, hollow, **ink_line(INK, 0.95))))
    window = [on_dome(window_radius, index) for index in range(pane_count)]
    feet = [on_dome(dome_radius - 0.5, index + 0.5) for index in range(pane_count)]
    panes = [svg.polygon_path([window[index], feet[index], window[(index + 1) % pane_count]])
             for index in range(pane_count)]
    ring = (svg.polygon_path([on_dome(dome_radius - 0.4, index / 4) for index in range(36)])
            + svg.polygon_path(window))
    dome = defs.shape("dome", (
        svg.path(ring, shades.outer, fill_rule="evenodd", opacity=0.9)
        + svg.path("".join(panes), color)
        + svg.path(svg.polygon_path(window) + "".join(panes), "none", stroke=pale, stroke_width=0.4)
        + svg.circle(dome_x, 0, dome_radius - 0.4, "none", stroke=pale, stroke_width=0.8)))

    def draw(pose: Pose) -> str:
        beat = 7 + 12 * pose.stride(-90) - 20 * pose.reach
        blades = "".join(
            svg.use(blade, mirror + svg.translate(-1, -7.6) + svg.rotate(beat))
            for mirror in ("", "scale(1 -1)"))
        # One pane on each side mirrors the sky, from the front pair to the rear one.
        gleaming = {pose.index // 2} if pose.action == "walk" else {0, 1} if pose.reach == 1 else {0}
        gleam = svg.path("".join(panes[index] + panes[pane_count - 1 - index]
                                 for index in sorted(gleaming)), "#fff", opacity=0.85)
        return (blades + svg.use(floor) + svg.use(kite, svg.translate(attack_travel(pose, 1.3, 3.8)))
                + svg.use(dome) + gleam)

    return enemy_record("aegis", defs, color, draw)


def skyhold() -> dict[str, Any]:
    """From above: a square castle that hangs on four rotors. Its floors are stacked: the wall with
    raised battlements, the sunken court, and the keep with a pointed roof. A long chalk prow sticks out
    between the larger front rotors. The blue castle with the prow has to survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "skyhold"), palette.ENEMY_COLORS["skyhold"]
    shades = TintedFacets(color, "#0b2a78")
    night, pale, court = "#14284e", "#d9ecff", "#1d3f7c"
    rotor_places = ((9.6, 12.4, 1.0), (-12.2, 12.2, 0.86))

    duct = regular_polygon((0, 0), 5.8, 8, 22.5)
    disc = regular_polygon((0, 0), 4.6, 8, 22.5)
    disc_paint = defs.radial("disc", (0, 0), 4.6, (
        (0, mix(pale, color, 0.7)), (0.55, pale), (1, "#fff")))
    ring = defs.shape("ring", (
        beveled_solid(duct, disc, (color,) * 8, disc_paint, shades, ridge=night)))
    blade: list[Point] = [(0, -1.1), (2.6, -1.5), (4.1, -0.6), (4.1, 0.5), (0, 1)]
    turned = [[(point_x * math.cos(turn) - point_y * math.sin(turn),
                point_x * math.sin(turn) + point_y * math.cos(turn)) for point_x, point_y in blade]
              for turn in (0, math.tau / 3, 2 * math.tau / 3)]
    blades = defs.shape("blades", (
        svg.path("".join(svg.polygon_path(points) for points in turned), night)
        + svg.circle(0, 0, 1.6, INK) + svg.circle(0, 0, 0.9, pale)))
    struts = defs.shape("struts", mirrored_pair("".join(
        svg.line(4, 4, place_x, place_y, INK, 5.4) + svg.line(4, 4, place_x, place_y, shades.rear, 3.6)
        + svg.line(4, 4, place_x, place_y, shades.top, 1.2) for place_x, place_y, _ in rotor_places)))

    def square(half: float) -> list[Point]:
        return [(half - 1.2, -half), (half - 1.2, half), (-half - 1.2, half), (-half - 1.2, -half)]

    def merlons(front_paint: str, side_paint: str, rear_paint: str) -> str:
        """Eight blocks on the wall: one on each corner, one in the middle of each side."""
        markup = ""
        for place_x, paint in ((7.4, front_paint), (0, side_paint), (-7.4, rear_paint)):
            for place_y in (-7.4, 0, 7.4):
                if place_x or place_y:
                    block = [(place_x + corner_x, place_y + corner_y)
                             for corner_x, corner_y in square(1.9)]
                    markup += (closed_solid(block, shades.edge, 0.6)
                               + svg.polygon(inset_outline(block, 0.45), paint))
        return markup

    roof = square(4.3)
    fortress = defs.shape("fortress", (
        closed_solid(square(8.6), shades.edge, 0.95) + svg.polygon(square(8.1), shades.outer)
        + merlons(lighten(color, 0.42), lighten(color, 0.25), color)
        + svg.polygon(square(5.8), court, **ink_line(INK, 0.6))
        + edged_facets(square(4.7), (-1.2, 0),
                       (lighten(color, 0.68), lighten(color, 0.3), shades.outer,
                        lighten(color, 0.3)), shades, 0.7)
        + svg.path(lines(roof[::2], roof[1::2]), "none", stroke=pale, stroke_width=0.4)))

    prow_plate = defs.shape("prow-plate", (
        closed_solid([(5, -0.3), (5, -4.6), (11.4, -4.6), (17.4, -1.7), (17.4, -0.3)], CHALK_SIDE,
                     0.9)
        + svg.polygon([(5, -0.3), (5, -3), (11.6, -3), (17, -1), (17, -0.3)], CHALK)
        + svg.polygon([(5, -0.3), (5, -4.6), (9.2, -4.6), (9.2, -0.3)], shades.rear)
        + svg.line(9.2, -0.3, 9.2, -4.4, INK, 0.8)))
    barrel_paint = defs.height_barrel("barrel-paint", palette.STEEL, 1.9)
    barrel = defs.shape("barrel", (
        svg.rect(4, -1.9, 12, 3.8, barrel_paint, **ink_line(INK, 0.9))
        + svg.rect(13.6, -2.7, 3.4, 5.4, CHALK, **ink_line(INK, 0.9))))

    def draw(pose: Pose) -> str:
        rotors = ""
        for number, (place_x, place_y, size) in enumerate(rotor_places):
            spin = pose.cycle(-15 + 40 * number) if pose.action == "walk" else 45 * pose.index + 15
            place = svg.translate(place_x, place_y) + svg.scale(size)
            rotors += svg.use(ring, place) + svg.use(
                blades, place + svg.rotate(spin if number else -spin))
        plates = svg.use(prow_plate, svg.translate(attack_travel(pose, -2, 2.8),
                                                   attack_travel(pose, -3, 0)))
        return (svg.use(struts) + mirrored_pair(rotors)
                + svg.use(barrel, svg.translate(attack_travel(pose, 1, 2) - 1.5))
                + mirrored_pair(plates)
                + svg.use(fortress, svg.translate(attack_travel(pose, -0.7, 0))))

    return enemy_record("skyhold", defs, color, draw)


def broodwing() -> dict[str, Any]:
    """From above: a heavy amber flying wing. A ridged hull with a chalk beak and a forked tail lies
    between two wings, and deep notches part them at the rear. Three bays are sunk into it, one in the
    hull and one in each wing, and in each lies a small coral Minion. At the strike the wings sweep
    forward and the middle one shoots out over the beak. The wing with three coral triangles has to
    survive at 24 pixels."""
    defs, color = UnitDefs("polymath", "broodwing"), palette.ENEMY_COLORS["broodwing"]
    shades = TintedFacets(color, "#7c2410")
    burnt, pale, dark = "#a8480f", lighten(color, 0.42), mix(color, "#8a2a0c", 0.4)
    coral, bay_floor = palette.ENEMY_COLORS["minion"], "#33131c"
    coral_shades = TintedFacets(coral, "#6d1f58")
    hinge_y = 9

    def rimmed(outline: list[Point], facets: str) -> str:
        """Facets inside a burnt rim and the ink."""
        return closed_solid(outline, burnt, 1.05) + facets

    def wing_sweep(pose: Pose) -> float:
        """How far ahead of its place at rest the end of a wing is."""
        return 2.4 * pose.stride(-110) + attack_travel(pose, 4.4, 3)

    def half_wing(pose: Pose) -> str:
        """The wing at y > 0. Its outer end bends up and down, seen from above as shorter and longer."""
        raised = 0.5 + 0.5 * pose.stride(-20) if pose.action == "walk" else 0.3
        sweep = wing_sweep(pose)

        def place(point_x: float, span: float) -> Point:
            bend = max(span - hinge_y, 0) / (18 - hinge_y)
            return point_x + sweep * bend, span - 1.9 * raised * bend

        outline = [(7.4, 3), place(3.4, 13.4), place(-3.6, 17.8), place(-12.4, 17.4),
                   place(-9, 13.8), place(-13, 10.2), (-5.2, 5), (-3, 3)]
        root, elbow, tip, outer_tooth, notch, inner_tooth, armpit, inside = inset_outline(outline, 0.8)
        fold = [(3, 3.4), place(-0.6, 13.2), place(-6.6, 16.4)]
        leading = CHALK if pose.reach == 1 else pale
        return rimmed(outline, (
            svg.polygon([root, elbow, tip, outer_tooth, notch, inner_tooth, armpit, inside], color)
            + svg.polygon([root, elbow, tip, *reversed(fold)], leading)
            + svg.polygon([tip, outer_tooth, fold[2]], color)
            + svg.polygon([outer_tooth, notch, fold[2]], dark)
            + svg.polygon([notch, inner_tooth, place(-6.4, 11.6)], color)
            + svg.polygon([inner_tooth, armpit, place(-6.4, 11.6)], dark)))

    tail_outline: list[Point] = [(-4, 0), (-5, 4.4), (-16.6, 6.6), (-13, 0)]
    tail_rim = inset_outline(tail_outline, 0.8)
    tail = defs.shape("tail", rimmed(tail_outline, (
        svg.polygon(tail_rim, dark) + svg.polygon([*tail_rim[:3]], color))))

    hull_outline = symmetric_outline([(10.9, -4), (5, -6), (-4.6, -5.6), (-11.4, -1.6)])
    hull_half = [(point_x, -point_y) for point_x, point_y in inset_outline(hull_outline, 0.8)[:4]]
    crest = [(9.4, 2.6), (3.8, 4.5), (-3.4, 3)]
    hull = defs.shape("hull", (
        closed_solid(hull_outline, burnt, 0.8)
        + mirrored_pair(
            svg.polygon([*hull_half, (-10.8, 0), *reversed(crest)], shades.outer)
            + svg.polygon([(10.1, 0), hull_half[0], crest[0], (9.4, 0)], pale)
            + svg.polygon([hull_half[2], hull_half[3], (-10.8, 0), crest[2]], dark)
            + svg.polygon([hull_half[0], hull_half[1], crest[1], crest[0]], color)
            + svg.polygon([(9.4, 0), *crest, (-10.8, 0)], lighten(color, 0.25)))
        + svg.line(-2, 0, -10.6, 0, lighten(color, 0.7), 0.7)))

    brood_outline = symmetric_outline([(4.7, -0.4), (-2.8, -3.9), (-3.8, -3.1)])
    brood_rim, apex = inset_outline(brood_outline, 0.35), (-0.9, 0.0)
    brood = defs.shape("brood", (
        closed_solid(brood_outline, coral_shades.edge, 0.7)
        + svg.polygon(brood_rim, lighten(coral, 0.28))
        + svg.polygon([*brood_rim[1:5], apex], coral_shades.rear)
        + svg.path(mirrored_lines([apex, brood_rim[1]]) + lines([apex, (2.1, 0)]), "none",
                   stroke=coral_shades.glint, stroke_width=0.45)
        + svg.polygon(symmetric_outline([(4.7, -0.4), (2.1, -1.6)]), CHALK)
        + svg.line(2.1, -1.5, 2.1, 1.5, INK, 0.6)))
    bay_outline = symmetric_outline([(5.8, -1.1), (-3.1, -5), (-5.1, -4.1)])
    bay = defs.shape("bay", svg.polygon(bay_outline, bay_floor, stroke=burnt, stroke_width=0.8))
    beak = defs.shape("beak", chalk_tip(17.6, 10, 4.3))

    def draw(pose: Pose) -> str:
        def loaded_bay(place_x: float, place_y: float, lag: float) -> str:
            place = svg.translate(place_x, place_y) + svg.scale(0.88)
            return svg.use(bay, place) + svg.use(brood, place + svg.translate(0.9 * pose.stride(lag)))

        wing_bay_x = 0.22 * wing_sweep(pose) - 2.6
        spread = 6 * pose.stride(60) + attack_travel(pose, -8, -8)
        picture = (svg.use(beak, svg.translate(attack_travel(pose, -6, 2.5)))
                   + mirrored_pair(svg.use(tail, svg.rotate(spread, -5, 0)))
                   + defs.placed_pair(f"wing-{pose.name}", half_wing(pose))
                   + svg.use(hull) + loaded_bay(wing_bay_x, 11, 110)
                   + loaded_bay(wing_bay_x, -11, 230))
        if pose.reach < 1:
            return picture + loaded_bay(3.4, 0, 0)
        place = svg.translate(3.4) + svg.scale(0.88)
        return (picture + svg.use(bay, place)
                + svg.polygon(inset_outline(bay_outline, 1.4), "#ffcf78", transform=place)
                + svg.use(brood, svg.translate(12) + svg.scale(1.05)))

    return enemy_record("broodwing", defs, color, draw)


HEAVY_FLYERS: dict[str, Callable[[], dict[str, Any]]] = {
    "aegis": aegis, "skyhold": skyhold, "broodwing": broodwing}
