"""Content-addressed registry of actual versioned prompts and rubrics, no model calls."""

import hashlib
from pathlib import Path
from typing import Any

import yaml

from schemas.models import DIMENSIONS

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = {
    "m10-scoring-v1": "services/scorer/core.py",
    "m8-debate-v1": "services/ideation/app.py",
    "m9-validation-v1": "services/validators/app.py",
}


def registry() -> dict[str, Any]:
    records = []
    for name, filename in sorted(PROMPTS.items()):
        path = ROOT / filename
        records.append(
            {
                "kind": "prompt_source",
                "version": name,
                "path": filename,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    for dimension in DIMENSIONS:
        path = ROOT / "rubrics" / f"{dimension}.yaml"
        raw = path.read_bytes()
        rubric = yaml.safe_load(raw)
        records.append(
            {
                "kind": "rubric",
                "version": str(rubric["version"]),
                "dimension": rubric["dimension"],
                "path": f"rubrics/{path.name}",
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    if len([row for row in records if row["kind"] == "rubric"]) != 6:
        raise ValueError("six actual rubrics required")
    return {
        "registry_version": "agentops-registry-v1",
        "entries": records,
        "identity": "version plus SHA256; source hash changes require review",
    }
