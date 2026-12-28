"""The ground of the Sunspice Coast: beach sand, saffron earth, olive grass and cinnamon-red rock."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from functools import partial
from typing import Any

from .. import svg
from ..images import DETAIL_SIZE
from ..outline import irregular_outline, polar, rounded_path, seeded_random, signed_area, tapered_stroke
from ..shading import UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from .ground_sunspice_props import (cinnamon_bundle, clove, clove_orange, date_palm, dried_slices,
                                    dry_palm_leaf, grass_swathe, lost_quill, olive_sprig, olive_tree,
                                    shell_line, spilled_spice, star_anise, washed_up_shells,
                                    windfall_oranges)
from .ground_textures import (WORLD, Cell, ContourMap, Field, brush_stroke, cut_half, leaf_blade, packed_stones,
                              periodic_noise, plate_cells, region_ground, ripple_field, rounded_loop,
                              scattered_shapes, shape_variants, soft_patches, soft_tone)


def spice_road(defs: UnitDefs, fill: str) -> str:
    """The paved road of the spice carts, date-brown and worn smooth. Where flagstones are missing, trodden
    earth shows, with tracks of boots and paws, crumbs, and the spices that the carts lost."""
    source = seeded_random(WORLD, 1, "path", 4)
    texture = SeamlessTexture(DETAIL_SIZE)
    remains = periodic_noise(source, DETAIL_SIZE, 1.5, 4.5)
    markup = soft_patches(defs, source, "damp", "#22160f", 0.3, texture.scatter(source, 7, 56), (32, 54), -30)
    markup += old_paving(defs, source, remains)
    markup += blown_spice(defs, source, texture, (("#b07f35", 30), ("#b3562e", 34)), 8)
    trails = []
    for name, footprint, count in (("boot", boot_print(), 6), ("paw", paw_print(), 5)):
        shape = defs.shape(name, svg.path(footprint, None, digits=1))
        trails.append(defs.shape(f"t{len(trails)}", trail(source, shape, count)))
    walked = scattered_shapes(source, trails, texture.scatter(source, 6, 62), 22)
    markup += (svg.group(walked, "translate(.35 .45)", fill="#80654e", opacity=0.3)
               + svg.group(walked, None, fill="#1f140d", opacity=0.3))
    crumbs = shape_variants(defs, "c", earth_crumbs, source, (7, 4))
    bare = [center for center in texture.scatter(source, 120, 12) if remains(*center) < PAVED_ABOVE]
    markup += scattered_shapes(source, crumbs, bare[:16], 9)
    cloves = shape_variants(defs, "v", lost_cloves, source, (1, 2))
    return markup + scattered_shapes(source, cloves, texture.scatter(source, 8, 50), 8)


# The paving is gone where the noise that decides about it stays below this.
PAVED_ABOVE = -0.32


def old_paving(defs: UnitDefs, source: random.Random, remains: Field) -> str:
    """Flat stones, sunk into the earth so far that only a lit edge and a thin shadow stand out."""
    tones = ["", "", ""]
    for index, (center, stone) in enumerate(packed_stones(source, DETAIL_SIZE, 13, 12, 4)):
        if remains(*center) + source.uniform(-0.2, 0.2) > PAVED_ABOVE:
            for left, top in repeated_places(center, 12):
                shift_x, shift_y = left - center[0], top - center[1]
                tones[index * 7 % 3] += svg.polygon_path([(point[0] + shift_x, point[1] + shift_y)
                                                          for point in stone])
    stones = [defs.shape(f"stones{index}", svg.path(path_data, None, digits=0))
              for index, path_data in enumerate(tones)]

    def layer(colors: Sequence[str], offset: str, opacity: float | None = None) -> str:
        markup = "".join(svg.use(stone, fill=color, stroke=color) for stone, color in zip(stones, colors))
        return svg.group(markup, offset, stroke_width=2.6, opacity=opacity)

    return (layer(["#1c120c"] * 3, "translate(.6 .8)", 0.5) + layer(["#665040"] * 3, "translate(-.25-.35)")
            + layer(("#463629", "#4b3a2e", "#423227"), "translate(.1 .1)"))


def spice_dust(source: random.Random, color: str, count: int) -> str:
    """Powder that was trodden in: grains that lie close in the middle and thin out."""
    paths = ["", ""]
    for index in range(count):
        left, top = source.gauss(0, 5), source.gauss(0, 2.4)
        paths[index % 2] += f"M{svg.numbers((left, top), 1)}h0"
    return (svg.path(paths[0], None, stroke=color, stroke_width=0.9, opacity=0.35)
            + svg.path(paths[1], None, stroke=color, stroke_width=0.5, opacity=0.7))


def boot_print() -> str:
    """Sole and heel of a boot that walks along +X."""
    return "M-1 0Q-.9-.8.5-.95 2.1-.9 2.1 0 2.1.9.5.95-.9.8-1 0ZM-2.7-.7H-1.6V.7H-2.7Q-3.2 0-2.7-.7Z"


def paw_print() -> str:
    """The pad and four toes of a teddy bear."""
    toes = "".join(f"M{svg.numbers((left - 0.45, top), 2)}a.45.45 0 1 0 .9 0 .45.45 0 1 0-.9 0Z"
                   for left, top in ((1, -1.35), (1.75, -0.5), (1.75, 0.5), (1, 1.35)))
    return "M-1.3 0Q-1.2-1.3-.1-1.1.9-.8.9 0 .9.8-.1 1.1-1.2 1.3-1.3 0Z" + toes


def trail(source: random.Random, footprint: str, count: int) -> str:
    """Steps to the left and the right in turn, in a slight curve."""
    markup, curve = "", source.uniform(-4, 4)
    for index in range(count):
        along = 6.6 * (index - (count - 1) / 2) + source.uniform(-0.5, 0.5)
        side = 1.9 if index % 2 else -1.9
        turn = svg.rotate(round(source.uniform(-9, 9)))
        markup += svg.use(footprint, svg.translate(along, side + curve * (along / 20) ** 2) + turn)
    return markup


def earth_crumbs(source: random.Random, count: int) -> str:
    """Crumbs of the crust around one that is larger, each with its shadow."""
    markup = {"#5d4737": "", "#6f5643": ""}
    shadows = ""
    for index in range(count):
        size = source.uniform(0.9, 1.3) if index == 0 else source.uniform(0.3, 0.7)
        center = polar(2.6 * index ** 0.55 * source.uniform(0.7, 1.2), 137 * index)
        outline = irregular_outline(source, center, size * 1.2, size, 5, 0.25)
        shadows += svg.polygon_path([(left + 0.35, top + 0.45) for left, top in outline])
        markup[list(markup)[index % 2]] += svg.polygon_path(outline)
    return svg.path(shadows, "#160d08", digits=1, opacity=0.55) + "".join(
        svg.path(path_data, color, digits=1) for color, path_data in markup.items())


def lost_cloves(source: random.Random, count: int) -> str:
    """Cloves that fell from a sack and were pressed into the ground."""
    markup = ""
    for index in range(count):
        turn = svg.rotate(round(source.uniform(0, 360)))
        markup += svg.group(clove("#7a5234", "#1c110a", "#a37650"),
                            svg.translate(*polar(4.4 * index ** 0.7, 130 * index)) + turn)
    return markup


def beach_sand(defs: UnitDefs, fill: str) -> str:
    """Sand as fine as sugar. The wind drew low ripples into it, which turn with the breeze, fade out
    toward their lee side and leave smooth places, where a few grains sparkle."""
    source = seeded_random(WORLD, 1, "terrain1", 7)
    texture = SeamlessTexture(DETAIL_SIZE)
    ripples = ripple_field(source, DETAIL_SIZE, 13, -22, 1.8)
    bend_x, bend_y = (periodic_noise(source, DETAIL_SIZE, 1, 2.3) for _axis in (0, 1))
    calm = periodic_noise(source, DETAIL_SIZE, 2, 5)
    markup = soft_patches(defs, source, "sun", "#fff8e0", 0.42, texture.scatter(source, 6, 60), (34, 54), -28)
    markup += soft_patches(defs, source, "damp", "#c9a062", 0.2, texture.scatter(source, 6, 60), (30, 50), -28)

    def crest(left: float, top: float) -> float:
        bent_place = left + 8 * bend_x(left, top), top + 10 * bend_y(left, top)
        return ripples(*bent_place) - 0.7 * calm(left, top)

    crests = ContourMap(crest, DETAIL_SIZE, 110, 4, 40)
    broad, narrow = (defs.shape(name, svg.path(crests.share_above(share, 0.95, smallest), None))
                     for name, share, smallest in (("broad", 0.19, 22), ("narrow", 0.1, 9)))
    # The far steps of the shadow use the shorter shape, so that it tapers with the ripple.
    for step, (shape, opacity) in enumerate(((broad, 0.08), (broad, 0.07), (narrow, 0.07), (narrow, 0.07),
                                             (narrow, 0.06), (narrow, 0.05))):
        markup += svg.use(shape, svg.translate(0.3 + 0.4 * step, 0.5 + 0.65 * step), fill="#b48340",
                          opacity=opacity)
    for shape, lift, opacity in ((broad, 0.5, 0.18), (broad, 0, 0.26), (narrow, 0.5, 0.16), (narrow, 0, 0.24)):
        markup += svg.use(shape, svg.translate(-0.6 * lift, -lift), fill="#fff7e0", opacity=opacity)
    grains = shape_variants(defs, "g", sugar_grains, source, (7, 11, 5))
    return (markup + scattered_shapes(source, grains, texture.scatter(source, 13, 40), 11)
            + blown_spice(defs, source, texture, (("#c8843c", 36), ("#b8683c", 30)), 4))


def sugar_grains(source: random.Random, count: int) -> str:
    """Coarse grains in a loose handful: brown cane sugar and white crystals."""
    paths = ["", ""]
    for index in range(count):
        place = polar(9 * source.random() ** 0.8, source.uniform(0, 360))
        paths[index % 2] += f"M{svg.numbers(place, 1)}h0"
    return (svg.path(paths[0], None, stroke="#b08446", stroke_width=0.6, opacity=0.6)
            + svg.path(paths[1], None, stroke="#fffdf4", stroke_width=0.75))


def saffron_earth(defs: UnitDefs, fill: str) -> str:
    """Earth baked by the sun like gingerbread: broad domed plates, cracks that run out into nothing,
    crumbly pores, grains of sugar, and paprika and saffron powder that the wind left here."""
    source = seeded_random(WORLD, 1, "terrain2", 16)
    texture = SeamlessTexture(DETAIL_SIZE)
    plates = plate_cells(source, DETAIL_SIZE, 22, 28, 0.8)
    markup = soft_patches(defs, source, "baked", "#a9622a", 0.2, texture.scatter(source, 7, 58), (30, 52), 20)
    markup += soft_patches(defs, source, "dome", "#f0c86c", 0.26, [plate.center for plate in plates[::2]],
                           (24, 34), 0, 0.8)
    hollows = [source.choice(plate.outline) for plate in plates]
    markup += soft_patches(defs, source, "paprika", "#b8562c", 0.2, hollows[::5], (18, 28), 20)
    markup += soft_patches(defs, source, "turmeric", "#f4cc50", 0.3, hollows[2::5], (18, 28), 20)
    crack = defs.shape("crack", svg.path(open_cracks(source, plates, 0.55), None))
    markup += (svg.use(crack, stroke="#9a5c22", stroke_width=6, opacity=0.05)
               + svg.use(crack, stroke="#9a5c22", stroke_width=3.6, opacity=0.06)
               + svg.use(crack, stroke="#9a5c22", stroke_width=1.6, opacity=0.1)
               + svg.use(crack, "translate(.65 .85)", fill="#f8dc98", opacity=0.38)
               + svg.use(crack, fill="#83501f", opacity=0.42))
    pores = shape_variants(defs, "p", crumb_pores, source, (7, 11, 5))
    markup += scattered_shapes(source, pores, texture.scatter(source, 20, 34), 11, lambda center: 0)
    sugar = shape_variants(defs, "s", sugar_crystals, source, (2, 4, 1))
    markup += scattered_shapes(source, sugar, texture.scatter(source, 16, 38), 9, lambda center: 0)
    return markup + blown_spice(defs, source, texture, (("#b2522a", 40), ("#f6d05e", 40)), 6)


def blown_spice(defs: UnitDefs, source: random.Random, texture: SeamlessTexture,
                kinds: Sequence[tuple[str, int]], count: int) -> str:
    """Small drifts of powder, `kinds` gives the color and the number of grains of each."""
    dust = [defs.shape(f"d{index}", spice_dust(source, *kind)) for index, kind in enumerate(kinds)]
    return scattered_shapes(source, dust, texture.scatter(source, count, 50), 14,
                            lambda center: -30 + source.uniform(-20, 20))


def open_cracks(source: random.Random, plates: Sequence[Cell], kept_share: float) -> str:
    """Some of the borders between the plates as one connected net. A crack is widest where it meets
    others and runs out where it ends alone."""
    def corner_key(point: Point) -> tuple[int, int]:
        left, top = (round(value * 4) % (DETAIL_SIZE * 4) for value in point)
        return left, top

    borders = []
    for own, plate in enumerate(plates):
        corners = [*plate.outline, plate.outline[0]]
        for index, neighbor in enumerate(plate.neighbors):
            if own < neighbor and math.dist(corners[index], corners[index + 1]) > 1:
                borders.append((corners[index], corners[index + 1]))
    # A very short border would show as a gap or a stub, so it goes with the cracks that it joins.
    short = [border for border in borders if math.dist(*border) < 7]
    kept = [border for border in borders if border not in short and source.random() < kept_share]
    meetings: dict[tuple[int, int], int] = {}
    for border in [*kept, *short]:
        if border in short and any(corner_key(point) not in meetings for point in border):
            continue
        for point in border:
            meetings[corner_key(point)] = meetings.get(corner_key(point), 0) + 1
    kept += [border for border in short if all(corner_key(point) in meetings for point in border)]
    markup = ""
    for start, end in kept:
        length = math.dist(start, end)
        steps = max(3, round(length / 8.5))
        normal = ((end[1] - start[1]) / length, (start[0] - end[0]) / length)
        line, widths = [], []
        ends = [0.1 if meetings[corner_key(point)] == 1 else 2 for point in (start, end)]
        for step in range(steps + 1):
            share = step / steps
            sway = 0 if step in (0, steps) else source.uniform(-1.7, 1.7)
            line.append((start[0] + (end[0] - start[0]) * share + normal[0] * sway,
                         start[1] + (end[1] - start[1]) * share + normal[1] * sway))
            middle = source.uniform(0.9, 1.5)
            widths.append(ends[0] if step == 0 else ends[1] if step == steps
                          else middle * min(1.0, 0.5 + ends[0] / 2 + share, 0.5 + ends[1] / 2 + 1 - share))
        markup += "".join(map(svg.polygon_path, texture_copies(tapered_stroke(line, widths))))
    return markup


def crumb_pores(source: random.Random, count: int) -> str:
    """Small holes in the crust, dark above and with a lit lower rim."""
    dark, light = ["", ""], ["", ""]
    for index in range(count):
        left, top = polar(9 * math.sqrt(source.random()), source.uniform(0, 360))
        dark[index % 3 > 0] += f"M{svg.numbers((left, top), 1)}h0"
        light[index % 3 > 0] += f"M{svg.numbers((left + 0.3, top + 0.4), 1)}h0"
    return (svg.path(light[0] + light[1], None, stroke="#f8dc98", stroke_width=1.1, opacity=0.5)
            + "".join(svg.path(path_data, None, stroke="#8f5a26", stroke_width=width, opacity=0.7)
                      for path_data, width in zip(dark, (1.3, 0.8))))


def sugar_crystals(source: random.Random, count: int) -> str:
    """Coarse white sugar that stuck to the crust, with a thin shadow."""
    crystals = shadows = ""
    for index in range(count):
        center = polar(6 * math.sqrt(index), 140 * index + source.uniform(-30, 30))
        corners = irregular_outline(source, center, 0.95, 0.75, 4, 0.2)
        crystals += svg.polygon_path(corners)
        shadows += svg.polygon_path([(left + 0.4, top + 0.5) for left, top in corners])
    return (svg.path(shadows, "#8f5a26", digits=1, opacity=0.5)
            + svg.path(crystals, "#fff4da", digits=1, opacity=0.9))


def olive_grass(defs: UnitDefs, fill: str) -> str:
    """The floor of an olive grove: swathes of long grass that the sea wind combs, narrow fallen leaves,
    and wild saffron crocus."""
    source = seeded_random(WORLD, 1, "terrain3", 4)
    texture = SeamlessTexture(DETAIL_SIZE)
    markup = (soft_patches(defs, source, "sun", "#b9b45c", 0.3, texture.scatter(source, 6, 62), (36, 58),
                           -30, 0.7)
              + soft_patches(defs, source, "shade", "#5f6d30", 0.24, texture.scatter(source, 6, 62), (34, 54),
                             -30, 0.7))
    wind = periodic_noise(source, DETAIL_SIZE, 1, 3)
    growth = periodic_noise(source, DETAIL_SIZE, 2, 6)
    swathes = shape_variants(defs, "g", grass_swathe, source, (25, 29, 19))
    places = [center for center in texture.scatter(source, 130, 12) if growth(*center) > 0]
    markup += scattered_shapes(source, swathes, places, 13, lambda center: 60 * wind(*center) - 32)
    drift = periodic_noise(source, DETAIL_SIZE, 2, 5)
    litter = shape_variants(defs, "l", olive_litter, source, (3, 5, 2))
    markup += scattered_shapes(source, litter, [center for center in texture.scatter(source, 30, 24)
                                                if drift(*center) > 0.3], 9)
    petals = defs.shape("petals", svg.path("".join(leaf_blade(polar(0.2, 60 * petal), 1.9, 60 * petal, 1.3)
                                                   for petal in range(6)), None))
    flowers = shape_variants(defs, "f", partial(crocus_group, petals=petals), source, (3, 1))
    bare = [center for center in texture.scatter(source, 60, 26) if growth(*center) < 0][:6]
    return markup + scattered_shapes(source, flowers, bare, 8)


def olive_litter(source: random.Random, count: int) -> str:
    """Narrow leaves, some with the silver underside up and some already brown."""
    leaves, shadows = {"#c3c89c": "", "#a08349": ""}, ""
    for index in range(count):
        left, top = polar(source.uniform(3, 7.5) if index else 0, 137 * index + source.uniform(-30, 30))
        leaf = leaf_blade((0, 0), source.uniform(2.8, 4), source.uniform(0, 360), 1.2, source.uniform(-12, 12))
        color = source.choice(list(leaves))
        leaves[color] += f"M{svg.numbers((left, top), 1)}{leaf.replace('M', 'm', 1)}"
        shadows += f"M{svg.numbers((left + 0.4, top + 0.5), 1)}{leaf.replace('M', 'm', 1)}"
    return svg.path(shadows, "#4a5526", digits=1, opacity=0.4) + "".join(
        svg.path(path_data, color, digits=1, opacity=0.85) for color, path_data in leaves.items() if path_data)


def crocus_group(source: random.Random, count: int, petals: str) -> str:
    """Small pale violet flowers with six petals and three red threads in the middle."""
    markup = ""
    for index in range(count):
        center = polar(4.6 * math.sqrt(index), 125 * index + source.uniform(-20, 20))
        turn = round(source.uniform(0, 60))
        shadow_place, place = (svg.translate(center[0] + shift, center[1] + 1.25 * shift) + svg.rotate(turn)
                               for shift in (0.4, 0))
        threads = "".join(brush_stroke((0, 0), 1, 120 * thread + 30) for thread in range(3))
        markup += (svg.use(petals, shadow_place, fill="#4a5526", opacity=0.4)
                   + svg.use(petals, place, fill="#b7a3b8")
                   + svg.path(threads, None, stroke="#b5542a", stroke_width=0.4, transform=place))
    return markup


def cinnamon_rock(defs: UnitDefs, fill: str) -> str:
    """Sandstone the color of cinnamon that split into flat slabs of three sizes. Rain rounded their corners
    and wore the upper layer of many back to a low ledge. Between them lie crumbs and blown spice."""
    source = seeded_random(WORLD, 1, "terrain4", 3)
    texture = SeamlessTexture(DETAIL_SIZE)
    slabs = sandstone_slabs(source)
    markup = soft_patches(defs, source, "paprika", "#a5502c", 0.4, texture.scatter(source, 7, 56), (24, 38), 24)
    markup += soft_patches(defs, source, "turmeric", "#b98440", 0.3, texture.scatter(source, 5, 66), (18, 30),
                           24)
    tones = ["", "", ""]
    for index, slab in enumerate(slabs):
        corner_radius = min(6, longest_side(slab) / 5)
        tones[index % 3] += "".join(rounded_path(copy, corner_radius)
                                    for copy in texture_copies(worn_outline(source, slab, 1.2)))
    shapes = [defs.shape(f"slabs{index}", svg.path(outlines, None, digits=0))
              for index, outlines in enumerate(tones)]

    def layer(colors: Sequence[str], offset: str | None, opacity: float | None = None) -> str:
        return svg.group("".join(svg.use(shape, fill=color) for shape, color in zip(shapes, colors)),
                         offset, opacity=opacity)

    for drop, opacity in ((3.8, 0.08), (2.9, 0.09), (2.1, 0.12), (1.2, 0.42)):
        markup += layer(["#4a2414"] * 3, svg.translate(0.6 * drop, 0.8 * drop), opacity)
    markup += layer(["#a0654a"] * 3, "translate(-.3-.4)") + layer(("#874c32", "#8a5035", "#844a33"), None)
    ledges = ""
    for slab in slabs:
        if longest_side(slab) < 24 or source.random() < 0.35:
            continue
        rest = shrunk_outline(slab, source.uniform(2, 4))
        if source.random() < 0.7:
            rest = max(broken_outline(source, rest), key=lambda piece: abs(signed_area(piece)))
        ledges += "".join(rounded_path(copy, 5) for copy in texture_copies(worn_outline(source, rest, 1.6)))
    ledge = defs.shape("ledge", svg.path(ledges, None, digits=0))
    markup += (svg.use(ledge, "translate(.8 1.1)", fill="#4a2414", opacity=0.13)
               + svg.use(ledge, "translate(.4 .5)", fill="#4a2414", opacity=0.22)
               + svg.use(ledge, "translate(-.3-.3)", fill="#a86f50", opacity=0.45)
               + svg.use(ledge, fill="#8c5237"))
    pores = shape_variants(defs, "p", rock_pores, source, (9, 6, 12))
    markup += scattered_shapes(source, pores, texture.scatter(source, 20, 32), 8, lambda center: 0)
    joints = [place for place in texture.scatter(source, 150, 9)
              if not any(covers(slab, place) for slab in slabs)]
    crumbs = shape_variants(defs, "c", rock_crumbs, source, (3, 5, 4))
    return markup + scattered_shapes(source, crumbs, joints[:26], 6, lambda center: 0)


def sandstone_slabs(source: random.Random) -> list[list[Point]]:
    """Large slabs, medium ones that broke in two, and places where only small stones are left."""
    slabs = []
    kinds = ("large", "medium", "small", "large", "medium", "small", "large")
    for index, plate in enumerate(plate_cells(source, DETAIL_SIZE, 15, 40, 0.6)):
        kind = kinds[index % len(kinds)]
        outline = shrunk_outline(plate.outline, source.uniform(0.6, 2.4))
        if kind == "large" and longest_side(outline) < 58:
            slabs.append(outline)
            continue
        halves = broken_outline(source, outline)
        if kind == "small":
            # One half is bare ground, the other a few stones.
            slabs += [shrunk_outline(piece, source.uniform(1.5, 4))
                      for piece in broken_outline(source, halves[0])]
        else:
            slabs += [shrunk_outline(half, source.uniform(0.6, 1.8)) for half in halves]
    return [blunt_outline(slab) for slab in slabs if len(slab) > 2 and abs(signed_area(slab)) > 30]


def blunt_outline(outline: Sequence[Point]) -> list[Point]:
    """The outline without its sharp corners, which break off first."""
    blunt = []
    for before, corner, after in zip([outline[-1], *outline[:-1]], outline, [*outline[1:], outline[0]]):
        turns = [math.atan2(other[1] - corner[1], other[0] - corner[0]) for other in (before, after)]
        angle = abs((turns[1] - turns[0] + math.pi) % (2 * math.pi) - math.pi)
        if angle > math.radians(80):
            blunt.append(corner)
            continue
        blunt += [(corner[0] + (other[0] - corner[0]) * share, corner[1] + (other[1] - corner[1]) * share)
                  for other in (before, after) for share in (min(0.45, 6 / math.dist(corner, other)),)]
    return blunt


def covers(outline: Sequence[Point], place: Point) -> bool:
    """Whether a place of the texture lies on a convex shape that may cross its edges."""
    turn = 1 if signed_area(outline) > 0 else -1
    return any(all(turn * ((end[0] - start[0]) * (place[1] + shift_y - start[1])
                           - (end[1] - start[1]) * (place[0] + shift_x - start[0])) > 0
                   for start, end in zip(outline, [*outline[1:], outline[0]]))
               for shift_x in (-DETAIL_SIZE, 0, DETAIL_SIZE) for shift_y in (-DETAIL_SIZE, 0, DETAIL_SIZE))


def rock_pores(source: random.Random, count: int) -> str:
    """Holes that the rain left in the sandstone, each with a lit lower rim."""
    dark, light = ["", ""], ""
    for index in range(count):
        left, top = polar(6.5 * math.sqrt(source.random()), source.uniform(0, 360))
        dark[index % 3 > 0] += f"M{svg.numbers((left, top), 1)}h0"
        light += f"M{svg.numbers((left + 0.3, top + 0.4), 1)}h0"
    return (svg.path(light, None, stroke="#b27a59", stroke_width=0.9, opacity=0.5)
            + "".join(svg.path(path_data, None, stroke="#54291a", stroke_width=width, opacity=0.6)
                      for path_data, width in zip(dark, (1.2, 0.7))))


def rock_crumbs(source: random.Random, count: int) -> str:
    """Round crumbs around one that is larger, each with its shadow."""
    crumbs = shadows = ""
    for index in range(count):
        size = source.uniform(1.1, 1.8) if index == 0 else source.uniform(0.4, 0.9)
        center = polar(2.8 * index ** 0.6 * source.uniform(0.8, 1.2), 137 * index + source.uniform(-30, 30))
        outline = irregular_outline(source, center, size * 1.2, size, 6, 0.25)
        crumbs += rounded_loop(outline)
        shadows += rounded_loop([(left + 0.4, top + 0.5) for left, top in outline])
    return svg.path(shadows, "#3d1c10", digits=1, opacity=0.5) + svg.path(crumbs, "#a0634a", digits=1)


def shrunk_outline(outline: Sequence[Point], distance: float) -> list[Point]:
    """A convex outline with every edge moved inward. Nothing is left of one that is too narrow."""
    turn = 1 if signed_area(outline) > 0 else -1
    kept = list(outline)
    for start, end in zip(outline, [*outline[1:], outline[0]]):
        length = math.dist(start, end) or 1.0
        outward = turn * (end[1] - start[1]) / length, turn * (start[0] - end[0]) / length
        kept = cut_half(kept, start, outward, -distance)
    return kept


def texture_copies(outline: Sequence[Point], margin: float = 4) -> list[list[Point]]:
    """The outline, and its copies at the opposite edges that it reaches. `margin` leaves room for a shadow."""
    copies = ([(left + shift_x, top + shift_y) for left, top in outline]
              for shift_x in (-DETAIL_SIZE, 0, DETAIL_SIZE) for shift_y in (-DETAIL_SIZE, 0, DETAIL_SIZE))
    return [copy for copy in copies
            if all(max(values) > -margin and min(values) < DETAIL_SIZE + margin for values in zip(*copy))]


def longest_side(outline: Sequence[Point]) -> float:
    return max(math.dist(first, second) for first in outline for second in outline)


def broken_outline(source: random.Random, outline: Sequence[Point]) -> list[list[Point]]:
    """The two parts of a slab that broke across its length."""
    start, end = max(((first, second) for first in outline for second in outline),
                     key=lambda pair: math.dist(*pair))
    share = source.uniform(0.38, 0.62)
    place = (start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share)
    degrees = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0])) + source.uniform(-18, 18)
    return [cut_half(list(outline), place, polar(1, degrees + turn), 0) for turn in (0, 180)]


def worn_outline(source: random.Random, outline: Sequence[Point], sway: float) -> list[Point]:
    """Very short edges disappear, and long ones get a corner that stands out or in by up to `sway`."""
    corners = [corner for index, corner in enumerate(outline) if math.dist(corner, outline[index - 1]) > 2.5]
    worn = []
    for corner, following in zip(corners, [*corners[1:], corners[0]]):
        worn.append(corner)
        length = math.dist(corner, following)
        if length > 9:
            share, offset = source.uniform(0.35, 0.65), source.uniform(-sway, sway) / length
            delta_x, delta_y = following[0] - corner[0], following[1] - corner[1]
            worn.append((corner[0] + delta_x * share + delta_y * offset,
                         corner[1] + delta_y * share - delta_x * offset))
    return worn


def sunspice_coast() -> dict[str, Any]:
    painters = {
        "path": (spice_road, (spilled_spice, lost_quill, dry_palm_leaf)),
        "terrain1": (beach_sand, (partial(date_palm, seed=1, size=0.87), washed_up_shells, shell_line)),
        "terrain2": (saffron_earth, (partial(date_palm, seed=2, size=0.8), partial(star_anise, pale=False),
                                     clove_orange)),
        "terrain3": (olive_grass, (olive_tree, windfall_oranges, olive_sprig)),
        "terrain4": (cinnamon_rock, (cinnamon_bundle, partial(star_anise, pale=True), dried_slices)),
    }
    return region_ground(1, painters, soft_tone(1, "#7a3b12", "#fff0b4", 0.1, 0.07))
