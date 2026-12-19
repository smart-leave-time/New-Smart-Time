# Implementation notes

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.0 · 19 December 2026

## 1. What was built

| Part | Result |
| --- | --- |
| Storage | `ProjectActivity` and `CollectionRun`, migration 0011 |
| Collection | One service for the schedule, the command and the button |
| Progress page | Overview, task progress, work activity, testing, team activity, recent activity |
| Entry point | View progress button on the existing project page |
| Admin | Two lists that staff can only read |
| Sample data | 23 new commits and test runs. 23 existing PB02 records are linked |
| Tests | 83 new. All 346 existing tests are unchanged and pass |

## 2. Files

**New application files**

- `portal/activities.py`, `portal/progress.py`, `portal/pb12_data.json`
- `portal/management/commands/collect_project_activities.py`
- `portal/migrations/0011_pb12_activity.py`
- `portal/templates/portal/project_progress.html`, `activity_time.html`, `run_time.html`
- `portal/test_pb12_collection.py`, `test_pb12_database.py`, `test_pb12_progress.py`, `test_pb12_workflow.py`

**Changed application files**

| File | Change |
| --- | --- |
| `portal/models.py` | New models and choices at the end. One new check in `WorkEnvironment.clean` |
| `portal/views.py` | Two new views, two helpers, imports |
| `portal/urls.py` | Two new addresses |
| `portal/admin.py` | Two view-only lists |
| `portal/static/portal/portal.css` | One new section at the end |
| `portal/templates/portal/project_detail.html` | One new line, the View progress button |

No line of PB01 to PB04 behaviour was changed. `suggestions.py`, `entries.py`, `submission.py`, `projects.py`, `permissions.py` and `forms.py` are untouched.

## 3. One change to PB11 behaviour

A work environment with collected activity can no longer change its project, type or name. Without this rule, renaming *portal repository* would make all its saved commits appear new. The web link can still be changed. Environments without activity behave as before. The change is only reachable in Django admin, because the project page has no environment editing.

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

## 5. Internal code review

The code was reviewed after the first complete version. This is a self-review by the AI assistant that wrote it, not an independent review.

| ID | Severity | File | Problem | Expected | Actual before the fix | Correction | Verified by |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CR-01 | Low | `project_progress.html` | Old failure warning on a completed project | No warning, since nothing new can be collected | The warning stayed forever | Hidden when the project is read-only | Browser check B31 and `test_completed_project_is_read_only_but_visible` |
| CR-02 | Low | `portal.css` | Failure warning touched the next line | Clear space | No margin | Margin added | Browser check B30 at 320 and 1366 px |
| CR-03 | Medium | `test_pb12_database.py` | The upgrade test compared with the newest migration | The test stays valid when PB05 adds a migration | It would fail later for an unrelated reason | It now compares 0010 with 0011 | `test_upgrade_keeps_every_record_and_trigger` |
| CR-04 | Low | Project wide | Browsers ask for `/favicon.ico`, which does not exist | No 404 | 404 in the server log | **Not changed.** It existed before PB12 | Browser check B32 |

**Impact.** CR-01 and CR-02 could confuse a manager. CR-03 could block a later story. CR-04 has no effect for users.

### Fault check

The assistant also put 14 deliberate faults into separate copies of the code and ran the PB12 tests on each copy. Examples are removing the duplicate check, the write lock or the ownership check. The tests noticed all 14.

## 6. Known limitations

| Limitation | Effect |
| --- | --- |
| D-04 is not built | A manager cannot change the status of an existing task on the page. Completion rises only when tasks are added as Done or edited in admin |
| No date for "inactive since" | Work from an inactive period could be collected after the assignment is active again |
| PB02 records name no environment | The first connected calendar or Jira board is recorded |
| New PB02 records after a project rename | They match only the current project name. PB11 already warns about this when renaming |
| A PB02 record corrected to another project name after collection | It stays linked to its first project. No portal screen can cause this today |
| All records are checked each time | Fine for sample data, slow for very large data |
| No clean-up of the run history | About 96 short rows a day |
| No scheduled task is registered | Collection starts by hand until the owner registers it |
