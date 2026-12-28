"""Buildings, caches and spawns of Polymath. Buildings stand on a pale limestone apron, never on
the slate of the towers, and all light comes from the north-west."""

from __future__ import annotations

from typing import Any

from .sites_buildings import BUILDINGS
from .sites_caches import CACHES, supply_drop
from .sites_spawns import SPAWNS


def build() -> dict[str, Any] | None:
    return {"sites": {"buildings": {name: draw() for name, draw in BUILDINGS.items()},
                      "caches": {state: draw() for state, draw in CACHES.items()},
                      "supplyDrop": supply_drop()},
            "spawns": {state: draw() for state, draw in SPAWNS.items()}}
