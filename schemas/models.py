"""Canonical Phase 1 v1 contracts. No engine or service implementation lives here."""

from __future__ import annotations

from datetime import date, timezone
from math import isclose
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    JsonValue,
    SecretStr,
    StringConstraints,
    model_validator,
)

Dimension = Literal[
    "demand_pain", "competition", "differentiation", "feasibility", "risk", "learning"
]
DIMENSIONS: tuple[Dimension, ...] = (
    "demand_pain",
    "competition",
    "differentiation",
    "feasibility",
    "risk",
    "learning",
)
Goal = Literal["startup", "portfolio", "course_project"]
Compute = Literal["laptop", "free_gpu", "paid"]
Verdict = Literal["GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE"]
RunState = Literal[
    "queued", "running", "awaiting_answer", "awaiting_approval", "completed", "failed", "cancelled"
]
GateName = Literal["evidence", "feasibility", "risk", "duplicate"]
GateStatus = Literal["pass", "fail", "unknown"]
GATES = ("evidence", "feasibility", "risk", "duplicate")
OpaqueID = Annotated[
    str, StringConstraints(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")
]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]
Version = Annotated[int, Field(strict=True, ge=1)]


def numeric(value: object) -> object:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("number required (not bool or numeric string)")
    return value


Number = Annotated[float, BeforeValidator(numeric)]
Nonnegative = Annotated[Number, Field(ge=0)]
Score = Annotated[Number, Field(ge=0, le=5)]
Confidence = Annotated[Number, Field(ge=0, le=1)]
Timestamp = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(timezone.utc))]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, validate_assignment=True)


class ProfileFields(Contract):
    skills: list[ShortText] = Field(max_length=100)
    hours_per_week: Nonnegative = Field(le=168)
    weeks_available: Annotated[int, Field(strict=True, ge=1, le=520)]
    team_size: Annotated[int, Field(strict=True, ge=1, le=100)]
    compute: Compute
    goal: Goal
    interests: list[ShortText] = Field(max_length=100)


class StudentProfile(ProfileFields):
    user_id: OpaqueID
    profile_version: Version


class ProfileUpdate(ProfileFields):
    expected_version: Annotated[int, Field(strict=True, ge=0)]


class IdeaCard(Contract):
    id: OpaqueID
    name: ShortText
    summary: Text
    problem: Text
    customer: Text
    niche_tags: list[ShortText] = Field(max_length=100)
    stage: ShortText
    funding_usd: Nonnegative | None
    source: ShortText
    url: Annotated[str, StringConstraints(min_length=8, max_length=2048, pattern=r"^https?://")]
    published_at: date | None
    fetched_at: Timestamp
    text: Annotated[str, StringConstraints(min_length=1, max_length=200000)]


class EvidenceItem(Contract):
    evidence_id: ShortText
    card_id: OpaqueID
    quote: Text
    source: ShortText
    url: Annotated[str, StringConstraints(min_length=8, max_length=2048, pattern=r"^https?://")]
    retrieved_at: Timestamp
    source_group_id: OpaqueID
    platform: ShortText

    @model_validator(mode="after")
    def chunk_link(self) -> Self:
        if not self.evidence_id.startswith(self.card_id + "#") or self.evidence_id.endswith("#"):
            raise ValueError("evidence_id must identify a chunk of card_id")
        return self


class DimensionScore(Contract):
    status: Literal["scored"] = "scored"
    dimension: Dimension
    score: Score
    confidence: Confidence
    evidence_ids: list[ShortText] = Field(min_length=1, max_length=200)
    features: dict[str, JsonValue] = Field(default_factory=dict)
    reason: Text
    rubric_version: ShortText
    model: ShortText

    @model_validator(mode="after")
    def unique_evidence(self) -> Self:
        if len(set(self.evidence_ids)) != len(self.evidence_ids):
            raise ValueError("evidence_ids must be unique")
        return self


class DimensionAbstention(Contract):
    status: Literal["abstained"] = "abstained"
    dimension: Dimension
    score: None = None
    confidence: None = None
    evidence_ids: list[ShortText] = Field(default_factory=list, max_length=0)
    missing_evidence: list[Text] = Field(min_length=1, max_length=100)
    reason: Text
    rubric_version: ShortText
    model: ShortText | None = None
    features: dict[str, JsonValue] = Field(default_factory=dict)


DimensionResult = Annotated[DimensionScore | DimensionAbstention, Field(discriminator="status")]


