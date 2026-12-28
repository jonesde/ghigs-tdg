"""The painted backgrounds of the level selection, one per region."""

from __future__ import annotations

from typing import Any

from .region_maps_ashen import ashen_map
from .region_maps_rustbloom import rustbloom_map
from .region_maps_sand import sand_map


def build() -> dict[str, Any] | None:
    return {"regions": [
        {"id": 0, "mapImage": rustbloom_map()},
        {"id": 1, "mapImage": sand_map()},
        {"id": 2, "mapImage": ashen_map()},
    ]}
