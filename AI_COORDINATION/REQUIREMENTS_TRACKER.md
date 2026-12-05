# Requirements tracker

Traceability: Project = local Project.md; Guide = local Project_Guide.md. Both originals were read completely; they are not redistributed. Status values: NOT STARTED, IN PROGRESS, IMPLEMENTED, VERIFIED, BLOCKED. Plans/proposals/placeholders do not satisfy functional requirements. The original table describes the earlier Member1 subset; the superseding scoped completion table below records current verification. Full-module requirements remain IN PROGRESS where later work/integration is required. P0 and P1 artifact acceptance have separate rows.

| ID | Source | Owner member | Requirement / acceptance | Status | Evidence required / location |
|---|---|---|---|---|---|
| U1 | Project Section 2 | 1+2 | Editable persisted profile changes recommendations | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| U2 | Project Section 2 | 1+2 | Ranked Discover list with verdict and reason for niche/general request | NOT STARTED | UI/API integration and real screenshots |
| U3 | Project Section 2 | 1+2 | Live agent, tool and spend progress | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| U4 | Project Section 2 | 1+2 | Show cost and wait for approve/decline above budget | NOT STARTED | UI/API integration and real screenshots |
| U5 | Project Section 2 | 1+2 | Validate own/generated idea and ask only result-changing clarifications | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| U6 | Project Section 2 | 1+2 | Verdict card: gates, six scores/evidence, weights, confidence and stability | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| U7 | Project Section 2 | 1+2 | Concrete what-makes-GO changes; apply one, engine recomputes version 2 | NOT STARTED | UI/API integration and real screenshots |
| U8 | Project Section 2 | 1+2 | Challenge rechecks evidence and defends or removes claim | NOT STARTED | UI/API integration and real screenshots |
| U9 | Project Section 2 | 1+2 | Idea/version history and comparison across six dimensions | NOT STARTED | UI/API integration and real screenshots |
| U10 | Project Section 2 | 1+2 | Insufficient-evidence card names missing information without guessing | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| M1 | Project Section 4 | 1 | Only public entrance, runtime API URL, login, rate limits, validation, chat/live progress/history, approval and component tests | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| M2 | Project Section 4 | 1 | Postgres users/profiles/ideas/versions/runs, Alembic migrations, routes-services-repositories layering, Redis profile/rubric-versioned keys and visible hits | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| M3 | Project Section 4 | 2 | Testable Discover/Validate state machines, parallel agents, bounded retries/timeouts, budget pause/approval, selective rerun, traced decisions | IN PROGRESS | Phase1 foundation verified in P1-COMPLETION; complete module/later workflows pending |
| M4 | Project Section 4 | 1 | At least three sources, scheduled CronJobs and on demand, per-source limits/failure handling, internet through M5 | IMPLEMENTED | Three real sources/42 snapshots, bounded adapters and CronJobs; manual CronJob-template run verified, automatic scheduled trigger not observed |
| M5 | Project Section 4 | 1 | Sole internet exit, connector allow-list/rates/robots/cache/sanitizer, NetworkPolicy enforcement | VERIFIED | Real authenticated official fetch and eight positive/negative Calico probes; no other runtime source egress |
| M6 | Project Section 4 | 1 | Hybrid keyword/vector retrieval, reranking, date/source/niche filters, citations, freshness/coverage; >=20 hand-written queries | IN PROGRESS | Actual four-mode/index/filter/citation tests and deployment; handwritten verified 20-query benchmark pending |
| M6i | Project Section 4 | 1 | Repeatable dedupe/chunk/embed/index, >=1500 cards from >=3 sources | VERIFIED | 1705 unique/1747 chunks, direct100-card Job, full42-batch repeat0new; original genuine snapshots retained privately |
| M7 | Project Section 4 | 1 | Named niche clusters, monthly time series, rising/flat/saturated trends and gaps for M8/M9 | IN PROGRESS | Eight actual niches/monthly source dates; sparse data yields insufficient_data; launch counts unknown, leads not verified market gaps |
| M8 | Project Section 4 | 2 | Ideator/Gap Analyst/Skeptic debate <=3 rounds, gap citations and evidence-based idea removal | NOT STARTED | Module tests, integration and module evidence |
| M9 | Project Section 4 | 2 | Four parallel scorers, own rubric/tools/schema, six feature+model dimensions, evidence or abstain | NOT STARTED | Module tests, integration and module evidence |
| M10 | Project Section 4 | 2 | Own container, fine-tuned 1B-3B LoRA/QLoRA scorer; >=300 examples, >=60 hand checked, hosted fallback and base/fine-tuned/hosted comparison | NOT STARTED | Module tests, integration and module evidence |
| M10t | Project Section 4 | 2 | Offline training data/scripts/documented commands and reproducible export/evaluation | NOT STARTED | Module tests, integration and module evidence |
| M11 | Project Section 4 | 2 | Deterministic non-LLM gates/weights/thresholds/sensitivity/what-if; ConfigMap and every gate/edge tests | IN PROGRESS | Phase1 foundation verified in P1-COMPLETION; complete module/later workflows pending |
| M12 | Project Section 4 | 2 | Claim evidence check, injection defense/fetched text as data, input rail, approval above budget | NOT STARTED | Module tests, integration and module evidence |
| M13 | Project Section 4 | 2 | Per-run traces, budgets, prompt/rubric versions, evaluation/replay, drift and dashboard | IN PROGRESS | Phase1 foundation verified in P1-COMPLETION; complete module/later workflows pending |
| M14 | Project Section 4 | 1 | Protected main, reviewed PRs/Actions, Jenkins delivery, individual Docker images, Kubernetes rollout/rollback | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-01 | Guide Section 3 | 1+2 | `POST /auth/register`: account creation | VERIFIED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-02 | Guide Section 3 | 1+2 | `POST /auth/login`: authentication | VERIFIED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-03 | Guide Section 3 | 1+2 | `GET /profile`: read profile | VERIFIED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-04 | Guide Section 3 | 1+2 | `PUT /profile`: edit/version profile | VERIFIED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-05 | Guide Section 3 | 1+2 | `POST /discover`: start Discover, run id | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-06 | Guide Section 3 | 1+2 | `POST /validate`: start Validate, run id | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-07 | Guide Section 3 | 1+2 | `GET /runs/{id}`: status and result | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-08 | Guide Section 3 | 1+2 | `GET /runs/{id}/events`: SSE/WebSocket progress | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-09 | Guide Section 3 | 1+2 | `POST /runs/{id}/answer`: clarification answer | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-10 | Guide Section 3 | 1+2 | `POST /runs/{id}/approve`: approve or decline expensive step | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-11 | Guide Section 3 | 1+2 | `POST /ideas/{id}/challenge`: claim challenge | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-12 | Guide Section 3 | 1+2 | `POST /ideas/{id}/whatif`: apply change/new version | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-13 | Guide Section 3 | 1+2 | `GET /ideas`: history | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-14 | Guide Section 3 | 1+2 | `GET /ideas/{id}/versions`: version list | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-15 | Guide Section 3 | 1+2 | `GET /compare`: two-idea comparison | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-16 | Guide Section 3 | 1+2 | `GET /metrics`: metrics | IMPLEMENTED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-17 | Guide Section 3 | 1+2 | `M5 POST /fetch`: controlled external fetch | VERIFIED | Canonical authenticated endpoint, official API and blocked-source/poison/cache tests; deployed M5 actual HN fetch |
| API-18 | Guide Section 3 | 1+2 | `M6 POST /search`: filtered ranked evidence | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-19 | Guide Section 3 | 1+2 | `M10 POST /score`: rubric/idea/evidence to dimension score | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-20 | Guide Section 3 | 1+2 | `M11 POST /verdict`: six scores/profile/config to verdict | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-21 | Guide Section 3 | 1+2 | `M11 POST /whatif`: deterministic what-if | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-22 | Guide Section 3 | 1+2 | `M12 POST /check`: claim support per evidence | NOT STARTED | Contract validation and real endpoint tests; Guide capability inventory; P1 schema subset approved |
| API-23 | Guide Section 3 | 1+2 | `M13 POST /trace`: write trace | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-24 | Guide Section 3 | 1+2 | `M13 GET /runs/{id}/trace`: read trace | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| API-25 | Guide Section 3 | 1+2 | `All services GET /health`: liveness | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| API-26 | Guide Section 3 | 1+2 | `All services GET /ready`: readiness | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-01 | Guide Section 2 | 1+2 | Idea card minimum fields, dates, source/URL and cleaned text | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| DATA-02 | Guide Section 2 | 1+2 | Student profile minimum fields, skills/time/team/compute/goal/interests | VERIFIED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-03 | Guide Section 2 | 1+2 | Evidence item chunk/card identity, quote/provenance/retrieval timestamp | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| DATA-04 | Guide Section 2 | 1+2 | Dimension score six dimensions, 0-5 score, 0-1 confidence, features, real evidence ids, reason, rubric/model versions | IMPLEMENTED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-05 | Guide Section 2 | 1+2 | Verdict minimum fields including gates, weights, thresholds, six scores, stability, weakest dimension, what-if, sensitivity, versions | IMPLEMENTED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-06 | Guide Section 2 | 1+2 | Trace minimum fields including run/step/parent, kind/tool, input/output, tokens/cost/latency/retries/model/cache/error/timestamp | IMPLEMENTED | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-07 | Guide Section 2 | 1+2 | Define schemas once; repository JSON schemas validate every input and output | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-08 | Guide Section 2 | 1+2 | M2 persistence: users/profiles/ideas/versions/verdicts/scores/approvals/trace index/conversations | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| DATA-09 | Guide Section 2 | 1+2 | KB persistence: cards/sources/chunks/embeddings/niches/monthly stats/ingestion runs; chunk-card/claim-card links | IN PROGRESS | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| DATA-10 | Guide Section 2 | 1+2 | Redis TTL caches only; trace/prompts/rubrics/eval files versioned or on volumes | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| FLOW-01 | Project Section 3 | 2 | Discover profile/niche fit -> Ideator -> Gap Analyst -> Skeptic -> Critic -> Validate survivors -> ranked cards | NOT STARTED | State-machine and integration tests |
| FLOW-02 | Project Section 3 | 2 | Discover debate capped at three rounds, supported defeats drop ideas | NOT STARTED | State-machine and integration tests |
| FLOW-03 | Project Section 3 | 2 | Validate intake/clarify -> evidence/on-demand scout -> four parallel scorers -> computed features -> deterministic verdict -> challenge -> stability -> card/trace/cost | IN PROGRESS | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-01 | Project Section 4; Guide Section 5 | 1 | Official APIs/permitted pages, terms and robots, no private/login data | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-02 | Project Section 4; Guide Section 5 | 1 | Per-domain limits, clear User-Agent, caching and backoff | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-03 | Project Section 4; Guide Section 5 | 1 | Every card retains attribution/source/URL and data snapshot | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-04 | Project Section 4; Guide Section 5 | 1 | Fetched model-directed instructions stripped/treated as data | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-05 | Project Section 4; Guide Section 5 | 1 | At least 1500 cards from at least three permitted sources; idempotent ingestion | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-06 | Project Section 4; Guide Section 5 | 1 | Hybrid retrieval plus rerank and date/source/niche filters | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| RAG-07 | Project Section 4; Guide Section 5 | 1 | At least 20 hand-written relevance queries and measured retrieval metric/baseline | IN PROGRESS | 20 AI-draft queries/236 two-pass AI judgments now have measured provisional four-mode metrics; human authorship/verification and approved release baseline still pending |
| RAG-08 | Project Section 4; Guide Section 5 | 1 | Freshness, niche coverage and monthly trends; gaps consumed by generation/validation | IN PROGRESS | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| FT-01 | Project M10/M10t; Guide Section 6 | 2 | At least 300 idea/evidence/dimension examples covering all dimensions/levels | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-02 | Project M10/M10t; Guide Section 6 | 2 | At least 60 hand-checked/corrected examples with explicit markers for evaluation | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-03 | Project M10/M10t; Guide Section 6 | 2 | Split by idea, no train/test leakage; verdict-tuning ideas excluded from scoring training | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-04 | Project M10/M10t; Guide Section 6 | 2 | JSONL message format with evidence-grounded labels | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-05 | Project M10/M10t; Guide Section 6 | 2 | LoRA/QLoRA on 1B-3B open model using HF PEFT and TRL/Unsloth; real GPU training | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-06 | Project M10/M10t; Guide Section 6 | 2 | Record rank, learning rate, epochs, batch size, validation loss and commands | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-07 | Project M10/M10t; Guide Section 6 | 2 | Merge adapter; optional quantization; own score/health/ready container; external weights/artifact URI | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-08 | Project M10/M10t; Guide Section 6 | 2 | Validate output, retry invalid JSON once then hosted fallback through M5; fallback logged | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-09 | Project M10/M10t; Guide Section 6 | 2 | Base vs fine-tuned vs hosted table on human-checked held-out examples | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-10 | Project M10/M10t; Guide Section 6 | 2 | Report MAE, within-one agreement, JSON validity, real evidence-id rate, latency and cost | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-11 | Project M10/M10t; Guide Section 6 | 2 | Record one genuine case where fine-tuning did not help | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| FT-12 | Project M10/M10t; Guide Section 6 | 2 | Set model requests/limits from measurements, no committed weights | NOT STARTED | Dataset manifest/splits, training logs/artifact and measured comparison |
| VE-01 | Project Section 5; Guide Section 10 | 2 | Only deterministic code decides verdict; same input same output | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-02 | Project Section 5; Guide Section 10 | 2 | Six higher-is-better 0-5 dimensions with confidence and real evidence ids: demand, competition, differentiation, feasibility, risk, learning | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-03 | Project Section 5; Guide Section 10 | 2 | Evidence gate: >=3 independent sources on >=2 platforms; failure abstains | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-04 | Project Section 5; Guide Section 10 | 2 | Feasibility gate: build hours fit profile or NO-GO with gap | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-05 | Project Section 5; Guide Section 10 | 2 | Risk gate: legal/safety blocker -> NO-GO with named blocker | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-06 | Project Section 5; Guide Section 10 | 2 | Duplicate gate: same core features/user -> NO-GO unless differentiation >=3; name product | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-07 | Project Section 5; Guide Section 10 | 2 | Weighted sum scaled to 0-100; goal presets sum 100; justify changes | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-08 | Project Section 5; Guide Section 10 | 2 | Startup preset 25/20/20/15/15/5; portfolio 15/15/15/25/10/20; course 10/10/15/35/10/20 | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-09 | Project Section 5; Guide Section 10 | 2 | Starting T_go=70,T_no=50,floor=1.5 on first five dimensions; tune and version in ConfigMap | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-10 | Project Section 5; Guide Section 10 | 2 | GO above threshold/no floor breach, PIVOT middle/floor, NO-GO below T_no; resolve ambiguous overlap | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-11 | Project Section 5; Guide Section 10 | 2 | Confidence = 0.7 mean dimension confidence + 0.3 min(1,sources/5); below 0.5 abstains | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-12 | Project Section 5; Guide Section 10 | 2 | Accepted evidence-backed challenge lowers matched score by 0.5 (at most 1.0), confidence by 0.1; unsupported discarded | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-13 | Project Section 5; Guide Section 10 | 2 | Sensitivity each weight +/-20% redistributed, least confident score +/-1; show flips/BORDERLINE and resolve diagram ambiguity | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-14 | Project Section 5; Guide Section 10 | 2 | What-if smallest change to GO, actual scorer/engine rerun and new immutable version | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-15 | Project Section 5; Guide Section 10 | 2 | Versioned rubric per dimension, anchors for every 0..5 and worked example at each level | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-16 | Project Section 5; Guide Section 10 | 2 | Human-labelled ideas+profiles include clear GO/NO-GO, borderline and thin evidence; identify labelers and disagreements | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-17 | Project Section 5; Guide Section 10 | 2 | Before/after confusion matrices, agreement, separately report false GO against human NO-GO | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-18 | Project Section 5; Guide Section 10 | 2 | Tune weights/floors/thresholds on labels without overfit; never train scoring model on verdict labels | NOT STARTED | Engine tests and actual labelled tuning results |
| VE-19 | Project Section 5; Guide Section 10 | 2 | Unit tests every gate, threshold edge, confidence edge, sensitivity and what-if; include worked example 70.5 | NOT STARTED | Engine tests and actual labelled tuning results |
| OPS-01 | Project M13; Guide Section 7 | 2 | Every agent/tool/model step trace under run_id with parent and cost/latency/tokens/retries/errors/cache | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-02 | Project M13; Guide Section 7 | 2 | Replay command reruns stored run with recorded tool results | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-03 | Project M13; Guide Section 7 | 2 | Token/page/step/cost caps enforced in orchestrator and tools; stop/ask above caps | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-04 | Project M13; Guide Section 7 | 2 | Versioned prompt/rubric registry recorded on verdicts; evaluate each change | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-05 | Project M13; Guide Section 7 | 2 | Evaluation harness labelled verdict agreement/confusion and tools/evidence/budget/injection behavior | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-06 | Project M13; Guide Section 7 | 2 | Harness as Kubernetes Job and nightly Jenkins with baseline comparison | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-07 | Project M13; Guide Section 7 | 2 | After ingestion freshness/niche coverage/verdict-distribution drift report | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-08 | Project M13; Guide Section 7 | 2 | Dashboard cost/verdict, latency/agent, cache, fallback, approvals and blocked injections | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| OPS-09 | Project M13; Guide Section 7 | 2 | Recorded-response behavior tests: invalid scorer JSON, tool timeout, empty source, poisoned page | NOT STARTED | Real trace/replay/test/eval/drift/dashboard evidence |
| PLAT-01 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Two members commit code and review each other; understand whole system | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-02 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Protected main, no direct push, PR-only, required checks and one other-member review | VERIFIED | P1-COMPLETION handoff/evidence; actual scoped tests/deployments; later features remain pending |
| PLAT-03 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | One issue per task linked PR; small task branches and conventional commits | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-04 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Deliberate merge conflict resolved in PR, retain screenshot | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-05 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Compose local development; Kubernetes entire-system deployment | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-06 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | One independent module image, at least six distinct; own real Dockerfile; multi-stage/non-root/pinned | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-07 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Dockerignore; environment/ConfigMap config; SHA tags rather than latest-only; scans | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-08 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: lint and type checks | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-09 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: verdict/unit tests | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-10 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: UI component tests | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-11 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: retrieval gate versus measured baseline | IN PROGRESS | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| PLAT-12 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: Docker build and image vulnerability scan | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-13 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub Actions every PR: Kubernetes manifest validation; all checks required | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-14 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Jenkins after merge: checkout/build/SHA tag/push registry/deploy test cluster/smoke | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-15 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Jenkins nightly: full eval Job, compare stored baseline; fail stops promotion | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-16 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Jenkins Docker/cluster access through credential store; laptop polling/tunnel considered | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-17 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | GitHub repository has code/Dockerfiles/workflows/Jenkinsfile/k8s/data/training/rubrics/eval and runnable README | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-18 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Kubernetes enforcing CNI and default deny, DNS/internal flows explicitly allowed | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-19 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Only M5 internet egress including hosted model calls; UI gateway-only | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-20 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Actual pod test: non-M5 denied; M5 allowed | VERIFIED | P2-M1 actual tests/corpus/deployment evidence; human benchmark/scoring/later workflow pending where applicable |
| PLAT-21 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Deployments and Services per long-running module; scouts/ingestion CronJobs, eval/import Jobs | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-22 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Postgres/vector store PVC/StatefulSet; Redis persistence if selected | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-23 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | ConfigMaps weights/thresholds/budgets/rubrics, Secrets external keys/passwords | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-24 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Every service liveness/readiness; all workloads measured requests/limits via kubectl top | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-25 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | API HPA with metrics; whole-system pods running evidence | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-26 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | RollingUpdate maxUnavailable 0; demonstrate rollout and rollback | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| PLAT-27 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | README reproducible complete startup commands when actual workloads exist | IN PROGRESS | P1-M1 handoff/evidence; module-wide/later capabilities remain pending where noted |
| PLAT-28 | Project Section 1/4/6; Guide Section 4/8/9 | 1+2 | Never commit secrets/private data/large model weights; public marking access | NOT STARTED | Actual PR/CI/Jenkins/image/cluster/config evidence |
| SUB-01 | Project Section 6; Guide Section 11 | 1+2 | GCR submission includes accessible GitHub repository link | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-02 | Project Section 6; Guide Section 11 | 1+2 | PDF <=10 pages excluding screenshots, exactly eight required sections | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-03 | Project Section 6; Guide Section 11 | 1+2 | Report: summary and architecture changes | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-04 | Project Section 6; Guide Section 11 | 1+2 | Report: modules and architecture figure | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-05 | Project Section 6; Guide Section 11 | 1+2 | Report: verdict design/gates/weights/thresholds/rubrics/tuning before-after confusion/one worked example | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-06 | Project Section 6; Guide Section 11 | 1+2 | Report: knowledge-base sources/card counts/retrieval results | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-07 | Project Section 6; Guide Section 11 | 1+2 | Report: fine-tuning data/settings/comparison/one failure-to-help case | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-08 | Project Section 6; Guide Section 11 | 1+2 | Report: AgenticOps results | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-09 | Project Section 6; Guide Section 11 | 1+2 | Report: platform pipeline/Kubernetes/measured requests and limits | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-10 | Project Section 6; Guide Section 11 | 1+2 | Report: known limits and next steps | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-11 | Project Section 6; Guide Section 11 | 1+2 | All Section 6 screenshots with one-line captions tracked individually | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-12 | Project Section 6; Guide Section 11 | 1+2 | AI-usage log with official Date/Tool/Asked/Changed/Why template and actual assistance | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-13 | Project Section 6; Guide Section 11 | 1+2 | At least three short genuine design decision records using official template, <=one page each | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-14 | Project Section 6; Guide Section 11 | 1+2 | Official contribution table: module ownership/PR authored-reviewed/hours/signatures, signed by both and matching git history | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |
| SUB-15 | Project Section 6; Guide Section 11 | 1+2 | Students inspect/explain generated code, verify results, follow academic AI disclosure rules | NOT STARTED | Final reviewed PDF, screenshots, log, DDRs, signed contribution table and GCR receipt |

