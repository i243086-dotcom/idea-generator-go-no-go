"""M5 controlled official-source connectors. This module is the only runtime internet exit."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import sqlite3
import threading
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager, contextmanager, suppress
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import Depends, FastAPI, Request

from schemas import (
    FetchRequest,
    FetchResponse,
    HostedGenerateRequest,
    HostedGenerateResponse,
    TraceRecord,
)
from services.common.http import ServiceError, install_errors
from services.common.sqlite_health import writable
from services.tools import security
from services.tools.robots import allowed as robots_allowed

TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
STORE = Path(os.environ.get("TOOLS_STORE", ".runtime/tools/state.sqlite3"))
_SCHEMA_READY: set[Path] = set()
_SCHEMA_LOCK = threading.Lock()
UA = "IdeaGeneratorAcademic/2.0 (+https://github.com/i243086-dotcom/idea-generator-go-no-go)"


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    async def drain() -> None:
        while True:
            try:
                await asyncio.to_thread(flush_traces)
            except (OSError, sqlite3.Error):
                pass  # Durable outbox is retained; storage readiness reports errors.
            await asyncio.sleep(5)

    worker = asyncio.create_task(drain())
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker


app = FastAPI(title="M5 controlled tools", docs_url=None, redoc_url=None, lifespan=lifespan)
install_errors(app)


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STORE, timeout=5)
    try:
        with _SCHEMA_LOCK:
            if STORE not in _SCHEMA_READY:
                db.execute("PRAGMA journal_mode=WAL")
                db.executescript("""CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, expires REAL, data TEXT);
                  CREATE TABLE IF NOT EXISTS rate (source TEXT PRIMARY KEY, next_request REAL);
                  CREATE TABLE IF NOT EXISTS outbox (key TEXT PRIMARY KEY, data TEXT);
                  CREATE TABLE IF NOT EXISTS seen (key TEXT PRIMARY KEY);
                  CREATE TABLE IF NOT EXISTS step_fingerprints (key TEXT PRIMARY KEY,hash TEXT NOT NULL);""")
                _SCHEMA_READY.add(STORE)
        with db:
            yield db
    finally:
        db.close()


def get_cache(key: str) -> Any:
    with connection() as db:
        row = db.execute(
            "SELECT data FROM cache WHERE key=? AND expires>?", (key, time.time())
        ).fetchone()
    return json.loads(row[0]) if row else None


def put_cache(key: str, data: Any, ttl: int) -> None:
    with connection() as db:
        db.execute(
            "INSERT OR REPLACE INTO cache VALUES(?,?,?)", (key, time.time() + ttl, json.dumps(data))
        )


def reserve(source: str, interval: float) -> None:
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT next_request FROM rate WHERE source=?", (source,)).fetchone()
        now = time.time()
        if row and row[0] > now:
            raise ServiceError(
                429,
                "source_rate_limit",
                f"Source limit active; retry after {max(1, int(row[0] - now) + 1)} seconds",
                True,
            )
        db.execute("INSERT OR REPLACE INTO rate VALUES(?,?)", (source, now + interval))


def cooldown(source: str, seconds: float) -> None:
    with connection() as db:
        db.execute(
            "INSERT INTO rate VALUES(?,?) ON CONFLICT(source) DO UPDATE SET next_request=MAX(rate.next_request,excluded.next_request)",
            (source, time.time() + seconds),
        )


def retry_after(value: str) -> float:
    try:
        delay = float(value)
        return max(1, delay) if math.isfinite(delay) else 60
    except ValueError:
        try:
            return max(1, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 60


def source_delay(metadata: dict[str, str]) -> float:
    """Honor both official retry hints; never shorten the provider's cooldown."""
    delay = retry_after(metadata.get("retry-after", "60"))
    try:
        reset = float(metadata.get("x-ratelimit-reset", "0"))
        if math.isfinite(reset):
            delay = max(delay, reset - time.time())
    except ValueError:
        pass
    return delay


