"""M6 actual PostgreSQL lexical/vector fusion, local cross-encoder and versioned retrieval cache."""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

import redis
from fastapi import Depends, FastAPI, Query, Request
from sqlalchemy import text
from sqlalchemy.engine import Engine

from jobs.ingestion.pipeline import ingest
from schemas import (
    CorpusInventory,
    CorpusStats,
    EvidenceItem,
    IngestionRun,
    IngestRequest,
    NicheIndexRequest,
    RankedEvidence,
    SearchRequest,
    SearchResponse,
)
from services.common.http import ServiceError, install_errors
from services.common.rag_models import Models
from services.kb.database import engine

TOKEN = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
app = FastAPI(title="M6 knowledge base", docs_url=None, redoc_url=None)
install_errors(app)
models = Models()


def authorize(request: Request) -> None:
    import hmac

    if len(TOKEN) < 32 or not hmac.compare_digest(
        TOKEN.encode(), request.headers.get("X-Internal-Token", "").encode()
    ):
        raise ServiceError(401, "internal_auth_required", "Internal authentication required")


@lru_cache
def database() -> Engine:
    return engine()


@lru_cache
def cache() -> redis.Redis[Any]:
    return redis.Redis.from_url(
        os.environ.get("REDIS_URL", "redis://redis:6379/0"),
        socket_timeout=3,
        socket_connect_timeout=3,
    )


@app.get("/stats", response_model=CorpusStats, dependencies=[Depends(authorize)])
def stats() -> CorpusStats:
    with database().connect() as db:
        version = db.execute(text("SELECT version FROM kb.state WHERE id=1")).scalar_one()
        counts = db.execute(
            text("""SELECT count(*),count(*) FILTER(WHERE published_at IS NULL),
          count(*) FILTER(WHERE fetched_at<now()-interval '30 days'),max(fetched_at) FROM kb.cards""")
        ).one()
        sources = {
            row[0]: row[1]
            for row in db.execute(text("SELECT source,count(*) FROM kb.cards GROUP BY source"))
        }
        niches = {
            row[0]: row[1]
            for row in db.execute(
                text("SELECT unnest(niche_tags) AS niche,count(*) FROM kb.cards GROUP BY niche")
            )
        }
        chunks = db.execute(text("SELECT count(*) FROM kb.chunks")).scalar_one()
    return CorpusStats(
        corpus_version="kb-v" + str(version),
        unique_cards=counts[0],
        missing_publication_dates=counts[1],
        stale_cards=counts[2],
        latest_fetched_at=counts[3],
        source_counts=sources,
        niche_counts=niches,
        chunks=chunks,
    )


