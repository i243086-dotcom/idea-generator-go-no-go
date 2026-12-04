"""Deterministic sensitivity and hypothetical score search; no external calls."""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from schemas.models import (
    DimensionScore,
    Sensitivity,
    SensitivityScenario,
    VerdictRequest,
    VerdictResult,
)
from services.verdict.config import ORDER

DIMENSIONS = ORDER


def sensitivity(
    req: VerdictRequest,
    baseline: VerdictResult,
    evaluate: Callable[[VerdictRequest], VerdictResult],
) -> Sensitivity:
    if any(not isinstance(s, DimensionScore) for s in req.scores):
        return Sensitivity(
            runs=0, flipped=0, reason="Incomplete scores have no numeric sensitivity"
        )
    scenarios = []
    for dimension in DIMENSIONS:
        for factor in (0.8, 1.2):
            weights = dict(req.config.weights)
            target = weights[dimension] * factor
            if target > 100:
                scenarios.append(
                    SensitivityScenario(
                        name=f"{dimension} weight {factor}",
                        reason="Perturbation would exceed total weight",
                    )
                )
                continue
            others = 100 - weights[dimension]
            for other in DIMENSIONS:
                if other != dimension:
                    weights[other] = (
                        weights[other] * (100 - target) / others if others else (100 - target) / 5
                    )
            weights[dimension] = target
            candidate = req.model_copy(deep=True)
            candidate.config.weights = weights
            result = evaluate(candidate)
            scenarios.append(
                SensitivityScenario(
                    name=f"{dimension} weight {factor}",
                    weights=weights,
                    verdict=result.verdict,
                    score=result.score,
                    changed=result.verdict != baseline.verdict,
                )
            )
    least = min(
        req.scores,
        key=lambda s: (
            s.confidence if s.confidence is not None else 0,
            DIMENSIONS.index(s.dimension),
        ),
    )
    for delta in (-1, 1):
        candidate = req.model_copy(deep=True)
        item = next(s for s in candidate.scores if s.dimension == least.dimension)
        assert isinstance(item, DimensionScore)
        item.score = min(5, max(0, item.score + delta))
        result = evaluate(candidate)
        scenarios.append(
            SensitivityScenario(
                name=f"{least.dimension} score {delta:+d}",
                dimension=least.dimension,
                delta=delta,
                verdict=result.verdict,
                score=result.score,
                changed=result.verdict != baseline.verdict,
            )
        )
    return Sensitivity(runs=14, flipped=sum(s.changed for s in scenarios), scenarios=scenarios)


def challenge(req: VerdictRequest, objections: list[dict[str, Any]]) -> VerdictRequest:
    """Apply unique accepted evidence-backed objections, capped per dimension."""
    result = req.model_copy(deep=True)
    # Carry engine bookkeeping with the returned immutable input snapshot, allowing another
    # accepted-objection batch in the same run/version without repeated deductions. The
    # namespaced field is engine-owned; public/scorer inputs do not supply acceptance grants.
    seen: set[str] = set()
    counts: dict[str, int] = {}
    identity = f"{req.run_id}:{req.idea_id}:{req.version}"
    for score in result.scores:
        prior = score.features.get("engine_challenge_ledger")
        if isinstance(prior, dict) and prior.get("identity") == identity:
            ids = prior.get("objection_ids")
            if isinstance(ids, list) and all(isinstance(value, str) for value in ids):
                seen.update(str(value) for value in ids)
                counts[score.dimension] = min(2, len(ids))
    evidence = {e.evidence_id for e in req.gate_facts.evidence}
    for objection in objections:
        key = str(objection.get("objection_id", ""))
        ids = objection.get("evidence_ids", [])
        if (
            not key
            or key in seen
            or objection.get("accepted") is not True
            or not isinstance(ids, list)
            or not ids or not all(isinstance(value, str) for value in ids)
            or not set(ids) <= evidence
        ):
            continue
        seen.add(key)
        dimension = str(objection.get("dimension", ""))
        if counts.get(dimension, 0) >= 2:
            continue
        for item in result.scores:
            if item.dimension == dimension and isinstance(item, DimensionScore):
                item.score = max(0, item.score - 0.5)
                item.confidence = max(0, item.confidence - 0.1)
                counts[dimension] = counts.get(dimension, 0) + 1
                prior = item.features.get("engine_challenge_ledger")
                prior_ids = prior.get("objection_ids", []) if isinstance(prior, dict) else []
                item.features["engine_challenge_ledger"] = {
                    "identity": identity,
                    "objection_ids": [*prior_ids, key] if isinstance(prior_ids, list) else [key],
                }
    return result