## Phase 0 artifact acceptance (distinct from application requirements)

| ID | Requirement | Status | Evidence |
|---|---|---|---|
| P0-A | Audit, ownership, proposed architecture/contracts and roadmap authored | IMPLEMENTED | docs/ENVIRONMENT_AUDIT.md; ARCHITECTURE.md; schemas/CONTRACTS.md |
| P0-B | Traceability, screenshots, report/log/DDR structure and handoff authored | IMPLEMENTED | This tracker and docs/ |
| P0-C | Genuine foundation checker and PR workflow | VERIFIED | scripts/check_foundation.py; .github/workflows/foundation.yml |
| P0-D | Local verification and sanitized evidence | VERIFIED | docs/evidence/phase0/member1/ |
| P0-E | PR, human Member 2 review and coordinator decisions | VERIFIED | PRs #2/#3 merged; baseline b08e944, coordinator accepted progression |

## P1-M1 scoped acceptance

| ID | Scope | Status | Evidence / limit |
|---|---|---|---|
| P1-SCHEMAS | Canonical Pydantic v2, JSON/TS exports and approved decisions | VERIFIED | 22 schema tests; exported schema check; fa6a2e1 early publication |
| P1-PROFILE | Auth, versioned profile, owned transactional/idempotent runs, actual PG/Redis persistence | VERIFIED | Real PG/Redis tests and actual Compose browser auth/profile checks; later cache/history/approval requirements remain |
| P1-GATEWAY | P1 HTTP adapters, auth, validation, rate limits, errors, SSE proxy | IMPLEMENTED | 12 isolated HTTP-contract tests; actual auth/profile through Compose; M3 integration pending |
| P1-UI | Registration/login/profile/validation/status/verdict renderer | VERIFIED | 8 component/stream tests; real auth/profile desktop/mobile screenshots; real verdict display integration pending |
| P1-COMPOSE | Real non-root application images and migration/dev subset | VERIFIED | Actual builds and browser checks; missing M3 correctly unready/unavailable |
| P1-K8S | kind/Calico namespace/storage/policies/workload subset | VERIFIED | 30 valid resources; actual migration, auth/profile/run and policy probes passed; gateway unready until real M3 |
| P1-CI | Genuine stable implemented-scope jobs, existing foundation retained | VERIFIED | All 10 actual PR checks passed on 68b6075; initial failures/corrections recorded |
| P1-INTEGRATION | Real M3/M11/M13 wiring and full validation | BLOCKED | Requires both reviewed implementation PRs merged and separate human authorization; not executed |

