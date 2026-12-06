"""Four concurrent validation agents covering six canonical dimensions."""

from __future__ import annotations

import asyncio
import hmac
import os

import httpx
from fastapi import Depends, FastAPI, Header
from pydantic import TypeAdapter, ValidationError

from schemas import (
    Dimension,
    DimensionResult,
    ValidationBatchRequest,
    ValidationBatchResponse,
)
from services.common.http import ServiceError, install_errors
from services.scorer.contracts import ScoreRequest

AGENTS: dict[str, list[Dimension]] = {
    "demand_researcher": ["demand_pain", "competition"],
    "solution_reviewer": ["differentiation", "feasibility"],
    "risk_reviewer": ["risk"],
    "learning_reviewer": ["learning"],
}
TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")
SCORER_URL = os.getenv("SCORER_URL", "http://scorer:8000").rstrip("/")
app = FastAPI(title="M9 parallel validators", docs_url=None, redoc_url=None)
install_errors(app)


def auth(x_internal_token: str = Header(default="")) -> None:
    if len(TOKEN) < 32 or not hmac.compare_digest(TOKEN, x_internal_token):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


async def evaluate(
    http: httpx.AsyncClient, request: ValidationBatchRequest, dimensions: list[Dimension]
) -> list[DimensionResult]:
    results: list[DimensionResult] = []
    for dimension in dimensions:
        payload = ScoreRequest(
            run_id=request.run_id,
            idea_id=request.idea_id,
            version=request.version,
            idea_text=request.idea_text,
            profile=request.profile,
            dimension=dimension,
            rubric_version="r1",
            evidence=request.evidence,
            features=request.features.get(dimension, {}),
        )
        try:
            response = await http.post(
                SCORER_URL + "/score",
                headers={"X-Internal-Token": TOKEN},
                json=payload.model_dump(mode="json"),
            )
        except httpx.TimeoutException:
            raise ServiceError(504, "scorer_timeout", "Scoring service timed out", True) from None
        except httpx.HTTPError:
            raise ServiceError(503, "scorer_unavailable", "Scoring service unavailable", True) from None
        if response.status_code != 200:
            raise ServiceError(503, "scorer_failed", "Scoring service could not return a result", True)
        try:
            result: DimensionResult = TypeAdapter(DimensionResult).validate_json(response.content)
        except ValidationError:
            raise ServiceError(502, "invalid_score", "Scorer returned an invalid result") from None
        if (result.dimension, result.rubric_version) != (dimension, "r1"):
            raise ServiceError(502, "score_identity_mismatch", "Scorer result does not match request")
        if not set(result.evidence_ids) <= {e.evidence_id for e in request.evidence}:
            raise ServiceError(502, "unknown_citation", "Scorer cited unknown evidence")
        results.append(result)
    return results


@app.post("/validate", response_model=ValidationBatchResponse, dependencies=[Depends(auth)])
async def validate(request: ValidationBatchRequest) -> ValidationBatchResponse:
    # No confidence or score is fabricated when the model legitimately abstains.
    async with httpx.AsyncClient(timeout=httpx.Timeout(30, connect=5), follow_redirects=False, trust_env=False) as http:
        batches = await asyncio.gather(
            *(evaluate(http, request, dims) for dims in AGENTS.values())
        )
    results = [item for batch in batches for item in batch]
    return ValidationBatchResponse(scores=results, agents=AGENTS)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
async def ready() -> dict[str, str]:
    if len(TOKEN) < 32:
        raise ServiceError(503, "validators_unconfigured", "Internal authentication unavailable")
    async with httpx.AsyncClient(timeout=3, trust_env=False) as http:
        try:
            response = await http.get(SCORER_URL + "/health")
            response.raise_for_status()
        except httpx.HTTPError:
            raise ServiceError(503, "scorer_unavailable", "Scoring service unavailable", True) from None
    return {"status": "ready"}
