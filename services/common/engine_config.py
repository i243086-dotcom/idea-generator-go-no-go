"""Trusted, versioned configuration shared by independently built M3 and M11."""
from __future__ import annotations

import json
import os
from pathlib import Path

from schemas.models import DIMENSIONS, Dimension, EngineConfig, Goal

ORDER: tuple[Dimension, ...] = DIMENSIONS
PRESETS: dict[Goal, tuple[int, ...]] = {
    "startup": (25, 20, 20, 15, 15, 5),
    "portfolio": (15, 15, 15, 25, 10, 20),
    "course_project": (10, 10, 15, 35, 10, 20),
}


def load(goal: Goal) -> EngineConfig:
    default = Path(__file__).resolve().parents[2] / "config" / "engine-v1.json"
    path = Path(os.environ.get("ENGINE_CONFIG_PATH", str(default)))
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != set(PRESETS):
        raise ValueError("Engine configuration must define exactly the three approved goals")
    configs = {name: EngineConfig.model_validate(data[name]) for name in PRESETS}
    return configs[goal]
