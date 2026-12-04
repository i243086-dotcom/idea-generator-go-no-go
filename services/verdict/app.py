from __future__ import annotations

import hmac
import os
from enum import Enum
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from schemas.models import Sensitivity, Thresholds, VerdictVersions
from schemas.models import VerdictRequest as CanonicalVerdictRequest
from schemas.models import VerdictResult as CanonicalVerdictResult

DIMS = ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning")
WEIGHTS = {
    "startup": (25, 20, 20, 15, 15, 5),
    "portfolio": (15, 15, 15, 25, 10, 20),
    "course_project": (10, 10, 15, 35, 10, 20),
}


class Goal(str, Enum):
    startup = "startup"
    portfolio = "portfolio"
    course_project = "course_project"


class Profile(BaseModel):
    user_id: str
    skills: list[str]
    hours_per_week: float = Field(ge=0)
    weeks_available: int = Field(ge=1)
    team_size: int = Field(ge=1)
    compute: str
    goal: Goal
    interests: list[str]
    profile_version: int = Field(ge=1)


class Evidence(BaseModel):
    evidence_id: str
    source_group_id: str
    platform: str
    source: str = ""
    url: str = ""
    quote: str = ""


class Scored(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["scored"] = "scored"
    dimension: str
    score: float = Field(ge=0, le=5)
    confidence: float = Field(ge=0, le=1)
    evidence_ids: list[str]
    features: dict = {}
    reason: str
    rubric_version: str
    model: str


class Abstained(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["abstained"] = "abstained"
    dimension: str
    score: None = None
    confidence: None = None
    evidence_ids: list[str] = []
    missing_evidence: list[str]
    reason: str
    rubric_version: str
    model: str | None = None
    features: dict = {}


class Gates(BaseModel):
    evidence: str
    feasibility: str
    risk: str
    duplicate: str


class GateFacts(BaseModel):
    evidence: list[Evidence] = []
    estimated_hours: float | None = None
    legal_safety_blocker: bool | None = None
    risk_reason: str | None = None
    duplicate_checked: bool = False
    duplicate_product: str | None = None


class Config(BaseModel):
    weights: list[float]
    T_go: float = 70
    T_no: float = 50
    floor: float = 1.5
    minimum_confidence: float = 0.5
    engine_version: str = "m11@v1"
    rubric_set_version: str = "r1"
    profile_weights_version: str = "w1"

    @model_validator(mode="after")
    def valid(self):
        if len(self.weights) != 6 or abs(sum(self.weights) - 100) > 1e-6 or self.T_no > self.T_go:
            raise ValueError("invalid engine configuration")
        return self


class Request(BaseModel):
    idea_id: str
    version: int = Field(ge=1)
    run_id: str
    profile: Profile
    scores: list[Scored | Abstained]
    gate_facts: GateFacts
    config: Config


class Result(BaseModel):
    idea_id: str
    version: int
    run_id: str
    verdict: str
    stability: str | None
    score: float | None
    confidence: float | None
    gates: Gates
    weights: list[float]
    thresholds: dict
    scores: list[Scored | Abstained]
    weakest_dimension: str | None
    what_would_make_go: list[dict]
    sensitivity: dict
    versions: dict
    gate_reasons: list[str] = []
    missing_evidence: list[str] = []
    reason: str = ""


def _gate(req: Request):
    groups = {e.source_group_id for e in req.gate_facts.evidence}
    plats = {e.platform for e in req.gate_facts.evidence}
    evidence = (
        "pass"
        if len(groups) >= 3 and len(plats) >= 2
        else ("unknown" if not req.gate_facts.evidence else "fail")
    )
    available = req.profile.hours_per_week * req.profile.weeks_available * req.profile.team_size
    feasibility = (
        "pass"
        if req.gate_facts.estimated_hours is not None
        and req.gate_facts.estimated_hours <= available
        else ("fail" if req.gate_facts.estimated_hours is not None else "unknown")
    )
    risk = (
        "fail"
        if req.gate_facts.legal_safety_blocker is True
        else ("pass" if req.gate_facts.legal_safety_blocker is False else "unknown")
    )
    duplicate = (
        "fail"
        if req.gate_facts.duplicate_checked and req.gate_facts.duplicate_product
        else ("pass" if req.gate_facts.duplicate_checked else "unknown")
    )
    if duplicate == "fail":
        differentiation = next((s for s in req.scores if s.dimension == "differentiation"), None)
        duplicate = (
            "unknown"
            if not isinstance(differentiation, Scored)
            else ("pass" if differentiation.score >= 3 else "fail")
        )
    return Gates(
        evidence=evidence, feasibility=feasibility, risk=risk, duplicate=duplicate
    ), available


def decide(req: Request) -> Result:
    gates, available = _gate(req)
    scored = {s.dimension: s for s in req.scores if isinstance(s, Scored)}
    missing = [s.dimension for s in req.scores if isinstance(s, Abstained)]
    reasons = []
    if gates.evidence != "pass":
        reasons.append("evidence gate requires three independent source groups on two platforms")
    if gates.feasibility == "fail":
        reasons.append(f"estimated effort exceeds available {available:g} person-hours")
    if gates.risk == "fail":
        reasons.append(req.gate_facts.risk_reason or "known legal or safety blocker")
    if gates.duplicate == "fail":
        reasons.append(f"duplicate product: {req.gate_facts.duplicate_product}")
    conf = score = None
    weakest = None
    verdict = "INSUFFICIENT_EVIDENCE"
    if gates.evidence == "pass" and all(d in scored for d in DIMS):
        conf = 0.7 * sum(scored[d].confidence for d in DIMS) / 6 + 0.3 * min(
            1, len({e.source_group_id for e in req.gate_facts.evidence}) / 5
        )
        score = sum(w * scored[d].score for w, d in zip(req.config.weights, DIMS)) / 5
        weakest = min(DIMS, key=lambda d: (scored[d].score, DIMS.index(d)))
        gate_values = gates.model_dump().values()
        if any(x == "fail" for x in gate_values):
            verdict = "NO-GO"
        elif any(x == "unknown" for x in gate_values) or conf < req.config.minimum_confidence:
            verdict = "INSUFFICIENT_EVIDENCE"
        elif score < req.config.T_no:
            verdict = "NO-GO"
        elif any(scored[d].score < req.config.floor for d in DIMS[:5]):
            verdict = "PIVOT"
        elif score >= req.config.T_go:
            verdict = "GO"
        else:
            verdict = "PIVOT"
    else:
        reasons.extend(
            f"missing {d} evidence-backed score" for d in missing or DIMS if d not in scored
        )
        if gates.evidence == "pass" and any(
            value == "fail" for value in gates.model_dump().values()
        ):
            verdict = "NO-GO"
    return Result(
        idea_id=req.idea_id,
        version=req.version,
        run_id=req.run_id,
        verdict=verdict,
        stability=None,
        score=score,
        confidence=conf,
        gates=gates,
        weights=req.config.weights,
        thresholds={"T_go": req.config.T_go, "T_no": req.config.T_no, "floor": req.config.floor},
        scores=req.scores,
        weakest_dimension=weakest,
        what_would_make_go=[],
        sensitivity={"runs": 0, "flipped": 0, "reason": "incomplete sensitivity input"},
        versions={
            "engine": req.config.engine_version,
            "rubrics": req.config.rubric_set_version,
            "profile_weights": req.config.profile_weights_version,
        },
        gate_reasons=reasons,
        missing_evidence=missing,
        reason="; ".join(reasons),
    )


app = FastAPI(title="M11 Verdict Engine")
TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN")


def _auth(value: str | None) -> None:
    if not TOKEN or not value or not hmac.compare_digest(value, TOKEN):
        raise HTTPException(status_code=401, detail="invalid internal token")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return (
        {"status": "ready", "engine_version": "m11@v1"}
        if TOKEN
        else {"status": "not_ready", "reason": "INTERNAL_SERVICE_TOKEN is not configured"}
    )


def _base_canonical(req: CanonicalVerdictRequest) -> CanonicalVerdictResult:
    local = Request(
        idea_id=req.idea_id,
        version=req.version,
        run_id=req.run_id,
        profile=Profile.model_validate(req.profile.model_dump()),
        scores=[
            Scored.model_validate(x.model_dump())
            if x.status == "scored"
            else Abstained.model_validate(x.model_dump())
            for x in req.scores
        ],
        gate_facts=GateFacts(
            evidence=[Evidence.model_validate(x.model_dump()) for x in req.gate_facts.evidence],
            estimated_hours=req.gate_facts.estimated_hours,
            legal_safety_blocker=req.gate_facts.legal_safety_blocker,
            risk_reason=req.gate_facts.risk_reason,
            duplicate_checked=req.gate_facts.duplicate_checked,
            duplicate_product=req.gate_facts.duplicate_product,
        ),
        config=Config(
            weights=[req.config.weights[d] for d in DIMS],
            T_go=req.config.thresholds.T_go,
            T_no=req.config.thresholds.T_no,
            floor=req.config.thresholds.floor,
            minimum_confidence=req.config.minimum_confidence,
            engine_version=req.config.engine_version,
            rubric_set_version=req.config.rubric_set_version,
            profile_weights_version=req.config.profile_weights_version,
        ),
    )
    result = decide(local)
    gate_values = result.gates.model_dump()
    reasons = {k: (result.reason or "gate evaluated") for k in gate_values}
    thresholds = Thresholds(
        T_go=local.config.T_go, T_no=local.config.T_no, floor=local.config.floor
    )
    return CanonicalVerdictResult(
        idea_id=result.idea_id,
        version=result.version,
        run_id=result.run_id,
        verdict=result.verdict,
        stability=result.stability,
        score=result.score,
        confidence=result.confidence,
        gates=gate_values,
        weights=dict(zip(DIMS, result.weights)),
        thresholds=thresholds,
        scores=req.scores,
        weakest_dimension=result.weakest_dimension,
        what_would_make_go=[],
        sensitivity=Sensitivity(
            runs=0, flipped=0, reason="sensitivity pending canonical engine completion"
        ),
        versions=VerdictVersions(
            engine=local.config.engine_version,
            rubrics=local.config.rubric_set_version,
            profile_weights=local.config.profile_weights_version,
        ),
        gate_reasons=reasons,
        missing_evidence=result.missing_evidence,
        reason=result.reason
        or f"{result.verdict}: weighted score {result.score}; all gates evaluated",
    )


def decide_canonical(req: CanonicalVerdictRequest) -> CanonicalVerdictResult:
    from services.verdict.analysis import sensitivity

    result = _base_canonical(req)
    result.sensitivity = sensitivity(req, result, _base_canonical)
    if result.sensitivity.runs:
        result.stability = "BORDERLINE" if result.sensitivity.flipped else "STABLE"
    return result


@app.post("/verdict", response_model=CanonicalVerdictResult)
def verdict(req: CanonicalVerdictRequest, x_internal_token: str | None = Header(default=None)):
    _auth(x_internal_token)
    return decide_canonical(req)


@app.post("/legacy-verdict", response_model=Result)
def legacy_verdict(req: Request, x_internal_token: str | None = Header(default=None)):
    _auth(x_internal_token)
    return decide(req)


@app.post("/whatif")
def whatif(req: CanonicalVerdictRequest, x_internal_token: str | None = Header(default=None)):
    _auth(x_internal_token)
    from services.verdict.analysis import whatif as search

    return search(req, _base_canonical)
