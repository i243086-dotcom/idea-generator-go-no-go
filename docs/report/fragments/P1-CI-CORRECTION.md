# Shared CI correction report fragment

4 December 2026. Supplement only sections 1, 7 and 8 of the existing eight-section report; do not
create an additional final report section. Final PDF remains at most 10 pages excluding screenshots.

Summary: the original ten green checks omitted Member 2 services. Expanded CI discovers all backend
tests, lints all backend code/tests, type-checks production packages/migrations, discovers runtime
images, and checks real non-root HTTP startup. A stable aggregate propagates component failures.
Task specifications and provenance are now shared before parallel assignments; private review
logs and university originals remain outside Git.

Platform results: main plus correction passes 49 backend tests. The same CI config over historical
PR #6 a3e88e7 collects/passes 52 tests but detects 172 Ruff findings, 45 mypy errors and three actual
container startup failures. Three M1 images build/start non-root and serve health200; profile/gateway
return expected503 readiness without dependencies. These are startup/isolation results, not full
workflow or Kubernetes integration. Canonical/foundation checks and 30-resource manifest checks pass.
Detailed command/count provenance is in member1/ci-correction evidence and the task handoff.

Limits: meaningful independent engine/workflow acceptance, real dependency readiness and complete
integration remain necessary after implementation corrections. CI is necessary but not sufficient
for human approval. No corpus/model/retrieval/Jenkins/full deployment outcome is inferred here.
