# Mandatory main protection — verified configuration

4 December 2026, Asia/Karachi. Administrator explicitly authorized this configuration task.
Result: **PASS**. No application, Kubernetes or database change, bypass, PR approval or merge was
performed by the agent. Documentation/evidence is saved locally on docs/p1-branch-protection;
no documentation push to main or other branch was performed.

## Prerequisite and previous settings

PR #8 was approved by the other member account `m-shaheer-shoaib` (GitHub account type User) at
18:01:55 UTC on final head d088cfd64aa63495e0b3a4025414927188f4cc39, then merged by the human owner
at18:02:06 UTC as a2fbb6381f3529da2604421d84b9144c687c565a. The review body is empty: the API proves
the recorded approval, not the depth of personal code inspection. Actual public approval/merge
timeline is captured in pr8-human-approval-and-merge.png; API records are pr8-merge/reviews.json.

before.json records no required_status_checks field (checks disabled). Existing protections:
one approving PR review, stale-approval dismissal, administrator enforcement and conversation
resolution enabled; force pushes/deletion disabled. Other flags, required-signature state and
absence of actor-specific push restrictions were retained exactly. Effective rules API returned
an empty list before/after; this task changed classic branch protection, not repository rulesets.

## Updated settings

Exactly eight contexts are mandatory, each bound to the GitHub Actions app ID15368:

- foundation-check
- python-lint
- python-types
- schema-check
- python-tests
- ui-check
- manifest-check
- docker-verify

Strict up-to-date enforcement is true. One approving review, stale dismissal, administrator
enforcement and conversation resolution remain true; force pushes and deletion remain false.
No individual Docker requirements existed to remove. No bypass or actor-specific direct-push
allowance was added. Required PR review applies to administrators; no destructive push/delete
attempt was used to test enforcement.

## Actual API and aggregate verification

The targeted PATCH returned404, `Required status checks not enabled`, without changing the rule.
Initial enablement used PUT only after a fresh GET matched the original snapshot. The request
explicitly retained all existing writable flags/review settings; independent full readback then
proved every non-status-check field identical, including signatures. Successful PUT and subsequent
full protection GET, dedicated status-check GET and effective-rules GET all returned **HTTP200**.
Exact method/path/status/exit ledger: api-command-results.json. Configuration request and actual
responses are preserved; no authentication headers/tokens are saved.

docker-aggregate-main.json contains the workflow jobs actually retrieved from merged main.
docker-verify needs service-inventory and the complete docker-build matrix, uses always(), and
requires both result values to equal success. The matrix comes from the inventory and uses
fail-fast=false; every entry builds and performs real startup checks. Actual successful jobs at
the reviewed PR #8 head are in validated-check-runs.json. Additionally the exact merged aggregate
shell script was executed under Bash -e/pipefail with all16 fixture result combinations: only
success/success passes. These local logic cases are not represented as failing online CI runs.

after.json and required-status-checks.json contain actual verified readback. verification.json
records every required assertion. All settings outside required_status_checks compare equal
to before.json; rules-before.json and rules-after.json also match.

## Assignment screenshots and remaining actions

Captured genuine public PR approval/merge evidence; no simulated settings screen was created.
Authenticated GitHub Settings UI is unavailable in the fresh screenshot browser. For the assignment's
settings screenshot, the administrator can open Settings → Branches → main → Edit and capture:

- `main-required-checks.png`: Eight required checks and up-to-date branches enabled.
- `main-review-and-security.png`: One approving review, stale dismissal, conversation resolution,
  administrator enforcement, force pushes/deletion disabled.

Save in this directory with the captions above and keep secrets/private account details out of frame.
No human action remains to enable protection; these authenticated UI captures are the remaining
assignment-evidence action. These preserved documentation/evidence files are now included in successor PR10; no configuration change was needed during completion.
