from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, inspect, select, text

from schemas import ProfileUpdate, RunCreateRequest
from services.common.http import ServiceError
from services.profile.app import create_app
from services.profile.models.tables import (
    DimensionRow,
    Idea,
    IdeaVersion,
    Run,
    SessionToken,
    User,
    VerdictRow,
)
from services.profile.service.application import utcnow


def test_registration_duplicate_login_and_hash(client, credentials, registered):
    duplicate = client.post("/internal/auth/register", json=credentials | {"email": credentials["email"].upper()})
    assert duplicate.status_code == 409
    with client.app.state.service.sessions() as session:
        user = session.get(User, registered)
        assert user.password_hash != credentials["password"]
        assert user.password_hash.startswith("$argon2id$")
    login = client.post("/internal/auth/login", json=credentials)
    assert login.status_code == 200
    assert "password" not in login.text
    token = login.json()["access_token"]
    assert client.post("/internal/auth/verify", json={"access_token": token}).json() == {"user_id": registered}
    assert client.post("/internal/auth/login", json=credentials | {"password": "wrong-but-long-password"}).status_code == 401
    assert client.post("/internal/auth/login", json={"email": "missing@example.com", "password": "wrong-but-long-password"}).status_code == 401
    assert client.post("/internal/auth/verify", json={"access_token": "invalid"}).status_code == 401


def test_expired_session_denied(client, credentials, registered):
    token = client.post("/internal/auth/login", json=credentials).json()["access_token"]
    with client.app.state.service.sessions.begin() as session:
        stored = session.scalar(select(SessionToken).where(SessionToken.user_id == registered))
        stored.expires_at = utcnow() - timedelta(seconds=1)
    assert client.post("/internal/auth/verify", json={"access_token": token}).status_code == 401


def test_internal_auth_and_sanitized_validation(client, credentials):
    no_auth = TestClient(client.app)
    assert no_auth.post("/internal/auth/register", json=credentials).status_code == 401
    assert no_auth.get("/internal/profiles/u_missing").status_code == 401
    invalid = client.post("/internal/auth/register", json=credentials | {"password": "short"})
    assert invalid.status_code == 422 and "short" not in invalid.text
    assert "password_hash" not in invalid.text
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_profile_versions_cache_and_restart_persistence(client, settings, profile, editable):
    user = profile["user_id"]
    first = client.get(f"/internal/profiles/{user}")
    second = client.get(f"/internal/profiles/{user}")
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    key = f"profile:v1:{user}:1"
    assert 0 < client.app.state.cache.ttl(key) <= settings.profile_cache_ttl_seconds
    update = client.put(f"/internal/profiles/{user}", json=editable | {"expected_version": 1, "hours_per_week": 15})
    assert update.json()["profile_version"] == 2
    assert client.put(f"/internal/profiles/{user}", json=editable | {"expected_version": 1}).status_code == 409
    fresh = client.get(f"/internal/profiles/{user}")
    assert fresh.headers["X-Cache"] == "MISS" and fresh.json()["hours_per_week"] == 15
    restarted = create_app(settings)
    with TestClient(restarted) as again:
        again.headers.update(client.headers)
        assert again.get(f"/internal/profiles/{user}").json()["profile_version"] == 2
    restarted.state.engine.dispose()
    restarted.state.cache.close()


def test_concurrent_profile_update_only_one_wins(client, profile, editable):
    service = client.app.state.service
    update = ProfileUpdate.model_validate(editable | {"expected_version": 1})
    def save():
        try:
            return service.update_profile(profile["user_id"], update).profile_version
        except ServiceError as error:
            return error.status
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: save(), range(2)))
    assert sorted(outcomes) == [2, 409]


def test_run_idempotency_owner_snapshot_and_transaction(client, profile, editable):
    request = dict(user_id=profile["user_id"], idea_text="A real persistence test, not a collected idea", title="Test idea", profile_version=1)
    headers = {"Idempotency-Key": "test-key"}
    first = client.post("/internal/runs", json=request, headers=headers)
    assert first.status_code == 201
    run = first.json()
    replay = client.post("/internal/runs", json=request, headers=headers)
    assert replay.status_code == 200 and replay.json() == run
    assert client.post("/internal/runs", json=request | {"idea_text": "Different content"}, headers=headers).status_code == 409
    assert client.post("/internal/runs", json=request).status_code == 422
    assert client.get(f"/internal/runs/{run['run_id']}", params={"user_id": "u_other"}).status_code == 404
    assert client.patch(f"/internal/runs/{run['run_id']}", params={"user_id": "u_other"}, json={"expected_state": "queued", "state": "running"}).status_code == 404
    client.put(f"/internal/profiles/{profile['user_id']}", json=editable | {"expected_version": 1, "hours_per_week": 2})
    snapshot = client.get(f"/internal/runs/{run['run_id']}", params={"user_id": profile["user_id"]}).json()["profile"]
    assert snapshot["hours_per_week"] == 10 and snapshot["profile_version"] == 1
    assert client.post("/internal/runs", json=request, headers={"Idempotency-Key": "new-key"}).status_code == 409
    with client.app.state.service.sessions() as session:
        for table in (Idea, IdeaVersion, Run):
            column = table.idea_id if table is IdeaVersion else table.id if table is Idea else table.idea_id
            assert session.scalar(select(func.count()).select_from(table).where(column == run["idea_id"])) == 1


