# Project operations

Use the project Python3.12 virtual environment from repository root. Existing data/volumes are preserved.

- ci_scope inventory/lint/types: automatic repository-wide implementation/test/image inventory.
- check_foundation.py [--local-requirements], export_schemas --check, check_manifests: genuine shared checks.
- init_dev_env.py and init_p2_env.py: generate only missing local ignored configuration, never print secrets.
- prepare_rag_models.py: explicit pinned licensed model import/build step; runtime never downloads models.
- deploy_p2.py --tag <tested-sha>: apply additive authenticated Phase2 resources to existing kind-idea-p1.
- verify_phase2_runtime.py --mode compose|kubernetes --output <ignored-output.json>: actual account/profile,
  evidence/M11/traces/SSE/ownership/idempotency and restart persistence. Creates clearly synthetic test accounts;
  restarts only authorized project services. No data deletion. Existing verify_phase1_runtime.py is historical.
- retrieval_adapter.py: canonical live four-mode adapter for independently owned eval/retrieval harness.
- ci_docker_smoke.py: actual isolated image startup/non-root health. Dependency readiness503 is not integrated readiness.

Actual NetworkPolicy/role reproduction: python docs/evidence/phase2/member1/reproduce_networkpolicy.py.
Source acquisition and complete setup/evaluation limitations: docs/P2_DATA_RAG.md. Raw logs/models/.env stay ignored.
