"""The three bases, one for each region. Each stands on 3 by 3 tiles: eight sentry pads around a landmark
of its own, lit from the north-west."""

from __future__ import annotations

from typing import Any

from .bases_ashen import lodge_yard
from .bases_rustbloom import grain_yard
from .bases_sand import bus_terrace


def build() -> dict[str, Any] | None:
    yards = (grain_yard, bus_terrace, lodge_yard)
    return {"regions": [{"id": region_id, "base": draw()} for region_id, draw in enumerate(yards)]}
