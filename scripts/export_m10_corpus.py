"""Export the frozen local KB into an offline M10 input inventory.

This creates no student proposals, source-rights attestations, or labels. Add
reviewed proposals and an actual profile separately before dataset preparation.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import psycopg
from dotenv import dotenv_values

from jobs.finetune.pipeline import Corpus


def export(output: Path, *, env_file: Path = Path(".env")) -> dict[str, object]:
    password = dotenv_values(env_file).get("KB_DB_PASSWORD")
    if not password:
        raise ValueError("KB_DB_PASSWORD is missing from the local environment")
    with psycopg.connect(
        host="127.0.0.1", port=55432, dbname="idea_generator", user="kb_app",
        password=password, connect_timeout=5, options="-c default_transaction_read_only=on",
    ) as db:
        starting = db.execute("SELECT version FROM kb.state WHERE id=1").fetchone()
        if starting is None:
            raise RuntimeError("KB version record is missing")
        version = starting[0]
        rows = db.execute("SELECT data, provenance FROM kb.cards ORDER BY id").fetchall()
        chunks = db.execute(
            "SELECT evidence_id, card_id, quote FROM kb.chunks ORDER BY evidence_id"
        ).fetchall()
        ending = db.execute("SELECT version FROM kb.state WHERE id=1").fetchone()
        if ending is None:
            raise RuntimeError("KB version record disappeared")
        ending_version = ending[0]
    if version != ending_version:
        raise RuntimeError("KB version changed during export; retry against a frozen snapshot")
    cards = [row[0] for row in rows]
    provenance = {row[0]["id"]: row[1] for row in rows}
    by_id = {card["id"]: card for card in cards}
    evidence = []
    for evidence_id, card_id, quote in chunks:
        card = by_id[card_id]
        origin = provenance[card_id]
        evidence.append({
            "evidence_id": evidence_id,
            "card_id": card_id,
            "quote": quote,
            "source": card["source"],
            "url": card["url"],
            "retrieved_at": card["fetched_at"],
            "source_group_id": origin["source_group_id"],
            "platform": card["source"],
        })
    payload = {
        "format_version": "m10-corpus-v1",
        "corpus_version": f"kb-v{version}",
        "source_permissions_confirmed": False,
        "synthetic_test_only": False,
        "cards": cards,
        "evidence": evidence,
        "ideas": [],
        "verdict_tuning_idea_ids": [],
    }
    Corpus.model_validate(payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    provenance_path = output.with_suffix(".provenance.json")
    provenance_path.write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "corpus_version": payload["corpus_version"],
        "cards": len(cards),
        "evidence_chunks": len(evidence),
        "sources": dict(Counter(card["source"] for card in cards)),
        "license_ids": dict(Counter(str(p.get("license_id")) for p in provenance.values())),
        "proposal_count": 0,
        "source_permissions_confirmed": False,
        "output": str(output),
        "provenance_output": str(provenance_path),
    }
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.output), indent=2))