def whatif(
    req: VerdictRequest, evaluate: Callable[[VerdictRequest], VerdictResult]
) -> dict[str, Any]:
    baseline = evaluate(req)
    if baseline.verdict == "GO":
        return {
            "suggestions": [],
            "hypothetical": True,
            "reason": "Already GO; no improvement required",
        }
    if (
        baseline.confidence is None
        or baseline.confidence < req.config.minimum_confidence
        or any(v != "pass" for v in baseline.gates.values())
    ):
        return {
            "suggestions": [],
            "hypothetical": True,
            "reason": baseline.reason,
            "prerequisites": baseline.gate_reasons,
        }
    scores = {s.dimension: s for s in req.scores if isinstance(s, DimensionScore)}
    # Exact suffix dynamic programming avoids exponential heap traversal. For each total
    # increase/count, keep maximum reachable weighted gain; reconstruct earliest dimensions
    # first only after the minimum feasible cost and changed-dimension count are known.
    origins = [Decimal(str(scores[d].score)) for d in DIMENSIONS]
    weights = [Decimal(str(req.config.weights[d])) for d in DIMENSIONS]
    levels: list[list[Decimal]] = []
    for i, origin in enumerate(origins):
        candidates = {min(Decimal(5), origin + Decimal("0.5") * n) for n in range(12)}
        levels.append(sorted(v for v in candidates if i == 5 or v >= Decimal(str(req.config.thresholds.floor))))
    suffix: list[dict[tuple[Decimal, int], Decimal]] = [{} for _ in range(7)]
    suffix[6][(Decimal(0), 0)] = Decimal(0)
    for i in range(5, -1, -1):
        for value in levels[i]:
            increase = value - origins[i]
            for (cost, count), gain in suffix[i + 1].items():
                key = (cost + increase, count + int(increase > 0))
                suffix[i][key] = max(suffix[i].get(key, Decimal(-1)), gain + increase * weights[i])
    target = max(Decimal(0), Decimal(str(req.config.thresholds.T_go)) * 5 - sum(
        weight * origin for weight, origin in zip(weights, origins)))
    feasible = sorted(key for key, gain in suffix[0].items() if gain + Decimal("1e-9") >= target)
    if not feasible:
        return {"suggestions": [], "hypothetical": True, "reason": "No score-only GO exists"}
    cost, count = feasible[0]
    remaining_cost, remaining_count, remaining_gain = cost, count, target
    selected: list[Decimal] = []
    for i in range(6):
        for value in reversed(levels[i]):
            increase = value - origins[i]
            key = (remaining_cost - increase, remaining_count - int(increase > 0))
            if key in suffix[i + 1] and suffix[i + 1][key] + increase * weights[i] + Decimal("1e-9") >= remaining_gain:
                selected.append(value)
                remaining_cost, remaining_count = key
                remaining_gain -= increase * weights[i]
                break
    assert remaining_cost == 0 and remaining_count == 0 and remaining_gain <= Decimal("1e-9")
    candidate = req.model_copy(deep=True)
    for item in candidate.scores:
        assert isinstance(item, DimensionScore)
        item.score = float(selected[DIMENSIONS.index(item.dimension)])
    result = evaluate(candidate)
    assert result.verdict == "GO", "Counterfactual must satisfy the actual engine"
    stability = sensitivity(candidate, result, evaluate)
    changes = {d: float(selected[i] - origins[i]) for i, d in enumerate(DIMENSIONS) if selected[i] != origins[i]}
    return {
        "suggestions": [{"change": "Hypothetical: " + "; ".join(
            f"{d}: {scores[d].score:g} -> {selected[i]:g}" for i, d in enumerate(DIMENSIONS) if d in changes),
            "new_score": result.score, "new_verdict": result.verdict, "hypothetical": True}],
        "hypothetical": True, "total_increase": float(cost), "changes": changes,
        "stability": "BORDERLINE" if stability.flipped else "STABLE",
        "reason": "Minimum total increase, then fewest dimensions, then fixed dimension order; requires evidence and rescoring",
    }
