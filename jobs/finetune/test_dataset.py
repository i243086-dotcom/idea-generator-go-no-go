"""Synthetic validation tests; no real labels or human verification."""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from jobs.finetune.dataset import PortableDataset
from schemas.models import DIMENSIONS


def fixture() -> dict[str, Any]:
    req = json.loads(Path("tests/schemas/fixtures/complete.json").read_text())
    label = req["scores"][0]
    return dict(
        format_version="scorer-dataset-proposal-v1",
        corpus_version="synthetic",
        source_permissions_confirmed=False,
        training_authorized=False,
        evidence_inventory={
            e["evidence_id"]: hashlib.sha256(e["quote"].encode()).hexdigest()
            for e in req["gate_facts"]["evidence"]
        },
        rubric_versions={d: label["rubric_version"] for d in DIMENSIONS},
        examples=[
            dict(
                example_id="test",
                idea_id="test",
                idea_text="Synthetic idea",
                profile=req["profile"],
                dimension=label["dimension"],
                rubric_version=label["rubric_version"],
                corpus_version="synthetic",
                evidence=req["gate_facts"]["evidence"],
                draft_label=label,
                label=label,
                label_origin="synthetic_test_only",
                split="train",
            )
        ],
    )


def test_synthetic_cannot_train() -> None:
    assert PortableDataset.model_validate(fixture()).training_gate()["ready"] is False


@pytest.mark.parametrize("field", ["corpus_version", "rubric_version"])
def test_context_mismatch(field: str) -> None:
    data = fixture()
    data["examples"][0][field] = "wrong"
    with pytest.raises(ValidationError):
        PortableDataset.model_validate(data)


def test_quote_hash_mismatch() -> None:
    data = fixture()
    data["evidence_inventory"] = {}
    with pytest.raises(ValidationError):
        PortableDataset.model_validate(data)
