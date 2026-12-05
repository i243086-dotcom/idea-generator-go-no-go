# P1 branch protection — Member 1 handoff

Date: 4 December 2026, Asia/Karachi. Scope: administrator-authorized main protection only.
Status: CONFIGURED AND API VERIFIED. No application/integration/Phase 2 work or PR approval/merge.
Local documentation branch: docs/p1-branch-protection; changes are not pushed or published.

PR #8 is human-approved at final head d088cfd by m-shaheer-shoaib and merged as
a2fbb6381f3529da2604421d84b9144c687c565a. Approval record has no body; depth of inspection cannot
be inferred. Actual account approval/merge record, screenshot and metadata are saved as evidence.

Before: no mandatory checks. After: exactly foundation-check, python-lint, python-types,
schema-check, python-tests, ui-check, manifest-check and docker-verify, all from GitHub Actions
app15368, with strict up-to-date enforcement. Every other protection field is identical:
one approving review, stale dismissal, admins enforced, conversation resolution required,
force pushes/deletion denied; signature/linear-history/lock/fork-sync and actor restriction
settings unchanged. No redundant individual Docker checks existed to remove.

Targeted PATCH404 confirmed initial checks were disabled and made no change. Full initial-enable
PUT200 preserved the saved rule after concurrency recheck. Independent GET200 of full protection,
required checks and effective rules verifies exact contexts/app binding/strictness and unchanged
review/security settings. No live direct push, force push or branch deletion was attempted.

Merged docker-verify needs service-inventory and all Docker matrix jobs; always() plus two success
assertions propagates prerequisites' failures. Dynamic matrix and startup step verified from actual
main workflow; actual successful PR #8 check runs inspected. Exact aggregate script also passed
all16 local Bash fixture combinations (only success/success returns0); no online failure fabricated.

Evidence: docs/evidence/phase1/member1/branch-protection/ (before/after/API ledger/requests/readbacks,
aggregate workflow and truth table, review records, actual screenshot, verification.json, README).
No credentials or authentication headers are stored. No protection permission/auth blocker remains.

Human actions: configuration complete. Capture the authenticated GitHub main-settings UI for the
assignment using the exact instructions in evidence README; this browser has no logged-in Settings
session. This historical protection task is complete. Its preserved documentation is now included in successor PR10. The coordinator subsequently authorized centralized Phase1 correction/full integration (P1-COMPLETION); no Phase2 or review bypass is authorized.
