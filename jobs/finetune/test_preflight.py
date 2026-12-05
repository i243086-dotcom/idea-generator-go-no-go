"""Preflight safety/shape tests only; actual tokenizer result is separate evidence."""

import ast
import json
from pathlib import Path

import pytest

from jobs.finetune.make_preflight_notebook import notebook
from jobs.finetune.preflight import MODEL, REVISION
from services.scorer.core import BASE_MODEL, BASE_REVISION


def test_preflight_pins_and_no_training_calls() -> None:
    assert (MODEL, REVISION) == (BASE_MODEL, BASE_REVISION)
    document = notebook("a" * 40)
    code = []
    for cell in document["cells"]:
        if cell["cell_type"] == "code":
            text = "".join(cell["source"])
            ast.parse(text)
            assert cell["outputs"] == []
            code.append(text)
    assert len(code) == 4
    assert "finally:" in code[-1] and "runtime.unassign()" in code[-1]
    assert "jobs.finetune.train" not in "\n".join(code)


def test_reject_unpinned_source() -> None:
    with pytest.raises(ValueError):
        notebook("main")


def test_published_corpus_schema_has_expected_boundary() -> None:
    schema = json.loads(Path("jobs/finetune/schemas/Corpus.json").read_text())
    assert schema["additionalProperties"] is False
    assert {"cards", "evidence", "ideas", "corpus_version"} <= set(schema["properties"])
