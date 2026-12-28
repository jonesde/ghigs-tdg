"""Color arithmetic shared by the palettes, the shading helpers and the checks."""

from __future__ import annotations

from typing import NamedTuple


class Ramp(NamedTuple):
    """One material at three heights: the low rim, the body and the raised top."""

    shadow: str
    mid: str
    light: str


def hex_channels(color: str) -> tuple[int, int, int]:
    digits = color.lstrip("#")
    if len(digits) == 3:
        digits = "".join(digit * 2 for digit in digits)
    if len(digits) != 6:
        raise ValueError(f"{color!r} is not a #rgb or #rrggbb color")
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def mix(color: str, other: str, amount: float) -> str:
    """`amount` 0 keeps `color`, 1 gives `other`."""
    channels = zip(hex_channels(color), hex_channels(other))
    mixed = (round(own + (target - own) * amount) for own, target in channels)
    return "#" + "".join(f"{channel:02x}" for channel in mixed)


def lighten(color: str, amount: float) -> str:
    return mix(color, "#ffffff", amount)


def darken(color: str, amount: float) -> str:
    return mix(color, "#000000", amount)


def ramp_from(color: str) -> Ramp:
    return Ramp(darken(color, 0.35), color, lighten(color, 0.35))


def relative_luminance(color: str) -> float:
    """WCAG relative luminance, the scale the theme tests use."""
    linear = []
    for channel in hex_channels(color):
        encoded = channel / 255
        linear.append(encoded / 12.92 if encoded <= 0.04045 else ((encoded + 0.055) / 1.055) ** 2.4)
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(color: str, other: str) -> float:
    lower, higher = sorted((relative_luminance(color), relative_luminance(other)))
    return (higher + 0.05) / (lower + 0.05)
