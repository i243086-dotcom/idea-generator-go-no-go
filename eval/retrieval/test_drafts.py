from pathlib import Path

import pytest
from pydantic import ValidationError

from eval.retrieval.drafts import DraftSet
from eval.retrieval.harness import Dataset


def content() -> str:
    return Path("eval/retrieval/queries.ai-draft-v1.json").read_text(encoding="utf-8")


def test_prepared_coverage_and_no_fabrication() -> None:
    draft = DraftSet.model_validate_json(content())
    assert len(draft.queries) == 20
    assert draft.corpus_version is None
    assert all(not q.judgments and q.reviewer is None for q in draft.queries)
    with pytest.raises(ValidationError):
        Dataset.model_validate_json(content())


@pytest.mark.parametrize("change", ["duplicate", "coverage", "approval", "invented_id", "date"])
def test_invalid_preparation_is_rejected(change: str) -> None:
    data = DraftSet.model_validate_json(content()).model_dump(mode="json")
    if change == "duplicate":
        data["queries"][1]["query_id"] = data["queries"][0]["query_id"]
    elif change == "coverage":
        data["queries"].pop()
    elif change == "approval":
        data["queries"][0]["human_review_status"] = "approved"
    elif change == "invented_id":
        data["queries"][0]["expected_card_ids"] = ["invented"]
    else:
        data["queries"][13]["filters"]["date_from"] = None
    with pytest.raises(ValidationError):
        DraftSet.model_validate(data)
