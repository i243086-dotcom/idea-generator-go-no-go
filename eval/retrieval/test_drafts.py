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


@pytest.mark.parametrize(
    "change",
    [
        "long_query",
        "unknown_source",
        "duplicate_source",
        "too_many_niches",
        "duplicate_niche",
        "long_niche",
    ],
)
def test_pinned_search_contract_limits(change: str) -> None:
    data = DraftSet.model_validate_json(content()).model_dump(mode="json")
    query = data["queries"][0]
    if change == "long_query":
        query["query"] = "x" * 2001
    elif change == "unknown_source":
        query["filters"]["sources"] = ["unapproved_source"]
    elif change == "duplicate_source":
        query["filters"]["sources"] = ["github", "github"]
    elif change == "too_many_niches":
        query["filters"]["niches"] = [str(i) for i in range(21)]
    elif change == "duplicate_niche":
        query["filters"]["niches"] = ["devtools", "devtools"]
    else:
        query["filters"]["niches"] = ["x" * 257]
    with pytest.raises(ValidationError):
        DraftSet.model_validate(data)
