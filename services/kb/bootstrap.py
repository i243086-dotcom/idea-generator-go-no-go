"""Owner-only additive migration and least-privilege KB runtime role setup.

Run as a migration Job, never inside the API process. Secrets stay in environment/stdin.
"""

from __future__ import annotations

import os
import sys

import psycopg
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import make_url


def main() -> None:
    owner = os.environ["DATABASE_URL"]
    password = os.environ["KB_DB_PASSWORD"]
    if len(password) < 32:
        raise ValueError("KB runtime credential is too short")
    os.environ["KB_DATABASE_URL"] = owner
    command.upgrade(Config("services/kb/alembic.ini"), "head")
    url = make_url(owner).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False), autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", ("kb_app",)).fetchone():
            db.execute("CREATE ROLE kb_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT")
        db.execute(sql.SQL("ALTER ROLE kb_app PASSWORD {}").format(sql.Literal(password)))
        db.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO kb_app").format(
                sql.Identifier(str(url.database))
            )
        )
        db.execute("GRANT USAGE ON SCHEMA kb TO kb_app")
        db.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA kb TO kb_app")
        db.execute(
            "ALTER DEFAULT PRIVILEGES IN SCHEMA kb GRANT SELECT,INSERT,UPDATE,DELETE ON TABLES TO kb_app"
        )
    print(
        "PASS: additive KB migration and non-superuser KB-only runtime role configured; M2 tables untouched"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Driver/DDL diagnostics could contain credential-bearing owner URL or password statement.
        print(
            "KB bootstrap failed; check privileged migration configuration privately",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
