# PB-03 developer test report

**15 December 2026 · Developer verification passed · Independent QA pending**

Local working tree on `feature/pb03-timesheet-confirmation` over `30a95b3`, including local Stage 02. The base commit alone cannot reproduce the result. Windows PowerShell, Python 3.14.6, Django 6.0.11, SQLite 3.50.4. All Django test writes were isolated. No shared data reset, new dependencies, migrations or changes to earlier tests in this pass.

## Reproduce the checks

Run in the project root with the existing virtual environment active. The test runner builds and removes its own database.

| Command | Before Stages 03–07 | Stage 06 after fixes |
| --- | --- | --- |
| `python manage.py check` | 0 issues | 0 issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected | No changes detected |
| `python manage.py migrate --check` | Silent, exit 0 | Silent, exit 0 |
| `python manage.py test` | 141 passed in 14.364 s | 178 passed in 20.104 s |

All eight commands exited 0. Both full runs reported zero failures, errors or skips. The Stage 07 repeat of all four checks also passed with 178 tests in 19.840 seconds. Focused tests are part of the suite. Do not add their counts again.

| Suite | Count | What was checked |
| --- | ---: | --- |
| Existing PB-01 | 57 | Sign-in, roles, account separation, dashboard, saved access and persistence |
| Existing PB-02 | 67 | Workbook sources, week selection, generation, rendering, warnings and concurrency |
| `portal.test_pb03_data` | 17 | Model rules, direct writes, migration, previous triggers, preserved hours |
| `portal.test_pb03_decisions` | 12 | Confirmation, explicit corrections, rejection, original values, stale tabs, access, limits, atomic rollback |
| `portal.test_pb03_manual` | 11 | Replay and conflict, date boundaries, ownership, locked sheets, decimals, history and combined totals |
| `portal.test_pb03_ui` | 8 | Bound forms, invalid input, day warnings, CSRF, completed review and lock handling |
| `portal.test_pb03_workflow` | 6 | Changing access, independent users, overlapping activities, navigation and simultaneous SQLite requests |

## Defect found and fixed

The initial workflow run passed five cases and failed `test_two_different_saves`. One of two separate manual submissions was lost to SQLite contention. A redirect alone did not prove the row was saved. The write handler now retries the entire transaction on a lock, reading the current draft again. A persistent lock returns 503 with retry advice after six attempts. Other operational errors propagate. The fixed workflow and UI suites passed 14 tests in 1.957 s. A further concurrency run passed both cases in 0.497 s. One repeated UUID on TS04 gave 3.25, two different IDs gave 4.50. The database remains SQLite, so sustained contention is still possible.

## Browser automation actually performed

A temporary Playwright harness launched headless Google Chrome 159.0.8154.59 against Django’s static live server. It asserted that SQLite was in memory, loaded the demo fixtures there and used temporary private credentials. It fixed only the test clock to 12 December 2026 at noon in Asia/Colombo. It was run again after the retry fix.

| Check | Observed |
| --- | --- |
| 375, 768, 1024, 1366, 1440 px | No horizontal page overflow or measured sibling overlap in the tested draft, invalid form and saved states. Desktop and mobile screenshots visually reviewed. |
| Mobile keyboard | Changed the Monday edit, used Tab to reach Save and Cancel, then Enter to cancel at 375 px. Recorded time remained 0.00. |
| E01 sequence | Began with nine rows. MT01 gave 0.50. Monday JT01 at 2.50 on Internal gave 3.00 and preserved Portal. Rejected JT02 stayed at 3.00. Manual zero showed the field error with date retained. Portal 1.25 on Tuesday gave 4.25. |
| Persistence | Reload and two Load Week requests retained four saved lines. Detail showed 4.25, dashboard 12.25. Sign-out prevented access. New login without JavaScript retained all four lines. |
| Old sheets and role | TS01 had no entry forms. TS04 gained 1.25 in isolation to reach 3.25 without JavaScript. M01 displayed 10.00 and received HTTP 403 for My Timesheet. |

The browser requested an absent favicon (404). No entry action depended on it. This was automated Chrome evidence only. Browser automation ran outside the project and is not installed by requirements.txt. Other browsers, physical devices, screen reader use and extended load remain unverified.

## Data and scope

The local `db.sqlite3` SHA-256 stayed `ef4512cb8ec20f2b0a474f3e4861fe313e3b98414ef17b33d750e28b788a981e`. Ten sheets, 19.00 recorded, 14 unconfirmed, zero manual rows. Integrity ok, no foreign key problems. Portal migrations 0001–0005 applied and 22 triggers present. No changes to stored records.

All 56 manual scenarios are Pending. Test on a fresh isolated QA database. The proposed daily maximum and Q17 reopening result are not current acceptance requirements. No independent test result, BA approval, deployment or merge is claimed.

Use the [manual workbook](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/04-Testing/Reports/Stage-06-Manual-Testing.xlsx). Browser evidence includes the [starting desktop week](Evidence/before1366.png), [phone error](Evidence/invalid375.png) and [recorded work](Evidence/after1366.png).
