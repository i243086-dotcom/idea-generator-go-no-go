from services.verdict.app import (
    DIMS,
    WEIGHTS,
    Abstained,
    Config,
    Evidence,
    GateFacts,
    Goal,
    Profile,
    Request,
    Scored,
    decide,
)


def profile():
    return Profile(
        user_id="u",
        skills=[],
        hours_per_week=10,
        weeks_available=10,
        team_size=1,
        compute="laptop",
        goal=Goal.portfolio,
        interests=[],
        profile_version=1,
    )


def cfg():
    return Config(weights=list(WEIGHTS["portfolio"]))


def test_missing_evidence_abstains():
    r = decide(
        Request(
            idea_id="i",
            version=1,
            run_id="r",
            profile=profile(),
            scores=[
                Abstained(
                    dimension=d,
                    missing_evidence=["not available"],
                    reason="not implemented",
                    rubric_version="r1",
                )
                for d in DIMS
            ],
            gate_facts=GateFacts(),
            config=cfg(),
        )
    )
    assert r.verdict == "INSUFFICIENT_EVIDENCE" and r.score is None


def test_exact_three_groups_two_platforms_and_score():
    ev = [
        Evidence(evidence_id=f"e{i}", source_group_id=f"g{i}", platform="a" if i < 2 else "b")
        for i in range(3)
    ]
    scores = [
        Scored(
            dimension=d,
            score=3.5,
            confidence=0.8,
            evidence_ids=["e0"],
            reason="test",
            rubric_version="r1",
            model="fixture",
        )
        for d in DIMS
    ]
    r = decide(
        Request(
            idea_id="i",
            version=1,
            run_id="r",
            profile=profile(),
            scores=scores,
            gate_facts=GateFacts(
                evidence=ev, estimated_hours=100, legal_safety_blocker=False, duplicate_checked=True
            ),
            config=cfg(),
        )
    )
    assert r.verdict == "GO" and round(r.score, 1) == 70.0


def test_feasibility_shortfall_is_nogo():
    ev = [
        Evidence(evidence_id=f"e{i}", source_group_id=f"g{i}", platform="a" if i < 2 else "b")
        for i in range(3)
    ]
    scores = [
        Scored(
            dimension=d,
            score=4,
            confidence=1,
            evidence_ids=["e0"],
            reason="test",
            rubric_version="r1",
            model="fixture",
        )
        for d in DIMS
    ]
    r = decide(
        Request(
            idea_id="i",
            version=1,
            run_id="r",
            profile=profile(),
            scores=scores,
            gate_facts=GateFacts(
                evidence=ev, estimated_hours=101, legal_safety_blocker=False, duplicate_checked=True
            ),
            config=cfg(),
        )
    )
    assert r.verdict == "NO-GO"
