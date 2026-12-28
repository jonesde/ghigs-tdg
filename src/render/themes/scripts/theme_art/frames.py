"""Animation frames, and the JSON records of towers, enemies and effects.

A record leaves out `duration`, `name`, `icon` and `shape`: those stay as the theme file has them,
and the writer keeps them.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .images import effect_image, enemy_image, mount_image, shot_image, turret_image
from .shading import UnitDefs

WALK_FRAME_COUNT = 8
ATTACK_FRAME_COUNT = 3
FIRE_STATES = ("rest", "discharge", "settle")

# How far a striking part is out at windup, strike and recovery, as a share of its travel.
ATTACK_REACH = (-0.45, 1.0, 0.25)


class Pose:
    """One frame of an enemy. The walk is a loop of 8 phases, 45 degrees apart.

    Nothing here moves the body sideways: a unit that sways across its own axis looks as if it
    slid on the lane."""

    def __init__(self, action: str, index: int) -> None:
        self.action = action
        self.index = index

    @property
    def name(self) -> str:
        return f"{self.action}{self.index}"

    def _angle(self, lag_degrees: float) -> float:
        return math.radians(45.0 * self.index - lag_degrees)

    def stride(self, lag_degrees: float = 0) -> float:
        """A foot along the facing axis, -1 behind to 1 ahead. Give the two sides of a body a
        lag that is not 180 degrees apart, or frames 0 and 4 are the same picture."""
        return math.sin(self._angle(lag_degrees)) if self.action == "walk" else 0.0

    def lift(self, lag_degrees: float = 0) -> float:
        """How high the same foot is, 0 to 1. A lifted part is nearer to the camera, so it is
        drawn slightly larger and lighter."""
        return max(0.0, math.cos(self._angle(lag_degrees))) if self.action == "walk" else 0.0

    def cycle(self, lag_degrees: float = 0) -> float:
        """The loop position in degrees, for parts that turn, such as rotors and wheels."""
        return (45.0 * self.index - lag_degrees) % 360 if self.action == "walk" else 0.0

    @property
    def reach(self) -> float:
        return ATTACK_REACH[self.index] if self.action == "attack" else 0.0


def animation(images: list[str], duration: float | None = None) -> dict[str, Any]:
    frames = {"frames": [{"image": image} for image in images]}
    return frames if duration is None else {"duration": duration, **frames}


def build_enemy_animations(enemy_id: str, draw: Callable[[Pose], str]) -> dict[str, Any]:
    """`draw` returns the body in world units, facing +X."""
    def clip(action: str, frame_count: int) -> dict[str, Any]:
        return animation([enemy_image(enemy_id, draw(Pose(action, index)))
                          for index in range(frame_count)])

    return {"walking": clip("walk", WALK_FRAME_COUNT), "attack": clip("attack", ATTACK_FRAME_COUNT)}


def enemy_record(enemy_id: str, defs: UnitDefs, color: str,
                 draw: Callable[[Pose], str]) -> dict[str, Any]:
    animations = build_enemy_animations(enemy_id, draw)
    return {"color": color, **_shared(defs), **animations}


def tower_record(defs: UnitDefs, color: str, mount: str, draw_turret: Callable[[str], str] | None,
                 shot: str | None = None) -> dict[str, Any]:
    """`draw_turret` takes one of FIRE_STATES. None is the wall, which never aims."""
    turret = None
    if draw_turret:
        turret = animation([turret_image(draw_turret(state)) for state in FIRE_STATES])
    record = {"color": color, **_shared(defs), "mount": mount_image(mount), "animation": turret}
    if shot is not None:
        record["shot"] = shot_image(shot)
    return record


def effects_record(defs: UnitDefs, chips: list[str], death_frames: list[str],
                   death_duration: float) -> dict[str, Any]:
    return {**_shared(defs), "chips": [effect_image(chip) for chip in chips],
            "death": animation([effect_image(frame) for frame in death_frames], death_duration)}


def _shared(defs: UnitDefs) -> dict[str, str]:
    return {"defs": defs.markup} if defs.markup else {}
