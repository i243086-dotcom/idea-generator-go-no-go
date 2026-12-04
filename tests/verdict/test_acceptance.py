"""Synthetic, evidence-labeled deterministic engine and canonical boundary regressions."""
import importlib
import itertools
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from schemas import DimensionScore, VerdictRequest
from services.common.engine_config import ORDER, load
from services.verdict.analysis import challenge, sensitivity, whatif

engine = importlib.import_module("services.verdict.app")


def complete():
    return VerdictRequest.model_validate(json.loads(Path("tests/schemas/fixtures/complete.json").read_text()))


@pytest.mark.parametrize("goal,score", itertools.product(["startup", "portfolio", "course_project"], [0, 5]))
def test_aggregate_and_all_perturbations_remain_in_bounds(goal, score):
    req = complete()
    req.config = load(goal)
    for item in req.scores:
        item.score = score
    result = engine.decide_canonical(req)
    assert result.score == (100 if score == 5 else 0)
    assert result.sensitivity.runs == 14


@pytest.mark.parametrize("weights", [[100, 0, 0, 0, 0, 0], [0, 20, 20, 20, 20, 20], [25, 20, 20, 15, 15, 5]])
def test_all_fourteen_perturbations_and_extreme_weights(weights):
    req = complete()
    req.config.weights = dict(zip(ORDER, weights))
    original = req.model_dump_json()
    evaluated = []

    def evaluate(candidate):
        evaluated.append(candidate)
        assert sum(candidate.config.weights.values()) == pytest.approx(100)
        assert all(0 <= item.score <= 5 for item in candidate.scores)
        return engine._base_canonical(candidate)

    result = sensitivity(req, engine._base_canonical(req), evaluate)
    assert result.runs == len(result.scenarios) == 14
    assert len(evaluated) == 14 - sum(item.verdict is None for item in result.scenarios)
    assert req.model_dump_json() == original
    assert result.scenarios[-1].dimension == "demand_pain"  # Equal confidence tie uses fixed order.
    assert result.scenarios[-2].delta == -1 and result.scenarios[-1].delta == 1
    assert all(item.reason for item in result.scenarios if item.verdict is None)


@pytest.mark.parametrize("score", [0, 5])
def test_score_sensitivity_clamps_and_rechecks_duplicate(score):
    req = complete()
    req.scores[2].confidence = 0.2
    req.scores[2].score = score
    req.gate_facts.duplicate_product = "Illustrative duplicate"
    candidates = []

    def evaluate(candidate):
        candidates.append(candidate)
        return engine._base_canonical(candidate)

    result = sensitivity(req, engine._base_canonical(req), evaluate)
    assert result.runs == 14
    assert [r.scores[2].score for r in candidates[-2:]] == [max(0, score - 1), min(5, score + 1)]


def test_challenge_is_capped_across_batches_and_version_scoped():
    req = complete()
    objection = {"objection_id": "claim-one", "accepted": True, "dimension": "competition",
                 "evidence_ids": req.scores[1].evidence_ids}
    first = challenge(req, [objection])
    second = challenge(first, [objection, objection | {"objection_id": "claim-two"}])
    third = challenge(second, [objection | {"objection_id": "claim-three"}])
    assert first.scores[1].score == req.scores[1].score - 0.5
    assert second.scores[1].score == third.scores[1].score == req.scores[1].score - 1
    assert third.scores[1].confidence == pytest.approx(req.scores[1].confidence - 0.2)
    assert req.scores[1].score == 2
    next_version = third.model_copy(deep=True)
    next_version.version += 1
    assert challenge(next_version, [objection]).scores[1].score == third.scores[1].score - 0.5


@pytest.mark.parametrize("change", [{"accepted": False}, {"accepted": "true"}, {"evidence_ids": ["missing#id"]}])
def test_unsupported_challenge_does_not_change_scores(change):
    req = complete()
    objection = {"objection_id": "one", "accepted": True, "dimension": "risk",
                 "evidence_ids": req.scores[4].evidence_ids} | change
    assert challenge(req, [objection]) == req


@pytest.mark.parametrize("origins", [(3, 3), (2.5, 3.5), (3.2, 3.2)])
def test_whatif_minimum_and_ties_against_independent_exhaustive_search(origins):
    req = complete()
    req.config.weights = dict(zip(ORDER, [50, 50, 0, 0, 0, 0]))
    for item in req.scores:
        item.score = 3
    for item, value in zip(req.scores, origins):
        item.score = value
    options = [[min(5, origin + n * 0.5) for n in range(11)] for origin in origins]
    feasible = []
    for a, b in itertools.product(*options):
        if (a + b) * 10 >= 70:
            increases = (round(a - origins[0], 9), round(b - origins[1], 9))
            feasible.append((round(sum(increases), 9), sum(x > 0 for x in increases), tuple(-x for x in increases), increases))
    expected = min(feasible)[-1]
    result = whatif(req, engine._base_canonical)
    assert result["total_increase"] == pytest.approx(sum(expected))
    assert result["changes"] == {d: x for d, x in zip(ORDER, expected) if x}
    assert result["suggestions"][0]["new_verdict"] == "GO"
    assert result["stability"] in {"STABLE", "BORDERLINE"}


def test_whatif_final_partial_step_and_prerequisites():
    req = complete()
    req.config.weights = dict(zip(ORDER, [100, 0, 0, 0, 0, 0]))
    req.scores[0].score = 4.8
    req.config.thresholds.T_go = 99
    result = whatif(req, engine._base_canonical)
    assert result["total_increase"] == pytest.approx(0.2)
    req.gate_facts.risk_reason = "Synthetic known legal blocker"
    req.gate_facts.legal_safety_blocker = True
    assert whatif(req, engine._base_canonical)["suggestions"] == []


def test_real_http_enforces_auth_trusted_config_and_no_legacy_route(monkeypatch, tmp_path):
    monkeypatch.setattr(engine, "TOKEN", "synthetic-unit-secret-" + "x" * 32)
    req = complete()
    req.config = load(req.profile.goal)
    headers = {"X-Internal-Token": engine.TOKEN}
    with TestClient(engine.app) as client:
        assert client.post("/verdict", json=req.model_dump(mode="json")).status_code == 401
        assert client.post("/verdict", json=req.model_dump(mode="json"), headers=headers).status_code == 200
        req.config.thresholds.T_go = 71
        assert client.post("/verdict", json=req.model_dump(mode="json"), headers=headers).status_code == 409
        assert client.post("/legacy-verdict", json={}, headers=headers).status_code == 404
        assert client.get("/ready").status_code == 200
        path = tmp_path / "broken.json"
        path.write_text("null")
        monkeypatch.setenv("ENGINE_CONFIG_PATH", str(path))
        assert client.get("/ready").status_code == 503


@pytest.mark.parametrize("dimension,level", itertools.product(ORDER, range(6)))
def test_all_36_illustrative_worked_examples_are_structured_and_evidence_consistent(dimension, level):
    rubric = yaml.safe_load(Path("rubrics", dimension + ".yaml").read_text())
    example = next(e for e in rubric["examples"] if e["score"] == level)
    expected = DimensionScore.model_validate(example["expected"])
    assert expected.score == level and expected.dimension == dimension
    assert expected.features == example["computed_features"]
    assert set(expected.evidence_ids) <= {e["evidence_id"] for e in example["input"]["evidence"]}
    assert all("ILLUSTRATIVE" in e["quote"] for e in example["input"]["evidence"])
    assert all(feature["formula"] and feature["unit"] for feature in rubric["features"].values())
