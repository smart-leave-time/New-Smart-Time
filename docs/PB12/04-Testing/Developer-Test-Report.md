# Developer test report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

> **Developer verification on separate copies, 19 December 2026.** Human acceptance and an independent review of this version are open. The rows for `fcc0d4e` and earlier describe older runs.

## 1. Environment

Windows 11, Python 3.14.6, Django 6.0.11, SQLite 3.50.4, Chrome and Edge 159. The browser used a fresh demo database. An additional Chrome test used a separate migrated copy to create a project, edit the end date and complete it through the forms. A temporary missing path simulated file failure without modifying the sample.

## 2. Results

| Check | Result | Evidence |
| --- | --- | --- |
| `manage.py check` | No issues | `automated-tests.txt` |
| `makemigrations --check --dry-run` | No changes detected | `automated-tests.txt` |
| `migrate --check` | Nothing pending | `automated-tests.txt` |
| 0011 through 0014, sample load twice and rollback | 23 missing IDs filled. Original business values preserved. No integrity or foreign-key errors | `database-copy-check.txt` |
| Full suite | **476 passed in 160.443 s** on a clean clone of the last code commit, `4a88bdb`. Before: 471 on `fcc0d4e`, 462 on `1ed2a87` | `automated-tests.txt` |
| 5 tests for R06 to R09 on the version before them, `fcc0d4e` | 4 fail. 1 checks behaviour that was already correct | `review-corrections.txt` |
| Browser check of the changed pages | 39 of 39 passed in Chrome, six widths and keyboard | `review-corrections.txt` |
| Sample loader on the real database, after a new backup | 23 missing project IDs filled. Every other value, row, table and trigger unchanged. `check_records` found no differences | `review-corrections.txt` |
| AC03 project warning | Two focused tests failed before implementation. Both passed after the change. Draft privacy tests also passed. | `automated-tests.txt` |
| Complete test suite on the version before, `dafd63c` | 458 passed, 0 failed | `automated-tests.txt` |
| Browser checks | Chrome workflow and Edge delayed and completed pages, six widths. Earlier 40 checks were on `dafd63c` | `browser-checks.txt` |
| Sample data against a separate calculation | 6 runs, 7 sets of figures and all 26 saved records equal | `sample-data-comparison.txt` |
| Deliberate faults, first set on `dafd63c` | 42 of 42 noticed | `fault-check.txt` |
| Deliberate faults, second set on the current code | **45 of 52 noticed.** The other 7 are the known limitation R10 | `review-corrections.txt` |
| First 19 review tests on the first version, `afc5be8` | 16 fail: 13 because of the findings, 3 because the new column is missing there. 3 check behaviour that was already correct | `review-tests-before-fix.txt` |
| 8 newer review tests on the version before them, `ea4ca03` | 7 fail. 1 checks behaviour that was already correct | `review-tests-before-fix.txt` |
| 4 tests for N03 and PB11 on the version before them, `f42cf15` | 3 fail. 1 checks behaviour that was already correct | `decisions-check.txt` |

The final review also reran the four rename and import tests against `f42cf15`. Three failed on that revision. All four pass now. The earlier four-process run was not repeated.

## 3. New tests

| File | Tests | Checks |
| --- | ---: | --- |
| `test_pb12_collection.py` | 39 | Matching, duplicates, left-out records, run history, command |
| `test_pb12_database.py` | 17 | Constraints, triggers, admin, three historical upgrades, overlapping runs |
| `test_pb12_progress.py` | 35 | Figures, page, button, access, privacy, Delayed at local midnight, with every saved status and on all three pages |
| `test_pb12_workflow.py` | 4 | The complete workflow, independence of timesheets, the message after a rename |
| `test_pb12_review.py` | 30 | Review cases including the manager recheck, loader, run coverage and unusable project names |
| **Total for PB12** | **125** | |
| `test_pb11_name_reuse.py` | 5 | PB11: Load Jira tasks when a project name is used again |

