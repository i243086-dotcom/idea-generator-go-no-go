# Screenshot tracker

Source: every bullet of Project.md Section 6. All screenshots are PENDING; no screenshot tool is available in this local toolset. A human must open the screen below, use Windows Snipping Tool (Win+Shift+S), crop credentials/private details, save the exact filename under `docs/evidence/screenshots/`, and add the listed one-line caption. Capture only actual behavior; failing runs must be real. P0 may capture only current GitHub foundation artifacts; other screens await later authorized work.

| ID | Owner member | Status | Filename (destination above) | Screen / exact instruction | One-line caption |
|---|---|---|---|---|---|
| SS-01 | 1 | PENDING | 01-protected-main.png | GitHub Settings > Branches > main rule; show review, no bypass and required check | Protected main requires review and checks. |
| SS-02 | 1 | PENDING | 02-required-checks-pr.png | P0-M1 GitHub PR Checks after actual workflow finishes | Foundation PR with required check result. |
| SS-03 | 1+2 | PENDING | 03-merge-conflict-pr.png | Future deliberate conflict PR, resolved diff and conversation | A deliberate merge conflict resolved in a PR. |
| SS-04 | 1 | PENDING | 04-actions-green.png | Actions > actual successful run > jobs | Successful GitHub Actions run. |
| SS-05 | 1 | PENDING | 05-actions-failing.png | Actions > actual failed run > failing step | Real failing GitHub Actions check. |
| SS-06 | 1 | PENDING | 06-jenkins-green.png | Jenkins actual successful build stage view | Successful Jenkins delivery pipeline. |
| SS-07 | 1 | PENDING | 07-jenkins-failing.png | Jenkins actual failed build and error | Jenkins stops on a real failed stage. |
| SS-08 | 1 | PENDING | 08-pods-running.png | Terminal: kubectl get pods -n idea-validator | All required workload pods running. |
| SS-09 | 1 | PENDING | 09-rollout.png | Terminal: kubectl rollout status deploy/gateway -n idea-validator | A real image rollout completes. |
| SS-10 | 1 | PENDING | 10-rollback.png | Terminal: kubectl rollout undo then status for gateway | A real deployment rollback completes. |
| SS-11 | 1 | PENDING | 11-networkpolicy.png | Terminal: same external request denied in non-M5 pod and allowed in M5 | NetworkPolicy restricts internet egress to M5. |
| SS-12 | 1 | PENDING | 12-ui-profile.png | Running UI authenticated editable profile | Student profile persisted and editable. |
| SS-13 | 1 | PENDING | 13-ui-discover.png | Running UI actual Discover result list | Discover returns ranked evidence-backed ideas. |
| SS-14 | 1+2 | PENDING | 14-ui-verdict.png | Running UI actual verdict card with six scores/gates/evidence | Verdict card exposes evidence and deterministic scoring. |
| SS-15 | 1+2 | PENDING | 15-ui-challenge.png | Running UI actual claim challenge result | Critic rechecks a challenged claim. |
| SS-16 | 1+2 | PENDING | 16-ui-whatif-v2.png | Running UI version 2 after applying actual what-if change | Applied what-if produces a recomputed version 2. |
| SS-17 | 1+2 | PENDING | 17-ui-insufficient-evidence.png | Running UI actual thin-evidence abstention | Abstention explains missing evidence. |
| SS-18 | 2 | PENDING | 18-trace.png | Actual completed run trace viewer | Trace links agent and tool steps under one run. |
| SS-19 | 2 | PENDING | 19-dashboard.png | Running AgenticOps dashboard populated with actual metrics | Dashboard shows measured agent operations. |
| SS-20 | 2 | PENDING | 20-drift-report.png | Actual post-ingestion drift report | Drift report measures freshness, coverage and verdict shift. |
| SS-21 | 1 | PENDING | 21-retrieval-result.png | Actual retrieval evaluation output on >=20 labelled queries | Measured hybrid retrieval evaluation. |
| SS-22 | 2 | PENDING | 22-finetuning-comparison.png | Actual held-out base/fine-tuned/hosted comparison output | Measured scoring model comparison. |
