"""Operational SQLite readiness: actual transactional write probe, always rolled back."""

import sqlite3
from pathlib import Path


def writable(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=3)
    try:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Storage integrity failed")
        db.execute("CREATE TABLE IF NOT EXISTS _storage_probe(id INTEGER PRIMARY KEY)")
        db.commit()
        db.execute("INSERT OR REPLACE INTO _storage_probe VALUES(1)")
        db.rollback()
    finally:
        db.close()
