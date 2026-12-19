# Implementation notes

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.5 · 19 December 2026

## 1. What was built

| Part | Result |
| --- | --- |
| Storage | 0011 adds the tables, 0012 records source identity, 0013 checks values and 0014 guards saved history and strengthens validation |
| Collection | One service for the schedule, the command and the button |
| Progress page | Overview, task progress, work activity, testing, team activity, recent activity |
| Entry point | View progress button on the existing project page |
| Admin | Two lists that staff can only read |
| Sample data | 46 records: 23 in the new file and 23 existing PB02 records. The first collection of a fresh demo saves 26: 10 from the file and 16 links to PB02 records |
| Tests | 120 PB12 tests and 5 PB11 isolation tests. All 346 earlier tests remain unchanged |
| Overdue flag | `progress_figures` calculates `is_delayed` from the project end date, Sri Lanka date and saved status. The template adds a text badge. No field, migration or task deadline is needed. BA decision D-12 remains open |

## 2. Files

**New application files**

- `portal/activities.py`, `portal/progress.py`, `portal/pb12_data.json`
- `portal/management/commands/collect_project_activities.py`
- `portal/migrations/0011_pb12_activity.py`, `0012_pb12_project_origin.py`, `0013_pb12_value_checks.py`, `0014_pb12_protect_history.py`
- `portal/templates/portal/project_progress.html`, `activity_time.html`, `run_time.html`
- `portal/test_pb12_collection.py`, `test_pb12_database.py`, `test_pb12_progress.py`, `test_pb12_workflow.py`, `test_pb12_review.py`, `test_pb11_name_reuse.py`

**Changed application files**

| File | Change |
| --- | --- |
| `portal/models.py` | New models and choices at the end. One new check in `WorkEnvironment.clean`. One new empty field, `project_code`, in the two PB02 models |
| `load_pb02_data.py`, `pb02_data.json` | The PB02 sample loader also saves the project ID. It completes older sample records that nobody edited, if the project has the same ID and name in this database |
| `portal/views.py` | Two new views, two helpers, imports |
| `portal/projects.py` | PB11. The message after a rename (N03) and a shared Jira matching rule, see section 8 |
| `portal/urls.py` | Two new addresses |
| `portal/admin.py` | Two view-only lists |
| `portal/static/portal/portal.css` | One new section at the end |
| `portal/templates/portal/project_detail.html` | One new line, the View progress button |

The behaviour of PB01, PB03 and PB04 was not changed. In PB02 only the stored project ID and its sample loader are new. Suggestions do not use it. `suggestions.py`, `entries.py`, `submission.py`, `permissions.py` and `forms.py` are untouched.

## 3. Changes to PB11 behaviour

Load Jira tasks leaves out records of other projects, see section 8. The other change concerns work environments:

A work environment with collected activity can no longer change its project, type or name. Without this rule, renaming *portal repository* would make its later records unmatched, because the file still uses the old name. A second environment with the old name could then collect the same commits again. The web link can still be changed. Environments without activity behave as before. The change is only reachable in Django admin, because the project page has no environment editing.

## 4. Choices worth knowing

| Choice | Reason |
| --- | --- |
| Meetings and Jira work are links | Sanjay's instruction at Checkpoint 01 asks for one source |
| The write lock comes before the first read | SQLite cannot wait for a lock after a transaction has started reading |
| The failed run is saved in a second transaction | The first one was undone, so a row inside it would be lost |
| `run.reasons` is not stored | It is only needed by the command. The stored counts are enough for the page |
| `type(value) is not int` for test counts | `True` is also an `int` in Python |
| A fixed `now` can be passed to the service | Tests can check "not finished yet" without waiting |
| Only one project is rechecked after the lock | A manager may complete or rename it while the run waits |
| The service checks the manager itself | A later caller could forget the check of the page (F06) |
| PB02 records need a project ID | A name can be used again by another project (F01) |

## 5. Internal code review

The code was reviewed after the first complete version. This is a self-review by the AI assistant that wrote it, not an independent review. The independent review follows in section 6.

