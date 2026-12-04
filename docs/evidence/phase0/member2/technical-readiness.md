# Member 2 technical readiness and foundation review

Task P0-M2. This is the repository-safe assessment derived from the temporary local `MEMBER2_PHASE0_READINESS_TEMP.md`; it does not repeat environment collection or implement Phase 1.

## Foundation review

Reviewed completely: `AGENTS.md`, architecture, proposed contracts, master plan, requirement/task trackers, handoff, report/screenshot/AI-log structure, foundation workflow/checker, ignore/security files and module boundary READMEs.

Findings:

- The foundation is appropriately documentation-only and preserves independent module boundaries and ownership.
- The requirement inventory covers U1-U10, M1-M14, API-01..26, data/workflow, RAG, fine-tuning, verdict, AgenticOps, platform and submission requirements without claiming application implementation.
- The initial CI job is a genuine Phase 0 structure/security checker with read-only permissions; it correctly does not claim application tests.
- Originals are excluded from the public repository; secret/model/private-data patterns and large artifacts are excluded and checked heuristically.
- Member 1's environment audit describes a different laptop. It must not be treated as evidence for Member 2; separate evidence is provided here.
- `schemas/CONTRACTS.md` retains all minimum Guide records/endpoints, but remains explicitly proposed. Internal M2/M3/M7/M8/M9 schemas, internal authentication, pagination, retry/idempotency details and abstention semantics remain unresolved before implementation.
- The verdict record currently requires numeric aggregates and six numeric scores, which conflicts with evidence-driven abstention. Prefer a discriminated result schema or explicitly nullable aggregates with missing-evidence reasons; never invent placeholder scores.
- Handoff and trackers still described PR #2 as open before this update. Human confirmation and the fetched merge commit prove it was reviewed and merged; shared status is corrected without altering Member 1's historical section.

## Assigned modules and dependencies

| Module | Required Phase 1+ behavior | Primary dependencies and risks |
|---|---|---|
| M3 Orchestrator | Testable Discover/Validate state machines; parallel work; bounded retries/timeouts; approval/budget pause; invalidation-aware rerun; traces | M1/M2 run/profile/version state, M4-M13 contracts; cancellation, idempotency, durable resume and partial failure |
| M8 Ideation | Ideator, Gap Analyst and Skeptic; evidence-cited ideas; maximum three debate rounds; drop evidence-defeated ideas | M2 profile, M6 evidence, M7 gaps, M12 claim checks, M3/M13; poisoned evidence and loop/budget limits |
| M9 Validators | Four parallel scorers producing six independently validated rubric records; abstain without evidence | M6/M7 evidence/features, M10 score, M11 input, M12/M13; four-agent/six-dimension mapping and partial abstention |
| M10 Scorer | Dedicated `/score`, `/health`, `/ready`; schema validation; one invalid-output retry; logged hosted fallback through M5 | M5 egress, M9 rubrics/evidence, artifact import; resource limits, model license, fallback authorization |
| M10t Fine-tuning | >=300 examples; >=60 human checked; idea-disjoint split; LoRA/QLoRA; reproducible commands/settings; export outside Git | Human labels, free GPU, artifact storage; leakage, unstable notebook quota and no local CUDA |
| M11 Verdict | Deterministic gates, confidence, weighted score, thresholds/floors, sensitivity and what-if; ConfigMap versions | Six-score/gate/profile contracts; unresolved precedence, sensitivity and minimal-change semantics |
| M12 Critic | Evidence claim checks, prompt-injection defense, input rails, approval gates and challenge adjustments | M5 sanitation, M6 evidence, M3/M11; deduction cap scope and unknown evidence |
| M13 AgenticOps | Tracing, replay, budgets, registry, evaluation, drift and dashboard | All modules emit versioned/redacted events; trace volume, replay determinism and budget enforcement |

Required shared records: profile/version, idea/version, evidence item, numeric score or abstention, gate facts/results, verdict/result, trace, approval, budget, prompt/rubric/config/model versions, fallback and replay fixture. Cache keys must incorporate the relevant input/profile/rubric/engine/model/corpus versions.

Required internal capabilities include M10 `/score`; M11 `/verdict` and `/whatif`; M12 `/check`; M13 `/trace` and trace read; plus explicit future schemas for M3 run control, M8 debate and M9 validation.

## Requirements cross-check

Confirmed:

