"""Synthetic dated observations test descriptive rules, not actual corpus trends."""

import json
from datetime import date

import pytest

from services.analyst.app import analyze


def record(number, month):
    return {
        "id": f"synthetic_{number:03}",
        "data": {
            "summary": "student homework planning deadlines",
            "text": "Looking for a student planner",
            "url": "https://example.invalid/test",
            "published_at": f"2026-{month:02}-10",
        },
        "quote": "Looking for a student planner",
        "provenance": {"publication_kind": "submission"},
        "evidence_id": f"synthetic_{number:03}#c0",
        "embedding": json.dumps([1.0] + [0.0] * 383),
    }


def test_empty_and_thin_trends_never_fabricate_launches_or_confidence():
    assert analyze([], "fixture").niches == []
    result = analyze([record(1, 6), record(2, 7)], "fixture", date(2026, 12, 5))
    assert sum(niche.size for niche in result.niches) == 2
    assert all(
        niche.trend == "insufficient_data" and niche.confidence == 0 for niche in result.niches
    )
    assert all(month.launches is None for niche in result.niches for month in niche.monthly)
    assert any(niche.gaps for niche in result.niches)


@pytest.mark.parametrize("counts,expected", [(range(2, 14, 2), "rising"), ([4] * 6, "flat"), ([30]*6,"saturated")])
def test_actual_month_axis_and_normalized_slope(counts, expected):
    records = []
    for month, count in zip(range(6, 12), counts, strict=True):
        records.extend(record(len(records) + n, month) for n in range(count))
    result = analyze(records, "fixture", date(2026, 12, 5))
    assert sum(niche.size for niche in result.niches) == len(records)
    assert result.niches[0].trend == expected
    assert sum(month.mentions for niche in result.niches for month in niche.monthly) == len(records)
    assert result.niches[0].gaps[0].interpretation == "observed_request"
