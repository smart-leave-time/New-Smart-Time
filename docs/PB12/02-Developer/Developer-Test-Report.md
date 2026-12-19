# Developer test report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.1 · 19 December 2026

> **Automated and browser checks passed on the corrected version. Manual QA and a review of the corrections are open.** Every result here was really produced on 19 December 2026. The outputs are in [Evidence](../Evidence/).

## 1. Environment

Windows 11, Python 3.14.6, Django 6.0.11, SQLite 3.50.4, Chrome 159. Tests use Django's own test database. Browser checks used a separate database and a separate sample file.

## 2. Results

| Check | Result | Evidence |
| --- | --- | --- |
| `manage.py check` | No issues | `automated-tests.txt` |
| `makemigrations --check --dry-run` | No changes detected | `automated-tests.txt` |
| `migrate --check` | Nothing pending | `automated-tests.txt` |
| `check_records` on a copy of the real database after migration 0012 | 11 timesheets, 4 projects, no differences | `migration-0012-check.txt` |
| Complete test suite | **449 passed, 0 failed** | `automated-tests.txt` |
| Browser checks | **40 passed, 0 failed** | `browser-checks.txt`, screenshots |
| Sample data against a separate calculation | 6 runs, 7 sets of figures and all 26 saved records equal | `sample-data-comparison.txt` |
| Deliberate faults | 30 of 30 noticed. One only after its test was corrected | `fault-check.txt` |
| Review tests on the old code | 16 of 19 fail: 13 because of the findings, 3 because the new column is missing there. 3 check behaviour that was already correct | `review-tests-before-fix.txt` |

## 3. New tests

| File | Tests | Checks |
| --- | ---: | --- |
| `test_pb12_collection.py` | 39 | Matching, duplicates, left-out records, run history, command |
| `test_pb12_database.py` | 15 | Constraints, triggers, admin, both upgrades, overlapping runs |
| `test_pb12_progress.py` | 27 | Figures, page, button, access, privacy |
| `test_pb12_workflow.py` | 3 | The complete workflow and independence of timesheets |
| `test_pb12_review.py` | 19 | The eight fixed findings of the independent review |
| **Total** | **103** | |

Eight PB12 tests of the first version were adapted, because PB02 records now match by project ID and no longer by name. No check was removed. The 346 tests of earlier stories were not changed.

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

## 5. Browser checks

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

## 6. Simultaneous runs

| Test | Result |
| --- | --- |
| Two threads in the automated test | 26 and 0 new, 26 saved, two successful runs |
| Four separate processes on a file database | 26, 0, 0 and 0 new, 26 saved, four successful runs |

## 7. Not tested

- Firefox, Safari, real phones and screen readers.
- A registered Windows or Linux schedule. The task definition was only built in memory.
- Very large amounts of data.
- Extreme test counts (F10). The page is known to stop with an error.
- Migration 0012 on the real database. It was tested on a copy only.
- Anything by QA. See the [QA handover](QA-Handover.md).