class GateFacts(Contract):
    evidence: list[EvidenceItem] = Field(max_length=1000)
    estimated_hours: Nonnegative | None
    legal_safety_blocker: Annotated[bool, Field(strict=True)] | None
    risk_reason: Text | None
    duplicate_checked: Annotated[bool, Field(strict=True)]
    duplicate_product: ShortText | None

    @model_validator(mode="after")
    def consistent_facts(self) -> Self:
        if self.duplicate_product is not None and not self.duplicate_checked:
            raise ValueError("named duplicate requires a competition check")
        if self.legal_safety_blocker is True and not self.risk_reason:
            raise ValueError("a legal/safety blocker needs an explicit reason")
        ids = [item.evidence_id for item in self.evidence]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate evidence_id in context")
        return self


class Thresholds(Contract):
    T_go: Annotated[Number, Field(ge=0, le=100)]
    T_no: Annotated[Number, Field(ge=0, le=100)]
    floor: Score

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.T_no > self.T_go:
            raise ValueError("T_no must not exceed T_go")
        return self


def check_weights(weights: dict[Dimension, float]) -> None:
    if set(weights) != set(DIMENSIONS) or not isclose(
        sum(weights.values()), 100, abs_tol=1e-8, rel_tol=0
    ):
        raise ValueError("six named weights must sum to 100")


class EngineConfig(Contract):
    weights: dict[Dimension, Annotated[Number, Field(ge=0, le=100)]]
    thresholds: Thresholds
    minimum_confidence: Confidence
    engine_version: ShortText
    rubric_set_version: ShortText
    profile_weights_version: ShortText

    @model_validator(mode="after")
    def valid_weights(self) -> Self:
        check_weights(self.weights)
        return self


def check_dimensions(scores: list[DimensionResult]) -> None:
    if len(scores) != 6 or {item.dimension for item in scores} != set(DIMENSIONS):
        raise ValueError("exactly six unique dimensions required")


class VerdictRequest(Contract):
    idea_id: OpaqueID
    version: Version
    run_id: OpaqueID
    profile: StudentProfile
    scores: list[DimensionResult] = Field(min_length=6, max_length=6)
    gate_facts: GateFacts
    config: EngineConfig

    @model_validator(mode="after")
    def verified_context(self) -> Self:
        check_dimensions(self.scores)
        evidence = {item.evidence_id for item in self.gate_facts.evidence}
        if any(
            isinstance(item, DimensionScore) and not set(item.evidence_ids) <= evidence
            for item in self.scores
        ):
            raise ValueError("numeric score cites an ID absent from verified evidence context")
        return self


class WhatIfSuggestion(Contract):
    change: Text
    new_score: Annotated[Number, Field(ge=0, le=100)] | None
    new_verdict: Verdict | None
    hypothetical: bool = True


class SensitivityScenario(Contract):
    name: ShortText
    verdict: Verdict | None = None
    score: Annotated[Number, Field(ge=0, le=100)] | None = None
    changed: bool = False
    reason: Text | None = None
    weights: dict[Dimension, Number] | None = None
    dimension: Dimension | None = None
    delta: Number | None = None


class Sensitivity(Contract):
    runs: Annotated[int, Field(strict=True, ge=0)]
    flipped: Annotated[int, Field(strict=True, ge=0)]
    scenarios: list[SensitivityScenario] = Field(default_factory=list)
    reason: Text | None = None

    @model_validator(mode="after")
    def count_flips(self) -> Self:
        if self.flipped > self.runs:
            raise ValueError("flipped cannot exceed runs")
        return self


class VerdictVersions(Contract):
    engine: ShortText
    rubrics: ShortText
    profile_weights: ShortText


class VerdictResult(Contract):
    idea_id: OpaqueID
    version: Version
    run_id: OpaqueID
    verdict: Verdict
    stability: Literal["STABLE", "BORDERLINE"] | None
    score: Annotated[Number, Field(ge=0, le=100)] | None
    confidence: Confidence | None
    gates: dict[GateName, GateStatus]
    weights: dict[Dimension, Annotated[Number, Field(ge=0, le=100)]]
    thresholds: Thresholds
    scores: list[DimensionResult] = Field(min_length=6, max_length=6)
    weakest_dimension: Dimension | None
    what_would_make_go: list[WhatIfSuggestion] = Field(default_factory=list)
    sensitivity: Sensitivity
    versions: VerdictVersions
    gate_reasons: dict[GateName, Text]
    missing_evidence: list[Text] = Field(default_factory=list)
    reason: Text

    @model_validator(mode="after")
    def complete_result(self) -> Self:
        check_dimensions(self.scores)
        check_weights(self.weights)
        if set(self.gates) != set(GATES) or set(self.gate_reasons) != set(GATES):
            raise ValueError("all four gate states/reasons required")
        incomplete = any(isinstance(item, DimensionAbstention) for item in self.scores)
        if incomplete and any(
            value is not None
            for value in (self.score, self.confidence, self.weakest_dimension, self.stability)
        ):
            raise ValueError("incomplete input cannot fabricate aggregate values or stability")
        if incomplete and (self.sensitivity.runs or self.sensitivity.flipped):
            raise ValueError("incomplete inputs have no sensitivity runs")
        if self.verdict != "INSUFFICIENT_EVIDENCE" and self.verdict != "NO-GO" and incomplete:
            raise ValueError("GO/PIVOT requires complete scores")
        return self


