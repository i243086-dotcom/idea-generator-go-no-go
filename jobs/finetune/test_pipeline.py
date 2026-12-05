"""Synthetic end-to-end preparation, quotas, checkpoints, metrics and artifact validation."""

import ast
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from jobs.finetune.artifacts import inventory, verify
from jobs.finetune.dataset import PortableDataset
from jobs.finetune.evaluate import metrics
from jobs.finetune.hosted import Gemini, draft, permission
from jobs.finetune.make_notebook import notebook
from jobs.finetune.pipeline import Corpus, prepare
from jobs.finetune.test_dataset import fixture
from jobs.finetune.train import encode
from schemas.models import DIMENSIONS
from services.scorer.test_scorer import valid


def corpus() -> dict[str, Any]:
    data = fixture()["examples"][0]
    evidence = data["evidence"]
    cards = [
        {
            "id": e["card_id"],
            "name": "TEST",
            "summary": "TEST",
            "problem": "TEST",
            "customer": "TEST",
            "niche_tags": [],
            "stage": "unknown",
            "funding_usd": None,
            "source": e["source"],
            "url": e["url"],
            "published_at": None,
            "fetched_at": e["retrieved_at"],
            "text": e["quote"],
        }
        for e in evidence
    ]
    return {
        "format_version": "m10-corpus-v1",
        "corpus_version": "synthetic",
        "source_permissions_confirmed": False,
        "synthetic_test_only": True,
        "cards": cards,
        "evidence": evidence,
        "ideas": [
            {
                "idea_id": "test",
                "idea_text": "Synthetic test idea",
                "profile": data["profile"],
                "evidence_ids": [e["evidence_id"] for e in evidence],
            }
        ],
    }


def test_corpus_preparation_is_deterministic_and_cannot_train() -> None:
    data = Corpus.model_validate(corpus())
    prepared = prepare(data)
    assert prepared == prepare(data) and len(prepared.examples) == 6
    assert prepared.training_gate()["ready"] is False


@pytest.mark.parametrize("defect", ["quote", "card", "evidence_id", "tuning"])
def test_corpus_invalid_provenance(defect: str) -> None:
    data = corpus()
    if defect == "quote":
        data["evidence"][0]["quote"] = "not in card"
    elif defect == "card":
        data["cards"] = []
    elif defect == "evidence_id":
        data["ideas"][0]["evidence_ids"] = ["missing"]
    else:
        data["verdict_tuning_idea_ids"] = ["test"]
    with pytest.raises(ValidationError):
        Corpus.model_validate(data)


@pytest.mark.parametrize("defect", ["id", "content_leak", "idea_leak", "unknown_id", "review"])
def test_dataset_additional_guards(defect: str) -> None:
    data = fixture()
    row = json.loads(json.dumps(data["examples"][0]))
    if defect == "unknown_id":
        data["examples"][0]["label"]["evidence_ids"] = ["missing"]
    elif defect == "review":
        data["examples"][0]["human_reviewer"] = "Unpaired reviewer"
    else:
        if defect != "id":
            row["example_id"] = "second"
            row["split"] = "test"
        if defect == "content_leak":
            row["idea_id"] = "alias"
        data["examples"].append(row)
    with pytest.raises(ValidationError):
        PortableDataset.model_validate(data)


def test_quota_ledger_survives_restart(tmp_path: Path) -> None:
    ledger = tmp_path / "quota.db"
    Gemini("test", ledger, rpd=1).reserve(2)
    with pytest.raises(RuntimeError, match="daily"):
        Gemini("test", ledger, rpd=1).reserve(2)


def test_token_quota_and_invalid_model(tmp_path: Path) -> None:
    api = Gemini("test", tmp_path / "q.db", tpm=1)
    with pytest.raises(RuntimeError, match="minute"):
        api.reserve(2)
    with pytest.raises(ValueError):
        api.generate("guessed display name", [])


def test_permission_closed(tmp_path: Path) -> None:
    file = tmp_path / "permission.json"
    file.write_text('{"permitted": false}')
    with pytest.raises(ValueError):
        permission(file, "training_labels")


