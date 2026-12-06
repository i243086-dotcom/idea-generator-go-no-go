"""Canonical HTTP doubles for isolated state-machine tests; native integration is separate."""
import asyncio
import importlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from filelock import FileLock

from schemas import (
    ErrorDetail,
    InternalValidateInput,
    RunPatch,
    RunRecord,
    TraceRecord,
    VerdictRequest,
)
from services.orchestrator.journal import Journal

orch = importlib.import_module("services.orchestrator.app")
engine = importlib.import_module("services.verdict.app")
SECRET = "synthetic-orchestration-test-" + "x" * 32


def sample_run():
    profile = json.loads(Path("tests/schemas/fixtures/complete.json").read_text())["profile"]
    return RunRecord(run_id="run_unit", user_id=profile["user_id"], idea_id="idea_unit", version=1,
        idea_text="SYNTHETIC state-machine fixture", title="Synthetic", profile=profile,
        state="queued", created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))


@pytest.mark.asyncio
async def test_applied_revision_reruns_six_scores_and_real_m11(backend, monkeypatch):
    from schemas import DimensionAbstention, ValidationBatchRequest
    from services.validators import app as validators
    monkeypatch.setattr(orch, "KB_URL", "")
    monkeypatch.setattr(orch, "VALIDATORS_URL", "http://validators")
    monkeypatch.setattr(validators, "TOKEN", SECRET)
    original = backend.handle
    scored = []
    async def dispatch(request):
        if request.url.path == "/validate":
            batch = await validators.validate(ValidationBatchRequest.model_validate_json(request.content))
            return httpx.Response(200, json=batch.model_dump(mode="json"))
        if request.url.path == "/score":
            from services.scorer.contracts import ScoreRequest
            payload = ScoreRequest.model_validate_json(request.content)
            scored.append((payload.version, payload.dimension, payload.idea_text))
            result = DimensionAbstention(dimension=payload.dimension, rubric_version="r1",
                reason="Synthetic transport fixture: no model", missing_evidence=["Fixture only"])
            return httpx.Response(200, json=result.model_dump(mode="json"))
        return original(request)
    backend.handle = dispatch
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "completed" and backend.run.result.version == 1
    backend.run = sample_run().model_copy(update={"run_id": "run_revised", "version": 2,
        "idea_text": "Changed customer and project scope"})
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "completed" and backend.run.result.version == 2
    assert len([s for s in scored if s[0] == 1]) == 6
    assert len([s for s in scored if s[0] == 2]) == 6
    assert all(s[2] == "Changed customer and project scope" for s in scored if s[0] == 2)


class Backend:
    def __init__(self):
        self.run = sample_run()
        self.calls = []
        self.traces = {}
        self.fail_verdict = False
        self.fail_trace = False
        self.profile_offline = False
        self.lose_patch_ack = False
        self.patch_count = 0

    def handle(self, request):
        self.calls.append(request)
        path = request.url.path
        if request.headers.get("X-Internal-Token") != SECRET:
            return httpx.Response(401, json={"error": {"code": "bad_auth", "message": "Unauthenticated", "retryable": False}})
        if request.url.host == "profile" and self.profile_offline:
            raise httpx.ConnectError("synthetic profile outage", request=request)
        if path == "/ready":
            return httpx.Response(200, json={"status": "ready"})
        if path == "/internal/recovery/runs":
            records = [self.run.model_dump(mode="json")] if self.run.state in {"queued", "running"} else []
            return httpx.Response(200, json={"records": records, "next_cursor": None})
        if path == "/internal/runs":
            body = InternalValidateInput.model_validate_json(request.content)
            assert body.user_id == self.run.user_id
            assert request.headers.get("Idempotency-Key")
            return httpx.Response(201, json=self.run.model_dump(mode="json"))
        if path.startswith("/internal/runs/"):
            if request.url.params.get("user_id") != self.run.user_id or path.rsplit("/", 1)[-1] != self.run.run_id:
                return httpx.Response(404, json={"error": {"code": "run_missing", "message": "Run not found", "retryable": False}})
            if request.method == "PATCH":
                self.patch_count += 1
                patch = RunPatch.model_validate_json(request.content)
                assert patch.expected_state == self.run.state
                self.run = RunRecord.model_validate(self.run.model_dump() | {
                    "state": patch.state, "result": patch.result, "error": patch.error,
                    "updated_at": datetime.now(timezone.utc)})
                if self.lose_patch_ack:
                    self.lose_patch_ack = False
                    raise httpx.ReadTimeout("synthetic acknowledgement lost after commit", request=request)
            return httpx.Response(200, json=self.run.model_dump(mode="json"))
        if path == "/verdict":
            if self.fail_verdict:
                raise httpx.ConnectError("synthetic verdict outage", request=request)
            req = VerdictRequest.model_validate_json(request.content)
            assert all(s.status == "abstained" for s in req.scores)
            return httpx.Response(200, json=engine.decide_canonical(req).model_dump(mode="json"))
        if path == "/trace":
            if self.fail_trace:
                raise httpx.ConnectError("synthetic trace outage", request=request)
            trace = TraceRecord.model_validate_json(request.content)
            key = (trace.run_id, trace.step_id)
            if key in self.traces:
                assert self.traces[key] == trace
            self.traces[key] = trace
            return httpx.Response(200, json={"run_id": trace.run_id, "step_id": trace.step_id})
        raise AssertionError("Unexpected test-only service request " + path)


