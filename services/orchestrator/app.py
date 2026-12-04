from __future__ import annotations

import asyncio
import hmac
import json
import os
from collections import defaultdict
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import StreamingResponse

from schemas.models import (
    DIMENSIONS,
    DimensionAbstention,
    EngineConfig,
    GateFacts,
    InternalValidateInput,
    RunCreateRequest,
    RunPatch,
    RunRecord,
    RunStart,
    TraceRecord,
    VerdictRequest,
    VerdictResult,
)

PROFILE_URL = os.environ.get("PROFILE_URL", "http://profile:8000")
VERDICT_URL = os.environ.get("VERDICT_URL", "http://verdict:8000")
AGENTOPS_URL = os.environ.get("AGENTOPS_URL", "http://agentops:8000")
INTERNAL_TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN")
app = FastAPI(title="M3 Orchestrator")
events: dict[str, list[dict]] = defaultdict(list)
tasks: dict[str, asyncio.Task] = {}


def auth(token: str):
    if not INTERNAL_TOKEN or not hmac.compare_digest(token, INTERNAL_TOKEN):
        raise HTTPException(401, "invalid internal token")
    return {"X-Internal-Token": token}


def emit(run_id, name, data):
    events[run_id].append(
        {
            "id": len(events[run_id]),
            "event": name,
            "data": data,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
    )


def abstentions():
    return [
        DimensionAbstention(
            dimension=d,
            missing_evidence=["knowledge base/scorer not implemented in P1"],
            reason="knowledge base/scorer not implemented in P1",
            rubric_version="r1",
            model=None,
        )
        for d in DIMENSIONS
    ]


async def call(client, method, url, **kwargs):
    for attempt in range(2):
        try:
            response = await client.request(
                method, url, timeout=httpx.Timeout(30, connect=5), **kwargs
            )
            if response.status_code >= 400:
                raise HTTPException(response.status_code, "upstream request rejected")
            return response
        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt or method.upper() != "GET":
                raise
            await asyncio.sleep(0.05)


async def execute(run: RunRecord, token: str):
    emit(run.run_id, "run_started", {})
    async with httpx.AsyncClient(headers=auth(token)) as client:
        try:
            await call(
                client,
                "PATCH",
                f"{PROFILE_URL}/internal/runs/{run.run_id}",
                params={"user_id": run.user_id},
                json=RunPatch(expected_state="queued", state="running").model_dump(mode="json"),
            )
            emit(run.run_id, "validation_started", {})
            config = EngineConfig(
                weights={
                    "demand_pain": 10,
                    "competition": 10,
                    "differentiation": 15,
                    "feasibility": 35,
                    "risk": 10,
                    "learning": 20,
                },
                thresholds={"T_go": 70, "T_no": 50, "floor": 1.5},
                minimum_confidence=0.5,
                engine_version="m11@v1",
                rubric_set_version="r1",
                profile_weights_version="w1",
            )
            request = VerdictRequest(
                idea_id=run.idea_id,
                version=run.version,
                run_id=run.run_id,
                profile=run.profile,
                scores=abstentions(),
                gate_facts=GateFacts(
                    evidence=[],
                    estimated_hours=None,
                    legal_safety_blocker=None,
                    risk_reason=None,
                    duplicate_checked=False,
                    duplicate_product=None,
                ),
                config=config,
            )
            verdict = VerdictResult.model_validate(
                (
                    await call(
                        client,
                        "POST",
                        f"{VERDICT_URL}/verdict",
                        json=request.model_dump(mode="json"),
                    )
                ).json()
            )
            emit(run.run_id, "verdict_ready", {"verdict": verdict.verdict})
            trace = TraceRecord(
                run_id=run.run_id,
                step_id=1,
                parent_step=None,
                agent="orchestrator",
                kind="decision",
                tool=None,
                input={"stage": "thin_validate"},
                output={"verdict": verdict.verdict},
                tokens_in=0,
                tokens_out=0,
                cost_usd=0,
                latency_ms=0,
                retries=0,
                model=None,
                cache_hit=False,
                ts=datetime.now(timezone.utc),
            )
            await call(client, "POST", f"{AGENTOPS_URL}/trace", json=trace.model_dump(mode="json"))
            await call(
                client,
                "PATCH",
                f"{PROFILE_URL}/internal/runs/{run.run_id}",
                params={"user_id": run.user_id},
                json=RunPatch(
                    expected_state="running", state="completed", result=verdict
                ).model_dump(mode="json"),
            )
            emit(run.run_id, "done", {"state": "completed"})
        except Exception as exc:
            emit(run.run_id, "error", {"code": "dependency_failure", "message": str(exc)})
            try:
                await call(
                    client,
                    "PATCH",
                    f"{PROFILE_URL}/internal/runs/{run.run_id}",
                    params={"user_id": run.user_id},
                    json=RunPatch(
                        expected_state="running",
                        state="failed",
                        error={
                            "code": "dependency_failure",
                            "message": str(exc),
                            "retryable": True,
                        },
                    ).model_dump(mode="json"),
                )
            except Exception:
                pass


@app.post("/internal/validate", response_model=RunStart, status_code=202)
async def validate(
    req: InternalValidateInput,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    x_internal_token: str = Header(...),
):
    auth(x_internal_token)
    async with httpx.AsyncClient(headers=auth(x_internal_token)) as client:
        run = RunRecord.model_validate(
            (
                await call(
                    client,
                    "POST",
                    f"{PROFILE_URL}/internal/runs",
                    json=RunCreateRequest.model_validate(req.model_dump()).model_dump(mode="json"),
                    headers={"Idempotency-Key": idempotency_key},
                )
            ).json()
        )
    if run.state != "queued":
        return RunStart(
            run_id=run.run_id, idea_id=run.idea_id, version=run.version, state=run.state
        )
    if run.run_id not in tasks or tasks[run.run_id].done():
        tasks[run.run_id] = asyncio.create_task(execute(run, x_internal_token))
    return RunStart(run_id=run.run_id, idea_id=run.idea_id, version=run.version, state="queued")


@app.get("/internal/runs/{run_id}", response_model=RunRecord)
async def get_run(run_id: str, user_id: str = Query(...), x_internal_token: str = Header(...)):
    auth(x_internal_token)
    async with httpx.AsyncClient(headers=auth(x_internal_token)) as client:
        return RunRecord.model_validate(
            (
                await call(
                    client,
                    "GET",
                    f"{PROFILE_URL}/internal/runs/{run_id}",
                    params={"user_id": user_id},
                )
            ).json()
        )


@app.get("/internal/runs/{run_id}/events")
async def stream(
    run_id: str,
    user_id: str = Query(...),
    x_internal_token: str = Header(...),
    last_event_id: str | None = Header(None, alias="Last-Event-ID"),
):
    auth(x_internal_token)
    await get_run(run_id, user_id, x_internal_token)
    try:
        start = int(last_event_id) if last_event_id is not None else -1
        if start < -1:
            raise ValueError("negative cursor")
    except ValueError as exc:
        raise HTTPException(400, "invalid Last-Event-ID") from exc

    async def body():
        cursor = start
        for _ in range(100):
            current = events.get(run_id, [])
            while cursor + 1 < len(current):
                cursor += 1
                item = current[cursor]
                yield f"id: {item['id']}\nevent: {item['event']}\ndata: {json.dumps(item['data'], separators=(',', ':'))}\n\n"
            if current and current[-1]["event"] in {"done", "error"}:
                break
            await asyncio.sleep(0.05)

    return StreamingResponse(body(), media_type="text/event-stream")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready"}
