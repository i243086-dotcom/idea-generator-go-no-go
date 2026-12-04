"""Independent review acceptance tests; synthetic fixtures only; no source edits."""

import asyncio
import copy
import importlib
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from schemas import (
    InternalValidateInput,
    RunCreateRequest,
    RunRecord,
    TraceRecord,
    VerdictRequest,
    VerdictResult,
)

engine = importlib.import_module("services.verdict.app")
orch = importlib.import_module("services.orchestrator.app")
ops = importlib.import_module("services.agentops.app")

FIXTURES = Path("tests/schemas/fixtures")
LEGACY_TOKEN = (
    orch.INTERNAL_TOKEN
)  # Test-only reproduction of the committed credential; never used against M1.
CONFIGURED_TOKEN = "review-only-configured-secret-64chars-aaaaaaaaaaaaaaaaaaaaaaaaaaaa"


def payload(kind="complete"):
    return json.loads((FIXTURES / (kind + ".json")).read_text())


def full(scores=None):
    data = payload()
    if scores is not None:
        for item, value in zip(data["scores"], scores):
            item["score"] = value
    return data


def decide(data):
    return engine.decide_canonical(VerdictRequest.model_validate(data))


def record(state="queued"):
    req = payload()
    data = dict(
        run_id="run_review",
        user_id=req["profile"]["user_id"],
        idea_id="idea_review",
        version=1,
        title="SYNTHETIC REVIEW ONLY",
        idea_text="Synthetic independent service-client test",
        profile=req["profile"],
        state=state,
        result=None,
        error=None,
        created_at="2026-12-04T12:00:00Z",
        updated_at="2026-12-04T12:00:00Z",
    )
    return RunRecord.model_validate(data)


def verdict_for(run):
    data = payload("abstained")
    data.update(
        run_id=run.run_id,
        idea_id=run.idea_id,
        version=run.version,
        profile=run.profile.model_dump(mode="json"),
    )
    return decide(data)


def trace_payload():
    return dict(
        run_id="run_review",
        step_id=1,
        parent_step=None,
        agent="review_fixture",
        kind="decision",
        tool=None,
        input={"fixture": True},
        output={"fixture": True},
        tokens_in=0,
        tokens_out=0,
        cost_usd=0,
        latency_ms=1,
        retries=0,
        model=None,
        cache_hit=False,
        error=None,
        ts=datetime.now(timezone.utc).isoformat(),
    )


@pytest.mark.parametrize(
    "count,platforms,expected",
    [(2, 2, "INSUFFICIENT_EVIDENCE"), (3, 1, "INSUFFICIENT_EVIDENCE"), (3, 2, "GO")],
)
def test_evidence_groups_and_platforms(count, platforms, expected):
    data = full([4] * 6)
    for i, item in enumerate(data["gate_facts"]["evidence"]):
        item["source_group_id"] = "group_" + str(i % count)
        item["platform"] = "platform_" + str(i % platforms)
    assert decide(data).verdict == expected


@pytest.mark.parametrize("hours,expected", [(240, "GO"), (241, "NO-GO")])
def test_feasibility_equal_and_shortfall_complete(hours, expected):
    data = full([4] * 6)
    data["gate_facts"]["estimated_hours"] = hours
    assert decide(data).verdict == expected


@pytest.mark.parametrize("gate", ["feasibility", "risk"])
def test_known_failure_still_wins_when_scores_abstain(gate):
    data = payload("abstained")
    data["gate_facts"] = payload()["gate_facts"]
    if gate == "feasibility":
        data["gate_facts"]["estimated_hours"] = 241
    else:
        data["gate_facts"].update(
            legal_safety_blocker=True, risk_reason="SYNTHETIC known safety blocker"
        )
    assert decide(data).verdict == "NO-GO"