- Dimensions: demand/pain, competition, differentiation, feasibility for this student, risk, learning/portfolio value.
- Gates: >=3 independent sources across >=2 platforms; effort fits available hours; no legal/safety blocker; no same-user/core-feature duplicate unless differentiation >=3.
- Score: `sum(weight * dimension_score) / 5`, weights sum 100; initial presets are recorded in the tracker.
- Initial `T_go=70`, `T_no=50`, floor `1.5` on the first five dimensions; exactly 1.5 is not “below” the floor.
- Confidence: `0.7 * mean(dimension confidence) + 0.3 * min(1, independent_sources/5)`; below 0.5 abstains.
- Accepted evidence-backed objections deduct 0.5 from the matching score, at most 1.0, and 0.1 confidence; unsupported objections are discarded.
- Sensitivity changes each weight +/-20% with redistribution and least-confident score +/-1; flips mark `stability=BORDERLINE`.
- Applying a what-if reruns affected scorers/engine and creates an immutable new version.
- One versioned rubric per dimension, anchors 0..5 and a worked example at every level.
- Scoring training: >=300 examples, >=60 manually checked, split by idea. Verdict tuning uses a separate human-labelled set that is never scorer training data.
- Compare base, fine-tuned and hosted models using MAE, within-one-point share, JSON validity, real evidence IDs, latency and cost; report a genuine non-improvement case.
- M13 needs traces, replay, budgets, registry, evaluation, drift and dashboard. Mandatory recorded-response cases: invalid scorer JSON, timeout, empty source and poisoned page.

## Proposed resolutions requiring coordinator/both-member approval

1. Four scorer tasks: Demand -> demand/pain; Competition -> competition and differentiation; Feasibility -> feasibility and learning; Risk -> risk. Each dimension remains a separate rubric/output.
2. Precedence: evidence gate -> feasibility gate -> risk gate -> duplicate gate -> confidence abstention -> aggregate rules. Below `T_no` is NO-GO; otherwise a floor breach is PIVOT; `>=T_go` with floors passing is GO.
3. `BORDERLINE` remains stability, not a fifth verdict enum.
4. Sensitivity baseline: 12 independent weight runs plus two least-confidence score runs, weights re-normalized to 100 and scores clamped 0..5. Decide tie behavior and zero-weight rounding explicitly.
5. Define an independent source as a deduplicated public item/card, not an evidence chunk; count platforms separately.
6. Challenge cap should be per dimension, with score/confidence clamped, unless the coordinator chooses a global cap.
7. Define a schema-safe abstention discriminated union and how partial scorer abstention yields a complete verdict result.
8. Define the what-if candidate space and distance/cost function; semantic changes require actual reruns, not synthetic score edits.
9. Approve internal M3/M8/M9 APIs, internal authentication, timeout/cancellation, idempotency and hosted-fallback approval before consumers lock contracts.

These are review proposals, not silently approved requirements.

## Stack and model feasibility

- This laptop meets Python 3.12 and Node requirements. Pin exact project versions; invoke `py -3.12` where launcher ambiguity matters and `npm.cmd` under the present PowerShell policy.
- Repair/start existing Docker Desktop before reinstalling. kubectl and kind are missing. A kind cluster must use and prove a NetworkPolicy-enforcing CNI such as Calico/Cilium.
- With 7.33 GiB RAM, run a thin local profile. Full Kubernetes, databases, Jenkins and model serving together are unlikely to be comfortable.
- First scoring candidate: Qwen2.5-1.5B-Instruct because of its size, Apache-2.0 license and structured-output positioning. Llama 3.2 1B and Gemma 2 2B are comparison candidates subject to their licenses. A 1B-1.5B 4-bit GGUF may be usable on CPU at low context/concurrency; 2B is constrained and 3B is high risk until measured.
- Training requires human-verified Colab/Kaggle or another authorized GPU. Free resources are not guaranteed. No local CUDA GPU, hosted credential or GPU notebook access is currently verified.

## Tests, report evidence and risks

Future Member 2 tests must cover M3 transitions/retries/timeouts/approval/replay; M8 evidence and round limits; M9 parallel six-dimension output/abstention; M10 schema/retry/fallback and three-model evaluation; exhaustive M11 gates/edges/precedence/sensitivity/what-if/determinism; M12 claim/injection/approval; M13 trace/budget/replay/evaluation/drift/metrics; and all four mandatory behavior cases.

Required report contributions: verdict design and worked example; tuning matrices; fine-tuning data/settings/comparison/failure case; AgenticOps results; known limits. Required genuine screenshots include verdict/challenge/what-if/insufficient evidence, trace/dashboard/drift and model comparison, plus shared platform evidence.

Deadline risks: missing platform tools, no configured hosted credential or verified GPU, only 7.33 GiB RAM, unresolved contracts and a very large remaining project scope. Build the thinnest end-to-end path after contract approval; implement deterministic M11 early; use recorded model fixtures; add traces/evaluation continuously; capture screenshots when events genuinely occur.

No Phase 1 implementation was performed.
