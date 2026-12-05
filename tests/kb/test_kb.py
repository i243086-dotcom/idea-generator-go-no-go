"""Actual PostgreSQL/vector/model integration on an owned disposable DB; fixtures synthetic."""

import hashlib
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy import text as sql_text
from sqlalchemy.engine import make_url

from jobs.ingestion.pipeline import canonical_url, chunks, ingest
from schemas import CollectedCard, IngestRequest
from services.common.rag_models import Models
from services.kb import app as kb
from services.kb.database import engine


@pytest.fixture(scope="module")
def database():
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("Needs isolated PostgreSQL test resources")
    url = make_url(os.environ["TEST_DATABASE_URL"])
    name = "p2_test_" + uuid.uuid4().hex
    master = url.set(drivername="postgresql", database="postgres").render_as_string(
        hide_password=False
    )
    with psycopg.connect(master, autocommit=True) as db:
        db.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    target = url.set(database=name).render_as_string(hide_password=False)
    env = os.environ.copy() | {"KB_DATABASE_URL": target}
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "services/kb/alembic.ini", "upgrade", "head"],
        check=True,
        env=env,
        capture_output=True,
    )
    instance = engine(target)
    yield instance
    instance.dispose()
    with psycopg.connect(master, autocommit=True) as db:
        db.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def card(index, text, source="github", product=None):
    now = datetime.now(timezone.utc)
    return CollectedCard.model_validate(
        {
            "card": {
                "id": "synthetic_" + index,
                "name": index,
                "summary": text,
                "problem": "Synthetic test-only description",
                "customer": "Synthetic test-only students",
                "niche_tags": ["education"] if index == "planner" else ["infrastructure"],
                "stage": "unknown",
                "funding_usd": None,
                "source": source,
                "url": "https://example.invalid/" + index,
                "published_at": "2025-01-01",
                "fetched_at": now,
                "text": text,
            },
            "provenance": {
                "source": source,
                "source_id": index,
                "source_url": "https://example.invalid/" + index,
                "product_url": product,
                "publication_kind": {
                    "github": "repository_created",
                    "producthunt": "product_post",
                    "hackernews": "submission",
                }[source],
                "source_group_id": "synthetic_origin_" + index,
                "fetched_at": now,
                "attribution": "SYNTHETIC TEST FIXTURE",
            },
        }
    )


@pytest.fixture(scope="module")
def populated(database):
    models = Models()
    records = [
        card(
            "planner",
            "Open source student task planner organizing homework deadlines and study sessions",
            product="https://planner.example.invalid/",
        ),
        card(
            "backup",
            "PostgreSQL database backup restore replication and point in time recovery automation",
            "producthunt",
        ),
        card(
            "accessibility",
            "Screen reader accessibility keyboard navigation checker for blind web users",
            "hackernews",
        ),
    ]
    report = ingest(IngestRequest(run_id="synthetic_initial", cards=records), database, models)
    assert report.added == 3 and report.rejected == 0
    return database, models, records


def test_real_embeddings_idempotent_and_canonical_citation_ids(populated):
    db, models, records = populated
    original = ingest(IngestRequest(run_id="synthetic_initial", cards=records), db, models)
    repeated = ingest(IngestRequest(run_id="synthetic_repeat", cards=records), db, models)
    assert original.added == 3 and repeated.added == 0 and repeated.duplicates == 3
    assert repeated.corpus_version == original.corpus_version
    duplicate = card(
        "syndicated",
        "A separately written source description of the same homework planning product",
        "hackernews",
        "http://www.planner.example.invalid/?utm_source=mirror",
    )
    report = ingest(IngestRequest(run_id="synthetic_cross_source", cards=[duplicate]), db, models)
    assert report.duplicates == 1 and report.added == 0
    alias_repeat = ingest(
        IngestRequest(run_id="synthetic_alias_repeat", cards=[duplicate]), db, models
    )
    assert alias_repeat.updated == 0 and alias_repeat.duplicates == 1
    primary_repeat = ingest(
        IngestRequest(run_id="synthetic_primary_repeat", cards=records), db, models
    )
    assert primary_repeat.updated == 0 and primary_repeat.duplicates == 3
    text = records[0].card.text
    expected = "synthetic_planner#c" + hashlib.sha256(text.encode()).hexdigest()[:20]
    with db.connect() as connection:
        actual = connection.execute(
            sql_text(
                "SELECT evidence_id,quote,vector_dims(embedding) FROM kb.chunks WHERE card_id=:id"
            ),
            {"id": "synthetic_planner"},
        ).one()
        assert actual == (expected, text, 384)
    assert (
        canonical_url("http://www.planner.example.invalid/?utm_campaign=x")
        == "https://planner.example.invalid/"
    )
    assert chunks("bounded text") == ["bounded text"]


