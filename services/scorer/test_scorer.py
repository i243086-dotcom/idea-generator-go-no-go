"""Synthetic model responses only; no real inference or retrieval-quality claim."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from services.scorer.app import create_app
from services.scorer.contracts import ScoreRequest, parse_result
from services.scorer.core import Generation, LlamaBackend, Scorer, prompt
from services.scorer.m5 import M5Backend


def request() -> ScoreRequest:
    fixture = json.loads(Path("tests/schemas/fixtures/complete.json").read_text())
    return ScoreRequest(
        run_id="test",
        idea_id="test",
        version=1,
        idea_text="TEST ONLY",
        profile=fixture["profile"],
        dimension="demand_pain",
        rubric_version="r1",
        evidence=fixture["gate_facts"]["evidence"],
    )


def valid() -> str:
    return json.dumps(
        {
            "status": "scored",
            "dimension": "demand_pain",
            "score": 3,
            "confidence": 0.5,
            "evidence_ids": [request().evidence[0].evidence_id],
            "features": {},
            "reason": "Synthetic test",
            "rubric_version": "r1",
            "model": "test",
        }
    )


class Fake:
    def __init__(self, outputs: list[str], available: bool = True):
        self.outputs, self.calls, self.available = outputs, 0, available

    def ready(self) -> bool:
        return self.available

    def generate(self, messages: list[dict[str, str]], *, run_id: str | None = None) -> Generation:
        text = self.outputs[min(self.calls, len(self.outputs) - 1)]
        self.calls += 1
        return Generation(text, "fixture-only", 10, 5)


@pytest.mark.parametrize(
    "change",
    [
        {"score": 6},
        {"score": True},
        {"confidence": -1},
        {"dimension": "risk"},
        {"rubric_version": "wrong"},
        {"evidence_ids": ["unknown#c1"]},
        {"features": {"invented": 5}},
        {"verdict": "GO"},
    ],
)
def test_reject_unsupported_output(change: dict[str, object]) -> None:
    data = json.loads(valid())
    data.update(change)
    with pytest.raises(ValueError):
        parse_result(json.dumps(data), request())


def test_missing_model_feature_echo_uses_trusted_computed_features() -> None:
    req = request()
    req.features = {"independent_source_groups": 3}
    result = parse_result(valid(), req)
    assert result.features == req.features
    invented = json.loads(valid())
    invented["features"] = {"invented": 5}
    with pytest.raises(ValueError, match="features"):
        parse_result(json.dumps(invented), req)


def test_one_retry_then_valid() -> None:
    backend = Fake(["invalid", valid()])
    records: list[dict[str, object]] = []
    result = Scorer(backend, Path("rubrics"), record=records.append).score(request())
    assert result.status == "scored" and result.model == "fixture-only"
    assert backend.calls == 2 and len(records) == 2
    assert records[0]["error"] and records[1]["tokens_in"] == 10


def test_fallback_and_exhaustion() -> None:
    local, fallback = Fake(["bad"]), Fake([valid()])
    scorer = Scorer(local, Path("rubrics"), fallback, record=lambda _: None)
    assert scorer.score(request()).status == "scored"
    assert local.calls == 2 and fallback.calls == 1
    assert (
        Scorer(Fake(["bad"]), Path("rubrics"), Fake(["bad"])).score(request()).status == "abstained"
    )


def test_no_evidence_never_calls_model() -> None:
    req, backend = request(), Fake([valid()])
    req.evidence = []
    assert Scorer(backend, Path("rubrics")).score(req).status == "abstained"
    assert backend.calls == 0


@pytest.mark.parametrize("credential,expected", [(None, 401), ("bad", 401), ("s" * 32, 200)])
def test_http_auth_and_schema(credential: str | None, expected: int) -> None:
    client = TestClient(create_app(Scorer(Fake([valid()]), Path("rubrics")), "s" * 32))
    headers = {"X-Internal-Token": credential} if credential else {}
    assert (
        client.post("/score", json=request().model_dump(mode="json"), headers=headers).status_code
        == expected
    )


def test_readiness_and_missing_artifact(tmp_path: Path) -> None:
    backend = LlamaBackend(tmp_path / "missing.json")
    assert not backend.ready()
    client = TestClient(create_app(Scorer(backend, Path("rubrics")), "s" * 32))
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 503


def test_prompt_removes_identity_and_rejects_rubric() -> None:
    req = request()
    messages = prompt(req, Path("rubrics"))
    assert sum(len(item["content"].encode()) for item in messages) < 3500
    assert "user_id" not in messages[1]["content"]
    req.rubric_version = "unknown"
    with pytest.raises(ValueError):
        prompt(req, Path("rubrics"))


@pytest.mark.parametrize(
    "url", ["https://provider.example/", "http://external.example/", "http://m5/path?key=x"]
)
def test_m5_rejects_external_or_secret_urls(url: str) -> None:
    with pytest.raises(ValueError):
        M5Backend(url, "s" * 32, approved=True)


def test_m5_adapter_native_request_and_failure() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["X-Internal-Token"] == "s" * 32
        assert json.loads(req.content)["max_output_tokens"] == 768
        return httpx.Response(200, json={"text": valid(), "model": "test-hosted"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    fallback = M5Backend("http://tools/review-test-only", "s" * 32, approved=True, client=client)
    local = Fake(["bad"])
    assert Scorer(local, Path("rubrics"), fallback).score(request()).model == "test-hosted"
    with pytest.raises(ValueError):
        M5Backend("http://tools/unapproved", "s" * 32)


def test_m5_budget_rejection_has_safe_trace_code() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(
        429, json={"error": {"code": "hosted_global_limit", "message": "private text"}},
    )))
    records: list[dict[str, object]] = []
    fallback = M5Backend("http://tools/hosted/generate", "s" * 32, approved=True, client=client)
    result = Scorer(Fake(["bad"]), Path("rubrics"), fallback, record=records.append).score(request())
    assert result.status == "abstained"
    assert records[-1]["error"] == "m5_hosted_global_limit"
    assert "private text" not in json.dumps(records)


def test_native_http_process_without_artifact() -> None:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    token = secrets.token_hex(32)
    env = os.environ.copy()
    env.update(INTERNAL_SERVICE_TOKEN=token, SCORER_MANIFEST=".runtime/intentionally-absent.json")
    env.pop("M5_SCORING_CONTRACT_APPROVED", None)
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "services.scorer.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", timeout=2, trust_env=False
        ) as client:
            deadline = time.monotonic() + 15
            while True:
                try:
                    if client.get("/health").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                assert time.monotonic() < deadline and process.poll() is None
                time.sleep(0.1)
            assert client.get("/ready").status_code == 503
            body = request().model_dump(mode="json")
            assert client.post("/score", json=body).status_code == 401
            body["evidence"] = []
            response = client.post("/score", json=body, headers={"X-Internal-Token": token})
            assert response.status_code == 200 and response.json()["status"] == "abstained"
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.mark.parametrize(
    "usage", [{"tokens_in": -1}, {"tokens_out": True}, {"cost_usd": float("nan")}]
)
def test_invalid_usage_is_not_reported_as_measured(usage: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        Generation("{}", "fixture", **usage)


def test_abstention_preserves_null_model_and_trusted_features() -> None:
    req = request()
    req.features = {"independent_source_groups": 3}

    response = {
        "status": "abstained",
        "dimension": "demand_pain",
        "score": None,
        "confidence": None,
        "evidence_ids": [],
        "missing_evidence": ["Costly workaround evidence missing"],
        "features": {},
        "reason": "Insufficient supporting evidence",
        "rubric_version": "r1",
        "model": None,
    }

    backend = Fake([json.dumps(response)])

    result = Scorer(
        backend,
        Path("rubrics"),
        record=lambda _: None,
    ).score(req)

    assert result.status == "abstained"
    assert result.model is None
    assert result.features == req.features
    assert backend.calls == 1
