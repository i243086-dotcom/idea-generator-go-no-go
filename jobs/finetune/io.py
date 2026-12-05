"""Atomic portable checkpoints and prompt-version fingerprints."""

import hashlib
import json
from pathlib import Path

from jobs.finetune.dataset import PortableDataset
from jobs.finetune.pipeline import request_for
from services.scorer.core import prompt


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def prompt_hash(data: PortableDataset) -> str:
    content = [(e.example_id, prompt(request_for(e), Path("rubrics"))) for e in data.examples]
    return hashlib.sha256(
        json.dumps(content, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