def test_concurrent_idempotency(client, profile):
    request = RunCreateRequest(user_id=profile["user_id"], idea_text="Concurrent test request", profile_version=1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: client.app.state.service.create_run(request, "concurrent-key"), range(4)))
    assert len({item[0].run_id for item in results}) == 1
    assert sum(item[1] for item in results) == 1


def test_create_rollback_on_late_failure(client, profile, monkeypatch):
    import services.profile.service.application as module
    request = RunCreateRequest(user_id=profile["user_id"], idea_text="Rollback test", profile_version=1)
    with client.app.state.service.sessions() as session:
        before = session.scalar(select(func.count()).select_from(Idea))
    def fail(**kwargs):
        raise RuntimeError("test-only injected failure after run flush")
    monkeypatch.setattr(module, "Conversation", fail)
    with pytest.raises(RuntimeError):
        client.app.state.service.create_run(request, "rollback-key")
    with client.app.state.service.sessions() as session:
        assert session.scalar(select(func.count()).select_from(Idea)) == before
        assert session.scalar(select(Run).where(Run.user_id == profile["user_id"])) is None


def test_real_migration_and_pgvector(client):
    names = set(inspect(client.app.state.engine).get_table_names())
    assert {"users", "profiles", "sessions", "ideas", "idea_versions", "runs", "verdicts", "dimension_scores", "approvals", "conversations", "traces_index"} <= names
    with client.app.state.engine.connect() as connection:
        assert connection.scalar(text("SELECT extversion FROM pg_extension WHERE extname='vector'"))
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "p1_0001"
    command.upgrade(Config("services/profile/alembic.ini"), "head")
    command.check(Config("services/profile/alembic.ini"))


def test_result_persistence_and_terminal_immutability(client, profile):
    import json
    from pathlib import Path
    request = dict(user_id=profile["user_id"], idea_text="Test persistence of explicit abstention", profile_version=1)
    run = client.post("/internal/runs", json=request, headers={"Idempotency-Key": "result-key"}).json()
    url = f"/internal/runs/{run['run_id']}?user_id={profile['user_id']}"
    assert client.patch(url, json={"expected_state": "running", "state": "cancelled"}).status_code == 409
    assert client.patch(url, json={"expected_state": "queued", "state": "running"}).status_code == 200
    fixture = json.loads(Path("tests/schemas/fixtures/abstained.json").read_text())
    result = dict(idea_id=run["idea_id"], run_id=run["run_id"], version=1, verdict="INSUFFICIENT_EVIDENCE", stability=None, score=None, confidence=None, gates={k: "unknown" for k in ("evidence", "feasibility", "risk", "duplicate")}, gate_reasons={k: "Test-only unknown fact" for k in ("evidence", "feasibility", "risk", "duplicate")}, weights=fixture["config"]["weights"], thresholds=fixture["config"]["thresholds"], scores=fixture["scores"], weakest_dimension=None, what_would_make_go=[], sensitivity={"runs": 0, "flipped": 0, "scenarios": [], "reason": "Test fixture, no scorer"}, versions={"engine": "test", "rubrics": "test", "profile_weights": "test"}, missing_evidence=["TEST FIXTURE ONLY"], reason="TEST FIXTURE ONLY - not engine output")
    assert client.patch(url, json={"expected_state": "running", "state": "completed", "result": result | {"run_id": "run_wrong"}}).status_code == 409
    done = client.patch(url, json={"expected_state": "running", "state": "completed", "result": result})
    assert done.status_code == 200 and done.json()["result"]["score"] is None
    assert client.patch(url, json={"expected_state": "completed", "state": "running"}).status_code == 409
    with client.app.state.service.sessions() as session:
        assert session.get(VerdictRow, run["run_id"]).verdict == "INSUFFICIENT_EVIDENCE"
        dimensions = session.scalars(select(DimensionRow).where(DimensionRow.run_id == run["run_id"])).all()
        assert len(dimensions) == 6 and all(item.data["score"] is None for item in dimensions)


def test_cache_failure_does_not_lose_authoritative_profile(client, profile, monkeypatch):
    from redis.exceptions import RedisError
    def unavailable(*args, **kwargs):
        raise RedisError("test-only cache outage")
    monkeypatch.setattr(client.app.state.cache, "get", unavailable)
    monkeypatch.setattr(client.app.state.cache, "setex", unavailable)
    response = client.get(f"/internal/profiles/{profile['user_id']}")
    assert response.status_code == 200 and response.json() == profile
    assert response.headers["X-Cache"] == "MISS"


def test_migration_config_does_not_require_cache_or_auth(monkeypatch):
    from services.profile.config import DatabaseSettings
    for key in ("REDIS_URL", "INTERNAL_SERVICE_TOKEN", "JWT_SECRET"):
        monkeypatch.delenv(key, raising=False)
    settings = DatabaseSettings(database_url="postgresql+psycopg://test-only@127.0.0.1/test-only")
    assert settings.database_url.endswith("test-only")


def test_startup_validation_hides_secret_inputs():
    from pydantic import ValidationError

    from services.profile.config import Settings
    secret = "test-only-sensitive-input-value-32chars"
    with pytest.raises(ValidationError) as failure:
        Settings(database_url="test-only", redis_url=None, internal_service_token=secret, jwt_secret=secret)
    assert secret not in str(failure.value)
