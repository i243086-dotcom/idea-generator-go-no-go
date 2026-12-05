"""Prevent the portable test command from targeting preserved application data."""

import os

import pytest

from scripts import test_local


def test_local_runner_ignores_application_database_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://app@example.invalid/idea_generator")
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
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


def test_local_runner_rejects_application_database_as_explicit_test_target(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql://app@example.invalid/idea_generator")
    monkeypatch.setattr(test_local, "dotenv_values", lambda _: {})
    with pytest.raises(SystemExit, match="dedicated idea_p1_test"):
        test_local.main()
