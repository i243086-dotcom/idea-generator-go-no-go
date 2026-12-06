"""Prevent the portable test command from targeting preserved application data."""

import os

import pytest

from scripts import test_local


def test_local_runner_ignores_application_database_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://app@example.invalid/idea_generator")
    # main() configures its CLI child process. Track/restore this key too so this unit
    # test never replaces the CI suite's Redis6379 endpoint with laptop Redis56379.
    monkeypatch.setenv("REDIS_URL", "redis://example.invalid:6379/9")
    # Track this key even when it was initially absent. The runner writes it
    # directly, so teardown must remove it before later DB fixtures execute.
    monkeypatch.setenv("TEST_DATABASE_URL", "")
    monkeypatch.setattr(
        test_local, "dotenv_values", lambda _: {"POSTGRES_PASSWORD": "synthetic-test-only"}
    )
    monkeypatch.setattr(test_local, "configure", lambda _: None)
    observed = {}

    def call(args):
        observed.update(database=os.environ["DATABASE_URL"], test=os.environ["TEST_DATABASE_URL"])
        return 0

    monkeypatch.setattr(test_local.subprocess, "call", call)
    assert test_local.main() == 0
    assert observed["database"].endswith("/idea_p1_test")
    assert observed["test"] == observed["database"]
    assert os.environ["REDIS_URL"] == "redis://127.0.0.1:56379/1"


def test_local_runner_rejects_application_database_as_explicit_test_target(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://app@example.invalid/idea_generator")
    monkeypatch.setattr(test_local, "dotenv_values", lambda _: {})
    with pytest.raises(SystemExit, match="dedicated idea_p1_test"):
        test_local.main()
