"""M6i offline snapshot ingestion or bounded scheduled/on-demand M4 collection.

--direct runs the actual local embedding pipeline with explicit KB DB/model configuration.
Default HTTP mode delegates canonical persistence to M6; external sources always go through M4/M5.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import uuid
from pathlib import Path

import httpx
from filelock import FileLock

from schemas import CollectedCard, IngestRequest, ScoutRequest, ScoutResult


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--snapshot-dir", type=Path)
    parser.add_argument("--direct", action="store_true")
    parser.add_argument("--source", choices=["hackernews", "github", "producthunt"])
    parser.add_argument("--query", default="")
    parser.add_argument("--max-batches", type=int, default=1, choices=range(1, 31))
    parser.add_argument("--limit", type=int, default=20, choices=range(1, 101))
    parser.add_argument(
        "--state-dir",
        type=Path,
        default=Path(os.environ.get("INGESTION_STORE", "/var/lib/ingestion")),
    )
    args = parser.parse_args()
    if args.check:
        from jobs.ingestion.pipeline import chunks
        from services.common.rag_models import Models

        assert chunks("Dependency packaging check")
        Models().ready()
        print(
            "PASS: non-network CLI imports, canonical schemas and pinned local model artifacts; database integration not asserted"
        )
        return
    args.state_dir.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("INTERNAL_SERVICE_TOKEN", "")
    if len(token) < 32 and not args.direct:
        raise SystemExit("INTERNAL_SERVICE_TOKEN must be configured")
    with FileLock(str(args.state_dir / "ingestion.lock"), timeout=5):
        with httpx.Client(
            timeout=180, trust_env=False, headers={"X-Internal-Token": token}
        ) as http:
            if args.direct:
                from jobs.ingestion.pipeline import ingest
                from services.common.rag_models import Models
                from services.kb.database import engine

                database = engine()
                models = Models()

            def submit(request: IngestRequest) -> None:
                if args.direct:
                    print(ingest(request, database, models).model_dump_json())
                else:
                    response = http.post(
                        os.environ.get("KB_URL", "http://kb:8000") + "/ingest",
                        json=request.model_dump(mode="json"),
                    )
                    response.raise_for_status()
                    print(response.text)

            if args.snapshot_dir:
                for path in sorted(args.snapshot_dir.glob("*.json")):
                    data = json.loads(path.read_text(encoding="utf-8"))
                    cards = [CollectedCard.model_validate(item) for item in data["cards"]]
                    for offset in range(0, len(cards), 100):
                        digest = hashlib.sha256(
                            (
                                path.name
                                + ":"
                                + str(offset)
                                + ":"
                                + json.dumps(data, sort_keys=True)
                            ).encode()
                        ).hexdigest()[:32]
                        submit(
                            IngestRequest(
                                run_id="snapshot_" + digest, cards=cards[offset : offset + 100]
                            )
                        )
                return
            if not args.source:
                parser.error("--source or --snapshot-dir is required")
            identity = hashlib.sha256((args.source + "|" + args.query).encode()).hexdigest()[:20]
            checkpoint = args.state_dir / (identity + ".json")
            cursor = (
                json.loads(checkpoint.read_text()).get("cursor") if checkpoint.exists() else None
            )
            for _ in range(args.max_batches):
                run_id = "scout_" + uuid.uuid4().hex
                request = ScoutRequest(
                    source=args.source,
                    query=args.query,
                    limit=args.limit,
                    cursor=cursor,
                    run_id=run_id,
                    step_id=1000,
                )
                response = http.post(
                    os.environ.get("SCOUTS_URL", "http://scouts:8000") + "/scout",
                    json=request.model_dump(mode="json"),
                )
                response.raise_for_status()
                result = ScoutResult.model_validate_json(response.content)
                # Local-only permissible acquisition snapshot; never copied into an image/public repo.
                raw = args.state_dir / "raw"
                raw.mkdir(exist_ok=True)
                (raw / (run_id + ".json")).write_text(result.model_dump_json(), encoding="utf-8")
                if result.cards:
                    submit(IngestRequest(run_id="ingest_" + run_id, cards=result.cards))
                cursor = result.next_cursor
                temporary = checkpoint.with_suffix(".partial")
                temporary.write_text(json.dumps({"cursor": cursor}))
                temporary.replace(checkpoint)
                if not cursor:
                    break


if __name__ == "__main__":
    main()
