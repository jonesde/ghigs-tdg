"""One wrapper per kind of image: its box, and the scale that lets art be drawn in world units.

The renderer strips the outer <svg> tag, so everything that has to survive sits inside it.
Every wrapper sets round joins and caps, which is what lets ink_bounds measure a stroke as half
its width on each side.

Ground, region maps and menus are the largest pictures and are never enlarged much, so their wrappers
round all paths to one decimal.
"""

from __future__ import annotations

from .svg import element, number, rounded_markup
from .worlds import enemy_draw_sizes

MOUNT_BOX = "0 0 36 36"
TURRET_BOX = "-16 -16 32 32"
UNIT_BOX = "-1 -1 2 2"
BASE_BOX = "0 0 108 108"
DETAIL_BOX = "0 0 180 180"
TONE_BOX = "0 0 252 252"
MAP_BOX = "0 0 1100 700"
MENU_BOX = "0 0 1600 900"

DETAIL_SIZE = 180
TONE_SIZE = 252

# Chips and the death clip are drawn as if their box were 32 units wide.
EFFECT_DRAW_SIZE = 32

COARSE_DIGITS = 1

# ink_bounds measures strokes as half their width on each side, which only round joins and caps keep to.
PEN = "stroke-linejoin='round' stroke-linecap='round'"


def boxed_image(view_box: str, content: str, defs: str = "", scale: float | None = None) -> str:
    transform = None if scale is None else f"scale({number(scale, 5)})"
    pen = {"transform": transform, "stroke_linejoin": "round", "stroke_linecap": "round"}
    shared = element("defs", {}, defs) if defs else ""
    return f'<svg viewBox="{view_box}">{shared}{element("g", pen, content)}</svg>'


def turret_image(content: str) -> str:
    """The rotating part of a tower, facing +X. One unit is 1.01 world units."""
    return boxed_image(TURRET_BOX, content)


def shot_image(content: str) -> str:
    return boxed_image(TURRET_BOX, content)


def mount_image(content: str) -> str:
    return boxed_image(MOUNT_BOX, content)


def enemy_image(enemy_id: str, content: str) -> str:
    """Draw the enemy in world units around the origin, facing +X: a 24-unit enemy reaches from
    -12 to 12. Line widths then look the same on every enemy."""
    return boxed_image(UNIT_BOX, content, scale=2 / enemy_draw_sizes()[enemy_id])


def effect_image(content: str) -> str:
    """Chips and death frames, drawn from -16 to 16."""
    return boxed_image(UNIT_BOX, content, scale=2 / EFFECT_DRAW_SIZE)


def tile_image(content: str, defs: str = "") -> str:
    """Sites and spawns. They have no shared defs field, so their gradients travel inside the image."""
    return boxed_image(MOUNT_BOX, content, defs)


def _coarse_image(view_box: str, content: str, defs: str) -> str:
    return boxed_image(view_box, rounded_markup(content, COARSE_DIGITS), rounded_markup(defs, COARSE_DIGITS))


def prop_image(content: str, defs: str = "") -> str:
    """A ground decoration."""
    return _coarse_image(MOUNT_BOX, content, defs)


def detail_image(content: str, defs: str = "") -> str:
    return _coarse_image(DETAIL_BOX, content, defs)


def tone_image(content: str, defs: str = "") -> str:
    return _coarse_image(TONE_BOX, content, defs)


def base_image(content: str, defs: str = "") -> str:
    return boxed_image(BASE_BOX, content, defs)


def map_image(content: str, defs: str = "") -> str:
    return _coarse_image(MAP_BOX, content, defs)


def menu_image(content: str, defs: str = "") -> str:
    """`slice` lets the picture cover the screen and the wide, low preview card."""
    opening = f'viewBox="{MENU_BOX}"'
    covering = f'{opening} preserveAspectRatio="xMidYMid slice"'
    return _coarse_image(MENU_BOX, content, defs).replace(opening, covering, 1)
