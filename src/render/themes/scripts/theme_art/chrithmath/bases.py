"""The base of each region: a landmark in the middle of a yard with eight round pads for the sentries."""

from __future__ import annotations

from typing import Any

from .bases_icon_snows import icon_snows_base
from .bases_sunspice_coast import sunspice_coast_base
from .bases_yule_vale import yule_vale_base

DRAWN = (yule_vale_base, sunspice_coast_base, icon_snows_base)


def build() -> dict[str, Any]:
    return {"regions": [{"id": region_id, "base": draw()} for region_id, draw in enumerate(DRAWN)]}
