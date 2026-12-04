# Design decision record

**Title:** Recover Phase 1 runs with authoritative PostgreSQL state and durable operational checkpoints

**Status:** Implemented for the coordinator-authorized Phase 1 completion; human PR review pending.

**Context:** M2 owns application records. A crash after run creation but before scheduling, or after a verdict/trace request, must not lose a run or repeat terminal work. Redis is an evictable cache.

**Options:** Memory-only tasks/events; an additional external queue; a local durable checkpoint journal reconciled against M2.

**Decision:** Retain M2/PostgreSQL as the authoritative run/verdict store. M3 uses a SQLite WAL journal on its dedicated persistent volume for execution checkpoints, failure/trace outbox and ordered SSE events. A cross-process file lock elects one supervisor. Authenticated, paginated M2 recovery queries find queued/running records even when the initial M3 checkpoint was lost. An orphaned running record without a checkpoint fails explicitly as abandoned. M13 retains Member 2's JSONL design with process-safe locking, flush/fsync and strict validation.

**Why:** Preserves working module boundaries and Member 2's trace format while closing measured crash gaps. Only keyed, pure or deduplicated operations retry; uncertain state mutations reconcile with M2. HTTP dependency failure remains a failed run, never insufficient evidence.

**Cost:** This is a resource-conscious single-node deployment, not distributed queue/HA storage. Operational SQLite/JSONL require a filesystem supporting WAL and file locks; do not horizontally scale across nodes or use an unsuitable network filesystem. M2 recovery queries currently scan nonterminal runs. A future reviewed distributed scheduler/storage design is needed before multi-node scaling.

**AI use:** Codex implemented and tested this correction under the coordinator's takeover authorization. Actual native and deployment evidence is linked from the Phase 1 completion handoff; no invented capacity claims or human approval.
