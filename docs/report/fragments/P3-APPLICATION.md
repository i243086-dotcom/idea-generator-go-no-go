# Phase 3 application fragment

## Implemented architecture

Separate M8 ideation, M9 validation and M12 claim-check services were added. M5 alone owns hosted egress and defaults to fail-closed. M3 retrieves actual KB evidence, checks citations, calls four validators and sends their canonical scores or abstentions to deterministic M11. The Discover path queries the frozen corpus and links proposals to source evidence. No unmodified model is described as fine-tuned.

## Measured verification

On 6 December 2026, 45 targeted existing backend tests and 3 new Phase 3 service boundary tests passed. Real Compose and Kubernetes gateway HTTP smokes registered new test users, saved profiles, queried Discover, completed Validate through M11 with `INSUFFICIENT_EVIDENCE`, replayed SSE, read history and challenged a source quote through M12. For the broad AI query, actual retrieval returned 20 evidence records and one evidence-linked proposal. M11 supplied the proposal's insufficient-evidence verdict and M3 assigned rank 1. A subsequent Compose run returned a hypothetical M11 what-if result with zero unsupported suggestions. Sanitized results are in `docs/evidence/phase3/member1/`. The preserved kind cluster reached 15/15 project deployments Ready; M5-to-HN and M9-to-M10 calls succeeded, while direct M9-to-internet egress was blocked. M10 served explicit abstentions because a verified scoring model artifact was unavailable. Screenshots of protected main and prior Phase 2 deployment were supplied by the human and are tracked separately; they do not verify Phase 3 functionality.
