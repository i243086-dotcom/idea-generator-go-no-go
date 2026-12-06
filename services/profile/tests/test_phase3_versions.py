"""Actual isolated M2 persistence tests; synthetic inputs, real deterministic M11."""
import json
from pathlib import Path

from schemas import VerdictRequest
from services.verdict.app import decide_canonical


def complete(client, profile):
    run = client.post('/internal/runs', json={"user_id": profile['user_id'],
        "idea_text": "Synthetic original student project", "profile_version": 1},
        headers={"Idempotency-Key": "p3-original"}).json()
    url = f"/internal/runs/{run['run_id']}?user_id={profile['user_id']}"
    assert client.patch(url, json={"expected_state": "queued", "state": "running"}).status_code == 200
    payload = json.loads(Path('tests/schemas/fixtures/complete.json').read_text())
    payload.update(idea_id=run['idea_id'], run_id=run['run_id'], version=1, profile=profile)
    result = decide_canonical(VerdictRequest.model_validate(payload))
    assert client.patch(url, json={"expected_state": "running", "state": "completed",
                                  "result": result.model_dump(mode='json')}).status_code == 200
    return run


def test_actual_version_two_and_idempotent_replay(client, profile):
    first = complete(client, profile)
    url = f"/internal/runs/{first['run_id']}/versions"
    payload = {"user_id": profile['user_id'], "profile_version": 1,
               "idea_text": "Synthetic narrowed student project for lab teams", "reason": "whatif"}
    headers = {"Idempotency-Key": "p3-version-two"}
    second = client.post(url, json=payload, headers=headers)
    assert second.status_code == 201
    assert second.json()['version'] == 2 and second.json()['idea_id'] == first['idea_id']
    assert second.json()['run_id'] != first['run_id']
    replay = client.post(url, json=payload, headers=headers)
    assert replay.status_code == 200 and replay.json() == second.json()
    assert client.post(url, json=payload | {"user_id": "other"}, headers=headers).status_code == 404


def test_approval_decline_is_durable_and_cannot_be_changed(client, profile):
    first = complete(client, profile)
    url = f"/internal/runs/{first['run_id']}/deep-search-decision"
    decision = {"user_id": profile['user_id'], "approve": False, "max_cards": 20}
    assert client.post(url, json=decision).json() == {"created": True}
    assert client.post(url, json=decision).json() == {"created": False}
    assert client.post(url, json=decision | {"approve": True}).status_code == 409


def test_unchanged_clarification_rejected(client, profile):
    first = complete(client, profile)
    response = client.post(f"/internal/runs/{first['run_id']}/versions", json={
        "user_id": profile['user_id'], "profile_version": 1,
        "idea_text": first['idea_text'], "reason": "clarification"},
        headers={"Idempotency-Key": "p3-no-change"})
    assert response.status_code == 422
