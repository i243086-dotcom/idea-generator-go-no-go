"""Identical held-out comparison; keep failed/invalid predictions in every denominator."""

from __future__ import annotations

import argparse
import importlib
import json
import time
from pathlib import Path
from typing import Any

from jobs.finetune.dataset import PortableDataset, load
from jobs.finetune.hosted import Gemini, permission
from jobs.finetune.io import prompt_hash, write_json
from jobs.finetune.pipeline import request_for
from services.scorer.contracts import RESULT, parse_result
from services.scorer.core import BASE_MODEL, BASE_REVISION, Generation, prompt, sha256


class HFBackend:
    def __init__(self, adapter: Path | None = None):
        torch = importlib.import_module("torch")
        hf = importlib.import_module("transformers")
        self.torch = torch
        self.tokenizer = hf.AutoTokenizer.from_pretrained(BASE_MODEL, revision=BASE_REVISION)
        self.model = hf.AutoModelForCausalLM.from_pretrained(
            BASE_MODEL,
            revision=BASE_REVISION,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto",
            attn_implementation="eager",
        )
        self.identity = BASE_MODEL + "@" + BASE_REVISION
        if adapter:
            metadata = json.loads((adapter / "metadata.json").read_text())
            if metadata["base_revision"] != BASE_REVISION:
                raise ValueError("adapter base mismatch")
            self.model = importlib.import_module("peft").PeftModel.from_pretrained(
                self.model, adapter
            )
            self.identity += ":adapter@" + sha256(adapter / "adapter_model.safetensors")[:16]
        self.model.eval()

    def generate(self, messages: list[dict[str, str]]) -> Generation:
        inputs = self.tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True, return_tensors="pt"
        )
        if inputs.shape[1] + 512 > self.model.config.max_position_embeddings:
            raise ValueError("context exceeds model limit")
        inputs = inputs.to(self.model.device)
        with self.torch.no_grad():
            output = self.model.generate(
                inputs,
                max_new_tokens=512,
                do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        tokens = output[0, inputs.shape[1] :]
        return Generation(
            self.tokenizer.decode(tokens, skip_special_tokens=True),
            self.identity,
            int(inputs.shape[1]),
            int(tokens.shape[0]),
            None,
        )


def metrics(data: PortableDataset, rows: list[dict[str, Any]]) -> dict[str, Any]:
    examples = {e.example_id: e for e in data.examples if e.split == "test"}
    if len(rows) != len(examples) or {r["example_id"] for r in rows} != set(examples):
        raise ValueError("every held-out example must appear exactly once, including failures")
    errors: list[float] = []
    within = valid_json = valid_ids = valid_outputs = numeric_targets = 0
    abstention_agreement = 0
    for row in rows:
        e = examples[row["example_id"]]
        if e.label.status == "scored":
            numeric_targets += 1
        try:
            json.loads(row["raw"])
            valid_json += 1
            parsed = RESULT.validate_json(row["raw"])
            if set(parsed.evidence_ids) <= {i.evidence_id for i in e.evidence}:
                valid_ids += 1
            prediction = parse_result(row["raw"], request_for(e))
            valid_outputs += 1
            if prediction.status == "scored" and e.label.status == "scored":
                error = abs(prediction.score - e.label.score)
                errors.append(error)
                within += error <= 1
            elif prediction.status == e.label.status == "abstained":
                abstention_agreement += 1
        except (ValueError, TypeError):
            continue
    n = len(rows)
    if not n:
        raise ValueError("empty evaluation")
    return {
        "sample_size": n,
        "numeric_targets": numeric_targets,
        "numeric_predictions": len(errors),
        "numeric_failures": numeric_targets - len(errors),
        "mae_valid_numeric_only": sum(errors) / len(errors) if errors else None,
        "within_one_all_numeric_targets": within / numeric_targets if numeric_targets else None,
        "valid_json_rate": valid_json / n,
        "valid_evidence_ids_rate": valid_ids / n,
        "valid_canonical_output_rate": valid_outputs / n,
        "correct_abstentions": abstention_agreement,
        "mean_latency_ms": sum(r["latency_ms"] for r in rows) / n,
        "tokens_in": sum(r["tokens_in"] for r in rows)
        if all(r["tokens_in"] is not None for r in rows)
        else None,
        "tokens_out": sum(r["tokens_out"] for r in rows)
        if all(r["tokens_out"] is not None for r in rows)
        else None,
        "cost_usd": sum(r["cost_usd"] for r in rows)
        if all(r["cost_usd"] is not None for r in rows)
        else None,
        "mean_cost_usd_per_score": sum(r["cost_usd"] for r in rows) / n
        if all(r["cost_usd"] is not None for r in rows)
        else None,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--mode", choices=["base", "finetuned", "hosted", "report"], required=True)
    p.add_argument("--adapter", type=Path)
    p.add_argument("--permission", type=Path)
    p.add_argument("--model")
    p.add_argument("--predictions", type=Path, nargs="+")
    args = p.parse_args()
    data = load(args.dataset)
    heldout = [e for e in data.examples if e.split == "test"]
    if len(heldout) < 60 or any(
        not e.human_reviewer or e.label_origin in ("synthetic_test_only", "unlabeled")
        for e in heldout
    ):
        raise ValueError("requires >=60 genuinely human-reviewed held-out examples")
    if args.mode == "report":
        reports = []
        predictions = {}
        for path in args.predictions or []:
            report = json.loads(path.read_text())
            if report["dataset_sha256"] != sha256(args.dataset) or report[
                "prompt_sha256"
            ] != prompt_hash(data):
                raise ValueError("comparison requires identical dataset hash")
            reports.append(
                {"mode": report["mode"], "metrics": metrics(data, report["predictions"])}
            )
            predictions[report["mode"]] = {r["example_id"]: r for r in report["predictions"]}
        args.output.write_text(json.dumps(reports, indent=2), encoding="utf-8")
        lines = [
            "# Measured model comparison",
            "",
            "Unknown usage/cost remains null. MAE is conditional on valid numeric output; failures remain in the other denominators.",
            "",
            "| Model | N | MAE valid numeric | Within 1 all numeric targets | JSON rate | Evidence-ID rate | Mean ms | Cost USD |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for report in reports:
            m = report["metrics"]
            lines.append(
                "| "
                + " | ".join(
                    str(v)
                    for v in [
                        report["mode"],
                        m["sample_size"],
                        m["mae_valid_numeric_only"],
                        m["within_one_all_numeric_targets"],
                        m["valid_json_rate"],
                        m["valid_evidence_ids_rate"],
                        m["mean_latency_ms"],
                        m["cost_usd"],
                    ]
                )
                + " |"
            )
        lines.extend(["", "## Observed non-improvement cases", ""])
        cases = 0
        if "base" in predictions and "finetuned" in predictions:
            for e in heldout:
                if e.label.status != "scored":
                    continue
                try:
                    base = parse_result(predictions["base"][e.example_id]["raw"], request_for(e))
                    tuned = parse_result(
                        predictions["finetuned"][e.example_id]["raw"], request_for(e)
                    )
                    if base.status == tuned.status == "scored" and abs(
                        tuned.score - e.label.score
                    ) >= abs(base.score - e.label.score):
                        lines.append(
                            f"- {e.example_id}: human {e.label.score}, base {base.score}, fine-tuned {tuned.score}. Inspect preserved predictions and rubric for the actual cause."
                        )
                        cases += 1
                except ValueError:
                    continue
        if not cases:
            lines.append(
                "No numeric non-improvement case observed in these available comparisons; no example invented."
            )
        args.output.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return
    backend: Any
    if args.mode == "hosted":
        import os

        if not args.permission or not args.model:
            p.error("hosted requires --permission and exact --model")
        permission(args.permission, "evaluation")
        api = Gemini(os.getenv("GEMINI_API_KEY", ""), Path(".runtime/gemini-quota.sqlite3"))
        backend = api
    else:
        if args.mode == "finetuned" and not args.adapter:
            p.error("finetuned requires --adapter")
        backend = HFBackend(args.adapter if args.mode == "finetuned" else None)
    identity = {
        "dataset_sha256": sha256(args.dataset),
        "mode": args.mode,
        "prompt_sha256": prompt_hash(data),
        "model_identity": args.model if args.mode == "hosted" else backend.identity,
    }
    rows = []
    if args.output.exists():
        saved = json.loads(args.output.read_text())
        if any(saved.get(key) != value for key, value in identity.items()):
            raise ValueError("checkpoint belongs to another experiment")
        rows = saved["predictions"]
    done = {r["example_id"] for r in rows}
    for e in heldout:
        if e.example_id in done:
            continue
        started = time.perf_counter()
        row: dict[str, Any] = {
            "example_id": e.example_id,
            "raw": "",
            "tokens_in": None,
            "tokens_out": None,
            "cost_usd": None,
            "error": None,
        }
        try:
            messages = prompt(request_for(e), Path("rubrics"))
            result = (
                backend.generate(args.model, messages)
                if args.mode == "hosted"
                else backend.generate(messages)
            )
            row.update(
                raw=result.text,
                tokens_in=result.tokens_in,
                tokens_out=result.tokens_out,
                cost_usd=result.cost_usd,
                model=result.model,
            )
        except (RuntimeError, ValueError, OSError):
            row["error"] = "generation_failed"
        row["latency_ms"] = (time.perf_counter() - started) * 1000
        rows.append(row)
        write_json(args.output, {**identity, "predictions": rows})
    print(json.dumps(metrics(data, rows), indent=2))


if __name__ == "__main__":
    main()
