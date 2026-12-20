# PB05 developer test report

**Initial delivery evidence:** the results below describe commit `a4550dd`. A later [targeted final review](Targeted-Final-Review.md) corrects two cycle-integrity defects and adds migration 0018. The PR description and final review response contain the full-suite result for its exact final commit; the initial counts/AST comparison below are historical, not claims about the corrected source.

**Tested implementation commit:** `a4550dd60684a19c480df81a1029f39e58b3ee6c`. Later delivery changes are documentation, diagrams, evidence, QA scripts and removal of one trailing blank line in a race test. All Python module ASTs were verified identical to this tested commit; application/test logic is unchanged. This is developer verification, not independent QA or formal BA acceptance.

## Results

| Check | Actual result |
| --- | --- |
| Preserved Sprint 1 baseline at 17327c2 | 506 tests, OK, 192.725 s |
| New PB05 tests | 57: 50 workflow/security/database, five real SQLite races, two isolated migration cases |
| Final full suite at a4550dd | **563 tests, OK, 214.293 s** |
| Django system check | No issues |
| makemigrations --check --dry-run | No changes detected |
| migrate --check | No unapplied migrations in the isolated development database |
| Fresh migration + both demo loaders + check_records | Passed; 74 triggers; four sample timesheets/four projects; no differences |
| Existing populated database copy | 112 original portal rows unchanged; 33 PB11/PB12 trigger definitions unchanged; safe reversal passed |
| SQLite checks | integrity_check: ok; zero foreign-key violations; foreign_keys and recursive_triggers both on |
| Chrome 159.0.8154.113 | **70 checks passed**, zero failed, no JavaScript exceptions |
| Edge 159.0.4402.72 | **70 checks passed**, zero failed, no JavaScript exceptions |
| Responsive widths | 375/768/1024/1366/1440: no horizontal overflow on manager review, employee correction and approved history |
| git diff --check | Passed before delivery commits; final Git checks are recorded in the delivery history |
| Independent human QA | **Pending**, 32 runnable scenarios |
| Formal BA acceptance | **Pending** |

Environment: Windows 11 build 26300, Python 3.14.6, Django 6.0.11, SQLite 3.50.4. Application dependencies are unchanged. Workbook/PDF/DevTools packages are external tooling only.

## Coverage and findings

Approval, return reason limits/escaping, owner-only corrections, manual add/edit/remove, suggestion reopening, repeated cycles, immutable totals/snapshots/reviews, stale cycle/form refusal, current-manager reassignment, CSRF/GET protection, approved totals, direct SQL/REPLACE, locking, rollback and imported locked states are covered.

Five races use actual separate SQLite connections: approve/approve, approve/return, return/return, duplicate resubmission, and correction versus resubmission. Simulated lock exhaustion/rollback tests also verify safe messages and absence of partial writes. These are correctness checks, not a production load benchmark.

Development found and corrected hidden dashboard messages, deferred-deletion fixture compatibility, stale migration endpoint assumptions, and an inherited direct-update gap for imported locked statuses. Existing assertions were retained; historical fixtures use a narrowly scoped test-only status-import helper, snapshots are handled in isolated cleanup, and old numeric/rename tests use draft fixtures where editing is actually permitted. Earlier failed development runs are superseded by the passing exact-commit run.

## Database and history evidence

The original database was opened read-only for SQLite backup copying. Its 112 portal rows were compared before/after upgrade; all were preserved. It contains zero real submission events, so the separate migration test additionally constructs a real pre-PB05 event, upgrades it, verifies honest migration-time snapshot capture and exact row/guard restoration on safe reversal. Another test refuses reversal after valid PB05 history without losing rows.

Original db.sqlite3 SHA-256 stayed `56073e0745817c5962598fcce3b9ca5eeb018778ff15248a7f20e5ce69610ff0`. Original backup SHA-256 stayed `3ff435b7ce8fa601fabebea9eca82ad19f00875e5cc85d0cd1ef926ee39e0d5c`. No original migration, reset or database write was performed.

## Evidence and repeatability

[Machine-readable summary](Evidence/verification-summary.json), [baseline output](Evidence/baseline-tests.txt), [final regression output](Evidence/final-regression.txt), [fresh installation/checks](Evidence/fresh-install-and-checks.txt), [populated-copy result](Evidence/existing-database-copy.json), [Chrome checks](Evidence/chrome-verification.json), [Edge checks](Evidence/edge-verification.json).

Screenshots in Evidence show each browser's manager review, returned employee view and approved history at 375/1366 pixels. Representative images were visually inspected. Browser JSON names each real check. The scripts use isolated profiles/databases and random in-memory throw-away passwords; no credentials/private database are handed over.

Re-run with [test setup](Test-Environment-Setup.md). PowerShell's captured stderr can display its native-command formatting in raw transcripts even when unittest ends OK and the process exits zero; the counts/results above are the actual completed runs.

Remaining unverified work: independent human QA, formal BA acceptance, Firefox/Safari, independent accessibility review, production load and real external integrations. PB07/Sprint 2 remain separate. No main merge or original database update has occurred.

All-record verification: 262 existing rows across 26 tables were preserved, including authentication, sessions and existing Django metadata. This includes the 112 portal rows reported above; new migration/permission metadata rows are permitted.
