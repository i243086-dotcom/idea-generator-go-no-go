"""Durable M3 execution/event checkpoints; authoritative application records remain in M2."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pydantic import JsonValue

from schemas import ErrorDetail, RunEvent, RunRecord, SearchResponse, TraceRecord, VerdictResult


@dataclass
class Job:
    record: RunRecord
    stage: str
    verdict: VerdictResult | None
    trace: TraceRecord | None
    error: ErrorDetail | None


class Journal:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS jobs (
                    run_id TEXT PRIMARY KEY, record TEXT NOT NULL, stage TEXT NOT NULL,
                    verdict TEXT, trace TEXT, error TEXT);
                CREATE TABLE IF NOT EXISTS events (
                    run_id TEXT NOT NULL, id INTEGER NOT NULL, stage_key TEXT NOT NULL,
                    data TEXT NOT NULL, PRIMARY KEY(run_id,id), UNIQUE(run_id,stage_key));
                CREATE TABLE IF NOT EXISTS retrieval (
                    run_id TEXT PRIMARY KEY, response TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS tool_traces (
                    run_id TEXT NOT NULL, step_id INTEGER NOT NULL, data TEXT NOT NULL,
                    sent INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(run_id,step_id));
                CREATE TABLE IF NOT EXISTS tool_results (
                    run_id TEXT NOT NULL,step_id INTEGER NOT NULL,data TEXT NOT NULL,
                    PRIMARY KEY(run_id,step_id));
            """)
            with db:
                yield db
        finally:
            db.close()

    def admit(self, run: RunRecord) -> Job:
        with self.connection() as db:
            db.execute(
                "INSERT OR IGNORE INTO jobs(run_id,record,stage) VALUES(?,?,?)",
                (
                    run.run_id,
                    run.model_dump_json(),
                    "abandoned" if run.state == "running" else "queued",
                ),
            )
            db.execute(
                "UPDATE jobs SET record=? WHERE run_id=?", (run.model_dump_json(), run.run_id)
            )
        return self.get(run.run_id)

    def get(self, run_id: str) -> Job:
        with self.connection() as db:
            row = db.execute("SELECT * FROM jobs WHERE run_id=?", (run_id,)).fetchone()
            if row is None:
                raise KeyError(run_id)
            return Job(
                RunRecord.model_validate_json(row["record"]),
                row["stage"],
                VerdictResult.model_validate_json(row["verdict"]) if row["verdict"] else None,
                TraceRecord.model_validate_json(row["trace"]) if row["trace"] else None,
                ErrorDetail.model_validate_json(row["error"]) if row["error"] else None,
            )

    def update(
        self,
        run_id: str,
        *,
        stage: str | None = None,
        record: RunRecord | None = None,
        verdict: VerdictResult | None = None,
        trace: TraceRecord | None = None,
        error: ErrorDetail | None = None,
    ) -> None:
        values = {
            key: value
            for key, value in {
                "stage": stage,
                "record": record.model_dump_json() if record else None,
                "verdict": verdict.model_dump_json() if verdict else None,
                "trace": trace.model_dump_json() if trace else None,
                "error": error.model_dump_json() if error else None,
            }.items()
            if value is not None
        }
        if values:
            with self.connection() as db:
                db.execute(
                    "UPDATE jobs SET " + ",".join(key + "=?" for key in values) + " WHERE run_id=?",
                    [*values.values(), run_id],
                )

    def pending(self) -> list[Job]:
        with self.connection() as db:
            ids = [
                row[0]
                for row in db.execute("SELECT run_id FROM jobs WHERE stage!='done' ORDER BY rowid")
            ]
        return [self.get(run_id) for run_id in ids]

    def emit(
        self, run_id: str, event: str, data: dict[str, JsonValue], *, key: str | None = None
    ) -> RunEvent:
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT data FROM events WHERE run_id=? AND stage_key=?", (run_id, key or event)
            ).fetchone()
            if previous:
                return RunEvent.model_validate_json(previous[0])
            number = db.execute(
                "SELECT COALESCE(MAX(id),-1)+1 FROM events WHERE run_id=?", (run_id,)
            ).fetchone()[0]
            item = RunEvent(id=number, event=event, data=data, ts=datetime.now(timezone.utc))
            db.execute(
                "INSERT INTO events(run_id,id,stage_key,data) VALUES(?,?,?,?)",
                (run_id, number, key or event, item.model_dump_json()),
            )
        return item

    def events(self, run_id: str, after: int) -> list[RunEvent]:
        with self.connection() as db:
            return [
                RunEvent.model_validate_json(row[0])
                for row in db.execute(
                    "SELECT data FROM events WHERE run_id=? AND id>? ORDER BY id", (run_id, after)
                )
            ]

    def ready(self) -> None:
        with self.connection() as db:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Journal integrity error")
            db.execute("BEGIN IMMEDIATE")
            db.rollback()

    def retrieval(self, run_id: str) -> SearchResponse | None:
        with self.connection() as db:
            row = db.execute("SELECT response FROM retrieval WHERE run_id=?", (run_id,)).fetchone()
        return SearchResponse.model_validate_json(row[0]) if row else None

    def save_retrieval(self, run_id: str, response: SearchResponse, trace: TraceRecord) -> None:
        with self.connection() as db:
            db.execute(
                "INSERT OR IGNORE INTO retrieval VALUES(?,?)", (run_id, response.model_dump_json())
            )
            db.execute(
                "INSERT OR IGNORE INTO tool_traces(run_id,step_id,data) VALUES(?,?,?)",
                (run_id, trace.step_id, trace.model_dump_json()),
            )

    def save_tool_trace(self, trace: TraceRecord) -> None:
        with self.connection() as db:
            db.execute(
                "INSERT OR IGNORE INTO tool_traces(run_id,step_id,data) VALUES(?,?,?)",
                (trace.run_id, trace.step_id, trace.model_dump_json()),
            )

    def pending_tools(self, run_id: str) -> list[TraceRecord]:
        with self.connection() as db:
            return [
                TraceRecord.model_validate_json(row[0])
                for row in db.execute(
                    "SELECT data FROM tool_traces WHERE run_id=? AND sent=0 ORDER BY step_id",
                    (run_id,),
                )
            ]

    def tool_sent(self, run_id: str, step_id: int) -> None:
        with self.connection() as db:
            db.execute(
                "UPDATE tool_traces SET sent=1 WHERE run_id=? AND step_id=?", (run_id, step_id)
            )

    def tool_result(self, run_id: str, step_id: int) -> str | None:
        with self.connection() as db:
            row = db.execute(
                "SELECT data FROM tool_results WHERE run_id=? AND step_id=?", (run_id, step_id)
            ).fetchone()
        return str(row[0]) if row else None

    def save_tool_result(self, trace: TraceRecord, data: str) -> None:
        with self.connection() as db:
            db.execute(
                "INSERT OR IGNORE INTO tool_results VALUES(?,?,?)",
                (trace.run_id, trace.step_id, data),
            )
            db.execute(
                "INSERT OR IGNORE INTO tool_traces(run_id,step_id,data) VALUES(?,?,?)",
                (trace.run_id, trace.step_id, trace.model_dump_json()),
            )
