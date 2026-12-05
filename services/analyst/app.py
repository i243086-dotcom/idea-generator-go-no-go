"""M7 deterministic spherical clustering and descriptive, uncertainty-aware trends."""

from __future__ import annotations

import calendar
import hashlib
import json
import math
import os
import re
import sqlite3
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from fastapi import Depends, FastAPI, Request

from schemas import GapRecord, MonthlyCount, NicheResult, TrendResponse
from services.common.http import ServiceError, install_errors
from services.common.sqlite_health import writable

TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
KB_URL = os.environ.get("KB_URL", "http://kb:8000").rstrip("/")
STORE = Path(os.environ.get("ANALYST_STORE", ".runtime/analyst/niches.sqlite3"))
app = FastAPI(title="M7 niches and trends", docs_url=None, redoc_url=None)
install_errors(app)
STOP = set(
    "the a an and or for with to of in on by from is are your you it its this that at as be into using use new tool open source simple based can data app application project code api self hosted platform".split()
)


def authorize(request: Request) -> None:
    import hmac

    if len(TOKEN) < 32 or not hmac.compare_digest(
        TOKEN.encode(), request.headers.get("X-Internal-Token", "").encode()
    ):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


def month_axis(start: date, end: date) -> list[str]:
    result = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        result.append(f"{year:04}-{month:02}")
        month += 1
        if month == 13:
            year += 1
            month = 1
    return result


def analyze(
    records: list[dict[str, Any]], version: str, today: date | None = None
) -> TrendResponse:
    today = today or datetime.now(timezone.utc).date()
    if not records:
        return TrendResponse(
            corpus_version=version,
            algorithm_version="spherical-kmeans-monthly-v1",
            niches=[],
            generated_at=datetime.now(timezone.utc),
        )
    records = sorted(records, key=lambda row: row["id"])
    vectors = np.array([json.loads(row["embedding"]) for row in records], dtype=np.float32)
    vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
    k = min(12, max(1, round(math.sqrt(len(records) / 25))))
    # Deterministic farthest-first seeds, fixed iterations and stable row ordering.
    seeds = [0]
    for _ in range(1, k):
        similarity = (vectors @ vectors[seeds].T).max(axis=1)
        seeds.append(int(np.argmin(similarity)))
    centroids = vectors[seeds].copy()
    assignment = np.zeros(len(records), dtype=np.int64)
    for _ in range(20):
        changed = np.argmax(vectors @ centroids.T, axis=1)
        if np.array_equal(changed, assignment) and _:
            break
        assignment = changed
        for index in range(k):
            members = vectors[assignment == index]
            if len(members):
                centroid = members.mean(axis=0)
                centroids[index] = centroid / max(float(np.linalg.norm(centroid)), 1e-12)
    niches = []
    for index in range(k):
        members = [row for row, label in zip(records, assignment, strict=True) if label == index]
        if not members:
            continue
        words = Counter(
            word
            for row in members
            for word in re.findall(r"[a-z][a-z0-9-]{2,}", row["data"]["summary"].lower())
            if word not in STOP
        )
        labels = [
            word for word, _count in sorted(words.items(), key=lambda pair: (-pair[1], pair[0]))[:3]
        ]
        name = " / ".join(labels) or "Unclassified projects"
        dated = [
            (row, date.fromisoformat(row["data"]["published_at"]))
            for row in members
            if row["data"]["published_at"]
        ]
        monthly_mentions = Counter(published.strftime("%Y-%m") for _, published in dated)
        monthly_launches = Counter(
            published.strftime("%Y-%m")
            for row, published in dated
            if row["provenance"]["publication_kind"] == "product_post"
        )
        first = min((published for _, published in dated), default=today)
        axis = month_axis(first, today)
        # Last six COMPLETE calendar months; never use collection timestamps as publication.
        previous_month = today.replace(day=1)
        end_year, end_month = previous_month.year, previous_month.month - 1
        if end_month == 0:
            end_year -= 1
            end_month = 12
        end = date(end_year, end_month, calendar.monthrange(end_year, end_month)[1])
        begin_year, begin_month = end.year, end.month - 5
        if begin_month <= 0:
            begin_year -= 1
            begin_month += 12
        six = month_axis(date(begin_year, begin_month, 1), end)
        counts = np.array([monthly_mentions[month] for month in six], dtype=float)
        enough = (
            sum(counts) >= 12
            and len({published.strftime("%Y-%m") for _, published in dated} & set(six)) >= 3
        )
        slope = float(np.polyfit(np.arange(6), counts, 1)[0]) if enough else None
        normalized = slope / max(float(counts.mean()), 1) if slope is not None else None
        trend = (
            "rising"
            if normalized is not None and normalized > 0.15
            else "saturated"
            if normalized is not None
            and normalized <= 0.15
            and len(members) >= 100
            and counts.mean() >= 10
            else "flat"
            if normalized is not None
            else "insufficient_data"
        )
        evidence_ids = [row["evidence_id"] for row in members[:10]]
        gaps = []
        for row in members:
            quote = row["quote"]
            if re.search(r"(?i)\b(wish|looking for|missing|lack of|would like|need a)\b", quote):
                gaps.append(
                    GapRecord(
                        description="Observed request-language in source: " + quote[:500],
                        evidence_ids=[row["evidence_id"]],
                        source_urls=[row["data"]["url"]],
                        interpretation="observed_request",
                        limitation="Keyword-identified request, not proof of an unmet market need; independent corroboration required",
                    )
                )
                if len(gaps) == 5:
                    break
        limitations = [
            "Convenience sample, not an exhaustive market census; mentions measure observed source records.",
            "Repository creation/submission dates are not verified product launches; only Product Hunt announcement posts counted as launches.",
            "Saturated means a dense, non-growing observed sample, not demonstrated market saturation.",
            "No funding, complaints or product gaps are inferred without source evidence.",
        ]
        if not enough:
            limitations.append(
                "Fewer than12 dated observations across3 of the last6 complete months; trend cannot be established."
            )
        niches.append(
            NicheResult(
                id="niche_" + hashlib.sha256(records[seeds[index]]["id"].encode()).hexdigest()[:20],
                name=name,
                size=len(members),
                monthly=[
                    MonthlyCount(
                        month=month,
                        mentions=monthly_mentions[month],
                        launches=monthly_launches[month]
                        if any(
                            row["provenance"]["publication_kind"] == "product_post"
                            for row in members
                        )
                        else None,
                    )
                    for month in axis
                ],
                trend=trend,
                trend_slope=slope,
                confidence=min(1, len(dated) / max(len(members), 1))
                * min(1, float(counts.sum()) / 30)
                if enough
                else 0,
                evidence_ids=evidence_ids,
                gaps=gaps,
                limitations=limitations,
                member_card_ids=[row["id"] for row in members],
            )
        )
    return TrendResponse(
        corpus_version=version,
        algorithm_version="spherical-kmeans-monthly-v1",
        niches=niches,
        generated_at=datetime.now(timezone.utc),
    )


