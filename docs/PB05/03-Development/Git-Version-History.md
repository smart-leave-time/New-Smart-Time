# PB05 Git version history

Baseline: `17327c2d9a5d18a3c502b3fcd23f568778ec9496`, verified against GitHub main before development. Isolated branch: `feature/pb05-timesheet-approval`.

Logical commits separate requirements, the dependent implementation/migration/tests, and design/evidence/QA handover. Actual commit IDs and the published PR are recorded below and in Delivery-Report.md. No backup branch, old PB05 branch, stash, original working changes, PB07 draft or repository setting is modified.

Review local history with `git log --oneline 17327c2..HEAD`. Review scope with `git diff --stat 17327c2..HEAD` and `git diff --check 17327c2..HEAD`. No database, backup, credentials, environment, tooling package or personal study guide is tracked.

## Published branch

[PR #18](https://github.com/smart-leave-time/New-Smart-Time/pull/18) targets main and remains unmerged. Main is still 17327c2; PB07 PR #16 remains draft and unmerged.

```text
738ce8d1149f1ad7ebccc5c773065a2123254d27 docs(pb05): define approval and returned-timesheet requirements
a4550dd60684a19c480df81a1029f39e58b3ee6c feat(pb05): implement protected review cycles and returned corrections
7f28fe0e740eed6b553e67dba5c98e5f4a9cdacf docs(pb05): complete design, verification evidence and QA handover
acc9f45bf2413157267951b4161e08e0aa7602dd chore(pb05): normalize evidence and verify unchanged test logic
```

A subsequent documentation-only commit records the PR URL and completion. The PR commit list is authoritative for that final commit ID. The full suite ran at a4550dd; all 83 Python ASTs remain identical after delivery formatting.
