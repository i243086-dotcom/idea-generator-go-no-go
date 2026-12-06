# Phase 3 application fragment

## Implemented architecture

Separate M8 ideation, M9 validation and M12 claim-check services were added. M5 alone owns hosted egress and defaults to fail-closed. M3 retrieves actual KB evidence, checks citations, calls four validators and sends their canonical scores or abstentions to deterministic M11. The Discover path queries the frozen corpus and links proposals to source evidence. No unmodified model is described as fine-tuned.

## Measured verification

On 6 December 2026, 45 targeted existing backend tests and 3 new Phase 3 service boundary tests passed. The pre-existing Compose services and kind control plane restarted without resetting data. Full Phase 3 application end-to-end and Kubernetes deployment verification remain pending in the working handoff. Screenshots of protected main and prior Phase 2 deployment were supplied by the human and are tracked separately; they do not verify Phase 3 functionality.
