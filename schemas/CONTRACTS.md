# Shared JSON and API contracts

Review state: Phase 1 v1 approved in local coordinator decisions, summarized in AI_COORDINATION/PHASE1_DECISIONS.md. Canonical models and JSON export cover the P1 subset; future Guide capabilities remain required. The P1 section below supersedes historical proposals in the inventory. Source: Guide Sections 2 and 3. Member 1 maintains this specification; Member 2 reviews producer/consumer compatibility. Pydantic definitions and generated JSON Schemas will be implemented once, versioned here, and validated at every boundary after approval. All minimum fields below are retained. No sample is claimed as actual evidence.

## Common conventions proposed for review

JSON over HTTP; UTF-8; ISO-8601 UTC timestamps and dates where originals use dates. String ids are opaque. API contract_version proposed as v1; additive optional fields may be compatible, required/semantic changes require version review. Bound scores to 0-5, confidence to 0-1; six named dimensions: demand_pain, competition, differentiation, feasibility, risk, learning. Higher means better. Evidence refs resolve to real stored chunks/cards, not invented URLs. Validate URLs and source permissions through M5.

Gateway authentication proposed bearer tokens with hashed passwords at M2; authorization binds user/idea/run ownership. Never return password hashes or log secrets. Public mutations validate input and propose Idempotency-Key for run/approval/what-if operations; duplicate approval cannot spend twice. Internal authentication mechanism is unresolved. Timeouts and retry policy must be bounded and traced. Proposed error record: {error: {code, message, retryable}, run_id?, request_id}. Expected HTTP status: 400/422 invalid input, 401/403 auth, 404 missing, 409 version/state conflict, 429 limits, 503 dependency unready. Exact limits and pagination defaults await review.

## Guide Section 2 minimum JSON records

