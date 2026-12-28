"""The props of the Sunspice Coast, lit from the north-west. Their outlines are thin and in a dark shade of
their own color."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from .. import svg
from ..color import mix
from ..outline import polar, seeded_random
from ..shading import UnitDefs
from ..svg import Point
from .ground_textures import WORLD, brush_stroke, leaf_blade, rounded_loop

# Shadow of the props on the warm ground.
EARTH_SHADOW = "#3a2113"

BARK_LINE = "#56301c"


def light_share(degrees: float) -> float:
    """How far a part that points toward `degrees` lies in the light, 0 to 1."""
    return 0.5 + 0.5 * math.cos(math.radians(degrees + 125))


def palm_frond(defs: UnitDefs, line: str) -> str:
    """The id of a frond along +X, 13 units long: a rib that curves to one side, and narrow leaflets that
    point toward the tip. Its color comes from svg.use, `line` is the dark edge."""
    rib = [polar(1.18 * index, 1.6 * index) for index in range(12)]
    leaflets = f"M{svg.numbers(rib[0])}Q{svg.numbers((*polar(6.5, 6), *rib[11]))}"
    for index in range(1, 12):
        reach = 3.5 * math.sin(math.pi * (0.14 + 0.66 * index / 12))
        for side in (-1, 1):
            leaflets += brush_stroke(rib[index], reach, 3.2 * index + side * 32, side * 14)
    outline = defs.shape("leaflets", svg.path(leaflets, "none", digits=1))
    return defs.shape("frond", svg.use(outline, stroke=line, stroke_width=1.15)
                      + svg.use(outline, stroke_width=0.55))


def date_palm(defs: UnitDefs, seed: int, size: float) -> str:
    """The crown from above: a star of long feathered fronds with gaps between them, a few short ones around
    the heart, and bunches of dates."""
    source = seeded_random(WORLD, "palm", seed)
    frond = palm_frond(defs, "#46552a")
    dark, mid, light = "#6f8336", "#a0ad56", "#d6d284"
    crown = shadow = ""
    for count, length, start, low, high in ((9, 1, 14 * seed, dark, mid), (5, 0.58, 30, mid, light)):
        for index in range(count):
            degrees = round(start + 360 * index / count + source.uniform(-10, 10))
            place = svg.rotate(degrees) + svg.scale(round(length * source.uniform(0.78, 1), 2))
            crown += svg.use(frond, place, stroke=mix(low, high, light_share(degrees)))
            if length == 1:
                shadow += f"M0 0L{svg.numbers(polar(11.4, degrees + 10), 1)}"
        if length == 1:
            dates = "".join(f"M{svg.numbers(polar(reach, degrees + turn), 1)}h0" for degrees in (20, 140, 265)
                            for turn, reach in ((-14, 3.8), (12, 4), (0, 5.2), (-3, 3)))
            crown += (svg.circle(0, 0, 4, "#26300f", opacity=0.3)
                      + svg.path(dates, None, stroke="#4f2c14", stroke_width=1.8)
                      + svg.path(dates, None, stroke="#b9713a", stroke_width=1))
    heart = "".join(brush_stroke((0, 0), 1.8, degrees) for degrees in range(15, 375, 72))
    crown += (svg.path(heart, None, stroke="#5a6630", stroke_width=1.5)
              + svg.path(heart, None, stroke="#e2dd9c", stroke_width=0.8))
    return (svg.path(shadow, None, stroke=EARTH_SHADOW, stroke_width=2.6, opacity=0.26,
                     transform=svg.translate(19, 19.4) + svg.scale(size))
            + svg.group(crown, svg.translate(17.7, 17.6) + svg.scale(size)))


def scallop_shell(defs: UnitDefs) -> str:
    """The id of a scallop, hinge at the origin and fan toward -Y, 8 units long."""
    ribs = 9
    edge: list[Point] = []
    for index in range(ribs):
        middle = -90 + 124 * ((index + 0.5) / ribs - 0.5)
        half = 62 / ribs
        reach = 8.1 - 0.9 * abs(index - 4) / 4
        edge += [polar(reach - 0.6, middle - half), polar(reach, middle - half * 0.45),
                 polar(reach, middle + half * 0.45)]
    edge.append(polar(7, -90 + 62))
    outline = svg.polygon_path([(-0.9, 0.5), *edge, (0.9, 0.5)])
    ears = svg.polygon_path([(-2.3, 0.6), (-2.7, -1.7), (2.7, -1.7), (2.3, 0.6)])
    furrows = "".join(f"M0 0L{svg.numbers(polar(7.3, -90 + 124 * (index / ribs - 0.5)), 1)}"
                      for index in range(1, ribs))
    crests = "".join(f"M{svg.numbers(polar(3, middle), 1)}L{svg.numbers(polar(7, middle), 1)}"
                     for middle in (-90 + 124 * ((index + 0.5) / ribs - 0.5) for index in range(5)))
    paint = defs.radial("shell", (0, 1), 9.5, ((0.15, "#c98f72"), (0.5, "#e2b593"), (0.72, "#d3a083"),
                                               (0.8, "#edcdab"), (1, "#f3dcbd")))
    line = "#96664c"
    return defs.shape("fan", svg.path(ears, "#d9ad8c", stroke=line, stroke_width=0.55)
                      + svg.path(outline, paint, stroke=line, stroke_width=0.55)
                      + svg.path(furrows, None, stroke=line, stroke_width=0.35, opacity=0.7)
                      + svg.path(crests, None, stroke="#fbeed6", stroke_width=0.45, opacity=0.8))


def spiral_shell(place: str) -> str:
    """A pointed shell on its side, 11 units long along +X: a wide last turn with its mouth, and slanting
    grooves that get closer toward the tip."""
    line = "#8d6a4c"
    body = "M-3.4-1.8Q-2.4-3.5.2-2.9L7.8-.3Q8.4 0 7.8.3L.6 2.6Q-2 3.4-3.6 1.4-4.2-.4-3.4-1.8Z"
    grooves = "M.3-2.9Q2.4-.4.6 2.6M3-2Q4.4-.2 3.2 1.8M5.1-1.2Q6 0 5.3 1.1M6.7-.6Q7.1 0 6.8.6"
    return svg.group(svg.path(body, "#e9cfa6", stroke=line, stroke_width=0.55)
                     + svg.path("M-2.6-2Q-1.6-2.8.2-2.2L6.6-.3Q3-.4.4-1-1.6-1.4-2.6-2Z", "#fbf1da")
                     + svg.path(grooves, "none", stroke="#a9764f", stroke_width=0.6)
                     + svg.path("M-3.3-.6Q-2-1.4-.9.4-.6 2.2-2.2 2.2-3.8 1.4-3.3-.6Z", "#a8644a", stroke=line,
                                stroke_width=0.35), place)


def washed_up_shells(defs: UnitDefs) -> str:
    scallop = scallop_shell(defs)
    places = ("translate(13.6 20.2) rotate(-24)", "translate(22.6 21.6) rotate(48) scale(.62)")
    return shell_shadows(places) + "".join(svg.use(scallop, place) for place in places)


def shell_line(defs: UnitDefs) -> str:
    """What one wave left behind: a pointed shell, a small scallop and two pebbles."""
    scallop = scallop_shell(defs)
    place = "translate(23.2 13.4) rotate(112) scale(.7)"
    pebbles = ((19.6, 21.4, 1.5, "#b99a78"), (22.4, 23.2, 0.9, "#d2b48c"))
    stones = "".join(svg.ellipse(left, top, size * 1.2, size, color, stroke="#80623f", stroke_width=0.4)
                     + svg.ellipse(left - size * 0.3, top - size * 0.3, size * 0.5, size * 0.35, "#f1ddb8",
                                   opacity=0.7)
                     for left, top, size, color in pebbles)
    shadow = "".join(svg.ellipse(left + 0.6, top + 0.8, size * 1.2, size, None)
                     for left, top, size, _color in pebbles)
    shadow += svg.ellipse(0, 0, 6, 2.7, None, transform="translate(13.6 20) rotate(-34)")
    return (shell_shadows((place,)) + svg.group(shadow, None, fill="#7a5a34", opacity=0.35)
            + spiral_shell("translate(11.2 20) rotate(-34) scale(1.12)") + stones + svg.use(scallop, place))


def shell_shadows(places: Sequence[str]) -> str:
    fan = svg.path("M0 .8L-7-3.8-4.4-7 0-8.2 4.4-7 7-3.8Z", None)
    return svg.group("".join(svg.group(fan, place) for place in places), "translate(.8 1.1)", fill="#7a5a34",
                     opacity=0.35)


def olive_tree(defs: UnitDefs) -> str:
    """An old olive tree from above: cushions of narrow leaves on crooked boughs, gray-green in the shade and
    silver in the light. The pale wood and a few olives show in the gaps."""
    source = seeded_random(WORLD, "olive", 3)
    sprays = []
    for variant in range(2):
        turns = (45 * index + source.uniform(-12, 12) for index in range(8))
        leaves = "".join(leaf_blade(polar(0.7, turn), source.uniform(3.6, 5), turn, 1.9,
                                    source.uniform(-14, 14)) for turn in turns)
        sprays.append(defs.shape(f"spray{variant}", svg.path(leaves, None, digits=1)))
    cushions = []
    for name, tones in (("shade", ("#56643a", "#6f7f4d", "#8f9d6c")),
                        ("lit", ("#63734a", "#8c9b6c", "#c8d0ab"))):
        cushions.append(defs.shape(name, "".join(
            svg.use(sprays[layer % 2], svg.translate(-0.5 * layer, -0.6 * layer) + svg.rotate(24 * layer)
                    + svg.scale(1.08 - 0.29 * layer), fill=tone, stroke="#3c4822" if layer == 0 else "#566539")
            for layer, tone in enumerate(tones))))
    places = ((5.6, 6.2, 0.96, 0), (-2.2, 8.2, 0.86, 0), (8.4, -0.8, 0.88, 0), (-8, 3.6, 0.9, 1),
              (1.2, 1.6, 1.06, 0), (3.6, -7, 0.94, 1), (-4.4, -3.6, 1.12, 1))
    crown = "".join(svg.use(cushions[lit], svg.translate(left, top) + svg.rotate(round(source.uniform(-40, 40)))
                            + svg.scale(size)) for left, top, size, lit in places)
    shadow = "".join(svg.circle(left, top, 4.4 * size, None) for left, top, size, _lit in places)
    wood = "M.4 1.4-3.6 4.4-7 4M.4 1.4 3.6-2.6 4-6M3.6-2.6 8-1M.4 1.4 4.6 5.4M-3.6 4.4-2.4 7.6M.4 1.4-3.4-2.6"
    olives = "M4.2-2.4h0M-1.8 4.6h0M6.4 2.6h0M-.4-6.6h0"
    tree = (svg.path(wood, "none", stroke="#46331f", stroke_width=2) + svg.path(wood, "none", stroke="#a08763")
            + svg.group(crown, None, stroke_width=0.5)
            + svg.path(olives, None, stroke="#3a2f35", stroke_width=1.7))
    return (svg.group(shadow, "translate(18.8 19) scale(.94)", fill="#2f3a18", opacity=0.34)
            + svg.group(tree, "translate(17.6 17.5) scale(.94)"))


def olive_sprig(defs: UnitDefs) -> str:
    """A twig that the wind broke off. Its few long leaves stand apart, with one half silver and one half
    green, and two ripe olives hang between them."""
    blade, half = "M0 0Q2.6-2.3 7 0 2.6 2.3 0 0Z", "M0 0Q2.6-2.3 7 0Z"
    leaf = defs.shape("leaf", svg.path(blade, "#92a272", stroke="#4f5f34", stroke_width=0.5)
                      + svg.path(half, "#c9d2ae")
                      + svg.path("M.4 0H6.2", None, stroke="#6d7d4e", stroke_width=0.35))
    shape = defs.shape("shape", svg.path(blade, None))
    stem = "M-9.4 3.4Q-3 .6 6.4-1.6"
    leaves = ((-6.4, 2.2, -96, 0.86), (-5.6, 1.9, 58, 0.92), (-1.9, 0.6, -72, 1.02), (-0.7, 0.2, 74, 0.94),
              (2.9, -0.8, -58, 0.96), (3.7, -1, 42, 0.84), (6.2, -1.6, -14, 0.98))
    twig = shadow = ""
    for left, top, degrees, size in leaves:
        place = svg.translate(left, top) + svg.rotate(degrees)
        shadow += svg.use(shape, place + svg.scale(size))
        # The silver half is the one that faces the light.
        twig += svg.use(leaf, place + svg.scale(size, size if -120 < degrees < 45 else -size))
    olives = "".join(svg.circle(left, top, 1.55, "#54444f", stroke="#33272f", stroke_width=0.4)
                     + svg.circle(left - 0.5, top - 0.5, 0.45, "#a996a4")
                     for left, top in ((-3.4, 3.4), (1.7, -3)))
    place = "translate(17.8 17.6) rotate(24)"
    return (svg.group(svg.group(shadow + svg.path(stem, "none", stroke_width=1.2), place), "translate(.7 1)",
                      fill="#39451f", stroke="#39451f", stroke_width=0.5, opacity=0.36)
            + svg.group(svg.path(stem, "none", stroke="#57432a", stroke_width=1.1) + twig + olives, place))


ORANGE_LINE = "#7c4a20"


def whole_orange(defs: UnitDefs, place: str) -> str:
    skin = defs.radial("skin", (0, 0), 6.4, ((0, "#dcb078"), (0.5, "#c48c50"), (1, "#8f5d31")), (-1.4, -1.6))
    return svg.group(svg.circle(0, 0, 4.7, skin, stroke=ORANGE_LINE, stroke_width=0.55), place)


def grass_swathe(source: random.Random, blade_count: int, opacity: float = 0.72) -> str:
    """Tapered blades that lie along +X, the dark ones below the light ones."""
    tones = {"#6b7733": "", "#7f8940": "", "#a9ad62": ""}
    for index in range(blade_count):
        root = (max(-9.0, min(4.0, source.gauss(-3, 3.4))), max(-8.0, min(8.0, source.gauss(0, 4))))
        color = list(tones)[index % 3]
        tones[color] += leaf_blade(root, source.uniform(4, 8), root[1] * 3 + source.gauss(0, 11),
                                   source.uniform(0.75, 1.15), source.uniform(-22, 22))
    return "".join(svg.path(path_data, color, digits=1, opacity=opacity) for color, path_data in tones.items())


def windfall_oranges(defs: UnitDefs) -> str:
    """Two oranges that dropped into the meadow some time ago. The wind has combed the long grass over half
    of each."""
    source = seeded_random(WORLD, "windfall", 1)
    swathe = defs.shape("swathe", grass_swathe(source, 24, 1))
    shadow = svg.group(svg.circle(15, 15.6, 5, None) + svg.circle(22.6, 21.6, 3.8, None), "translate(1.1 1.5)",
                       fill="#39451f", opacity=0.4)
    leaf = (svg.path("M13 12.2Q9.4 10.8 9.4 7.2 13.4 7.8 13 12.2Z", "#77864a", stroke="#465226",
                     stroke_width=0.45)
            + svg.path("M12.8 11.8Q11.8 9.2 10 7.8", "none", stroke="#a5b06c", stroke_width=0.35))
    markup = (svg.use(swathe, "translate(20.6 12.4) rotate(-38) scale(.7)") + shadow
              + whole_orange(defs, "translate(14.6 15) scale(1.02)") + leaf
              + whole_orange(defs, "translate(22.4 21.2) scale(.76)")
              + svg.use(swathe, "translate(16.4 19.6) rotate(-28) scale(.92)")
              + svg.use(swathe, "translate(13.4 17.4) rotate(-20) scale(.6-.6)")
              + svg.use(swathe, "translate(24.4 22.8) rotate(-48) scale(.66-.66)"))
    return svg.group(markup, "translate(1 1) scale(.98)")


def dried_slices(defs: UnitDefs) -> str:
    """Orange slices that dried in the sun until they were brown and warped: a whole one, a torn half and a
    crumb of a third."""
    source = seeded_random(WORLD, "dried", 1)
    flesh = defs.radial("flesh", (0, 0), 4.6, ((0, "#c58d58"), (0.6, "#b1713e"), (1, "#955a2f")))
    rim = [polar(5.2 * source.uniform(0.9, 1.05), 30 * index) for index in range(12)]
    inner = [(left * 0.8, top * 0.8) for left, top in rim]
    walls = "".join(f"M0 0L{svg.numbers(polar(3.9 * source.uniform(0.85, 1), 40 * index + 9), 1)}"
                    for index in range(9))
    face = (svg.path(rounded_loop(rim), "#a86a37", stroke=ORANGE_LINE, stroke_width=0.55)
            + svg.path(rounded_loop(inner), flesh, stroke="#d9b482", stroke_width=0.6)
            + svg.path(walls, None, stroke="#d9b482", stroke_width=0.5) + svg.circle(0, 0, 0.9, "#7b4524"))
    torn = "M-5.8-6H5.8V.4L3.6 1.2 1.6.2-.6 1.4-2.8.3-5.8 1Z"
    half = svg.group(face, None, clip_path=defs.clip("torn", svg.path(torn, None)))
    crumb = "M0-2.2Q2.4-1.8 2.6.2L.2 1.4Z"
    places = "translate(14.4 20.4) rotate(12) scale(1.02)", "translate(22.6 12.8) rotate(62) scale(.9)"
    shadow = (svg.path(rounded_loop(rim), None, transform=places[0])
              + svg.path("M-4.6-1Q-3.8-5 0-5.2 4.2-5 4.8.4L-4.6.8Z", None, transform=places[1])
              + svg.path(crumb, None, transform="translate(25.4 23.6) rotate(-20)"))
    return (svg.group(shadow, "translate(.8 1.1)", fill=EARTH_SHADOW, opacity=0.4)
            + svg.group(face, places[0]) + svg.group(half, places[1])
            + svg.path("M4.6.8 3.6 1.2 1.6.2-.6 1.4-2.8.3-4.8.8", "none", stroke=ORANGE_LINE, stroke_width=0.5,
                       transform=places[1])
            + svg.path(crumb, "#b1713e", stroke=ORANGE_LINE, stroke_width=0.45,
                       transform="translate(25.4 23.6) rotate(-20)"))


def clove_orange(defs: UnitDefs) -> str:
    """An orange studded with rows of cloves, as people hang it up at Christmas, and two cloves that fell
    out."""
    heads = ""
    for row, across in enumerate((-0.78, -0.4, 0, 0.4, 0.78)):
        for step in range(5 - row % 2):
            latitude = math.radians(-54 + 27 * step + 13 * (row % 2))
            heads += f"M{svg.numbers((5.2 * across * math.cos(latitude), 5.2 * math.sin(latitude)), 1)}h0"
    cloves = svg.group(svg.path(heads, None, stroke="#4a2814", stroke_width=1.3)
                       + svg.path(heads, None, stroke="#b37b48", stroke_width=0.5), "rotate(24)")
    loose = "".join(svg.group(clove("#7d4c2a", "#4a2814", "#b98350"), place)
                    for place in ("translate(25.6 21.4) rotate(28)", "translate(21.4 26) rotate(115)"))
    return (svg.ellipse(17.8, 18.8, 6.2, 6, EARTH_SHADOW, opacity=0.34)
            + svg.path("M22.8 20.6 27.6 23.2M21.8 27.4 20.8 28.8", None, stroke=EARTH_SHADOW, stroke_width=1.6,
                       opacity=0.28)
            + whole_orange(defs, "translate(16.4 16.8) scale(1.28)") + svg.group(cloves, "translate(16.4 16.8)")
            + loose)


def star_anise(defs: UnitDefs, pale: bool) -> str:
    """Dried stars of eight open pods, each pod with one glossy seed. On the red rock they are paler."""
    low, high, bed, line = (("#9c663d", "#cc9a6b", "#e2c196", "#4d2614") if pale
                            else ("#6d3d22", "#ad6f40", "#d0a273", "#45261a"))
    pod = svg.path("M0 0Q2-2.5 4.4-1.8 6.4-1.4 8 0 6.4 1.4 4.4 1.8 2 2.5 0 0Z", None)
    inside = svg.path("M1.8 0Q3.8-1.7 7 0 3.8 1.7 1.8 0Z", bed, stroke="none")
    seed = (svg.ellipse(4, 0, 1.2, 0.75, "#4d2414", stroke="none")
            + svg.ellipse(3.7, -0.25, 0.45, 0.22, "#e2b48f", stroke="none"))
    body = defs.shape("pod", pod + inside + seed)
    star = shadow = ""
    for index, (turn, size) in enumerate(((4, 1), (-6, 0.9), (2, 1.02), (5, 0.94), (-3, 0.98), (6, 0.86),
                                          (-4, 1), (0, 0.92))):
        degrees = 45 * index + turn
        place = svg.rotate(degrees) + svg.scale(size)
        star += svg.use(body, place, fill=mix(low, high, light_share(degrees)))
        shadow += f"M0 0L{svg.numbers(polar(7.6 * size, degrees), 1)}"
    whole = defs.shape("star", star + svg.circle(0, 0, 1, mix(low, line, 0.4)))
    dark = defs.shape("dark", svg.path(shadow, None))
    places = (("translate(19.6 19.4) rotate(18)", "translate(12 11.8) scale(.56)") if pale
              else ("translate(14.8 15.4) rotate(8)", "translate(22.8 23.2) rotate(30) scale(.52)"))
    shadows = "".join(svg.use(dark, svg.translate(height, 1.3 * height) + place)
                      for place, height in zip(places, (1, 0.7)))
    return (svg.group(shadows, None, stroke=EARTH_SHADOW, stroke_width=2.6, opacity=0.4 if pale else 0.34)
            + svg.group("".join(svg.use(whole, place) for place in places), None, stroke=line,
                        stroke_width=0.5))


def cinnamon_quill(defs: UnitDefs, colors: Sequence[str]) -> str:
    """The id of a quill along X, 21 units long: bark that is rolled in from both sides, with the dark slit
    between the two rolls that opens toward the ends."""
    dark, mid, light = colors
    roll = defs.linear("bark", (0, -2.5), (0, 2.5), (
        (0, mix(dark, mid, 0.5)), (0.14, light), (0.34, mid), (0.5, dark), (0.56, mix(mid, light, 0.5)),
        (0.75, mid), (1, dark)))
    source = seeded_random(WORLD, "quill")
    fibers = "".join(f"M{svg.numbers((source.uniform(-9, 4), across), 1)}h{svg.number(source.uniform(2, 6), 1)}"
                     for across in (-1.9, -1.1, -0.8, 0.9, 1.4, 1.9))
    return defs.shape("quill", (
        svg.path("M-10.3-1.9Q-9.9-2.6-9-2.5L9.4-2.4Q10.6-2.2 10.4-1.4L9.7 0 10.6 1.3Q10.7 2.3 9.6 2.4L-9.3 2.5"
                 "Q-10.6 2.4-10.5 1.4L-9.8 0Z", roll, stroke=BARK_LINE, stroke_width=0.55)
        + svg.path("M-10-.7-7 0-10.1.8M10-.6 7.4 0 10.2.7", BARK_LINE)
        + svg.path("M-9 0H9.4", None, stroke=BARK_LINE, stroke_width=0.6)
        + svg.path(fibers, None, stroke=dark, stroke_width=0.35, opacity=0.7)))


def cinnamon_bundle(defs: UnitDefs) -> str:
    """Three quills side by side, tied with a red and white string, and a short piece that stands on its
    end, so that both rolls of the bark can be seen."""
    quill = cinnamon_quill(defs, ("#8a532e", "#c08a5a", "#deb68a"))
    place = "translate(17.2 16.4) rotate(-28)"
    places = [svg.translate(along, across) + svg.rotate(turn) + svg.scale(length, 1)
              for across, along, turn, length in ((-4.6, -2.4, 5, 0.8), (4.5, 1.6, -7, 0.92), (0, 0, 0, 1))]
    quills = "".join(svg.use(quill, row) for row in places)
    shadow = "".join(svg.rect(-10.4, -2.4, 20.8, 5, None, 1.2, transform=row) for row in places)
    band = "M-1.5-7.2Q-.4-7.9.9-7.2L1.2-2.2 1.4 2.3 1.3 7Q.2 7.7-1.1 7L-1.3 2.2-1.6-2.3Z"
    stripes = "".join(f"M-1.6 {svg.number(top + 1.1, 1)}L1.5 {svg.number(top - 0.7, 1)}"
                      for top in (-6, -3.4, -0.8, 1.8, 4.4))
    string = (svg.path(band, "#e4d5bf", stroke="#7d3b33", stroke_width=0.45)
              + svg.path(stripes, None, stroke="#a94a3e", stroke_width=0.9)
              + svg.path("M1.4.6Q4.4-.6 5 1.6M1.4.8Q3.6 3 6 4", "none", stroke="#7d3b33", stroke_width=1.1)
              + svg.path("M1.4.6Q4.4-.6 5 1.6M1.4.8Q3.6 3 6 4", "none", stroke="#e4d5bf", stroke_width=0.6))
    curled = "M0-1.4Q-3.4-2.6-3.4 0-3.4 2.2-1.6 2 0 1.8 0 0 0 1.8 1.6 2 3.4 2.2 3.4 0 3.4-2.6 0-1.4Z"
    rolls = ("M0 .2Q-.4-1-1.6-.9-2.6-.6-2.2.5-1.6 1.1-1.2.3"
             "M0 .2Q.4-1 1.6-.9 2.6-.6 2.2.5 1.6 1.1 1.2.3")
    piece = (svg.ellipse(0.9, 1.3, 3.8, 2.5, EARTH_SHADOW, opacity=0.4)
             + svg.path(curled, "#e2b483", stroke=BARK_LINE, stroke_width=0.5)
             + svg.path(rolls, "none", stroke="#7a4425", stroke_width=0.6))
    bundle = (svg.group(svg.group(shadow, place), "translate(1.2 1.7)", fill=EARTH_SHADOW, opacity=0.42)
              + svg.group(quills + string, place) + svg.group(piece, "translate(25 25.4) rotate(16)"))
    return svg.group(bundle, "translate(2.6 2.6) scale(.86)")


def lost_quill(defs: UnitDefs) -> str:
    """A cinnamon stick that a cart broke in two, half trodden into the road, with splinters around it."""
    quill = cinnamon_quill(defs, ("#7a5133", "#a87a4f", "#d0a678"))
    places = ("translate(15.4 17.4) rotate(-34) scale(.72)", "translate(25.2 13.6) rotate(12) scale(.26 .72)")
    shadow = "".join(svg.rect(-10, -2.4, 20, 4.8, None, 1, transform=place) for place in places)
    splinters = "M11.6 24.6 13 25.2M20.6 20.4 22 21M23.6 18.6 24.4 17.8M8.4 24.8 9.2 26.2M18.2 11.4 19.4 11"
    return (svg.group(shadow, "translate(.6 .8)", fill="#140b06", opacity=0.5)
            + "".join(svg.use(quill, place) for place in places)
            + svg.path("M7 24.4Q9.4 20.4 12.6 21.2 14.4 23.4 11 25.6 8.4 26.6 7 24.4Z", "#3f3026", opacity=0.8)
            + svg.path(splinters, None, stroke="#b08456", stroke_width=0.7, opacity=0.8))


def spilled_spice(defs: UnitDefs) -> str:
    """Turmeric and paprika that ran out of a sack and were trodden into the road."""
    source = seeded_random(WORLD, "spill", 2)
    markup = ""
    heaps = (("gold", "#b9832c", (15.6, 16.4), 9), ("red", "#9c4f2c", (22, 20.8), 6.4))
    for name, color, center, reach in heaps:
        paint = defs.radial(name, (0, 0), 10, ((0, color, 0.4), (0.4, color, 0.26), (0.75, color, 0.08),
                                               (1, color, 0)))
        markup += svg.circle(0, 0, 10, paint, transform=svg.translate(*center) + svg.rotate(-32)
                             + svg.scale(reach / 9, reach / 15))
        grains = ["", ""]
        for index in range(60):
            along, across = reach * source.gauss(0, 0.42), reach * source.gauss(0, 0.24)
            grains[index % 2] += f"M{svg.numbers((along, across), 1)}h0"
        place = svg.translate(*center) + svg.rotate(-32)
        markup += (svg.path(grains[0], None, stroke=color, stroke_width=0.8, transform=place)
                   + svg.path(grains[1], None, stroke=mix(color, "#f3d79a", 0.4), stroke_width=0.5,
                              transform=place))
    return markup


def dry_palm_leaf(defs: UnitDefs) -> str:
    """A fallen frond that wheels and feet have pressed flat."""
    frond = palm_frond(defs, "#2b2018")
    place = "translate(9.8 24) rotate(-46) scale(1.45 1.15)"
    return (svg.use(f"{defs.prefix}leaflets", "translate(.5 .8)" + place, stroke="#140b06", stroke_width=1.2,
                    opacity=0.4)
            + svg.group(svg.use(frond, place, stroke="#b3965f"), None, opacity=0.9))


def clove(color: str, line: str, bud: str) -> str:
    """A clove along X, 5.3 units long: a thin stem and a head of four lobes around a round bud."""
    return (svg.path("M-3.2-.3-.2-.55 1.1-1.5 1.2-.5 2.1 0 1.2.5 1.1 1.5-.2.55-3.2.3Z", color, stroke=line,
                     stroke_width=0.4)
            + svg.circle(0.9, 0, 0.6, bud))
