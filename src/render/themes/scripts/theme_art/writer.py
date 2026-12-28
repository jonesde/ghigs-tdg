"""Merges the fragments that the section modules build into a theme file.

A fragment is a part of the theme JSON. It may name only some units or regions, and everything it
does not name keeps its bytes: values are replaced in the raw text, never re-serialized as a
whole. id, label, maps, mapLayout, names, icons, shapes and clip durations belong to the file.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import theme_field_patch
from theme_field_patch import array_elements, array_text, object_members, object_text, render_value

from .budgets import KILOBYTE, THEME_FILE_KILOBYTES, size_table
from .validation import KEPT_UNIT_FIELDS, fragment_problems
from .worlds import World, section_module

THEME_FIELDS = ("id", "label", "maps", "menuBackground", "towers", "enemies", "regions", "sites",
                "spawns", "effects")
REGION_FIELDS = ("id", "name", "ground", "base", "mapImage", "mapLayout")
SITE_FIELDS = ("buildings", "caches", "supplyDrop")

# Field order of a unit.
UNIT_FIELDS = {
    "towers": ("name", "color", "icon", "defs", "mount", "animation", "shot"),
    "enemies": ("name", "color", "shape", "defs", "walking", "attack"),
}


class ArtRejected(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems


def build_fragments(world: World, sections: tuple[str, ...],
                    unit_names: frozenset[str] = frozenset()) -> dict[str, dict[str, Any]]:
    """The fragments of the sections that have art. `unit_names` narrows towers and enemies."""
    fragments = {}
    for section in sections:
        fragment = section_module(world, section).build()
        if fragment is None:
            continue
        if unit_names and section in UNIT_FIELDS:
            units = {name: record for name, record in fragment[section].items() if name in unit_names}
            if not units:
                continue
            fragment = {section: units}
        fragments[section] = fragment
    return fragments


def build_surroundings(world: World, sections: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """The sections that a preview shows beside its own subject. Another artist may be in the middle of a
    change in one of them, so a section that cannot be built is left out with a note."""
    fragments = {}
    for section in sections:
        try:
            fragments.update(build_fragments(world, (section,)))
        except Exception as reason:
            print(f"{world.folder} {section} left out, {type(reason).__name__}: {reason}", file=sys.stderr)
    return fragments


def merged_theme_text(raw_text: str, fragments: dict[str, dict[str, Any]]) -> str:
    members = object_members(raw_text)
    for fragment in fragments.values():
        for field, value in fragment.items():
            members[field] = _merged_member(field, members.get(field), value)
    text = object_text(_ordered(members, THEME_FIELDS), 0) + "\n"
    _assert_file_owned_values_kept(raw_text, text)
    return text


def write_fragments(world: World, fragments: dict[str, dict[str, Any]], data_folder: Path) -> list[str]:
    """Returns a line per file and the size table. Raises ArtRejected and writes nothing when a rule is
    broken."""
    problems = [problem for section, fragment in fragments.items()
                for problem in fragment_problems(world, section, fragment)]
    if problems:
        raise ArtRejected(problems)
    theme_path = data_folder / world.theme_file
    raw_text = theme_field_patch.load_theme_text(str(theme_path), world.theme_id, world.label)
    text = merged_theme_text(raw_text, fragments)
    file_bytes = len(text.encode())
    sizes = size_table(json.loads(text), file_bytes)
    if file_bytes > THEME_FILE_KILOBYTES * KILOBYTE:
        raise ArtRejected([f"{world.theme_file} is too large\n{sizes}"])
    report = [_write_if_changed(theme_path, text), sizes]
    if "menu" in fragments:
        # The main menu paints its world cards from this file without loading the theme, so both
        # copies have to change together.
        sidecar = {"menuBackground": fragments["menu"]["menuBackground"]}
        report.append(_write_if_changed(data_folder / world.menu_file, render_value(sidecar) + "\n"))
    return report


def _write_if_changed(path: Path, text: str) -> str:
    before = path.read_text(encoding="utf-8") if path.exists() else ""
    if before == text:
        return f"{path.name}: unchanged, {len(text.encode()) // 1024} KB"
    path.write_text(text, encoding="utf-8")
    return f"{path.name}: {len(before.encode()) // 1024} KB to {len(text.encode()) // 1024} KB"


def _ordered(members: dict[str, str], field_order: tuple[str, ...]) -> dict[str, str]:
    known = {field: members[field] for field in field_order if field in members}
    return {**known, **members}


def _rendered(field: str, value: Any, indent: int) -> str:
    """`indent` is that of the line `field` stands on."""
    return render_value(value, indent, indent + len(json.dumps(field)) + 2)


def _merged_member(field: str, raw_value: str | None, value: Any) -> str:
    mergers: dict[str, Callable[[str, Any], str]] = {
        "towers": lambda raw, units: _merged_units("towers", raw, units),
        "enemies": lambda raw, units: _merged_units("enemies", raw, units),
        "regions": _merged_regions,
        "sites": _merged_sites,
        "spawns": lambda raw, images: _merged_images(raw, images, 2),
    }
    if raw_value is None or field not in mergers:
        return _rendered(field, value, 2)
    return mergers[field](raw_value, value)


def _merged_units(section: str, raw_units: str, records: dict[str, Any]) -> str:
    units = object_members(raw_units)
    for unit_id, record in records.items():
        before = object_members(units[unit_id])
        members = {field: before[field] for field in KEPT_UNIT_FIELDS if field in before}
        for field, value in record.items():
            if isinstance(value, dict) and "duration" not in value:
                value = {"duration": json.loads(before[field])["duration"], **value}
            members[field] = _rendered(field, value, 6)
        units[unit_id] = object_text(_ordered(members, UNIT_FIELDS[section]), 4)
    return object_text(units, 2)


def _merged_regions(raw_regions: str, records: list[dict[str, Any]]) -> str:
    regions = [object_members(region) for region in array_elements(raw_regions)]
    for record in records:
        region = next(members for members in regions if json.loads(members["id"]) == record["id"])
        region.update({field: _rendered(field, value, 6) for field, value in record.items()})
    return array_text([object_text(_ordered(region, REGION_FIELDS), 4) for region in regions], 2)


def _merged_sites(raw_sites: str, sites: dict[str, Any]) -> str:
    members = object_members(raw_sites)
    for field, value in sites.items():
        if isinstance(value, dict):
            members[field] = _merged_images(members[field], value, 4)
        else:
            members[field] = _rendered(field, value, 4)
    return object_text(_ordered(members, SITE_FIELDS), 2)


def _merged_images(raw_images: str, images: dict[str, str], indent: int) -> str:
    members = object_members(raw_images)
    members.update({name: _rendered(name, image, indent + 2) for name, image in images.items()})
    return object_text(members, indent)


def _assert_file_owned_values_kept(before: str, after: str) -> None:
    """The level catalog and the map nodes decide gameplay and saved progress, so a change to
    them stops the run even if a merge rule is wrong."""
    before_members, after_members = object_members(before), object_members(after)
    pairs = [(field, before_members.get(field), after_members.get(field))
             for field in ("id", "label", "maps")]
    for before_region, after_region in zip(array_elements(before_members["regions"]),
                                           array_elements(after_members["regions"]), strict=True):
        old_values, new_values = object_members(before_region), object_members(after_region)
        pairs += [(f"region {field}", old_values.get(field), new_values.get(field))
                  for field in ("id", "name", "mapLayout")]
    changed = [field for field, old, new in pairs if old != new]
    if changed:
        raise RuntimeError(f"the merge changed {', '.join(changed)}, which belongs to the theme file")
    json.loads(after)
