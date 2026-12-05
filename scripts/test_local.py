"""Run actual DB tests on dedicated idea_p1_test; never modifies other databases."""

import os
import subprocess
import sys

from dotenv import dotenv_values
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from scripts.local_environment import configure


def main() -> int:
    # Never inherit a development application's DATABASE_URL for destructive test fixtures.
    values = dotenv_values(".env")
    target = os.environ.get("TEST_DATABASE_URL") or (
        "postgresql+psycopg://app:"
        + str(values.get("POSTGRES_PASSWORD", ""))
        + "@127.0.0.1:55432/idea_p1_test"
    )
    try:
        if make_url(target).database != "idea_p1_test":
            raise ValueError("Not the dedicated local test database")
    except (ValueError, ArgumentError):
        raise SystemExit("Local runner requires the dedicated idea_p1_test database") from None
    os.environ["DATABASE_URL"] = target
    os.environ["TEST_DATABASE_URL"] = target
    os.environ["REDIS_URL"] = "redis://127.0.0.1:56379/1"
    configure("idea_p1_test")
    return subprocess.call([sys.executable, "-m", "pytest", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(main())
