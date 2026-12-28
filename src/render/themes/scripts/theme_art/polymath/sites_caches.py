"""The caches of Polymath, chests strapped with the unknown X, and the supply drop."""

from __future__ import annotations

import math
from collections.abc import Sequence

from .. import svg
from ..color import Ramp, darken, lighten, mix
from ..images import tile_image
from ..outline import inset_outline, seeded_random
from ..shading import UnitDefs, ink_line, lit_edges, painted_shadow
from ..svg import Point
from . import palette
from .sites_shared import (INK, between, circle_path, curved_bevel, limestone_apron, rectangle,
                           shadow_place, spoke, turned)

BRASS, IVORY, SLATE, STEEL, WALNUT = (
    palette.BRASS, palette.IVORY, palette.SLATE, palette.STEEL, palette.WALNUT)
# The diamond on a reward card and the cube of the drop. Both mean a reward, like the golden ring
# that the renderer draws around them.
SUNLIT_GOLD = palette.TOWER_COLORS["sniper"]
GOLD = Ramp(mix(SUNLIT_GOLD, BRASS.shadow, 0.75), mix(SUNLIT_GOLD, BRASS.mid, 0.25),
            lighten(SUNLIT_GOLD, 0.45))
# The planks lie in full light, so they are lighter than the walnut in the shade.
PLANK = Ramp(WALNUT.mid, mix(WALNUT.mid, WALNUT.light, 0.75), "#a88258")


def cut_square(origin: Point, size: float, cut: float) -> list[Point]:
    """A square without its corners, clockwise from the west end of the north edge."""
    (left, top), right, bottom = origin, origin[0] + size, origin[1] + size
    return [(left + cut, top), (right - cut, top), (right, top + cut), (right, bottom - cut),
            (right - cut, bottom), (left + cut, bottom), (left, bottom - cut), (left, top + cut)]


def walnut_lid(defs: UnitDefs, corners: Sequence[Point]) -> str:
    """Four planks that run from north to south. `corners` is an upright square."""
    (left, top), size = corners[0], corners[1][0] - corners[0][0]
    width = size / 4
    wood = defs.linear("wood", corners[0], corners[2], (
        (0, PLANK.light), (0.45, PLANK.mid), (1, PLANK.shadow)))
    gaps = "".join(f"M{svg.numbers((left + index * width, top + 0.4))}v{svg.number(size - 0.8)}"
                   for index in (1, 2, 3))
    return (svg.polygon(corners, wood, **ink_line(INK, 0.9))
            + svg.path(gaps, "none", stroke=WALNUT.shadow, stroke_width=0.7)
            + svg.path(gaps, "none", stroke=PLANK.light, stroke_width=0.35, transform="translate(.5)")
            + lit_edges(corners, lighten(PLANK.light, 0.2), WALNUT.shadow, 0.8))


def wood_grain(corners: Sequence[Point]) -> str:
    """One long line on each of the four planks."""
    (left, top), size = corners[0], corners[1][0] - corners[0][0]
    random_source = seeded_random("walnut")
    lines = ""
    for index in range(4):
        start = left + (index + 0.55) * size / 4, top + size * random_source.uniform(0.08, 0.5)
        bend, length = random_source.uniform(-0.8, 0.8), random_source.uniform(8, 11)
        lines += f"M{svg.numbers(start)}q{svg.numbers((bend, 4, 0, length))}"
    return svg.path(lines, "none", stroke=WALNUT.shadow, stroke_width=0.35, opacity=0.7)


