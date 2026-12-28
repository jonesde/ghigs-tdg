"""How many kilobytes of a theme file each section may take.

The shares of all sections and of the parts that belong to the file add up to less than the file
limit. So several artists can draw at the same time, and the file fits as long as each unit keeps to
its own share.
"""

from __future__ import annotations

import json
from typing import Any, NamedTuple

KILOBYTE = 1024
THEME_FILE_KILOBYTES = 900
# Level catalog, map nodes, names, clip durations and the indentation of a complete file.
FILE_OWNED_KILOBYTES = 23

# Limits of single pictures. A unit with all its pictures at their limits is over its share.
FRAME_KILOBYTES = 2.5
UNIT_DEFS_KILOBYTES = 5.5
DETAIL_KILOBYTES = 16
TONE_KILOBYTES = 4
DECORATION_KILOBYTES = 3


class Share(NamedTuple):
    """`unit_count` units, regions or pictures with `kilobytes` for each of them."""

    unit_count: int
    kilobytes: float

    @property
    def total(self) -> float:
        return self.unit_count * self.kilobytes


SHARES = {
    "towers": Share(8, 11.5),
    "enemies": Share(12, 22),
    "ground": Share(3, 102),
    "sites": Share(10, 5.75),
    "spawns": Share(3, 4.5),
    "bases": Share(3, 14),
    "effects": Share(1, 14),
    "region_maps": Share(3, 20),
    "menu": Share(1, 18),
}


def stored_kilobytes(value: Any) -> float:
    """The size of a value in the theme file, with a backslash before every double quote."""
    return len(json.dumps(value, ensure_ascii=False).encode()) / KILOBYTE


def share_problems(label: str, section: str, value: Any) -> list[str]:
    return size_problems(label, value, SHARES[section].kilobytes)


def size_problems(label: str, value: Any, limit: float) -> list[str]:
    size = stored_kilobytes(value)
    return [f"{label}: {size:.1f} KB, the limit is {limit:g} KB"] if size > limit else []


def unit_sizes(art: dict[str, Any]) -> dict[str, dict[str, float]]:
    """The kilobytes of every unit by share, in a whole theme or in the fragment of a section."""
    regions, sites = art.get("regions", []), art.get("sites", {})
    drop = {"supply drop": sites["supplyDrop"]} if "supplyDrop" in sites else {}
    parts = {
        "towers": art.get("towers", {}), "enemies": art.get("enemies", {}),
        "sites": {**sites.get("buildings", {}), **sites.get("caches", {}), **drop},
        "spawns": art.get("spawns", {}),
        "effects": {"effects": art["effects"]} if "effects" in art else {},
        "menu": {"menu": art["menuBackground"]} if "menuBackground" in art else {},
    }
    for section, field in (("ground", "ground"), ("bases", "base"), ("region_maps", "mapImage")):
        parts[section] = {region.get("name", f"region {region['id']}"): region[field]
                          for region in regions if field in region}
    return {section: {name: stored_kilobytes(value) for name, value in units.items()}
            for section, units in parts.items()}


def size_lines(fragment: dict[str, Any]) -> list[str]:
    """One line per drawn unit, for an artist who has to stay inside a share."""
    return [f"  {name} {size:.1f} of {SHARES[section].kilobytes:g} KB"
            for section, sizes in unit_sizes(fragment).items() for name, size in sizes.items()]


def size_table(theme: dict[str, Any], file_bytes: int) -> str:
    """What every section of a theme file takes now, and its share."""
    lines, drawn = [f"  {'section':12}{'KB':>7}{'share':>8}   largest, of its limit"], 0.0
    sizes_by_section = unit_sizes(theme)
    for section, share in SHARES.items():
        sizes = sizes_by_section[section]
        drawn += sum(sizes.values())
        line = f"  {section:12}{sum(sizes.values()):7.1f}{share.total:8.1f}"
        if sizes:
            largest = max(sizes, key=lambda name: sizes[name])
            line += f"   {largest} {sizes[largest]:.1f} of {share.kilobytes:g}"
        lines.append(line)
    file_size = file_bytes / KILOBYTE
    total_share = sum(share.total for share in SHARES.values()) + FILE_OWNED_KILOBYTES
    lines.append(f"  {'file owned':12}{file_size - drawn:7.1f}{FILE_OWNED_KILOBYTES:8.1f}")
    lines.append(f"  {'whole file':12}{file_size:7.1f}{total_share:8.1f}   the limit is "
                 f"{THEME_FILE_KILOBYTES} KB")
    return "\n".join(lines)
