"""python -m eval.retrieval: adapter execution with a fail-closed quality gate."""

import argparse
import importlib
import json
import sys
from pathlib import Path
from typing import cast

from eval.retrieval.harness import (
    Adapter,
    Baseline,
    Corpus,
    Dataset,
    Mode,
    evaluate,
    regressions,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument(
        "--adapter", required=True, help="approved Python module:function; no default service URL"
    )
    parser.add_argument(
        "--modes", nargs="+", choices=["lexical", "semantic", "hybrid", "reranked"], required=True
    )
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument(
        "--retriever-version", required=True, help="tested implementation/model/index revision"
    )
    parser.add_argument(
        "--release", action="store_true", help="require >=20 verified human records"
    )
    args = parser.parse_args()
    try:
        dataset = Dataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
        corpus = Corpus.model_validate_json(args.corpus.read_text(encoding="utf-8"))
        module, name = args.adapter.split(":", 1)
        adapter = cast(Adapter, getattr(importlib.import_module(module), name))
        report = evaluate(
            dataset, corpus, adapter, cast(list[Mode], args.modes), args.k, release=args.release
        )
        report["retriever_version"] = args.retriever_version
        report["adapter"] = args.adapter
        failures = (
            regressions(
                report, Baseline.model_validate_json(args.baseline.read_text(encoding="utf-8"))
            )
            if args.baseline
            else []
        )
        report["quality_gate"] = {
            "status": "fail" if failures else "pass" if args.baseline else "not_configured",
            "failures": failures,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
        )
        return 1 if failures else 0
    except Exception:
        # Adapter errors may contain authenticated URLs; do not echo credentials in CI logs.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text('{"quality_gate":{"status":"invalid"}}\n', encoding="utf-8")
        print(
            "Evaluation failed: check local dataset, corpus, adapter and baseline configuration; no passing report produced",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