def steel_straps(defs: UnitDefs, center: Point, reach: float, tick_places: Sequence[float]) -> str:
    """Two steel rules that cross as an X. A bolt holds each end. The shaded half of a rule lies away
    from the light, which is the same side of both. `tick_places` are distances from the middle."""
    outline = rectangle((-reach, -2), (2 * reach, 4))
    bolts = "".join(circle_path((side * (reach - 2.6), 0), 0.75) for side in (-1, 1))
    ticks = "".join(f"M{svg.numbers((side * place, -1.3))}v{svg.number(1.9 if index % 2 else 1.2)}"
                    for side in (-1, 1) for index, place in enumerate(tick_places))
    strap = defs.shape("strap", (
        svg.polygon(outline, lighten(STEEL.light, 0.3), stroke=INK, stroke_width=1.5)
        + svg.polygon(rectangle((-reach + 0.7, 0), (2 * reach - 1.4, 1.3)),
                      mix(STEEL.mid, STEEL.light, 0.25))
        + svg.path(ticks, "none", stroke=INK, stroke_width=0.5)
        + svg.path(bolts, STEEL.mid, stroke=INK, stroke_width=0.6)))
    shadow = defs.shape("strap-shadow", svg.polygon(outline, "#000", opacity=0.4))
    return "".join(svg.use(shadow, f"{shadow_place(center, 1.6)} {turn}")
                   + svg.use(strap, f"{svg.translate(*center)} {turn}")
                   for turn in (svg.rotate(45), svg.rotate(-45)))


def lock_disc(defs: UnitDefs, center: Point, radius: float) -> str:
    """A round brass lock with degree ticks around its keyhole, like the dial of an instrument."""
    left, top = center
    rim = curved_bevel(defs, "lock-rim", BRASS, center, radius)
    bright = Ramp(BRASS.mid, mix(BRASS.mid, BRASS.light, 0.6), lighten(BRASS.light, 0.25))
    plate = defs.lit_plate("lock", bright, (left - radius * 0.6, top - radius * 0.6),
                            (radius * 1.5, radius * 1.5))
    ticks = "".join(spoke(center, 45 * index, radius * 0.72, radius * 0.9) for index in range(8))
    size = radius / 5
    keyhole = (circle_path((left, top - 0.9 * size), 1.45 * size)
               + svg.polygon_path([(left + across * size, top + down * size) for across, down in (
                   (-0.7, -0.4), (0.7, -0.4), (1.3, 2.7), (-1.3, 2.7))]))
    return (painted_shadow(circle_path(center, radius + 0.3), 1.8, 0.45)
            + svg.circle(*center, radius, rim, stroke=INK, stroke_width=1)
            + svg.path(ticks, "none", stroke=darken(BRASS.shadow, 0.35), stroke_width=0.5)
            + svg.circle(*center, radius * 0.7, plate, stroke=BRASS.shadow, stroke_width=0.4)
            + svg.path(keyhole, INK))


def reward_card(defs: UnitDefs) -> str:
    """A pale card with a faceted golden diamond, centered on the origin."""
    paper = defs.linear("card", (-4, -5), (4, 6), (
        (0, "#fffdf4"), (0.6, IVORY.light), (1, IVORY.mid)))
    return defs.shape("reward-card", (
        svg.rect(-4.3, -5.9, 8.6, 11.8, paper, 1.1, **ink_line(INK, 0.7))
        + svg.path("M0-4.1L3.1 0L0 4.1L-3.1 0Z", GOLD.mid, stroke=INK, stroke_width=0.8)
        + svg.path("M0-4.1V0H-3.1Z", GOLD.light)
        + svg.path("M0 4.1V0H3.1Z", mix(GOLD.mid, GOLD.shadow, 0.6))))


def placed_card(card: str, position: Point, degrees: float, size: float, height: float) -> str:
    turn = f"{svg.rotate(degrees)} {svg.scale(size)}".strip()
    shadow = svg.rect(-4.9, -6.5, 9.8, 13, INK, 1.4, opacity=0.4,
                      transform=f"{shadow_place(position, height)} {turn}")
    return shadow + svg.use(card, f"{svg.translate(*position)} {turn}")