def test_hosted_retry_and_checkpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert req.headers["x-goog-api-key"] == "TEST-ONLY"
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": valid()}]}}],
                "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 3},
            },
        )

    monkeypatch.setattr("jobs.finetune.hosted.time.sleep", lambda _: None)
    client = httpx.Client(base_url="https://test.invalid/", transport=httpx.MockTransport(handler))
    api = Gemini("TEST-ONLY", tmp_path / "q.db", client=client)
    data = fixture()
    data["examples"][0]["rubric_version"] = "r1"
    data["rubric_versions"] = {k: "r1" for k in data["rubric_versions"]}
    for label in ("label", "draft_label"):
        data["examples"][0][label]["rubric_version"] = "r1"
    data["examples"][0]["label_origin"] = "unlabeled"
    prepared = PortableDataset.model_validate(data)
    output, checkpoint = tmp_path / "labels.json", tmp_path / "cache.db"
    draft(prepared, api, "models/test", checkpoint, output, 1)
    assert calls == 2
    assert json.loads(output.read_text())["examples"][0]["label_origin"] == "hosted_draft"
    draft(prepared, api, "models/test", checkpoint, output, 1)
    assert calls == 2  # same input/prompt/model checkpoint avoids another hosted call


def test_evaluation_failures_remain_in_denominator() -> None:
    data = fixture()
    data["examples"][0]["split"] = "test"
    prepared = PortableDataset.model_validate(data)
    row = {
        "example_id": "test",
        "raw": "invalid",
        "latency_ms": 20,
        "tokens_in": None,
        "tokens_out": None,
        "cost_usd": None,
    }
    result = metrics(prepared, [row])
    assert result["sample_size"] == 1 and result["numeric_failures"] == 1
    assert result["within_one_all_numeric_targets"] == 0
    assert result["mae_valid_numeric_only"] is None and result["cost_usd"] is None
    with pytest.raises(ValueError):
        metrics(prepared, [row, row])


def test_artifact_tampering(tmp_path: Path) -> None:
    (tmp_path / "adapter.txt").write_text("synthetic artifact")
    (tmp_path / "checksums.json").write_text(json.dumps(inventory(tmp_path)))
    verify(tmp_path)
    (tmp_path / "adapter.txt").write_text("changed")
    with pytest.raises(ValueError):
        verify(tmp_path)


class TokenizerFixture:
    def apply_chat_template(self, messages: list[dict[str, str]], **kwargs: Any) -> list[int]:
        return [1, 2] if kwargs["add_generation_prompt"] else [1, 2, 3, 4]


def test_assistant_mask_and_no_truncation() -> None:
    row = encode(
        TokenizerFixture(),
        [{"role": "user", "content": "x"}, {"role": "assistant", "content": "y"}],
        4,
    )
    assert row["labels"] == [-100, -100, 3, 4]
    with pytest.raises(ValueError, match="oversized"):
        encode(TokenizerFixture(), [], 2)


def test_notebook_cells_compile_and_contain_no_results() -> None:
    cells = notebook()["cells"]
    assert isinstance(cells, list)
    for cell in cells:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
            assert cell["outputs"] == []


def test_release_count_and_anchor_boundaries_only_in_memory() -> None:
    # Synthetic in-memory branch coverage only; never exported or sent to Trainer.
    # Fake reviewer strings here are test inputs, not human-verification evidence.
    data = fixture()
    prototype = data["examples"][0]
    data.update(
        source_permissions_confirmed=True,
        training_authorized=True,
        label_permissions_confirmed=True,
        examples=[],
    )
    for i in range(61):
        for dimension in DIMENSIONS:
            item = json.loads(json.dumps(prototype))
            item.update(
                example_id=f"TEST_ONLY_{i}_{dimension}",
                idea_id=f"TEST_ONLY_{i}",
                idea_text=f"SYNTHETIC TEST ONLY idea {i}",
                dimension=dimension,
                split="train" if i < 50 else "validation" if i == 50 else "test",
                label_origin="hosted_draft",
            )
            for key in ("label", "draft_label"):
                item[key].update(dimension=dimension, score=i % 6)
            if i > 50:
                item.update(
                    human_reviewer="TEST_FIXTURE_NOT_A_REAL_REVIEW",
                    reviewed_at="2026-12-05T00:00:00Z",
                    review_notes="Synthetic branch test only",
                )
            data["examples"].append(item)
    model = PortableDataset.model_validate(data)
    assert model.training_gate()["ready"] is True
    # The same complete counts cannot override a permission gate or synthetic provenance.
    model.label_permissions_confirmed = False
    assert model.training_gate()["ready"] is False
    model.label_permissions_confirmed = True
    model.examples[0].label_origin = "synthetic_test_only"
    assert model.training_gate()["ready"] is False