@pytest.mark.parametrize("differentiation,expected", [(2.999, "NO-GO"), (3, "GO"), (4, "GO")])
def test_duplicate_differentiation_boundary(differentiation, expected):
    data = full([4] * 6)
    data["scores"][2]["score"] = differentiation
    data["gate_facts"]["duplicate_product"] = "SYNTHETIC same-core same-user product"
    assert decide(data).verdict == expected


def test_duplicate_unknown_when_differentiation_abstains():
    data = full([4] * 6)
    data["gate_facts"]["duplicate_product"] = "SYNTHETIC duplicate"
    data["scores"][2] = payload("abstained")["scores"][2]
    assert decide(data).gates["duplicate"] == "unknown"


@pytest.mark.parametrize(
    "value,expected", [(2.499, "NO-GO"), (2.5, "PIVOT"), (3.499, "PIVOT"), (3.5, "GO")]
)
def test_threshold_edges_50_70(value, expected):
    assert decide(full([value] * 6)).verdict == expected


@pytest.mark.parametrize("value,expected", [(1.499, "PIVOT"), (1.5, "GO")])
def test_first_five_floor_boundary(value, expected):
    data = full([5] * 6)
    data["scores"][0]["score"] = value
    assert decide(data).verdict == expected


def test_learning_exempt_and_low_total_precedes_floor():
    assert decide(full([5, 5, 5, 5, 5, 0])).verdict == "GO"
    assert decide(full([1, 1, 1, 1, 1, 1])).verdict == "NO-GO"


@pytest.mark.parametrize(
    "confidence,expected", [(0.45714285, "INSUFFICIENT_EVIDENCE"), (0.45714286, "GO")]
)
def test_confidence_either_side_of_point_five(confidence, expected):
    data = full([4] * 6)
    for item in data["scores"]:
        item["confidence"] = confidence
    assert decide(data).verdict == expected


@pytest.mark.parametrize(
    "goal,weights,expected",
    [
        ("startup", [25, 20, 20, 15, 15, 5], 64.5),
        ("portfolio", [15, 15, 15, 25, 10, 20], 70.5),
        ("course_project", [10, 10, 15, 35, 10, 20], 73.0),
    ],
)
def test_all_weight_presets_and_confidence(goal, weights, expected):
    data = full()
    data["profile"]["goal"] = goal
    data["config"]["weights"] = dict(zip(engine.DIMS, weights))
    result = decide(data)
    assert result.score == pytest.approx(expected)
    assert result.confidence == pytest.approx(0.74)


def test_unknown_risk_abstains_and_repeated_runs_deterministic():
    data = full([4] * 6)
    data["gate_facts"]["legal_safety_blocker"] = None
    first = decide(data)
    assert first.verdict == "INSUFFICIENT_EVIDENCE"
    assert all(decide(copy.deepcopy(data)) == first for _ in range(10))


def test_canonical_invalid_evidence_and_duplicate_dimensions_rejected():
    data = full()
    data["scores"][0]["evidence_ids"] = ["card_not_provided#c0"]
    with pytest.raises(ValidationError):
        VerdictRequest.model_validate(data)
    data = full()
    data["scores"][1] = copy.deepcopy(data["scores"][0])
    with pytest.raises(ValidationError):
        VerdictRequest.model_validate(data)


def test_complete_input_has_all_fourteen_sensitivity_runs():
    assert decide(full()).sensitivity.runs == 14


def test_official_70_point_5_example_is_borderline():
    result = decide(full())
    assert result.score == pytest.approx(70.5)
    assert result.stability == "BORDERLINE"


def test_positive_verdict_reason_is_not_insufficient_evidence():
    result = decide(full([4] * 6))
    assert result.verdict == "GO"
    assert "insufficient evidence" not in result.reason.lower()


def test_canonical_whatif_request_is_accepted():
    with TestClient(engine.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/whatif", json=full([3] * 6), headers={"X-Internal-Token": CONFIGURED_TOKEN}
        )
    assert response.status_code == 200, response.text


