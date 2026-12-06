"""Synthetic regression cases only; no real human ground-truth labels."""

import json
from pathlib import Path
from typing import Any

import pytest

from eval.delivery.__main__ import human_release_guard, render, validate_image
from eval.verdict.__main__ import TuningSet, compare
from schemas.models import EngineConfig


@pytest.mark.parametrize(
    "registry,sha",
    [
        ("evil;command/project", "a" * 40),
        ("host/project", "latest"),
        ("https://host/project", "a" * 40),
    ],
)
def test_image_validation(registry: str, sha: str) -> None:
    with pytest.raises(ValueError):
        validate_image(registry, sha)


@pytest.mark.parametrize(
    "provenance,count", [("ai_proposed", 20), ("synthetic_test_only", 100), ("human", 19)]
)
def test_provisional_release_blocked(provenance: str, count: int) -> None:
    with pytest.raises(ValueError):
        human_release_guard(provenance, count)


def test_isolated_render() -> None:
    resources = render("localhost:5001/idea-p4", "a" * 40)
    assert all(row["metadata"]["namespace"] == "idea-p4" for row in resources)
    config = next(
        row
        for row in resources
        if row["kind"] == "ConfigMap" and row["metadata"]["name"] == "app-config"
    )
    assert "KB_URL" not in config["data"]
    assert any(
        row["metadata"]["name"].endswith("a" * 12) for row in resources if row["kind"] == "Job"
    )
    assert not any(row["kind"] == "Secret" for row in resources)


def fixture_data() -> TuningSet:
    request: dict[str, Any] = json.loads(Path("tests/schemas/fixtures/complete.json").read_text())
    return TuningSet.model_validate(
        {
            "version": "synthetic-unit-only",
            "provenance": "controlled_test_fixture",
            "purpose": "verdict_tuning",
            "cases": [
                {
                    "case_id": "fixture",
                    "request": request,
                    "human_label": "NO-GO",
                    "reviewer": "synthetic-test-only-not-a-human-review",
                    "reviewed_at": "2026-12-06T10:00:00Z",
                    "reasoning": "Synthetic disagreement to test false-GO arithmetic only",
                }
            ],
        }
    )


def test_synthetic_labels_never_release() -> None:
    with pytest.raises(ValueError, match="actual human"):
        compare(fixture_data(), set(), {})


def test_scorer_tuning_disjointness() -> None:
    data = fixture_data()
    with pytest.raises(ValueError, match="leakage"):
        compare(data, {data.cases[0].request.idea_id}, {}, release=False)


def test_actual_engine_matrix_and_false_go() -> None:
    data = fixture_data()
    config = data.cases[0].request.config
    goal = data.cases[0].request.profile.goal
    result = compare(
        data, set(), {goal: EngineConfig.model_validate(config.model_dump())}, release=False
    )
    assert result["configuration_applied"] is False
    assert result["matrices_rows_truth_columns_prediction"]["before"]["NO-GO"]["BORDERLINE"] == 1
    assert result["predictions"][0]["before"]["weighted_score"] == 70.5
    assert result["false_go_case_ids"]["before"] == ["fixture"]
    assert result["predictions"][0]["before"] == result["predictions"][0]["after"]
