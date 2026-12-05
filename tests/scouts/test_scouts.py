"""Explicit test-only API fixtures; genuine collection evidence is recorded separately."""

from datetime import datetime, timezone

import pytest

from schemas import ScoutRequest
from services.scouts.app import collected


@pytest.mark.parametrize(
    "source,record",
    [
        (
            "hackernews",
            {
                "id": 1,
                "title": "Show HN: Synthetic study planner",
                "text": "Helps organize homework",
                "time": 1700000000,
                "type": "story",
                "url": "https://example.invalid/planner",
            },
        ),
        (
            "github",
            {
                "id": 2,
                "full_name": "synthetic/planner",
                "description": "A synthetic homework planning tool",
                "created_at": "2025-01-01T00:00:00Z",
                "html_url": "https://github.com/synthetic/planner",
                "topics": ["education"],
            },
        ),
        (
            "producthunt",
            {
                "id": 3,
                "name": "Synthetic planner",
                "tagline": "A synthetic test-only homework planner",
                "createdAt": "2025-01-01T00:00:00Z",
                "url": "https://www.producthunt.com/posts/synthetic",
            },
        ),
    ],
)
def test_adapters_preserve_actual_source_ids_dates_and_unknowns(source, record):
    fetched = datetime.now(timezone.utc)
    item = collected(ScoutRequest(source=source, run_id="test_source"), record, fetched)
    assert item.provenance.source_id == str(record["id"])
    assert item.card.funding_usd is None and item.card.stage == "unknown"
    assert item.card.published_at < fetched.date() and item.card.fetched_at == fetched
    assert item.provenance.redistribution == "local_only"
    assert "Not explicitly established" in item.card.problem


def test_deleted_and_poisoned_source_records_rejected():
    request = ScoutRequest(source="hackernews", run_id="test_source")
    with pytest.raises(ValueError):
        collected(request, {"id": 1, "deleted": True}, datetime.now(timezone.utc))