def sealed_cache() -> str:
    """A closed chest. Two steel straps cross over its lid, and a round lock holds them."""
    defs = UnitDefs("polymath", "cache-sealed")
    center = (18, 18)
    apron = limestone_apron(defs, cut_square((3, 3), 30, 4.6), "M18 3.6v28.8M3.6 18h28.8")
    corners = rectangle((6, 6), (24, 24))
    lid = (painted_shadow(svg.polygon_path(corners), 3) + walnut_lid(defs, corners)
           + wood_grain(corners))
    return tile_image(apron + lid + steel_straps(defs, center, 18, (8.7, 10.3, 11.9, 13.5))
                      + lock_disc(defs, center, 6.8),
                      defs.markup)


def unlocked_cache() -> str:
    """The open chest with a fan of cards in a golden glow. Its lid lies half under it in the south-east,
    with the straps and the lock still on."""
    defs = UnitDefs("polymath", "cache-unlocked")
    apron = limestone_apron(defs, cut_square((1.8, 1.8), 23.6, 3.2), "")
    lid_center, lid_turn = (23.4, 23.4), 12
    lid_corners = rectangle((14.4, 14.4), (18, 18))
    lid = (painted_shadow(svg.polygon_path(turned(lid_corners, lid_turn, lid_center)), 1.2)
           + svg.group(walnut_lid(defs, lid_corners) + steel_straps(defs, lid_center, 12, (6.4, 7.9))
                       + lock_disc(defs, lid_center, 4.6), svg.rotate(lid_turn, *lid_center)))
    corners = rectangle((3.4, 3.4), (19.8, 19.8))
    wall = defs.linear("wall", (4, 4), (23, 23), ((0, PLANK.light), (1, WALNUT.mid)))
    glow = defs.radial("glow", (13.3, 13.3), 11.5, (
        (0.4, "#fff0b0"), (0.8, "#ffc94a"), (1, "#d88a2a")))
    box = (painted_shadow(svg.polygon_path(corners), 4, 0.5)
           + svg.polygon(corners, wall, **ink_line(INK, 0.9))
           + lit_edges(corners, lighten(PLANK.light, 0.35), WALNUT.shadow, 0.6)
           + svg.polygon(inset_outline(corners, 1.7), glow, stroke=INK, stroke_width=0.8))
    card = reward_card(defs)
    cards = (placed_card(card, (9.2, 13.8), -16, 0.88, 0.8)
             + placed_card(card, (17.4, 13.8), 16, 0.88, 0.8)
             + placed_card(card, (13.3, 13.2), 0, 1.12, 1.8))
    return tile_image(apron + lid + box + cards, defs.markup)


def torn_strap(defs: UnitDefs) -> str:
    """What is left of a steel rule at a corner of the chest: it bends away and ends in a jagged tear. It
    points along +X."""
    ticks = "M.6-1.3v1.2M2.2-1.3v1.9"
    return defs.shape("strap", (
        svg.path("M-1.4-2H3.6L6.6-4.6L7.4-2.8L9.4-2.2L5.2 2H-1.4Z", lighten(STEEL.light, 0.3),
                 stroke=INK, stroke_width=1.5)
        + svg.path("M-.7 0H4.4L4.9 1.3H-.7Z", mix(STEEL.mid, STEEL.light, 0.25))
        + svg.path("M3.6-2L6.6-4.6L7.4-2.8L9.4-2.2L5.2 2Z", STEEL.mid, stroke=INK, stroke_width=0.5)
        + svg.path(ticks, "none", stroke=INK, stroke_width=0.5)))


