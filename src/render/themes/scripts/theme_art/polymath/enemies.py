"""Enemies of Polymath: solids whose facets are shaded by height, the same on both sides of X."""

from __future__ import annotations

from typing import Any

from .enemies_boss import boss
from .enemies_flying import flyer, jet
from .enemies_ground import minion, runner, shielded, tank
from .enemies_heavy_flyers import HEAVY_FLYERS
from .enemies_menders import MENDERS

ENEMIES = {
    "minion": minion,
    "runner": runner,
    "tank": tank,
    "shielded": shielded,
    "boss": boss,
    "flyer": flyer,
    "jet": jet,
}


def build() -> dict[str, Any] | None:
    everyone = ENEMIES | MENDERS | HEAVY_FLYERS
    return {"enemies": {enemy_id: draw() for enemy_id, draw in everyone.items()}}
