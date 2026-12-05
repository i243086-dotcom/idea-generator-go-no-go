import concurrent.futures
import importlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from schemas import TraceRecord

ops = importlib.import_module("services.agentops.app")
SECRET = "synthetic-trace-storage-secret-" + "x" * 32


def item(step=1):
    return TraceRecord(run_id="run_storage", step_id=step, parent_step=None, agent="fixture",
        kind="decision", tool=None, input={"fixture": True}, output={}, tokens_in=0, tokens_out=0,
        cost_usd=0, latency_ms=1.25, retries=2, model=None, cache_hit=False,
        ts=datetime(2026, 12, 4, tzinfo=timezone.utc))


@pytest.fixture
def storage(monkeypatch, tmp_path):
    monkeypatch.setattr(ops, "STORE", tmp_path / "traces.jsonl")
    monkeypatch.setattr(ops, "TOKEN", SECRET)
    return tmp_path / "traces.jsonl"


def test_concurrent_new_writes_and_duplicates_are_atomic(storage):
    def write(n):
        return ops.trace(item(n % 5), SECRET)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(40)))
    assert len(storage.read_text().splitlines()) == 5
    assert len(ops.traces("run_storage", SECRET)["records"]) == 5
    metrics = ops.metrics(SECRET, True)
    assert metrics["trace_events"] == 5 and metrics["retries_total"] == 10
    assert metrics["latency_ms_total"] == 6.25


def test_multiple_processes_and_restart_preserve_deduplication(storage):
    env = os.environ | {"TRACE_STORE": str(storage), "INTERNAL_SERVICE_TOKEN": SECRET}
    code = "import json,sys;from services.agentops.app import trace,TOKEN;from schemas import TraceRecord;trace(TraceRecord.model_validate_json(sys.stdin.read()),TOKEN)"
    processes = [subprocess.Popen([sys.executable, "-c", code], env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
    for proc in processes:
        proc.stdin.write(item().model_dump_json())
        proc.stdin.close()
        proc.stdin = None
    for proc in processes:
        stdout, stderr = proc.communicate(timeout=30)
        assert proc.returncode == 0, stderr
    assert len(storage.read_text().splitlines()) == 1
    # A fresh interpreter sees the persisted record and cannot append the same step again.
    result = subprocess.run([sys.executable, "-c", code], input=item().model_dump_json(),
        env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and len(storage.read_text().splitlines()) == 1


def test_auth_integrity_conflicts_and_storage_aware_readiness(storage):
    with TestClient(ops.app) as client:
        headers = {"X-Internal-Token": SECRET}
        assert client.get("/metrics").status_code == 401
        assert client.get("/ready").status_code == 200
        assert client.post("/trace", json=item().model_dump(mode="json"), headers=headers).status_code == 200
        modified = item().model_copy(update={"latency_ms": 2})
        assert client.post("/trace", json=modified.model_dump(mode="json"), headers=headers).status_code == 409
        previous = storage.read_bytes()
        storage.write_bytes(previous + b'{"partial":')
        assert client.get("/ready").status_code == 503
        assert client.get("/runs/run_storage/trace", headers=headers).status_code == 503
        assert storage.read_bytes() == previous + b'{"partial":'
        assert client.get("/health").status_code == 200


def test_credentials_are_redacted_before_persistence(storage):
    record = item().model_copy(update={"input": {"Authorization": "Bearer fixture", "safe": SECRET},
        "output": {"nested": [{"password": "test-only-password"}]}})
    ops.trace(record, SECRET)
    text = storage.read_text()
    assert SECRET not in text and "test-only-password" not in text and "Bearer fixture" not in text
    assert json.loads(text)["input"]["safe"] == "[REDACTED]"