def test_verdict_requires_internal_authentication():
    with TestClient(engine.app, raise_server_exceptions=False) as client:
        response = client.post("/verdict", json=full())
    assert response.status_code in (401, 403)


def test_thin_abstention_is_actually_computed_by_m11():
    with TestClient(engine.app) as client:
        response = client.post(
            "/verdict", json=payload("abstained"), headers={"X-Internal-Token": CONFIGURED_TOKEN}
        )
    assert response.status_code == 200
    result = VerdictResult.model_validate(response.json())
    assert result.verdict == "INSUFFICIENT_EVIDENCE" and result.score is None
    assert len(result.scores) == 6 and all(item.status == "abstained" for item in result.scores)


def test_profile_request_conversion_accepts_http_model(monkeypatch):
    # Coordinator-approved behavioral replacement: conversion is an implementation choice.
    req = InternalValidateInput(user_id="u_review", idea_text="SYNTHETIC test", profile_version=1)
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/internal/validate",
            json=req.model_dump(mode="json"),
            headers={"Idempotency-Key": "review-conversion", "X-Internal-Token": CONFIGURED_TOKEN},
        )
    assert response.status_code == 202, response.text
    assert response.json()["run_id"] == "run_review"


def test_orchestrator_uses_configured_internal_token(monkeypatch):
    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", CONFIGURED_TOKEN)
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/internal/validate",
            json={"user_id": "u_review", "idea_text": "SYNTHETIC test", "profile_version": 1},
            headers={"Idempotency-Key": "review-key", "X-Internal-Token": CONFIGURED_TOKEN},
        )
    assert response.status_code != 401


def test_orchestrator_valid_http_request_does_not_crash_before_io():
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/internal/validate",
            json={"user_id": "u_review", "idea_text": "SYNTHETIC test", "profile_version": 1},
            headers={"Idempotency-Key": "review-key", "X-Internal-Token": LEGACY_TOKEN},
        )
    assert response.status_code != 500, response.text


def test_sse_checks_ownership_before_streaming(monkeypatch):
    run = "run_review_private"
    monkeypatch.setitem(
        orch.events,
        run,
        [
            {
                "id": 0,
                "event": "done",
                "data": {"private_review_data": "other user"},
                "ts": "2026-12-04T12:00:00Z",
            }
        ],
    )
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.get(
            f"/internal/runs/{run}/events?user_id=u_unrelated",
            headers={"X-Internal-Token": LEGACY_TOKEN},
        )
    assert response.status_code in (403, 404), response.text


def test_sse_ordered_ids_replay_existing_memory(monkeypatch):
    run = "run_review_sse"
    monkeypatch.setitem(
        orch.events,
        run,
        [
            {"id": 0, "event": "run_started", "data": {}, "ts": "2026-12-04T12:00:00Z"},
            {
                "id": 1,
                "event": "done",
                "data": {"state": "completed"},
                "ts": "2026-12-04T12:00:00Z",
            },
        ],
    )
    with TestClient(orch.app) as client:
        response = client.get(
            f"/internal/runs/{run}/events?user_id=u_review",
            headers={"X-Internal-Token": LEGACY_TOKEN, "Last-Event-ID": "0"},
        )
    assert "id: 0" not in response.text and "id: 1" in response.text
    assert '"state":"completed"' in response.text


def test_sse_invalid_replay_id_is_validation_error():
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.get(
            "/internal/runs/run_review/events?user_id=u_review",
            headers={"X-Internal-Token": LEGACY_TOKEN, "Last-Event-ID": "bad"},
        )
    assert response.status_code == 422


def test_orchestrator_readiness_reflects_unavailable_dependencies():
    with TestClient(orch.app) as client:
        response = client.get("/ready")
    assert response.status_code == 503