Eight PB12 tests of the first version were adapted, because PB02 records now match by project ID and no longer by name. No check was removed. The upgrade test for migration 0012 now names 0012 as its goal, because 0013 is newer. The 346 tests of earlier stories were not changed.

## 4. Sample data

| Step | Read | New | Already collected | Invalid | Unmatched | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First collection of a fresh demo | 46 | 26 | 2 | 4 | 9 | 5 |
| The same again | 46 | 0 | 28 | 4 | 9 | 5 |
| PR001 after adding E02 and a test runner | 31 | 3 | 18 | 3 | 2 | 5 |
| PR001 again | 31 | 0 | 21 | 3 | 2 | 5 |
| PR001 with E02 inactive | 31 | 0 | 21 | 3 | 2 | 5 |
| PR002 after completion | 5 | 0 | 4 | 0 | 1 | 0 |

The first draft expected 23 new and 11 unmatched, because it used 46 other records. The number of records is still 46: 23 from PB02 and 23 from the new file. These numbers are valid until 15 January 2030, the date of one sample commit in the future.

## 5. Check on a copy of the real database

| Check | Result |
| --- | --- |
| Migrations through 0014 | The original 52 trigger definitions survived. Of the 56 at 0013, three PB12 checks were strengthened. Final total 59 |
| Sample loader | 23 of 23 missing project IDs filled. Only the column `project_code` changed |
| Loader again | No change |
| Employees, projects, assignments, tasks, confirmed hours (5.00 h), drafts (19.25 h), submitted timesheets (17.00 h), older sheets | Identical |
| Links and integrity | No broken link, integrity check OK |
| First collection | 27 new. The fresh demo gives 26, because E02 is already on PR001 in this database |
| Back to 0011 | Clean |
| Activity collected before 0012 | All 27 rows kept. Hidden until the loader fills the project IDs, then visible |

An edited title or hours now also prevent ID backfill. Six earlier cases were tried on further copies: another ID already saved, an edited project name, a renamed project, a project that took the old name, a record added by hand, and other capital letters. No existing ID was replaced, and no unclear ID was filled.

## 6. Browser checks

The current Chrome run checked sign-in, project setup, 1 of 3 tasks done, employee visibility, keyboard collection, failures, privacy and submission. E01 reviewed 11 suggestions and submitted 3.75 h. Open progress in Chrome and completed progress in Edge fit 320, 375, 390, 768, 1024 and 1366 px. No page script errors occurred. The existing favicon request returned 404.

After the corrections R07 and R08, Chrome checked the project list, the project page and the progress page again at the same six widths: 39 of 39 checks passed. The new link to the tasks works with the keyboard, the two labels never overlap, and the employee page shows no Delayed.

The following B-numbers refer to the earlier Chrome run.

| Area | Checks | Examples |
| --- | --- | --- |
| Navigation and reading | B01 to B05, B16 | Opening and reloading the page saves nothing |
| Collecting | B06 to B11 | Scheduled command, keyboard, double click |
| Figures | B07, B12, B13 | 60%, 11.50 h, 92% |
| Screens | B14, B15, B17, B30 | 320, 375, 390, 768, 1024 and 1366 px |
| Access | B18 to B22 | Other manager, unknown project, employee |
| Workflow and privacy | B23 to B28 | Suggestion, draft, submission |
| Failed and completed states | B29, B31 | Old figures stay |
| Script errors | B32 | None |

## 7. Simultaneous runs

| Test | Result |
| --- | --- |
| Two threads in the automated test | 26 and 0 new, 26 saved, two successful runs |
| Four separate processes on a file database | 26, 0, 0 and 0 new, 26 saved, four successful runs |

## 8. Not tested

- Firefox, Safari, real phones and screen readers.
- A registered Windows or Linux schedule. The task definition was only built in memory.
- Very large amounts of data.
- A collection in the real database. It was done on copies only.
- The seven rules of R10 in the automated tests. See [Implementation notes](../03-Development/Implementation-Notes.md), section 7.
- Anything by QA. See the [QA handover](QA-Handover.md).
