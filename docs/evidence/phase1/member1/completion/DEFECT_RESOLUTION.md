# Historical independent findings → current correction

Historical IDs refer to private review at a3e88e7. Member 2 corrected several defects before the
c458b10 handover; takeover retained those working changes. Baseline and final results are separate.

| Finding | Corrected behavior / preserved contribution | Verification |
|---|---|---|
| C1 canonical conversion | Explicit canonical dictionary conversion; complete response validation | Adapter HTTP test; real native/Compose/K8s run creation |
| C2 trace serialization/concurrency | Canonical JSON, locked read/dedupe/write, fsync, conflict409, corruption503 | 40-thread and 4-process writes; fresh-interpreter and deployed restart persistence |
| C3 images cannot start | Root pinned dependencies, schemas/common/config copied, non-root writable data volumes | Six builds/startup health200; all deployed services Ready |
| C4 authentication | Configured >=32-character token, constant-time comparison; legacy route removed | Missing/wrong/configured auth tests; native ownership/auth requests; no browser internal token |
| C5 SSE ownership | M2 owned lookup precedes durable event stream | Isolated denial; actual native/Compose/K8s cross-user404 |
| M1 gates | Evidence precedence, known failure before score completeness, differentiation>=3 exception, unknown handling | Original/adapted gates; boundary/regression cases |
| M2 sensitivity | Preserve Member 2 fourteen scenarios; verify proportional redistribution/ties/clamping/extreme inputs | 56 new verdict cases; official70.5/BORDERLINE case |
| M3 what-if/challenge | Exact minimum-change/tie objective, hypothetical label; accepted objection evidence/caps/dedup across batches/version | Brute-force reference comparisons; challenge regression tests |
| M4 goal/config | Trusted shared versioned JSON, three presets, runtime/ConfigMap mounts, HTTP409 conflicts | Canonical endpoint/config tests; actual startup goal selection |
| M5 replay/recovery | Durable journal/events/outbox, single supervisor, paginated M2 recovery, explicit abandoned failure | Unit recovery; actual process restarts with queued gap and abandoned running records; deployed replay |
| M6 failures/retries/readiness | Safe retries only; reconcile uncertain transitions; persistent failure/trace retry; canonical errors/cursors; real dependency readiness | Timeout/lost-ack tests; actual M11 outage→failed; all dependency/storage readiness and restart checks |
| M7 rubrics | Six versioned substantive definitions +36 illustrative worked examples with structured expected output | Every example validates canonical output/evidence/anchors |
| M8 omitted CI | Retain merged PR8 root discovery/inventories and six-image startup/aggregate checks; add native artifact retention | 184 discovered/pass; Ruff/type inventories; final online CI in handoff |
| Minor explanations/timing | Gate-specific reasons/hours/shortfall; measured latency/retries; successful GO explanation corrected | Verdict tests; real traces include nonzero measured latency |

No real RAG/scoring/model/data/Discover/advanced AgenticOps implementation is claimed. Original
assertions and historical failures remain preserved; adapter scope is documented in ADAPTER.md.