| ID | Severity | File | Problem | Expected | Actual before the fix | Correction | Verified by |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CR-01 | Low | `project_progress.html` | Old failure warning on a completed project | No warning, since nothing new can be collected | The warning stayed forever | Hidden when the project is read-only | Browser check B31 and `test_completed_project_is_read_only_but_visible` |
| CR-02 | Low | `portal.css` | Failure warning touched the next line | Clear space | No margin | Margin added | Browser check B30 at 320 and 1366 px |
| CR-03 | Medium | `test_pb12_database.py` | The upgrade test compared with the newest migration | The test stays valid when PB05 adds a migration | It would fail later for an unrelated reason | It now compares 0010 with 0011 | `test_upgrade_keeps_every_record_and_trigger` |
| CR-04 | Low | Project wide | Browsers ask for `/favicon.ico`, which does not exist | No 404 | 404 in the server log | **Not changed.** It existed before PB12 | Browser check B32 |

**Impact.** CR-01 and CR-02 could confuse a manager. CR-03 could block a later story. CR-04 has no effect for users.

### Fault check

The assistant also put 42 deliberate faults into separate copies of the code and ran the PB12 tests on each copy. 13 are from the first version, 17 test the first corrections of section 6, and 12 test the limits, the value checks and the sample loader. The PB12 tests notice all 42.

In an earlier run with 30 faults one was **not** noticed: ignoring a name that belongs to another project. Its test was corrected then.

## 6. Independent review

Another AI tool reviewed commit `afc5be8` on 19 December 2026. Its result was **not ready for manual QA**, with 13 findings. Sanjay decided which ones to fix, approved the first eight corrections on 19 December 2026, and then also asked for F10 and F11. Historical failures are recorded for the earlier fixes. F12 was reproduced during the final review. The outputs are in `Evidence/review-tests-before-fix.txt` and `automated-tests.txt`.

| ID | Severity | Finding | State |
| --- | --- | --- | --- |
| F01 | High | Old work of a renamed project could go to another project with the same name | Fixed. Matching by project ID |
| F02 | High | A PB02 record corrected to another project stayed visible | Fixed. It is hidden |
| F03 | High | Model and database accepted a PB02 record of another project | Fixed. `clean` and trigger `pb12_activity_source` |
| F04 | Medium | Spaces were removed from employee IDs before matching | Fixed. Exact match |
| F05 | Low | A page view can write to the sign-in session | Known limitation |
| F06 | Medium | The service accepted any user as manager | Fixed. `check_manager` |
| F07 | Medium | A database that stays locked loses the failed run | Known limitation |
| F08 | Medium | A meeting moved to a later end still counted | Fixed. The end is checked again |
| F09 | Medium | Malformed content could pass, stop the run or give an error 500 | Fixed. Bad structure fails the run, a bad record is invalid |
| F10 | Medium | Extreme test counts stop the page | Fixed. At most 1,000,000 |
| F11 | Medium | The database does not check text length and whole numbers | Fixed. Three triggers in migration 0013 |
| F12 | Low | The page confused run history with current visibility | Fixed. Successful runs use finish time for coverage and the empty message reflects current visibility |
| F13 | Low | An empty `--project` collected all projects | Fixed. It is an error |

The developer reran the checks and corrected the remaining portal issues. Manual QA, BA decisions and independent sign-off remain open.

### Re-check by the same AI tool

These issues were initially documented as exceptions in v2.3. The final review reproduced them and tested the following corrections on copies.

| ID | Severity | Finding | State |
| --- | --- | --- | --- |
| N01 | Medium | SQLite could replace saved activity and linked records | Fixed for the reported writes by 0014 |
| N02 | Low | SQLite accepted NULs, invalid timestamps and source names on commits | Fixed by 0014. The collector also rejects NUL text per record |
| N03 | Low | The message after a rename said that calendar and Jira activity is matched by project name. PB12 uses the project ID | Fixed. The message speaks only about Load Jira tasks |

### The sample loader

