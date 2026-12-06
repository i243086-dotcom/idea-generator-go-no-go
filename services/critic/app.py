"""Conservative claim verification; unproven paraphrases remain unverified."""

from __future__ import annotations

import hmac
import os

from fastapi import Depends, FastAPI, Header

from schemas import ClaimCheckRequest, ClaimCheckResponse, ClaimFinding
from services.common.http import ServiceError, install_errors
from services.tools.security import INSTRUCTIONS

TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")
app = FastAPI(title="M12 claim critic", docs_url=None, redoc_url=None)
install_errors(app)


def auth(x_internal_token: str = Header(default="")) -> None:
    if len(TOKEN) < 32 or not hmac.compare_digest(TOKEN, x_internal_token):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


def check(request: ClaimCheckRequest) -> ClaimCheckResponse:
    evidence = {item.evidence_id: item for item in request.evidence}
    findings = []
    for claim in request.claims:
        cited = [evidence[item] for item in claim.evidence_ids if item in evidence]
        if INSTRUCTIONS.search(claim.text) or any(INSTRUCTIONS.search(item.quote) for item in cited):
            status, reason = "quarantined", "Model-directed instruction in claim or citation"
        elif not claim.evidence_ids or len(cited) != len(claim.evidence_ids):
            status, reason = "unsupported", "Citation missing or not in the supplied evidence"
        elif any(claim.text.casefold() in item.quote.casefold() for item in cited):
            status, reason = "supported_quote", "Claim appears verbatim in a cited source quote"
        else:
            status, reason = "unsupported", "No cited quote directly supports this exact claim"
        findings.append(ClaimFinding(text=claim.text, status=status, reason=reason, evidence_ids=claim.evidence_ids))
    return ClaimCheckResponse(findings=findings)


@app.post("/check", response_model=ClaimCheckResponse, dependencies=[Depends(auth)])
def check_endpoint(request: ClaimCheckRequest) -> ClaimCheckResponse:
    return check(request)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if len(TOKEN) < 32:
        raise ServiceError(503, "critic_unconfigured", "Internal authentication unavailable")
    return {"status": "ready"}
