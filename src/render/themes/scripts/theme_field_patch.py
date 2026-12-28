#!/usr/bin/env python3
"""Splice generated field values into the raw text of a theme JSON file.

Theme files are co-owned: the generators write the art fields and the file
keeps id, label and the maps override. Splicing works on the raw text so the
file-owned sections are never re-serialized, and values are rendered the way
the Biome-formatted file carries them, so a run that generates identical art
leaves the file byte-identical.
"""
from __future__ import annotations

import json
import re
from collections.abc import Sequence
from typing import Any

# formatter.lineWidth in biome.json. Biome puts an object or a list on one line when it fits.
LINE_WIDTH = 150


def find_value_span(text: str, start: int) -> int:
    """Index just past the JSON value that begins at `start`, skipping strings."""
    opening = text[start]
    if opening == '"':
        cursor = start + 1
        while cursor < len(text):
            if text[cursor] == "\\":
                cursor += 2
                continue
            if text[cursor] == '"':
                return cursor + 1
            cursor += 1
        raise SystemExit("unterminated JSON string")
    if opening in "[{":
        depth = 0
        cursor = start
        while cursor < len(text):
            char = text[cursor]
            if char == '"':
                cursor = find_value_span(text, cursor)
                continue
            if char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
                if depth == 0:
                    return cursor + 1
            cursor += 1
        raise SystemExit("unterminated JSON value")
    scalar = re.compile(r"[-+.\w]+").match(text, start)
    if scalar:
        return scalar.end()
    raise SystemExit(f"unexpected JSON value start {opening!r}")


def object_members(text: str) -> dict[str, str]:
    """The raw value text of every member of a JSON object, in file order."""
    members: dict[str, str] = {}
    cursor = text.index("{") + 1
    while True:
        cursor = _skip_separators(text, cursor)
        if text[cursor] == "}":
            return members
        key_end = find_value_span(text, cursor)
        key = json.loads(text[cursor:key_end])
        value_start = _skip_separators(text, key_end)
        cursor = find_value_span(text, value_start)
        members[key] = text[value_start:cursor]


def array_elements(text: str) -> list[str]:
    """The raw text of every element of a JSON array."""
    elements: list[str] = []
    cursor = text.index("[") + 1
    while True:
        cursor = _skip_separators(text, cursor)
        if text[cursor] == "]":
            return elements
        element_end = find_value_span(text, cursor)
        elements.append(text[cursor:element_end])
        cursor = element_end


def _skip_separators(text: str, cursor: int) -> int:
    while text[cursor] in " \t\r\n,:":
        cursor += 1
    return cursor


def object_text(members: dict[str, str], indent: int) -> str:
    """Joins raw member values again. `indent` is that of the line the object starts on."""
    inner = " " * (indent + 2)
    lines = [f"{inner}{json.dumps(key, ensure_ascii=False)}: {value}" for key, value in members.items()]
    return "{\n" + ",\n".join(lines) + "\n" + " " * indent + "}"


def array_text(elements: Sequence[str], indent: int) -> str:
    inner = " " * (indent + 2)
    return "[\n" + ",\n".join(inner + element for element in elements) + "\n" + " " * indent + "]"


def render_value(value: Any, indent: int = 0, column: int = 0, followed_by_comma: bool = True) -> str:
    """Serializes a value the way Biome formats it. `indent` is that of the line the value
    starts on, `column` the position on that line."""
    flat = _flat_text(value)
    if not isinstance(value, (dict, list)) or not value:
        return flat
    if column + len(flat) + followed_by_comma <= LINE_WIDTH:
        return flat
    last = len(value) - 1
    if isinstance(value, dict):
        members = {}
        for index, (key, member) in enumerate(value.items()):
            member_column = indent + 2 + len(json.dumps(key, ensure_ascii=False)) + 2
            members[key] = render_value(member, indent + 2, member_column, index < last)
        return object_text(members, indent)
    return array_text([render_value(element, indent + 2, indent + 2, index < last)
                       for index, element in enumerate(value)], indent)


def _flat_text(value: Any) -> str:
    if isinstance(value, dict) and value:
        members = (f"{json.dumps(key, ensure_ascii=False)}: {_flat_text(member)}"
                   for key, member in value.items())
        return "{ " + ", ".join(members) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(_flat_text(element) for element in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def replace_field_value_spans(text: str, field_name: str, value_texts: list[str]) -> str:
    """Swap the value of every occurrence of `field_name` (any indent) for the
    matching pre-rendered replacement, in file order."""
    field_pattern = re.compile(rf'^[ \t]*"{field_name}": ', re.MULTILINE)
    matches = list(field_pattern.finditer(text))
    if len(matches) != len(value_texts):
        raise SystemExit(f"expected {len(value_texts)} occurrences of {field_name}, found {len(matches)}")
    for match, value_text in zip(reversed(matches), reversed(value_texts)):
        value_start = match.end()
        value_end = find_value_span(text, value_start)
        text = text[:value_start] + value_text + text[value_end:]
    return text


def replace_top_level_value(text: str, field_name: str, value_text: str) -> str:
    """Swap the value of the one top-level (2-space-indented) `field_name` for a
    pre-rendered replacement."""
    field_pattern = re.compile(rf'^  "{field_name}": ', re.MULTILINE)
    matches = list(field_pattern.finditer(text))
    if len(matches) != 1:
        raise SystemExit(f"expected one top-level {field_name} field, found {len(matches)}")
    value_start = matches[0].end()
    value_end = find_value_span(text, value_start)
    return text[:value_start] + value_text + text[value_end:]


def load_theme_text(theme_path: str, expected_id: str, expected_label: str) -> str:
    """Read a theme file the generator writes into and confirm it is the right
    file, so a drifted id/label or a missing file fails before any splice."""
    try:
        with open(theme_path, encoding="utf-8") as theme_file:
            raw_text = theme_file.read()
    except FileNotFoundError:
        raise SystemExit(
            f"missing {theme_path}: create it with its id/label (and the maps override) "
            "before running the generator")
    theme = json.loads(raw_text)
    if theme.get("id") != expected_id or theme.get("label") != expected_label:
        raise SystemExit(
            f"{theme_path}: id/label is {theme.get('id')!r}/{theme.get('label')!r}, "
            f"expected {expected_id!r}/{expected_label!r}")
    return raw_text
