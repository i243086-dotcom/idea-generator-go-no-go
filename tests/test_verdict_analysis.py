"""Synthetic fixtures verify deterministic arithmetic, never collected evidence."""

import json
from pathlib import Path

from schemas.models import VerdictRequest
from services.verdict.analysis import challenge, whatif
from services.verdict.app import _base_canonical, decide_canonical
from services.verdict.config import load


def fixture():
    return VerdictRequest.model_validate(
        json.loads(Path("tests/schemas/fixtures/complete.json").read_text())
    )


def test_official_sensitivity():
    result = decide_canonical(fixture())
    assert result.score == 70.5
    assert result.sensitivity.runs == 14
    assert result.stability == "BORDERLINE"
    assert any(s.verdict == "PIVOT" for s in result.sensitivity.scenarios)


def test_challenge_deductions_are_capped_and_deduplicated():
    req = fixture()
    dimension = req.scores[0].dimension
    evidence = req.scores[0].evidence_ids
    objection = {
        "objection_id": "one",
        "accepted": True,
        "dimension": dimension,
        "evidence_ids": evidence,
    }
    result = challenge(
        req,
        [
            objection,
            objection,
            objection | {"objection_id": "two"},
            objection | {"objection_id": "three"},
        ],
    )
    assert result.scores[0].score == max(0, req.scores[0].score - 1)
    assert abs(result.scores[0].confidence - max(0, req.scores[0].confidence - 0.2)) < 1e-9
    assert req.scores[0].score != result.scores[0].score


def test_whatif_does_not_fabricate_evidence():
    req = fixture()
    req.gate_facts.evidence = []
    result = whatif(req, _base_canonical)
    assert result["suggestions"] == []
    assert result["hypothetical"]


def test_goal_presets():
    assert load("portfolio").weights["feasibility"] == 25
    assert load("startup").weights["feasibility"] == 15
    assert load("course_project").weights["feasibility"] == 35