def broken_cache() -> str:
    """The chest torn into two halves, slab and all. Its planks end in long splinters around one dark hole.
    The card stays whole and bright, because it still waits for a click."""
    defs = UnitDefs("polymath", "cache-broken")
    # Both breaks run from the north-east to the south-west, plank by plank.
    north_break = [(22.4, 5.4), (21.8, 7.8), (20.8, 6.8), (19.4, 12), (17.6, 8.6), (16.8, 10.2),
                   (16, 14.6), (14, 11.2), (12.6, 18.2), (11.4, 13.8), (10.6, 15.6), (9.6, 21.2),
                   (8, 17.2), (6.8, 23.4), (5.4, 20.6)]
    south_break = [(30.6, 15.4), (29, 12.2), (27.4, 19.2), (25.8, 16.4), (24.8, 24.4), (23.2, 21),
                   (21.8, 18.4), (20.4, 25.6), (18.8, 23), (17.8, 28.2), (16, 24.8), (14.4, 29.6),
                   (13.4, 28.4), (13, 30.6)]
    wood = defs.linear("wood", (6, 6), (30, 30), (
        (0, PLANK.light), (0.45, PLANK.mid), (1, PLANK.shadow)))
    strap = torn_strap(defs)
    slabs = halves = ""
    for corner, tear, slab, turn, gaps, fresh_wood_height, strap_turn in (
            ((5.4, 5.4), north_break, [(2.8, 7), (7, 2.8), (25.4, 2.8), (21, 9), (9, 21), (2.8, 26)], -4,
             "M10.8 6v8.4M16.8 6v3", -1.4, 45),
            ((30.6, 30.6), south_break,
             [(33.2, 29), (29, 33.2), (10.6, 33.2), (15, 27), (27, 15), (33.2, 10)], 4,
             "M18.6 24.6v5.4M24.7 25v5", 1.4, 225)):
        lid = [corner, *tear]
        fresh_wood = [*tear, *[(left, top + fresh_wood_height) for left, top in reversed(tear)]]
        offset = svg.rotate(turn, *corner)
        slabs += svg.group(limestone_apron(defs, slab, ""), offset)
        halves += svg.group(
            painted_shadow(svg.polygon_path(lid), 2.4)
            + svg.polygon(lid, wood, **ink_line(INK, 0.9))
            + svg.path(gaps, "none", stroke=WALNUT.shadow, stroke_width=0.7)
            + svg.polygon(fresh_wood, mix(PLANK.light, IVORY.light, 0.6))
            + svg.use(strap, f"{svg.translate(*corner)} {svg.rotate(strap_turn)}"),
            offset)
    hole = [(20, 6), (25.8, 6), (29.6, 10.4), (29.6, 17), (16, 29.4), (10.8, 29.4), (6.4, 25), (6.4, 19)]
    depth = defs.linear("depth", (11, 11), (25, 25), (
        (0.3, darken(WALNUT.shadow, 0.75)), (1, darken(WALNUT.shadow, 0.35))))
    inside = svg.polygon(hole, depth, **ink_line(INK, 0.9))
    return tile_image(slabs + inside + halves + placed_card(reward_card(defs), (18, 18), 16, 1, 2),
                      defs.markup)


CACHES = {
    "sealed": sealed_cache,
    "unlocked": unlocked_cache,
    "broken": broken_cache,
}


def fallen_canopy(defs: UnitDefs, vent: Point, seam_ends: Sequence[Point],
                  bulges: Sequence[float]) -> str:
    """The parachute on the ground: eight soft panels between the vent and a scalloped hem. Each panel
    swells past the line between its two seam ends by about half its bulge."""
    turns, hem_middles = [], []
    for index, bulge in enumerate(bulges):
        middle = between(seam_ends[index], seam_ends[(index + 1) % 8], 0.5)
        turn = between(vent, middle, 1 + bulge / math.dist(vent, middle))
        turns.append(svg.numbers((*turn, *seam_ends[(index + 1) % 8])))
        hem_middles.append(between(middle, turn, 0.5))
    hem = f"M{svg.numbers(seam_ends[0])}" + "".join(f"Q{turn}" for turn in turns) + "Z"
    slate_panels = folds = highlights = seams = ""
    for index, (seam_end, hem_middle) in enumerate(zip(seam_ends, hem_middles)):
        seam = svg.polygon_path([vent, seam_end], closed=False)
        seams += seam
        if index % 2:
            slate_panels += f"{seam}Q{turns[index]}Z"
        hollow = between(between(vent, seam_end, 0.55), between(vent, hem_middle, 0.55), 0.55)
        folds += (f"{seam}L{svg.numbers(between(seam_end, hem_middle, 0.5))}"
                  f"Q{svg.numbers((*hollow, *vent))}Z")
        crest = between(vent, between(hem_middle, seam_ends[(index + 1) % 8], 0.2), 0.92)
        inner = between(vent, hem_middle, 0.3)
        near_side, far_side = (between(vent, between(hem_middle, end, share), 0.62) for end, share in (
            (seam_end, 0.3), (seam_ends[(index + 1) % 8], 0.85)))
        highlights += (f"M{svg.numbers(inner)}Q{svg.numbers((*far_side, *crest))}"
                       f"Q{svg.numbers((*near_side, *inner))}Z")
    light = defs.linear("light", (7, 5), (29, 24), (
        (0, "#fff", 0.4), (0.45, "#fff", 0), (0.46, INK, 0), (1, INK, 0.38)))
    return (painted_shadow(hem, 1.8) + svg.path(hem, IVORY.light, **ink_line(INK, 0.9))
            + svg.path(slate_panels, SLATE.light) + svg.path(folds, INK, opacity=0.3)
            + svg.path(highlights, "#fff", opacity=0.2) + svg.path(hem, light)
            + svg.path(seams, "none", stroke=INK, stroke_width=0.45)
            + svg.circle(*vent, 1.2, SLATE.shadow, stroke=INK, stroke_width=0.4))


