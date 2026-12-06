"""Module-owned API-19 input v1; shared-schema adoption awaits Member 1 review."""

from typing import Self

from pydantic import Field, JsonValue, TypeAdapter, model_validator

from schemas.models import (
    Contract,
    Dimension,
    DimensionResult,
    EvidenceItem,
    OpaqueID,
    ShortText,
    StudentProfile,
    Text,
    Version,
)

RESULT: TypeAdapter[DimensionResult] = TypeAdapter(DimensionResult)


class ScoreRequest(Contract):
    contract_version: str = Field(default="m10-v1", pattern="^m10-v1$")
    run_id: OpaqueID
    idea_id: OpaqueID
    version: Version
    idea_text: Text
    profile: StudentProfile
    dimension: Dimension
    rubric_version: ShortText
    evidence: list[EvidenceItem] = Field(max_length=200)
    features: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def unique_evidence(self) -> Self:
        ids = [e.evidence_id for e in self.evidence]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate evidence")
        return self


def parse_result(raw: str, request: ScoreRequest) -> DimensionResult:
    result = RESULT.validate_json(raw)
    if (result.dimension, result.rubric_version) != (request.dimension, request.rubric_version):
        raise ValueError("dimension/rubric mismatch")
    if not set(result.evidence_ids) <= {e.evidence_id for e in request.evidence}:
        raise ValueError("unknown evidence IDs")
    # Computed features are authoritative input, never model estimates. A model may
    # omit them; copy the verified values, but still reject any invented values.
    if not result.features and request.features:
        result.features = request.features
    elif result.features != request.features:
        raise ValueError("model must preserve supplied computed features")
    return result