Before the real database is changed, the loader was checked once more. It gave `PR001` to every Portal record from the sample file, without looking at the projects in the database. If PR001 is another project there, or Portal was renamed, that is a guess. Now the ID is used only if ID and name belong together in this database. Section 1 of the [Database design](Database-Design.md) lists the rules.

## 7. Known limitations

| Limitation | Effect |
| --- | --- |
| D-04 is not built | A manager cannot change the status of an existing task on the page. Only admin can do this. Adding a task changes completion too, because the total grows |
| No date for "inactive since" | Work from an inactive period could be collected after the assignment is active again |
| PB02 records name no environment | The project is certain, but the first connected calendar or Jira board is recorded |
| PB02 records without a project ID | They are unmatched. After `migrate`, run `load_pb02_data` once to complete the sample records |
| A PB02 record corrected to another project after collection | It is hidden and not moved to the new project. No portal screen can cause this today |
| All records are checked each time | Fine for sample data, slow for very large data |
| No clean-up of the run history | About 96 short rows a day |
| No scheduled task is registered | Collection starts by hand until the owner registers it |
| F05 Session | If many messages are waiting, showing a page can save the sign-in session. Business data does not change |
| F07 Long lock | If the database stays locked for the whole run and the second attempt, the failed run is only in the log. The initiating manager sees a warning, but the history has no row |

## 8. Corrected risk in PB11: Load Jira tasks

Sanjay first asked for an investigation, and decided on 19 December 2026 to correct PB11. The steps were repeated with the real pages on a copy of the current database. The outputs are in `Evidence/pb11-name-matching.txt` and `Evidence/decisions-check.txt`.

**Cause.** `load_jira_tasks` in `portal/projects.py` found the Jira records of a project only by its name. A name can be used again after a rename.

**What had to happen.** One manager renames a project. Another manager gives the old name to a project, or creates a new project with it, and selects **Load Jira tasks**. Other capital letters make no difference.

| Question | Result on the copy, before the correction |
| --- | --- |
| What went wrong? | M01 renamed Portal. M02 renamed Analytics to Portal and loaded 7 tasks of PR001 into PR003 |
| What could the second manager see? | IDs, titles and a simple status (To do or In progress) of the first project's tasks. No hours and no dates |
| What if the employee had moved to the second team? | The 7 tasks were assigned to this employee and appeared in My projects |
| What else was wrong? | Completion, also on the PB12 page. With one finished task, added to PR003 for this test, it fell from 100% to 12.5% |
| Were timesheets, suggestions or hours affected? | No. They were identical before and after |
| Was PB12 activity affected? | No. PB12 matches by project ID. PR003 got 0 worklogs of PR001 |
| Did it happen in the current database? | **No.** All 7 loaded tasks belong to their project, and all 23 records have the right name |

**Rating: medium.** It needs a rename, the reuse of the name by another manager, and a click. But it could show task titles to the wrong manager.

**Current rule.** `matching_jira_work` is used by the import and by the rename warning. The name must match using PB11 Unicode comparison. An explicit project ID must match as well. An old name that only appears in a calendar or another project’s work produces no Jira warning.

For blank IDs the importer checks the original demo name and code, conflicting stored Jira codes, the employee’s manager, assignments under other managers and existing activity links. Missing or unreadable sample information disables this fallback. Before sample reload, the reused Portal name previously imported seven foreign tasks. The same replay now imports zero, including after the employee moves. An ordinary Portal import still creates seven tasks once.

**Boundary for approval.** The portal has no complete history of names or reporting lines. A hand-entered row with no ID, no link and no evidence of past ownership cannot prove its origin. PB11 retains its legacy name match only within these checks. Supply explicit IDs for non-demo work. PB12 never collects records without an ID.

## 9. Final review

The loader compares all supplied fields before completing an older row. The service checks manager access again after taking the write lock. Failed writes roll back before the separate history attempt. The log includes the scope and start time even if the database remains locked. See the [study guide](Technical-Study-Guide.md) for examples and the [final report](../Final-Verification-Report.md) for scope and checks.
