"""Bounded real evidence steps with durable tool responses and trace outbox/replay."""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from schemas import (
    IngestionRun,
    IngestRequest,
    RunRecord,
    ScoutRequest,
    ScoutResult,
    SearchRequest,
    SearchResponse,
    TraceRecord,
)
from services.common.http import ServiceError

T = TypeVar("T", bound=BaseModel)


async def step(
    http: Any,
    run: RunRecord,
    number: int,
    tool: str,
    url: str,
    payload: BaseModel,
    result_type: type[T],
) -> T:
    from services.orchestrator import app as orchestration

    journal = orchestration.journal()
    recorded = journal.tool_result(run.run_id, number)
    if recorded:
        return result_type.model_validate_json(recorded)
    start = time.perf_counter()
    before = orchestration.retries.get()
    failure = None
    result = None
    try:
        journal.emit(
            run.run_id, "tool_call", {"tool": tool, "step_id": number}, key="tool:" + str(number)
        )
        response = await orchestration.call(
            http, "POST", url, json=payload.model_dump(mode="json"), retry_safe=True
        )
        result = result_type.model_validate_json(response.content)
        return result
    except (httpx.HTTPError, ServiceError, ValidationError) as exc:
        failure = {
            "code": exc.code if isinstance(exc, ServiceError) else "tool_dependency_failure",
            "message": "Required evidence step failed; no result fabricated",
        }
        raise
    finally:
        output: dict[str, Any] = {}
        if isinstance(result, SearchResponse):
            output = {
                "count": len(result.results),
                "evidence_ids": [x.evidence.evidence_id for x in result.results],
                "corpus_version": result.corpus.corpus_version,
            }
        elif isinstance(result, ScoutResult):
            output = {
                "source": result.source,
                "count": len(result.cards),
                "rejected": result.rejected,
            }
        elif isinstance(result, IngestionRun):
            output = {
                "added": result.added,
                "duplicates": result.duplicates,
                "rejected": result.rejected,
            }
        trace = TraceRecord(
            run_id=run.run_id,
            step_id=number,
            parent_step=1,
            agent="orchestrator",
            kind="tool_call",
            tool=tool,
            input=payload.model_dump(mode="json"),
            output=output,
            tokens_in=0,
            tokens_out=0,
            cost_usd=0,
            latency_ms=(time.perf_counter() - start) * 1000,
            retries=orchestration.retries.get() - before,
            model=None,
            cache_hit=bool(isinstance(result, SearchResponse) and result.cache_hit),
            error=failure,
            ts=datetime.now(timezone.utc),
            versions={
                "retrieval": result.retrieval_version
                if isinstance(result, SearchResponse)
                else "bounded-tools-v1"
            },
        )
        if result is not None:
            journal.save_tool_result(trace, result.model_dump_json())
        else:
            journal.save_tool_trace(trace)


async def retrieve(http: Any, run: RunRecord, kb_url: str, scouts_url: str) -> SearchResponse:
    from services.orchestrator import app as orchestration

    journal = orchestration.journal()
    response = journal.retrieval(run.run_id)
    if response is None:
        request = SearchRequest(
            query=run.idea_text[:2000],
            top_k=8,
            profile_version=run.profile.profile_version,
            rubric_version="r1",
            run_id=run.run_id,
        )
        response = await step(
            http, run, 10, "search_kb", kb_url + "/search", request, SearchResponse
        )
        if not response.results and scouts_url:
            # Exactly one five-card batch. No autonomous deep search or paid/model step.
            query = " ".join(re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", run.idea_text)[:6])[:160]
            scout = ScoutRequest(
                source="github",
                limit=5,
                query=query + " stars:>=5 license:mit",
                run_id=run.run_id,
                step_id=100,
            )
            try:
                batch = await step(
                    http, run, 11, "scout_on_demand", scouts_url + "/scout", scout, ScoutResult
                )
            except ServiceError as exc:
                if exc.code != "scout_no_progress":
                    raise
                # A bounded source batch with no new cards is a data gap, not a
                # failure of M2/M11/M13. M11 will decide from the empty evidence.
                batch = None
            if batch is not None and batch.cards:
                ingestion = IngestRequest(run_id="ondemand_" + run.run_id, cards=batch.cards)
                await step(
                    http, run, 12, "ingest_on_demand", kb_url + "/ingest", ingestion, IngestionRun
                )
                response = await step(
                    http,
                    run,
                    14,
                    "search_kb_after_scout",
                    kb_url + "/search",
                    request,
                    SearchResponse,
                )
        # The response and final trace checkpoint commit atomically. Earlier tool results also
        # commit with their traces, so restart cannot repeat acknowledged source/ingestion work.
        begun = time.perf_counter()
        trace = TraceRecord(
            run_id=run.run_id,
            step_id=13,
            parent_step=1,
            agent="orchestrator",
            kind="decision",
            tool="retrieval_snapshot",
            input={"timing_scope": "local_checkpoint_preparation_only"},
            output={
                "count": len(response.results),
                "evidence_ids": [x.evidence.evidence_id for x in response.results],
            },
            tokens_in=0,
            tokens_out=0,
            cost_usd=0,
            latency_ms=(time.perf_counter() - begun) * 1000,
            retries=0,
            model=None,
            cache_hit=response.cache_hit,
            ts=datetime.now(timezone.utc),
        )
        journal.save_retrieval(run.run_id, response, trace)
    await orchestration.flush_tool_traces(http, run.run_id)
    return response
