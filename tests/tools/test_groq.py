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


def test_fixed_groq_destination():
    assert security.validate_url("https://api.groq.com/openai/v1/chat/completions")[0] == "api.groq.com"
    with pytest.raises(ServiceError):
        security.validate_url("https://api.groq.com/arbitrary")


def test_actual_budget_reservation_caps_repeated_work(configured, monkeypatch):
    monkeypatch.setenv('M5_HOSTED_MAX_CALLS_PER_RUN', '1')
    assert hosted._reserve(configured.run_id, 600) == 1
    with pytest.raises(ServiceError) as exc:
        hosted._reserve(configured.run_id, 600)
    assert exc.value.code == 'hosted_budget_exhausted'
