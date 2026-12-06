"""Local native-HTTP verification on private loopback using controlled data only."""

import argparse
import asyncio
import json
import os
import secrets
from pathlib import Path
from typing import Any

import httpx

from eval.agentops.__main__ import evaluate, replay
from schemas.models import VerdictRequest
from services.verdict.app import decide_canonical

TOKEN_FILE = Path(".runtime/p4/internal-token")
OUTPUT = Path("docs/evidence/phase4/member2")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["serve", "measure"])
    args = p.parse_args()
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not TOKEN_FILE.exists():
        descriptor = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write(secrets.token_urlsafe(32))
    token = TOKEN_FILE.read_text()
    if args.operation == "serve":
        import uvicorn

        os.environ["INTERNAL_SERVICE_TOKEN"] = token
        os.environ["TRACE_STORE"] = ".runtime/p4/native-agentops/traces.jsonl"
        uvicorn.run("services.agentops.app:app", host="127.0.0.1", port=18013, access_log=False)
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    report = asyncio.run(evaluate())
    with httpx.Client(
        base_url="http://127.0.0.1:18013",
        headers={"X-Internal-Token": token},
        timeout=15,
        trust_env=False,
    ) as client:
        client.get("/ready").raise_for_status()
        client.post("/reports/evaluation", json=report.model_dump(mode="json")).raise_for_status()
        for trace in report.traces:
            client.post("/trace", json=trace.model_dump(mode="json")).raise_for_status()
        actual_trace = client.get(f"/runs/{report.traces[0].run_id}/trace")
        actual_trace.raise_for_status()
        path = OUTPUT / "controlled-native-traces.jsonl"
        path.write_text(
            "\n".join(json.dumps(row) for row in actual_trace.json()["records"]), encoding="utf-8"
        )
        (OUTPUT / "controlled-replay.json").write_text(
            json.dumps(replay(path), indent=2), encoding="utf-8"
        )
        fixture = VerdictRequest.model_validate_json(
            Path("tests/schemas/fixtures/complete.json").read_text()
        )
        decision = decide_canonical(fixture)
        snapshot: dict[str, Any] = {
            "provenance": "controlled_test_fixture",
            "corpus_version": "p4-control-only",
            "as_of": "2026-12-06T12:00:00Z",
            "expected_niches": ["education", "accessibility"],
            "verdicts": [decision.model_dump(mode="json")],
            "cards": [],
        }
        for number, published in enumerate(("2026-12-01", "2024-01-01", None)):
            snapshot["cards"].append(
                {
                    "id": f"p4-fixture-{number}",
                    "name": "CONTROLLED fixture",
                    "summary": "Synthetic drift verification only",
                    "problem": "Fixture",
                    "customer": "Fixture",
                    "niche_tags": ["education"],
                    "stage": "test",
                    "funding_usd": None,
                    "source": "controlled-test",
                    "url": f"https://example.invalid/p4/{number}",
                    "published_at": published,
                    "fetched_at": "2026-12-06T11:00:00Z",
                    "text": "CONTROLLED TEST FIXTURE; not actual kb-v50 material",
                }
            )
        drift = client.post("/reports/drift", json=snapshot)
        drift.raise_for_status()
        (OUTPUT / "controlled-drift.json").write_text(
            json.dumps(drift.json(), indent=2), encoding="utf-8"
        )
        data = client.get("/dashboard/data")
        data.raise_for_status()
        (OUTPUT / "controlled-dashboard.json").write_text(
            json.dumps(data.json(), indent=2), encoding="utf-8"
        )
        (OUTPUT / "controlled-faults.json").write_text(
            report.model_dump_json(indent=2), encoding="utf-8"
        )
        assert all(report.scenarios.values())
        print(
            "PASS: four measured controlled faults; actual HTTP trace/report persistence, drift and replay"
        )


if __name__ == "__main__":
    main()
