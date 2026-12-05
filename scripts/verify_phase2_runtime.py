"""Real Phase 2 deployment probe; creates only synthetic accounts/runs, preserves all data.

Use --mode compose or kubernetes. Credentials are read in process, never printed.
Kubernetes mode creates temporary loopback port-forwards and cleans up only those processes.
"""

import argparse
import json
import secrets
import subprocess
import time
from pathlib import Path

import httpx
from dotenv import dotenv_values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["compose", "kubernetes"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    forwards = []
    handles = []
    http = httpx.Client(timeout=40, trust_env=False)
    prefix = ["kubectl", "--context", "kind-idea-p1", "-n", "idea-validator"]
    results = {"mode": args.mode, "transport": "Actual deployment HTTP; no doubles"}
    token = dotenv_values(".env")["INTERNAL_SERVICE_TOKEN"]
    base = "http://127.0.0.1:8080/api"

    def command(words):
        return subprocess.check_output(words, text=True, encoding="utf-8", errors="replace")

    def ready(url):
        for _ in range(120):
            try:
                if http.get(url, timeout=5).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        raise RuntimeError("Deployment readiness did not succeed")

    def trace(run_id):
        if args.mode == "kubernetes":
            return http.get(
                "http://127.0.0.1:18082/runs/" + run_id + "/trace",
                headers={"X-Internal-Token": token},
            ).json()["records"]
        code = (
            "import os,json,urllib.request; r=urllib.request.Request("
            + repr("http://127.0.0.1:8000/runs/" + run_id + "/trace")
            + ",headers={'X-Internal-Token':os.environ['INTERNAL_SERVICE_TOKEN']});"
            " print(urllib.request.urlopen(r).read().decode())"
        )
        return json.loads(
            command(["docker", "compose", "exec", "-T", "agentops", "python", "-c", code])
        )["records"]

    def account():
        body = {
            "email": "deployment-" + secrets.token_hex(8) + "@example.com",
            "password": secrets.token_hex(20),
        }
        assert http.post(base + "/auth/register", json=body).status_code == 201
        response = http.post(base + "/auth/login", json=body)
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    try:
        if args.mode == "kubernetes":
            import base64

            secret = json.loads(command(prefix + ["get", "secret", "app-secrets", "-o", "json"]))
            token = base64.b64decode(secret["data"]["INTERNAL_SERVICE_TOKEN"]).decode()
            for service, port in [("ui", 18080), ("agentops", 18082)]:
                handle = open(args.output.parent / (service + "-portforward.log"), "w")
                handles.append(handle)
                forwards.append(
                    subprocess.Popen(
                        prefix
                        + [
                            "port-forward",
                            "svc/" + service,
                            f"{port}:" + ("8080" if service == "ui" else "8000"),
                        ],
                        stdout=handle,
                        stderr=subprocess.STDOUT,
                    )
                )
            base = "http://127.0.0.1:18080/api"
            ready("http://127.0.0.1:18082/ready")
        ready(base + "/ready")
        auth = account()
        profile = {
            "skills": ["python"],
            "interests": ["education"],
            "hours_per_week": 10,
            "weeks_available": 12,
            "team_size": 2,
            "goal": "course_project",
            "compute": "laptop",
            "expected_version": 0,
        }
        response = http.put(base + "/profile", json=profile, headers=auth)
        assert response.status_code == 200 and response.json()["profile_version"] == 1
        profile.update(expected_version=1, hours_per_week=12)
        response = http.put(base + "/profile", json=profile, headers=auth)
        assert response.status_code == 200 and response.json()["profile_version"] == 2
        assert http.put(base + "/profile", json=profile, headers=auth).status_code == 409
        body = {
            "idea_text": "visual code editor for programming",
            "profile_version": 2,
            "title": "Deployment verification fixture",
        }
        keyed = auth | {"Idempotency-Key": "deployment-" + secrets.token_hex(12)}
        response = http.post(base + "/validate", json=body, headers=keyed)
        assert response.status_code == 202, response.text
        run_id = response.json()["run_id"]
        with http.stream("GET", base + f"/runs/{run_id}/events", headers=auth) as stream:
            assert stream.status_code == 200
            events = "\n".join(stream.iter_lines())
        assert "event: verdict_ready" in events and "event: done" in events
        record = http.get(base + "/runs/" + run_id, headers=auth).json()
        assert record["state"] == "completed"
        assert record["result"]["verdict"] == "INSUFFICIENT_EVIDENCE"
        assert record["result"]["score"] is None
        assert all(s["status"] == "abstained" for s in record["result"]["scores"])
        traces = trace(run_id)
        assert len(traces) >= 3 and any(t["tool"] == "search_kb" for t in traces)
        assert all(t["latency_ms"] >= 0 for t in traces)
        evidence_path = base + f"/runs/{run_id}/evidence"
        evidence = http.get(evidence_path, headers=auth).json()
        assert len(evidence["results"]) > 0
        assert evidence["corpus"]["unique_cards"] >= 1500
        assert len(evidence["corpus"]["source_counts"]) >= 3
        assert "event: evidence_ready" in events
        assert (
            http.post(base + "/validate", json=body, headers=keyed).json()["state"] == "completed"
        )
        other = account()
        for path in [f"/runs/{run_id}", f"/runs/{run_id}/events", f"/runs/{run_id}/evidence"]:
            assert http.get(base + path, headers=other).status_code == 404
            assert http.get(base + path).status_code == 401
        replay = http.get(
            base + f"/runs/{run_id}/events", headers=auth | {"Last-Event-ID": "0"}
        ).text
        if args.mode == "compose":
            command(["docker", "compose", "restart", "profile", "orchestrator", "agentops", "kb", "tools", "scouts", "analyst"])
        else:
            command(
                prefix
                + [
                    "rollout",
                    "restart",
                    "deployment/profile",
                    "deployment/orchestrator",
                    "deployment/agentops",
                    "deployment/kb", "deployment/tools", "deployment/scouts", "deployment/analyst",
                ]
            )
            for service in ["profile", "orchestrator", "agentops", "kb", "tools", "scouts", "analyst"]:
                command(prefix + ["rollout", "status", "deployment/" + service, "--timeout=180s"])
            # A service port-forward is attached to the old pod; start a new owned forward.
            forwards[1].terminate()
            forwards[1].wait(timeout=10)
            forwards[1] = subprocess.Popen(
                prefix + ["port-forward", "svc/agentops", "18082:8000"],
                stdout=handles[1],
                stderr=subprocess.STDOUT,
            )
            ready("http://127.0.0.1:18082/ready")
        ready(base + "/ready")
        assert http.get(base + "/profile", headers=auth).json()["profile_version"] == 2
        assert http.get(base + "/runs/" + run_id, headers=auth).json() == record
        assert trace(run_id) == traces
        assert http.get(evidence_path, headers=auth).json() == evidence
        assert (
            http.get(base + f"/runs/{run_id}/events", headers=auth | {"Last-Event-ID": "0"}).text
            == replay
        )
        results.update(
            result="PASS",
            registration_login_profile_versions="PASS",
            actual_m2_m3_m6_m11_m13_workflow="PASS",
            evidence_count=len(evidence["results"]),
            corpus_version=evidence["corpus"]["corpus_version"],
            unique_cards=evidence["corpus"]["unique_cards"],
            source_counts=evidence["corpus"]["source_counts"],
            verdict="INSUFFICIENT_EVIDENCE",
            numerical_score=None,
            sse_event_count=events.count("event:"),
            trace_count=len(traces),
            decision_latency_ms=traces[0]["latency_ms"],
            idempotency_authentication_ownership="PASS",
            profile_run_verdict_trace_evidence_and_sse_survive_restart="PASS",
        )
    finally:
        for process in forwards:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
        for handle in handles:
            handle.close()
        http.close()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
