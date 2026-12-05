"""Actual native TCP integration with five unchanged service processes and isolated PostgreSQL."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx
import psycopg
import pytest
from psycopg import sql
from sqlalchemy.engine import make_url


@pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL"),
    reason="Requires isolated PostgreSQL/Redis test resources",
)
def test_actual_native_phase1_workflow_and_restart_recovery(tmp_path):
    root = Path.cwd()
    out = tmp_path / "native"
    out.mkdir(parents=True, exist_ok=True)
    database_url = make_url(os.environ["TEST_DATABASE_URL"])
    master = database_url.set(drivername="postgresql", database="postgres").render_as_string(
        hide_password=False
    )
    name = "p1_native_" + uuid.uuid4().hex
    with psycopg.connect(master, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    token = secrets.token_hex(32)
    jwt = secrets.token_hex(32)
    env = os.environ.copy()
    env.update(
        DATABASE_URL=database_url.set(database=name).render_as_string(hide_password=False),
        REDIS_URL=os.environ.get("REDIS_URL", "redis://127.0.0.1:56379/6"),
        INTERNAL_SERVICE_TOKEN=token,
        JWT_SECRET=jwt,
        PYTHONUTF8="1",
        TRACE_STORE=str(out / "traces.jsonl"),
        ORCHESTRATOR_STORE=str(out / "state.sqlite3"),
    )
    ports = {}
    for service in ["profile", "verdict", "agentops", "orchestrator", "gateway"]:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            ports[service] = sock.getsockname()[1]
    for service in ["profile", "verdict", "agentops", "orchestrator"]:
        env[service.upper() + "_URL"] = f"http://127.0.0.1:{ports[service]}"
    processes = {}
    handles = []
    results = {}
    headers = {"X-Internal-Token": token}
    http = httpx.Client(timeout=30, trust_env=False)

    def url(service, path):
        return f"http://127.0.0.1:{ports[service]}" + path

    def start(service):
        handle = (out / (service + ".log")).open("a", encoding="utf-8")
        handles.append(handle)
        target = f"services.{service}.app:" + (
            "create_app" if service in ["profile", "gateway"] else "app"
        )
        args = [
            sys.executable,
            "-m",
            "uvicorn",
            target,
            "--host",
            "127.0.0.1",
            "--port",
            str(ports[service]),
            "--no-access-log",
        ]
        if service in ["profile", "gateway"]:
            args += ["--factory"]
        processes[service] = subprocess.Popen(
            args,
            env=env,
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

    def stop(service):
        proc = processes.get(service)
        if proc and proc.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
            else:
                proc.terminate()
            proc.wait(timeout=10)

    def ready(service):
        for _ in range(100):
            try:
                if http.get(url(service, "/ready"), timeout=5).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise RuntimeError(service + " did not become ready; inspect local service log")

    def account():
        body = {
            "email": f"native-{secrets.token_hex(6)}@example.com",
            "password": secrets.token_hex(16),
        }
        assert http.post(url("gateway", "/auth/register"), json=body).status_code == 201
        assert http.post(url("gateway", "/auth/register"), json=body).status_code == 409
        response = http.post(url("gateway", "/auth/login"), json=body)
        assert response.status_code == 200, response.text
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def wait_run(run_id, auth, expected):
        for _ in range(150):
            response = http.get(url("gateway", "/runs/" + run_id), headers=auth)
            if response.status_code == 200 and response.json()["state"] in ["completed", "failed"]:
                assert response.json()["state"] == expected, response.text
                return response.json()
            time.sleep(0.1)
        raise RuntimeError("Run did not finish")

    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "services/profile/alembic.ini",
                "upgrade",
                "head",
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, "Isolated migration failed"
        for service in ["profile", "verdict", "agentops", "orchestrator", "gateway"]:
            start(service)
        for service in ["profile", "verdict", "agentops", "orchestrator", "gateway"]:
            ready(service)
        results["five_service_readiness"] = "PASS"
        auth = account()
        profile = {
            "skills": ["python", "react"],
            "hours_per_week": 10,
            "weeks_available": 12,
            "team_size": 2,
            "compute": "laptop",
            "goal": "startup",
            "interests": ["education"],
            "expected_version": 0,
        }
        response = http.put(url("gateway", "/profile"), json=profile, headers=auth)
        assert response.status_code == 200, response.text
        owner = response.json()["user_id"]
        assert response.json()["profile_version"] == 1
        profile.update(expected_version=1, hours_per_week=12)
        response = http.put(url("gateway", "/profile"), json=profile, headers=auth)
        assert response.json()["profile_version"] == 2
        assert http.put(url("gateway", "/profile"), json=profile, headers=auth).status_code == 409
        results["registration_login_profile_versions"] = "PASS"
        body = {
            "idea_text": "Native integration synthetic student planning idea",
            "title": "Native fixture",
            "profile_version": 2,
        }
        request_headers = auth | {"Idempotency-Key": "native-" + secrets.token_hex(8)}
        response = http.post(url("gateway", "/validate"), json=body, headers=request_headers)
        assert response.status_code == 202, response.text
        run_id = response.json()["run_id"]
        with http.stream("GET", url("gateway", f"/runs/{run_id}/events"), headers=auth) as stream:
            assert stream.status_code == 200
            stream_text = "\n".join(stream.iter_lines())
        assert "event: verdict_ready" in stream_text and "event: done" in stream_text, stream_text
        record = wait_run(run_id, auth, "completed")
        assert (
            record["result"]["verdict"] == "INSUFFICIENT_EVIDENCE"
            and record["result"]["score"] is None
        )
        assert record["result"]["weights"]["demand_pain"] == 25
        assert all(s["status"] == "abstained" for s in record["result"]["scores"])
        traces = http.get(url("agentops", f"/runs/{run_id}/trace"), headers=headers).json()[
            "records"
        ]
        assert len(traces) == 1 and traces[0]["latency_ms"] > 0
        assert (
            http.post(url("gateway", "/validate"), json=body, headers=request_headers).json()[
                "state"
            ]
            == "completed"
        )
        assert (
            len(
                http.get(url("agentops", f"/runs/{run_id}/trace"), headers=headers).json()[
                    "records"
                ]
            )
            == 1
        )
        results["actual_m2_m3_m11_m13_workflow"] = {
            "state": record["state"],
            "verdict": record["result"]["verdict"],
            "score": record["result"]["score"],
            "profile_version": record["profile"]["profile_version"],
            "trace_count": len(traces),
            "decision_latency_ms": traces[0]["latency_ms"],
            "sse_event_count": stream_text.count("event:"),
        }
        other = account()
        assert http.get(url("gateway", f"/runs/{run_id}"), headers=other).status_code == 404
        assert http.get(url("gateway", f"/runs/{run_id}/events"), headers=other).status_code == 404
        assert http.get(url("gateway", f"/runs/{run_id}")).status_code == 401
        assert http.get(url("agentops", "/metrics")).status_code == 401
        assert (
            http.post(
                url("verdict", "/verdict"),
                json=json.loads((root / "tests/schemas/fixtures/complete.json").read_text()),
            ).status_code
            == 401
        )
        results["authentication_and_cross_user_ownership"] = "PASS"
        stop("verdict")
        failure_headers = auth | {"Idempotency-Key": "native-outage-" + secrets.token_hex(6)}
        response = http.post(url("gateway", "/validate"), json=body, headers=failure_headers)
        assert response.status_code == 202
        failure = wait_run(response.json()["run_id"], auth, "failed")
        assert failure["result"] is None and failure["error"]["code"] == "dependency_failure"
        start("verdict")
        ready("verdict")
        ready("orchestrator")
        results["actual_dependency_outage_is_failed_not_insufficient_evidence"] = "PASS"
        replay_before = http.get(
            url("gateway", f"/runs/{run_id}/events"), headers=auth | {"Last-Event-ID": "0"}
        ).text
        stop("agentops")
        start("agentops")
        ready("agentops")
        assert (
            http.get(url("agentops", f"/runs/{run_id}/trace"), headers=headers).json()["records"]
            == traces
        )
        stop("orchestrator")
        queued = http.post(
            url("profile", "/internal/runs"),
            json=body | {"user_id": owner},
            headers=headers | {"Idempotency-Key": "recovery-queued-" + secrets.token_hex(6)},
        ).json()
        abandoned = http.post(
            url("profile", "/internal/runs"),
            json=body | {"user_id": owner},
            headers=headers | {"Idempotency-Key": "recovery-running-" + secrets.token_hex(6)},
        ).json()
        response = http.patch(
            url("profile", f"/internal/runs/{abandoned['run_id']}"),
            params={"user_id": owner},
            json={"expected_state": "queued", "state": "running"},
            headers=headers,
        )
        assert response.status_code == 200
        start("orchestrator")
        ready("orchestrator")
        assert (
            http.get(
                url("gateway", f"/runs/{run_id}/events"), headers=auth | {"Last-Event-ID": "0"}
            ).text
            == replay_before
        )
        assert (
            wait_run(queued["run_id"], auth, "completed")["result"]["verdict"]
            == "INSUFFICIENT_EVIDENCE"
        )
        failed = wait_run(abandoned["run_id"], auth, "failed")
        assert failed["error"]["code"] == "abandoned_run" and failed["result"] is None
        results["restart_trace_persistence_sse_replay_queued_recovery_and_abandoned_failure"] = (
            "PASS"
        )
        results["transport"] = (
            "Actual Uvicorn TCP HTTP, real PostgreSQL/Redis, durable module files; no production doubles"
        )
        results["result"] = "PASS"
        print(json.dumps(results, indent=2), flush=True)
    finally:
        for service in reversed(list(processes)):
            stop(service)
        for handle in handles:
            handle.close()
        http.close()
        (out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
        artifacts = root / ".runtime" / "ci" / "native"
        artifacts.mkdir(parents=True, exist_ok=True)
        (artifacts / "results.json").write_text(json.dumps(results, indent=2) + "\n")
        for path in out.glob("*.log"):
            text = path.read_text(encoding="utf-8", errors="replace")
            for secret in [token, jwt, database_url.password or "", env["DATABASE_URL"]]:
                if secret:
                    text = text.replace(secret, "[REDACTED]")
            (artifacts / path.name).write_text(text, encoding="utf-8")

    with psycopg.connect(master, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