@pytest.fixture
def backend(monkeypatch, tmp_path):
    state = Backend()
    monkeypatch.setattr(orch, "INTERNAL_TOKEN", SECRET)
    monkeypatch.setattr(orch, "STORE", tmp_path / "state.sqlite3")
    monkeypatch.setattr(orch, "PROFILE_URL", "http://profile")
    monkeypatch.setattr(orch, "VERDICT_URL", "http://verdict")
    monkeypatch.setattr(orch, "AGENTOPS_URL", "http://agentops")
    monkeypatch.setattr(orch, "events", defaultdict(list))
    monkeypatch.setattr(orch, "tasks", {})
    original = httpx.AsyncClient

    def factory(**kwargs):
        kwargs.setdefault("transport", httpx.MockTransport(state.handle))
        return original(**kwargs)

    monkeypatch.setattr(orch.httpx, "AsyncClient", factory)
    return state


@pytest.mark.asyncio
async def test_real_engine_invocation_canonical_transitions_and_persisted_replay(backend):
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "completed"
    assert backend.run.result.verdict == "INSUFFICIENT_EVIDENCE"
    assert backend.run.result.score is None
    assert backend.patch_count == 2
    assert len(backend.traces) == 1
    assert [(r.method, r.url.path) for r in backend.calls] == [
        ("PATCH", "/internal/runs/run_unit"), ("POST", "/verdict"),
        ("POST", "/trace"), ("PATCH", "/internal/runs/run_unit")]
    restarted_journal = Journal(orch.STORE)
    assert [e.event for e in restarted_journal.events("run_unit", -1)] == [
        "run_started", "validation_started", "verdict_ready", "done"]
    await orch.execute(backend.run, SECRET)
    assert backend.patch_count == 2 and len(backend.traces) == 1
    trace = backend.traces[("run_unit", 1)]
    assert trace.latency_ms > 0 and trace.tokens_in == trace.tokens_out == 0


@pytest.mark.asyncio
async def test_ambiguous_transition_reconciles_without_repeating_committed_patch(backend):
    backend.lose_patch_ack = True
    async with orch.client(SECRET) as client:
        result = await orch.transition(client, backend.run, RunPatch(expected_state="queued", state="running"))
    assert result.state == "running" and backend.patch_count == 1
    assert [r.method for r in backend.calls] == ["PATCH", "GET"]


@pytest.mark.asyncio
async def test_failure_is_persisted_and_outbox_retries_trace_after_restart(backend):
    backend.fail_verdict = backend.fail_trace = True
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "failed" and backend.run.result is None
    job = Journal(orch.STORE).get("run_unit")
    assert job.stage == "failed_trace_pending" and job.error
    assert job.trace.latency_ms > 0
    backend.fail_trace = False
    await orch.execute(backend.run, SECRET)
    assert Journal(orch.STORE).get("run_unit").stage == "done"
    assert ("run_unit", 2) in backend.traces


@pytest.mark.asyncio
async def test_failure_record_is_retained_until_m2_recovers(backend):
    orch.journal().admit(backend.run)
    backend.profile_offline = True
    async with orch.client(SECRET) as client:
        await orch.persist_failure(client, backend.run, ErrorDetail(code="test_outage", message="Synthetic outage", retryable=True), 5)
    assert Journal(orch.STORE).get("run_unit").error.code == "test_outage"
    backend.profile_offline = False
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "failed" and backend.run.error.code == "test_outage"


@pytest.mark.asyncio
async def test_recover_queued_gap_and_explicitly_fail_abandoned_running(backend):
    async with orch.client(SECRET) as client:
        await orch.recover(client)
    assert Journal(orch.STORE).get("run_unit").stage == "queued"
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "completed"
    second = sample_run().model_copy(update={"run_id": "run_abandoned", "state": "running"})
    backend.run = second
    async with orch.client(SECRET) as client:
        await orch.recover(client)
    await orch.execute(second, SECRET)
    assert backend.run.state == "failed" and backend.run.error.code == "abandoned_run"


