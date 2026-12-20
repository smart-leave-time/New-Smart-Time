# PB05 development progress

Developer work in progress. Formal BA approval and independent QA sign-off remain pending.

## Environment and preservation

- Isolated checkout: `C:\Users\kugan\AppData\Local\Temp\Smart-Time-PB05-Development`.
- Branch: `feature/pb05-timesheet-approval`, from verified GitHub main `17327c2d9a5d18a3c502b3fcd23f568778ec9496`.
- GitHub main verified through the connector and `git ls-remote` on 20 December 2026.
- PB07 PR #16 verified draft, open and unmerged; its migration is `0017_pb01_leave_data`, based on `0016_pb12_linked_ids`. PB05 will use its own 0017 migration. A future PB07 integration needs deliberate migration reconciliation.
- Original working folder, branch, changes, stash, backups and database remain untouched. This checkout has its own fresh `db.sqlite3`.
- Reuse the original virtual environment's Python executable without changing its packages.
- Original database SHA-256: `56073E0745817C5962598FCCE3B9CA5EEB018778FF15248A7F20E5CE69610FF0`.
- Original `db.sqlite3.backup-pb12` SHA-256: `3FF435B7CE8FA601FABEBEA9ECA82AD19F00875E5CC85D0CD1EF926EE39E0D5C`.

## Stage 00: baseline

- Clean checkout and latest 10 commits inspected.
- `manage.py check`: passed, no issues.
- `manage.py makemigrations --check --dry-run`: passed, no changes.
- Fresh `manage.py migrate --noinput`: passed through portal 0016.
- `manage.py migrate --check`: passed after migration.
- Full baseline suite: **506 tests passed in 192.725 seconds**. Evidence: external `PB05-baseline-tests.txt`.
- Read `docs/Sprint-1-Review/Regression-Test-Report.md` and `Remaining-BA-Decisions.md`, PB03/PB04 requirements, existing PB05 and overall Sprint 1 draw.io diagrams.
- Inspected PB05 rows in both Desktop `Product Backlog.xlsx` copies, the original `Smart-Time-and-Leave-Merged-Backlog.xlsx`, and the repository's Sprint 2 proposal workbook. They agree on the PB05 core workflow. Sources outside this checkout are read-only.

## Stage 01: requirements and user decisions

The user confirmed the following implementation decisions in this session. These confirmations do not claim formal BA approval.

1. Preserve the internal `rejected` status and display **Needs correction**.
2. Allow repeated return/correction/resubmission cycles with immutable submissions and reviews.
3. For an owner's returned sheet only, allow adding/editing/removing manual entries and reopening confirmed or rejected suggestions. Preserve immutable entry snapshots for submissions. Ordinary draft behavior stays unchanged.
4. Recheck the current reporting manager at decision time; retain original reviewers in history.
5. Keep manager access pending-only. Prior history is available during later pending cycles. Show separate all-week approved totals for the employee's own sheets and the manager's current team; preserve recorded and pending totals.
6. Legacy pending sheets without a real submission remain visible and read-only, with an explanation; never invent submission evidence.
7. Limit return reasons to 2,000 characters; reject blank/whitespace-only input. Owners and currently authorized managers see prior reasons and original reviewer identities when they can access the sheet.

## Dependencies and intended design

PB03 supplies recorded-hour calculations and entry validation; PB04 supplies signed submission summaries, retry behavior and submission events. PB05 extends only returned editing and submission cycles, then adds one immutable review per real submission. PB01 reporting relationships and pending-only manager visibility remain authoritative. PB11/PB12 guards and connection settings remain in place. Submission primary keys identify cycles, so a stale form cannot decide a newer submission.

## Stages 02–11: completed developer work

