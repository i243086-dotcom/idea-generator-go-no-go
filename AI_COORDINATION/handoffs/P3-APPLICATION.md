# Phase 3 application handoff (working record)

Task branch: `feat/p3-application`; issue [#19](https://github.com/i243086-dotcom/idea-generator-go-no-go/issues/19). Phase 3 Stage A and the frozen kb-v50 corpus remain separate and unchanged.

Tested implementation commit: `11522496099dbe12078e1ae6535bf7285b5cec07`. Draft PR [#20](https://github.com/i243086-dotcom/idea-generator-go-no-go/pull/20); personal review requested from `m-shaheer-shoaib`. At that commit, all 26 GitHub checks passed in Actions run `47613257428`, including the eight protected-main checks. This handoff is a later documentation-only record and does not claim its own commit was the tested implementation hash.

## Implemented in this branch

- Canonical contracts for hosted calls, claim checks, four-agent validation and Discover.
- M5 fixed-destination hosted generation with local budget, rate and input guards. Hosted calls default to disabled until current free-tier entitlement and exact model are confirmed; no paid fallback is configured.
- M8 evidence-linked candidate proposals and rejection reasons; M9 four concurrent workers for six dimensions through M10; M12 exact-quote citation and prompt-injection checks.
- M3 invokes M12/M9 on Validate and M6/M7/M8 for Discover. M11 remains the only verdict authority. Gateway verifies the session before forwarding Discover. The UI exposes evidence-linked Discover proposals, run history and a citation challenge action. A no-progress optional scout batch now leaves an honest empty retrieval for M11; other service errors still fail the run.

## Verification at this checkpoint

- Docker Desktop and the preserved PostgreSQL, Redis, KB and Phase 2 application containers restarted healthy on 6 December 2026. The kind control plane responded. No volume, database or corpus reset was performed.
- Targeted existing Python suite: 45 passed. New Phase 3 boundary tests: 3 passed. Later profile/gateway/orchestrator plus Phase 3 suite: 27 passed, 13 skipped (isolated database tests). Ruff on changed backend code: passed. Compose syntax and Kubernetes kustomize: passed.
- Full local pytest: 301 passed, 14 skipped and 8 KB test errors caused by local database fixture setup; isolated KB tests skipped without fixture. GitHub PR #20 implementation commit `1152249` passed all 26 checks, including the eight required checks, service Docker matrix and two job builds. See `docs/evidence/phase3/member1/ci-latest.md`.
- Compose started 14 runtime service containers plus PostgreSQL and Redis with healthy reported status. Actual native HTTP smoke from `scripts/smoke_phase3.py`: registration 201, login 200, profile v1, Discover 200 with 20 genuine evidence records and one cited candidate ranked 1 with an M11 `INSUFFICIENT_EVIDENCE` verdict, completed Validate with the same M11 verdict, one persisted history entry, unauthorized history 401, a hypothetical what-if response with zero unsupported suggestions, SSE terminal replay, and a supported-quote M12 challenge. Actual sanitized output: `docs/evidence/phase3/member1/compose-http-smoke.json`.
- Phase 3 Kubernetes images were loaded into the preserved kind node and all 15 project deployments reached 1/1 Ready. A real gateway port-forward smoke produced the same completed workflow and one evidence-linked Discover proposal. M5 reached the HN official API (HTTP 200), M9 reached M10 internally (HTTP 200), and direct M9 internet access failed with `Network is unreachable`. Evidence is in `docs/evidence/phase3/member1/kubernetes-verification.md` and `kubernetes-http-smoke.json`. M10 pod readiness represents its ability to serve explicit abstentions through `/score`; its `/ready` stays 503 without an approved model artifact. D: had 6.2 GB free at the last check, so no large image tar was kept.

## Outstanding acceptance

U2 now ranks cited proposals and requests a genuine M11 verdict per candidate; broader relevance/ranking quality is not established. U3 SSE was verified, but spend cannot be shown where no model call occurred. U4 expensive-search approval, U5 result-changing clarification, and U7 applied versioned rerun remain absent. The M11 hypothetical what-if endpoint is available and never claims an applied change. The UI compares the first two run verdicts and six dimensions, but that comparison has not been manually exercised. Live hosted inference remains disabled pending current free-tier entitlement and exact model confirmation. No fine-tuned artifact or approved training labels are claimed. Human evaluation and training-release gates remain in force. PR #20 remains a draft for human review; do not approve/merge it until these mandatory gaps are resolved or explicitly scoped by the coordinator.
