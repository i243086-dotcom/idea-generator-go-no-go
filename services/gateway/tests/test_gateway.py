"""Isolated gateway HTTP-contract tests. MockTransport is test-only, never production."""
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from services.gateway.app import create_app
from services.gateway.config import Settings

TOKEN = "test-only-internal-credential-32chars"
PROFILE = json.loads(Path("tests/schemas/fixtures/complete.json").read_text())["profile"]
SETTINGS = Settings(profile_url="http://profile:8000", orchestrator_url="http://orchestrator:8000", internal_service_token=TOKEN)


def run_record(user_id=PROFILE["user_id"]):
    profile = PROFILE | {"user_id": user_id}
    return dict(run_id="run_test", idea_id="idea_test", user_id=user_id, version=1, state="queued", title="Test", idea_text="Test-only idea", profile=profile, result=None, error=None, created_at=datetime.now(timezone.utc).isoformat(), updated_at=datetime.now(timezone.utc).isoformat())


@pytest.fixture
def harness():
    calls = []
    def handler(request):
        calls.append(request)
        assert request.headers["X-Internal-Token"] == TOKEN
        assert "Authorization" not in request.headers
        path = request.url.path
        if path.endswith("/auth/verify"):
            return httpx.Response(200, json={"user_id": PROFILE["user_id"]})
        if path.endswith("/auth/register"):
            return httpx.Response(201, json={"user_id": PROFILE["user_id"]})
        if path.endswith("/auth/login"):
            return httpx.Response(200, json={"access_token": "test-only-bearer", "token_type": "bearer", "expires_in": 3600})
        if "/profiles/" in path:
            return httpx.Response(200, json=PROFILE, headers={"X-Cache": "HIT"})
        if path == "/internal/validate":
            return httpx.Response(202, json={"run_id": "run_test", "idea_id": "idea_test", "version": 1, "state": "queued"})
        if path.endswith("/events"):
            return httpx.Response(200, content=b'id: 1\nevent: state\ndata: {"state":"queued"}\n\n', headers={"Content-Type": "text/event-stream"})
        if path.startswith("/internal/runs/"):
            return httpx.Response(200, json=run_record())
        if path == "/ready":
            return httpx.Response(200, json={"status": "ready"})
        raise AssertionError(path)
    with TestClient(create_app(SETTINGS, httpx.MockTransport(handler))) as client:
        yield client, calls


def test_registration_login_and_profile_wire(harness):
    client, calls = harness
    credentials = {"email": "test@example.com", "password": "test-only-long-password"}
    assert client.post("/auth/register", json=credentials).status_code == 201
    assert client.post("/auth/login", json=credentials).status_code == 200
    response = client.get("/profile", headers={"Authorization": "Bearer test-only"})
    assert response.status_code == 200 and response.json() == PROFILE
    assert response.headers["X-Cache"] == "HIT" and response.headers["Cache-Control"] == "no-store"
    assert calls[-1].url.path == f"/internal/profiles/{PROFILE['user_id']}"
    assert all(request.url.host == "profile" for request in calls)


def test_no_auth_no_internal_request(harness):
    client, calls = harness
    assert client.get("/profile").status_code == 401
    assert client.get("/runs/run_other").status_code == 401
    assert not calls


def test_browser_cannot_set_identity_config_or_internal_routes(harness):
    client, calls = harness
    headers = {"Authorization": "Bearer test-only", "Idempotency-Key": "test-key"}
    payload = {"idea_text": "Test-only idea", "profile_version": 1}
    assert client.post("/validate", json=payload | {"user_id": "u_attacker"}, headers=headers).status_code == 422
    assert client.post("/validate", json=payload | {"config": {}}, headers=headers).status_code == 422
    assert client.post("/internal/auth/verify", json={"access_token": "test-only"}).status_code == 404
    assert not calls
    assert client.post("/validate", json=payload, headers=headers).status_code == 202
    request = calls[-1]
    assert request.url.host == "orchestrator"
    assert json.loads(request.content)["user_id"] == PROFILE["user_id"]
    assert request.headers["Idempotency-Key"] == "test-key"
    assert client.post("/validate", json=payload, headers={"Authorization": "Bearer test-only"}).status_code == 422


def test_ownership_context_and_sse_reconnect(harness):
    client, calls = harness
    headers = {"Authorization": "Bearer test-only"}
    assert client.get("/runs/run_test", headers=headers).status_code == 200
    assert calls[-1].url.params["user_id"] == PROFILE["user_id"]
    stream = client.get("/runs/run_test/events", headers=headers | {"Last-Event-ID": "0"})
    assert stream.status_code == 200 and "event: state" in stream.text
    assert calls[-1].headers["Last-Event-ID"] == "0"
    assert client.get("/runs/run_test/events", headers=headers | {"Last-Event-ID": "invalid"}).status_code == 422


@pytest.mark.parametrize("mode,status,code", [("timeout",504,"upstream_timeout"),("unavailable",503,"upstream_unavailable"),("invalid",502,"invalid_upstream_response"),("unauthorized",401,"invalid_token"),("wrong_owner",502,"upstream_identity_mismatch")])
def test_upstream_failure_and_response_validation(mode, status, code):
    def handler(request):
        if mode == "timeout":
            raise httpx.ReadTimeout("test-only", request=request)
        if mode == "unavailable":
            raise httpx.ConnectError("test-only", request=request)
        if mode == "unauthorized":
            return httpx.Response(401, json={"error": {"code": "invalid_token", "message": "Session expired", "retryable": False}})
        if request.url.path.endswith("/auth/verify"):
            return httpx.Response(200, json={"user_id": PROFILE["user_id"]})
        if mode == "wrong_owner":
            return httpx.Response(200, json=PROFILE | {"user_id": "u_other"})
        return httpx.Response(200, json={"not_the_contract": True})
    with TestClient(create_app(SETTINGS, httpx.MockTransport(handler))) as client:
        response = client.get("/profile", headers={"Authorization": "Bearer test-only"})
    assert response.status_code == status and response.json()["error"]["code"] == code
    assert TOKEN not in response.text


def test_rate_limit_metrics_and_readiness():
    settings = SETTINGS.model_copy(update={"rate_limit_per_minute": 1})
    with TestClient(create_app(settings, httpx.MockTransport(lambda request: httpx.Response(200, json={"status": "ready"})))) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
        assert client.get("/metrics").json()["requests"] == 3
        assert client.get("/metrics").status_code == 429


def test_validation_errors_do_not_echo_password(harness):
    client, _ = harness
    response = client.post("/auth/register", json={"email": "bad", "password": "test-secret"})
    assert response.status_code == 422 and "test-secret" not in response.text


def test_large_chunked_request_rejected(harness):
    client, calls = harness
    response = client.post("/auth/register", content=iter([b"x" * 40000, b"x" * 40000]), headers={"Content-Type": "application/json"})
    assert response.status_code == 413 and not calls
