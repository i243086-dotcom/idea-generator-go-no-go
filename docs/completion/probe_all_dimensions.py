import os
import secrets
import time
import yaml
from pathlib import Path

from services.scorer.contracts import ScoreRequest
from services.scorer.core import Scorer, LlamaBackend
from services.scorer.m5 import M5Backend

dimensions = [
    "competition",
    "differentiation",
    "feasibility",
    "risk",
    "learning"
]

profile = {
    "compute": "laptop",
    "goal": "portfolio",
    "hours_per_week": 10,
    "interests": ["education"],
    "profile_version": 1,
    "skills": ["python"],
    "team_size": 2,
    "user_id": "u_fixture",
    "weeks_available": 12
}

fallback = M5Backend(
    os.environ["M5_SCORING_URL"],
    os.environ["INTERNAL_SERVICE_TOKEN"],
    approved=True
)

scorer = Scorer(
    LlamaBackend(Path("/nonexistent/synthetic-test-manifest.json")),
    Path("rubrics"),
    fallback=fallback
)

summary = []

for index, dimension in enumerate(dimensions):
    print("\n" + "=" * 60, flush=True)
    print("TESTING:", dimension, flush=True)

    try:
        rubric = yaml.safe_load(
            Path(f"rubrics/{dimension}.yaml").read_text(encoding="utf-8")
        )

        example = next(
            item for item in rubric["examples"]
            if item["score"] == 3
        )

        request = ScoreRequest(
            run_id="run_" + secrets.token_hex(16),
            idea_id="test",
            version=1,
            idea_text=example["input"]["idea"],
            profile=profile,
            dimension=dimension,
            rubric_version="r1",
            evidence=example["input"]["evidence"],
            features=example["computed_features"]
        )

        result = scorer.score(request)

        print(result.model_dump_json(indent=2), flush=True)

        summary.append({
            "dimension": dimension,
            "expected": 3,
            "actual": result.score,
            "status": result.status,
            "exact_match": result.status == "scored" and result.score == 3
        })

    except Exception as exc:
        summary.append({
            "dimension": dimension,
            "error": str(exc)
        })

    if index in (1, 3):
        print("Pausing for hosted API rate limits...", flush=True)
        time.sleep(65)

print("\nFINAL SUMMARY", flush=True)

for item in summary:
    print(item, flush=True)
