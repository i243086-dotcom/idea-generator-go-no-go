# Design decision record

**Title:** Preserve independently deployable module boundaries

**Status:** Accepted for the assigned Phase 0 scope; human review pending. No domain ambiguity is resolved here.

**Context:** The assignment requires one container per module and two-member ownership.

**Options:** One combined backend; independently deployable module services/jobs.

**Decision:** Use the assigned per-module boundaries, including dedicated M10, M11, M6i and M10t.

**Why:** Matches the authoritative architecture and permits separate ownership and deployment. No runtime performance claim is made.

**Cost:** More images, API contracts and integration testing.

**AI use:** Drafted by Codex from the supplied requirements. Human review/changes pending; no invented measurements.
