"""Additive knowledge-base logical schema; never edits M2 application tables."""

from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


def engine(url: str | None = None) -> Engine:
    value = url or os.environ.get("KB_DATABASE_URL")
    if not value:
        raise ValueError("KB_DATABASE_URL is required")
    return create_engine(
        value,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
        pool_size=3,
        max_overflow=2,
    )
