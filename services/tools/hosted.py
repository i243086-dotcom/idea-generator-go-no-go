"""M5-only fixed-destination hosted generation with fail-closed local quotas."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from typing import Any

from schemas import HostedGenerateRequest, HostedGenerateResponse, TraceRecord
from services.common.http import ServiceError
from services.tools import security


def _reserve(run_id: str, tokens: int) -> tuple[int, int]:
    from services.tools.app import connection

    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS hosted_budget (
            run_id TEXT PRIMARY KEY, day TEXT NOT NULL, calls INTEGER NOT NULL,
            reserved_tokens INTEGER NOT NULL, updated REAL NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS hosted_global (
            day TEXT PRIMARY KEY, calls_day INTEGER NOT NULL, minute_bucket INTEGER NOT NULL,
            calls_minute INTEGER NOT NULL, tokens_minute INTEGER NOT NULL)""")
        day = datetime.now(timezone.utc).date().isoformat()
        row = db.execute(
            "SELECT day,calls,reserved_tokens FROM hosted_budget WHERE run_id=?", (run_id,)
        ).fetchone()
        if row and row[0] == day:
            count, spent = row[1], row[2]
        else:
            count, spent = 0, 0
        max_calls = int(os.environ.get("M5_HOSTED_MAX_CALLS_PER_RUN", "6"))
        max_tokens = int(os.environ.get("M5_HOSTED_MAX_TOKENS_PER_RUN", "12000"))
        if not 1 <= max_calls <= 30 or not 512 <= max_tokens <= 100000:
            raise ServiceError(503, "invalid_hosted_budget", "Hosted budget is not configured")
        if count >= max_calls or spent + tokens > max_tokens:
            raise ServiceError(429, "hosted_budget_exhausted", "Approved run budget exhausted")
        now = time.time()
        minute = int(now // 60)
        global_row = db.execute(
            "SELECT calls_day,minute_bucket,calls_minute,tokens_minute FROM hosted_global WHERE day=?",
            (day,),
        ).fetchone()
        day_calls = int(global_row[0]) if global_row else 0
        minute_calls = int(global_row[2]) if global_row and global_row[1] == minute else 0
        minute_tokens = int(global_row[3]) if global_row and global_row[1] == minute else 0
        # Below the confirmed Groq free-tier limits (30 RPM, 8,000 TPM, 1,000 RPD).
        if day_calls >= 100 or minute_calls >= 10 or minute_tokens + tokens > 7500:
            raise ServiceError(429, "hosted_global_limit", "Conservative free-tier limit reached", True)
        db.execute(
            "INSERT INTO hosted_budget VALUES(?,?,?,?,?) ON CONFLICT(run_id) DO UPDATE SET "
            "day=excluded.day,calls=excluded.calls,reserved_tokens=excluded.reserved_tokens,updated=excluded.updated",
            (run_id, day, count + 1, spent + tokens, now),
        )
        db.execute(
            "INSERT INTO hosted_global VALUES(?,?,?,?,?) ON CONFLICT(day) DO UPDATE SET "
            "calls_day=excluded.calls_day,minute_bucket=excluded.minute_bucket,"
            "calls_minute=excluded.calls_minute,tokens_minute=excluded.tokens_minute",
            (day, day_calls + 1, minute, minute_calls + 1, minute_tokens + tokens),
        )
        return int(count) + 1, minute


def _reconcile(run_id: str, reserved: int, actual: int, minute: int) -> None:
    """Replace a successful call's conservative reservation with provider-reported usage."""
    from services.tools.app import connection

    delta = actual - reserved
    if delta == 0:
        return
    day = datetime.now(timezone.utc).date().isoformat()
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "UPDATE hosted_budget SET reserved_tokens=MAX(0,reserved_tokens+?) "
            "WHERE run_id=? AND day=?", (delta, run_id, day),
        )
        db.execute(
            "UPDATE hosted_global SET tokens_minute=MAX(0,tokens_minute+?) "
            "WHERE day=? AND minute_bucket=?", (delta, day, minute),
        )


