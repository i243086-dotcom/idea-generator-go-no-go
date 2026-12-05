# Independent test provenance and adapter

Original reviewed head: a3e88e7010a9dc14c4d83d548eeef3886474358f. The private original
`.runtime/reviews/pr6-evidence/test_independent_review.py` and original ZIP were preserved.
The 56-case copy is tests/review/test_phase1_acceptance.py; its provenance records the original
SHA-256 and AST hashes. All 43 other test/helper function ASTs remain identical. Formatting/import
cleanup is not an assertion change; the provenance regression checks this on every backend run.

The coordinator authorized replacing exactly test_profile_request_conversion_accepts_http_model:
Pydantic need not accept a different model class directly. The replacement checks the actual
canonical HTTP boundary with a real TestClient and explicit test-only persistence double.

The separate conftest supplies legitimate runtime authentication/trusted config versions and
isolated stores; it fills canonical fields in old incomplete M2 doubles and seeds durable SSE
events/ownership lookup. This supports stronger real boundaries without changing other assertions.
These fixtures are not evidence of deployed communication. Independent native/Compose/Kubernetes
HTTP and restart checks supply that evidence separately.

Unchanged original execution against corrected code: 48 passed, 8 failed. Two old HTTP fixtures
conflict with trusted config (409); one is the approved invalid cross-model assertion; two SSE
fixtures omit required M2 ownership lookup/durable event storage; three execution doubles omit
canonical persisted response fields required by the strengthened client. Exact original private
logs are retained, not relabeled as passing. Adapter: 56 passed, including those behavioral cases.
No other acceptance assertion was weakened or removed.