def test_primary_freshness_advances_without_reembedding_or_stale_overwrite(database, monkeypatch):
    models = Models()
    record = card("freshness", "Metered financial transaction reconciliation ledger automation")
    earlier = datetime(2025, 1, 1, tzinfo=timezone.utc)
    later = datetime(2025, 1, 2, tzinfo=timezone.utc)
    record.card.fetched_at = record.provenance.fetched_at = earlier
    initial = ingest(IngestRequest(run_id="freshness_initial", cards=[record]), database, models)
    with database.connect() as db:
        chunks_before = db.execute(
            sql_text("SELECT evidence_id FROM kb.chunks WHERE card_id='synthetic_freshness'")
        ).all()

    def no_embedding(*args):
        raise AssertionError("An unchanged observation must not generate embeddings")

    monkeypatch.setattr(models, "embed", no_embedding)
    refreshed = record.model_copy(deep=True)
    refreshed.card.fetched_at = refreshed.provenance.fetched_at = later
    report = ingest(IngestRequest(run_id="freshness_observed", cards=[refreshed]), database, models)
    assert report.updated == 1 and report.chunks_added == report.added == 0
    assert report.corpus_version != initial.corpus_version
    repeat = ingest(IngestRequest(run_id="freshness_repeat", cards=[refreshed]), database, models)
    assert repeat.updated == 0 and repeat.corpus_version == report.corpus_version
    record.card.text = "Stale source text must not replace the newer observed primary record"
    stale = ingest(IngestRequest(run_id="freshness_stale", cards=[record]), database, models)
    assert stale.updated == 0
    with database.connect() as db:
        assert (
            db.execute(
                sql_text("SELECT fetched_at FROM kb.cards WHERE id='synthetic_freshness'")
            ).scalar_one()
            == later
        )
        assert (
            db.execute(
                sql_text("SELECT evidence_id FROM kb.chunks WHERE card_id='synthetic_freshness'")
            ).all()
            == chunks_before
        )


