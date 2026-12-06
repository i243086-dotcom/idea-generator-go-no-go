"""Focused live approval/clarification check using a disposable test account.

Run with hosted scoring disabled so corpus evidence is never sent externally by
this check. It does not ingest a synthetic card or modify the frozen KB.
"""

from __future__ import annotations

import json
import os
import secrets
import time
import uuid

import httpx


def completed(http: httpx.Client, base: str, headers: dict[str, str], run_id: str) -> dict:
    for _ in range(75):
        response = http.get(f"{base}/runs/{run_id}", headers=headers)
        response.raise_for_status()
        record = response.json()
        if record["state"] in {"completed", "failed", "cancelled"}:
            return record
        time.sleep(1)
    raise AssertionError("run did not reach a terminal state")


def evidence_ids(http: httpx.Client, base: str, headers: dict[str, str], run_id: str) -> set[str]:
    response = http.get(f"{base}/runs/{run_id}/evidence", headers=headers)
    response.raise_for_status()
    return {item["evidence"]["evidence_id"] for item in response.json()["results"]}


def main() -> None:
    base = os.getenv("SMOKE_BASE_URL", "http://127.0.0.1:8080/api").rstrip("/")
    email = f"phase3b-check-{uuid.uuid4().hex}@example.com"
    password = secrets.token_urlsafe(24)
    initial = "xqzxqz fictional botanical ledger"
    clarified = initial + "\nClarification from the student: AI developer study planner for Python courses"
    with httpx.Client(timeout=60, trust_env=False) as http:
        register = http.post(base + "/auth/register", json={"email": email, "password": password})
        register.raise_for_status()
        login = http.post(base + "/auth/login", json={"email": email, "password": password})
        login.raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        profile = http.put(base + "/profile", headers=headers, json={
            "skills": ["Python"], "interests": ["developer tools"],
            "hours_per_week": 10, "weeks_available": 8, "team_size": 2,
            "compute": "laptop", "goal": "course_project", "expected_version": 0,
        })
        profile.raise_for_status()
        version = profile.json()["profile_version"]
        start = http.post(base + "/validate", headers={**headers, "Idempotency-Key": uuid.uuid4().hex},
                          json={"title": "Synthetic verification idea", "idea_text": initial,
                                "profile_version": version})
        start.raise_for_status()
        first = completed(http, base, headers, start.json()["run_id"])
        assert first["state"] == "completed" and first["result"] is not None
        before = evidence_ids(http, base, headers, first["run_id"])
        decision = http.post(f"{base}/runs/{first['run_id']}/deep-search", headers=headers,
                             json={"approve": True, "max_cards": 1})
        decision.raise_for_status()
        approval = decision.json()
        assert approval["approved"] and approval["max_cards"] == 1
        assert approval["fetched"] <= 1
        replay = http.post(f"{base}/runs/{first['run_id']}/deep-search", headers=headers,
                           json={"approve": True, "max_cards": 1})
        assert replay.status_code == 409
        rerun = http.post(f"{base}/runs/{first['run_id']}/rerun",
                          headers={**headers, "Idempotency-Key": uuid.uuid4().hex},
                          json={"idea_text": clarified, "profile_version": version,
                                "reason": "clarification"})
        rerun.raise_for_status()
        second = completed(http, base, headers, rerun.json()["run_id"])
        assert second["state"] == "completed" and second["result"] is not None
        assert second["idea_text"] == clarified and second["version"] == 2
        assert second["result"]["version"] == 2 and second["idea_id"] == first["idea_id"]
        after = evidence_ids(http, base, headers, second["run_id"])
        assert before != after, "clarification did not change retrieved evidence"
        print(json.dumps({
            "first_run": first["run_id"], "second_run": second["run_id"],
            "approval": {key: approval[key] for key in ("approved", "max_cards", "fetched", "ingested")},
            "approval_replay_http": replay.status_code,
            "clarification_version": second["version"],
            "first_verdict": first["result"]["verdict"],
            "second_verdict": second["result"]["verdict"],
            "first_evidence": len(before), "second_evidence": len(after),
            "evidence_changed": before != after,
        }, indent=2))


if __name__ == "__main__":
    main()
