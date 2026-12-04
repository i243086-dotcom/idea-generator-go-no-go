# Design decision record

**Title:** Route all workload internet access through M5

**Status:** Accepted for the assigned Phase 0 scope; human review pending. No domain ambiguity is resolved here.

**Context:** The assignment requires M5 as sole external exit; hosted fallback could otherwise bypass it.

**Options:** Direct source/model SDK requests in each module; centralized M5 connectors with enforcing NetworkPolicy.

**Decision:** Require M5 for all workload external calls, including hosted-model fallback.

**Why:** Makes the required allow-list, rate, sanitation and budget policy applicable to external requests. Network behavior is not yet tested.

**Cost:** Connector APIs, explicit internal policies and real deny/allow tests.

**AI use:** Drafted by Codex from the supplied requirements. Human review/changes pending; no invented measurements.
