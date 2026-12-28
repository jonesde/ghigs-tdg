"""The large flyers: shielded, armored, and carrying a brood."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from .. import svg
from ..color import mix
from ..frames import Pose, enemy_record
from ..outline import polar, symmetric_outline
from ..shading import UnitDefs, edged_outline, ink_line, mirrored_pair
from ..svg import Point
from . import palette
from .enemies_parts import (BOTH_SIDES, EMBER, INK, WORLD, dots, hide_ramp, rivet_heads,
                            rounded_paint, turned_pair)

STEEL = palette.STEEL
BONE = palette.BONE
RUST = palette.RUST
CONCRETE = palette.CONCRETE


def sky_hold() -> dict[str, Any]:
    """From above: a scrap castle of green copper that hangs between four thick rotor housings. A square
    keep with a crown of battlements stands in its dark court, and an iron ram sticks out of its gate. The
    battlements, the four rotors and the ram have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "skyhold")
    green = hide_ramp(palette.ENEMY_COLORS["skyhold"], "#12302c", "#f3f0d2")
    deep = mix(green.mid, green.shadow, 0.65)
    rust_edge = mix(RUST.mid, palette.COPPER.mid, 0.4)
    worn = mix(green.mid, green.shadow, 0.32)

    # The curtain wall. Its corners lie under the rotor housings.
    walls = symmetric_outline([
        (6.4, 0), (6.4, -10.8), (-1.7, -10.8), (-1.7, -14.2), (-6.1, -14.2), (-6.1, -10.8), (-14.4, -10.8),
        (-14.4, -7), (-17.7, -7), (-17.7, -3.7), (-14.4, -3.7), (-14.4, -1.7), (-17.7, -1.7), (-17.7, 0)])
    hull = defs.shape("hull", (
        edged_outline(walls, deep, INK, mix(green.mid, green.light, 0.4), 1, 0.6)
        + svg.rect(-11.9, -8.4, 16.2, 16.8, mix(green.shadow, INK, 0.7), 0.5)
        + svg.path("M-17-6.3H-15V-4.4H-17ZM-17-1H-15V1H-17ZM-17 6.3H-15V4.4H-17ZM-5.4-13.5H-2.4V-11.7H-5.4Z"
                   "M-5.4 13.5H-2.4V11.7H-5.4Z", worn)
        # Rust creeps out of the seams and runs over the edge.
        + svg.path("M-17-6.3Q-15.4-6.6-14.8-5.6-13.4-6-12.4-5-12-3-12.4-1.6-13.2-1.4-13.6-3-14.6-3.2-15.4-4.4"
                   "L-17-4.6ZM-4.6 8H-1.8L-2.2 9.8Q-2.4 11.4-3 11.2-3.4 12.6-4 11.4-4 10-4.6 9.8Z",
                   rust_edge)
        + svg.path("M-16-5.5-14.6-5M-13.8-4.7-13-4.1M-3.3 8.8V9.8", None, stroke=RUST.shadow,
                   stroke_width=0.6)))

    # The keep stands in the court like a rook on a dark square, patched with whatever came along.
    # Its outline is stored once, without the light edge around it.
    teeth = [(6.75, -6.75), (4.45, -6.75), (4.45, -4.85), (1.25, -4.85), (1.25, -6.75), (-1.25, -6.75),
             (-1.25, -4.85), (-4.45, -4.85), (-4.45, -6.75)]
    quarter_turned = [(point_y, -point_x) for point_x, point_y in teeth]
    crown = defs.shape("crown", svg.polygon([
        *teeth, *quarter_turned, *((-point_x, -point_y) for point_x, point_y in teeth),
        *((-point_x, -point_y) for point_x, point_y in quarter_turned)], None))
    top = defs.radial("top", (0, 0), 10.2, (
        (0.4, mix(green.mid, green.shadow, 0.4)), (0.55, green.mid), (0.95, green.light)))
    copper = defs.radial("copper-plate", (0, 0), 10.2, (
        (0.45, RUST.mid), (0.75, palette.COPPER.mid), (1, palette.COPPER.light)))
    tin = defs.radial("tin-plate", (0, 0), 10.2, (
        (0.45, STEEL.mid), (0.75, mix(STEEL.mid, green.mid, 0.25)), (1, STEEL.light)))
    plate = defs.shape("plate", svg.polygon([
        (-3.4, -0.4), (-5.2, -1), (-6.75, -0.5), (-6.75, -1.25), (-4.85, -1.25), (-4.85, -4.45),
        (-6.75, -4.45), (-6.75, -6.75), (-4.45, -6.75), (-4.45, -4.85), (-1.25, -4.85), (-1.25, -6.75),
        (-0.4, -6.75), (-0.9, -5), (-0.3, -3.4)], None))
    seams = "M-3.4-.4-5.2-1-6.5-.6M-.5-6.5-.9-5-.3-3.4M3.4.4 5.2 1 6.5.6M.5 6.5.9 5 .3 3.4"
    patches = (
        svg.use(plate, None, fill=copper) + svg.use(plate, svg.scale(-1), fill=tin)
        + svg.path(seams, "none", stroke=RUST.shadow, stroke_width=0.7)
        + rivet_heads([(-5.6, -5.6), (5.6, 5.6)], 0.6, STEEL))
    keep = defs.shape("keep", (
        svg.use(crown, None, stroke=INK, stroke_width=3.6, opacity=0.45)
        + svg.use(crown, None, stroke=INK, stroke_width=2.6)
        + svg.use(crown, None, stroke=mix(green.light, green.mid, 0.1), stroke_width=1.1)
        + svg.use(crown, None, fill=top) + patches
        + svg.rect(-3.7, -3.7, 7.4, 7.4, mix(green.shadow, INK, 0.6), 0.3, stroke=INK, stroke_width=0.6)
        + svg.rect(-2.3, -2.3, 4.6, 4.6, INK, 0.4, stroke=RUST.mid, stroke_width=0.7)))
    bars = defs.shape("bars", svg.path("M-.9-1.9V1.9M.9-1.9V1.9", None, stroke=STEEL.light,
                                       stroke_width=0.7))

    # A housing is a thick pipe bent into a ring, so its light is a narrow crest between two dark rims.
    def pipe_ring(name: str, rim: str, body: str, crest: str) -> str:
        return defs.radial(name, (0, 0), 5.3, (
            (0.62, rim), (0.72, body), (0.8, crest), (0.85, body), (1, rim)))

    green_pipe = pipe_ring("green-pipe", green.shadow, mix(green.mid, green.shadow, 0.2), green.light)
    copper_pipe = pipe_ring("copper-pipe", RUST.shadow, mix(palette.COPPER.mid, RUST.mid, 0.4),
                            palette.COPPER.light)
    pit = defs.shape("pit", svg.circle(0, 0, 6.3, INK) + svg.circle(0, 0, 2.6, STEEL.shadow))
    blade = "M.4-.8Q2-2 3.3-1.2 3.6.1 3.1.9 1.8.7.4.8Z"
    rotor = defs.shape("rotor", (
        svg.group("".join(svg.path(blade, None, transform=svg.rotate(turn)) for turn in (0, 120, 240)),
                  None, fill=mix(STEEL.light, palette.STEEL_HIGHLIGHT, 0.6))
        + svg.circle(0, 0, 1.1, palette.COPPER.light, stroke=INK, stroke_width=0.5)))
    joints = (0, 130)
    clamps = "".join(svg.polygon_path([polar(3.7, turn), polar(5, turn)], closed=False) for turn in joints)
    copper_arc = f"M4.35 0A4.35 4.35 0 0 1 {svg.numbers(polar(4.35, joints[1]))}"
    ring = defs.shape("ring", (
        svg.circle(0, 0, 4.35, "none", stroke=green_pipe, stroke_width=1.9)
        + svg.path(copper_arc, "none", stroke=copper_pipe, stroke_width=1.9, stroke_linecap="butt")
        + svg.circle(0, 0, 3.3, "none", stroke=INK, stroke_width=0.6)
        + svg.path(clamps, None, stroke=INK, stroke_width=2.5)
        + svg.path(clamps, None, stroke=STEEL.mid, stroke_width=1.4)
        + svg.path(dots([polar(4.35, turn) for turn in joints]), None, stroke=palette.STEEL_HIGHLIGHT,
                   stroke_width=0.8)))

    # Two iron faces fall away from the ridge of the ram, which ends in a blunt nose.
    head = symmetric_outline([(17.2, 0), (17.2, -1.9), (14.6, -2.7), (12, -7.6), (9.9, -7.6), (9.9, 0)])
    iron = defs.linear("iron", (0, 0), (0, -8), (
        (0, STEEL.light), (0.1, STEEL.mid), (0.35, mix(STEEL.mid, STEEL.shadow, 0.6)),
        (1, STEEL.shadow)), spread="reflect")
    ram = defs.shape("ram", (
        svg.rect(-2, -2.7, 12, 5.4, palette.COPPER.mid, **ink_line(INK, 0.8))
        + svg.path("M-2-1H9M-2 1H9", None, stroke=palette.COPPER.light, stroke_width=0.8)
        + edged_outline(head, iron, INK, mix(STEEL.mid, STEEL.light, 0.6), 0.9, 0.5)
        + svg.path("M14.6-2.3V2.3", None, stroke=INK, stroke_width=0.7)
        + svg.path("M15.3-1.2V1.2", None, stroke=palette.STEEL_HIGHLIGHT, stroke_width=0.9)
        + svg.path(dots([(11.3, -5.8), (11.3, -3.3), (11.3, 3.3), (11.3, 5.8)]), None, stroke=STEEL.light,
                   stroke_width=1)))

    def draw(pose: Pose) -> str:
        rotors = ""
        for side in BOTH_SIDES:
            for place, turn in ((-12, 160), (4.2, -110)):
                # Pose.cycle stands still in an attack, and the rotors must not.
                spin = svg.rotate(45 * pose.index + place)
                rotors += svg.group(svg.use(pit) + svg.use(rotor, spin) + svg.use(ring, svg.rotate(turn)),
                                    svg.scale(1, side) + svg.translate(place, -12.6))
        thrust = (-6, 0.8, -1)[pose.index] if pose.action == "attack" else -2 + 0.7 * pose.stride()
        lean = (-0.8, 1.1, 0.3)[pose.index] if pose.action == "attack" else 0
        glow = {"attack0": 0.5, "attack1": 1, "attack2": 0.5}.get(pose.name, 0)
        light = svg.rect(-1.9, -1.9, 3.8, 3.8, EMBER, opacity=glow) if glow else ""
        return (svg.use(ram, svg.translate(thrust)) + svg.use(hull) + rotors
                + svg.group(svg.use(keep) + light + svg.use(bars), svg.translate(-3.8 + lean)))

    return enemy_record("skyhold", defs, palette.ENEMY_COLORS["skyhold"], draw)


