# Screenshot tracker

Phase 3B completion, 6 December: SS13–SS16 were captured from a real local Edge session
with hosted scoring disabled for the disposable test account. They show actual corpus
evidence, six honest abstentions, a citation challenge and persisted version comparison.
The separate approval frame shows a real approved zero-card search; it does not claim
new ingestion or numerical scoring.

Source: every bullet of Project.md Section 6. Phase 0 captures were pending. Phase 1 uses actual headless installed Edge where supported; CAPTURED rows give their exact path, overriding the default destination. Remaining PENDING rows require real capture. A human must open the screen below, use Windows Snipping Tool (Win+Shift+S), crop credentials/private details, save the exact filename under `docs/evidence/screenshots/`, and add the listed one-line caption. Capture only actual behavior; failing runs must be real. P0 may capture only current GitHub foundation artifacts; other screens await later authorized work.

| ID | Owner member | Status | Filename (destination above) | Screen / exact instruction | One-line caption |
|---|---|---|---|---|---|
| SS-01 | 1 | PENDING | 01-protected-main.png | GitHub Settings > Branches > main rule; show review, no bypass and required check | Protected main requires review and checks. |
| SS-02 | 1 | PENDING | 02-required-checks-pr.png | P0-M1 GitHub PR Checks after actual workflow finishes | Foundation PR with required check result. |
| SS-03 | 1+2 | PENDING | 03-merge-conflict-pr.png | Future deliberate conflict PR, resolved diff and conversation | A deliberate merge conflict resolved in a PR. |
| SS-04 | 1 | CAPTURED | 04-actions-green.png | Actions > actual successful run > jobs | Successful GitHub Actions run. |
| SS-05 | 1 | CAPTURED | 05-actions-failing.png | Actions > actual failed run > failing step | Real failing GitHub Actions check. |
| SS-06 | 1 | PENDING | 06-jenkins-green.png | Jenkins actual successful build stage view | Successful Jenkins delivery pipeline. |
| SS-07 | 1 | PENDING | 07-jenkins-failing.png | Jenkins actual failed build and error | Jenkins stops on a real failed stage. |
| SS-08 | 1 | PENDING | 08-pods-running.png | Terminal: kubectl get pods -n idea-validator | All required workload pods running. |
| SS-09 | 1 | PENDING | 09-rollout.png | Terminal: kubectl rollout status deploy/gateway -n idea-validator | A real image rollout completes. |
| SS-10 | 1 | PENDING | 10-rollback.png | Terminal: kubectl rollout undo then status for gateway | A real deployment rollback completes. |
| SS-11 | 1 | PENDING | 11-networkpolicy.png | Terminal: same external request denied in non-M5 pod and allowed in M5 | NetworkPolicy restricts internet egress to M5. |
| SS-12 | 1 | CAPTURED | docs/evidence/phase1/member1/screenshots/02-saved-profile-desktop.png | Actual Edge capture of Compose UI after real registration and profile update to v2; mobile companion in phase1 screenshot directory | Student profile persisted and editable through real gateway/profile/PostgreSQL. |
| SS-13 | 1 | CAPTURED | docs/evidence/phase3/member1/screenshots/13-ui-discover.png | Running UI actual Discover result list | Discover ranks a proposal with source-linked evidence. |
| SS-14 | 1+2 | CAPTURED | docs/evidence/phase3/member1/screenshots/14-ui-verdict.png | Running UI actual verdict card with six abstentions, gates and evidence | M11 explains insufficient evidence without invented scores. |
| SS-15 | 1+2 | CAPTURED | docs/evidence/phase3/member1/screenshots/15-ui-challenge.png | Running UI actual claim challenge result | M12 reports a supported source quote. |
| SS-16 | 1+2 | CAPTURED | docs/evidence/phase3/member1/screenshots/16-ui-whatif-v2.png | Running UI version 2 after applying an idea change | Applied what-if persists version 2 and compares six dimensions. |
| SS-17 | 1+2 | CAPTURED | docs/evidence/phase2/member1/screenshots/actual-retrieval-desktop.png | Actual updated Edge workflow with real citations, source-record date label, M11 insufficient-evidence result and six abstentions; mobile companion beside it | Missing scoring is explicit while real source citations remain visible. |
| SS-18 | 2 | PENDING | 18-trace.png | Actual completed run trace viewer | Trace links agent and tool steps under one run. |
| SS-19 | 2 | PENDING | 19-dashboard.png | Running AgenticOps dashboard populated with actual metrics | Dashboard shows measured agent operations. |
| SS-20 | 2 | PENDING | 20-drift-report.png | Actual post-ingestion drift report | Drift report measures freshness, coverage and verdict shift. |
| SS-21 | 1 | PENDING | 21-retrieval-result.png | Actual approved full-corpus evaluation output on >=20 human-authored/verified queries; provisional AI table cannot satisfy this frame | Human-verified measured hybrid retrieval evaluation. |
| SS-22 | 2 | PENDING | 22-finetuning-comparison.png | Actual held-out base/fine-tuned/hosted comparison output | Measured scoring model comparison. |

