"""Ground of the three wastelands: painted textures, soft tone and flat props.

Every region has a module of its own, and `ground_marks.py` holds what they are painted with.
"""

from __future__ import annotations

from typing import Any

from .ground_ashen import ashen_highs
from .ground_rustbloom import rustbloom_wastes
from .ground_sand import sand_and_regret


def build() -> dict[str, Any] | None:
    return {"regions": [rustbloom_wastes(), sand_and_regret(), ashen_highs()]}
