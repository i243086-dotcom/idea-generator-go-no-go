"""Deterministic sensitivity and hypothetical score search; no external calls."""

from __future__ import annotations

import heapq
from collections.abc import Callable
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
    seen: set[str] = set()
    counts: dict[str, int] = {}
    evidence = {e.evidence_id for e in req.gate_facts.evidence}
    for objection in objections:
        key = str(objection.get("objection_id", ""))
        ids = objection.get("evidence_ids", [])
        if (
            not key
            or key in seen
            or not objection.get("accepted")
            or not ids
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
    levels = [
        [min(5, scores[d].score + 0.5 * i) for i in range(12) if scores[d].score + 0.5 * i < 5]
        + [5.0]
        for d in DIMENSIONS
    ]
    initial = (0,) * 6
    queue: list[tuple[float, int, tuple[int, ...]]] = [(0, 0, initial)]
    seen: set[tuple[int, ...]] = {initial}
    while queue:
        _, _, state = heapq.heappop(queue)
        candidate = req.model_copy(deep=True)
        for item in candidate.scores:
            assert isinstance(item, DimensionScore)
            item.score = levels[DIMENSIONS.index(item.dimension)][
                state[DIMENSIONS.index(item.dimension)]
            ]
        result = evaluate(candidate)
        if result.verdict == "GO":
            changes = [
                f"{d}: {scores[d].score:g} -> {levels[i][state[i]]:g}"
                for i, d in enumerate(DIMENSIONS)
                if state[i]
            ]
            return {
                "suggestions": [
                    {
                        "change": "Hypothetical: " + "; ".join(changes),
                        "new_score": result.score,
                        "new_verdict": "GO",
                        "hypothetical": True,
                    }
                ],
                "hypothetical": True,
                "reason": "Minimum total score increase; requires new evidence and rescoring",
            }
        for i in range(6):
            next_state = list(state)
            next_state[i] += 1
            neighbor = tuple(next_state)
            if next_state[i] >= len(levels[i]) or neighbor in seen:
                continue
            seen.add(neighbor)
            cost = sum(levels[j][neighbor[j]] - scores[d].score for j, d in enumerate(DIMENSIONS))
            heapq.heappush(queue, (cost, sum(v > 0 for v in neighbor), neighbor))
    return {"suggestions": [], "hypothetical": True, "reason": "No score-only GO exists"}
