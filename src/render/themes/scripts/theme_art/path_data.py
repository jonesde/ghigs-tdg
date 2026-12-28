"""Reads path data in any form, and writes it in the shortest one.

Marks of one path never add up, so the order of its subpaths makes no difference to the picture.
compact_path uses that: it goes from each subpath to the nearest one, which keeps the steps between
them short.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from typing import NamedTuple

GridPoint = tuple[int, int]

NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
PATH_COMMAND = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")
_LENGTH = rf"\s*,?\s*({NUMBER.pattern})"
# The two flags of an arc are single digits, and nothing has to stand between them and the next number.
ARC_ARGUMENTS = re.compile(_LENGTH * 3 + r"\s*,?\s*([01])" * 2 + _LENGTH * 2)
ARGUMENT_COUNTS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}

# Up to this many grid steps a joint between two curves counts as smooth. Coordinates that were
# rounded before are off by two.
SMOOTH_JOINT_STEPS = 2.5


class PathSegment(NamedTuple):
    """One step in absolute coordinates. `command` is M, L, Q, C, A or Z."""

    command: str
    values: tuple[float, ...]


def path_segments(path_data: str) -> list[PathSegment]:
    segments: list[PathSegment] = []
    position = subpath_start = (0.0, 0.0)
    # The last control point, which S and T mirror, with the command it belongs to.
    control: tuple[str, tuple[float, float]] | None = None
    for letter, argument_text in PATH_COMMAND.findall(path_data):
        command, is_relative = letter.upper(), letter.islower()
        if command == "Z":
            segments.append(PathSegment("Z", ()))
            position, control = subpath_start, None
            continue
        for first, values in enumerate(_argument_sets(command, argument_text, letter)):
            absolute = _absolute(command, values, position, is_relative)
            if command in ("S", "T"):
                kind = "C" if command == "S" else "Q"
                mirrored = position
                if control and control[0] == kind:
                    mirrored = (2 * position[0] - control[1][0], 2 * position[1] - control[1][1])
                absolute = (*mirrored, *absolute)
            else:
                kind = "L" if command in ("H", "V") or command == "M" and first else command
            segments.append(PathSegment(kind, absolute))
            position = (absolute[-2], absolute[-1])
            if kind == "M":
                subpath_start = position
            control = (kind, (absolute[-4], absolute[-3])) if kind in ("C", "Q") else None
    return segments


def _argument_sets(command: str, argument_text: str, letter: str) -> list[list[float]]:
    if command == "A":
        found = [[float(value) for value in match.groups()]
                 for match in ARC_ARGUMENTS.finditer(argument_text)]
    else:
        width = ARGUMENT_COUNTS[command]
        numbers = [float(value) for value in NUMBER.findall(argument_text)]
        if len(numbers) % width:
            raise ValueError(f"path command {letter} has {len(numbers)} numbers")
        found = [numbers[first:first + width] for first in range(0, len(numbers), width)]
    if not found:
        raise ValueError(f"path command {letter} has no complete set of numbers")
    return found


def _absolute(command: str, values: Sequence[float], position: tuple[float, float],
              is_relative: bool) -> tuple[float, ...]:
    """H and V become a full point."""
    offset_x, offset_y = position if is_relative else (0.0, 0.0)
    if command == "H":
        return values[0] + offset_x, position[1]
    if command == "V":
        return position[0], values[0] + offset_y
    if command == "A":
        return *values[:5], values[5] + offset_x, values[6] + offset_y
    return tuple(value + (offset_y if index % 2 else offset_x) for index, value in enumerate(values))


def compact_path(path_data: str, digits: int = 2) -> str:
    """The same picture with coordinates of `digits` decimals, in as few characters as possible."""
    subpaths = _nearest_first(_subpaths(path_segments(path_data), 10 ** digits))
    writer = _PathWriter(digits)
    for subpath in subpaths:
        writer.add(subpath)
    return writer.text


class _Subpath(NamedTuple):
    """All coordinates are whole steps of the grid. A step holds its control points and its end."""

    start: GridPoint
    steps: list[tuple[str, tuple[int, ...]]]
    is_closed: bool

    @property
    def end(self) -> GridPoint:
        return self.start if self.is_closed or not self.steps else self.steps[-1][1][-2:]


def grid_step(value: float, factor: int) -> int:
    """Rounds halves up. A mark and its copy at the opposite edge of a texture then land on the same
    step, which round() does not promise."""
    return math.floor(value * factor + 0.5 + 1e-6)


def grid_text(steps: int, digits: int) -> str:
    """The decimal number that is `steps` grid steps long, without any zero it can do without."""
    if not digits:
        return str(steps)
    all_digits = str(abs(steps)).rjust(digits + 1, "0")
    whole, fraction = all_digits[:-digits].lstrip("0"), all_digits[-digits:].rstrip("0")
    text = whole + ("." + fraction if fraction else "")
    return ("-" if steps < 0 else "") + (text or "0")


def _subpaths(segments: Iterable[PathSegment], factor: int) -> list[_Subpath]:
    subpaths: list[_Subpath] = []
    start: GridPoint = (0, 0)
    steps: list[tuple[str, tuple[int, ...]]] = []

    def finish(is_closed: bool) -> None:
        kept = _visible_steps(start, steps, is_closed)
        if kept or is_closed:
            subpaths.append(_Subpath(start, kept, is_closed))
        steps.clear()

    for command, values in segments:
        if command == "Z":
            finish(True)
        elif command == "M":
            finish(False)
            start = grid_step(values[0], factor), grid_step(values[1], factor)
        elif command == "A":
            turn, large_arc, sweep = (round(value) for value in values[2:5])
            radii = grid_step(values[0], factor), grid_step(values[1], factor)
            end = grid_step(values[5], factor), grid_step(values[6], factor)
            if large_arc and end == (steps[-1][1][-2:] if steps else start):
                raise ValueError("a nearly full circle in one arc is lost in the rounding, draw a circle "
                                 "or two arcs")
            steps.append(("A", (*radii, turn, large_arc, sweep, *end)))
        else:
            steps.append((command, tuple(grid_step(value, factor) for value in values)))
    finish(False)
    return subpaths


def _visible_steps(start: GridPoint, steps: Sequence[tuple[str, tuple[int, ...]]],
                   is_closed: bool) -> list[tuple[str, tuple[int, ...]]]:
    """Leaves out steps that became too short to exist, and a line back to the start that closing the
    path draws anyway."""
    kept, position = [], start
    for command, values in steps:
        controls = zip(values[::2], values[1::2]) if command != "A" else (values[-2:],)
        if any(point != position for point in controls):
            kept.append((command, values))
        position = values[-2:]
    if is_closed and len(kept) > 1 and kept[-1][0] == "L" and kept[-1][1] == start:
        kept.pop()
    # A line without length is a dot, when its caps are round.
    return kept or [("L", start)] * (bool(steps) and not is_closed)


def _nearest_first(subpaths: list[_Subpath]) -> list[_Subpath]:
    if len(subpaths) < 3:
        return subpaths
    ordered, remaining = subpaths[:1], subpaths[1:]
    while remaining:
        pen_x, pen_y = ordered[-1].end
        distances = [abs(subpath.start[0] - pen_x) + abs(subpath.start[1] - pen_y) for subpath in remaining]
        ordered.append(remaining.pop(distances.index(min(distances))))
    return ordered


class _PathWriter:
    def __init__(self, digits: int) -> None:
        self._parts: list[str] = []
        self._digits = digits
        self._pen: GridPoint = (0, 0)
        # The letter that numbers without a letter would continue.
        self._implied = ""
        self._control: tuple[str, GridPoint] | None = None

    @property
    def text(self) -> str:
        return "".join(self._parts)

    def add(self, subpath: _Subpath) -> None:
        self._write_shortest([("m", self._from_pen(subpath.start)), ("M", subpath.start)])
        self._pen, self._control = subpath.start, None
        for index, (command, values) in enumerate(subpath.steps):
            following = subpath.steps[index + 1] if index + 1 < len(subpath.steps) else None
            if following and following[0] == command and command in ("Q", "C"):
                values = self._with_smooth_joint(command, values, following[1])
            self._add_step(command, values)
        if subpath.is_closed:
            self._parts.append("z")
            self._pen, self._implied, self._control = subpath.start, "", None

    def _with_smooth_joint(self, command: str, values: tuple[int, ...],
                           following: tuple[int, ...]) -> tuple[int, ...]:
        """Moves the joint of two curves by a step or two, so that the next curve can leave out its first
        control point. Without that the rounding of every point would add up along the path."""
        *_first, control_x, control_y, end_x, end_y = values
        moved = list(values)
        for axis, (control, end) in enumerate(((control_x, end_x), (control_y, end_y))):
            next_control = following[axis]
            if abs(2 * end - control - next_control) > SMOOTH_JOINT_STEPS:
                return values
            if command == "Q":
                # The control point is the one in use, which may be a mirrored one.
                in_use = self._mirrored("Q")[axis] if self._mirrors("Q", values[:2]) else control
                doubled = in_use + next_control
                middle = min(doubled // 2, (doubled + 1) // 2, key=lambda candidate: abs(candidate - end))
                if abs(middle - end) > 1:
                    return values
                moved[2 + axis] = middle
            else:
                excess = 2 * end - next_control - control
                moved[2 + axis] = control + max(abs(excess) - 1, 0) * (1 if excess > 0 else -1)
        return tuple(moved)

    def _mirrored(self, command: str) -> GridPoint | None:
        if not self._control or self._control[0] != command:
            return None
        control = self._control[1]
        return 2 * self._pen[0] - control[0], 2 * self._pen[1] - control[1]

    def _mirrors(self, command: str, control: Sequence[int]) -> bool:
        mirrored = self._mirrored(command)
        return mirrored is not None and all(abs(own - wanted) <= 1
                                            for own, wanted in zip(mirrored, control))

    def _add_step(self, command: str, values: tuple[int, ...]) -> None:
        end = values[-2:]
        control = None
        if command == "A":
            shape = values[:5]
            forms = [("a", (*shape, *self._from_pen(end))), ("A", values)]
        elif command == "L":
            step = self._from_pen(end)
            forms = [("l", step), ("L", end)]
            if step[1] == 0:
                forms += [("h", step[:1]), ("H", end[:1])]
            elif step[0] == 0:
                forms += [("v", step[1:]), ("V", end[1:])]
        else:
            control = values[-4:-2]
            if self._mirrors(command, values[:2]):
                short_letter, rest = ("s", values[2:]) if command == "C" else ("t", end)
                if command == "Q":
                    control = self._mirrored("Q")
                forms = [(short_letter, self._from_pen(rest)), (short_letter.upper(), rest)]
            else:
                forms = [(command.lower(), self._from_pen(values)), (command, values)]
        self._write_shortest(forms)
        self._pen = end
        self._control = (command, control) if control else None

    def _from_pen(self, values: Sequence[int]) -> tuple[int, ...]:
        return tuple(value - self._pen[index % 2] for index, value in enumerate(values))

    def _write_shortest(self, forms: Sequence[tuple[str, tuple[int, ...]]]) -> None:
        texts = [self._form_text(letter, values) for letter, values in forms]
        shortest = min(texts, key=len)
        self._parts.append(shortest)
        letter = forms[texts.index(shortest)][0]
        self._implied = {"m": "l", "M": "L"}.get(letter, letter)

    def _form_text(self, letter: str, values: tuple[int, ...]) -> str:
        text = "" if letter == self._implied else letter
        tail = self._parts[-1] if not text else ""
        for index, value in enumerate(values):
            is_flag = letter in "aA" and index in (3, 4)
            number = str(value) if letter in "aA" and 2 <= index <= 4 else grid_text(value, self._digits)
            follows_flag = letter in "aA" and index in (4, 5)
            written = tail + text
            needs_space = (written[-1:].isdigit() or written[-1:] == ".") and not follows_flag and (
                is_flag or number[0] != "-" and not (number[0] == "." and _ends_with_fraction(written)))
            text += " " + number if needs_space else number
        return text


def _ends_with_fraction(text: str) -> bool:
    """A second decimal point starts a new number, but only when the number before it has one too."""
    index = len(text)
    while index and text[index - 1].isdigit():
        index -= 1
    return index > 0 and text[index - 1] == "."