def connector(item: FetchRequest) -> tuple[str, dict[str, str], bytes | None, float]:
    p = item.parameters
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if item.operation == "hn_list":
        if p:
            raise ServiceError(422, "invalid_connector_parameters", "HN list takes no parameters")
        return "https://hacker-news.firebaseio.com/v0/showstories.json", headers, None, 0.3
    if item.operation == "hn_item":
        number = p.get("id")
        if set(p) != {"id"} or type(number) is not int or not 1 <= number <= 999_999_999_999:
            raise ServiceError(
                422, "invalid_connector_parameters", "A positive HN item ID is required"
            )
        return f"https://hacker-news.firebaseio.com/v0/item/{number}.json", headers, None, 0.3
    if item.operation == "github_search":
        query, page = p.get("query"), p.get("page", 1)
        if (
            set(p) - {"query", "page"}
            or not isinstance(query, str)
            or not 1 <= len(query) <= 200
            or type(page) is not int
            or not 1 <= page <= 10
            or not re.fullmatch(r"[\w .:/+>=\-]+", query)
        ):
            raise ServiceError(
                422, "invalid_connector_parameters", "Invalid bounded repository search"
            )
        # Force public repositories only; caller cannot override private/fork constraints.
        query += " is:public fork:false archived:false"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
        return (
            "https://api.github.com/search/repositories?"
            + urlencode({"q": query, "per_page": 100, "page": page, "sort": "stars"}),
            headers,
            None,
            6.5,
        )
    if set(p) - {"after", "limit"} or (
        p.get("after") is not None and not isinstance(p["after"], str)
    ):
        raise ServiceError(422, "invalid_connector_parameters", "Invalid Product Hunt cursor")
    limit = p.get("limit", 50)
    if type(limit) is not int or not 1 <= limit <= 100 or len(str(p.get("after", ""))) > 256:
        raise ServiceError(422, "invalid_connector_parameters", "Invalid Product Hunt batch")
    token = os.environ.get("PRODUCTHUNT_TOKEN")
    if not token:
        raise ServiceError(
            503,
            "source_credentials_required",
            "Product Hunt developer token is not configured",
            False,
        )
    headers |= {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    query = """query Posts($after:String,$first:Int!){posts(first:$first,after:$after,order:NEWEST){
      edges{cursor node{id name tagline description url website createdAt topics(first:10){edges{node{name slug}}}}}
      pageInfo{hasNextPage endCursor}}}"""
    body = json.dumps(
        {"query": query, "variables": {"after": p.get("after"), "first": limit}}
    ).encode()
    return "https://api.producthunt.com/v2/api/graphql", headers, body, 1.2


def robots(url: str, headers: dict[str, str]) -> None:
    host = urlsplit(url).hostname
    key = "robots:" + str(host)
    rules = get_cache(key)
    if rules is None:
        try:
            status, _, raw = security.request(
                f"https://{host}/robots.txt", {"User-Agent": UA}, max_bytes=128_000
            )
        except OSError:
            raise ServiceError(
                503, "robots_unavailable", "Cannot verify source robots policy", True
            ) from None
        if status in {401, 403}:
            raise ServiceError(403, "robots_denied", "Source robots access denied")
        if status in {404, 410}:
            rules = ""  # RFC9309: unavailable robots permits access, never a bypass of API terms.
        elif status == 200:
            rules = raw.decode("utf-8", errors="replace")
        else:
            raise ServiceError(
                503, "robots_unavailable", "Cannot verify source robots policy", True
            )
        put_cache(key, rules, 21600)
    if not robots_allowed(rules, url, UA):
        raise ServiceError(403, "robots_denied", "Source robots policy disallows this endpoint")


def flush_traces() -> None:
    with connection() as db:
        pending = db.execute("SELECT key,data FROM outbox ORDER BY rowid LIMIT 20").fetchall()
    if not pending:
        return
    url = os.environ.get("AGENTOPS_URL", "http://agentops:8000")
    try:
        with httpx.Client(timeout=5, trust_env=False) as client:
            for key, data in pending:
                response = client.post(
                    url + "/trace", headers={"X-Internal-Token": TOKEN}, content=data
                )
                response.raise_for_status()
                with connection() as db:
                    db.execute("DELETE FROM outbox WHERE key=?", (key,))
    except httpx.HTTPError:
        pass  # Persisted outbox remains; subsequent fetch/readiness/metrics attempts drain it.


@app.middleware("http")
async def bounded_body(request: Request, call_next: Any) -> Any:
    if request.method == "POST":
        chunks = []
        length = 0
        async for chunk in request.stream():
            chunks.append(chunk)
            length += len(chunk)
            if length <= 8192:
                continue
            from fastapi.responses import JSONResponse

            return JSONResponse(
                {
                    "error": {
                        "code": "request_too_large",
                        "message": "Fetch request exceeds size limit",
                        "retryable": False,
                    }
                },
                status_code=413,
            )
        request._body = b"".join(chunks)
    return await call_next(request)


def authorize(request: Request) -> None:
    import hmac

    if len(TOKEN) < 32 or not hmac.compare_digest(
        TOKEN.encode(), request.headers.get("X-Internal-Token", "").encode()
    ):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


@app.post("/fetch", response_model=FetchResponse, dependencies=[Depends(authorize)])
def fetch(item: FetchRequest) -> FetchResponse:
    start = time.perf_counter()
    retry_count = 0
    result = None
    failure = None
    try:
        url, headers, body, interval = connector(item)
        identity = item.run_id + ":" + str(item.step_id)
        fingerprint = hashlib.sha256(
            json.dumps(item.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()
        with connection() as db:
            db.execute(
                "INSERT OR IGNORE INTO step_fingerprints VALUES(?,?)", (identity, fingerprint)
            )
            if (
                db.execute(
                    "SELECT hash FROM step_fingerprints WHERE key=?", (identity,)
                ).fetchone()[0]
                != fingerprint
            ):
                raise ServiceError(
                    409, "tool_step_conflict", "Tool step identity already has different input"
                )
        security.validate_url(url)
        key = hashlib.sha256((url + str(body)).encode()).hexdigest()
        cached = get_cache(key)
        if cached is not None:
            result = FetchResponse.model_validate(cached)
            result.cache_hit = True
            result.retries = 0
            result.latency_ms = (time.perf_counter() - start) * 1000
            return result
        robots(url, headers)
        for attempt in range(3):
            reserve(item.source, interval)
            try:
                status, metadata, raw = security.request(url, headers, body)
            except (OSError, TimeoutError, httpx.HTTPError):
                if attempt == 2:
                    raise ServiceError(
                        504, "source_timeout", "Source timed out or could not be reached", True
                    ) from None
                retry_count += 1
                time.sleep(max(interval, 2**attempt))
                continue
            if status in {429, 403} and (
                status == 429
                or "retry-after" in metadata
                or metadata.get("x-ratelimit-remaining") == "0"
            ):
                delay = source_delay(metadata)
                cooldown(item.source, delay)
                raise ServiceError(
                    429,
                    "source_rate_limit",
                    "Source rate limit active; retry after " + str(int(delay)) + " seconds",
                    True,
                )
            if status >= 500 and attempt < 2:
                retry_count += 1
                time.sleep(max(interval, 2**attempt))
                continue
            if status != 200:
                raise ServiceError(
                    502,
                    "source_rejected",
                    "Official API rejected the request (HTTP " + str(status) + ")",
                    status >= 500,
                )
            data, count = security.sanitize(security.json_body(raw))
            if isinstance(data, dict) and data.get("errors"):
                raise ServiceError(
                    502, "source_graphql_error", "Source API returned GraphQL errors"
                )
            result = FetchResponse(
                source=item.source,
                url=url,
                data=data,
                fetched_at=datetime.now(timezone.utc),
                cache_hit=False,
                retries=retry_count,
                latency_ms=(time.perf_counter() - start) * 1000,
                sanitized_fields=count,
            )
            put_cache(key, result.model_dump(mode="json"), 3600)
            return result
        raise ServiceError(503, "source_unavailable", "Source retry budget exhausted", True)
    except ServiceError as exc:
        failure = {"code": exc.code, "message": exc.message, "retryable": exc.retryable}
        raise
    finally:
        trace = TraceRecord(
            run_id=item.run_id,
            step_id=item.step_id,
            parent_step=None,
            agent="tools",
            kind="tool_call",
            tool=item.operation,
            input={"source": item.source, "parameters": item.parameters},
            output={"sanitized_fields": result.sanitized_fields if result else 0},
            tokens_in=0,
            tokens_out=0,
            cost_usd=0,
            latency_ms=(time.perf_counter() - start) * 1000,
            retries=retry_count,
            model=None,
            cache_hit=bool(result and result.cache_hit),
            error=failure,
            ts=datetime.now(timezone.utc),
        )
        # Stable retry identity: keep the first observed tool event for this exact caller step.
        with connection() as db:
            identity = item.run_id + ":" + str(item.step_id)
            if db.execute("INSERT OR IGNORE INTO seen VALUES(?)", (identity,)).rowcount:
                db.execute("INSERT INTO outbox VALUES(?,?)", (identity, trace.model_dump_json()))
        flush_traces()


@app.post("/hosted/generate", response_model=HostedGenerateResponse, dependencies=[Depends(authorize)])
def hosted_generate(item: HostedGenerateRequest) -> HostedGenerateResponse:
    from services.tools.hosted import generate

    return generate(item)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    try:
        if len(TOKEN) < 32:
            raise ValueError("Unconfigured authentication")
        writable(STORE)
        with connection() as db:
            if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Storage integrity")
    except (OSError, sqlite3.Error, ValueError):
        raise ServiceError(
            503, "tools_not_ready", "Tool authentication or storage is unavailable", True
        ) from None
    return {"status": "ready"}


@app.get("/metrics", dependencies=[Depends(authorize)])
def metrics() -> dict[str, int]:
    flush_traces()
    with connection() as db:
        return {
            "cached_responses": db.execute(
                "SELECT COUNT(*) FROM cache WHERE expires>?", (time.time(),)
            ).fetchone()[0],
            "pending_traces": db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0],
        }
