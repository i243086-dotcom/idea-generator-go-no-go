"""Measure before/after verdict confusion without changing deployed engine configuration."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from schemas.models import EngineConfig, VerdictRequest
from services.verdict.app import decide_canonical

LABELS = ("GO", "PIVOT", "NO-GO", "BORDERLINE", "INSUFFICIENT_EVIDENCE")


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: str = Field(min_length=1)
    request: VerdictRequest
    human_label: Literal["GO", "PIVOT", "NO-GO", "BORDERLINE", "INSUFFICIENT_EVIDENCE"]
    reviewer: str = Field(min_length=1)
    reviewed_at: AwareDatetime
    reasoning: str = Field(min_length=20)


class TuningSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = Field(min_length=1)
    provenance: Literal["human_verified", "controlled_test_fixture"]
    purpose: Literal["verdict_tuning"]
    cases: list[Case] = Field(min_length=1)


def compare(
    data: TuningSet, scorer_ids: set[str], after: dict[str, EngineConfig], *, release: bool = True
) -> dict[str, Any]:
    if release and data.provenance != "human_verified":
        raise ValueError("actual human verdict labels required")
    if len({row.case_id for row in data.cases}) != len(data.cases):
        raise ValueError("duplicate tuning case")
    if any(row.request.idea_id in scorer_ids for row in data.cases):
        raise ValueError("scorer/verdict tuning idea leakage")
    required = {"GO", "NO-GO", "BORDERLINE", "INSUFFICIENT_EVIDENCE"}
    if release and not required <= {row.human_label for row in data.cases}:
        raise ValueError("human cases must cover GO/NO-GO/borderline/thin evidence")
    matrices = {
        name: {truth: dict.fromkeys(LABELS, 0) for truth in LABELS} for name in ("before", "after")
    }
    rows = []
    false_go: dict[str, list[str]] = {"before": [], "after": []}
    for row in data.cases:
        result: dict[str, Any] = {"case_id": row.case_id, "human_label": row.human_label}
        for name in ("before", "after"):
            req = (
                row.request
                if name == "before"
                else row.request.model_copy(update={"config": after[row.request.profile.goal]})
            )
            decision = decide_canonical(req)
            prediction = "BORDERLINE" if decision.stability == "BORDERLINE" else decision.verdict
            matrices[name][row.human_label][prediction] += 1
            if decision.verdict == "GO" and row.human_label not in {"GO", "BORDERLINE"}:
                false_go[name].append(row.case_id)
            result[name] = {
                "classification": prediction,
                "verdict": decision.verdict,
                "stability": decision.stability,
                "weighted_score": decision.score,
            }
        rows.append(result)
    return {
        "version": data.version,
        "provenance": data.provenance,
        "cases": len(rows),
        "matrices_rows_truth_columns_prediction": matrices,
        "false_go_case_ids": false_go,
        "predictions": rows,
        "configuration_applied": False,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    p.add_argument("--scorer-dataset", type=Path, required=True)
    p.add_argument("--after-config", type=Path, required=True)
    p.add_argument("--justification", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if len(args.justification.strip()) < 20:
        p.error(
            "substantive experiment justification required; configuration is never auto-applied"
        )
    data = TuningSet.model_validate_json(args.dataset.read_text(encoding="utf-8"))
    scorer = json.loads(args.scorer_dataset.read_text(encoding="utf-8"))
    if not isinstance(scorer.get("examples"), list) or not scorer["examples"]:
        p.error("actual scorer idea inventory required for disjointness")
    scorer_ids = {row["idea_id"] for row in scorer["examples"]}
    configs = json.loads(args.after_config.read_text(encoding="utf-8"))
    if set(configs) != {"startup", "portfolio", "course_project"}:
        p.error("three canonical goal presets required")
    result = compare(
        data,
        scorer_ids,
        {key: EngineConfig.model_validate(value) for key, value in configs.items()},
    )
    result.update(
        justification=args.justification,
        dataset_sha256=hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        scorer_inventory_sha256=hashlib.sha256(args.scorer_dataset.read_bytes()).hexdigest(),
        candidate_config_sha256=hashlib.sha256(args.after_config.read_bytes()).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