## Genuine Phase 0 GitHub backlog now available

PR #2 (merged): https://github.com/i243086-dotcom/idea-generator-go-no-go/pull/2 . PR #3 (merged): https://github.com/i243086-dotcom/idea-generator-go-no-go/pull/3 . Green foundation run: https://github.com/i243086-dotcom/idea-generator-go-no-go/actions/runs/47320599208 . These are existing evidence to capture, not claims that screenshots are already saved. Human: open each page and use Win+Shift+S; save SS-02 as docs/evidence/screenshots/02-required-checks-pr.png only after required checks are configured, and SS-04 as 04-actions-green.png with captions from the table. For SS-01, administrator opens Settings > Branches > main and captures actual review/check/no-bypass settings after adding required checks. No failing run or deliberate conflict is invented.

Additional actual P1 images: phase1/member1/screenshots/01-registration-login.png, 03-saved-profile-mobile.png and 04-unavailable-orchestrator.png, relative to docs/evidence/. Captions: initial real registration/login screen; saved profile v2 at mobile viewport; actual missing-orchestrator infrastructure error, without a fabricated verdict. These do not satisfy Discover, complete verdict/IE/challenge/what-if or all-pods screenshots.

SS-04 and SS-05 now captured from actual public P1 Actions runs 47364947686 (success) and 47364240617 (failure), saved at their table destinations. Captures were inspected; no login, simulated status or private credentials were used. SS-01/SS-02 remain pending required-check configuration; deliberate conflict/Jenkins/full workload/model evidence remains pending.

## Genuine Phase1 completion captures — 5 December2026

| Evidence | Status | Owner | Filename | One-line caption |
|---|---|---|---|---|
| Thin Validate/IE card and six missing-evidence dimensions | CAPTURED | Member1 | evidence/phase1/member1/completion/screenshots/actual-validate-desktop.png | Real Compose UI result from M11, persisted run and four live SSE events; no scorer/corpus yet. |
| Responsive same actual result | CAPTURED | Member1 | evidence/phase1/member1/completion/screenshots/actual-validate-mobile.png | Real mobile-width Phase1 validation, six abstentions and missing evidence. |

These captures do not satisfy future Discover/scored verdict/model/advanced Ops screenshots.
For deployment evidence: open a terminal, select kind-idea-p1, run `kubectl -n idea-validator get
pods,pvc,networkpolicy`, capture the actual Ready workloads/policies to
evidence/phase1/member1/completion/screenshots/kubernetes-phase1-ready.png, caption “Actual Phase1
eight-pod subset with durable volumes/default-deny policies.” Never show Secrets or .env.
For successor CI: open its actual successful Actions run after it finishes and capture the checks
to screenshots/successor-actions.png, caption “Expanded six-service Phase1 CI at the recorded SHA.”
No terminal/CI screenshot is claimed until actually captured.

CAPTURED and visually inspected: completion/screenshots/successor-actions.png, actual successful public run47409970866 at a1ae518, six-image matrix and aggregate visible. This supersedes the pending CI capture instruction above; authenticated settings/terminal captures remain human actions where listed.

Phase2 actual screenshot capture: services/ui/scripts/smoke-phase2.mjs. SS08/09/11 human: open terminal in repo,
run kubectl --context kind-idea-p1 -n idea-validator get pods,jobs; rollout status deployment/gateway; and
python docs/evidence/phase2/member1/reproduce_networkpolicy.py respectively. Save docs/evidence/screenshots/
08-pods-running.png,09-rollout.png,11-networkpolicy.png using captions above. Include actual failures/history
honestly; no simulated terminal images. SS21 awaits real human-verified >=20query metric output.

## Human-supplied captures inspected on 6 December 2026

| Filename in `docs/evidence/screenshots/` | Status | Caption and limit |
|---|---|---|
| `01-protected-main.png` | CAPTURED | Actual main protection page shows a required review, stale approval dismissal, mandatory checks and up-to-date branches. |
| `08-pods-running.png` | CAPTURED, inspected | Actual prior deployment pod/job listing shows visible Ready project pods and completed migration jobs; does not prove Phase 3 readiness. |
| `09-rollout.png.png` | CAPTURED, content review pending | Human-supplied rollout screen; filename retained exactly to preserve original evidence. |
| `11-networkpolicy.png` | CAPTURED, content review pending | Human-supplied NetworkPolicy screen; no Phase 3 enforcement claim. |

## Phase 3B local captures — 6 December 2026

| Filename | Status | One-line caption |
|---|---|---|
| `docs/evidence/phase3/member1/screenshots/approval-ui.png` | CAPTURED | A student approved one bounded GitHub batch; the real request found zero new cards and preserved kb-v50. |

All five Phase 3B frames came from `services/ui/scripts/capture-phase3b*.mjs` using the
running Compose app and disposable test accounts. The displayed M11 verdict remains
`INSUFFICIENT_EVIDENCE`; none is proof of a numeric M10 score or a fine-tuned model.