- Six editable diagrams plus the combined PB05 file; overall Sprint 1 scope note updated. Original supplied images retained.
- Migration 0017 adds review/snapshot tables without rebuilding old tables, replaces nine necessary guards and adds 12 protections/actions. Fresh database has 74 triggers. Existing event rows remain unchanged; genuine PB04 events get explicitly labeled migration-time snapshots.
- Backend/frontend implement current-manager review, return reasons, owner-only correction, repeated resubmission, immutable evidence, approved totals and read-only imported/approved states.
- Final review closed an inherited status-only import gap. Existing tests retain assertions with explicit historical fixture setup; no application bypass was added.
- Tested implementation commit: `a4550dd60684a19c480df81a1029f39e58b3ee6c`.
- Final full suite: **563 tests passed in 214.293 seconds**; 506 existing + 57 new PB05. System/migration/record checks passed.
- Chrome 159.0.8154.113: **70/70**. Edge 159.0.4402.72: **70/70**. Five requested widths checked; no JavaScript exceptions. Representative screenshots inspected.
- Existing original-database copy: 112 portal rows preserved; all 33 PB11/PB12 guard definitions unchanged; baseline 62 to 74 triggers; safe reversal and integrity checks passed. Separate migration tests include a genuine pre-PB05 submission and refusal to lose new history.
- Original database and backup hashes remain unchanged. A development-only database from an earlier uncommitted migration definition was retained under an ignored filename and replaced with a final fresh sample database; the original user database was untouched.
- Required developer documents, 32-case human QA workbook, scenario/sample/defect workbooks and sign-off template prepared. All independent human statuses are Pending.
- Complete personal learning guide (Markdown and PDF) is outside the active repository at `C:\Users\kugan\AppData\Local\Temp\PB05-Personal-Study`.

## Stage 12: GitHub delivery

Requirements commit `738ce8d`; implementation/migration/tests commit `a4550dd`. Design/evidence commit 7f28fe0 and formatting/AST-verification commit acc9f45 are published. [PR #18](https://github.com/smart-leave-time/New-Smart-Time/pull/18) is open, mergeable and unmerged. Stage 12 is complete; this final documentation record is pushed to the same branch. Only this PB05 branch was pushed. Never merge it, touch PB07, delete branches or migrate the original database without separate authorization.

## Acceptance and operational limits

Formal BA acceptance and independent human QA remain Pending. No main merge or original database update was performed. See Developer-Test-Report.md for actual evidence and Known-Limitations.md for practical limits. All authorized developer delivery stages are complete. Next actions are independent human QA, formal BA acceptance, and any separately approved merge/database update. Do not repeat the six-feature audit or rerun the passing suite without a new concern or semantic change.

All-record verification: 262 existing rows across 26 tables were preserved, including authentication, sessions and existing Django metadata. This includes the 112 portal rows reported above; new migration/permission metadata rows are permitted.

Final preservation check: original branch fix/six-feature-review at 510cc096b123f90df81fd1edc9383785417a3f32 and its existing stash remain. Original database and backup hashes are unchanged. Git checks pass; all 83 Python ASTs match a4550dd. Git command-scoped safe.directory trust was used for the agent-created checkout; global Git/GitHub settings were not changed.

## Targeted final review of PR #18

The user requested verification of direct returned-to-pending updates and latest-cycle selection. Both defects were reproduced: a direct parent update could omit the new event, and timestamp-first ordering could select an older ID. Migration 0018 makes returned resubmission an atomic event/status/snapshot insertion and refuses already-incomplete old cycles. Latest selection now uses the highest submission ID consistently; repeated timestamps do not identify duplicate cycles.

Added ten focused cycle tests and two migration tests without removing existing assertions. Before-fix tests showed five failures and two errors; after the fix, 65 workflow/concurrency tests and four migration tests passed. System/migration checks passed. An isolated copy preserved all 262 existing rows and all PB11/PB12 guard definitions through upgrade/reversal/reapplication.

Commit all review changes, then run the complete suite on that exact commit before pushing it. Record the actual SHA/count/duration in the final response and PR description; keep the exact-commit full log outside Git so no later documentation commit invalidates the final-commit test. See `04-Testing/Targeted-Final-Review.md` and its committed focused evidence. Do not merge PR #18, restructure the project or migrate the original database.
