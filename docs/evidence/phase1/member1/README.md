# P1-M1 evidence index

Only actual sanitized output and real screenshots belong here. Test fixtures under tests/schemas are explicitly synthetic and are not collected evidence or real engine results. This directory is excluded from Docker build contexts.

- schema-tests.txt: early canonical schema test result.
- python-tests.txt: full implemented-scope suite using real PostgreSQL/Redis plus isolated gateway/schema tests.
- kind-create.txt, calico-install.txt: actual cluster creation/CNI installation output (initial readiness wait before CNI is documented).
- screenshots/: actual Edge captures from live Compose UI, no network doubles; credentials absent.
- AI_USAGE_LOG.md: actual Member 1 assistance and changes using official columns.
- Additional final verification, platform and CI outputs are indexed here when collected.

Read AI_COORDINATION/handoffs/P1-M1.md for exact scope, commands, failures and pending real integration. No M3/M11/M13 wiring, complete validation or entire-system deployment is claimed. Final release/deployment image tags and tested commit are recorded separately from later documentation commits.