def candidates(request: SearchRequest) -> list[dict[str, Any]]:
    filters = request.filters
    clauses = ["TRUE"]
    params: dict[str, Any] = {}
    if filters.sources:
        clauses.append("c.source = ANY(:sources)")
        params["sources"] = filters.sources
    if filters.niches:
        clauses.append("c.niche_tags && CAST(:niches AS TEXT[])")
        params["niches"] = filters.niches
    if filters.published_from:
        clauses.append("c.published_at>=:from_date")
        params["from_date"] = filters.published_from
    if filters.published_to:
        clauses.append("c.published_at<=:to_date")
        params["to_date"] = filters.published_to
    where = " AND ".join(clauses)
    selected = "ch.evidence_id,ch.card_id,ch.quote,c.source,c.data,c.provenance,c.published_at,c.niche_tags"
    lexical = []
    semantic = []
    params["query"] = " OR ".join(re.findall(r"\w+", request.query)[:40])
    with database().connect() as db:
        if request.mode != "semantic":
            lexical = [
                dict(row)
                for row in db.execute(
                    text(f"""SELECT {selected},
               ts_rank_cd(ch.document,websearch_to_tsquery('english',:query)) AS lexical_score
               FROM kb.chunks ch JOIN kb.cards c ON c.id=ch.card_id
               WHERE {where} AND ch.document @@ websearch_to_tsquery('english',:query)
               ORDER BY lexical_score DESC,ch.evidence_id LIMIT 60"""),
                    params,
                ).mappings()
            ]
        if request.mode != "lexical":
            vector = models.embed([request.query])[0]
            params["vector"] = json.dumps(vector)
            semantic = [
                dict(row)
                for row in db.execute(
                    text(f"""SELECT {selected},
               1-(ch.embedding <=> CAST(:vector AS vector)) AS semantic_score
               FROM kb.chunks ch JOIN kb.cards c ON c.id=ch.card_id WHERE {where}
               ORDER BY ch.embedding <=> CAST(:vector AS vector),ch.evidence_id LIMIT 60"""),
                    params,
                ).mappings()
            ]
    combined: dict[str, dict[str, Any]] = {}
    for rows in [lexical, semantic]:
        for rank, row in enumerate(rows, 1):
            entry = combined.setdefault(row["evidence_id"], row | {"fusion_score": 0.0})
            entry.update(
                {key: row[key] for key in ["lexical_score", "semantic_score"] if key in row}
            )
            entry["fusion_score"] += 1 / (60 + rank)
    if request.mode == "lexical":
        ordered = lexical
    elif request.mode == "semantic":
        ordered = semantic
    else:
        ordered = sorted(
            combined.values(), key=lambda row: (-row["fusion_score"], row["evidence_id"])
        )
    # A measured similarity floor prevents arbitrary semantic nearest neighbors being called evidence.
    # It is a retrieval relevance heuristic, not evidence-gate or scorer confidence.
    ordered = [
        row
        for row in ordered
        if row.get("lexical_score", 0) > 0 or row.get("semantic_score", 0) >= 0.28
    ]
    if request.mode == "hybrid_rerank" and ordered:
        ordered = ordered[:40]
        scores = models.rerank(request.query, [row["quote"] for row in ordered])
        for row, score in zip(ordered, scores, strict=True):
            row["rerank_score"] = score
        ordered = sorted(ordered, key=lambda row: (-row["rerank_score"], row["evidence_id"]))
        ordered = [row for row in ordered if row["rerank_score"] >= -6]
    return ordered