@pytest.fixture
def client(populated, monkeypatch):
    db, models, _ = populated
    monkeypatch.setattr(kb, "TOKEN", "k" * 64)
    monkeypatch.setattr(kb, "database", lambda: db)
    monkeypatch.setattr(kb, "models", models)
    # An actual dedicated Redis DB is supplied by the test runner; keys include corpus/model versions.
    return TestClient(kb.app, headers={"X-Internal-Token": "k" * 64})


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid", "hybrid_rerank"])
def test_real_four_mode_retrieval_cache_filters_and_quotes(client, mode):
    query = "student homework deadlines" if mode == "lexical" else "student homework organizer"
    response = client.post(
        "/search",
        json={
            "query": query,
            "mode": mode,
            "top_k": 3,
            "filters": {"sources": ["github"]},
            "profile_version": 181,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["results"], body
    repeated = client.post(
        "/search",
        json={
            "query": query,
            "mode": mode,
            "top_k": 3,
            "filters": {"sources": ["github"]},
            "profile_version": 181,
        },
    ).json()
    assert repeated["cache_hit"]
    assert [x["evidence"]["evidence_id"] for x in repeated["results"]] == [
        x["evidence"]["evidence_id"] for x in body["results"]
    ]
    best = body["results"][0]
    assert best["evidence"]["card_id"] == "synthetic_planner"
    assert "homework" in best["evidence"]["quote"]
    assert best["evidence"]["evidence_id"].startswith("synthetic_planner#c")
    if mode == "hybrid_rerank":
        assert best["rerank_score"] is not None
    filtered = client.post(
        "/search", json={"query": query, "mode": mode, "filters": {"published_from": "2026-01-01"}}
    ).json()
    assert filtered["results"] == [] and filtered["insufficient_reason"]
    assert (
        client.post(
            "/search",
            json={
                "query": query,
                "mode": mode,
                "filters": {"sources": ["producthunt"], "niches": ["education"]},
            },
        ).json()["results"]
        == []
    )


def test_auth_readiness_and_niche_indexing(client):
    assert client.get("/stats", headers={"X-Internal-Token": "wrong"}).status_code == 401
    assert client.get("/ready").status_code == 200
    state = client.get("/stats").json()
    response = client.post(
        "/internal/niches",
        json={
            "expected_corpus_version": state["corpus_version"],
            "memberships": [{"card_id": "synthetic_planner", "niche_id": "niche_school"}],
        },
    )
    assert response.status_code == 200
    request = {
        "query": "homework deadlines",
        "filters": {"niches": ["niche_school"]},
        "mode": "hybrid",
    }
    assert (
        client.post("/search", json=request).json()["results"][0]["evidence"]["card_id"]
        == "synthetic_planner"
    )
    assert (
        client.post(
            "/internal/niches",
            json={"expected_corpus_version": state["corpus_version"], "memberships": []},
        ).status_code
        == 409
    )


def test_versioned_fixture_metric_gate_with_real_models_and_reviewed_harness(client):
    """Actual model/DB fixture metrics, explicitly separate from the pending human benchmark."""
    from eval.retrieval.harness import Corpus, Dataset, Retrieved, evaluate

    thresholds = json.loads(Path("config/retrieval-fixture-thresholds-v1.json").read_text())
    corpus = Corpus.model_validate(client.get("/internal/inventory").json())
    examples = [
        ("planner", "organize student homework and study deadlines"),
        ("backup", "restore postgres data after a database failure"),
        ("accessibility", "check keyboard navigation for people using a screen reader"),
    ]
    dataset = Dataset.model_validate(
        {
            "format_version": "retrieval-eval-v1",
            "dataset_version": thresholds["version"],
            "corpus_version": corpus.corpus_version,
            "provenance": "synthetic_test_only",
            "queries": [
                {
                    "query_id": key,
                    "query": query,
                    "category": "synthetic_regression",
                    "expected_card_ids": ["synthetic_" + key],
                    "expected_evidence_ids": [],
                    "judgments": [
                        {
                            "target": "card",
                            "id": "synthetic_" + key,
                            "relevance": 3,
                            "notes": "Exact described capability in explicitly synthetic fixture",
                        }
                    ],
                    "judgment_notes": "Automated fixture ground truth; not human relevance judgments",
                    "author": "AI-authored synthetic test fixture",
                    "reviewer": "Automated fixture assertions; no human benchmark review",
                    "verification_status": "verified",
                }
                for key, query in examples
            ],
        }
    )

    def adapter(query, mode, k):
        response = client.post(
            "/search",
            json={
                "query": query.query,
                "top_k": k,
                "mode": "hybrid_rerank" if mode == "reranked" else mode,
            },
        )
        assert response.status_code == 200
        body = response.json()
        return Retrieved.model_validate(
            {
                "corpus_version": body["corpus"]["corpus_version"],
                "hits": [
                    {
                        "card_id": item["evidence"]["card_id"],
                        "evidence_id": item["evidence"]["evidence_id"],
                    }
                    for item in body["results"]
                ],
            }
        )

    report = evaluate(dataset, corpus, adapter, list(thresholds["minimums"]), thresholds["k"])
    artifact = Path(".runtime/ci/retrieval-fixture-metrics.json")
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(json.dumps(report, indent=2), encoding="utf-8")
    assert report["query_count"] == thresholds["query_count"]
    for mode, minimums in thresholds["minimums"].items():
        for metric, floor in minimums.items():
            assert report["aggregate"][mode][metric] >= floor, (mode, metric, report)
