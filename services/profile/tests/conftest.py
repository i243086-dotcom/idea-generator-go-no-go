import os
import secrets
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from services.profile.app import create_app
from services.profile.config import Settings


@pytest.fixture(scope="session")
def settings() -> Settings:
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("Real PostgreSQL/Redis tests require TEST_DATABASE_URL; no SQLite substitution")
    # Alembic reads DATABASE_URL. Never fall back to a non-test database.
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:56379/1")
    os.environ.setdefault("INTERNAL_SERVICE_TOKEN", secrets.token_hex(32))
    os.environ.setdefault("JWT_SECRET", secrets.token_hex(32))
    result = Settings()
    command.upgrade(Config("services/profile/alembic.ini"), "head")
    return result


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    with TestClient(app) as client:
        client.headers["X-Internal-Token"] = settings.internal_service_token.get_secret_value()
        yield client
    app.state.engine.dispose()
    app.state.cache.close()


@pytest.fixture
def credentials():
    return {"email": f"test-{secrets.token_hex(8)}@example.com", "password": "test-only-long-password"}


@pytest.fixture
def registered(client, credentials):
    response = client.post("/internal/auth/register", json=credentials)
    assert response.status_code == 201
    return response.json()["user_id"]


@pytest.fixture
def editable():
    return dict(skills=["python", "react"], hours_per_week=10, weeks_available=12, team_size=2, compute="laptop", goal="course_project", interests=["education"], expected_version=0)


@pytest.fixture
def profile(client, registered, editable):
    response = client.put(f"/internal/profiles/{registered}", json=editable)
    assert response.status_code == 200
    return response.json()
