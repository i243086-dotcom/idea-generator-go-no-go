"""Canonical persistent JSONL traces, serialized across threads and processes."""

from __future__ import annotations

import hmac
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, Query
from fastapi.responses import HTMLResponse
from filelock import FileLock, Timeout

from schemas import TraceRecord
from services.agentops.analysis import DriftInput, EvaluationReport, aggregate, drift
from services.agentops.registry import registry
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
    return [
        TraceRecord.model_validate_json(line)
        for line in STORE.read_text(encoding="utf-8").splitlines()
        if line
    ]


def lock() -> FileLock:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(STORE) + ".lock", timeout=5)


def storage_error() -> ServiceError:
    return ServiceError(
        503,
        "trace_storage_unavailable",
        "Trace storage unavailable or requires integrity recovery",
        True,
    )


@app.post("/trace")
def trace(item: TraceRecord, x_internal_token: str = Header(default="")) -> dict[str, Any]:
    auth(x_internal_token)
    secret_values = [TOKEN or "", os.environ.get("JWT_SECRET", "")]
    item = TraceRecord.model_validate(
        item.model_dump()
        | {
            "input": redact(item.input, secret_values),
            "output": redact(item.output, secret_values),
            "error": redact(item.error, secret_values),
        }
    )
    try:
        with lock():
            for existing in rows():
                if (existing.run_id, existing.step_id) == (item.run_id, item.step_id):
                    if existing != item:
                        raise ServiceError(
                            409,
                            "trace_step_conflict",
                            "Trace step already exists with different data",
                        )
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
def metrics(
    x_internal_token: str = Header(default=""), include_timing: bool = Query(default=False)
) -> dict[str, Any]:
    auth(x_internal_token)
    try:
        with lock():
            items = rows()
    except (OSError, ValueError, Timeout):
        raise storage_error() from None
    result: dict[str, Any] = {
        "trace_events": len(items),
        "runs": len({item.run_id for item in items}),
        "model_tokens": sum((item.tokens_in or 0) + (item.tokens_out or 0) for item in items)
        if all(item.tokens_in is not None and item.tokens_out is not None for item in items)
        else None,
        "model_cost_usd": sum(item.cost_usd or 0 for item in items)
        if all(item.cost_usd is not None for item in items)
        else None,
    }
    if include_timing is True:
        result.update(
            latency_ms_total=sum(item.latency_ms for item in items),
            retries_total=sum(item.retries for item in items),
            errors=sum(item.error is not None for item in items),
        )
    return result


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if not TOKEN or len(TOKEN) < 32:
        raise ServiceError(
            503, "trace_auth_unconfigured", "Internal authentication unavailable", True
        )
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


def report_path(name: str) -> Path:
    return STORE.parent / (name + ".json")


def save_report(name: str, value: dict[str, Any]) -> None:
    try:
        with lock():
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=STORE.parent, delete=False
            ) as stream:
                temporary = Path(stream.name)
                try:
                    json.dump(value, stream, allow_nan=False)
                    stream.flush()
                    os.fsync(stream.fileno())
                except BaseException:
                    temporary.unlink(missing_ok=True)
                    raise
            try:
                os.replace(temporary, report_path(name))
            finally:
                temporary.unlink(missing_ok=True)
    except (OSError, ValueError, Timeout):
        raise storage_error() from None


@app.get("/registry")
def versions(x_internal_token: str = Header(default="")) -> dict[str, Any]:
    auth(x_internal_token)
    try:
        return registry()
    except (OSError, ValueError, KeyError):
        raise ServiceError(503, "registry_unavailable", "Version registry unavailable") from None


@app.post("/reports/evaluation")
def evaluation_report(
    report: EvaluationReport, x_internal_token: str = Header(default="")
) -> dict[str, str]:
    auth(x_internal_token)
    safe = report.model_dump(mode="json")
    for record in safe["traces"]:
        for field in ("input", "output", "error"):
            record[field] = redact(record[field], [TOKEN or "", os.environ.get("JWT_SECRET", "")])
    save_report("evaluation", safe)
    return {"status": "stored", "scope": "controlled_test_fixture; not a release baseline"}


@app.post("/reports/drift")
def drift_report(
    snapshot: DriftInput, x_internal_token: str = Header(default="")
) -> dict[str, Any]:
    auth(x_internal_token)
    result = drift(snapshot)
    save_report("drift", result)
    return result


@app.get("/dashboard/data")
def dashboard_data(x_internal_token: str = Header(default="")) -> dict[str, Any]:
    auth(x_internal_token)
    try:
        with lock():
            items = rows()
            reports = {
                name: json.loads(report_path(name).read_text(encoding="utf-8"))
                if report_path(name).exists()
                else None
                for name in ("evaluation", "drift")
            }
        return {
            "metrics": aggregate(items),
            "recent_traces": [item.model_dump(mode="json") for item in items[-20:]],
            **reports,
            "registry": registry(),
            "scope": "All stored traces; fault-evaluation traces are controlled fixtures.",
        }
    except (OSError, ValueError, KeyError, Timeout):
        raise storage_error() from None


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    # Static shell contains no trace data; every data/report endpoint requires internal auth.
    return HTMLResponse(
        Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8"),
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'",
        },
    )
