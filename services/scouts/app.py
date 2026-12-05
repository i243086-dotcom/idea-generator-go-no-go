"""M4 bounded official-source adapters; all source requests go through authenticated M5."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import httpx
from fastapi import Depends, FastAPI, Request

from schemas import (
    CollectedCard,
    FetchRequest,
    FetchResponse,
    IdeaCard,
    ScoutRequest,
    ScoutResult,
    SourceProvenance,
)
from services.common.http import ServiceError, install_errors
from services.common.sqlite_health import writable

TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
TOOLS_URL = os.environ.get("TOOLS_URL", "http://tools:8000").rstrip("/")
STORE = Path(os.environ.get("SCOUT_STORE", ".runtime/scouts/checkpoints.sqlite3"))
app = FastAPI(title="M4 scouts", docs_url=None, redoc_url=None)
install_errors(app)


def authorize(request: Request) -> None:
    import hmac

    if len(TOKEN) < 32 or not hmac.compare_digest(
        TOKEN.encode(), request.headers.get("X-Internal-Token", "").encode()
    ):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


def save_checkpoint(identity: str, cursor: str | None) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STORE, timeout=5)
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS checkpoints (id TEXT PRIMARY KEY,cursor TEXT,updated_at TEXT)"
            )
            db.execute(
                "INSERT OR REPLACE INTO checkpoints VALUES(?,?,?)",
                (identity, cursor, datetime.now(timezone.utc).isoformat()),
            )
    finally:
        db.close()


def fetch(
    http: httpx.Client, item: ScoutRequest, operation: str, parameters: dict[str, Any], index: int
) -> FetchResponse:
    request = FetchRequest(
        source=item.source,
        operation=operation,
        parameters=parameters,
        run_id=item.run_id,
        step_id=item.step_id + index,
    )
    for attempt in range(3):
        response = http.post(TOOLS_URL + "/fetch", json=request.model_dump(mode="json"))
        if response.status_code == 429 and attempt < 2:
            # M5 retains authoritative source cooldown; no key rotation or rate bypass.
            time.sleep(7 if item.source == "github" else 1.5)
            continue
        if response.status_code != 200:
            raise ServiceError(
                response.status_code,
                "scout_source_failure",
                "Controlled source collection failed; checkpoint preserved",
                response.status_code >= 500 or response.status_code == 429,
            )
        return FetchResponse.model_validate_json(response.content)
    raise ServiceError(429, "scout_rate_limit", "Source remains rate limited", True)


def collected(item: ScoutRequest, record: dict[str, Any], fetched_at: datetime) -> CollectedCard:
    source_id = str(record["id"])
    if item.source == "hackernews":
        if (
            record.get("dead")
            or record.get("deleted")
            or record.get("type") != "story"
            or not record.get("title", "").lower().startswith("show hn:")
        ):
            raise ValueError("not_public_project_submission")
        title = str(record["title"])
        summary = title.removeprefix("Show HN:").strip()
        text = (summary + " " + str(record.get("text", ""))).strip()
        url = "https://news.ycombinator.com/item?id=" + source_id
        published = datetime.fromtimestamp(int(record["time"]), timezone.utc).date()
        tags = []
        publication = "submission"
        product_url = record.get("url")
        license_id = None
    elif item.source == "github":
        if (
            record.get("private")
            or record.get("fork")
            or record.get("archived")
            or not record.get("description")
        ):
            raise ValueError("not_public_original_described_repository")
        title = str(record["full_name"])
        summary = str(record["description"])
        text = title + " — " + summary
        tags = [str(x) for x in record.get("topics", [])][:30]
        url = str(record["html_url"])
        product_url = record.get("homepage") or None
        published = datetime.fromisoformat(record["created_at"].replace("Z", "+00:00")).date()
        publication = "repository_created"
        license_id = (record.get("license") or {}).get("spdx_id")
    else:
        title = str(record["name"])
        summary = str(record.get("tagline") or record.get("description") or "")
        text = (title + " — " + summary + " " + str(record.get("description") or "")).strip()
        url = str(record["url"])
        product_url = record.get("website")
        published = datetime.fromisoformat(record["createdAt"].replace("Z", "+00:00")).date()
        tags = [str(e["node"]["slug"]) for e in record.get("topics", {}).get("edges", [])][:30]
        publication = "product_post"
        license_id = None
    if not title or not summary or len(summary) < 8 or "[Source field quarantined:" in text:
        raise ValueError("empty_or_quarantined_description")
    # Canonical identities are source identifiers, not source counts or chunk counts.
    identity = "card_" + item.source + "_" + source_id
    group = (
        "origin_"
        + hashlib.sha256((str(product_url or url).lower().rstrip("/")).encode()).hexdigest()[:24]
    )
    card = IdeaCard(
        id=identity,
        name=title[:256],
        summary=summary[:10000],
        problem="Not explicitly established by source; requires evidence-backed analysis",
        customer="Not explicitly established by source; requires evidence-backed analysis",
        niche_tags=tags,
        stage="unknown",
        funding_usd=None,
        source=item.source,
        url=url,
        published_at=published,
        fetched_at=fetched_at,
        text=text[:200000],
    )
    provenance = SourceProvenance(
        source=item.source,
        source_id=source_id,
        source_url=url,
        product_url=product_url,
        publication_kind=publication,
        source_group_id=group,
        fetched_at=fetched_at,
        attribution=item.source + " public API; original source linked",
        redistribution="local_only",
        license_id=license_id,
    )
    return CollectedCard(card=card, provenance=provenance)


@app.post("/scout", response_model=ScoutResult, dependencies=[Depends(authorize)])
def scout(item: ScoutRequest) -> ScoutResult:
    cards = []
    rejected = 0
    errors = []
    next_cursor = None
    fetched = 0
    records: list[tuple[dict[str, Any], datetime]] = []
    checkpoint = (
        "scout_" + hashlib.sha256((item.source + "|" + item.query).encode()).hexdigest()[:24]
    )
    with httpx.Client(
        headers={"X-Internal-Token": TOKEN}, timeout=httpx.Timeout(90, connect=5), trust_env=False
    ) as http:
        if item.source == "hackernews":
            response = fetch(http, item, "hn_list", {}, 0)
            if not isinstance(response.data, list):
                raise ServiceError(502, "invalid_source", "HN list is invalid")
            try:
                offset = int(item.cursor or "0")
            except ValueError:
                raise ServiceError(
                    422, "invalid_cursor", "HN cursor must be a nonnegative offset"
                ) from None
            if offset < 0:
                raise ServiceError(422, "invalid_cursor", "HN cursor must be nonnegative")
            ids = response.data[offset : offset + item.limit]
            records = []
            for index, number in enumerate(ids):
                try:
                    fetched_item = fetch(http, item, "hn_item", {"id": number}, index + 1)
                    if isinstance(fetched_item.data, dict):
                        records.append((fetched_item.data, fetched_item.fetched_at))
                    else:
                        rejected += 1
                except (ServiceError, httpx.HTTPError) as exc:
                    # Do not advance beyond a failed item: caller can resume without losing it.
                    errors.append(type(exc).__name__)
                    next_cursor = str(offset + index)
                    break
            else:
                next_cursor = (
                    str(offset + len(ids)) if offset + len(ids) < len(response.data) else None
                )
            fetched = len(records)
        elif item.source == "github":
            try:
                parts = (item.cursor or "1:0").split(":")
                page = int(parts[0])
                offset = int(parts[1]) if len(parts) == 2 else 0
                if len(parts) > 2 or not 1 <= page <= 10 or not 0 <= offset < 100:
                    raise ValueError("Invalid cursor")
            except ValueError:
                raise ServiceError(422, "invalid_cursor", "GitHub cursor must be a page") from None
            response = fetch(
                http,
                item,
                "github_search",
                {"query": item.query or "stars:>=50 license:mit", "page": page},
                0,
            )
            if not isinstance(response.data, dict) or not isinstance(
                response.data.get("items"), list
            ):
                raise ServiceError(502, "invalid_source", "GitHub search is invalid")
            items = cast(list[dict[str, Any]], response.data["items"])
            records = [
                (record, response.fetched_at)
                for record in items[offset : offset + item.limit]
                if isinstance(record, dict)
            ]
            fetched = len(records)
            end = offset + item.limit
            next_cursor = (
                f"{page}:{end}"
                if end < len(items)
                else f"{page + 1}:0"
                if len(items) == 100 and page < 10
                else None
            )
        else:
            response = fetch(
                http,
                item,
                "producthunt_posts",
                {"after": item.cursor, "limit": min(item.limit, 20)},
                0,
            )
            try:
                posts = cast(dict[str, Any], response.data)["data"]["posts"]
                records = [(edge["node"], response.fetched_at) for edge in posts["edges"]]
                fetched = len(records)
                next_cursor = (
                    posts["pageInfo"]["endCursor"] if posts["pageInfo"]["hasNextPage"] else None
                )
            except (TypeError, KeyError):
                raise ServiceError(
                    502, "invalid_source", "Product Hunt result is invalid"
                ) from None
        for record, fetched_at in records:
            try:
                cards.append(collected(item, record, fetched_at))
            except (ValueError, KeyError, TypeError):
                rejected += 1
    if next_cursor == item.cursor and not cards:
        raise ServiceError(
            503, "scout_no_progress", "Source batch failed without progress; retry checkpoint", True
        )
    save_checkpoint(checkpoint, next_cursor)
    return ScoutResult(
        source=item.source,
        cards=cards,
        next_cursor=next_cursor,
        fetched=fetched,
        rejected=rejected,
        errors=errors,
        checkpoint_id=checkpoint,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if len(TOKEN) < 32:
        raise ServiceError(503, "scouts_not_ready", "Authentication unavailable", True)
    try:
        writable(STORE)
        with httpx.Client(timeout=5, trust_env=False) as http:
            http.get(TOOLS_URL + "/ready").raise_for_status()
    except (OSError, sqlite3.Error, ValueError, httpx.HTTPError):
        raise ServiceError(
            503, "scouts_not_ready", "Tool dependency/storage unavailable", True
        ) from None
    return {"status": "ready"}
