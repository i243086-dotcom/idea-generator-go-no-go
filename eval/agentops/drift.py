"""Read-only canonical inventory drift; never recreates or changes a corpus."""

import argparse
import hashlib
import json
import os
from pathlib import Path

import httpx

from services.agentops.analysis import DriftInput, drift, measured_now


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory", type=Path)
    p.add_argument(
        "--verdicts", type=Path, help="actual JSON array of canonical VerdictResult; optional"
    )
    p.add_argument("--expected-niches", nargs="*", default=[])
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--agentops-url")
    p.add_argument("--test-fixture", action="store_true")
    args = p.parse_args()
    raw = json.loads(args.inventory.read_text(encoding="utf-8"))
    if raw.get("synthetic_test_only") and not args.test_fixture:
        p.error(
            "synthetic inventory requires --test-fixture and cannot be reported as actual corpus"
        )
    data = DriftInput.model_validate(
        {
            "provenance": "controlled_test_fixture" if args.test_fixture else "actual_corpus",
            "corpus_version": raw["corpus_version"],
            "cards": raw["cards"],
            "as_of": measured_now(),
            "expected_niches": args.expected_niches,
            "verdicts": json.loads(args.verdicts.read_text(encoding="utf-8"))
            if args.verdicts
            else [],
        }
    )
    report = drift(data)
    report["inventory_sha256"] = hashlib.sha256(args.inventory.read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.agentops_url:
        with httpx.Client(
            headers={"X-Internal-Token": os.environ["INTERNAL_SERVICE_TOKEN"]},
            timeout=30,
            trust_env=False,
        ) as client:
            client.post(
                args.agentops_url.rstrip("/") + "/reports/drift", json=data.model_dump(mode="json")
            ).raise_for_status()
    print("Measured canonical drift saved; human retrieval acceptance remains separate")


if __name__ == "__main__":
    main()
