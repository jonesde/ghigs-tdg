"""Toys attack: wind-up tin, plush, paper and wood. The modules named enemies_* hold the drawings, one for
each kind of toy, and enemies_materials what they share."""

from __future__ import annotations

from typing import Any

from .enemies_flying import paper_kite, yo_yo
from .enemies_heavy_flyers import HEAVY_FLYERS
from .enemies_menders import MENDERS
from .enemies_plush import grizzly_ted
from .enemies_tin import tin_soldier, toy_locomotive
from .enemies_wood import jack_in_the_box, marble_man


def build() -> dict[str, Any] | None:
    return {"enemies": {
        "minion": tin_soldier(), "runner": toy_locomotive(), "tank": grizzly_ted(),
        "shielded": marble_man(), "boss": jack_in_the_box(), "flyer": paper_kite(), "jet": yo_yo(),
        **{enemy_id: draw() for enemy_id, draw in (MENDERS | HEAVY_FLYERS).items()},
    }}
