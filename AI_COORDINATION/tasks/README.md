# Task specification register

The central ChatGPT coordinator defines assignments; both human members save the available
technical specification and acceptance criteria here before agents start parallel work. This
directory contains project coordination summaries, not redistributed university source files
or private chat/review logs. Original assignment documents remain in ignored docs/requirements/.

| Document | Provenance / category | Owner |
|---|---|---|
| P1-M1.md | Consolidated technical specification from the original P1-M1 prompt available to Member 1; summary, not verbatim prompt | Member 1 |
| P1-M2-ACCEPTANCE.md | Human-supplied acceptance criteria from Member 2's original assignment; original prompt unavailable to Member 1 | Member 2 implementation; Member 1 maintains shared register |
| P1-M2-CORRECTIVE-REVIEW.md | Subsequent independent review findings/criteria at a3e88e7; not original assignment and not a review of later corrections | Member 1 reviewer |
| P1-CI-CORRECTION.md | Current authorized shared-CI task scope and acceptance summary | Member 1 |

For future tasks use `<task-id>.md` with task ID, owner, branch, provenance (exact original or
summary), objective, assigned files, dependencies/contracts, constraints, acceptance criteria,
verification, handoff destination and stop condition. Put corrective changes in separately
dated documents and record coordinator approval. Both members read these before coding.
If a source prompt is missing, say so; never invent the missing wording or claim task completion.
Human members share the consolidated handoff with central ChatGPT after sequential updates.
