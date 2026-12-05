# Project agent instructions

Current coordinator authorization: Phase 1 accepted and PR10 merged as e1f392a. Member 1 owns
Phase 2 M4/M5/M6/M6i/M7 implementation and necessary shared integration on feat/p2-data-rag.
Member 2 independently owns eval/retrieval/ and its supporting evaluation tests/docs: do not edit
those files. Publish stable canonical retrieval contracts first, then integrate their reviewed PR
after human merge. This supersedes earlier phase/ownership restrictions only for this task.
No Phase 3, synthetic corpus/labels, self approval, unreviewed merge or security bypass.
See AI_COORDINATION/tasks/P2-M1.md. Preserve original assignment documents and all prior evidence.

Coordinator override for centralized Phase 1 completion: Member 2 handed over and stopped at
c458b1050b3fa3515cbd72671c2a5529145afda1. Member 1 may correct all Phase 1 services/rubrics/shared
files and perform the full Phase 1 integration on feat/p1-completion. Preserve history/authorship
and original evidence. Do not push Member 2's branch or close PR #6 without human confirmation.
This supersedes earlier ownership/integration prerequisites below for this task only. No Phase 2,
self-approval, unreviewed merge, security weakening or fabricated evidence. See AI_COORDINATION/tasks/P1-COMPLETION.md.

Read all three local files under docs/requirements/: Project.md, Project_Guide.md, and Updated_AI_Assisted_Project_Development_and_Coordination_Plan.md completely, then AI_COORDINATION/ARCHITECTURE.md and the approved contracts before implementation. If originals are missing, stop implementation and request their location. Originals remain local because public redistribution is not authorized.

1. Work only on the coordinator's explicitly assigned task and milestone; stop after every assigned milestone and await the next prompt.
2. Respect the module and shared-file ownership matrix in ARCHITECTURE.md. Agree changes with the owner; preserve unrelated work.
3. Fetch, inspect status, and branch safely from current main. Use separate task branches, conventional commits, issues and pull requests.
4. Never directly push to main, bypass protection, approve your own PR, or merge without human review. The other human member reviews.
5. Maintain shared API contracts and versioned JSON schemas; propose incompatible changes for coordinator and both-member review before adoption.
6. Run actual relevant checks and tests; record commands, results, failures and NOT RUN reasons. Placeholders do not demonstrate functionality.
7. Never fabricate data, results, screenshots, evaluations, signatures, hours or deployment evidence. Never commit credentials, private data or model weights.
8. Maintain requirements, documentation, AI-usage logs, contribution records and genuine design decisions.
9. Record blockers, unresolved decisions and exact required human actions.
10. Update only your section of AI_COORDINATION/CHATGPT_HANDOFF.md plus relevant shared integration status. Updates must be sequential; combine both members' content on conflicts. Do not overwrite the other member's report.
11. Record tested implementation hash separately from later handoff-only commits; link issue, branch, PR and evidence. Share the consolidated handoff with the central ChatGPT coordinator.
12. Keep modules independently deployable. All workload internet access, including hosted-model calls, goes through M5. M11 alone decides verdicts using deterministic code.

Phase 0 was accepted at main b08e944 (PRs #2/#3 merged). P1-M1 and P1-M2 are authorized by their explicit prompts and the local PHASE1_COORDINATOR_DECISIONS.md; read it completely before implementation. Approved tracked technical summary: AI_COORDINATION/PHASE1_DECISIONS.md. Original assignment requirements remain required.

## Phase 1 installation and parallel work

Routine free required tool/dependency installations from trusted official sources are authorized: inspect existing PATH/installations/storage first, pin compatible versions, use an isolated project venv, verify outcomes, preserve unrelated files/containers/volumes. Never weaken PowerShell security; use npm.cmd. Ask only for unavoidable UAC/login/restart/GUI/credential or denied-permission interaction. No paid services, destructive changes, model downloads or unrelated software.

Member 1 alone edits schemas, shared docs/contracts/architecture/tracker, gateway/profile/ui, Compose/k8s/CI and integration infrastructure. Member 2 alone edits verdict/orchestrator/agentops, rubrics and engine-specific config/tests. Never duplicate schemas or change another member's files. Member 1 pushes canonical schemas early. For parallel work write separate AI_COORDINATION/handoffs/P1-M1.md and P1-M2.md, docs/report/fragments/P1-M1.md and P1-M2.md and member-specific evidence/AI logs; do not concurrently edit consolidated records.

After both reviewed implementation PRs are merged, a separate human-authorized integration task will wire the actual Member 2 services, run end-to-end tests and consolidate handoffs/report. Do not run that continuation now. No Phase 2 work. Test doubles belong only in tests, never production. Stop after assigned implementation and PR.

## Shared task specifications and independent review

Before implementation, read the assigned specification and acceptance criteria under
AI_COORDINATION/tasks/, plus approved corrective instructions and current review criteria.
The central ChatGPT coordinator supplies/approves tasks; each human must save the available
technical specification in that directory before parallel work begins. Label an exact original,
a consolidated summary, a later correction and a review checklist separately; never describe
a reconstruction as the original prompt. Keep university documents and private chat/review
logs excluded from Git. If the original is unavailable, record that fact and use coordinator-
supplied acceptance criteria, requesting only missing decisions that block assigned work.

Keep separate member branches, ownership and handoffs. Shared CI belongs to Member 1;
implementation corrections in M3/M11/M13/rubrics belong to Member 2. Do not change another
member's code to make a review pass. Preserve immutable review commit identity and original
evidence/assertions. Approved harness adaptations belong in a separately labeled copy with
reasons and original hashes; green CI alone does not establish module acceptance.

Run repository-wide pytest discovery and the shared ci_scope inventory/lint/types commands.
New runtime code must enter the Docker matrix automatically and include a real Dockerfile.
Do not add module-specific exclusions, weaken strictness or skip startup checks to obtain green
CI. Isolated health checks do not verify dependency readiness or the integrated workflow.