| Record; owner/consumers | Required minimum fields and types | Constraints / pending extensions |
|---|---|---|
| Idea card; M6; M4/M6i/M7/M8/M9 | id:string, name:string, summary:string, problem:string, customer:string, niche_tags:string[], stage:string, funding_usd:number or null, source:string, url:string, published_at:date or null, fetched_at:timestamp, text:string | Unknown funding/date remain explicit unknowns; chunks retain card links. Proposed additional card_sources for independent provenance and corpus_version. |
| Student profile; M2; M1/M3/M9/M11 | user_id:string, skills:string[], hours_per_week:number, weeks_available:integer, team_size:integer, compute:laptop/free_gpu/paid, goal:startup/portfolio/course_project, interests:string[] | Nonnegative hours, positive weeks/team size. Add profile_version; total person-hours/team-hours interpretation pending review. |
| Evidence item; M6; M8/M9/M12 | evidence_id:string, card_id:string, quote:string, source:string, url:string, retrieved_at:timestamp | evidence_id identifies chunk (card_id#chunk); quoted text must exist; preserve provenance, freshness, independent-source/platform counts. |
| Dimension score; M9/M10; M11/M12 | dimension:enum, score:number, confidence:number, evidence_ids:string[], features:object of computed features, reason:string, rubric_version:string, model:string | Each numeric score has nonempty verified evidence ids. No evidence means scorer abstains. Proposed separate abstention envelope {dimension, status:abstained, missing_evidence, rubric_version, model}; null-score propagation requires approval. |
| Verdict; M11; M1/M2/M13 | idea_id:string, version:integer, run_id:string, verdict:GO/PIVOT/NO-GO/INSUFFICIENT_EVIDENCE, stability:STABLE/BORDERLINE, score:number, confidence:number, gates:object, weights:object, thresholds:object, scores:DimensionScore[], weakest_dimension:enum, what_would_make_go:object[], sensitivity:object, versions:object | gates: evidence/feasibility/risk/duplicate with pass/fail (unknown handling pending); weights has all six dimensions summing 100; thresholds has T_go/T_no/floor; full-evidence scores has exactly six unique dimensions. what_would_make_go entries: change/new_score/new_verdict. sensitivity: runs/flipped plus proposed perturbation details. versions: engine/rubrics/profile_weights. Abstention requires missing reasons and nullable aggregates proposal; do not fabricate scores. |
| Trace record; M13; all producers | run_id:string, step_id:integer, parent_step:integer or null, agent:string, kind:tool_call/llm_call/decision, tool:string or null, input:JSON or redacted string, output:JSON or redacted string, tokens_in:integer, tokens_out:integer, cost_usd:number, latency_ms:number, retries:integer, model:string or null, cache_hit:boolean, error:object/string or null, ts:timestamp | Nonnegative cost/tokens/latency/retries; proposed contract/model/prompt/rubric/config versions, fallback/approval/injection event attributes. Redact personal inputs, credentials; preserve replay-safe tool results. |

## Persistence relationships (Guide Section 2 diagram)

M2: users(id,email,hash,created_at), profiles(user_id,skills,hours,team,goal), ideas(id,user_id,title,source own/generated), idea_versions(idea_id,version,text,created_at), verdicts(version_id,verdict,score,confidence), dimension_scores(verdict_id,dimension,score,confidence,evidence), approvals(run_id,action,decision), traces_index(run_id,cost,latency,status), conversations(idea_id,turns). Profiles add minimum JSON profile fields and versions. M6: cards(id,name,one_liner/summary,problem,customer,niche), card_sources(card_id,platform,url,fetched_at), vector chunks(chunk_id,card_id,embedding,date), ingestion_runs(run_id,source,added,dropped). M7: niches(id,name,size,trend_slope), niche_stats(niche_id,month,launches,mentions). one_liner/summary naming must be mapped explicitly. Redis only caches with TTL. Files/volumes: traces/*.jsonl, versioned prompts/rubrics, eval/results/*.json. Propose migration ownership per logical schema; no direct cross-service writes.

## Public capabilities (all entered through M1)

| ID | Endpoint | Proposed request -> response | Authority / state |
|---|---|---|---|
| API-01 | POST /auth/register | email,password -> user_id and safe account status | M1 -> M2; unique email, hash at rest |
| API-02 | POST /auth/login | email,password -> access_token, token_type, expiry | M1 -> M2; rate limited |
| API-03 | GET /profile | authenticated user -> StudentProfile + profile_version | M2 |
| API-04 | PUT /profile | StudentProfile editable fields + expected version -> updated profile/version | M2; invalidate versioned caches |
| API-05 | POST /discover | profile version, optional niche/preferences -> run_id | M3; proposed HTTP 202 |
| API-06 | POST /validate | own/generated idea, profile version -> run_id, idea_id/version | M3; proposed HTTP 202 |
| API-07 | GET /runs/{id} | run id -> state, result or missing evidence/approval/clarification | M3 plus M2 persistence |
| API-08 | GET /runs/{id}/events | run id, optional last event id -> SSE | M3/M13; proposed id,event,data envelope; no credentials in URL |
| API-09 | POST /runs/{id}/answer | question_id, answer, expected state -> resumed run state | M3; only result-changing questions |
| API-10 | POST /runs/{id}/approve | action_id, approved:boolean, displayed cost/cap version -> decision/run state | M12/M3; bind to pending action, persisted by M2 |
| API-11 | POST /ideas/{id}/challenge | version, claim/evidence ids -> recheck run_id | M8/M12/M11; supported objections only |
| API-12 | POST /ideas/{id}/whatif | base version, change -> new version, run_id | M3/M11/M2; original immutable |
| API-13 | GET /ideas | authenticated user, cursor/limit -> ideas,next_cursor | M2 |
| API-14 | GET /ideas/{id}/versions | idea id -> ordered versions/verdicts | M2; owner authorized |
| API-15 | GET /compare | two idea/version ids -> six-dimension comparison | M2; compatible version context displayed |
| API-16 | GET /metrics | internal/authorized scrape -> Prometheus or JSON metrics | M1 aggregates own metrics; avoid public personal/run secrets |

Run-state proposal: queued, running, awaiting_answer, awaiting_approval, completed, failed, cancelled. Abstention is a completed result with INSUFFICIENT_EVIDENCE, distinct from infrastructure failure. SSE events: agent_started, tool_call, spend_updated, cache_hit, question, approval_required, verdict_ready, error, done; ordering/reconnection/redaction require review.

## Internal capabilities

| ID | Endpoint | Proposed request -> response | Controls |
|---|---|---|---|
| API-17 | M5 POST /fetch and /hosted/generate | named source fetch or approved `m10-fallback-proposal-v1` hosted request (run_id, messages, max 768 output tokens) -> sanitized source data or model text with measured/nullable usage | allow-list, redirects, robots, cache, free-tier gate, run/global budgets; M5 alone has external egress |
| API-18 | M6 POST /search | query, top_k, date/source/niche filters, corpus version -> ranked EvidenceItem[], freshness, coverage | hybrid/rerank; validated citation ids |
| API-19 | M10 POST /score | rubric/version, idea, profile context, evidence, computed features, dimension -> DimensionScore or abstention | validate, retry once, M5 hosted fallback, trace |
| API-20 | M11 POST /verdict | idea/version/run, six scores, profile, gate facts, config/version -> Verdict | deterministic engine only |
| API-21 | M11 POST /whatif | same versioned input, proposed change or search constraints -> minimal changes and recomputed verdict | no invented model rescoring; applying semantic edits delegates actual re-run to M3 |
| API-22 | M12 POST /check | claims with evidence ids, run context -> supported/unsupported per claim, reasons, accepted objections | fetched text untrusted; approval rail |
| API-23 | M13 POST /trace | TraceRecord -> accepted step id | append, dedupe proposed by run/step id |
| API-24 | M13 GET /runs/{id}/trace | run id -> trace records, cursor | authorized, redacted |
| API-25 | Every long-running service GET /health | no secrets -> process status | liveness only |
| API-26 | Every long-running service GET /ready | no secrets -> readiness or 503 | dependency/model availability |

Internal M2 CRUD, M3 run/approval control, M7 analysis, M8 debate and M9 validation APIs still need explicit schemas before their tasks. This specification covers the Guide's minimum capabilities and does not claim to complete those extra APIs. All changes require central review before consumers lock semantics.

## Approved Phase 1 v1 wire contract

Canonical Python exports: schemas/__init__.py and schemas/models.py; generated JSON: schemas/json/. Reproduce with `python -m scripts.export_schemas`; verify with `--check`. ProfileUpdate forbids user_id and requires expected_version (0 creates); StudentProfile includes user_id/profile_version. Numeric score and abstention form status-discriminated DimensionResult; exactly six unique results required. Numeric evidence IDs must resolve to provided GateFacts.evidence; actual stored quote/provenance verification is later M6's responsibility. Test fixtures under tests/schemas/fixtures are explicitly synthetic and are not corpus evidence. Unknown values are null, never fabricated zero scores. All unknown fields are rejected; timestamps require timezone and normalize UTC.

EngineConfig uses six named weights summing 100, Thresholds(T_go,T_no,floor), minimum_confidence, engine_version, rubric_set_version and profile_weights_version. VerdictResult preserves Guide minimum fields plus gate_reasons, missing_evidence and reason. Every gate is pass/fail/unknown. Incomplete scores require null aggregates/stability and zero sensitivity runs. Sensitivity scenarios use named structured records as exported; what-if suggestions explicitly identify hypothetical changes. TraceRecord has the Guide fields with optional versions/fallback/approval; unmeasured cost may be null. RunRecord stores immutable profile snapshot, idea/version/run IDs, state/result/error and timestamps. Public ValidateInput accepts only idea_text,title?,profile_version. InternalValidateInput/RunCreateRequest additionally require trusted user_id. RunPatch carries expected_state,state,result?,error?; completed requires result, failed requires error. Errors use ErrorResponse(error={code,message,retryable}, run_id?, request_id?). RunEvent has id,event,data,ts.

All internal routes require X-Internal-Token. M1 checks public bearer access using POST /internal/auth/verify before forwarding a trusted user_id. Internal token comparison is constant-time; never put it in browser configuration or logs. Every service has GET /health and GET /ready. URL environment variables: PROFILE_URL, ORCHESTRATOR_URL, VERDICT_URL, AGENTOPS_URL. UI uses same-origin /api proxy; no localhost in built browser bundle.

| Implementer | Route | Input -> response / semantics |
|---|---|---|
| Profile (M1 member) | POST /internal/auth/register | Credentials -> UserResponse {user_id}; 201, duplicate 409 |
| Profile | POST /internal/auth/login | Credentials -> LoginResponse {access_token,token_type,expires_in}; bad credentials 401 |
| Profile | POST /internal/auth/verify | VerifyRequest {access_token} -> UserResponse; expired/invalid 401 |
| Profile | GET /internal/profiles/{user_id} | StudentProfile, or 404 |
| Profile | PUT /internal/profiles/{user_id} | ProfileUpdate -> StudentProfile, stale expected_version 409 |
| Profile | POST /internal/runs | RunCreateRequest + Idempotency-Key -> RunRecord; 201 new, 200 replay; same user/key with different payload 409; atomic idea/version/profile snapshot/run |
| Profile | GET /internal/runs/{run_id}?user_id=... | RunRecord; cross-user requests indistinguishable from missing (404) |
| Profile | PATCH /internal/runs/{run_id}?user_id=... | RunPatch -> RunRecord; transactional expected-state check and verdict/dimension persistence; terminal results immutable |
| Orchestrator (Member 2) | POST /internal/validate | InternalValidateInput + Idempotency-Key -> RunStart (202); no duplicate scheduling |
| Orchestrator | GET /internal/runs/{run_id}?user_id=... | persisted RunRecord |
| Orchestrator | GET /internal/runs/{run_id}/events?user_id=... | ordered SSE IDs, Last-Event-ID; failed vs completed terminal events |
| Verdict (Member 2) | POST /verdict, POST /whatif | canonical VerdictRequest -> VerdictResult / hypothetical suggestions; trusted local config |
| AgentOps (Member 2) | POST /trace | TraceRecord -> {run_id,step_id}; durable deduplicated records |
| AgentOps | GET /runs/{id}/trace, GET /metrics | {records,next_cursor} / redacted counts and timings |
| Gateway | POST /auth/register, POST /auth/login | corresponding profile auth, internal prefix removed |
| Gateway | GET /profile, PUT /profile | bearer verified user; body cannot replace identity |
| Gateway | POST /validate | ValidateInput + Idempotency-Key -> RunStart (202), real M3 call |
| Gateway | GET /runs/{id}, GET /runs/{id}/events | authenticated real M3 status/SSE; ownership and Last-Event-ID preserved |
| Gateway | GET /metrics | own bounded request/error/rate-limit counters; no user or token data |

Known transition graph for M2 persistence: queued -> running/failed/cancelled; running -> awaiting_answer/awaiting_approval/completed/failed/cancelled; awaiting states -> running/failed/cancelled. Terminal records cannot change. Same expected state is not an authorization to write an arbitrary next state. Conflicting run/result identities or owner/profile version return errors. Internal shared-token callers are trusted as classroom services; distinct workload identities remain a production limitation.

P1 authentication uses short-lived bearer sessions; implementation details and expiry are documented with profile service. Password material and internal secrets come from env/Secrets. Retries are not automatic for unsafe mutations without an idempotency key. SSE uses authenticated fetch in the browser, never a token query parameter. Resource bounds and service timeouts are explicit implementation settings.

All Guide capabilities outside this P1 table (Discover, challenge/what-if UI/history/compare, M5/M6/M10 etc.) remain required later. No competing M7/M8/M9 interfaces are introduced.

### Centralized Phase 1 completion extension

The coordinator authorized Member 1 to finish and integrate the handed-over Member 2 services on
feat/p1-completion, preserving c458b1050b3fa3515cbd72671c2a5529145afda1 and its authorship.
The original member ownership labels above identify contribution origins, not a current edit restriction.

`GET /internal/recovery/runs?cursor=<run_id>&limit=100` is M2's internal-authenticated recovery
capability. It returns canonical `RecoveryRunPage` (`records: RunRecord[]`, `next_cursor: OpaqueID|null`),
containing queued/running runs ordered by ID. Limit is 1–100 and cursor is exclusive. It is not
exposed by the gateway; only the trusted supervisor uses it to reconcile application state.
No new authoritative application database or Redis records are introduced.

M3 persists checkpoints/events in its operational journal and checks M2 ownership before SSE.
`Last-Event-ID` must be a nonnegative decimal cursor; invalid input is 422. Terminal runs replay
without scheduling another decision. Infrastructure errors persist a failed record and an error
trace outbox. `/ready` checks storage, authentication/configuration and all three dependencies;
`/health` checks the process. M13 storage corruption/unwritable storage yields readiness 503.
Trace POST deduplicates identical run/step content; conflicting content returns 409. Canonical JSON
serialization and nested credential redaction precede durable append. Optional timing metrics use
`GET /metrics?include_timing=true`; they report measured decision latency and retries.

M11 HTTP requests must match the trusted goal-selected config loaded from `ENGINE_CONFIG_PATH`
(default config/engine-v1.json); mismatches return 409. No production legacy verdict endpoint exists.
The compatibility domain classes remain only for preserved tests. Unknown/missing scores remain
abstentions; M11 alone determines the thin workflow's INSUFFICIENT_EVIDENCE result. What-if is a
hypothetical score-change calculation, not a claim of new evidence or actual model rescoring.
See decisions 004/005 and the completion handoff for persistence and single-node limitations.

## Implemented Phase2 additive contracts

Canonical definitions: schemas/data.py, re-exported schemas/__init__.py, generated schemas/json.
See P2_RETRIEVAL.md. Authenticated M5 POST/fetch uses named connector operations only; no unrestricted URL.
M4 POST/scout -> ScoutResult. M6 POST/ingest -> IngestionRun, POST/search -> SearchResponse,
GET/stats -> CorpusStats, GET/internal/inventory -> CorpusInventory, GET/internal/cards paginated,
POST/internal/niches -> version-checked NicheIndexRequest. M7 GET/niches -> TrendResponse.
M3 GET/internal/runs/{id}/evidence checks M2 ownership and returns its durable SearchResponse;
M1 GET/runs/{id}/evidence verifies browser authentication and forwards trusted user identity internally.
RedisTTL300 version-aware keys are not authoritative. Public evidence is actual stored untrusted text;
retrieval scores are never scoring-dimension values. All six Phase2 dimensions legitimately abstain.
