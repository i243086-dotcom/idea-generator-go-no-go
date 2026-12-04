# Project agent instructions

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

P0-M1 creates foundation and proposed contracts only. No application modules, fake Dockerfiles, dummy tests or later-phase implementation. Do not interpret future plans as authorization to execute them.
