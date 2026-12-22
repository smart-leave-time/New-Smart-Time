# Regression test report

> **Manual QA update · 22 December 2026**  
> Nusaiba (QA) manually tested all 158 Sprint 1 cases across seven features. **157 passed and 1 failed.** See the [team summary](../README.md#manual-qa). The original review below records the status at the time of review. Formal sign-off remains separate.

Sprint 1 review · 20 December 2026 · developer evidence, not a QA sign-off

This is the only document that holds the current test numbers. Other documents link here.

## 1. Results at a glance

| Tree | Branch | Tests | Result | Time |
| --- | --- | --- | --- | --- |
| `main` before this review (commit 510cc09) | `main` | 476 | OK | 317 s |
| PR #12 and PR #13 merged locally | `sim/pr13-into-pr12` | 476 | OK | 196 s |
| Sprint 1 with the corrections | `fix/sprint1-corrections` | **506** | OK | 207 s |
| Sprint 2 (provisional: leave data) | `feature/pb07-leave-data` | **515** | OK | 230 s |

Every run also had `manage.py check` with no issues, and `makemigrations --check` with no changes.

### Why the numbers differ

| From | To | Reason |
| --- | --- | --- |
| 476 | 476 | PR #12 and PR #13 change only documents and one path in a test. The PB02 sample workbook is found at `docs/PB02/01-Requirements/PB02-Sample-Data.xlsx` in the merged tree, and the suite passes |
| 476 | 506 | 30 new tests: 23 for the corrections of this review, 2 for the loader fixes of the independent session, and 5 added after the review of pull request 14 (two for Jira matching, three for the connection setting). See table 3 |
| 506 | 515 | 9 tests of the leave data (`portal/test_pb01_leave_data.py`). They moved with the leave feature to the Sprint 2 branch |

The earlier local working copy passed **510 tests**. Nine of them test the leave data, which Option B moved out of Sprint 1. The first Sprint 1 branch therefore had 501. Five tests were added after the review of pull request 14, so Sprint 1 now has **506** and Sprint 2 has **515** (506 + 9). **No test was removed or made weaker.** A few existing tests were adjusted on the Sprint 1 branch, because they asserted the old behaviour (the Jira matching) or used a renamed constant. Each adjustment is explained in its commit message.

## 2. Test count after each commit

Each commit of `fix/sprint1-corrections` was checked out alone and run with `check`, `makemigrations --check` and the full test suite, so any commit can be used as a base.

| # | Commit | Subject | Tests | Result |
| --- | --- | --- | --- | --- |
| 1 | `ed169a8` | Define Sri Lanka time and the 168-hour week once | 476 | OK |
| 2 | `90d5221` | One role decorator, one retry helper, one error text; refused entry shows the portal page | 478 | OK |
| 3 | `25fbbd4` | PB01: created and updated dates in Sri Lanka time | 479 | OK |
| 4 | `847617a` | PB11: an inactive member never receives a new task (migration 0015) | 487 | OK |
| 5 | `d422bb1` | PB11: match Jira work by project ID and name | 489 | OK |
| 6 | `7c4ec7b` | PB12: REPLACE cannot skip the delete rules, linked IDs fixed (migration 0016) | 497 | OK |
| 7 | `2b1af95` | Loaders refuse sample IDs that belong to other data | 499 | OK |
| 8 | `4216677` | PB03: opening hours explained and tested | 501 | OK |
| 9 | `e92c18e` | Admin: one view-only base; unused import removed | 501 | OK |
| 10 | `2628bb0` | Tests: Jira work of another project or without an ID is never shared | not run alone | The branch tip below was run |
| 11 | `740a5eb` | Comment of `load_pb02_data` corrected (leave balances) | not run alone | The branch tip below was run |
| 12 | `7c2cd78` | Tests: every application connection has recursive triggers on | 506 at this tip | OK |

## 3. The new tests

| File | Tests | Protects |
| --- | --- | --- |
| `test_sprint1_views.py` | 2 | A refused entry action shows the portal's "Access denied." page, also to a manager |
| `test_sprint1_dates.py` | 1 | Created and updated dates are days in Sri Lanka |
| `test_sprint1_inactive_members.py` | 8 | An inactive member is not offered, cannot be saved in the form, the model or the database, and keeps older tasks |
| `test_sprint1_jira_matching.py` | 4 | Jira work without a project ID is not given to a project of the same name. A name used again after a rename gets only the work with its own ID, and work with another project's ID is never loaded |
| `test_sprint1_linked_records.py` | 11 | REPLACE keeps IDs and delete rules, linked IDs do not change, 0014 to 0016 and back keep every row and trigger. The connection of the application, a new connection and the connection of another thread have `recursive_triggers` on |
| `test_sprint1_loaders.py` | 2 | The two loaders refuse sample IDs that belong to other data |
| `test_sprint1_opening_hours.py` | 2 | Opening hours are kept, counted once and explained |
| **Total** | **30** | |

### Do the new tests fail on the old code?

The test file of the review (23 tests) was run on the code of `main`. **15 distinct tests failed** and all 23 passed after the correction. The other 8 protect rules that already worked and had no test before. The two loader tests failed before the fix of the independent session, and pass now.

| Group | Failed before | Reason |
| --- | --- | --- |
| Sent week and REPLACE | 1 + 3 | Entries and items could be replaced |
| Refused entry | 2 | Plain 403 page |
| Detail dates | 1 | Dates in UTC |
| Inactive member | 4 | New tasks for an inactive member |
| Unidentified Jira work | 2 | Reused name |
| Opening hours | 1 | Missing text |
| Upgrade | 1 | 0014 to 0016 and back |

## 4. Do the tests notice a missing rule? (mutation check)

On a scratch copy, 18 rules were removed one at a time, and the test that should notice it was run. **All 18 were noticed. No rule exists that no test notices.**

| Group | Rules removed |
| --- | --- |
| PB11 | active member in the form, in Load Jira tasks, in the model, in the INSERT trigger, in the UPDATE trigger; the exception for old tasks; project ID and project name in Jira matching (8 rows) |
| PB12 | ownership check of Collect; replacement through the meeting link and through the Jira link; run ID change; the REPLACE switch; linked IDs (6 rows) |
| PB01, PB03 | the two value triggers of the Sprint 2 leave data (these belong to the Sprint 2 branch); Sri Lanka dates; the denied page (4 rows) |

## 5. The REPLACE probe

SQLite's `INSERT OR REPLACE` deletes a row without running the delete triggers, unless `recursive_triggers` is on. A script tried harmful statements (an insert with the same ID or key, an update of an ID) on projects, project activities, submissions and the other protected tables, under each combination of the two settings.

| Setting | Rows lost |
| --- | --- |
| Before: `foreign_keys` on, `recursive_triggers` off (the portal's old setting) | **25** |
| After: `foreign_keys` on, `recursive_triggers` on (the portal now) | **0** |
| `foreign_keys` off (not a portal setting) | 2 still lost. This needs a connection that turns the keys off and is not reachable from the portal |

## 6. Database checks (on copies, never on the real file)

| Check | Sprint 1 branch | Sprint 2 branch |
| --- | --- | --- |
| Fresh database: `migrate`, both loaders, `check_records` | OK. 62 triggers, 26 tables, 249 rows. "4 timesheets and 4 projects. No differences" | OK. 64 triggers, 28 tables, 266 rows |
| Loaders run twice | 0 changes the second time | 0 changes the second time |
| `PRAGMA integrity_check`, `foreign_key_check` | ok, 0 problems | ok, 0 problems |
| Copy of the real database (at 0014): `migrate --check` before | Exit 1 (migrations waiting) | Exit 1 |
| `migrate` on the copy | Applies 0015 and 0016 | Applies 0015, 0016 and 0017 |
| Old rows after `migrate` | 262 rows: 0 changed, 0 lost | 262 rows: 0 changed, 0 lost |
| Triggers after `migrate` | 59 → 62 | 59 → 64 |
| `check_records` after `migrate` | "11 timesheets and 4 projects. No differences" | Same |
| Collection run twice | 23 new, 6 already there; then 0 new, 29 already | Same |
| `migrate` back to 0014 | The 59 triggers and all 262 rows are exactly as before | Same (8 permission rows and 2 content type rows of the leave models remain; they are harmless) |

The real `db.sqlite3` and `db.sqlite3.backup-pb12` were not opened for writing. Their SHA-256 values were the same before and after the review.

## 7. Browser checks

A script drove a real browser against a copy of the project (the sample accounts with random, throw-away passwords) and checked sign-in, access rules, suggestions, decisions, manual hours, sending a week, projects, progress, the session, the keyboard and the admin.

| Branch | Browser | Checks passed | Failed | Script or console errors |
| --- | --- | --- | --- | --- |
| `fix/sprint1-corrections` | Chrome | 79 | 0 | none |
| `fix/sprint1-corrections` | Edge | 79 | 0 | none |
| `feature/pb07-leave-data` | Chrome | 82 | 0 | none (3 extra checks for the leave admin pages) |

Each page was also checked for sideways scrolling from 320 to 1366 pixels wide. After each run `check_records` reported "No differences found".

These checks are the developer's. They do not replace the manual QA workbooks, which were pending at the time of this developer review.

## 8. Documents

| Check | Result |
| --- | --- |
| Relative links in all Markdown files | 144 Markdown files, 840 relative links, 0 broken |
| PDF copies regenerated (11 of PB12) | All words of the Markdown file are present |
| Workbook path used by `test_pb02_suggestions.py` | Exists in the merged tree |

## 9. Not tested

- Real Jira and calendar tools: the project uses sample data only.
- A multi-user load: the retry for "database is locked" is tested with a simulated lock, not with a crowd.
- Safari and Firefox.
- Manual QA was outside this developer run. See the update above.
