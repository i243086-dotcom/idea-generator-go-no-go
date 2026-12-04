# Proposed shared JSON and API contracts

Review state: PROPOSED, not implemented or approved. Source: Guide Sections 2 and 3. Member 1 maintains this specification; Member 2 reviews producer/consumer compatibility. Pydantic definitions and generated JSON Schemas will be implemented once, versioned here, and validated at every boundary after approval. All minimum fields below are retained. No sample is claimed as actual evidence.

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
| API-17 | M5 POST /fetch | connector/source, URL or allowed hosted-model action, run_id, budget grant -> sanitized content/provenance or structured denial/error | allow-list, redirects, robots, cache, source rates, budgets; hosted request shape needs approval |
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
