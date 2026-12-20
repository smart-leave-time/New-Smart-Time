# PB04 development progress

Smart Time and Leave Assistance · MPMT-10 · 17–18 December 2026

> **Update of 20 December 2026.** PB04 was merged into `main` with pull request 6 on 18 December 2026. The text below was written before that.

## Inspection and recovery point

- The starting branch fix/pre-pb04-corrections and its remote were at 2116eb2, one commit ahead of main at 1fe2e22. Seven tracked files were edited and nine were untracked. Nothing was staged.
- A private backup outside Git holds all 16 inputs, a binary diff, branch and status details and a consistent SQLite snapshot. The file hashes, diff, 23 table contents, foreign keys and integrity checks matched before and after the branch switch.
- No local or remote branch named feature/pb04-timesheet-submission existed. It was created at 2116eb2. All changes were preserved.
- Baseline check, migration dry run, migration check, showmigrations, test --verbosity 2 and check_records succeeded. All 286 tests passed. Migration 0007 was already applied. Eleven weeks and four projects reconciled.
- The in-memory reproduction confirmed an editable pending total, status reversal, event deletion, invalid extra and draft events, stale recipient and date, and HTTP 500 on both sides of commit. The mobile header splits words.
- The original test of the exact six parent triggers must retain those six and expect the added guards. The old race fixture reset conflicts with permanent evidence. Only the test cleanup may remove test evidence after assertions.

## Checkpoints

1. D01 and D02 have model validation, SQLite guards, explicit legacy records and read-only diagnostics. D03 signs employee, manager, Monday, amounts and work. D04 differentiates rollback and uncertain commit without a post-commit read. D05 keeps mobile labels intact. The 24 original submission tests and 28 new regression cases passed in targeted runs.
2. The first insert guard occasionally rejected a real submission because the SQLite clock lagged Python. Reproduced on a disposable database. The final 0008 allows a one-second clock tolerance and still requires exact agreement between transition and event times.
3. Clean test migrations succeeded. Two disposable upgrades verified the original data and guards, reversal to 0007, upgrade with a prior event and refusal of an inconsistent event. Only then was the development database migrated forward to 0008. All original portal rows and all 34 triggers matched the backup. Only migration, permission and content-type metadata changed in existing tables.
4. Chrome exercised 21 workflow checks and six widths. The first harness attempts stopped on a browser context and a sign-out selector. Both harness issues were corrected and a fresh run completed. See Evidence/browser-verification.json. Browser automation is separate from human QA.
5. The 314-test suite passed twice on 17 December. All 286 original names remained. Fifteen rounds of four concurrency tests succeeded. The separately executed deployment assessment had seven warnings.

## 18 December 2026 · Resumed from the verified index

The branch and all staged source files were compared with the private snapshot again. The original implementation is preserved in 1f3b1ae, the data protections in 1e79498 and the remaining corrections and tests in 08a996e. The fresh delivery run at 07:30 Colombo time passed all 314 tests. The working database passed check_records again. All five workbooks opened in Excel. The five editable diagrams and their PDF exports were inspected.

## Local verification and handover

- The final plain test run passed all 314 cases in 36.715 seconds. This was the fourth complete corrected run. Development checks found no pending migration, model drift, broken foreign key or changed prior application row. Migration 0007 still matches its private backup.
- The disposable QA setup was tested with a generated temporary password and the server launch intercepted. Its four starting weeks and four projects passed check_records. The development database has 11 weeks. The actual automated browser workflow used an isolated server. No human case was marked as executed.
- All 22 source examples in the 34-page guide matched 08a996e. The package check read all 74 files including 53 PDF pages, five Excel workbooks, five diagram sources and 18 screenshots. Internal links resolved. The drafts are local. GitHub links to the proposed feature branch depend on publication.
- The earlier brief gives 16/20. The original individual score sheet was unavailable. The 20 local checks map the previous test behaviour and reproduced defects to the corrected results. No claim of a directly comparable completion percentage or independent sign-off is made.
- The documentation commit can be identified with `git log -1 -- docs/PB04`. Check `git status -sb` and both remote branches again on resumption. The earlier correction branch must be accounted for before integration.

## Next checkpoint

Seek owner approval for a standard push of feature/pb04-timesheet-submission to origin. PR creation, Jira edits and merge require separate authority. Independent verification, M01–M25 and the policy decisions in Business-Rules.md remain open. PB05 has not started.

No push, pull request, Jira update or merge is authorised by this record. Preserve the feature and correction branches.