def generate(item: HostedGenerateRequest) -> HostedGenerateResponse:
    from services.tools.app import connection, flush_traces

    if os.environ.get("M5_HOSTED_ENABLED") != "1" or os.environ.get("M5_FREE_TIER_CONFIRMED") != "1":
        raise ServiceError(503, "hosted_not_approved", "Hosted free-tier use is not approved")
    provider = os.environ.get("M5_HOSTED_PROVIDER", "groq")
    if provider not in {"groq", "gemini"}:
        raise ServiceError(503, "hosted_not_configured", "Unknown hosted provider")
    key = os.environ.get("GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY", "")
    model = os.environ.get("M5_HOSTED_MODEL", "")
    pattern = r"openai/gpt-oss-20b" if provider == "groq" else r"models/gemini-[A-Za-z0-9._-]+"
    if not key or not re.fullmatch(pattern, model):
        raise ServiceError(503, "hosted_not_configured", "Hosted model or credential unavailable")
    if sum(len(m.content) for m in item.messages) > 16000:
        raise ServiceError(413, "hosted_input_too_large", "Hosted prompt exceeds approved limit")
    if any(re.search(r"(?i)([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|-----BEGIN [A-Z ]+PRIVATE KEY-----)", m.content) for m in item.messages):
        raise ServiceError(422, "personal_or_secret_input", "Hosted input contains personal or secret data")
    fingerprint = hashlib.sha256(
        (provider + ":" + model + item.model_dump_json()).encode()
    ).hexdigest()
    with connection() as db:
        db.execute("CREATE TABLE IF NOT EXISTS hosted_cache (key TEXT PRIMARY KEY, expires REAL, data TEXT)")
        cached = db.execute(
            "SELECT data FROM hosted_cache WHERE key=? AND expires>?",
            (fingerprint, time.time()),
        ).fetchone()
    if cached:
        previous = HostedGenerateResponse.model_validate_json(cached[0])
        return previous.model_copy(update={"cache_hit": True, "tokens_in": None, "tokens_out": None})
    reserved_tokens = item.max_output_tokens + sum(
        (len(m.content.encode("utf-8")) + 2) // 3 + 64 for m in item.messages
    )
    step, minute = _reserve(item.run_id, reserved_tokens)
    started = time.perf_counter()
    error: dict[str, Any] | None = None
    result: HostedGenerateResponse | None = None
    retries = 0
    try:
        contents = [{"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]} for m in item.messages if m.role != "system"]
        system = "\n".join(m.content for m in item.messages if m.role == "system")
        body = json.dumps({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": item.max_output_tokens, "temperature": 0},
        }).encode()
        destination = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent"
        headers = {"x-goog-api-key": key, "Content-Type": "application/json", "User-Agent": "IdeaGeneratorAcademic/3.0"}
        if provider == "groq":
            destination = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "IdeaGeneratorAcademic/3.0"}
            body = json.dumps({"model": model, "messages": [m.model_dump() for m in item.messages],
                               "max_completion_tokens": item.max_output_tokens, "temperature": 0, "reasoning_effort": "low",
                               "response_format": {"type": "json_object"}}).encode()
        for attempt in range(2):
            try:
                status, _, raw = security.request(
                    destination,
                    headers,
                    body,
                    max_bytes=200_000,
                )
                break
            except (OSError, TimeoutError):
                if attempt:
                    raise
                retries = 1
                time.sleep(6)
                _reserve(item.run_id, reserved_tokens)
        if status == 429:
            raise ServiceError(429, "provider_quota", "Hosted model quota reached", True)
        if status != 200:
            # Persist only the upstream status and machine-readable error identity.
            # Provider messages can echo prompt text or request metadata.
            provider_code = None
            try:
                provider_error = security.json_body(raw).get("error", {})
                candidate = provider_error.get("code") or provider_error.get("type")
                if isinstance(candidate, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", candidate):
                    provider_code = candidate
            except (TypeError, ValueError, AttributeError):
                pass
            error = {"code": "provider_rejected", "status": status, "provider_code": provider_code}
            raise ServiceError(502, "provider_rejected", "Hosted model request failed", status >= 500)
        data = security.json_body(raw)
        try:
            if provider == "groq":
                text = data["choices"][0]["message"]["content"]
                json.loads(text)  # Reject malformed JSON even if the provider ignored JSON mode.
                usage = data.get("usage", {})
            else:
                text = "".join(p["text"] for p in data["candidates"][0]["content"]["parts"] if "text" in p)
                usage = data.get("usageMetadata", {})
            result = HostedGenerateResponse(
                text=text,
                model=model,
                tokens_in=usage.get("prompt_tokens" if provider == "groq" else "promptTokenCount"),
                tokens_out=usage.get("completion_tokens" if provider == "groq" else "candidatesTokenCount"),
                cost_usd=None,
            )
            if result.tokens_in is not None and result.tokens_out is not None:
                _reconcile(item.run_id, reserved_tokens, result.tokens_in + result.tokens_out, minute)
        except (KeyError, IndexError, TypeError, ValueError):
            raise ServiceError(502, "invalid_provider_response", "Hosted model returned no valid content") from None
        with connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO hosted_cache VALUES(?,?,?)",
                (fingerprint, time.time() + 300, result.model_dump_json()),
            )
        return result
    except (OSError, TimeoutError, sqlite3.Error) as exc:
        error = {"code": "provider_unavailable", "message": type(exc).__name__}
        raise ServiceError(503, "provider_unavailable", "Hosted model unavailable", True) from None
    except ServiceError as exc:
        if error is None:
            error = {"code": exc.code, "message": exc.message}
        raise
    finally:
        trace = TraceRecord(
            run_id=item.run_id, step_id=20000 + step, parent_step=None,
            agent="tools", kind="llm_call", tool=provider + "_generate",
            input={"model": model, "max_output_tokens": item.max_output_tokens},
            output={"returned_content": result is not None},
            tokens_in=result.tokens_in if result else None,
            tokens_out=result.tokens_out if result else None,
            cost_usd=None, latency_ms=(time.perf_counter() - started) * 1000,
            retries=retries, model=model, cache_hit=False, error=error,
            ts=datetime.now(timezone.utc),
        )
        with connection() as db:
            db.execute("INSERT OR IGNORE INTO outbox VALUES(?,?)", (f"hosted:{item.run_id}:{step}", trace.model_dump_json()))
        flush_traces()
