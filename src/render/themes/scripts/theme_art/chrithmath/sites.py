"""Buildings, caches, the supply drop and the hatches the toys come from. Everything but a hatch stands on
pale flagstone, never on the towers' chocolate and icing. The modules named sites_* hold the drawings."""

from __future__ import annotations

from typing import Any

from .sites_buildings import candy_pantry, caramel_kettle, dove_stable, jingle_clock, lit_steeple, toy_workshop
from .sites_caches import broken_gift, santa_sack, sealed_gift, unlocked_gift
from .sites_spawns import closed_hatch, moving_hatch, open_hatch


def build() -> dict[str, Any] | None:
    buildings = {"armory": toy_workshop(), "magazine": candy_pantry(), "beacon": lit_steeple(),
                 "foundry": caramel_kettle(), "clocktower": jingle_clock(), "aviary": dove_stable()}
    caches = {"sealed": sealed_gift(), "unlocked": unlocked_gift(), "broken": broken_gift()}
    spawns = {"closed": closed_hatch(), "transition": moving_hatch(), "open": open_hatch()}
    return {"sites": {"buildings": buildings, "caches": caches, "supplyDrop": santa_sack()}, "spawns": spawns}
