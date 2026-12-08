import os
import secrets
from pathlib import Path
from services.scorer.contracts import ScoreRequest, parse_result
from services.scorer.core import prompt
from services.scorer.m5 import M5Backend

quotes = [
    "FICTIONAL TEST: Python students face debugging difficulties every week and pay for two hours of tutoring to resolve recurring coding errors.",
    "FICTIONAL TEST: A separate student group encounters recurring Python review problems and spends three hours every week on manual debugging.",
    "FICTIONAL TEST: Another independent student team reports weekly code review difficulties and pays for external coding assistance.",
    "FICTIONAL TEST: A fourth independent student group reports no recurring Python code review difficulties.",
    "FICTIONAL TEST: A fifth independent student group reports no recurring debugging difficulties."
]

request = ScoreRequest(
    run_id="run_" + secrets.token_hex(16),
    idea_id="test",
    version=1,
    idea_text="FICTIONAL TEST: AI code review assistant for university Python students.",
    profile={
        "compute": "laptop",
        "goal": "portfolio",
        "hours_per_week": 10,
        "interests": ["education"],
        "profile_version": 1,
        "skills": ["python"],
        "team_size": 2,
        "user_id": "u_fixture",
        "weeks_available": 12
    },
    dimension="demand_pain",
    rubric_version="r1",
    evidence=[
        {
            "card_id": f"card_fixture{i}",
            "evidence_id": f"card_fixture{i}#c0",
            "platform": "fixture_a" if i < 2 else "fixture_b",
            "quote": quote,
            "retrieved_at": "2026-12-04T12:00:00Z",
            "source": "fixture",
            "source_group_id": f"fixture_group{i}",
            "url": f"https://example.com/test/{i}"
        }
        for i, quote in enumerate(quotes)
    ],
    features={
        "source_platforms": 2,
        "independent_source_groups": 5,
        "recurring_pain_groups": 3,
        "pain_origin_ratio": 0.6,
        "available_person_hours": 240.0
    }
)

backend = M5Backend(
    os.environ["M5_SCORING_URL"],
    os.environ["INTERNAL_SERVICE_TOKEN"],
    approved=True
)

print("RUN ID:", request.run_id)

try:
    generation = backend.generate(
        prompt(request, Path("rubrics")),
        run_id=request.run_id
    )

    print("\nRAW MODEL RESPONSE:")
    print(generation.text)

    print("\nVALIDATION RESULT:")

    try:
        result = parse_result(generation.text, request)
        if result.status == "scored":
            result.model = generation.model
        print(result.model_dump_json(indent=2))
    except Exception as exc:
        print("ERROR TYPE:", type(exc).__name__)
        print("EXACT ERROR:", str(exc))

except Exception as exc:
    print("PROVIDER ERROR:", getattr(exc, "safe_code", type(exc).__name__))