def cinder_brood() -> dict[str, Any]:
    """From above: a giant ember-orange wasp queen with a gray cinder block strapped across her back, and a
    Bad Bug looking forward out of each of its three cells. The banded abdomen with its sting, four glassy
    swept wings and the three green bugs side by side have to survive at 24 pixels."""
    defs = UnitDefs(WORLD, "broodwing")
    flame = hide_ramp(palette.ENEMY_COLORS["broodwing"], "#5a1408", "#fff3b0")
    glow, dusk = mix(flame.mid, flame.light, 0.5), mix(flame.mid, flame.shadow, 0.5)
    char = mix(INK, RUST.shadow, 0.15)
    acid = hide_ramp(palette.ENEMY_COLORS["minion"], "#2b2a0c", "#fbffc4")

    # The membrane lets the ground through, so its ink lies on the outline and not under the paint.
    membrane = defs.radial("membrane", (2, 0), 20, (
        (0.4, EMBER, 1), (0.65, flame.mid, 0.9), (1, glow, 0.75)))
    veins = {"stroke": mix(dusk, flame.shadow, 0.4), "stroke_width": 0.5}

    def wing(points: Sequence[Point], front_edge: str, vein_lines: str) -> str:
        outline = svg.smooth_path(points)
        return (svg.path(outline, membrane, 1, stroke=INK, stroke_width=1.1)
                + svg.path(vein_lines, "none", 1, **veins)
                + svg.path(front_edge, "none", 1, stroke="#fff3d0", stroke_width=0.8))

    fore = defs.shape("fore", wing(
        [(5.6, -4), (5.4, -9.4), (2.6, -13.4), (-2.6, -16.5), (-8.4, -18), (-11.6, -17), (-10.4, -14),
         (-5.4, -10), (0.6, -4.6)],
        "M4.6-9.8Q1.4-14-6.4-16.8", "M2-8.6Q-2-13-9.8-15.6"))
    hind = defs.shape("hind", wing(
        [(0.6, -4), (-4, -8.4), (-9.6, -11.6), (-14.6, -12.6), (-16.8, -11.2), (-15.2, -8.4), (-10, -6),
         (-2.6, -3)],
        "M-5-8.7Q-9.4-11.2-13.6-11.6", "M-4-7Q-9-9.6-15-10.6"))

    belly = svg.smooth_path(symmetric_outline([
        (-4, 0), (-4.8, -2.4), (-7.4, -5.2), (-10.4, -5.2), (-13.6, -3), (-16.6, -0.7)]))
    shell = rounded_paint(defs, "shell", 6.4, (
        (0, flame.light), (0.3, glow), (0.65, flame.mid), (0.95, dusk)))
    # The bands end within the ink of the outline, so they need no clip path.
    abdomen = defs.shape("abdomen", (
        svg.path("M-15.4-1.3Q-16.8-.4-18.4 0-16.8.4-15.4 1.3Z", BONE.light, **ink_line(INK, 0.55))
        + svg.path(belly, shell, 1, **ink_line(INK, 0.9))
        + svg.path("M-7.6-5.1Q-10.2 0-7.6 5.1M-11.2-4.8Q-13.6 0-11.2 4.8M-14.2-2.6Q-15.6 0-14.2 2.6",
                   "none", stroke=char, stroke_width=1.7, stroke_linecap="butt")))
    # The narrow waist is what makes her a wasp and not a bee.
    thorax = defs.shape("thorax", (
        svg.path("M-1-2.4Q-3.6-.8-5.2-1.2V1.2Q-3.6.8-1 2.4Z", char, **ink_line(INK, 0.8))
        + svg.path(svg.smooth_path(symmetric_outline([
            (10.4, 0), (9.6, -4), (6.6, -6.4), (1.6, -6), (-1.4, -3), (-2, 0)])), shell, 1,
                   **ink_line(INK, 0.9))))

    skull = svg.smooth_path(symmetric_outline([
        (16, 0), (15.4, -2.2), (13.4, -4.9), (11, -5.1), (9.4, -3), (9, 0)]))
    feeler = "M13-4.6Q13.8-8 17.6-9.8"
    head = defs.shape("head", (
        mirrored_pair(
            svg.path("M13.8-3Q17.8-3.8 17.9-.2L16.6-1 15-.6Z", BONE.light, **ink_line(INK, 0.55))
            + svg.path(feeler, "none", stroke=INK, stroke_width=2.1)
            + svg.path(feeler, "none", stroke=EMBER, stroke_width=0.9))
        + svg.path(skull, shell, 1, **ink_line(INK, 0.85))
        + mirrored_pair(
            svg.path("M15.4-1.7Q14.8-4.8 12-5.4 9.8-5 10.7-2.8 12.2-1.1 15.4-1.7Z", char)
            + svg.path("M14.3-2.8Q13.4-4.1 12-4.2", "none", 1, stroke=palette.HAZARD, stroke_width=0.9))))

    # The notches at both ends are what makes a gray box a cinder block.
    block_outline = symmetric_outline([
        (4.7, 0), (4.7, -10), (1.9, -10), (1.5, -9.2), (-1.5, -9.2), (-1.9, -10), (-4.7, -10), (-4.7, 0)])
    concrete = mix(CONCRETE.shadow, CONCRETE.mid, 0.4)
    cells = (-6.1, 0, 6.1)
    ember = defs.radial("ember", (0, 0), 4.2, ((0.4, "#fff3b0"), (0.7, palette.HAZARD), (1, EMBER)))
    amber = mix(EMBER, INK, 0.55)
    holes = "".join(svg.rect(-3.3, place - 2.35, 6.6, 4.7, None, 0.5) for place in cells)
    straps = "M4.4-3.05H6.2M-4.4-3.05H-5"
    block = defs.shape("block", (
        svg.rect(-4.7, -10, 9.4, 20, INK, stroke=INK, stroke_width=2.4, opacity=0.25)
        + edged_outline(block_outline, concrete, INK, CONCRETE.light, 0.85, 0.7)
        + svg.group(holes, None, fill=amber, stroke=INK, stroke_width=0.7)
        + mirrored_pair(svg.path(straps, None, stroke=INK, stroke_width=3)
                        + svg.path(straps, None, stroke=RUST.mid, stroke_width=1.8))))
    flare = defs.shape("flare", svg.rect(-3.3, -2.35, 6.6, 4.7, ember, 0.5, stroke=INK, stroke_width=0.7))
    # At this size the Bad Bug keeps its split back and its two round eyes.
    bug = defs.shape("bug", (
        svg.path("M-1.4 0-2.2-2.7M.2 0 .8-2.9M-1.4 0-2.2 2.7M.2 0 .8 2.9", None, stroke=INK,
                 stroke_width=0.6)
        + svg.ellipse(-0.6, 0, 2.5, 2, defs.radial("bug-shell", (0, 0), 3, (
            (0, acid.light), (0.6, acid.mid), (1, mix(acid.mid, acid.shadow, 0.5)))), stroke=INK,
                      stroke_width=0.5)
        + svg.path("M-3 0H.2", None, stroke=acid.shadow, stroke_width=0.5)
        + "".join(svg.path("M1.4-1.1h0M1.4 1.1h0", None, stroke=paint, stroke_width=width)
                  for paint, width in ((INK, 2.3), (palette.HAZARD, 1.6), (INK, 0.7)))))

    def draw(pose: Pose) -> str:
        if pose.action == "walk":
            wings = (turned_pair(hind, 6 * pose.stride(), (-1, -4), 0.88 + 0.12 * pose.stride(-90))
                     + turned_pair(fore, 8 * pose.stride(-45), (3, -4), 0.88 + 0.12 * pose.stride(-135)))
        else:
            sweep, spread = ((16, 0.85), (-16, 1), (-4, 0.92))[pose.index]
            wings = (turned_pair(hind, sweep * 0.6, (-1, -4), spread)
                     + turned_pair(fore, sweep, (3, -4), spread))
        throws = pose.name == "attack1"
        brood = ""
        for index, place in enumerate(cells):
            if throws and index == 1:
                brood += svg.use(flare)
            else:
                brood += svg.use(bug, svg.translate(0.4 + 0.4 * pose.stride(120 * index), place)
                                 + svg.scale(0.95))
        # In the strike she curls up and ducks, and the bug from the middle cell jumps over her head.
        duck = -3.4 if throws else 0
        flung = svg.use(bug, "translate(14)scale(1.7)") if throws else ""
        return (wings + svg.use(abdomen, svg.translate(-2) + svg.scale(0.88, 1) if throws else "")
                + svg.use(head, svg.translate(duck)) + svg.use(thorax)
                + svg.group(svg.use(block) + brood, "translate(3)") + flung)

    return enemy_record("broodwing", defs, palette.ENEMY_COLORS["broodwing"], draw)


HEAVY_FLYERS: dict[str, Callable[[], dict[str, Any]]] = {"skyhold": sky_hold, "broodwing": cinder_brood}
