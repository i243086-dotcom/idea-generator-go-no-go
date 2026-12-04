"""Actual PostgreSQL recovery inventory; these routes remain authenticated internal-only."""


def test_recovery_inventory_covers_queued_running_and_paginates(client, profile):
    run_ids = []
    for n in range(2):
        response = client.post("/internal/runs", json={"user_id": profile["user_id"],
            "idea_text": "Synthetic recovery inventory", "profile_version": profile["profile_version"]},
            headers={"Idempotency-Key": f"recovery-{n}"})
        assert response.status_code == 201
        run_ids.append(response.json()["run_id"])
    assert client.patch("/internal/runs/" + run_ids[1], params={"user_id": profile["user_id"]},
        json={"expected_state": "queued", "state": "running"}).status_code == 200
    cursor = None
    found = set()
    for _ in range(200):
        params = {"limit": 1}
        if cursor:
            params["cursor"] = cursor
        response = client.get("/internal/recovery/runs", params=params)
        assert response.status_code == 200
        data = response.json()
        assert len(data["records"]) <= 1
        assert all(record["state"] in {"queued", "running"} for record in data["records"])
        found.update(record["run_id"] for record in data["records"])
        cursor = data["next_cursor"]
        if cursor is None:
            break
    assert set(run_ids) <= found


def test_recovery_inventory_requires_internal_auth_and_bounded_page(client):
    assert client.get("/internal/recovery/runs", headers={"X-Internal-Token": "wrong"}).status_code == 401
    assert client.get("/internal/recovery/runs?limit=101").status_code == 422
