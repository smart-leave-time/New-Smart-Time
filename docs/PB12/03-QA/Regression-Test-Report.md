# Regression test report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Nusaiba, QA · v2.2 · 19 December 2026

> **Automated results only.** They were produced by the developer's side. Manual regression (check M23) is open.

## 1. Result

**346 of 346 existing tests pass with the PB12 code.** No test of an earlier story was changed, weakened or removed. With the 112 new tests, 458 of 458 pass.

| Run | Tests | Failed |
| --- | ---: | ---: |
| Before PB12, commit `2ea1c87` | 346 | 0 |
| Existing tests with PB12 code | 346 | 0 |
| Complete suite with the first PB12 version | 429 | 0 |
| Complete suite after the first corrections | 449 | 0 |
| Complete suite after F10, F11 and the loader correction | 458 | 0 |

Eight tests **of PB12 itself** were adapted to the corrections, because PB02 records now match by project ID and no longer by name.

## 2. What was protected

| Story | Must still work | How it was checked |
| --- | --- | --- |
| PB01 Sign-in and access | Roles, reporting lines, private drafts | Existing tests and browser checks B18 to B22 |
| PB02 Suggestions | Same suggestions with and without collection | Existing tests, `test_timesheet_never_waits_for_collection_or_the_manager` |
| PB03 Review | Confirm, edit, reject, manual entry | Existing tests and browser check B24 |
| PB04 Submission | Submit, lock, totals | Existing tests and browser check B28 |
| PB11 Projects | Create, connect, assign, tasks, Load Jira tasks | Existing tests, `test_load_jira_tasks_still_works_and_keeps_manager_decisions` |

## 3. Database

| Check | Result |
| --- | --- |
| Rows in all existing portal tables after migrations 0011 to 0013 | Unchanged. 0012 adds one empty column to the two PB02 tables. 0013 adds triggers only |
| Confirmed hours, drafts, submitted and older timesheets on a copy of the real database | Identical after the migrations and the sample loader |
| The 46 existing triggers | Unchanged. 10 were added |
| `check_records` on a copy of the real database after 0013 and the sample loader | 11 timesheets and 4 projects, no differences |
| `makemigrations --check` | No changes detected |
| Existing migrations 0001 to 0010 | Not edited |

## 4. Existing files that changed

| File | Risk | Why it is acceptable |
| --- | --- | --- |
| `portal/models.py` | Medium | New classes at the end. One new check in `WorkEnvironment`, only for tools with collected activity. One new empty field, `project_code`, in the two PB02 models |
| `load_pb02_data.py`, `pb02_data.json` | Low | The sample loader also saves the project ID. Suggestions do not use it. Edited records and existing IDs are not changed. An ID is used only if the project has the same name in this database |
| `portal/views.py`, `portal/urls.py` | Low | Only additions |
| `portal/admin.py` | Low | Two new view-only lists |
| `portal/static/portal/portal.css` | Low | New section at the end. Project page checked at 320 and 1366 px |
| `project_detail.html` | Low | One new button |

## 5. A risk in PB11 that is not caused by PB12

**Load Jira tasks** finds tasks by project name. If a name is used again after a rename, tasks can be loaded into the wrong project. PB12 did not cause this and did not change it. In the current database no task is in the wrong project. The investigation is in the [Implementation notes](../02-Developer/Implementation-Notes.md), section 8.

## 6. Not checked

Firefox, Safari, real phones and screen readers were not tested. The manual regression check M23 has not been done.
