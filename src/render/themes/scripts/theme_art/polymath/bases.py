"""The three bases of Polymath, one per region: an abacus, a sundial and a difference engine. Each is a
fort with eight pads for the sentries around a keep that carries the gem."""

from __future__ import annotations

from typing import Any

from .bases_sunscorch_coast import sundial_fort
from .bases_thornpeak_wilds import difference_engine_fort
from .bases_verdant_marches import abacus_fort

BASES = (abacus_fort, sundial_fort, difference_engine_fort)


def build() -> dict[str, Any] | None:
    return {"regions": [{"id": region_id, "base": draw()} for region_id, draw in enumerate(BASES)]}
