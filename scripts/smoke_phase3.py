"""Isolated real HTTP smoke against the local Compose gateway; creates one test user."""

from __future__ import annotations

import json
import os
import secrets
import time
import uuid

import httpx


def main() -> None:
    base = os.getenv("SMOKE_BASE_URL", "http://127.0.0.1:8080/api").rstrip("/")
    email = f"phase3-smoke-{uuid.uuid4().hex}@example.com"
    password = secrets.token_urlsafe(24)
    with httpx.Client(timeout=45, trust_env=False) as http:
        register = http.post(base + "/auth/register", json={"email": email, "password": password})
        register.raise_for_status()
        login = http.post(base + "/auth/login", json={"email": email, "password": password})
        login.raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        saved = http.put(base + "/profile", headers=headers, json={
            "skills": ["Python"], "interests": ["developer tools"],
            "hours_per_week": 10, "weeks_available": 8, "team_size": 2,
            "compute": "laptop", "goal": "course_project", "expected_version": 0,
        })
        saved.raise_for_status()
        version = saved.json()["profile_version"]
        discovery = http.post(base + "/discover", headers=headers, json={
            "query": "AI", "profile_version": version,
        })
        if not discovery.is_success:
            print(json.dumps({"discovery_error_status": discovery.status_code,
                              "discovery_error": discovery.json().get("error", {}).get("code")}))
        discovery.raise_for_status()
        start = http.post(base + "/validate", headers={**headers, "Idempotency-Key": uuid.uuid4().hex}, json={
            "title": "Developer study planner", "idea_text": "student developer productivity",
            "profile_version": version,
        })
        start.raise_for_status()
        run_id = start.json()["run_id"]
        run = None
        for _ in range(30):
            response = http.get(base + "/runs/" + run_id, headers=headers)
            response.raise_for_status()
            run = response.json()
            if run["state"] in ("completed", "failed", "cancelled"):
                break
            time.sleep(1)
        assert run is not None
        history = http.get(base + "/history", headers=headers)
        history.raise_for_status()
        assert any(item["run_id"] == run_id for item in history.json())
        cross_user = http.get(base + "/history")
        assert cross_user.status_code == 401
        output = {
            "registration": register.status_code, "login": login.status_code,
            "profile_version": version, "discovery": discovery.status_code,
            "discovery_proposals": len(discovery.json()["proposals"]),
            "discovery_evidence": len(discovery.json()["evidence"]),
            "discovery_first_rank": discovery.json()["proposals"][0]["rank"] if discovery.json()["proposals"] else None,
            "discovery_first_verdict": discovery.json()["proposals"][0]["verdict"]["verdict"] if discovery.json()["proposals"] else None,
            "run_state": run["state"],
            "run_error": run.get("error", {}).get("code") if run.get("error") else None,
            "verdict": run["result"]["verdict"] if run.get("result") else None,
            "history_count": len(history.json()),
            "unauthorized_history": cross_user.status_code,
        }
        if run["state"] == "completed":
            whatif = http.get(base + f"/runs/{run_id}/whatif", headers=headers)
            whatif.raise_for_status()
            output["whatif_hypothetical"] = whatif.json().get("hypothetical")
            output["whatif_suggestions"] = len(whatif.json().get("suggestions", []))
            evidence = http.get(base + f"/runs/{run_id}/evidence", headers=headers)
            evidence.raise_for_status()
            output["validation_evidence"] = len(evidence.json()["results"])
            replay = http.get(base + f"/runs/{run_id}/events", headers=headers, timeout=10)
            replay.raise_for_status()
            output["sse_done"] = "event: done" in replay.text
            if evidence.json()["results"]:
                item = evidence.json()["results"][0]["evidence"]
                challenge = http.post(base + f"/runs/{run_id}/challenge", headers=headers, json={
                    "text": item["quote"], "evidence_ids": [item["evidence_id"]],
                })
                challenge.raise_for_status()
                output["challenge_status"] = challenge.json()["findings"][0]["status"]
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
