# Phase 3 Member 2 verification

Executed5 December2026; implementation88a3482, later notebook/error-report/evidence revision.
This is independent tooling, not actual fine-tuning or deployed-model quality.
Terminal logs are UTF-8 with trailing whitespace removed for portable Git checks; raw copies of
the two affected logs remain ignored under .runtime/p3-raw-evidence/. Error text/results are preserved.

| Check | Actual result | Evidence |
|---|---|---|
| Owned tests | 47 pass,0 fail/skip | services/scorer and jobs/finetune; final full suite includes them |
| Local repository tests | 245 pass,14 skip,0 fail | pytest.txt; skips are isolated PG/Redis prerequisites |
| Earlier local run | 240 pass,1 failure,14 skip | pytest-transient-review-failure.txt; unchanged review fixture race; affected test passed in isolation |
| CI backend | 259 pass,0 fail/error/skip | run47539762639 JUnit artifact, ci-88a3482/results.json |
| CI frontend | 8 pass | same run ui-check |
| Ruff | zero findings, owned and discovered scope | owned-lint.txt, scope-lint.txt |
| mypy | zero errors, including owned tests | owned-types.txt, scope-types.txt |
| Canonical schema / foundation / whitespace | pass | schema.txt, foundation.txt, whitespace.txt |
| M10 CPU image | actual CI build/non-root startup pass; health200,ready503 without artifact | ci-88a3482/startup-scorer.json |
| Local CPU build | missing-Git defect fixed; subsequent PyPI network/DNS failure | docker-m10-build.txt |
| Local isolated PG image | pull failed unexpected EOF, expected112822788 / received65357362 bytes | handoff; no development DB touched |
| M10t GPU image | attempted, canceled slow3.28GB layer; startup unverified | handoff; cloud/GPU image remains execution prerequisite |
| Genuine model/API/GPU/training/evaluation/export | NOT RUN | No permitted released dataset, real reviewed labels, GPU allocation or trained artifact |

No successful score/model/cost/relevance/human review is inferred from synthetic tests. Unknown
cost and token usage stay null. Native M10 HTTP test exercises real process/auth/absent-artifact
readiness/empty-evidence abstention, not a model. The existing five-service CI workflow is Phase1
regression coverage and does not claim M10 integration into Member1's unfinished application.

Run `python -m jobs.finetune.verify` from repository root to reproduce local checks. Optional
`python -m jobs.finetune.isolated_checks` creates fresh task-named PG/Redis containers and removes
only those containers/anonymous volumes afterward; it never resets development data. Network
pull failure prevented that local path here. CI uses genuine isolated service containers instead.

Exact source/code/contract and human commands: AI_COORDINATION/handoffs/P3-M2.md,
jobs/finetune/README.md and services/scorer/README.md. AI assistance and unperformed human tasks
are disclosed in adjacent AI_USAGE_LOG.md, CONTRIBUTIONS.md and SCREENSHOTS.md.