@pytest.mark.parametrize("dimension", engine.DIMS)
def test_rubric_worked_examples_have_inputs_and_expected_outputs(dimension):
    rubric = yaml.safe_load(Path("rubrics", dimension + ".yaml").read_text())
    assert set(rubric["anchors"]) == set(range(6))
    for score in range(6):
        examples = [
            item
            for item in rubric["examples"]
            if item.get("score", item.get("expected", {}).get("score")) == score
        ]
        assert any(
            item.get("input") and item.get("expected", {}).get("score") == score
            for item in examples
        ), f"{dimension} level {score} is a score label, not a worked example"


def test_agentops_writes_canonical_trace(tmp_path, monkeypatch):
    monkeypatch.setattr(ops, "STORE", tmp_path / "traces.jsonl")
    with TestClient(ops.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/trace", json=trace_payload(), headers={"X-Internal-Token": ops.TOKEN}
        )
    assert response.status_code == 200, response.text
    assert len((tmp_path / "traces.jsonl").read_text().splitlines()) == 1


def test_agentops_configured_token_is_honored(tmp_path, monkeypatch):
    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", CONFIGURED_TOKEN)
    monkeypatch.setattr(ops, "STORE", tmp_path / "traces.jsonl")
    with TestClient(ops.app) as client:
        response = client.get("/metrics", headers={"X-Internal-Token": CONFIGURED_TOKEN})
    assert response.status_code == 200


def test_agentops_existing_jsonl_metrics_and_dedupe(tmp_path, monkeypatch):
    path = tmp_path / "traces.jsonl"
    item = trace_payload()
    path.write_text(json.dumps(item) + "\n", encoding="utf-8")
    monkeypatch.setattr(ops, "STORE", path)
    with TestClient(ops.app) as client:
        headers = {"X-Internal-Token": ops.TOKEN}
        assert client.post("/trace", json=item, headers=headers).json()["duplicate"] is True
        assert client.get("/metrics", headers=headers).json() == {
            "trace_events": 1,
            "runs": 1,
            "model_tokens": 0,
            "model_cost_usd": 0,
        }
        assert len(client.get("/runs/run_review/trace", headers=headers).json()["records"]) == 1
    assert len(path.read_text().splitlines()) == 1


def test_agentops_canonical_validation_rejects_negative_tokens():
    with TestClient(ops.app) as client:
        response = client.post(
            "/trace",
            json=trace_payload() | {"tokens_in": -1},
            headers={"X-Internal-Token": ops.TOKEN},
        )
    assert response.status_code == 422


def test_agentops_readiness_rejects_unwritable_store(tmp_path, monkeypatch):
    parent = tmp_path / "file-not-directory"
    parent.write_text("test-only")
    monkeypatch.setattr(ops, "STORE", parent / "traces.jsonl")
    with TestClient(ops.app) as client:
        response = client.get("/ready")
    assert response.status_code == 503


