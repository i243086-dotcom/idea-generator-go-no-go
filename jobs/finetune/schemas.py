"""Export module-owned integration schemas; canonical result models remain shared imports."""

import json
from pathlib import Path

from jobs.finetune.dataset import PortableDataset
from jobs.finetune.pipeline import Corpus
from services.scorer.contracts import ScoreRequest


def main() -> None:
    target = Path("jobs/finetune/schemas")
    target.mkdir(exist_ok=True)
    for model in (ScoreRequest, Corpus, PortableDataset):
        (target / f"{model.__name__}.json").write_text(
            json.dumps(model.model_json_schema(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
