# P1-CI-CORRECTION — Shared CI and review preparation

Category: consolidated specification of the current explicitly authorized Member 1 task.
Branch fix/p1-ci-coverage; issue #7. Dependencies: main 3da7686 (PR #5 merged), independent
PR #6 review at a3e88e7. Member 2 independently corrects its application on its own branch.

Acceptance:

1. First preserve and package the independent review into a sanitized portable ignored ZIP,
   including unchanged 56 assertions, reviewed identity, results/logs and reproduction scripts.
   Do not publish private logs or university originals. Report the absolute delivery path.
2. Expand shared pytest discovery to all applicable/root/future module tests; expand Ruff to all
   backend code/tests and mypy to all production backend code. No selective omission of newly
   introduced modules or quality-standard weakening. Keep canonical/foundation checks.
3. Discover and build every introduced runtime service, reject missing Dockerfiles, run real
   non-root HTTP health startup checks, and distinguish unavailable-dependency readiness from
   startup. Keep stable check names; aggregate actual Docker job outcomes with always-run failure
   propagation. Absent README-only later modules do not represent implementations or failures.
4. Verify on main and a safe detached a3e88e7 checkout with only shared CI files overlaid; show
   original defects are detected without modifying Member 2 source. Keep exact scopes, counts,
   commands, actual failures and limitations. Preserve development databases and Kubernetes.
5. Register both members' available task specifications/acceptance, separately label originals,
   summaries, corrections and reviews; update permanent instructions and separate handoffs.
6. Document real outcomes, administrator check settings, report/AI-use records and screenshot
   instructions. Commit/push focused changes, issue-linked PR, request Member 2's human review,
   inspect actual GitHub results, fix genuine CI defects and stop.

No direct main push, force-push, Member 2 implementation changes, self-approval, merge, full Phase 1
integration or Phase 2. The human sends the private bundle, reviews/merges this CI PR, then Member 2
synchronizes reviewed main into PR #6 before its independent re-review.