@pytest.mark.asyncio
async def test_actual_execute_call_sequence_with_test_only_http_doubles(monkeypatch):
    run = record()
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.path.endswith("/verdict"):
            result = engine.decide_canonical(VerdictRequest.model_validate_json(request.content))
            return httpx.Response(200, json=result.model_dump(mode="json"))
        if request.url.path.endswith("/trace"):
            TraceRecord.model_validate_json(request.content)
            return httpx.Response(200, json={"run_id": run.run_id, "step_id": 1})
        return httpx.Response(200, json={})

    original = httpx.AsyncClient
    monkeypatch.setattr(
        orch.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    monkeypatch.setitem(orch.events, run.run_id, [])
    await orch.execute(run, LEGACY_TOKEN)
    assert [(call.method, call.url.path) for call in calls] == [
        ("PATCH", "/internal/runs/run_review"),
        ("POST", "/verdict"),
        ("POST", "/trace"),
        ("PATCH", "/internal/runs/run_review"),
    ]
    assert json.loads(calls[-1].content)["result"]["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert orch.events[run.run_id][-1]["event"] == "done"


@pytest.mark.asyncio
async def test_profile_goal_selects_configured_preset(monkeypatch):
    run = record()
    run.profile.goal = "startup"
    captured = []

    def handler(request):
        if request.url.path == "/verdict":
            req = VerdictRequest.model_validate_json(request.content)
            captured.append(req)
            return httpx.Response(200, json=engine.decide_canonical(req).model_dump(mode="json"))
        return httpx.Response(200, json={})

    original = httpx.AsyncClient
    monkeypatch.setattr(
        orch.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    await orch.execute(run, LEGACY_TOKEN)
    assert captured[0].config.weights == dict(zip(engine.DIMS, [25, 20, 20, 15, 15, 5]))


@pytest.mark.asyncio
async def test_retry_is_bounded_two_attempts():
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        raise httpx.ReadTimeout("synthetic timeout", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.ReadTimeout):
            await orch.call(client, "GET", "http://review-only/ready")
    assert count == 2


@pytest.mark.asyncio
async def test_infrastructure_failure_is_not_completed_ie(monkeypatch):
    run = record()
    patches = []

    def handler(request):
        if request.url.path == "/verdict":
            raise httpx.ConnectError("synthetic unreachable M11", request=request)
        if request.method == "PATCH":
            patches.append(json.loads(request.content))
        return httpx.Response(200, json={})

    original = httpx.AsyncClient
    monkeypatch.setattr(
        orch.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    monkeypatch.setitem(orch.events, run.run_id, [])
    await orch.execute(run, LEGACY_TOKEN)
    assert patches[-1]["state"] == "failed" and patches[-1]["result"] is None
    assert orch.events[run.run_id][-1]["event"] == "error"


@pytest.mark.asyncio
async def test_idempotent_replay_does_not_schedule_finished_run(monkeypatch):
    run = record()
    run = RunRecord.model_validate(
        run.model_dump() | {"state": "completed", "result": verdict_for(run)}
    )
    original = httpx.AsyncClient
    monkeypatch.setattr(
        orch.httpx,
        "AsyncClient",
        lambda **kwargs: original(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=run.model_dump(mode="json"))
            ),
            **kwargs,
        ),
    )
    executions = []

    async def observed_execute(*args):
        executions.append(args)

    monkeypatch.setattr(orch, "execute", observed_execute)
    monkeypatch.setattr(orch, "tasks", {})
    # Direct-call canonical subclass bypasses the separately-proven HTTP conversion crash only.
    req = RunCreateRequest(
        user_id=run.user_id, idea_text=run.idea_text, profile_version=run.profile.profile_version
    )
    result = await orch.validate(
        req, idempotency_key="review-replay", x_internal_token=LEGACY_TOKEN
    )
    await asyncio.sleep(0)
    assert not executions and result.state == "completed"


@pytest.mark.asyncio
async def test_non_idempotent_patch_is_not_blindly_retried():
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("test-only lost mutation acknowledgement", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.ReadTimeout):
            await orch.call(
                client,
                "PATCH",
                "http://review-only/internal/runs/run_review",
                json={"expected_state": "queued", "state": "running"},
            )
    assert calls == 1, (
        "Retry only safe/idempotent operations, or reconcile applied transition before retry"
    )


@pytest.mark.asyncio
async def test_upstream_not_found_is_preserved_as_canonical_http_error(monkeypatch):
    original = httpx.AsyncClient
    monkeypatch.setattr(
        orch.httpx,
        "AsyncClient",
        lambda **kwargs: original(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    404,
                    json={
                        "error": {
                            "code": "run_missing",
                            "message": "Run not found",
                            "retryable": False,
                        }
                    },
                )
            ),
            **kwargs,
        ),
    )
    with TestClient(orch.app, raise_server_exceptions=False) as client:
        response = client.get(
            "/internal/runs/run_missing?user_id=u_review",
            headers={"X-Internal-Token": LEGACY_TOKEN},
        )
    assert response.status_code == 404 and response.json()["error"]["code"] == "run_missing"
