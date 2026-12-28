"""The three region maps, the backgrounds of the level selection."""

from __future__ import annotations

from typing import Any

from .region_maps_icon_snows import icon_snows_map
from .region_maps_sunspice_coast import sunspice_coast_map
from .region_maps_yule_vale import yule_vale_map

MAPS = (yule_vale_map, sunspice_coast_map, icon_snows_map)


def build() -> dict[str, Any] | None:
    return {"regions": [{"id": region_id, "mapImage": paint()} for region_id,
                        paint in enumerate(MAPS)]}
