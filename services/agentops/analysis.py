"""Measured trace aggregates and explicitly scoped corpus/verdict drift."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from schemas.models import IdeaCard, TraceRecord, VerdictResult


def injection_blocked(item: TraceRecord) -> bool | None:
    if not isinstance(item.output, dict):
        return None
    flag = item.output.get("blocked_injection")
    if isinstance(flag, bool):
        return flag
    count = item.output.get("sanitized_fields")
    if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
        return count > 0
    return None


def aggregate(items: list[TraceRecord]) -> dict[str, Any]:
    latencies = sorted(item.latency_ms for item in items)
    count = len(items)
    injection_events = [injection_blocked(item) for item in items]
    return {
        "trace_events": count,
        "runs": len({item.run_id for item in items}),
        "tokens_in": sum(item.tokens_in or 0 for item in items)
        if all(item.tokens_in is not None for item in items)
        else None,
        "tokens_out": sum(item.tokens_out or 0 for item in items)
        if all(item.tokens_out is not None for item in items)
        else None,
        "cost_usd": sum(item.cost_usd or 0 for item in items)
        if all(item.cost_usd is not None for item in items)
        else None,
        "unknown_cost_events": sum(item.cost_usd is None for item in items),
        "latency_ms_total": sum(latencies),
        "latency_ms_p50": latencies[(count - 1) // 2] if count else None,
        "latency_ms_p95": latencies[min(count - 1, (95 * count + 99) // 100 - 1)]
        if count
        else None,
        "cache_hits": sum(item.cache_hit for item in items),
        "cache_hit_rate": sum(item.cache_hit for item in items) / count if count else None,
        "retries": sum(item.retries for item in items),
        "fallbacks": sum(item.fallback is True for item in items),
        "fallback_unknown": sum(item.fallback is None for item in items),
        "approvals": sum(item.approval is True for item in items),
        "declines": sum(item.approval is False for item in items),
        "errors": sum(item.error is not None for item in items),
        "blocked_injections": sum(flag is True for flag in injection_events),
        "injection_checks_unknown": sum(flag is None for flag in injection_events),
        "agents": dict(sorted(Counter(item.agent for item in items).items())),
        "unknown_usage_events": sum(
            item.tokens_in is None or item.tokens_out is None for item in items
        ),
    }


class DriftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_version: Literal["agentops-drift-v1"] = "agentops-drift-v1"
    provenance: Literal["actual_corpus", "controlled_test_fixture"]
    corpus_version: str = Field(min_length=1, max_length=256)
    as_of: AwareDatetime
    freshness_days: int = Field(default=90, ge=1, le=3650)
    expected_niches: list[str] = Field(default_factory=list, max_length=100)
    cards: list[IdeaCard] = Field(max_length=10000)
    verdicts: list[VerdictResult] = Field(default_factory=list, max_length=10000)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({card.id for card in self.cards}) != len(self.cards):
            raise ValueError("duplicate corpus card")
        keys = [(v.run_id, v.idea_id, v.version) for v in self.verdicts]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate verdict version")
        if len(set(self.expected_niches)) != len(self.expected_niches):
            raise ValueError("duplicate expected niche")
        if any(card.fetched_at > self.as_of for card in self.cards):
            raise ValueError("snapshot cannot precede card collection")
        return self


def drift(data: DriftInput) -> dict[str, Any]:
    dates = [card.published_at for card in data.cards if card.published_at is not None]
    ages = [(data.as_of.date() - day).days for day in dates]
    known_ages = [age for age in ages if age >= 0]
    niches = Counter(tag for card in data.cards for tag in set(card.niche_tags))
    covered = [tag for tag in data.expected_niches if niches[tag]]
    return {
        "report_version": data.report_version,
        "provenance": data.provenance,
        "corpus_version": data.corpus_version,
        "as_of": data.as_of.isoformat(),
        "cards": len(data.cards),
        "publication_unknown": len(data.cards) - len(dates),
        "publication_future": sum(age < 0 for age in ages),
        "freshness_days": data.freshness_days,
        "fresh_fraction_known_dates": sum(age <= data.freshness_days for age in known_ages)
        / len(known_ages)
        if known_ages
        else None,
        "niche_counts": dict(sorted(niches.items())),
        "niche_coverage": len(covered) / len(data.expected_niches)
        if data.expected_niches
        else None,
        "missing_niches": sorted(set(data.expected_niches) - set(covered)),
        "verdict_count": len(data.verdicts),
        "verdict_distribution": dict(sorted(Counter(v.verdict for v in data.verdicts).items())),
        "verdict_scope": "supplied distinct run/idea/version outcomes; not human ground truth",
        "release_baseline": False,
    }


class EvaluationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_version: Literal["agentops-fault-v1"]
    provenance: Literal["controlled_test_fixture"]
    measured_at: AwareDatetime
    source_commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    scenarios: dict[str, bool]
    traces: list[TraceRecord] = Field(max_length=100)
    release_baseline: Literal[False]

    @model_validator(mode="after")
    def complete(self) -> Self:
        if set(self.scenarios) != {"invalid_json", "timeout", "empty_source", "poisoned_page"}:
            raise ValueError("all four controlled scenarios required")
        if len(self.traces) != 4 or len({t.step_id for t in self.traces}) != 4:
            raise ValueError("four unique measured scenario traces required")
        return self


def measured_now() -> datetime:
    from datetime import timezone

    return datetime.now(timezone.utc)
