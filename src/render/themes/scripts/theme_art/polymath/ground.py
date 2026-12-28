"""Ground of Polymath. A texture is painted in three passes: soft patches, then short brush marks
that give the surface its character, then a few small accents.

A texture painter takes the unit name for its ids and the fill of its surface. All its colors are
mixes of that fill, so it works on any fill. A prop painter takes the same two arguments."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from typing import Any

from .. import svg
from ..color import Ramp, mix
from ..images import DETAIL_SIZE, TONE_SIZE, detail_image, prop_image
from ..outline import irregular_outline, polar, seeded_random
from ..shading import SHADOW_DIRECTION, UnitDefs
from ..svg import Point
from ..texture import SeamlessTexture, repeated_places
from . import palette

INK = palette.INK
FULL_TURN = 2 * math.pi
# Consecutive multiples of this share of a turn fill a disc evenly, as in a sunflower.
GOLDEN_TURN = 0.382
CAST_SHADOW_OPACITY = 0.3

Painter = Callable[[str, str], str]


class BrushMarks:
    """Many short marks of one paint in a single path, which is the only way to fit hundreds of
    them into the byte limit of a texture."""

    def __init__(self) -> None:
        self._data: list[str] = []

    def add(self, start: Point, relative_data: str, reach: float) -> None:
        """`reach` is how far the mark extends from its start."""
        self._data += [f"M{svg.numbers(place, 1)}{relative_data}"
                       for place in repeated_places(start, reach)]

    def line(self, start: Point, length: float, degrees: float, bend: float = 0.0) -> None:
        """`bend` turns the first half of the line away from its direction, in degrees."""
        end = polar(length, degrees)
        data = "l" + svg.numbers(end, 1)
        if bend:
            data = "q" + svg.numbers((*polar(length * 0.55, degrees - bend), *end), 1)
        self.add(start, data, length + 1)

    def leaf(self, start: Point, length: float, degrees: float, width: float,
             sag: float = 0.0) -> None:
        """A filled mark with a point at both ends. `sag` moves its middle to the side."""
        end_x, end_y = polar(length, degrees)
        side_x, side_y = polar(1, degrees + 90)
        near, far = ((end_x / 2 + side_x * offset, end_y / 2 + side_y * offset)
                     for offset in (sag + width, sag - width))
        outward = svg.numbers((*near, end_x, end_y), 1)
        back = svg.numbers((far[0] - end_x, far[1] - end_y, -end_x, -end_y), 1)
        self.add(start, f"q{outward}q{back}", length + abs(sag) + width)

    def drawn(self, paint: str, width: float, opacity: float) -> str:
        return svg.path("".join(self._data), "none", stroke=paint, stroke_width=width,
                        opacity=opacity)

    def filled(self, paint: str, opacity: float) -> str:
        return svg.path("".join(self._data), paint, opacity=opacity)


def light_share(degrees: float) -> float:
    """1 for a slope that faces the light in the north-west, -1 for one that faces away."""
    return math.cos(math.radians(degrees + 135))


def smooth_noise(random_source: random.Random,
                 wave_counts: Sequence[int]) -> Callable[[float, float], float]:
    """A slowly changing value, mostly between -1 and 1, that repeats with the texture."""
    waves = [(random_source.randint(-count, count), random_source.choice((-count, count)),
              random_source.uniform(0, FULL_TURN)) for count in wave_counts for _repeat in range(2)]

    def value(point_x: float, point_y: float) -> float:
        return sum(math.sin(FULL_TURN * (wave_x * point_x + wave_y * point_y) / DETAIL_SIZE + phase)
                   for wave_x, wave_y, phase in waves) / math.sqrt(len(waves) * 0.9)

    return value


def soft_patches(texture: SeamlessTexture, defs: UnitDefs, random_source: random.Random,
                 paints: Sequence[str], count: int, radius_range: Point, opacity: float,
                 minimum_distance: float) -> None:
    """Patches without an edge, stretched and turned at random, in alternating paints."""
    gradients = [
        defs.radial(f"patch{index}", (0, 0), 1, ((0, paint), (0.45, paint, 0.6), (1, paint, 0)))
        for index, paint in enumerate(paints)]
    for index, center in enumerate(texture.scatter(random_source, count, minimum_distance)):
        radius = random_source.uniform(*radius_range)
        turn, stretch = random_source.uniform(0, 180), random_source.uniform(0.55, 0.9)
        shape = svg.rotate(round(turn)) + svg.scale(radius, radius * stretch)
        strength = opacity * random_source.uniform(0.6, 1)

        def draw(center_x: float, center_y: float, paint: str = gradients[index % len(gradients)],
                 shape: str = shape, strength: float = strength) -> str:
            return svg.circle(0, 0, 1, paint, opacity=strength,
                              transform=svg.translate(center_x, center_y) + shape)

        texture.stamp(draw, *center)


def texture_parts(unit: str) -> tuple[random.Random, UnitDefs, SeamlessTexture]:
    return seeded_random(unit), UnitDefs("polymath", unit), SeamlessTexture(DETAIL_SIZE)


def finished_texture(texture: SeamlessTexture, defs: UnitDefs, *layers: str) -> str:
    """The soft patches of `texture` under the layers, whose marks have their copies already."""
    return detail_image(texture.content + "".join(layers), defs.markup)


def mowing_bands(defs: UnitDefs, light: str, dark: str, opacity: float) -> str:
    """Two sets of broad light and dark bands that cross at right angles, 40 units wide, with soft edges.
    They lie at an angle to the tiles, so no band can be taken for a row of tiles. Each set repeats
    after 90 units one way and 180 the other, so it fits the texture."""
    markup = ""
    for name, end in (("bands", (36, 18)), ("cross-bands", (-18, 36))):
        paint = defs.linear(name, (0, 0), end, (
            (0.3, light, opacity), (0.5, light, 0), (0.5, dark, 0), (0.7, dark, opacity)), spread="reflect")
        markup += svg.rect(0, 0, DETAIL_SIZE, DETAIL_SIZE, paint)
    return markup


def mown_lawn(unit: str, fill: str) -> str:
    """Verdant terrain 1: a short lawn, mown lengthwise and then across. Clover flowers stand in it in
    groups of one to four."""
    source, defs, texture = texture_parts(unit)
    light, dark = mix(fill, "#e6ee9a", 0.42), mix(fill, "#1f4a3c", 0.4)
    soft_patches(texture, defs, source, (light, dark), 12, (22, 40), 0.16, 40)
    bands = mowing_bands(defs, light, dark, 0.13)
    light_blades, dark_blades = BrushMarks(), BrushMarks()
    for index in range(420):
        root = source.uniform(0, DETAIL_SIZE), source.uniform(0, DETAIL_SIZE)
        blades = light_blades if index % 2 else dark_blades
        blades.line(root, source.uniform(1.4, 3), source.uniform(0, 360))
    flowers = BrushMarks()
    for index, center in enumerate(texture.scatter(source, 14, 34)):
        for flower in range(index % 4 + 1):
            flowers.line(polar(2.4 if index % 4 else 0, 90 * flower + 20 * index, center), 0.1, 0)
    return finished_texture(
        texture, defs, bands,
        light_blades.drawn(light, 0.5, 0.4), dark_blades.drawn(dark, 0.5, 0.36),
        flowers.drawn(mix(fill, palette.CHALK, 0.55), 1.3, 0.8))


def grass_tuft(random_source: random.Random, light: str, dark: str, blade_count: int) -> str:
    """A tuft with a radius of about 7 around the origin, seen from above: long blades that spread
    to all sides over short ones. Those toward the light are the bright ones."""
    lit_blades, shaded_blades = BrushMarks(), BrushMarks()
    # In the middle of the texture, so that no blade gets a copy.
    middle, turn = (DETAIL_SIZE / 2, DETAIL_SIZE / 2), random_source.uniform(0, 360)
    for blade in range(blade_count):
        degrees = turn + 360 * blade / blade_count + random_source.uniform(-14, 14)
        length = random_source.uniform(5, 7.6) if blade % 2 else random_source.uniform(2.6, 4.4)
        is_lit = light_share(degrees) > random_source.uniform(-0.6, 0.4)
        blades = lit_blades if is_lit else shaded_blades
        blades.leaf(polar(0.4, degrees, middle), length, degrees, 0.5,
                    random_source.uniform(-1.3, 1.3))
    return svg.group(shaded_blades.filled(dark, 0.44) + lit_blades.filled(light, 0.44),
                     svg.translate(-middle[0], -middle[1]))


def tall_meadow(unit: str, fill: str) -> str:
    """Verdant terrain 2: tufts of long grass in groups, dense in some places and trodden down in
    others."""
    source, defs, texture = texture_parts(unit)
    light, dark = mix(fill, "#dcec8a", 0.4), mix(fill, "#143f38", 0.42)
    soft_patches(texture, defs, source, (dark, light, dark), 18, (18, 36), 0.2, 32)
    tufts = [defs.shape(f"tuft{index}", grass_tuft(source, light, dark, 13)) for index in range(5)]
    groups = []
    for index in range(6):
        turn, content = source.uniform(0, 360), ""
        for member in range(3):
            center = polar(source.uniform(5, 7.5), turn + 120 * member)
            content += svg.use(tufts[(index + member) % 5], f"translate({svg.numbers(center, 1)})"
                               + svg.scale(round(source.uniform(0.6, 1), 2)))
        groups.append(defs.shape(f"group{index}", content))
    growth, meadow, loose_blades = smooth_noise(source, (2, 3)), "", BrushMarks()
    for index, center in enumerate(texture.scatter(source, 74, 16)[:63]):
        size = 0.85 + 0.25 * growth(*center)
        if size < 0.72:
            for _blade in range(5):
                loose_blades.line(polar(source.uniform(0, 8), source.uniform(0, 360), center),
                                  source.uniform(1.4, 2.6), source.uniform(0, 360))
            continue
        for place in repeated_places(center, 15):
            meadow += svg.use(groups[index % 6], f"translate({svg.numbers(place, 1)})"
                              + svg.scale(round(size, 2)))
    return finished_texture(texture, defs, loose_blades.drawn(light, 0.6, 0.4), meadow)


def leaf_heath(unit: str, fill: str) -> str:
    """Verdant terrain 3: low shrubs with round leaves, each a heap with a lit north-west side."""
    source, defs, texture = texture_parts(unit)
    light, dark = mix(fill, "#b9dc74", 0.4), mix(fill, "#0b2a2c", 0.45)
    soft_patches(texture, defs, source, (dark, light), 12, (20, 38), 0.26, 40)
    shade, dark_leaves, light_leaves = BrushMarks(), BrushMarks(), BrushMarks()
    for center_x, center_y in texture.scatter(source, 46, 19)[:39]:
        radius = source.uniform(6, 10)
        for index in range(5):
            lobe_x, lobe_y = polar(radius * 0.62, 72 * index + source.uniform(-20, 20))
            shade.line((center_x + 0.9 + lobe_x, center_y + 1.2 + lobe_y), source.uniform(1, 3),
                       source.uniform(0, 360))
        leaf_count = round(radius * 1.9)
        for index in range(leaf_count):
            degrees = 360 * GOLDEN_TURN * index + source.uniform(-14, 14)
            distance = radius * math.sqrt((index + 0.4) / leaf_count)
            is_lit = light_share(degrees) * distance / radius + 0.2 > source.uniform(-0.3, 0.3)
            leaves = light_leaves if is_lit else dark_leaves
            leaves.line(polar(distance, degrees, (center_x, center_y)), source.uniform(0.7, 1.6),
                        degrees + source.uniform(-40, 40))
    return finished_texture(texture, defs, shade.drawn(dark, 6, 0.2),
                            dark_leaves.drawn(dark, 1.9, 0.34), light_leaves.drawn(light, 1.9, 0.34))


def fern_floor(unit: str, fill: str) -> str:
    """Verdant terrain 4: ferns in deep shade, rosettes of many curved fronds."""
    source, defs, texture = texture_parts(unit)
    light, dark = mix(fill, "#9cc86a", 0.32), mix(fill, "#03141a", 0.5)
    soft_patches(texture, defs, source, (dark, light, dark), 14, (20, 40), 0.27, 38)
    light_fronds, dark_fronds = BrushMarks(), BrushMarks()
    for center in texture.scatter(source, 26, 26)[:21]:
        radius, turn, curl = source.uniform(8, 17), source.uniform(0, 360), source.choice((-1, 1))
        frond_count = round(8.5 + radius * 0.25)
        for index in range(frond_count):
            degrees = turn + 360 * index / frond_count + source.uniform(-8, 8)
            is_lit = light_share(degrees) > source.uniform(-0.5, 0.5)
            fronds = light_fronds if is_lit else dark_fronds
            fronds.leaf(polar(1, degrees, center), radius * source.uniform(0.65, 1.05),
                        degrees + 14 * curl, 1.25, 2.1 * curl)
    return finished_texture(texture, defs, dark_fronds.filled(dark, 0.38),
                            light_fronds.filled(light, 0.3))


def plowed_loam(unit: str, fill: str) -> str:
    """Verdant path: packed loam with clods and dents, and between them the remains of furrows, two
    or three in parallel, in a different direction in every place."""
    source, defs, texture = texture_parts(unit)
    light, dark = mix(fill, "#e8c48c", 0.26), mix(fill, "#120a08", 0.55)
    soft_patches(texture, defs, source, (dark, light, dark), 16, (18, 36), 0.19, 34)
    shaded_walls, lit_walls = BrushMarks(), BrushMarks()
    for center in texture.scatter(source, 17, 36):
        degrees, sag = source.uniform(0, 180), source.uniform(-2, 2)
        furrow_count = source.choice((1, 2, 2, 3))
        for furrow in range(furrow_count):
            length, width = source.uniform(9, 22), source.uniform(0.7, 1.2)
            offset = (furrow - (furrow_count - 1) / 2) * source.uniform(4.6, 6)
            start_x, start_y = polar(-length / 2 + source.uniform(-5, 5), degrees,
                                     polar(offset, degrees + 90, center))
            shaded_walls.leaf((start_x, start_y), length, degrees, width, sag)
            # The far wall of a furrow, in the south-east, catches the light.
            lit_walls.leaf((start_x + 0.6, start_y + 0.8), length * 0.9, degrees, 0.5, sag)
    dents, dent_edges = BrushMarks(), BrushMarks()
    clods, crumbs = (BrushMarks(), BrushMarks()), (BrushMarks(), BrushMarks())
    for index, (center_x, center_y) in enumerate(texture.scatter(source, 210, 7)[:178]):
        length, degrees = source.uniform(0.4, 1.7), source.uniform(0, 180)
        if index % 7 == 0:
            dents.line((center_x, center_y), length * 1.6, degrees)
            dent_edges.line((center_x + 0.7, center_y + 0.9), length * 1.6, degrees)
            continue
        below, above = clods if index % 7 == 1 else crumbs
        below.line((center_x + 0.5, center_y + 0.6), length, degrees)
        above.line((center_x, center_y), length, degrees)
    return finished_texture(
        texture, defs, shaded_walls.filled(dark, 0.32), lit_walls.filled(light, 0.34),
        dent_edges.drawn(light, 3, 0.2), dents.drawn(dark, 3, 0.26),
        crumbs[0].drawn(dark, 1.4, 0.36), crumbs[1].drawn(light, 1, 0.34),
        clods[0].drawn(dark, 3.4, 0.32), clods[1].drawn(light, 2.5, 0.3))


def region_tone(unit: str, light: str, dark: str) -> str:
    """Large soft areas of light and shade over the whole board."""
    defs, texture = UnitDefs("polymath", unit), SeamlessTexture(TONE_SIZE)
    soft_patches(texture, defs, seeded_random(unit), (light, dark), 12, (55, 85), 0.1, 62)
    return texture.image(defs.markup)


def foliage_ramp(fill: str) -> Ramp:
    """Leaves of a prop, a step darker and cooler than the grass it stands on."""
    return Ramp(mix(fill, "#0a2a26", 0.62), mix(fill, "#1d5a34", 0.3), mix(fill, "#dcec8a", 0.36))


def prop_parts(unit: str) -> tuple[random.Random, UnitDefs]:
    return seeded_random(unit), UnitDefs("polymath", unit)


def contour(fill: str, strength: float = 0.62) -> str:
    """The outline of a prop: the dark shade of its ground, so that it does not stand out like the
    ink of a unit."""
    return mix(fill, INK, strength)


def cast_offset(height: float) -> str:
    return svg.translate(SHADOW_DIRECTION[0] * height, SHADOW_DIRECTION[1] * height)


def tally_sticks(unit: str, fill: str) -> str:
    """Four fallen sticks and one across: somebody counts."""
    source, defs = prop_parts(unit)
    bark = Ramp(*(mix(shade, fill, 0.14) for shade in palette.WALNUT))
    heading = source.choice((-1, 1)) * source.uniform(28, 42)
    side_x, side_y = polar(1, heading, (0, 0))

    def stick(offset: float, length: float, degrees: float, shadow_height: float) -> str:
        """Tapered, slightly bent, with a pale cut at the thick end."""
        center = 18 + side_x * offset, 18 + side_y * offset
        start, end = polar(length / 2, degrees + 180, center), polar(length / 2, degrees, center)
        across_x, across_y = polar(1, degrees + 90)
        bend = source.uniform(-0.8, 0.8)
        middle = center[0] + across_x * bend, center[1] + across_y * bend

        def side(share: float) -> list[Point]:
            """A line along the stick: `share` 0 is its middle, 1 and -1 are its edges."""
            return [(point_x + across_x * share * half_width, point_y + across_y * share * half_width)
                    for (point_x, point_y), half_width in ((start, 1.25), (middle, 1.1), (end, 0.8))]

        outline = svg.polygon_path([*side(1), *reversed(side(-1))])
        # The half that faces the light, whichever way the stick lies.
        lit_side = 1 if light_share(degrees + 90) > 0 else -1
        lit_half = svg.polygon_path([*side(lit_side * 0.85), *reversed(side(lit_side * 0.15))])
        return (svg.path(outline, "#000", opacity=CAST_SHADOW_OPACITY,
                         transform=cast_offset(shadow_height))
                + svg.path(outline, mix(bark.mid, bark.shadow, 0.25), stroke=contour(fill),
                           stroke_width=0.7)
                + svg.path(lit_half, mix(bark.mid, bark.light, 0.7))
                + svg.polyline([side(0.8)[0], side(-0.8)[0]],
                               mix(palette.IVORY.mid, bark.light, 0.35), 0.8))

    content = "".join(
        stick(5.2 * (index - 1.5) + source.uniform(-0.6, 0.6), source.uniform(14, 17.5),
              heading + 90 + source.uniform(-9, 9) + 180 * source.randrange(2), 1.1)
        for index in range(4))
    content += stick(0.4, 22, heading + source.choice((-14, 14)), 1.7)
    return prop_image(content, defs.markup)


def counted_pebbles(unit: str, fill: str, flat: bool = False) -> str:
    """One large stone, two middle ones and three small ones, each number lying together. `flat`
    presses them into the path."""
    source, defs = prop_parts(unit)
    stone = Ramp(*(mix(shade, fill, 0.68 if flat else 0.46) for shade in palette.LIMESTONE))
    shapes = []
    for index in range(3):
        base = defs.shape(f"base{index}", svg.path(
            svg.smooth_path(irregular_outline(source, (0, 0), 3, 2.6, 7, 0.2)), None))
        shapes.append(defs.shape(f"stone{index}", (
            svg.use(base, cast_offset(0.4 if flat else 1.1), opacity=CAST_SHADOW_OPACITY)
            + svg.use(base, fill=mix(stone.shadow, stone.mid, 0.15), stroke=contour(fill, 0.5),
                      stroke_width=0.6)
            + svg.use(base, "translate(-.35 -.4)scale(.7)", fill=mix(stone.mid, stone.shadow, 0.35))
            + svg.use(base, "translate(-.8 -.9)scale(.34)",
                      fill=mix(stone.mid, stone.light, 0.15)))))
    turn, content, drawn = source.uniform(0, 360), "", 0
    for member_count, size, spread in ((1, 1.5, 0), (2, 1.05, 3), (3, 0.74, 2.6)):
        group_center = polar(6.4, turn + 120 * member_count, (18, 18))
        group_turn = source.uniform(0, 360)
        for member in range(member_count):
            degrees = group_turn + 360 * member / member_count + source.uniform(-14, 14)
            center = polar(spread, degrees, group_center)
            place = svg.translate(*center) + svg.scale(size * source.uniform(0.92, 1.08))
            content += svg.use(shapes[drawn % 3], place)
            drawn += 1
    return prop_image(content, defs.markup)


def flat_pebbles(unit: str, fill: str) -> str:
    return counted_pebbles(unit, fill, flat=True)


def clover_patch(unit: str, fill: str) -> str:
    """Three-leaf clover, and one with four leaves for whoever looks closely."""
    (source, defs), foliage = prop_parts(unit), foliage_ramp(fill)
    heart = "M0-.3C-1.9-.7-3.4-2.4-2.6-3.8-2-4.7-.6-4.5 0-3.7.6-4.5 2-4.7 2.6-3.8 3.4-2.4 1.9-.7 0-.3z"
    leaf = defs.shape("leaf", (
        svg.path(heart, mix(foliage.mid, foliage.shadow, 0.18), stroke=foliage.shadow, stroke_width=0.45)
        + svg.path("M-1.7-2.2Q0-3.5 1.7-2.2", "none", stroke=mix(foliage.mid, foliage.light, 0.6),
                   stroke_width=0.5)))
    three_leaves, four_leaves = (
        defs.shape(f"plant{count}", "".join(svg.use(leaf, svg.rotate(360 * index / count))
                                            for index in range(count))) for count in (3, 4))
    spots = ((12.4, 13.4), (21.6, 11.8), (16.8, 20.4), (25, 19.8), (10.6, 23.6), (21.4, 26))
    shade = "".join(svg.circle(center_x + 0.5, center_y + 0.8, 3.1, None)
                    for center_x, center_y in spots)
    content = svg.group(shade, None, fill=foliage.shadow, opacity=0.4)
    for index, center in enumerate(spots):
        place = svg.rotate(source.randrange(360)) + svg.scale(source.uniform(0.62, 0.86))
        content += svg.use(four_leaves if index == 3 else three_leaves, svg.translate(*center) + place)
    return prop_image(content, defs.markup)


def two_logs(unit: str, fill: str) -> str:
    """Two logs side by side, like an equals sign."""
    (source, defs), foliage = prop_parts(unit), foliage_ramp(fill)
    bark = Ramp(*(mix(shade, fill, 0.24) for shade in palette.WALNUT))
    bark_paint = defs.linear("bark", (0, -2.7), (0, 2.7), (
        (0, bark.mid), (0.28, bark.light), (0.6, bark.mid), (1, bark.shadow)))
    grain = "M-7-.9q4 .7 8-.1M2.6-.4q2.6-.7 5-.1M-6 .9q3-.6 5 0t6.5.1M-3-1.7h4"
    log = defs.shape("log", (
        svg.rect(-9.4, -2.7, 18.8, 5.4, "#000", 1.5, opacity=CAST_SHADOW_OPACITY,
                 transform=cast_offset(1.9))
        + svg.rect(-9.4, -2.7, 18.8, 5.4, bark_paint, 1.5, stroke=contour(fill),
                   stroke_width=0.7)
        + svg.path("M-8.8-1.9v3.8M8.8-1.9v3.8", "none", stroke=mix(palette.IVORY.mid, bark.light, 0.6),
                   stroke_width=0.8)
        + svg.path(grain, "none", stroke=bark.shadow, stroke_width=0.45, opacity=0.8)))
    moss = svg.path("M-5-2.4q1.4-1 3-.2 1.6-.7 2.6.2-.6 1.7-2.4 1.2Q-4.3-.6-5-2.4z", foliage.mid,
                    stroke=foliage.shadow, stroke_width=0.35)
    turn = source.uniform(-34, -10)
    upper, lower = (svg.translate(*polar(distance, turn + 90 + skew, (18, 17.8))) + svg.rotate(turn + skew)
                    for distance, skew in ((-4, 0), (4, 4)))
    return prop_image(svg.use(log, upper) + svg.use(log, lower) + svg.group(moss, lower), defs.markup)


def scalloped_path(random_source: random.Random, center: Point, radius: float,
                   lobe_count: int) -> tuple[str, str]:
    """A closed outline of round lobes, and a short arc inside each lobe that faces the light.
    `radius` is that of the notches between the lobes."""
    turn, step = random_source.uniform(0, 360), 360 / lobe_count
    notches = [turn + step * (index + random_source.uniform(-0.24, 0.24))
               for index in range(lobe_count)]
    outline, lit_arcs = "", ""
    for degrees, after in zip(notches, [*notches[1:], notches[0] + 360]):
        middle, half_angle = (degrees + after) / 2, math.radians((after - degrees) / 2)
        lobe_radius = 1.15 * radius * math.sin(half_angle)
        hub_distance = radius * (math.cos(half_angle) - 0.57 * math.sin(half_angle))
        start, end = polar(radius, degrees, center), polar(radius, after, center)
        outline += ("" if outline else f"M{svg.numbers(start, 1)}") + (
            f"A{svg.numbers((lobe_radius, lobe_radius), 1)} 0 0 1 {svg.numbers(end, 1)}")
        if light_share(middle) > -0.3:
            hub, reach = polar(hub_distance, middle, center), lobe_radius - 0.75
            first, last = polar(reach, middle - 52, hub), polar(reach, middle + 40, hub)
            lit_arcs += (f"M{svg.numbers(first, 1)}A{svg.numbers((reach, reach), 1)} 0 0 1 "
                         + svg.numbers(last, 1))
    return outline + "Z", lit_arcs


def round_bush(unit: str, fill: str) -> str:
    """A bush in three storeys of round clumps. Each storey is smaller and lighter than the one
    below it and lies closer to the light."""
    (source, defs), foliage = prop_parts(unit), foliage_ramp(fill)
    storeys = ((8.3, 10, 1.9, contour(fill), 0.7), (5.4, 7, 1, foliage.shadow, 0.35),
               (2.7, 4, 1, foliage.shadow, 0.35))
    content = ""
    for storey, (radius, lobe_count, height, line_paint, line_width) in enumerate(storeys):
        center = (18 - storey * source.uniform(0.4, 1.2), 18 - storey * source.uniform(0.4, 1.2))
        outline, lit_arcs = scalloped_path(source, center, radius, lobe_count)
        body = mix(mix(foliage.shadow, foliage.mid, 0.55), foliage.light, 0.18 * storey)
        content += (
            svg.path(outline, "#000", opacity=CAST_SHADOW_OPACITY, transform=cast_offset(height))
            + svg.path(outline, body, stroke=line_paint, stroke_width=line_width)
            + svg.path(lit_arcs, "none", stroke=mix(body, foliage.light, 0.5), stroke_width=1.1))
    return prop_image(content, defs.markup)


def trodden_leaves(unit: str, fill: str) -> str:
    """A few dry leaves pressed flat into the path."""
    defs, edge = UnitDefs("polymath", unit), mix(fill, INK, 0.6)
    veins = defs.shape("veins", svg.path(
        "M-5 0H2.6M-1.6 0l1.4-1.3M-1.6 0l1.4 1.3M.4 0l1.1-1M.4 0l1.1 1", "none",
        stroke=mix(fill, palette.IVORY.mid, 0.3), stroke_width=0.35))
    leaves = ((palette.COPPER, (11.4, 13.6), 62, 1.05), (palette.BRASS, (21.8, 11.8), 12, 0.9),
              (palette.WALNUT, (24.6, 21.6), 118, 1.1), (palette.COPPER, (14.8, 24), 170, 0.95))
    content = ""
    for ramp, center, degrees, size in leaves:
        leaf = svg.path("M-3.6 0C-2.6-2.4 1-3.2 3.8 0 1 3.2-2.6 2.4-3.6 0z",
                        mix(ramp.shadow, fill, 0.42), stroke=edge, stroke_width=0.5)
        place = svg.translate(*center) + svg.rotate(degrees) + svg.scale(size)
        content += svg.group(leaf + svg.use(veins), place)
    return prop_image(content, defs.markup)


# Surface: its texture, and the props that appear on its free tiles.
VERDANT_MARCHES = {
    "path": (plowed_loam, {"pebbles": flat_pebbles, "leaves": trodden_leaves}),
    "terrain1": (mown_lawn, {"tally": tally_sticks, "clover": clover_patch, "pebbles": counted_pebbles,
                             "bush": round_bush}),
    "terrain2": (tall_meadow, {"pebbles": counted_pebbles, "bush": round_bush, "tally": tally_sticks,
                               "clover": clover_patch}),
    "terrain3": (leaf_heath, {"logs": two_logs, "bush": round_bush, "pebbles": counted_pebbles,
                              "clover": clover_patch}),
    "terrain4": (fern_floor, {"logs": two_logs, "pebbles": counted_pebbles, "bush": round_bush,
                              "tally": tally_sticks}),
}


def region_ground(region_id: int, painters: dict[str, tuple[Painter, dict[str, Painter]]],
                  tone_paints: tuple[str, str]) -> dict[str, Any]:
    region, unit = palette.REGIONS[region_id], f"ground{region_id}"
    surfaces = {}
    for surface, (paint_texture, props) in painters.items():
        fill = region.fill(surface)
        surfaces[surface] = {
            "fill": fill, "detail": paint_texture(f"{unit}-{surface}", fill),
            "decorations": [paint_prop(f"{unit}-{surface}-{name}", fill)
                            for name, paint_prop in props.items()]}
    return {"id": region_id, "ground": {
        "surfaces": surfaces, "tone": region_tone(f"{unit}-tone", *tone_paints), "cliff": region.cliff,
        "rim": region.rim, "track": region.track, "void": region.void}}


def build() -> dict[str, Any] | None:
    return {"regions": [region_ground(0, VERDANT_MARCHES, ("#f1f7c4", "#06202c"))]}
