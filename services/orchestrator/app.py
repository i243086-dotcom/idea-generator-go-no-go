"""Thin real M2/M11/M13 workflow with durable checkpoints, replay and recovery."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
import sqlite3
import time
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

import httpx
from fastapi import FastAPI, Header, Query, Request
from fastapi.responses import StreamingResponse
from filelock import FileLock, Timeout
from pydantic import JsonValue, ValidationError

from schemas import (
    DIMENSIONS,
    Claim,
    ClaimCheckRequest,
    ClaimCheckResponse,
    DeepSearchOutcome,
    DimensionAbstention,
    DimensionResult,
    DiscoverRequest,
    DiscoverResponse,
    ErrorDetail,
    ErrorResponse,
    GateFacts,
    IngestionRun,
    IngestRequest,
    InternalDeepSearchDecision,
    InternalDiscoverInput,
    InternalRerunInput,
    InternalValidateInput,
    RecoveryRunPage,
    RunCreateRequest,
    RunPatch,
    RunRecord,
    RunStart,
    ScoutRequest,
    ScoutResult,
    SearchRequest,
    SearchResponse,
    StudentProfile,
    TraceRecord,
    TrendResponse,
    ValidationBatchRequest,
    ValidationBatchResponse,
    VerdictRequest,
    VerdictResult,
)
from services.common.engine_config import load
from services.common.http import ServiceError, install_errors
from services.orchestrator.journal import Journal

PROFILE_URL = os.environ.get("PROFILE_URL", "http://profile:8000").rstrip("/")
VERDICT_URL = os.environ.get("VERDICT_URL", "http://verdict:8000").rstrip("/")
AGENTOPS_URL = os.environ.get("AGENTOPS_URL", "http://agentops:8000").rstrip("/")
INTERNAL_TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN")
STORE = Path(os.environ.get("ORCHESTRATOR_STORE", ".runtime/orchestrator/state.sqlite3"))
KB_URL = os.environ.get("KB_URL", "").rstrip("/")
SCOUTS_URL = os.environ.get("SCOUTS_URL", "").rstrip("/")
VALIDATORS_URL = os.environ.get("VALIDATORS_URL", "").rstrip("/")
CRITIC_URL = os.environ.get("CRITIC_URL", "").rstrip("/")
IDEATION_URL = os.environ.get("IDEATION_URL", "").rstrip("/")
ANALYST_URL = os.environ.get("ANALYST_URL", "").rstrip("/")
events: dict[str, list[dict[str, Any]]] = defaultdict(list)  # Non-authoritative live mirror.
tasks: dict[str, asyncio.Task[Any]] = {}
retries: ContextVar[int] = ContextVar("orchestrator_retries", default=0)
log = logging.getLogger(__name__)
TERMINAL = {"completed", "failed", "cancelled"}
Id = Annotated[str, Query(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")]


def journal() -> Journal:
    return Journal(STORE)


def auth(token: str) -> dict[str, str]:
    if (
        not INTERNAL_TOKEN
        or len(INTERNAL_TOKEN) < 32
        or not hmac.compare_digest(token.encode(), INTERNAL_TOKEN.encode())
    ):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")
    return {"X-Internal-Token": token}


def emit(run_id: str, name: str, data: dict[str, JsonValue]) -> None:
    item = journal().emit(run_id, name, data)
    events[run_id] = [e.model_dump(mode="json") for e in journal().events(run_id, -1)]
    assert item.event == name


def abstentions() -> list[DimensionAbstention]:
    reason = "No approved scoring backend produced a supported dimension score"
    return [
        DimensionAbstention(
            dimension=d, missing_evidence=[reason], reason=reason, rubric_version="r1", model=None
        )
        for d in DIMENSIONS
    ]


async def call(client: httpx.AsyncClient, method: str, url: str, **kwargs: Any) -> httpx.Response:
    safe = bool(kwargs.pop("retry_safe", False)) or method.upper() == "GET"
    # Run creation is idempotent only with the actual M2 key/payload contract.
    safe = safe or (
        method.upper() == "POST"
        and url.endswith("/internal/runs")
        and bool(kwargs.get("headers", {}).get("Idempotency-Key"))
    )
    for attempt in range(2):
        try:
            response = await client.request(
                method, url, timeout=httpx.Timeout(30, connect=5), **kwargs
            )
            if not response.is_success:
                try:
                    error = ErrorResponse.model_validate_json(response.content).error
                except ValidationError:
                    error = ErrorDetail(
                        code="upstream_error",
                        message="Required service rejected the request",
                        retryable=False,
                    )
                raise ServiceError(response.status_code, error.code, error.message, error.retryable)
            return response
        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt or not safe:
                raise
            retries.set(retries.get() + 1)
            await asyncio.sleep(0.05)
    raise AssertionError("Unreachable retry state")


def client(token: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(headers=auth(token), trust_env=False, follow_redirects=False)


def owned(response: httpx.Response, run_id: str, user_id: str) -> RunRecord:
    try:
        run = RunRecord.model_validate_json(response.content)
    except ValidationError:
        raise ServiceError(
            502, "invalid_upstream_response", "Required service returned an invalid run", True
        ) from None
    if run.run_id != run_id or run.user_id != user_id:
        raise ServiceError(
            502, "upstream_identity_mismatch", "Required service returned an invalid run", True
        )
    return run


async def fetch_run(http: httpx.AsyncClient, run_id: str, user_id: str) -> RunRecord:
    return owned(
        await call(
            http, "GET", f"{PROFILE_URL}/internal/runs/{run_id}", params={"user_id": user_id}
        ),
        run_id,
        user_id,
    )


async def transition(http: httpx.AsyncClient, run: RunRecord, patch: RunPatch) -> RunRecord:
    for attempt in range(2):
        try:
            response = await call(
                http,
                "PATCH",
                f"{PROFILE_URL}/internal/runs/{run.run_id}",
                params={"user_id": run.user_id},
                json=patch.model_dump(mode="json"),
            )
            changed = owned(response, run.run_id, run.user_id)
            if (
                changed.state != patch.state
                or changed.result != patch.result
                or changed.error != patch.error
                or (changed.idea_id, changed.version, changed.profile, changed.idea_text)
                != (run.idea_id, run.version, run.profile, run.idea_text)
            ):
                raise ServiceError(
                    502,
                    "invalid_transition_response",
                    "Run state was not acknowledged correctly",
                    True,
                )
            return changed
        except (httpx.TimeoutException, httpx.NetworkError):
            # An acknowledgement can be lost after commit. Read authoritative state before any retry.
            current = await fetch_run(http, run.run_id, run.user_id)
            if (
                current.state == patch.state
                and current.result == patch.result
                and current.error == patch.error
            ):
                return current
            if current.state != patch.expected_state or attempt:
                raise ServiceError(
                    409, "run_state_conflict", "Run state changed during reconciliation", True
                ) from None
            retries.set(retries.get() + 1)
    raise AssertionError("Unreachable transition state")


def finish(run: RunRecord) -> None:
    journal().update(run.run_id, record=run)
    if run.state == "failed":
        emit(
            run.run_id,
            "error",
            {
                "code": run.error.code if run.error else "run_failed",
                "message": run.error.message if run.error else "Run failed",
            },
        )
    else:
        emit(run.run_id, "done", {"state": run.state})


async def flush_tool_traces(http: httpx.AsyncClient, run_id: str) -> None:
    for trace in journal().pending_tools(run_id):
        ack = (
            await call(
                http,
                "POST",
                AGENTOPS_URL + "/trace",
                json=trace.model_dump(mode="json"),
                retry_safe=True,
            )
        ).json()
        if ack.get("run_id") != run_id or ack.get("step_id") != trace.step_id:
            raise ServiceError(502, "invalid_trace_ack", "Tool trace was not acknowledged", True)
        journal().tool_sent(run_id, trace.step_id)


async def persist_failure(
    http: httpx.AsyncClient, run: RunRecord, error: ErrorDetail, latency_ms: float = 0
) -> None:
    journal().update(run.run_id, stage="failure_pending", error=error)
    job = journal().get(run.run_id)
    failure_trace = job.trace
    if failure_trace is None or failure_trace.step_id != 2:
        failure_trace = TraceRecord(
            run_id=run.run_id,
            step_id=2,
            parent_step=None,
            agent="orchestrator",
            kind="decision",
            tool=None,
            input={"stage": "failure_recovery", "timing_scope": "active_processing_until_failure"},
            output={"state": "failed"},
            tokens_in=0,
            tokens_out=0,
            cost_usd=0,
            latency_ms=latency_ms,
            retries=retries.get(),
            model=None,
            cache_hit=False,
            error=error.model_dump(mode="json"),
            ts=datetime.now(timezone.utc),
        )
        journal().update(run.run_id, trace=failure_trace)
    try:
        current = await fetch_run(http, run.run_id, run.user_id)
        if current.state not in TERMINAL:
            current = await transition(
                http, current, RunPatch(expected_state=current.state, state="failed", error=error)
            )
        finish(current)
        if current.state != "failed":
            journal().update(run.run_id, stage="done")
            return
        journal().update(run.run_id, stage="failed_trace_pending")
        ack = (
            await call(
                http,
                "POST",
                f"{AGENTOPS_URL}/trace",
                json=failure_trace.model_dump(mode="json"),
                retry_safe=True,
            )
        ).json()
        if ack.get("run_id") != run.run_id or ack.get("step_id") != failure_trace.step_id:
            raise ServiceError(502, "invalid_trace_ack", "Failure trace was not acknowledged", True)
        await flush_tool_traces(http, run.run_id)
        journal().update(run.run_id, stage="done")
    except (httpx.HTTPError, ServiceError, ValidationError):
        # Durable pending error/trace remains for the supervisor; never silently drop it.
        log.warning("Run failure/trace awaits dependency recovery")


async def execute(run: RunRecord, token: str) -> None:
    start = time.perf_counter()
    retries.set(0)
    try:
        job = journal().get(run.run_id)
    except KeyError:
        job = journal().admit(run)
    async with client(token) as http:
        if job.error:
            await persist_failure(http, run, job.error)
            return
        if run.state in TERMINAL:
            finish(run)
            journal().update(run.run_id, stage="done")
            return
        try:
            if job.stage == "abandoned":
                raise ServiceError(
                    503,
                    "abandoned_run",
                    "Run lost its execution journal; explicitly failed after recovery",
                    True,
                )
            if run.state == "queued":
                run = await transition(
                    http, run, RunPatch(expected_state="queued", state="running")
                )
                journal().update(run.run_id, stage="started", record=run)
            emit(run.run_id, "run_started", {})
            emit(run.run_id, "validation_started", {})
            verdict = job.verdict
            if verdict is None:
                evidence = []
                if KB_URL:
                    from services.orchestrator.retrieval import retrieve

                    emit(run.run_id, "evidence_started", {})
                    retrieval = await retrieve(http, run, KB_URL, SCOUTS_URL)
                    evidence = [item.evidence for item in retrieval.results]
                    emit(
                        run.run_id,
                        "evidence_ready",
                        {"count": len(evidence), "cache_hit": retrieval.cache_hit},
                    )
                if CRITIC_URL and evidence:
                    claims = [
                        Claim(text=item.quote, evidence_ids=[item.evidence_id])
                        for item in evidence
                    ]
                    checked = ClaimCheckResponse.model_validate_json(
                        (
                            await call(
                                http, "POST", f"{CRITIC_URL}/check",
                                json=ClaimCheckRequest(
                                    run_id=run.run_id, claims=claims, evidence=evidence
                                ).model_dump(mode="json"),
                                retry_safe=True,
                            )
                        ).content
                    )
                    evidence = [
                        item for item, finding in zip(evidence, checked.findings, strict=True)
                        if finding.status == "supported_quote"
                    ]
                    emit(run.run_id, "citations_checked", {"accepted": len(evidence)})
                scores: list[DimensionResult] = [*abstentions()]
                if VALIDATORS_URL:
                    groups = len({item.source_group_id for item in evidence})
                    platforms = len({item.platform for item in evidence})
                    available = (
                        run.profile.hours_per_week
                        * run.profile.weeks_available
                        * run.profile.team_size
                    )
                    features = {
                        dimension: {
                            "independent_source_groups": groups,
                            "source_platforms": platforms,
                            "available_person_hours": available,
                        }
                        for dimension in DIMENSIONS
                    }
                    emit(run.run_id, "validation_agents_started", {"agents": 4})
                    batch = ValidationBatchResponse.model_validate_json(
                        (
                            await call(
                                http, "POST", f"{VALIDATORS_URL}/validate",
                                json=ValidationBatchRequest(
                                    run_id=run.run_id, idea_id=run.idea_id,
                                    version=run.version, idea_text=run.idea_text,
                                    profile=run.profile, evidence=evidence, features=features,
                                ).model_dump(mode="json"),
                            )
                        ).content
                    )
                    scores = batch.scores
                    emit(
                        run.run_id, "validation_agents_finished",
                        {"scored": sum(item.status == "scored" for item in scores)},
                    )
                config = load(run.profile.goal)
                request = VerdictRequest(
                    idea_id=run.idea_id,
                    version=run.version,
                    run_id=run.run_id,
                    profile=run.profile,
                    scores=scores,
                    gate_facts=GateFacts(
                        evidence=evidence,
                        estimated_hours=None,
                        legal_safety_blocker=None,
                        risk_reason=None,
                        duplicate_checked=False,
                        duplicate_product=None,
                    ),
                    config=config,
                )
                verdict = VerdictResult.model_validate_json(
                    (
                        await call(
                            http,
                            "POST",
                            f"{VERDICT_URL}/verdict",
                            json=request.model_dump(mode="json"),
                            retry_safe=True,
                        )
                    ).content
                )
                if (verdict.idea_id, verdict.version, verdict.run_id) != (
                    run.idea_id,
                    run.version,
                    run.run_id,
                ):
                    raise ServiceError(
                        502, "verdict_identity_mismatch", "Verdict response does not match its run"
                    )
                journal().update(run.run_id, stage="verdict_ready", verdict=verdict)
            emit(run.run_id, "verdict_ready", {"verdict": verdict.verdict})
            job = journal().get(run.run_id)
            trace = job.trace
            if trace is None:
                trace = TraceRecord(
                    run_id=run.run_id,
                    step_id=1,
                    parent_step=None,
                    agent="orchestrator",
                    kind="decision",
                    tool=None,
                    input={
                        "stage": "evidence_validate_unscored" if KB_URL else "thin_validate",
                        "timing_scope": "running_to_verdict_response",
                        "retry_scope": "calls_before_trace_submission",
                    },
                    output={"verdict": verdict.verdict},
                    tokens_in=0,
                    tokens_out=0,
                    cost_usd=0,
                    latency_ms=round((time.perf_counter() - start) * 1000, 3),
                    retries=retries.get(),
                    model=None,
                    cache_hit=False,
                    ts=datetime.now(timezone.utc),
                    versions=verdict.versions.model_dump(),
                )
                journal().update(run.run_id, trace=trace)
            if job.stage not in {"trace_sent", "completion_pending"}:
                ack = (
                    await call(
                        http,
                        "POST",
                        f"{AGENTOPS_URL}/trace",
                        json=trace.model_dump(mode="json"),
                        retry_safe=True,
                    )
                ).json()
                if ack.get("run_id") != run.run_id or ack.get("step_id") != trace.step_id:
                    raise ServiceError(
                        502, "invalid_trace_ack", "Trace was not acknowledged correctly", True
                    )
                journal().update(run.run_id, stage="trace_sent")
            journal().update(run.run_id, stage="completion_pending")
            run = await transition(
                http, run, RunPatch(expected_state="running", state="completed", result=verdict)
            )
            finish(run)
            journal().update(run.run_id, stage="done")
        except (
            httpx.HTTPError,
            ServiceError,
            ValidationError,
            ValueError,
            OSError,
            sqlite3.Error,
        ) as exc:
            code = (
                exc.code
                if isinstance(exc, ServiceError)
                else "dependency_timeout"
                if isinstance(exc, httpx.TimeoutException)
                else "dependency_failure"
            )
            error = ErrorDetail(
                code=code,
                message="Validation failed because required infrastructure or a response was unavailable; recovery is recorded",
                retryable=True,
            )
            await persist_failure(http, run, error, round((time.perf_counter() - start) * 1000, 3))


async def recover(http: httpx.AsyncClient) -> None:
    cursor: str | None = None
    while True:
        params = {"cursor": cursor} if cursor else {}
        page = RecoveryRunPage.model_validate_json(
            (
                await call(http, "GET", f"{PROFILE_URL}/internal/recovery/runs", params=params)
            ).content
        )
        for run in page.records:
            journal().admit(run)
        cursor = page.next_cursor
        if cursor is None:
            return


async def supervise() -> None:
    while True:
        leader: FileLock | None = None
        try:
            journal().ready()
            leader = FileLock(str(STORE) + ".leader.lock", timeout=0)
            leader.acquire()
            last_scan = 0.0
            while True:
                async with client(INTERNAL_TOKEN or "") as http:
                    if time.monotonic() - last_scan >= 5:
                        await recover(http)
                        last_scan = time.monotonic()
                    for job in journal().pending():
                        run = await fetch_run(http, job.record.run_id, job.record.user_id)
                        task = asyncio.current_task()
                        if task is not None:
                            tasks[run.run_id] = task
                        try:
                            await execute(run, INTERNAL_TOKEN or "")
                        finally:
                            tasks.pop(run.run_id, None)
                await asyncio.sleep(0.1)
        except (Timeout, OSError, sqlite3.Error, httpx.HTTPError, ServiceError, ValueError):
            log.warning("Orchestration supervision awaits dependency/storage recovery")
            await asyncio.sleep(1)
        finally:
            if leader is not None and leader.is_locked:
                leader.release()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    worker = asyncio.create_task(supervise())
    try:
        yield
    finally:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker


app = FastAPI(title="M3 Orchestrator", lifespan=lifespan)
install_errors(app)


@app.exception_handler(httpx.HTTPError)
async def unavailable(request: Request, exc: httpx.HTTPError) -> Any:
    from fastapi.responses import JSONResponse

    return JSONResponse(
        {
            "error": {
                "code": "upstream_unavailable",
                "message": "Required service unavailable",
                "retryable": True,
            }
        },
        status_code=503,
    )


@app.post("/internal/validate", response_model=RunStart, status_code=202)
async def validate(
    req: InternalValidateInput,
    idempotency_key: Annotated[
        str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")
    ],
    x_internal_token: str = Header(default=""),
) -> RunStart:
    auth(x_internal_token)
    async with client(x_internal_token) as http:
        response = await call(
            http,
            "POST",
            f"{PROFILE_URL}/internal/runs",
            json=RunCreateRequest.model_validate(req.model_dump()).model_dump(mode="json"),
            headers={"Idempotency-Key": idempotency_key},
        )
        try:
            run = RunRecord.model_validate_json(response.content)
        except ValidationError:
            raise ServiceError(
                502, "invalid_upstream_response", "Required service returned an invalid run", True
            ) from None
        if (
            run.user_id != req.user_id
            or run.idea_text != req.idea_text
            or run.profile.profile_version != req.profile_version
            or (req.title is not None and run.title != req.title)
        ):
            raise ServiceError(
                502, "upstream_identity_mismatch", "Required service returned an invalid run"
            )
    if run.state not in TERMINAL:
        journal().admit(run)
    return RunStart(run_id=run.run_id, idea_id=run.idea_id, version=run.version, state=run.state)


@app.post("/internal/runs/{run_id}/rerun", response_model=RunStart, status_code=202)
async def rerun(
    run_id: str, req: InternalRerunInput,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128)],
    x_internal_token: str = Header(default=""),
) -> RunStart:
    auth(x_internal_token)
    prior = await get_run(run_id, req.user_id, x_internal_token)
    async with client(x_internal_token) as http:
        response = await call(
            http, "POST", f"{PROFILE_URL}/internal/runs/{run_id}/versions",
            json=req.model_dump(mode="json"), headers={"Idempotency-Key": idempotency_key},
        )
        created = RunRecord.model_validate_json(response.content)
    if (created.user_id, created.idea_id, created.version) != (
        prior.user_id, prior.idea_id, prior.version + 1
    ):
        raise ServiceError(502, "version_identity_mismatch", "Versioned run identity mismatch")
    journal().admit(created)
    return RunStart(run_id=created.run_id, idea_id=created.idea_id,
                    version=created.version, state=created.state)


@app.post("/internal/runs/{run_id}/deep-search", response_model=DeepSearchOutcome)
async def deep_search(
    run_id: str, req: InternalDeepSearchDecision,
    x_internal_token: str = Header(default=""),
) -> DeepSearchOutcome:
    auth(x_internal_token)
    run = await get_run(run_id, req.user_id, x_internal_token)
    if req.approve and (not SCOUTS_URL or not KB_URL):
        raise ServiceError(503, "deep_search_unavailable", "Search services are unavailable", True)
    started = time.perf_counter()
    async with client(x_internal_token) as http:
        decision = await call(http, "POST", f"{PROFILE_URL}/internal/runs/{run_id}/deep-search-decision",
                              json=req.model_dump(mode="json"), retry_safe=True)
        if decision.json().get("created") is not True:
            raise ServiceError(409, "approval_already_consumed",
                               "Decision already recorded; search will not spend twice")
        await call(http, "POST", f"{AGENTOPS_URL}/trace", json=TraceRecord(
            run_id=run_id, step_id=30, parent_step=None, agent="orchestrator",
            kind="decision", tool=None,
            input={"action": "deep_search", "max_cards": req.max_cards},
            output={"approved": req.approve}, tokens_in=0, tokens_out=0,
            cost_usd=0, latency_ms=(time.perf_counter() - started) * 1000,
            retries=0, model=None, cache_hit=False, error=None,
            approval=req.approve, ts=datetime.now(timezone.utc),
        ).model_dump(mode="json"), retry_safe=True)
        if not req.approve:
            return DeepSearchOutcome(approved=False, max_cards=req.max_cards,
                                     reason="Student declined the bounded deep search")
        from services.orchestrator.retrieval import step

        query = " ".join(re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", run.idea_text)[:6])[:160]
        scout = ScoutRequest(source="github", limit=req.max_cards,
                             query=query + " stars:>=5 license:mit", run_id=run_id, step_id=200)
        try:
            batch = await step(http, run, 20, "approved_deep_search",
                               SCOUTS_URL + "/scout", scout, ScoutResult)
        except ServiceError as exc:
            if exc.code != "scout_no_progress":
                raise
            await flush_tool_traces(http, run_id)
            return DeepSearchOutcome(approved=True, max_cards=req.max_cards,
                                     reason="Approved search found no new source cards")
        added = 0
        if len(batch.cards) > req.max_cards:
            raise ServiceError(502, "search_budget_exceeded", "Source returned more than the approved card budget")
        if batch.cards:
            ingested = await step(http, run, 21, "approved_deep_ingest", KB_URL + "/ingest",
                                  IngestRequest(run_id="deep_" + run_id, cards=batch.cards), IngestionRun)
            added = ingested.added + ingested.updated
        await flush_tool_traces(http, run_id)
        return DeepSearchOutcome(approved=True, max_cards=req.max_cards,
                                 fetched=len(batch.cards), ingested=added,
                                 reason="Approved bounded search completed; rerun validation to use new evidence")


@app.post("/internal/discover", response_model=DiscoverResponse)
async def discover(
    req: InternalDiscoverInput, x_internal_token: str = Header(default="")
) -> DiscoverResponse:
    auth(x_internal_token)
    if not KB_URL or not IDEATION_URL:
        raise ServiceError(503, "discover_unavailable", "Discovery services are unavailable", True)
    run_id = uuid.uuid4().hex
    started = time.perf_counter()
    async with client(x_internal_token) as http:
        profile = StudentProfile.model_validate_json(
            (await call(http, "GET", f"{PROFILE_URL}/internal/profiles/{req.user_id}")).content
        )
        if profile.user_id != req.user_id:
            raise ServiceError(502, "upstream_identity_mismatch", "Profile identity mismatch")
        if profile.profile_version != req.profile_version:
            raise ServiceError(409, "profile_version_conflict", "Reload your profile and retry")
        search = SearchResponse.model_validate_json((await call(
            http, "POST", f"{KB_URL}/search", json=SearchRequest(
                query=req.query, top_k=20, run_id=run_id,
                profile_version=profile.profile_version,
            ).model_dump(mode="json"), retry_safe=True,
        )).content)
        evidence = [item.evidence for item in search.results]
        gaps = []
        if ANALYST_URL:
            trends = TrendResponse.model_validate_json(
                (await call(http, "GET", f"{ANALYST_URL}/niches")).content
            )
            visible = {item.evidence_id for item in evidence}
            gaps = [gap for niche in trends.niches for gap in niche.gaps
                    if set(gap.evidence_ids) <= visible][:20]
        result = DiscoverResponse.model_validate_json((await call(
            http, "POST", f"{IDEATION_URL}/discover", json=DiscoverRequest(
                run_id=run_id, profile=profile, query=req.query, evidence=evidence,
                gaps=gaps,
            ).model_dump(mode="json"), retry_safe=True,
        )).content)
        cited = {item.evidence_id for item in evidence}
        if any(not set(item.evidence_ids) <= cited for item in result.proposals):
            raise ServiceError(502, "unknown_citation", "Discovery cited unknown evidence")
        for rank, proposal in enumerate(
            sorted(result.proposals, key=lambda item: (-len(item.evidence_ids), item.idea_id)), 1
        ):
            facts = GateFacts(
                evidence=[item for item in evidence if item.evidence_id in proposal.evidence_ids],
                estimated_hours=None, legal_safety_blocker=None, risk_reason=None,
                duplicate_checked=False, duplicate_product=None,
            )
            decision = VerdictResult.model_validate_json((await call(
                http, "POST", f"{VERDICT_URL}/verdict", json=VerdictRequest(
                    idea_id=proposal.idea_id, version=1, run_id=run_id,
                    profile=profile, scores=abstentions(), gate_facts=facts,
                    config=load(profile.goal),
                ).model_dump(mode="json"), retry_safe=True,
            )).content)
            proposal.rank, proposal.verdict = rank, decision
        result.proposals.sort(key=lambda item: item.rank or 20)
        result.evidence = evidence
        trace = TraceRecord(
            run_id=run_id, step_id=1, parent_step=None, agent="orchestrator",
            kind="tool_call", tool="discover", input={"query": req.query},
            output={"proposals": len(result.proposals),
                    "verdicts": [item.verdict.verdict for item in result.proposals if item.verdict],
                    "evidence_ids": sorted(cited)},
            tokens_in=0, tokens_out=0, cost_usd=0,
            latency_ms=(time.perf_counter() - started) * 1000,
            retries=0, model=None, cache_hit=search.cache_hit, error=None,
            ts=datetime.now(timezone.utc),
        )
        await call(http, "POST", f"{AGENTOPS_URL}/trace",
                   json=trace.model_dump(mode="json"), retry_safe=True)
    return result


@app.get("/internal/runs/{run_id}/evidence", response_model=SearchResponse)
async def get_evidence(
    run_id: str, user_id: Id, x_internal_token: str = Header(default="")
) -> SearchResponse:
    await get_run(run_id, user_id, x_internal_token)
    response = journal().retrieval(run_id)
    if response is None:
        raise ServiceError(404, "evidence_unavailable", "No retrieval snapshot exists for this run")
    return response


@app.post("/internal/runs/{run_id}/challenge", response_model=ClaimCheckResponse)
async def challenge(
    run_id: str, claim: Claim, user_id: Id, x_internal_token: str = Header(default="")
) -> ClaimCheckResponse:
    await get_run(run_id, user_id, x_internal_token)
    snapshot = journal().retrieval(run_id)
    if snapshot is None or not CRITIC_URL:
        raise ServiceError(503, "challenge_unavailable", "Citation check is unavailable", True)
    cited = {item.evidence.evidence_id for item in snapshot.results}
    if not claim.evidence_ids or not set(claim.evidence_ids) <= cited:
        raise ServiceError(422, "unknown_citation", "Challenge must cite run evidence")
    started = time.perf_counter()
    async with client(x_internal_token) as http:
        result = ClaimCheckResponse.model_validate_json((await call(
            http, "POST", CRITIC_URL + "/check",
            json=ClaimCheckRequest(
                run_id=run_id, claims=[claim],
                evidence=[item.evidence for item in snapshot.results],
            ).model_dump(mode="json"), retry_safe=True,
        )).content)
        await call(http, "POST", AGENTOPS_URL + "/trace", json=TraceRecord(
            run_id=run_id, step_id=100000 + uuid.uuid4().int % 100000000,
            parent_step=None, agent="critic", kind="decision", tool=None,
            input={"evidence_ids": claim.evidence_ids},
            output={"status": result.findings[0].status},
            tokens_in=0, tokens_out=0, cost_usd=0,
            latency_ms=(time.perf_counter() - started) * 1000,
            retries=0, model=None, cache_hit=False, error=None,
            ts=datetime.now(timezone.utc),
        ).model_dump(mode="json"), retry_safe=True)
        return result


@app.get("/internal/runs/{run_id}/whatif")
async def whatif(
    run_id: str, user_id: Id, x_internal_token: str = Header(default="")
) -> dict[str, Any]:
    run = await get_run(run_id, user_id, x_internal_token)
    if run.result is None:
        raise ServiceError(409, "verdict_pending", "Wait for the verdict before asking what if")
    snapshot = journal().retrieval(run_id)
    evidence = [item.evidence for item in snapshot.results] if snapshot else []
    request = VerdictRequest(
        idea_id=run.idea_id, version=run.version, run_id=run.run_id,
        profile=run.profile, scores=run.result.scores,
        gate_facts=GateFacts(
            evidence=evidence, estimated_hours=None, legal_safety_blocker=None,
            risk_reason=None, duplicate_checked=False, duplicate_product=None,
        ),
        config=load(run.profile.goal),
    )
    async with client(x_internal_token) as http:
        response = await call(http, "POST", VERDICT_URL + "/whatif",
                              json=request.model_dump(mode="json"), retry_safe=True)
        result: dict[str, Any] = response.json()
        return result


@app.get("/internal/runs/{run_id}", response_model=RunRecord)
async def get_run(
    run_id: str, user_id: Id, x_internal_token: str = Header(default="")
) -> RunRecord:
    async with client(x_internal_token) as http:
        return await fetch_run(http, run_id, user_id)


@app.get("/internal/runs/{run_id}/events")
async def stream(
    request: Request,
    run_id: str,
    user_id: Id,
    x_internal_token: str = Header(default=""),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID", max_length=18),
) -> StreamingResponse:
    auth(x_internal_token)
    if last_event_id is not None and (not last_event_id.isascii() or not last_event_id.isdecimal()):
        raise ServiceError(422, "invalid_event_id", "Last-Event-ID must be a nonnegative integer")
    start = int(last_event_id) if last_event_id is not None else -1
    run = await get_run(run_id, user_id, x_internal_token)
    journal().admit(run)
    if run.state in TERMINAL:
        finish(run)

    async def body() -> AsyncIterator[str]:
        cursor = start
        while not await request.is_disconnected():
            current = journal().events(run_id, cursor)
            for item in current:
                cursor = item.id
                yield f"id: {item.id}\nevent: {item.event}\ndata: {json.dumps(item.data, separators=(',', ':'))}\n\n"
            state = journal().get(run_id)
            if (current and current[-1].event in {"done", "error"}) or (
                not current and (state.record.state in TERMINAL or state.stage == "done")
            ):
                return
            yield ": keep-alive\n\n"
            await asyncio.sleep(0.1)

    return StreamingResponse(
        body(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> dict[str, str]:
    try:
        auth(INTERNAL_TOKEN or "")
        journal().ready()
        load("course_project")
        async with asyncio.timeout(4):
            async with client(INTERNAL_TOKEN or "") as http:
                for base in (PROFILE_URL, VERDICT_URL, AGENTOPS_URL):
                    await call(http, "GET", base + "/ready")
                if KB_URL:
                    await call(http, "GET", KB_URL + "/ready")
                for base in (VALIDATORS_URL, CRITIC_URL):
                    if base:
                        await call(http, "GET", base + "/ready")
    except (OSError, sqlite3.Error, httpx.HTTPError, ServiceError, ValueError):
        raise ServiceError(
            503,
            "dependencies_unavailable",
            "Orchestration dependencies or durable storage unavailable",
            True,
        ) from None
    return {"status": "ready"}
