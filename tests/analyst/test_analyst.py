"""Synthetic dated observations test descriptive rules, not actual corpus trends."""

import importlib
import json
import sqlite3
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from services.analyst.app import analyze


def record(number, month):
    return {
        "id": f"synthetic_{number:03}",
        "data": {
            "summary": "student homework planning deadlines",
            "text": "Looking for a student planner",
            "url": "https://example.invalid/test",
            "published_at": f"2026-{month:02}-10",
        },
        "quote": "Looking for a student planner",
        "provenance": {"publication_kind": "submission"},
        "evidence_id": f"synthetic_{number:03}#c0",
        "embedding": json.dumps([1.0] + [0.0] * 383),
    }


def test_empty_and_thin_trends_never_fabricate_launches_or_confidence():
    assert analyze([], "fixture").niches == []
    result = analyze([record(1, 6), record(2, 7)], "fixture", date(2026, 12, 5))
    assert sum(niche.size for niche in result.niches) == 2
    assert all(
        niche.trend == "insufficient_data" and niche.confidence == 0 for niche in result.niches
    )
    assert all(month.launches is None for niche in result.niches for month in niche.monthly)
    assert any(niche.gaps for niche in result.niches)


def test_product_hunt_post_creation_is_not_a_verified_launch():
    post = record(1, 7)
    post["provenance"]["publication_kind"] = "product_post"
    result = analyze([post], "synthetic-post-created", date(2026, 12, 5))
    assert sum(month.mentions for n in result.niches for month in n.monthly) == 1
    assert all(month.launches is None for n in result.niches for month in n.monthly)


def test_old_algorithm_snapshot_is_not_served_after_launch_semantics_correction(
    monkeypatch, tmp_path
):
    analyst = importlib.import_module("services.analyst.app")
    post = record(1, 7)
    post["provenance"]["publication_kind"] = "product_post"
    legacy = analyze([post], "fixture")
    legacy.algorithm_version = "spherical-kmeans-monthly-v1"
    legacy.niches[0].monthly[0].launches = 25  # Explicitly synthetic stale/wrong cache.
    store = tmp_path / "analysis.sqlite3"
    with sqlite3.connect(store) as db:
        db.execute("CREATE TABLE snapshots(version TEXT PRIMARY KEY,data TEXT)")
        db.execute("INSERT INTO snapshots VALUES(?,?)", ("fixture", legacy.model_dump_json()))
    monkeypatch.setattr(analyst, "STORE", store)
    monkeypatch.setattr(analyst, "TOKEN", "s" * 64)
    monkeypatch.setattr(analyst, "KB_URL", "http://synthetic-kb")
    requests = []

    def backend(request):
        requests.append(request.url.path)
        if request.url.path == "/stats":
            return httpx.Response(200, json={"corpus_version": "fixture"})
        if request.url.path == "/internal/cards":
            return httpx.Response(
                200, json={"corpus_version": "fixture", "records": [post], "next_offset": None}
            )
        assert request.url.path == "/internal/niches"
        return httpx.Response(200, json={"corpus_version": "fixture"})

    original = httpx.Client
    monkeypatch.setattr(
        analyst.httpx,
        "Client",
        lambda **kwargs: original(transport=httpx.MockTransport(backend), **kwargs),
    )
    with TestClient(analyst.app, headers={"X-Internal-Token": "s" * 64}) as client:
        response = client.get("/niches")
        assert response.status_code == 200
        actual = response.json()
        assert actual["algorithm_version"] == "spherical-kmeans-monthly-v2"
        assert all(m["launches"] is None for n in actual["niches"] for m in n["monthly"])
        assert client.get("/niches").json() == actual
    assert requests.count("/internal/cards") == 1


@pytest.mark.parametrize(
    "counts,expected", [(range(2, 14, 2), "rising"), ([4] * 6, "flat"), ([30] * 6, "saturated")]
)
def test_actual_month_axis_and_normalized_slope(counts, expected):
    records = []
    for month, count in zip(range(6, 12), counts, strict=True):
        records.extend(record(len(records) + n, month) for n in range(count))
    result = analyze(records, "fixture", date(2026, 12, 5))
    assert sum(niche.size for niche in result.niches) == len(records)
    assert result.niches[0].trend == expected
    assert sum(month.mentions for niche in result.niches for month in niche.monthly) == len(records)
    assert result.niches[0].gaps[0].interpretation == "observed_request"