class TraceRecord(Contract):
    run_id: OpaqueID
    step_id: Annotated[int, Field(strict=True, ge=0)]
    parent_step: Annotated[int, Field(strict=True, ge=0)] | None
    agent: ShortText
    kind: Literal["tool_call", "llm_call", "decision"]
    tool: ShortText | None
    input: JsonValue
    output: JsonValue
    tokens_in: Annotated[int, Field(strict=True, ge=0)] | None
    tokens_out: Annotated[int, Field(strict=True, ge=0)] | None
    cost_usd: Nonnegative | None
    latency_ms: Nonnegative
    retries: Annotated[int, Field(strict=True, ge=0)]
    model: ShortText | None
    cache_hit: bool
    error: JsonValue = None
    ts: Timestamp
    versions: dict[str, str] | None = None
    fallback: bool | None = None
    approval: bool | None = None

    @model_validator(mode="after")
    def no_self_parent(self) -> Self:
        if self.parent_step == self.step_id:
            raise ValueError("step cannot parent itself")
        return self


class ErrorDetail(Contract):
    code: ShortText
    message: Text
    retryable: bool


class ErrorResponse(Contract):
    error: ErrorDetail
    run_id: OpaqueID | None = None
    request_id: OpaqueID | None = None


class ValidateInput(Contract):
    idea_text: Text
    title: ShortText | None = None
    profile_version: Version


class InternalValidateInput(ValidateInput):
    user_id: OpaqueID


class RunCreateRequest(InternalValidateInput):
    pass


class RunPatch(Contract):
    expected_state: RunState
    state: RunState
    result: VerdictResult | None = None
    error: ErrorDetail | None = None

    @model_validator(mode="after")
    def terminal_payload(self) -> Self:
        if (self.state == "completed") != (self.result is not None):
            raise ValueError("completed transition requires result, and only completed has result")
        if (self.state == "failed") != (self.error is not None):
            raise ValueError("failed transition requires error, and only failed has error")
        return self


class RunStart(Contract):
    run_id: OpaqueID
    idea_id: OpaqueID
    version: Version
    state: RunState


class RunRecord(RunStart):
    user_id: OpaqueID
    idea_text: Text
    title: ShortText
    profile: StudentProfile
    result: VerdictResult | None = None
    error: ErrorDetail | None = None
    created_at: Timestamp
    updated_at: Timestamp

    @model_validator(mode="after")
    def consistent_record(self) -> Self:
        if self.profile.user_id != self.user_id:
            raise ValueError("snapshot user mismatch")
        if self.result is not None and (
            self.result.idea_id,
            self.result.version,
            self.result.run_id,
        ) != (self.idea_id, self.version, self.run_id):
            raise ValueError("result identity mismatch")
        if (self.state == "completed") != (self.result is not None) or (self.state == "failed") != (
            self.error is not None
        ):
            raise ValueError("terminal state requires matching payload")
        if self.updated_at < self.created_at:
            raise ValueError("run update precedes creation")
        return self


class RunEvent(Contract):
    id: Annotated[int, Field(strict=True, ge=0)]
    event: ShortText
    data: dict[str, JsonValue]
    ts: Timestamp


class RecoveryRunPage(Contract):
    records: list[RunRecord] = Field(max_length=100)
    next_cursor: OpaqueID | None = None


class Credentials(Contract):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=12, max_length=128)


class UserResponse(Contract):
    user_id: OpaqueID


class LoginResponse(Contract):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: Annotated[int, Field(strict=True, ge=1)]


class VerifyRequest(Contract):
    access_token: Annotated[str, StringConstraints(min_length=1, max_length=4096)]
