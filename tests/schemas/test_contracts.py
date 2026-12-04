import copy
import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from schemas import (
    DIMENSIONS,
    DimensionAbstention,
    DimensionResult,
    DimensionScore,
    EngineConfig,
    ProfileUpdate,
    RunPatch,
    StudentProfile,
    TraceRecord,
    VerdictRequest,
    VerdictResult,
)

FIXTURES = Path(__file__).parent / "fixtures"


def sample(name="complete"):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_all_canonical_fixtures():
    for name in ("complete", "gate_failed", "abstained"):
        request = VerdictRequest.model_validate(sample(name))
        assert len({score.dimension for score in request.scores}) == 6
        assert VerdictRequest.model_validate_json(request.model_dump_json()) == request


@pytest.mark.parametrize("field,value", [("score", -0.1), ("score", 5.1), ("confidence", -0.1), ("confidence", 1.1), ("score", True), ("score", "3"), ("score", float("nan"))])
def test_numeric_bounds(field, value):
    score = sample()["scores"][0]
    score[field] = value
    with pytest.raises(ValidationError):
        DimensionScore.model_validate(score)


def test_discriminator_and_abstention_no_fake_scores():
    score = sample("abstained")["scores"][0]
    assert isinstance(TypeAdapter(DimensionResult).validate_python(score), DimensionAbstention)
    for changes in ({"score": 0}, {"confidence": 0}, {"evidence_ids": ["invented"]}, {"missing_evidence": []}, {"status": "unknown"}):
        with pytest.raises(ValidationError):
            TypeAdapter(DimensionResult).validate_python(score | changes)


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "bad_evidence", "bad_chunk", "duplicate_named_unchecked"])
def test_request_context_and_dimensions(mutation):
    request = sample()
    if mutation == "duplicate":
        request["scores"][1] = copy.deepcopy(request["scores"][0])
    elif mutation == "missing":
        request["scores"].pop()
    elif mutation == "bad_evidence":
        request["scores"][0]["evidence_ids"] = ["card_absent#c1"]
    elif mutation == "bad_chunk":
        request["gate_facts"]["evidence"][0]["evidence_id"] = "another_card#c0"
    else:
        request["gate_facts"]["duplicate_checked"] = False
        request["gate_facts"]["duplicate_product"] = "Duplicate"
    with pytest.raises(ValidationError):
        VerdictRequest.model_validate(request)


@pytest.mark.parametrize("mutation", ["bad_sum", "missing_dimension", "bad_threshold", "negative"])
def test_config_validation(mutation):
    config = sample()["config"]
    if mutation == "bad_sum":
        config["weights"]["learning"] += 1
    elif mutation == "missing_dimension":
        del config["weights"]["learning"]
    elif mutation == "negative":
        config["weights"]["risk"] = -1
    else:
        config["thresholds"]["T_no"] = 80
    with pytest.raises(ValidationError):
        EngineConfig.model_validate(config)


def test_profile_version_and_owner_protection_contract():
    profile = sample()["profile"]
    with pytest.raises(ValidationError):
        StudentProfile.model_validate(profile | {"profile_version": 0})
    editable = {k: v for k, v in profile.items() if k not in ("user_id", "profile_version")}
    assert ProfileUpdate.model_validate(editable | {"expected_version": 0}).expected_version == 0
    with pytest.raises(ValidationError):
        ProfileUpdate.model_validate(editable | {"expected_version": 1, "user_id": "attacker"})


def test_trace_timestamp_parent_and_cost():
    trace = dict(run_id="run_test", step_id=1, parent_step=None, agent="test", kind="decision", tool=None, input={}, output={}, tokens_in=0, tokens_out=0, cost_usd=None, latency_ms=0, retries=0, model=None, cache_hit=False, error=None, ts="2026-12-04T12:00:00Z")
    assert TraceRecord.model_validate(trace).cost_usd is None
    for updates in ({"ts": "2026-12-04T12:00:00"}, {"parent_step": 1}, {"cost_usd": -1}, {"authorization": "secret"}):
        with pytest.raises(ValidationError):
            TraceRecord.model_validate(trace | updates)


def test_terminal_transition_requires_payload():
    with pytest.raises(ValidationError):
        RunPatch(expected_state="running", state="completed")
    with pytest.raises(ValidationError):
        RunPatch(expected_state="running", state="failed")
    assert RunPatch(expected_state="queued", state="running").state == "running"


def test_no_fabricated_aggregate_on_abstention():
    request = VerdictRequest.model_validate(sample("abstained"))
    result = dict(idea_id=request.idea_id, version=1, run_id=request.run_id, verdict="INSUFFICIENT_EVIDENCE", stability=None, score=None, confidence=None, gates={k: "unknown" for k in ("evidence", "feasibility", "risk", "duplicate")}, weights=request.config.weights, thresholds=request.config.thresholds, scores=request.scores, weakest_dimension=None, sensitivity={"runs": 0, "flipped": 0, "scenarios": [], "reason": "No scores"}, versions={"engine": "test-v1", "rubrics": "test-v1", "profile_weights": "test-v1"}, gate_reasons={k: "Unknown test fact" for k in ("evidence", "feasibility", "risk", "duplicate")}, missing_evidence=["test only: no corpus"], reason="test only")
    assert VerdictResult.model_validate(result).score is None
    with pytest.raises(ValidationError):
        VerdictResult.model_validate(result | {"score": 0})
    assert tuple(DIMENSIONS) == ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning")
