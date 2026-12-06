"""Synthetic provider transport; never exercises a live account or training labels."""
import json

import pytest

from schemas import HostedGenerateRequest, HostedMessage
from services.common.http import ServiceError
from services.tools import app as tools
from services.tools import hosted, security


@pytest.fixture
def configured(monkeypatch, tmp_path):
    monkeypatch.setattr(tools, "STORE", tmp_path / "tools.db")
    monkeypatch.setattr(tools, "flush_traces", lambda: None)
    monkeypatch.setenv("M5_HOSTED_PROVIDER", "groq")
    monkeypatch.setenv("M5_HOSTED_ENABLED", "1")
    monkeypatch.setenv("M5_FREE_TIER_CONFIRMED", "1")
    monkeypatch.setenv("M5_HOSTED_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setenv("GROQ_API_KEY", "test-only-not-a-real-key")
    return HostedGenerateRequest(run_id="groq_test", messages=[
        HostedMessage(role="system", content="Return JSON only"),
        HostedMessage(role="user", content="Synthetic fixture")])


def test_groq_transport_usage_and_cache(configured, monkeypatch):
    calls = []
    def request(url, headers, body, **kwargs):
        assert url == "https://api.groq.com/openai/v1/chat/completions"
        assert headers["Authorization"].startswith("Bearer ")
        assert json.loads(body)["response_format"] == {"type": "json_object"}
        calls.append(url)
        return 200, {}, json.dumps({"choices": [{"message": {"content": '{"ok":true}'}}],
                                   "usage": {"prompt_tokens": 8, "completion_tokens": 4}}).encode()
    monkeypatch.setattr(security, "request", request)
    result = hosted.generate(configured)
    assert (result.tokens_in, result.tokens_out, result.cost_usd) == (8, 4, None)
    assert hosted.generate(configured).cache_hit and len(calls) == 1


def test_entitlement_fail_closed(configured, monkeypatch):
    monkeypatch.setenv("M5_FREE_TIER_CONFIRMED", "0")
    monkeypatch.setattr(security, "request", lambda *a, **k: pytest.fail("unauthorized egress"))
    with pytest.raises(ServiceError, match="approved"):
        hosted.generate(configured)


def test_invalid_json_rejected(configured, monkeypatch):
    monkeypatch.setattr(security, "request", lambda *a, **k: (200, {},
        b'{"choices":[{"message":{"content":"not json"}}]}'))
    with pytest.raises(ServiceError) as exc:
        hosted.generate(configured)
    assert exc.value.code == "invalid_provider_response"


def test_provider_rejection_records_only_safe_identity(configured, monkeypatch):
    import sqlite3

    monkeypatch.setattr(security, "request", lambda *a, **k: (
        400, {}, b'{"error":{"code":"json_validate_failed","message":"secret prompt text"}}'
    ))
    with pytest.raises(ServiceError) as exc:
        hosted.generate(configured)
    assert exc.value.code == "provider_rejected"
    with sqlite3.connect(tools.STORE) as db:
        trace = json.loads(db.execute("SELECT data FROM outbox WHERE key=?", (
            "hosted:groq_test:1",)).fetchone()[0])
    assert trace["error"] == {
        "code": "provider_rejected", "status": 400,
        "provider_code": "json_validate_failed",
    }
    assert "secret prompt text" not in json.dumps(trace)


def test_fixed_groq_destination():
    assert security.validate_url("https://api.groq.com/openai/v1/chat/completions")[0] == "api.groq.com"
    with pytest.raises(ServiceError):
        security.validate_url("https://api.groq.com/arbitrary")


def test_actual_budget_reservation_caps_repeated_work(configured, monkeypatch):
    monkeypatch.setenv('M5_HOSTED_MAX_CALLS_PER_RUN', '1')
    assert hosted._reserve(configured.run_id, 600)[0] == 1
    with pytest.raises(ServiceError) as exc:
        hosted._reserve(configured.run_id, 600)
    assert exc.value.code == 'hosted_budget_exhausted'


def test_successful_usage_reconciles_six_calls(configured, monkeypatch):
    import sqlite3

    def request(url, headers, body, **kwargs):
        return 200, {}, json.dumps({
            "choices": [{"message": {"content": '{"status":"abstained"}'}}],
            "usage": {"prompt_tokens": 50, "completion_tokens": 20},
        }).encode()

    monkeypatch.setattr(security, "request", request)
    for index in range(6):
        item = configured.model_copy(update={"messages": [
            HostedMessage(role="system", content="Return JSON only"),
            HostedMessage(role="user", content=f"Synthetic fixture {index}"),
        ]})
        assert hosted.generate(item).tokens_in == 50
    with sqlite3.connect(tools.STORE) as db:
        assert db.execute("SELECT calls,reserved_tokens FROM hosted_budget").fetchone() == (6, 420)
        assert db.execute("SELECT tokens_minute FROM hosted_global").fetchone()[0] == 420


def test_parallel_run_reservations_have_unique_steps(configured):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: hosted._reserve(configured.run_id, 600)[0], range(6)))
    assert sorted(results) == [1, 2, 3, 4, 5, 6]
