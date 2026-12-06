# Phase 3 application handoff (working record)

Task branch: `feat/p3-application`; issue [#19](https://github.com/i243086-dotcom/idea-generator-go-no-go/issues/19). Phase 3 Stage A and the frozen kb-v50 corpus remain separate and unchanged.

## Implemented in this branch

- Canonical contracts for hosted calls, claim checks, four-agent validation and Discover.
- M5 fixed-destination hosted generation with local budget, rate and input guards. Hosted calls default to disabled until current free-tier entitlement and exact model are confirmed; no paid fallback is configured.
- M8 evidence-linked candidate proposals and rejection reasons; M9 four concurrent workers for six dimensions through M10; M12 exact-quote citation and prompt-injection checks.
- M3 invokes M12/M9 on Validate and M6/M7/M8 for Discover. M11 remains the only verdict authority. Gateway verifies the session before forwarding Discover. The UI exposes evidence-linked Discover proposals.

## Verification at this checkpoint

- Docker Desktop and the preserved PostgreSQL, Redis, KB and Phase 2 application containers restarted healthy on 6 December 2026. The kind control plane responded. No volume, database or corpus reset was performed.
- Targeted existing Python suite: 45 passed. New Phase 3 boundary tests: 3 passed. Ruff on changed backend code: passed. Compose syntax: passed.
- Docker builds and full CI/deployment results must be recorded after their completion. Do not interpret the existing Phase 2 containers as Phase 3 runtime verification.

## Outstanding acceptance

U2 ranked ideas with a verdict per candidate, U4 approval, U5 clarification, U7 applied versioned what-if, U8 interactive challenge, U9 history/comparison, full Phase 3 Kubernetes rollout and live hosted inference are not yet verified. No fine-tuned artifact or approved training labels are claimed. Human evaluation and training-release gates remain in force.