def test_auth_conversion_ownership_cursor_and_durable_sse(backend):
    client = TestClient(orch.app)  # Route unit test: no background lifespan or real services.
    headers = {"X-Internal-Token": SECRET}
    body = {"user_id": backend.run.user_id, "idea_text": backend.run.idea_text, "profile_version": 1}
    assert client.post("/internal/validate", json=body, headers={"Idempotency-Key": "unit"}).status_code == 401
    response = client.post("/internal/validate", json=body, headers=headers | {"Idempotency-Key": "unit"})
    assert response.status_code == 202
    asyncio.run(orch.execute(backend.run, SECRET))
    before = len(backend.calls)
    replay = client.post("/internal/validate", json=body, headers=headers | {"Idempotency-Key": "unit"})
    assert replay.json()["state"] == "completed"
    assert len(backend.calls) == before + 1  # M2 idempotent lookup, no second execution.
    path = f"/internal/runs/run_unit/events?user_id={backend.run.user_id}"
    response = client.get(path, headers=headers | {"Last-Event-ID": "1"})
    assert response.status_code == 200
    assert "id: 0" not in response.text and "id: 2" in response.text and "id: 3" in response.text
    assert client.get(path.replace(backend.run.user_id, "u_other"), headers=headers).status_code == 404
    assert client.get(path, headers=headers | {"Last-Event-ID": "bad"}).status_code == 422
    assert client.get("/internal/runs/run_missing?user_id=" + backend.run.user_id, headers=headers).json()["error"]["code"] == "run_missing"
    client.close()


@pytest.mark.asyncio
async def test_supervisor_recovers_persistent_queue_and_excludes_other_leader(backend):
    orch.journal().ready()
    with FileLock(str(orch.STORE) + ".leader.lock", timeout=0):
        worker = asyncio.create_task(orch.supervise())
        await asyncio.sleep(0.15)
        assert not backend.calls
    try:
        for _ in range(40):
            if backend.run.state == "completed":
                break
            await asyncio.sleep(0.05)
        assert backend.run.state == "completed"
        assert sum(r.url.path == "/verdict" for r in backend.calls) == 1
    finally:
        worker.cancel()
        with pytest.raises(asyncio.CancelledError):
            await worker


def test_readiness_requires_actual_dependencies(backend):
    client = TestClient(orch.app)
    assert client.get("/ready").status_code == 200
    backend.profile_offline = True
    assert client.get("/ready").status_code == 503
    assert client.get("/health").status_code == 200
    client.close()


@pytest.mark.asyncio
async def test_phase2_empty_retrieval_bounded_scout_and_durable_replay(backend, monkeypatch):
    """HTTP doubles test orchestration decisions; deployment evidence uses real services."""
    from schemas import SearchResponse
    from services.orchestrator.retrieval import retrieve

    monkeypatch.setattr(orch, "KB_URL", "http://kb")
    monkeypatch.setattr(orch, "SCOUTS_URL", "http://scouts")
    original = backend.handle
    counts = defaultdict(int)

    def handle(request):
        assert request.headers["X-Internal-Token"] == SECRET
        if request.url.host == "kb":
            counts["search"] += 1
            body = json.loads(request.content)
            assert body["top_k"] == 8
            result = SearchResponse.model_validate({
                "query": body["query"], "mode": "hybrid_rerank", "results": [],
                "corpus": {"corpus_version": "synthetic-v1", "unique_cards": 0,
                    "chunks": 0, "source_counts": {}, "missing_publication_dates": 0,
                    "stale_cards": 0, "latest_fetched_at": None, "niche_counts": {}},
                "cache_hit": False, "latency_ms": 1, "embedding_version": "test-only",
                "reranker_version": "test-only", "insufficient_reason": "Synthetic empty corpus"})
            return httpx.Response(200, json=result.model_dump(mode="json"))
        if request.url.host == "scouts":
            counts["scout"] += 1
            body = json.loads(request.content)
            assert body["limit"] == 5 and body["source"] == "github"
            return httpx.Response(200, json={"source": "github", "cards": [],
                "next_cursor": None, "rejected": 0, "errors": [],
                "fetched": 0, "checkpoint_id": "synthetic_checkpoint"})
        return original(request)

    monkeypatch.setattr(backend, "handle", handle)
    async with orch.client(SECRET) as client:
        result = await retrieve(client, backend.run, orch.KB_URL, orch.SCOUTS_URL)
        assert not result.results
        # A new Journal instance reads durable checkpoints, not in-memory cached responses.
        assert Journal(orch.STORE).retrieval(backend.run.run_id) == result
        again = await retrieve(client, backend.run, orch.KB_URL, orch.SCOUTS_URL)
        assert again == result
    assert counts == {"search": 1, "scout": 1}
    assert {key[1] for key in backend.traces} == {10, 11, 13}


@pytest.mark.asyncio
async def test_phase2_kb_outage_fails_run_and_retains_error_trace(backend, monkeypatch):
    monkeypatch.setattr(orch, "KB_URL", "http://kb")
    original = backend.handle

    def handle(request):
        if request.url.host == "kb":
            raise httpx.ConnectError("Synthetic KB outage", request=request)
        return original(request)

    monkeypatch.setattr(backend, "handle", handle)
    await orch.execute(backend.run, SECRET)
    assert backend.run.state == "failed" and backend.run.result is None
    assert not any(request.url.path == "/verdict" for request in backend.calls)
    assert backend.traces[(backend.run.run_id, 10)].error is not None
