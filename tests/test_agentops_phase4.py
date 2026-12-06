"""Controlled Phase4 telemetry, registry, drift, fault and replay regressions."""

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from eval.agentops.__main__ import evaluate, replay
from services.agentops import app as module
from services.agentops.analysis import DriftInput, aggregate, drift
from services.agentops.registry import registry


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(module, "STORE", tmp_path / "traces.jsonl")
    monkeypatch.setattr(module, "TOKEN", "fixture-only-" + "t" * 32)
    return TestClient(module.app)


def headers() -> dict[str, str]:
    return {"X-Internal-Token": "fixture-only-" + "t" * 32}


@pytest.mark.parametrize("route", ["/registry", "/dashboard/data", "/runs/fixture/trace"])
def test_new_endpoints_authenticated(client: TestClient, route: str) -> None:
    assert client.get(route).status_code == 401
    assert client.get(route, headers={"X-Internal-Token": "wrong"}).status_code == 401
    assert client.get(route, headers=headers()).status_code == 200


def test_unknown_usage_not_fabricated() -> None:
    report = asyncio.run(evaluate())
    report.traces[0].tokens_in = None
    report.traces[0].cost_usd = None
    data = aggregate(report.traces)
    assert data["cost_usd"] is None and data["tokens_in"] is None
    assert data["unknown_cost_events"] == 1
    assert data["retries"] == 1 and data["blocked_injections"] == 1


def test_registry_content_identity() -> None:
    data = registry()
    assert len(data["entries"]) == 9
    assert all(len(item["sha256"]) == 64 for item in data["entries"])


def test_controlled_faults_and_report_restart(client: TestClient) -> None:
    report = asyncio.run(evaluate())
    assert all(report.scenarios.values())
    assert (
        client.post("/reports/evaluation", json=report.model_dump(mode="json")).status_code == 401
    )
    assert (
        client.post(
            "/reports/evaluation", headers=headers(), json=report.model_dump(mode="json")
        ).status_code
        == 200
    )
    for record in report.traces:
        assert (
            client.post(
                "/trace", headers=headers(), json=record.model_dump(mode="json")
            ).status_code
            == 200
        )
    # A new client loads persisted reports/traces, independent of the previous client's memory.
    restarted = TestClient(module.app)
    data = restarted.get("/dashboard/data", headers=headers()).json()
    assert data["evaluation"]["provenance"] == "controlled_test_fixture"
    assert data["evaluation"]["release_baseline"] is False
    assert data["metrics"]["trace_events"] == 4
    assert data["metrics"]["blocked_injections"] == 1
    assert restarted.get("/dashboard").status_code == 200


def test_replay_rejects_duplicate_steps(tmp_path: Path) -> None:
    report = asyncio.run(evaluate())
    path = tmp_path / "traces.jsonl"
    path.write_text("\n".join(row.model_dump_json() for row in report.traces), encoding="utf-8")
    assert replay(path)["records"] == 4
    path.write_text(path.read_text() + "\n" + report.traces[0].model_dump_json(), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        replay(path)


def test_drift_unknown_dates_and_missing_niches(client: TestClient) -> None:
    payload = {
        "provenance": "controlled_test_fixture",
        "corpus_version": "fixture-p4-only",
        "as_of": "2026-12-06T10:00:00Z",
        "expected_niches": ["education", "accessibility"],
        "cards": [
            {
                "id": "fixture-card",
                "name": "Fixture",
                "summary": "Test only",
                "problem": "Test",
                "customer": "Test",
                "niche_tags": ["education"],
                "stage": "test",
                "funding_usd": None,
                "source": "fixture",
                "url": "https://example.invalid/fixture",
                "published_at": None,
                "fetched_at": "2026-12-06T09:00:00Z",
                "text": "CONTROLLED TEST ONLY",
            }
        ],
    }
    result = client.post("/reports/drift", headers=headers(), json=payload)
    assert result.status_code == 200
    data = result.json()
    assert data["fresh_fraction_known_dates"] is None
    assert data["publication_unknown"] == 1 and data["niche_coverage"] == 0.5
    assert data["missing_niches"] == ["accessibility"] and data["verdict_count"] == 0
    payload["cards"] *= 2
    with pytest.raises(ValidationError, match="duplicate"):
        DriftInput.model_validate(payload)


def test_empty_drift_denominators() -> None:
    result = drift(
        DriftInput(
            provenance="controlled_test_fixture",
            corpus_version="empty",
            as_of="2026-12-06T10:00:00Z",
            cards=[],
        )
    )
    assert result["niche_coverage"] is None and result["fresh_fraction_known_dates"] is None
    assert result["verdict_distribution"] == {}


def test_no_dashboard_data_in_static_shell(client: TestClient) -> None:
    html = client.get("/dashboard").text
    assert "localStorage" not in html and "innerHTML" not in html
    assert "memory only" in html
    assert json.loads(client.get("/dashboard/data", headers=headers()).text)["evaluation"] is None
