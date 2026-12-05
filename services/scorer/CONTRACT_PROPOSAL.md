# M10 input coordination proposal — not a shared schema change

Implementation update: module-owned `contracts.py` now defines executable `ScoreRequest` m10-v1,
generated at `jobs/finetune/schemas/ScoreRequest.json`; outputs still import canonical shared models.
See README.md for exact endpoint behavior and the disabled-by-default M5 adapter proposal.
Shared-schema adoption and actual M5 hosted operation still require Member 1 agreement. The
historical proposal below records the original boundary assessment, not missing M10 service code.

Canonical main75ceeea defines DimensionScore/DimensionAbstention/EvidenceItem/StudentProfile, but no executable ScoreRequest or M5 hosted-inference request contract. API-19 states idea/profile/rubric/dimension/evidence/features → canonical dimension result. Member1 owns shared schemas. Before producer integration, agree exact input and M5 fallback/budget/telemetry shapes; do not invent competing canonical definitions or call an arbitrary internet endpoint.

Proposed input fields: idea_id/version/run_id; idea_text; profile canonical StudentProfile; dimension canonical Dimension; rubric_version; evidence canonical EvidenceItem[]; verified computed features. Response canonical DimensionResult plus separate trace/usage envelope only if approved; do not add undeclared keys to DimensionScore. Scores may not cite missing evidence or change dimension/rubric. Scorer never returns final verdict. Proposed HTTP: token-authenticated POST /score, health process liveness, readiness model/artifact/config integrity; empty context yields abstention.

Model provenance must identify actual base revision/adapter checksum; model mode explicit base vs fine-tuned. Local or internal CPU runtime (llama.cpp) only; genuine artifact absent yields readiness503 rather than fake predictions. Retry invalid JSON/schema/evidence once, then approved M5 fallback or explicit abstention with recorded failure. All usage/cost/latency fields actual or null, never fabricated success/zero-cost assumptions.