@app.get("/niches", response_model=TrendResponse, dependencies=[Depends(authorize)])
def niches() -> TrendResponse:
    try:
        with httpx.Client(timeout=30, trust_env=False, headers={"X-Internal-Token": TOKEN}) as http:
            response = http.get(KB_URL + "/stats")
            response.raise_for_status()
            version = response.json()["corpus_version"]
            STORE.parent.mkdir(parents=True, exist_ok=True)
            db = sqlite3.connect(STORE, timeout=5)
            try:
                with db:
                    db.execute(
                        "CREATE TABLE IF NOT EXISTS snapshots(version TEXT PRIMARY KEY,data TEXT)"
                    )
                    cached = db.execute(
                        "SELECT data FROM snapshots WHERE version=?", (version,)
                    ).fetchone()
                    if cached:
                        return TrendResponse.model_validate_json(cached[0])
                    records = []
                    offset = 0
                    while True:
                        response = http.get(
                            KB_URL + "/internal/cards", params={"offset": offset, "limit": 500}
                        )
                        response.raise_for_status()
                        data = response.json()
                        if data["corpus_version"] != version:
                            raise ServiceError(
                                409, "corpus_changed", "Corpus changed during analysis; retry", True
                            )
                        records.extend(data["records"])
                        offset = data["next_offset"]
                        if offset is None:
                            break
                        if offset > 10000:
                            raise ServiceError(
                                413, "analysis_batch_limit", "Local analysis capped at10000 cards"
                            )
                    result = analyze(records, version)
                    response = http.post(
                        KB_URL + "/internal/niches",
                        json={
                            "expected_corpus_version": version,
                            "memberships": [
                                {"card_id": card_id, "niche_id": niche.id}
                                for niche in result.niches
                                for card_id in niche.member_card_ids
                            ],
                        },
                    )
                    response.raise_for_status()
                    result.corpus_version = response.json()["corpus_version"]
                    db.execute(
                        "INSERT OR REPLACE INTO snapshots VALUES(?,?)",
                        (result.corpus_version, result.model_dump_json()),
                    )
                    return result
            finally:
                db.close()
    except (httpx.HTTPError, OSError, sqlite3.Error):
        raise ServiceError(
            503,
            "analysis_unavailable",
            "Knowledge-base dependency or analysis storage unavailable",
            True,
        ) from None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if len(TOKEN) < 32:
        raise ServiceError(503, "analyst_not_ready", "Authentication unavailable", True)
    try:
        writable(STORE)
        with httpx.Client(timeout=5, trust_env=False) as http:
            http.get(KB_URL + "/ready").raise_for_status()
    except (OSError, sqlite3.Error, ValueError, httpx.HTTPError):
        raise ServiceError(
            503, "analyst_not_ready", "Knowledge-base dependency unavailable", True
        ) from None
    return {"status": "ready"}
