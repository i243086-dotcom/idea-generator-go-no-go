"""Phase 3 internal contracts; source content and model output remain untrusted."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import Field, JsonValue, model_validator

from schemas.data import GapRecord
from schemas.models import (
    DIMENSIONS,
    Contract,
    Dimension,
    DimensionResult,
    EvidenceItem,
    OpaqueID,
    StudentProfile,
    Text,
    VerdictResult,
    Version,
)


class HostedMessage(Contract):
    role: Literal["system", "user", "assistant"]
    content: Text


class HostedGenerateRequest(Contract):
    contract_version: Literal["m10-fallback-proposal-v1"] = "m10-fallback-proposal-v1"
    run_id: OpaqueID
    messages: list[HostedMessage] = Field(min_length=2, max_length=4)
    max_output_tokens: int = Field(default=768, ge=1, le=768)


class HostedGenerateResponse(Contract):
    text: str = Field(max_length=16000)
    model: Text
    tokens_in: int | None = Field(default=None, ge=0)
    tokens_out: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    cache_hit: bool = False


class ValidationBatchRequest(Contract):
    run_id: OpaqueID
    idea_id: OpaqueID
    version: Version
    idea_text: Text
    profile: StudentProfile
    evidence: list[EvidenceItem] = Field(max_length=100)
    features: dict[Dimension, dict[str, JsonValue]] = Field(default_factory=dict)


class ValidationBatchResponse(Contract):
    scores: list[DimensionResult] = Field(min_length=6, max_length=6)
    agents: dict[str, list[Dimension]]

    @model_validator(mode="after")
    def six_dimensions(self) -> Self:
        if {score.dimension for score in self.scores} != set(DIMENSIONS):
            raise ValueError("one result for each of six dimensions is required")
        return self


class Claim(Contract):
    text: Text
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)


class ClaimCheckRequest(Contract):
    run_id: OpaqueID
    claims: list[Claim] = Field(min_length=1, max_length=20)
    evidence: list[EvidenceItem] = Field(max_length=100)


class ClaimFinding(Contract):
    text: Text
    status: Literal["supported_quote", "unsupported", "quarantined"]
    reason: Text
    evidence_ids: list[str]


class ClaimCheckResponse(Contract):
    findings: list[ClaimFinding]


class DiscoverRequest(Contract):
    run_id: OpaqueID
    profile: StudentProfile
    query: Text
    evidence: list[EvidenceItem] = Field(max_length=100)
    gaps: list[GapRecord] = Field(default_factory=list, max_length=20)
    max_rounds: int = Field(default=3, ge=1, le=3)


class DiscoverInput(Contract):
    query: Text
    profile_version: Version


class InternalDiscoverInput(DiscoverInput):
    user_id: OpaqueID


class RerunInput(Contract):
    idea_text: Text
    profile_version: Version
    reason: Literal["clarification", "whatif"]


class InternalRerunInput(RerunInput):
    user_id: OpaqueID


class DeepSearchDecision(Contract):
    approve: bool
    max_cards: int = Field(default=20, ge=1, le=20)


class InternalDeepSearchDecision(DeepSearchDecision):
    user_id: OpaqueID


class DeepSearchOutcome(Contract):
    approved: bool
    max_cards: int
    fetched: int = 0
    ingested: int = 0
    reason: Text


class IdeaProposal(Contract):
    idea_id: OpaqueID
    text: Text
    evidence_ids: list[str] = Field(max_length=20)
    rounds: int = Field(ge=1, le=3)
    status: Literal["proposed", "rejected"]
    reason: Text
    rank: int | None = Field(default=None, ge=1, le=20)
    verdict: VerdictResult | None = None

    @model_validator(mode="after")
    def supported_proposal(self) -> Self:
        if self.status == "proposed" and not self.evidence_ids:
            raise ValueError("proposals require cited evidence")
        return self


class DiscoverResponse(Contract):
    proposals: list[IdeaProposal] = Field(max_length=20)
    rejected: list[IdeaProposal] = Field(max_length=20)
    reason: Text | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list, max_length=100)