## Superseding Phase1 completion acceptance — 5 December2026

| ID | Scoped acceptance | Status | Actual evidence |
|---|---|---|---|
| P1-M11-COMPLETE | Gates/presets/confidence/thresholds/floors/14 scenarios/challenge/what-if/trusted config/auth | VERIFIED | 56 adapter cases +56 new verdict cases; real canonical M11 HTTP; official70.5 BORDERLINE |
| P1-RUBRICS-36 | Six versioned feature/evidence/output definitions and36 illustrative examples | VERIFIED | Each structured example validated, no collected-data claim |
| P1-M3-COMPLETE | Canonical HTTP, persistent state/idempotency/terminal protection/retries/failure/SSE/recovery | VERIFIED |8 isolated cases +actual native outage/restart/gap/abandoned tests; Compose/K8s |
| P1-M13-COMPLETE | Canonical durable concurrent dedup traces/metrics/auth/storage readiness | VERIFIED |4 storage cases (40threads/4processes), process restart +actual deployment persistence |
| P1-INTEGRATION-COMPLETE | Real auth/profile/validation/M11 IE/run+verdict+trace/SSE/ownership/restarts | VERIFIED | native-results.json, compose-results.json, kubernetes-results.json; no production doubles |
| P1-QUALITY-COMPLETE | Repository scopes,184 backend tests,8 UI tests, lint/types/schema/foundation/manifests | VERIFIED | actual discovery,36 production type sources,39 strict valid manifests; online CI recorded in handoff |
| P1-PLATFORM-COMPLETE | Six non-root images and actual Phase1 Compose/kind/default-deny subset | VERIFIED | health/startup results, eight Ready pods, PVCs, denied lateral/external calls, measured counters |
| P1-HUMAN-ACCEPTANCE | Peer review/merge and coordinator acceptance of successor | IN PROGRESS | Pending human; no self approval/merge |

Earlier P1-INTEGRATION BLOCKED is historical and superseded by explicit takeover authorization
and actual integration above. Full-project U1/U3/U5/U6 and modules remain incomplete where they
include later retrieval/scoring/clarification/budget/Discover requirements. No rubric example,
test fixture or Phase1 abstention is evidence of a collected corpus, fine-tuned model or final
semester-project acceptance. All future/report/submission requirements remain tracked above.
