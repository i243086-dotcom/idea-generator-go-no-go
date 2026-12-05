"""M6i repeatable normalization/dedup/chunk/embed pipeline over the isolated KB schema."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import text
from sqlalchemy.engine import Engine

from schemas import CollectedCard, IngestionRun, IngestRequest
from services.common.http import ServiceError
from services.common.rag_models import Models


def canonical_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
    ):
        raise ValueError("unsafe_source_url")
    query = [
        (key, val)
        for key, val in parse_qsl(parsed.query)
        if not key.lower().startswith(("utm_", "ref", "source"))
    ]
    host = parsed.hostname.lower().removeprefix("www.")
    return urlunsplit(("https", host, parsed.path.rstrip("/") or "/", urlencode(sorted(query)), ""))


def normalized_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def chunks(value: str) -> list[str]:
    # 900 characters stays well within MiniLM's256-wordpiece budget for typical source prose.
    # Exact substrings, with120-character overlap; IDs hash content, not mutable offsets.
    result = []
    start = 0
    while start < len(value):
        end = min(len(value), start + 900)
        if end < len(value):
            boundary = value.rfind(" ", start + 450, end)
            if boundary > start:
                end = boundary
        chunk = value[start:end].strip()
        if chunk and chunk not in result:
            result.append(chunk)
        if end == len(value):
            break
        start = max(start + 1, end - 120)
    return result


def ingest(request: IngestRequest, engine: Engine, models: Models) -> IngestionRun:
    digest = hashlib.sha256(request.model_dump_json(exclude={"run_id"}).encode()).hexdigest()
    counts = {"added": 0, "updated": 0, "duplicates": 0, "rejected": 0, "chunks_added": 0}
    reasons: dict[str, int] = {}
    with engine.begin() as db:
        # All ingestion writers coordinate, protecting uniqueness and corpus version updates.
        db.execute(text("SELECT pg_advisory_xact_lock(2403086)"))
        previous = db.execute(
            text("SELECT payload_hash,data FROM kb.ingestion_runs WHERE run_id=:run"),
            {"run": request.run_id},
        ).first()
        if previous:
            if previous[0] != digest:
                raise ServiceError(
                    409, "ingestion_key_conflict", "Ingestion run ID already has different content"
                )
            return IngestionRun.model_validate(previous[1])
        existing = db.execute(text("SELECT id,data->>'text' AS body FROM kb.cards")).all()
        fingerprints = [(row[0], tokens(row[1])) for row in existing]
        for original in request.cards:
            item = CollectedCard.model_validate(original.model_dump())
            card = item.card
            provenance = item.provenance
            try:
                body = normalized_text(card.text)
                if len(body) < 12 or "Source field quarantined:" in body:
                    raise ValueError("insufficient_clean_text")
                if card.published_at and card.published_at > datetime.now(timezone.utc).date():
                    raise ValueError("future_publication_date")
                url = canonical_url(provenance.product_url or card.url)
                provenance.source_group_id = (
                    "origin_" + hashlib.sha256(url.encode()).hexdigest()[:24]
                )
                content_hash = hashlib.sha256(" ".join(sorted(tokens(body))).encode()).hexdigest()
                identity = db.execute(
                    text(
                        "SELECT card_id FROM kb.card_sources WHERE source=:source AND source_id=:source_id"
                    ),
                    {"source": provenance.source, "source_id": provenance.source_id},
                ).scalar_one_or_none()
                collisions = (
                    db.execute(
                        text(
                            "SELECT id FROM kb.cards WHERE canonical_url=:url OR content_hash=:hash"
                        ),
                        {"url": url, "hash": content_hash},
                    )
                    .scalars()
                    .all()
                )
                if len(collisions) > 1:
                    raise ValueError("conflicting_duplicate_identifiers")
                collision = collisions[0] if collisions else None
                if not collision and not identity:
                    current = tokens(body)
                    collision = next(
                        (
                            id_
                            for id_, other in fingerprints
                            if len(current) >= 12
                            and len(current & other) / max(1, len(current | other)) >= 0.92
                        ),
                        None,
                    )
                target = identity or collision or card.id
                primary = (
                    db.execute(
                        text(
                            "SELECT source,source_id,content_hash,fetched_at FROM kb.cards WHERE id=:id"
                        ),
                        {"id": identity},
                    ).one()
                    if identity
                    else None
                )
                alias = bool(
                    primary
                    and (primary[0], primary[1]) != (provenance.source, provenance.source_id)
                )
                if (
                    alias
                    or collision
                    and collision != identity
                    or (identity and primary and primary[2] == content_hash)
                    or (primary and primary[3] > card.fetched_at)
                ):
                    counts["duplicates"] += 1
                    if primary and not alias and primary[2] == content_hash:
                        # An unchanged primary observed again is fresh evidence. Preserve chunks,
                        # derived niche tags and content, and never move freshness backwards.
                        refreshed = db.execute(
                            text("""UPDATE kb.cards SET fetched_at=:fetched,
                              data=jsonb_set(data,'{fetched_at}',to_jsonb(CAST(:fetched AS timestamptz))),
                              provenance=CAST(:provenance AS jsonb)
                              WHERE id=:id AND fetched_at<:fetched"""),
                            {
                                "id": target,
                                "fetched": card.fetched_at,
                                "provenance": provenance.model_dump_json(),
                            },
                        ).rowcount
                        if refreshed:
                            counts["duplicates"] -= 1
                            counts["updated"] += 1  # Metadata only; no new card/chunk/embedding.
                    db.execute(
                        text(
                            """INSERT INTO kb.card_sources VALUES(:source,:source_id,:id,CAST(:data AS jsonb))
                            ON CONFLICT(source,source_id) DO UPDATE SET provenance=excluded.provenance
                            WHERE (excluded.provenance->>'fetched_at')::timestamptz >=
                              (card_sources.provenance->>'fetched_at')::timestamptz"""
                        ),
                        {
                            "source": provenance.source,
                            "source_id": provenance.source_id,
                            "id": target,
                            "data": provenance.model_dump_json(),
                        },
                    )
                    continue
                # Preserve canonical existing identity on incremental content update.
                card.id = target
                card.text = body
                if identity:
                    db.execute(text("DELETE FROM kb.chunks WHERE card_id=:id"), {"id": target})
                db.execute(
                    text("""INSERT INTO kb.cards VALUES(:id,:source,:source_id,:url,:hash,CAST(:data AS jsonb),
                  CAST(:provenance AS jsonb),:published,:fetched,:tags)
                  ON CONFLICT(id) DO UPDATE SET content_hash=excluded.content_hash,data=excluded.data,
                  provenance=excluded.provenance,published_at=excluded.published_at,fetched_at=excluded.fetched_at,
                  niche_tags=excluded.niche_tags,canonical_url=excluded.canonical_url"""),
                    {
                        "id": target,
                        "source": card.source,
                        "source_id": provenance.source_id,
                        "url": url,
                        "hash": content_hash,
                        "data": card.model_dump_json(),
                        "provenance": provenance.model_dump_json(),
                        "published": card.published_at,
                        "fetched": card.fetched_at,
                        "tags": card.niche_tags,
                    },
                )
                db.execute(
                    text(
                        "INSERT INTO kb.card_sources VALUES(:source,:source_id,:id,CAST(:data AS jsonb)) ON CONFLICT(source,source_id) DO UPDATE SET provenance=excluded.provenance"
                    ),
                    {
                        "source": provenance.source,
                        "source_id": provenance.source_id,
                        "id": target,
                        "data": provenance.model_dump_json(),
                    },
                )
                paragraphs = chunks(body)
                vectors = models.embed(paragraphs)
                for quote, vector in zip(paragraphs, vectors, strict=True):
                    evidence = target + "#c" + hashlib.sha256(quote.encode()).hexdigest()[:20]
                    db.execute(
                        text(
                            "INSERT INTO kb.chunks VALUES(:evidence,:id,:quote,CAST(:vector AS vector),:version)"
                        ),
                        {
                            "evidence": evidence,
                            "id": target,
                            "quote": quote,
                            "vector": json.dumps(vector),
                            "version": models.version("embedding"),
                        },
                    )
                counts["chunks_added"] += len(paragraphs)
                counts["updated" if identity else "added"] += 1
                fingerprints.append((target, tokens(body)))
            except ValueError as exc:
                counts["rejected"] += 1
                reason = str(exc)[:100]
                reasons[reason] = reasons.get(reason, 0) + 1
        if counts["added"] or counts["updated"]:
            db.execute(text("UPDATE kb.state SET version=version+1 WHERE id=1"))
        version = db.execute(text("SELECT version FROM kb.state WHERE id=1")).scalar_one()
        report = IngestionRun(
            run_id=request.run_id,
            received=len(request.cards),
            rejection_reasons=reasons,
            corpus_version="kb-v" + str(version),
            completed_at=datetime.now(timezone.utc),
            **counts,
        )
        db.execute(
            text("INSERT INTO kb.ingestion_runs VALUES(:run,:hash,CAST(:data AS jsonb))"),
            {"run": request.run_id, "hash": digest, "data": report.model_dump_json()},
        )
    return report