@app.post("/search", response_model=SearchResponse, dependencies=[Depends(authorize)])
def search(request: SearchRequest) -> SearchResponse:
    start = time.perf_counter()
    corpus = stats()
    key_data = request.model_dump(mode="json", exclude={"run_id"}) | {
        "corpus": corpus.corpus_version,
        "embedding": models.version("embedding"),
        "reranker": models.version("reranker"),
        "retrieval": "hybrid-rrf-v2",
    }
    key = (
        "retrieval:p2:" + hashlib.sha256(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    )
    cached = None
    try:
        cached = cache().get(key)
    except redis.RedisError:
        pass  # Cache is never authoritative; actual retrieval still runs.
    if cached:
        response = SearchResponse.model_validate_json(cached)
        response.cache_hit = True
        response.latency_ms = (time.perf_counter() - start) * 1000
        return response
    rows = candidates(request)
    results: list[RankedEvidence] = []
    seen = set()
    for row in rows:
        if row["card_id"] in seen:
            continue  # One best chunk per card: do not inflate independent evidence.
        seen.add(row["card_id"])
        evidence = EvidenceItem(
            evidence_id=row["evidence_id"],
            card_id=row["card_id"],
            quote=row["quote"],
            source=row["source"],
            url=row["data"]["url"],
            retrieved_at=datetime.now(timezone.utc),
            source_group_id=row["provenance"]["source_group_id"],
            platform=row["source"],
        )
        results.append(
            RankedEvidence(
                rank=len(results) + 1,
                evidence=evidence,
                published_at=row["published_at"],
                niche_tags=row["niche_tags"],
                **{
                    name: row.get(name)
                    for name in ["lexical_score", "semantic_score", "fusion_score", "rerank_score"]
                },
            )
        )
        if len(results) == request.top_k:
            break
    response = SearchResponse(
        query=request.query,
        mode=request.mode,
        results=results,
        corpus=corpus,
        cache_hit=False,
        latency_ms=(time.perf_counter() - start) * 1000,
        embedding_version=models.version("embedding"),
        reranker_version=models.version("reranker"),
        insufficient_reason=None
        if results
        else "No relevant evidence in the current filtered corpus",
    )
    try:
        cache().setex(key, 300, response.model_dump_json())
    except redis.RedisError:
        pass
    return response


@app.post("/ingest", response_model=IngestionRun, dependencies=[Depends(authorize)])
def ingest_cards(request: IngestRequest) -> IngestionRun:
    return ingest(request, database(), models)


@app.get("/internal/cards", dependencies=[Depends(authorize)])
def snapshot(offset: int = Query(0, ge=0), limit: int = Query(500, ge=1, le=500)) -> dict[str, Any]:
    with database().connect() as db:
        rows = (
            db.execute(
                text("""SELECT c.id,c.data,c.provenance,(SELECT embedding::text FROM kb.chunks
            WHERE card_id=c.id ORDER BY evidence_id LIMIT 1) AS embedding,
            (SELECT evidence_id FROM kb.chunks WHERE card_id=c.id ORDER BY evidence_id LIMIT 1) AS evidence_id
            ,(SELECT quote FROM kb.chunks WHERE card_id=c.id ORDER BY evidence_id LIMIT 1) AS quote
            FROM kb.cards c ORDER BY c.id OFFSET :offset LIMIT :limit"""),
                {"offset": offset, "limit": limit},
            )
            .mappings()
            .all()
        )
    return {
        "records": [dict(row) for row in rows],
        "next_offset": offset + len(rows) if len(rows) == limit else None,
        "corpus_version": stats().corpus_version,
    }


@app.post("/internal/niches", dependencies=[Depends(authorize)])
def index_niches(request: NicheIndexRequest) -> dict[str, str]:
    changed = False
    with database().begin() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(2403086)"))
        version = db.execute(text("SELECT version FROM kb.state WHERE id=1")).scalar_one()
        if request.expected_corpus_version != "kb-v" + str(version):
            raise ServiceError(
                409, "corpus_changed", "Corpus changed before indexing niches; retry", True
            )
        for item in request.memberships:
            row = db.execute(
                text("SELECT data,niche_tags FROM kb.cards WHERE id=:id"), {"id": item.card_id}
            ).first()
            if row is None:
                raise ServiceError(422, "unknown_card", "Niche membership cites an unknown card")
            tags = list(dict.fromkeys(row[0]["niche_tags"] + [item.niche_id]))
            if row[1] != tags:
                db.execute(
                    text("UPDATE kb.cards SET niche_tags=:tags WHERE id=:id"),
                    {"tags": tags, "id": item.card_id},
                )
                changed = True
        if changed:
            version = db.execute(
                text("UPDATE kb.state SET version=version+1 WHERE id=1 RETURNING version")
            ).scalar_one()
    return {"corpus_version": "kb-v" + str(version)}


@app.get("/internal/inventory", response_model=CorpusInventory, dependencies=[Depends(authorize)])
def inventory() -> CorpusInventory:
    with database().connect() as db:
        cards = [row[0] for row in db.execute(text("SELECT id FROM kb.cards ORDER BY id"))]
        links = {
            row[0]: row[1]
            for row in db.execute(
                text("SELECT evidence_id,card_id FROM kb.chunks ORDER BY evidence_id")
            )
        }
    return CorpusInventory(
        corpus_version=stats().corpus_version, card_ids=cards, evidence_to_card=links
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/ready")
def ready() -> dict[str, str]:
    try:
        if len(TOKEN) < 32:
            raise ValueError("Unconfigured auth")
        stats()
        models.ready()
    except Exception:
        raise ServiceError(
            503,
            "kb_not_ready",
            "KB database, authentication or pinned local models unavailable",
            True,
        ) from None
    return {"status": "ready"}
