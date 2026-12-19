# Developer test report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.3 · 19 December 2026

> **Automated and browser checks passed on the corrected version. Manual QA and a second independent review are open.** Every result here was really produced on 19 December 2026. The outputs are in [Evidence](../Evidence/).

## 1. Environment

Windows 11, Python 3.14.6, Django 6.0.11, SQLite 3.50.4, Chrome 159. Tests use Django's own test database. Browser checks used a separate database and a separate sample file.

## 2. Results

| Check | Result | Evidence |
| --- | --- | --- |
| `manage.py check` | No issues | `automated-tests.txt` |
| `makemigrations --check --dry-run` | No changes detected | `automated-tests.txt` |
| `migrate --check` | Nothing pending | `automated-tests.txt` |
| Migrations 0012 and 0013 and the sample loader on a fresh copy of the real database | All older records identical. 23 missing project IDs filled. `check_records` finds no differences | `database-copy-check.txt` |
| Complete test suite | **462 passed, 0 failed** | `decisions-check.txt` |
| Complete test suite on the version before, `dafd63c` | 458 passed, 0 failed | `automated-tests.txt` |
| Browser checks | **40 passed, 0 failed** | `browser-checks.txt`, screenshots |
| Sample data against a separate calculation | 6 runs, 7 sets of figures and all 26 saved records equal | `sample-data-comparison.txt` |
| Deliberate faults | 42 of 42 noticed | `fault-check.txt` |
| First 19 review tests on the first version, `afc5be8` | 16 fail: 13 because of the findings, 3 because the new column is missing there. 3 check behaviour that was already correct | `review-tests-before-fix.txt` |
| 8 newer review tests on the version before them, `ea4ca03` | 7 fail. 1 checks behaviour that was already correct | `review-tests-before-fix.txt` |
| 4 tests for N03 and PB11 on the version before them, `f42cf15` | 3 fail. 1 checks behaviour that was already correct | `decisions-check.txt` |

After N03 and the PB11 correction, only the complete test suite, the check for missing migrations and the PB11 steps on a copy of the database were run again. The other results are from `dafd63c`.

## 3. New tests

| File | Tests | Checks |
| --- | ---: | --- |
| `test_pb12_collection.py` | 39 | Matching, duplicates, left-out records, run history, command |
| `test_pb12_database.py` | 16 | Constraints, triggers, admin, all three upgrades, overlapping runs |
| `test_pb12_progress.py` | 27 | Figures, page, button, access, privacy |
| `test_pb12_workflow.py` | 4 | The complete workflow, independence of timesheets, the message after a rename |
| `test_pb12_review.py` | 27 | The ten fixed findings of the independent review, and the sample loader |
| **Total for PB12** | **113** | |
| `test_pb11_name_reuse.py` | 3 | PB11: Load Jira tasks when a project name is used again |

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
| Migration 0012, then 0013 | No old value changed. 52 to 56 triggers, the old ones identical |
| Sample loader | 23 of 23 missing project IDs filled. Only the column `project_code` changed |
| Loader again | No change |
| Employees, projects, assignments, tasks, confirmed hours (5.00 h), drafts (19.25 h), submitted timesheets (17.00 h), older sheets | Identical |
| Links and integrity | No broken link, integrity check OK |
| First collection | 27 new. The fresh demo gives 26, because E02 is already on PR001 in this database |
| Back to 0011 | Clean |
| Activity collected before 0012 | All 27 rows kept. Hidden until the loader fills the project IDs, then visible |

Six unclear cases were tried on further copies: another ID already saved, an edited project name, a renamed project, a project that took the old name, a record added by hand, and other capital letters. No existing ID was replaced, and no unclear ID was filled.

## 6. Browser checks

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
- Migrations 0012 and 0013 on the real database. They were tested on copies only.
- Anything by QA. See the [QA handover](QA-Handover.md).
