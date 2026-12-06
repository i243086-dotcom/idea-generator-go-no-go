"""Canonical persistent JSONL traces, serialized across threads and processes."""
from __future__ import annotations

import hmac
import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, Query
from filelock import FileLock, Timeout

from schemas import TraceRecord
from services.common.http import ServiceError, install_errors
from services.common.redaction import redact

STORE = Path(os.environ.get("TRACE_STORE", ".runtime/agentops/traces.jsonl"))
TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN")
app = FastAPI(title="M13 AgenticOps")
install_errors(app)


def auth(value: str) -> None:
    if not TOKEN or len(TOKEN) < 32 or not hmac.compare_digest(value.encode(), TOKEN.encode()):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


def rows() -> list[TraceRecord]:
    # Caller holds the process-safe lock. Corruption is explicit, never silently discarded.
    if not STORE.exists():
        return []
    return [TraceRecord.model_validate_json(line) for line in STORE.read_text(encoding="utf-8").splitlines() if line]


def lock() -> FileLock:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(STORE) + ".lock", timeout=5)


def storage_error() -> ServiceError:
    return ServiceError(503, "trace_storage_unavailable", "Trace storage unavailable or requires integrity recovery", True)


@app.post("/trace")
def trace(item: TraceRecord, x_internal_token: str = Header(default="")) -> dict[str, Any]:
    auth(x_internal_token)
    secret_values = [TOKEN or "", os.environ.get("JWT_SECRET", "")]
    item = TraceRecord.model_validate(item.model_dump() | {
        "input": redact(item.input, secret_values), "output": redact(item.output, secret_values),
        "error": redact(item.error, secret_values)})
    try:
        with lock():
            for existing in rows():
                if (existing.run_id, existing.step_id) == (item.run_id, item.step_id):
                    if existing != item:
                        raise ServiceError(409, "trace_step_conflict", "Trace step already exists with different data")
                    return {"run_id": item.run_id, "step_id": item.step_id, "duplicate": True}
            # Serialization is complete before opening the file; exceptions cannot leak a writer.
            data = item.model_dump_json() + "\n"
            with STORE.open("a", encoding="utf-8") as writer:
                writer.write(data)
                writer.flush()
                os.fsync(writer.fileno())
    except (OSError, ValueError, Timeout):
        raise storage_error() from None
    return {"run_id": item.run_id, "step_id": item.step_id}


@app.get("/runs/{run_id}/trace")
def traces(run_id: str, x_internal_token: str = Header(default="")) -> dict[str, Any]:
    auth(x_internal_token)
    try:
        with lock():
            records = [item.model_dump(mode="json") for item in rows() if item.run_id == run_id]
    except (OSError, ValueError, Timeout):
        raise storage_error() from None
    return {"records": records, "next_cursor": None}


@app.get("/metrics")
def metrics(x_internal_token: str = Header(default=""), include_timing: bool = Query(default=False)) -> dict[str, Any]:
    auth(x_internal_token)
    try:
        with lock():
            items = rows()
    except (OSError, ValueError, Timeout):
        raise storage_error() from None
    result: dict[str, Any] = {
        "trace_events": len(items), "runs": len({item.run_id for item in items}),
        "model_tokens": sum((item.tokens_in or 0) + (item.tokens_out or 0) for item in items)
        if all(item.tokens_in is not None and item.tokens_out is not None for item in items) else None,
        "model_cost_usd": sum(item.cost_usd or 0 for item in items)
        if all(item.cost_usd is not None for item in items) else None,
    }
    if include_timing is True:
        result.update(latency_ms_total=sum(item.latency_ms for item in items),
                      retries_total=sum(item.retries for item in items),
                      errors=sum(item.error is not None for item in items))
    return result


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if not TOKEN or len(TOKEN) < 32:
        raise ServiceError(503, "trace_auth_unconfigured", "Internal authentication unavailable", True)
    try:
        with lock():
            rows()
            with tempfile.TemporaryFile(dir=STORE.parent) as probe:
                probe.write(b"readiness")
                probe.flush()
                os.fsync(probe.fileno())
    except (OSError, ValueError, Timeout):
        raise storage_error() from None
    return {"status": "ready"}
