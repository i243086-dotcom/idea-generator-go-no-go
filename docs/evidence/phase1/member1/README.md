# P1-M1 evidence index

Only actual sanitized output and real screenshots belong here. Test fixtures under tests/schemas are explicitly synthetic and are not collected evidence or real engine results. This directory is excluded from Docker build contexts.

- schema-tests.txt: early canonical schema test result.
- python-tests.txt: full implemented-scope suite using real PostgreSQL/Redis plus isolated gateway/schema tests.
- kind-create.txt, calico-install.txt: actual cluster creation/CNI installation output (initial readiness wait before CNI is documented).
- screenshots/: actual Edge captures from live Compose UI, no network doubles; credentials absent.
- AI_USAGE_LOG.md: actual Member 1 assistance and changes using official columns.
- installed-tools.txt: actual Python/Node/npm/kind/kubectl/Docker/Compose/Git/gh versions and disk snapshots.
- browser-smoke.txt: actual Edge registration/profile/availability-error result (no mocked HTTP).
- compose-subset.txt and k8s-subset.txt: actual container/pod/PVC/Job states, including intentionally unready gateway and preserved failed initial migration.
- k8s-profile-smoke.txt: real internal HTTP auth/profile/run/idempotency/ownership/cancellation smoke.
- networkpolicy.txt: actual allowed internal and timeout-denied lateral/external requests; final M5 positive comparison pending.
- k8s-server-validation.txt: actual API server dry-run.
- k8s-resources.json, docker-resources.txt and RESOURCE_NOTES.md: measured counters, original budgets and measured memory request adjustments; no full load claim.
- github-ci.json: all-green actual run on tested implementation 68b6075; github-ci-initial-failure.json preserves genuine CI failures. github-pr.json is the draft snapshot before final publication.
- docs/evidence/screenshots/04-actions-green.png and 05-actions-failing.png: actual public run captures, inspected visually.

Read AI_COORDINATION/handoffs/P1-M1.md for exact scope, commands, failures and pending real integration. No M3/M11/M13 wiring, complete validation or entire-system deployment is claimed. Final release/deployment image tags and tested commit are recorded separately from later documentation commits.
