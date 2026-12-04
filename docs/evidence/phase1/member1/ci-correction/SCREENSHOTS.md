# Human screenshot instructions

Two genuine public Actions pages were captured in fresh headless Edge and visually inspected;
capture metadata is in screenshot-capture.json. No login, DOM/result alteration or simulated UI.
Central screenshot backlog otherwise remains unchanged; keep secrets/private account data out of frame.

- `ci-correction-green-actions.png`: Successful expanded CI run47390738334 for PR #8 at bc1cae5.
- `historical-m1-failing-actions.png`: Genuine historical M1 run47364240617 at6f9fe416 failed
  lint/schema/manifests; this is **not** an expanded PR #6 failure.

| Screen to open | Filename | Caption / availability |
|---|---|---|
| CI correction PR → Checks, latest exact head with jobs expanded | ci-correction-checks.png | Expanded checks cover implemented images and real startup; capture actual conclusions. |
| Successful CI correction Actions run → summary and docker-verify | ci-correction-green-actions.png | CAPTURED: actual expanded workflow success at bc1cae5. |
| Settings → Branches/ruleset → main checks and review requirements | ci-correction-protected-main.png | main requires expanded checks and the other human's review. Only after administrator configures it. |
| PR #6 real failed expanded lint/type/startup job after Member 2 syncs main, if it fails | pr6-expanded-ci-failure.png | Genuine failing check at its actual head/run URL. **Not yet available**; old ten green checks are not failing evidence. |

Do not intentionally break code or fabricate failure screenshots. Local failures remain local test
evidence. If corrected PR #6 passes immediately, another genuine historical failed Actions run may
serve the assignment only after its identity/cause is verified; do not invent one. No screenshot
requirement is marked VERIFIED merely because these instructions exist.
