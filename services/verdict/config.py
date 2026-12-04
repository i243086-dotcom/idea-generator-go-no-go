"""Trusted default configuration; mount ENGINE_CONFIG_PATH for a ConfigMap."""

import json
import os
from pathlib import Path

from schemas.models import Dimension, EngineConfig, Goal

ORDER: tuple[Dimension, ...] = (
    "demand_pain",
    "competition",
    "differentiation",
    "feasibility",
    "risk",
    "learning",
)
PRESETS = {
    "startup": (25, 20, 20, 15, 15, 5),
    "portfolio": (15, 15, 15, 25, 10, 20),
    "course_project": (10, 10, 15, 35, 10, 20),
}


def load(goal: Goal) -> EngineConfig:
    path = os.environ.get("ENGINE_CONFIG_PATH")
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return EngineConfig.model_validate(data[goal])
    return EngineConfig(
        weights=dict(zip(ORDER, PRESETS[goal])),
        thresholds={"T_go": 70, "T_no": 50, "floor": 1.5},
        minimum_confidence=0.5,
        engine_version="m11-v1",
        rubric_set_version="r1",
        profile_weights_version="w1",
    )
