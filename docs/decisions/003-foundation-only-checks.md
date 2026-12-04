# Design decision record

**Title:** Validate real foundation artifacts before application implementation

**Status:** Accepted for the assigned Phase 0 scope; human review pending. No domain ambiguity is resolved here.

**Context:** P0 must provide a genuine PR check without fake service tests or Dockerfiles.

**Options:** Dummy passing application tests; check actual repository documents, structure, contracts and workflow.

**Decision:** Provide a standard-library foundation checker and temporary foundation-check job.

**Why:** Directly checks this milestone while keeping application acceptance unclaimed.

**Cost:** Later phases must replace/extend coverage with actual lint, types, module/UI/retrieval/image and manifest checks.

**AI use:** Drafted by Codex from the supplied requirements. Human review/changes pending; no invented measurements.