def golden_cube(defs: UnitDefs, corners: Sequence[Point], center: Point) -> str:
    """The cube from above: a flat top inside a broad bevel, and a chalk ribbon that crosses both."""
    top = [between(center, corner, 0.76) for corner in corners]
    north, east, south, west = (
        svg.polygon_path([corners[side], corners[(side + 1) % 4], top[(side + 1) % 4], top[side]])
        for side in range(4))
    ribbon = ""
    for start in (0, 1):
        near, far = corners[start:start + 2], (corners[start - 1], corners[start + 2])
        ribbon += svg.polygon_path([between(*near, 0.4), between(*near, 0.6), between(*far, 0.6),
                                    between(*far, 0.4)])
    gold = defs.linear("gold", corners[0], corners[2], (
        (0, GOLD.light), (0.35, GOLD.mid), (1, mix(GOLD.mid, GOLD.shadow, 0.3))))
    return (svg.polygon(corners, gold, **ink_line(INK, 0.9))
            + svg.path(west + north, GOLD.light, opacity=0.75)
            + svg.path(east, GOLD.shadow, opacity=0.75) + svg.path(south, BRASS.shadow, opacity=0.75)
            + svg.path(ribbon, palette.CHALK, **ink_line(BRASS.shadow, 0.45))
            + svg.path(east + south, BRASS.shadow, opacity=0.35))


def supply_drop() -> str:
    """A golden cube in front of its fallen parachute. Three taut cords tie the corners of the cube to the
    hem. The picture narrows toward its corners, where the pulsing ring of the renderer comes closest."""
    defs = UnitDefs("polymath", "supply-drop")
    seam_ends = [(15.8, 4.3), (22.1, 7.5), (26.8, 13.1), (26.3, 19.4), (17.9, 22), (7.6, 20.6), (4.2, 14.6),
                 (9.4, 8.7)]
    canopy = fallen_canopy(defs, (15.4, 10.9), seam_ends, (4.8, 3.6, 5.4, 3.4, 3, 5, 4.2, 4.2))
    center = (19.9, 22.5)
    corners = turned(rectangle((13.4, 16), (13, 13)), -14, center)
    cords = "".join(svg.polygon_path([seam_ends[seam], corners[corner]], closed=False)
                    for seam, corner in ((6, 0), (2, 1), (5, 3)))
    return tile_image(
        canopy + painted_shadow(svg.polygon_path(corners), 3, 0.5)
        + svg.path(cords, "none", stroke=INK, stroke_width=1.4)
        + svg.path(cords, "none", stroke=palette.CHALK, stroke_width=0.7)
        + golden_cube(defs, corners, center), defs.markup)
