# PB05 delivery report

This records the initial delivery through `7776e18`. The subsequent [targeted final review](../04-Testing/Targeted-Final-Review.md) fixes returned-cycle integrity and timestamp-based latest selection, and adds migration 0018. Its exact final-commit full-suite result is recorded in PR #18 and the final review response; the original counts and AST comparison below are historical.

PB05 developer implementation is complete. Formal BA acceptance and independent human QA remain pending. Main has not been merged and the original database has not been updated.

## 1. Development stages

Stages 00–06 and 08–11: complete for developer delivery. Stage 07: actual developer browser verification complete, independent human scenarios pending. Stage 09 is a prepared QA handover, not QA acceptance. Stage 12: complete. [PR #18](https://github.com/smart-leave-time/New-Smart-Time/pull/18) is open, mergeable and unmerged, targeting unchanged main 17327c2. A final documentation-only commit records this publication.

## 2. Acceptance criteria implemented

Manager approval/return with reason; Needs correction display; owner-only permitted corrections; repeated resubmission; approved totals once; current-manager authorization; immutable submission/entry/review history. See Acceptance-Criteria.md and Requirements-Traceability.md in the PB05 documentation.

## 3. Actual verification

System, migration consistency, fresh installation, read-only diagnostics, copied-database upgrade/reversal, integrity checks, access/CSRF/stale/concurrency tests and real Chrome/Edge workflows passed. Raw evidence is in ../04-Testing/Evidence. The exact tested code commit is `a4550dd60684a19c480df81a1029f39e58b3ee6c`.

## 4. Confirmed implementation decisions

Existing internal rejected value; repeated cycles; returned-only manual add/edit/remove and suggestion reopening with immutable snapshots; current manager at review time; pending-only manager details; all-week own/current-team approved totals; legacy pending review blocked without invented evidence; 2,000-character reason; original reviewers/reasons visible to the owner and current authorized manager.

## 5. Remaining formal BA decisions

Formal acceptance of these implementation choices remains pending. Unrelated existing Sprint 1 BA questions remain open. Nothing here claims BA or Product Owner sign-off.

## 6. Files

Application changes are in models, forms, views, URLs, entries/submission services, new reviews.py, admin, check_records, portal templates/CSS and the new migration. New PB05 workflow/race/migration tests and a test-only fixture helper are included. Existing tests retain coverage while using legitimate editable fixtures or explicitly scoped historical imports. Requirements, six diagrams, developer notes, QA workbooks/evidence/scripts, root README and documentation/diagram indexes are updated. The PR diff is the complete file manifest; personal study/tool/database files are excluded.

## 7–9. Database model, migration and historical integrity

New TimesheetReview: one immutable decision per real TimesheetSubmission, with original reviewer/time/reason. New SubmissionSnapshot: one immutable ordered JSON entry snapshot per submission, with honest capture provenance. Submission IDs identify versions; no duplicate version counter or duplicate returned status is created.

Migration `0017_pb05_review_cycles` depends on `0016_pb12_linked_ids`. Historical migrations are unchanged. Old tables are not rebuilt; 74 triggers exist after installation. The original populated-copy check preserved all 112 portal rows and all 33 PB11/PB12 guard definitions. Historical-event capture and safe/unsafe reversal are covered separately. Original database/backup hashes remain unchanged. PB07's provisional 0017 requires future reconciliation and remains separate.

## 10–12. Automated counts

Baseline: **506 passed**, 192.725 s. New PB05: **57** (50 workflow/security/database, five real races, two isolated migration tests). Final suite: **563 passed**, 214.293 s at a4550dd.

## 13–14. Browser and manual QA

Chrome 159.0.8154.113: **70/70**. Edge 159.0.4402.72: **70/70**. Widths 375/768/1024/1366/1440 passed overflow checks; no JavaScript exceptions. Screenshots and named checks are supplied. All **32 independent human scenarios remain Pending**, and the sign-off template is unsigned.

## 15–16. Documentation consistency and limitations

Detailed/combined diagrams reflect actual status/cycle/role/history behavior. Sources and original images remain identifiable. Legacy pending sheets remain read-only for review; status-only returns do not authorize correction. History captures submitted versions, not every unsent edit. SQLite is single-writer; no production-load, Firefox/Safari, independent accessibility or live integration claim is made.

## 17–19. Branch, commits and PR

Branch: `feature/pb05-timesheet-approval`. Requirements: `738ce8d`. Tested implementation: `a4550dd60684a19c480df81a1029f39e58b3ee6c`. PR: [#18](https://github.com/smart-leave-time/New-Smart-Time/pull/18), open and unmerged. No main merge is authorized. Published commits before this final documentation record:

```text
738ce8d1149f1ad7ebccc5c773065a2123254d27 docs(pb05): define approval and returned-timesheet requirements
a4550dd60684a19c480df81a1029f39e58b3ee6c feat(pb05): implement protected review cycles and returned corrections
7f28fe0e740eed6b553e67dba5c98e5f4a9cdacf docs(pb05): complete design, verification evidence and QA handover
acc9f45bf2413157267951b4161e08e0aa7602dd chore(pb05): normalize evidence and verify unchanged test logic
```

The final publication-record commit is visible in the PR commit history; no new application logic is included. All 83 Python module ASTs remain identical to the fully tested implementation commit; the only later test-source difference removes a trailing blank line.

## 20–21. Run and demonstrate

Clean checkout: `C:\Users\kugan\AppData\Local\Temp\Smart-Time-PB05-Development`. Use the original virtual environment's Python executable from this directory, so settings use this checkout's isolated db.sqlite3. Run migrate, both demo loaders, set E01/M01/M02 passwords interactively, then runserver. The full commands and the 4.25 → 4.00 → 4.25 two-return demonstration are in ../04-Testing/Test-Environment-Setup.md. No credentials are provided.

## 22. Updating the original database

Not performed. After separate approval, stop writers, take and verify a backup, test an isolated copy with the supplied verifier, use reviewed code, inspect the migration plan, apply only to the explicitly approved database and rerun integrity/record checks. Once PB05 history exists, recovery uses a matching pre-PB05 backup; forced reversal is prohibited. See Database-Changes.md.

## 23. Personal study guide

Outside the active Git repository: `C:\Users\kugan\AppData\Local\Temp\PB05-Personal-Study\PB05-Complete-Study-Guide.md` and `.pdf`. Includes the actual file responsibilities/code, transaction/trigger/security explanations, demonstration, troubleshooting and 20 viva questions.

## 24. Overall Sprint 1 readiness

All seven Sprint 1 features now have developer implementation on the PB05 branch, with the full regression passing. It is ready for PR review and independent QA, not formal release/BA sign-off. Sprint 2 was not started. The original folder, stash, backups, database, old branches and archived study materials were preserved.

All-record verification: 262 existing rows across 26 tables were preserved, including authentication, sessions and existing Django metadata. This includes the 112 portal rows reported above; new migration/permission metadata rows are permitted.
