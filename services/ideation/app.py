"""Bounded Ideator, Gap Analyst and Skeptic with recorded rejections."""

from __future__ import annotations

import hmac
import os

from fastapi import Depends, FastAPI, Header

from schemas import DiscoverRequest, DiscoverResponse, IdeaProposal
from services.common.http import ServiceError, install_errors
from services.tools.security import INSTRUCTIONS

TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "")
app = FastAPI(title="M8 ideation", docs_url=None, redoc_url=None)
install_errors(app)


def auth(x_internal_token: str = Header(default="")) -> None:
    if len(TOKEN) < 32 or not hmac.compare_digest(TOKEN, x_internal_token):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


def discover(request: DiscoverRequest) -> DiscoverResponse:
    cited = {item.evidence_id: item for item in request.evidence}
    proposals: list[IdeaProposal] = []
    rejected: list[IdeaProposal] = []
    # Ideator proposes only from actual M7 gap records. No gap, no invented idea.
    for position, gap in enumerate(request.gaps[:10], 1):
        idea_id = f"{request.run_id}:gap:{position}"
        idea_text = (
            f"For {request.profile.goal.replace('_', ' ')} teams, investigate a small "
            f"solution to: {gap.description}. First test whether this gap affects "
            "the intended users; the linked sources establish a lead, not demand."
        )
        evidence = [cited[item] for item in gap.evidence_ids if item in cited]
        reason = ""
        rounds = 0
        for rounds in range(1, request.max_rounds + 1):
            # Gap Analyst checks provenance; Skeptic checks independent backing and injection.
            if len(evidence) != len(gap.evidence_ids):
                reason = "Gap references evidence unavailable in the current run"
            elif any(INSTRUCTIONS.search(item.quote) for item in evidence):
                reason = "Untrusted source contains a model-directed instruction"
            elif not evidence:
                reason = "No source-backed gap evidence"
            elif gap.interpretation == "coverage_gap":
                reason = "Coverage gap needs direct user-demand confirmation"
            else:
                reason = "Observed request retained as a candidate; user fit remains unverified"
            # Repeating identical evidence cannot change the decision; stop the bounded debate.
            break
        proposal = IdeaProposal(
            idea_id=idea_id, text=idea_text, evidence_ids=[item.evidence_id for item in evidence],
            rounds=rounds, status="rejected" if reason.startswith(("Gap references", "Untrusted", "No source")) else "proposed",
            reason=reason,
        )
        (rejected if proposal.status == "rejected" else proposals).append(proposal)
    if not proposals and not request.gaps:
        independent = []
        groups: set[str] = set()
        for item in request.evidence:
            if item.source_group_id not in groups and not INSTRUCTIONS.search(item.quote):
                independent.append(item)
                groups.add(item.source_group_id)
            if len(independent) == 2:
                break
        if len(independent) == 2:
            first, second = independent
            proposals.append(IdeaProposal(
                idea_id=f"{request.run_id}:hypothesis:1",
                text=(
                    f"Investigate a {request.profile.goal.replace('_', ' ')} prototype "
                    f"that combines two documented approaches: '{first.quote[:100]}' "
                    f"and '{second.quote[:100]}' for the query '{request.query[:120]}'. "
                    "This is a testable hypothesis; demand and differentiation remain unverified."
                ),
                evidence_ids=[first.evidence_id, second.evidence_id],
                rounds=1, status="proposed",
                reason="Two independent source records support an exploratory combination; skeptic requires user-demand validation",
            ))
    return DiscoverResponse(
        proposals=proposals, rejected=rejected,
        reason=None if proposals else "No evidence-backed gap proposals are available",
    )


@app.post("/discover", response_model=DiscoverResponse, dependencies=[Depends(auth)])
def discover_endpoint(request: DiscoverRequest) -> DiscoverResponse:
    return discover(request)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    if len(TOKEN) < 32:
        raise ServiceError(503, "ideation_unconfigured", "Internal authentication unavailable")
    return {"status": "ready"}
