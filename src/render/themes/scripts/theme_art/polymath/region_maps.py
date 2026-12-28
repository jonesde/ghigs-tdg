"""The painted maps behind the level markers, one per region."""

from __future__ import annotations

from typing import Any

from .region_maps_sunscorch_coast import sunscorch_coast
from .region_maps_thornpeak_wilds import thornpeak_wilds
from .region_maps_verdant_marches import verdant_marches


def build() -> dict[str, Any] | None:
    return {"regions": [{"id": 0, "mapImage": verdant_marches()},
                        {"id": 1, "mapImage": sunscorch_coast()},
                        {"id": 2, "mapImage": thornpeak_wilds()}]}
