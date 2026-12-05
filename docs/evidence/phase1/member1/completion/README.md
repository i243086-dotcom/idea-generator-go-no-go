# Phase 1 completion evidence

Measured 5 December 2026, Asia/Karachi. Implementation/deployment image revision: `783ee38`
(full hash in Git history). Later documentation/probe changes do not change application images.
This is the authorized Phase 1 thin workflow, not a completed semester project.

- Backend: 184 passed, zero skipped/failed; test-counts.json lists actual discovery by module.
  Includes 56 adapted independent cases, 56 additional verdict cases, real PG/Redis tests,
  process-concurrent trace writes, durable orchestration tests and one full native HTTP test.
- Ruff passed; strict mypy passed 36 production sources; JSON exports/foundation passed.
- UI: 8 passed; lint/types/build passed. Actual browser workflow passed with no intercepted HTTP.
- Six images built; all health200/non-root; isolated dependency-dependent readiness503 is expected.
  Integrated Compose and Kubernetes readiness/workflow/restart checks separately passed.
- All eight project pods Ready, migration completed. Historical failed p1-dev Jobs are preserved
  from initial Member 1 setup, not failures of this revision. Three PVCs preserve database,
  orchestration and trace state. Strict schema validation: 39 valid, zero errors/skips.
- Calico permitted gateway→profile and the real workflow paths, denied UI→profile and profile→internet.
  M5 positive-egress comparison remains later work. Compose bridge is not egress-policy evidence.
- Cgroup CPU/memory counters and Docker snapshots are actual post-smoke measurements, not load
  capacity or SLO claims. Memory.current/peak are bytes, cpu.stat usage is cumulative microseconds.
  metrics-server/kubectl top/HPA remain later platform work; no metrics were invented.
- Screenshots show the genuine Compose browser INSUFFICIENT_EVIDENCE card, six abstentions and
  missing-evidence reasons on desktop/mobile. They do not show a real scorer or collected corpus.

Private immutable historical review logs and ZIP remain under .runtime and are not published.
The unchanged historical tests currently produce 48 passed/8 failed due to the documented old
harness assumptions; see ADAPTER.md. Historical a3e88e7 results (27/29) remain unchanged.
Handover c458b10 baseline: submitted56 pass, original41/15, Ruff23, mypy50 in3files, three image
builds succeed but startup fails missing email_validator. These are baseline observations, not
the current corrected implementation. Full private command ledgers remain .runtime/p1-completion/.

Reproduction commands: COMMANDS.md. Final PR/latest online CI are recorded in the completion handoff.
Human review is required; no agent approval/merge or Phase 2 work.

Published successor PR10; all15 checks passed at a1ae518 (Actions run47409970866). ci-verified.json and ci-native-results.json come from actual API/artifact readback. Actual green run screenshot is screenshots/successor-actions.png. Later documentation-tip checks are verified separately before the final response.

Post-shutdown continuation,5 December2026: preserved the existing dirty documentation/evidence
checkpoint and PR10. Started installed Docker Desktop29.9.2, restored existing Compose services
with IMAGE_TAG783ee38, and allowed the preserved kind cluster to recover. All8 Compose services
healthy and all8 running project pods Ready. No database, volume, cluster or unrelated container
was deleted/reset. Repeated actual Compose/Kubernetes workflow+ownership+restart/replay probes
passed (post-shutdown-*.json); application code unchanged, so prior full suite/build results retained.
Fixed shareable evidence UTF8/LF encoding after Windows redirection; original outputs untouched.
Foundation/local originals/whitespace checks passed. Latest documentation-tip CI is verified before
the final response; human Member2 review/merge remains required. No Phase2.
