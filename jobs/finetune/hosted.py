"""Offline-only Gemini discovery and permission-controlled checkpointed drafting."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from jobs.finetune.dataset import PortableDataset, load
from jobs.finetune.io import write_json
from jobs.finetune.pipeline import request_for
from services.scorer.contracts import parse_result
from services.scorer.core import Generation, prompt


class Gemini:
    def __init__(
        self,
        key: str,
        ledger: Path,
        *,
        rpm: int = 15,
        tpm: int = 250000,
        rpd: int = 500,
        client: httpx.Client | None = None,
    ):
        if not key or min(rpm, tpm, rpd) < 1:
            raise ValueError("key and positive approved quotas required")
        self.client = client or httpx.Client(
            base_url="https://generativelanguage.googleapis.com/v1beta/",
            timeout=60,
            follow_redirects=False,
            trust_env=False,
        )
        self.headers = {"x-goog-api-key": key}
        self.rpm, self.tpm, self.rpd = rpm, tpm, rpd
        ledger.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(ledger)
        self.db.execute("CREATE TABLE IF NOT EXISTS requests(ts REAL, day TEXT, reserved INTEGER)")

    def reserve(self, tokens: int) -> None:
        if tokens > self.tpm:
            raise RuntimeError("single request exceeds minute token cap")
        while not self.try_reserve(tokens):
            # Never hold a SQLite transaction while waiting; daily exhaustion fails immediately.
            print("Waiting for configured minute quota", flush=True)
            time.sleep(5)

    def try_reserve(self, tokens: int) -> bool:
        now = time.time()
        day = datetime.now(timezone.utc).date().isoformat()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            count = self.db.execute("SELECT COUNT(*) FROM requests WHERE day=?", (day,)).fetchone()[
                0
            ]
            recent, spent = self.db.execute(
                "SELECT COUNT(*), COALESCE(SUM(reserved),0) FROM requests WHERE ts>?", (now - 60,)
            ).fetchone()
            if count >= self.rpd:
                raise RuntimeError("daily request cap reached; resume after quota reset")
            if recent >= self.rpm or spent + tokens > self.tpm:
                self.db.rollback()
                return False
            self.db.execute("INSERT INTO requests VALUES(?,?,?)", (now, day, tokens))
            self.db.commit()
            return True
        except BaseException:
            self.db.rollback()
            raise

    def models(self) -> list[dict[str, Any]]:
        models: list[dict[str, Any]] = []
        page = ""
        for _ in range(20):
            self.reserve(0)
            try:
                response = self.client.get(
                    "models", headers=self.headers, params={"pageSize": 100, "pageToken": page}
                )
                response.raise_for_status()
                data = response.json()
            except (httpx.HTTPError, ValueError):
                raise RuntimeError(
                    "model discovery failed; inspect account configuration privately"
                ) from None
            models.extend(
                m
                for m in data.get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])
            )
            page = data.get("nextPageToken", "")
            if not page:
                return models
        raise RuntimeError("model discovery pagination limit exceeded")

    def generate(self, model: str, messages: list[dict[str, str]]) -> Generation:
        if not re.fullmatch(r"models/[A-Za-z0-9._-]+", model):
            raise ValueError("use exact discovered model resource ID")
        body = {
            "systemInstruction": {"parts": [{"text": messages[0]["content"]}]},
            "contents": [{"role": "user", "parts": [{"text": messages[1]["content"]}]}],
            "generationConfig": {
                "temperature": 0,
                "maxOutputTokens": 512,
                "responseMimeType": "application/json",
            },
        }
        # UTF-8 byte count is a deliberately conservative tokenizer upper bound.
        reserve = len(json.dumps(body, ensure_ascii=False).encode()) + 512
        for attempt in range(3):
            self.reserve(reserve)
            try:
                response = self.client.post(
                    model + ":generateContent", headers=self.headers, json=body
                )
            except httpx.HTTPError:
                # Ambiguous failure counts toward quota, never silently re-sent.
                raise RuntimeError(
                    "hosted transport failure; request charged to local quota"
                ) from None
            if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                delay = response.headers.get("retry-after", "")
                wait = float(delay) if delay.isdecimal() else 2**attempt
                if wait > 60:
                    raise RuntimeError("provider backoff exceeds batch bound; resume later")
                time.sleep(wait)
                continue
            if response.status_code != 200:
                raise RuntimeError(
                    f"hosted request rejected (HTTP {response.status_code}); no body logged"
                )
            try:
                data = response.json()
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                usage = data.get("usageMetadata", {})
                return Generation(
                    text,
                    model,
                    usage.get("promptTokenCount"),
                    usage.get("candidatesTokenCount"),
                    None,
                    attempt,
                )
            except (ValueError, KeyError, IndexError, TypeError):
                raise RuntimeError("provider returned no usable output") from None
        raise RuntimeError("bounded retries exhausted")


def permission(path: Path, purpose: str) -> None:
    record = json.loads(path.read_text(encoding="utf-8"))
    if (
        record.get("permitted") is not True
        or record.get("purpose") != purpose
        or not record.get("approved_by")
        or not record.get("terms_reference")
    ):
        raise ValueError("documented applicable provider permission required")


def draft(
    data: PortableDataset,
    api: Gemini,
    model: str,
    checkpoint: Path,
    output: Path,
    max_requests: int,
) -> None:
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(checkpoint)
    db.execute("CREATE TABLE IF NOT EXISTS labels(key TEXT PRIMARY KEY, payload TEXT)")
    updated = data.model_dump(mode="json")
    calls = 0
    batch_error: str | None = None
    for item, e in zip(updated["examples"], data.examples, strict=True):
        if e.human_reviewer or e.label_origin != "unlabeled":
            continue
        messages = prompt(request_for(e), Path("rubrics"))
        key = hashlib.sha256(json.dumps([model, messages], sort_keys=True).encode()).hexdigest()
        row = db.execute("SELECT payload FROM labels WHERE key=?", (key,)).fetchone()
        if row:
            saved = json.loads(row[0])
        else:
            if calls >= max_requests:
                break
            started = time.perf_counter()
            try:
                generation = api.generate(model, messages)
                calls += 1
                saved = {
                    "raw": generation.text,
                    "model": model,
                    "tokens_in": generation.tokens_in,
                    "tokens_out": generation.tokens_out,
                    "retries": generation.retries,
                    "cost_usd": None,
                    "latency_ms": (time.perf_counter() - started) * 1000,
                }
                # Save invalid responses too. They remain failures for human inspection.
                db.execute("INSERT INTO labels VALUES(?,?)", (key, json.dumps(saved)))
                db.commit()
            except RuntimeError as exc:
                batch_error = str(exc)  # Gemini transport errors are deliberately sanitized above.
                break  # Preserve successful progress and leave unlabeled remainder explicit.
        try:
            result = parse_result(saved["raw"], request_for(e))
            result.model = model
            item.update(
                draft_label=result.model_dump(mode="json"),
                label=result.model_dump(mode="json"),
                label_origin="hosted_draft",
            )
        except ValueError:
            continue
    final = PortableDataset.model_validate(updated)
    write_json(output, final.model_dump(mode="json"))
    print(
        json.dumps(
            {
                "new_generations": calls,
                "batch_error": batch_error,
                "ledger_actual_http_attempts": api.db.execute(
                    "SELECT COUNT(*) FROM requests"
                ).fetchone()[0],
                "remaining_unlabeled": sum(e.label_origin == "unlabeled" for e in final.examples),
                "training_gate": final.training_gate(),
            }
        )
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["discover", "label"])
    p.add_argument("--ledger", type=Path, default=Path(".runtime/gemini-quota.sqlite3"))
    p.add_argument("--dataset", type=Path)
    p.add_argument("--output", type=Path, default=Path(".runtime/labels.json"))
    p.add_argument("--checkpoint", type=Path, default=Path(".runtime/label-cache.sqlite3"))
    p.add_argument("--permission", type=Path)
    p.add_argument("--model")
    p.add_argument("--max-requests", type=int, default=10)
    p.add_argument("--rpm", type=int, default=15)
    p.add_argument("--tpm", type=int, default=250000)
    p.add_argument("--rpd", type=int, default=500)
    args = p.parse_args()
    if not 1 <= args.max_requests <= 500:
        p.error("max-requests must be 1..500")
    if args.operation == "label":
        if not args.permission or not args.dataset or not args.model:
            p.error("label requires --permission --dataset --model")
        permission(args.permission, "training_labels")
        data = load(args.dataset)
        if not data.source_permissions_confirmed or any(
            e.label_origin == "synthetic_test_only" for e in data.examples
        ):
            p.error("only permitted genuine corpus inputs may be sent for actual labels")
    api = Gemini(
        os.getenv("GEMINI_API_KEY", ""), args.ledger, rpm=args.rpm, tpm=args.tpm, rpd=args.rpd
    )
    if args.operation == "discover":
        # Discovery verifies key/model visibility, not free entitlement or permitted use.
        print(json.dumps(api.models(), indent=2))
    else:
        if args.model not in {m["name"] for m in api.models()}:
            raise ValueError("model not present in actual discovery")
        draft(load(args.dataset), api, args.model, args.checkpoint, args.output, args.max_requests)


if __name__ == "__main__":
    main()
