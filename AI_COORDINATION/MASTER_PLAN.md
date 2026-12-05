# Master plan

Deadline: 6 December 2026, Asia/Karachi; submission cutoff time must be confirmed with GCR. This is an accelerated dependency-aware proposal, not a claim that all scope is feasible or completed. Phase 0 and Phase 1 were accepted; PR #10 merged. The coordinator explicitly authorized centralized Phase 2 M4/M5/M6/M6i/M7 plus shared integration, with Member 2 owning independent retrieval evaluation. No Phase 3 authorization exists. Stop after the assigned milestone.

| Window | Milestone | Dependencies | Member 1 scope | Member 2 scope | Exit evidence |
|---|---|---|---|---|---|
| 4 Dec | P0 foundation and decisions | Original documents, repository access | P0-M1 audit, architecture, proposed contracts, CI, trackers | Separate P0-M2 assignment from coordinator; independent environment/decision review | Foundation checks, reviewed PR, approved contracts and ambiguity decisions |
| 4 Dec after P0 approval | P1 contract-driven thin path | Both P0 reviews; Python/Node/Docker/CNI ready | M1/M2, schema exports, DB migrations, minimal real deployment/CI | M3/M11 deterministic core and M13 trace skeleton | Genuine end-to-end request on Kubernetes; schemas and gate edges tested |
| 4-5 Dec | P2 data and retrieval | M5 policy before scouts; contracts | M5 -> M4 -> M6i -> M6 -> M7, permitted 3-source collection and integration | Independent evaluation harness, query authoring and genuine human judgments | 1,500+ genuine cards, 20 human-authored verified queries, measured quality/baseline, enforceable egress |
| 5 Dec | P3 scoring/training | Real evidence, rubrics and disjoint data; GPU time | Integrate profiles, UI and real retrieval; retrieval evaluation | M10t dataset >=300, >=60 human checked -> training -> M10 serving/fallback | Recorded settings and base/fine-tuned/hosted evaluation, real artifact |
| 5-6 Dec | P4 integration/tuning/ops | All modules; reviewed inputs; labelled verdict set | M14 full Actions/Jenkins/GHCR and NetworkPolicy, gateway flows | M11 tuning/confusion matrices, M13 replay/drift/dashboard, challenge/what-if | Full behavior tests, deploy/smoke, rollout/rollback, UI and model evidence |
| 6 Dec before GCR cutoff | P5 submission | Integrated reviewed PRs, all measured results | Consolidate exact eight-section <=10-page PDF and screenshots | Supply and independently verify AI/engine/ops evidence | Both signatures, accessible repo, three DDRs, final compliance check and human upload |

Parallel work is permitted only after shared contracts and ownership are approved. Do not skip fine-tuning, Jenkins or Kubernetes because the deadline is short. Escalate schedule risks to coordinator with remaining scope; never substitute placeholders for deliverables. Data permission, human labels/reviews, GPU allocation and model download time are critical-path risks.

Each future task needs an owner, branch, issue, explicit prompt, acceptance criteria, tests and evidence. Member 1 owns shared integration and final report consolidation; both members check report accuracy and demonstrate the complete system. Coordinator assigns future prompts only after reviewing the consolidated handoff. Integration requires Member 2 review of this PR; no self-merge.

5 December update: centralized Phase1 local implementation and actual native/Compose/Kubernetes integration passed. Human successor review/merge/coordinator acceptance pending. See handoffs/P1-COMPLETION.md. Earlier dated roadmap windows are a proposed schedule, not completed future work.

5 December Phase 2 update: PR #10 was human-reviewed/merged; Phase 2 draft PR #16 contains the real
1,705-card Compose corpus, 1,717-card separate kind corpus, actual M4/M5/M6/M6i/M7 services,
end-to-end evidence path, protected CI and Calico policy verification. Full human-authored/verified
20-query relevance dataset, genuine measured quality and an approved baseline are the remaining
Phase 2 acceptance dependency. Member 2's latest ZIP is explicitly AI-only. This is an external
human-review dependency, not a reason to fabricate labels or start Phase 3.
