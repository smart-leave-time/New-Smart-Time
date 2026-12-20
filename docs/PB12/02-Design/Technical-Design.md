# Technical design and implementation plan

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

> **Status: built as described here.** Version 1 proposed copying meetings and worklogs into one new table, and four triggers. The Checkpoint 01 review changed that. This document explains the final design and why.

## 1. The design in brief

- **PB02 records are linked, not copied.** `ProjectActivity` points to a `CalendarMeeting` or `JiraTaskActivity`. It stores details only for commits and test runs, which had no table.
- **Every collection is recorded** in `CollectionRun`, also with 0 new records or an error. Only a failure while the database stays locked is logged instead (F07).
- **One collection service** is used by the schedule, the command and the button.
- **One progress service** calculates every figure on the page and only reads.
- **Work belongs to a project by its project ID.** A project name is never enough.
- Nothing is installed, and no existing table is rebuilt.

## 2. What changed after Checkpoint 01

| Version 1 proposal | Final design | Reason |
| --- | --- | --- |
| `pb12_data.json` repeated 7 worklogs and 12 meetings from PB02 | The file holds commits and test runs only | Two copies of one meeting could disagree |
| `ProjectActivity` stored title, time and hours for all types | Meetings and Jira work are one-to-one links | One source for each piece of data |
| Command `load_pb12_data` | Command `collect_project_activities`, with a schedule | D-02 |
| No stored run information | `CollectionRun` table | The last collection time cannot be taken from the newest activity |
| 4 triggers (50 in total) | 13 PB12 triggers through 0014 (59 total) | Linked PB02 records need the same protection PB02 gives to its suggestions |
| Completion column in the project list | Left out | The agreed navigation is Projects, Project details, View progress. The list shows only the Delayed label |

## 3. What exists and is reused

| Existing part | How PB12 uses it |
| --- | --- |
| `CalendarMeeting`, `JiraTaskActivity` | The only source of meetings and Jira work |
| `permissions.managed_project` | Decides who may view or collect. Unknown and forbidden already look the same |
| `views.role_required` | Sign-in check, role check and no caching |
| `projects.write_lock` | Makes simultaneous collections wait for each other instead of failing |
| `models.project_name_key` | The PB11 rule for comparing project names. Used only to notice that a project ID and a name do not agree |
| `models.ValidatedRecord` | Runs validation on every save |
| `ProjectTask`, `TaskStatus` | Source of the completion figure |
| `messages.html`, table, total and section styles | Same look, same phone layout |
| `0004_pb02_integrity.guard` | Builds SQLite triggers in the same way as earlier stories |

## 4. New and changed files

| File | Change |
| --- | --- |
| `portal/models.py` | Adds `ProjectActivity`, `CollectionRun` and their choices. Adds one rule to `WorkEnvironment.clean` and the property `Project.is_delayed` |
| `portal/migrations/0011_pb12_activity.py` | Two tables, constraints, one index of its own and 6 triggers |
| `portal/migrations/0012_pb12_project_origin.py` | Three empty columns and 1 trigger, after the independent review |
| `portal/migrations/0013_pb12_value_checks.py` | Value checks for F10 and F11 |
| `portal/migrations/0014_pb12_protect_history.py` | Strengthens the three value checks and guards the three linked tables against replacement |
| `portal/pb02_data.json`, `load_pb02_data.py` | The sample gives each PB02 record its project ID, but only if the project has the same ID and name in this database |
| `portal/pb12_data.json` | 23 sample commits and test runs |
| `portal/activities.py` | Collection service and run history |
| `portal/progress.py` | Calculations |
| `portal/management/commands/collect_project_activities.py` | Command for the schedule and the operator |
| `portal/views.py`, `portal/urls.py` | Two views and two addresses |
| `portal/templates/portal/project_progress.html`, `activity_time.html`, `run_time.html` | New page and two small parts |
| `portal/templates/portal/project_status.html` | The saved status and, if it applies, Delayed. Used by the next two files and by the progress page |
| `portal/templates/portal/project_detail.html` | One View progress button and the shared status |
| `portal/templates/portal/projects.html` | The shared status |
| `portal/static/portal/portal.css` | One new PB12 section and one rule for the status labels |
| `portal/admin.py` | Two view-only lists |
| `portal/test_pb12_*.py` | 125 tests |
| `portal/projects.py`, `portal/test_pb11_name_reuse.py` | PB11 import and rename warning share one matching rule. Five regression tests |

`suggestions.py`, `entries.py`, `submission.py`, `permissions.py` and `forms.py` are not changed.

## 5. Database design

The tables, constraints and triggers are described in [Database design](Database-Design.md), every field in the [Data dictionary](../03-Development/Data-Dictionary.md) and the relationships in the [ER diagram](ER-Diagram.pdf).

## 6. Services

| Function | Called by | Result |
| --- | --- | --- |
| `collect_activities(project, trigger, started_by, now)` | Command and `project_collect` view | A saved `CollectionRun` |
| `last_runs(project)` | `progress_figures` | Last successful run and a later failed one |
| `progress_figures(project)` | `project_progress` view | A dictionary with every figure |
| `percentage(part, whole)` | `progress.py` | One decimal, or `None` |

See [Activity collection logic](../03-Development/Activity-Collection-Logic.md) and [Progress calculation logic](../03-Development/Progress-Calculation-Logic.md).

## 7. Addresses

| Address | Method | View |
| --- | --- | --- |
| `/manager/projects/<id>/progress/` | GET | `project_progress` |
| `/manager/projects/<id>/progress/collect/` | POST | `project_collect` |

## 8. Alternatives considered

| Option | Why not |
| --- | --- |
| Copy meetings and worklogs into the new table | Two versions of the same record |
| Add a foreign key to Project in the PB02 tables | Rebuilding those tables would drop their SQLite triggers. A plain, empty ID column needs no rebuild, so migration 0012 uses that |
| Check constraints for text length and whole numbers | Django would rebuild the activity table. A test of this stopped, because another trigger uses that table. Migration 0013 adds triggers instead |
| Match PB02 records by project name | Built first. The review showed that a reused name gives old work to another project (F01) |
| Four activity tables | Four duplicate rules and a combined query for recent activity |
| Celery or Redis for the schedule | A background service for one short command every 15 minutes |
| Use the newest activity as the collection time | Wrong as soon as a run finds nothing new |

## 9. Requirements to implementation

| Requirement | Rules | Implemented in | Tests |
| --- | --- | --- | --- |
| FR-01 | BR-01 to 05, 25 | `pb12_data.json`, `activities.py` | TC-01, 29 |
| FR-02 | BR-06, 08 | `file_activity`, `pb02_activity`, `pb12_environment_update` | TC-02, 31 |
| FR-03 | BR-07 | `Lookups.check_team`, `pb12_activity_insert` | TC-03 |
| FR-04 | BR-09 | Unique constraint, one-to-one links, `write_lock` | TC-04, 05, 08 |
| FR-05 | BR-10 | `LeftOut`, `save_new_activity`, `collection_message` | TC-06, 26 |
| FR-06 | BR-20 | `project_collect` | TC-09 |
| FR-07 | BR-22, BR-26 | `progress.py` and `project_progress.html` for the overview. `Project.is_delayed` and `project_status.html` show Delayed beside the status when the end date has passed and the project is incomplete | TC-12 |
| FR-08 | BR-11, 12 | `task_progress`, `percentage` | TC-13 |
| FR-09 | BR-13, 22, 23 | `ACTIVITY_COUNTS` | TC-14 |
| FR-10 | BR-14 | `progress_figures` | TC-15 |
| FR-11 | BR-23 | `team_activity` | TC-16 |
| FR-12 | BR-15 | `visible_activity`, `describe` | TC-17 |
| FR-13 | BR-16, 17 | `role_required`, `managed_project` | TC-18, 19 |
| FR-14 | BR-18 | No timesheet model is imported | TC-20, 34 |
| FR-15 | BR-08, 19, 21 | PROTECT, links, triggers | TC-10, 11, 31 |
| FR-16 | BR-20 | `collect_project_activities` | TC-32 |
| FR-17 | BR-24 | `CollectionRun`, `last_runs` | TC-07, 33 |
| NFR-01 to 06 | BR-10, 22 | All parts | TC-07, 08, 19, 21 to 28, 30 |

## 10. Test cases

| ID | Checks | Covers |
| --- | --- | --- |
| PB12-TC-01 | Four activity types reach the right project and employee | FR-01 |
| PB12-TC-02 | Unknown or missing project ID, similar names, ID and name that do not agree, environment not connected | FR-02 |
| PB12-TC-03 | Unknown employee and employee from another team | FR-03 |
| PB12-TC-04 | Second collection adds nothing | FR-04 |
| PB12-TC-05 | Shared meeting: one meeting, two participants | FR-04 |
| PB12-TC-06 | Invalid records and counts that add up | FR-05 |
| PB12-TC-07 | Error part way, unusable file, busy database: nothing saved, run recorded | FR-17, NFR-02 |
| PB12-TC-08 | Collections at the same moment | FR-04, NFR-02 |
| PB12-TC-09 | Button collects one project, viewing collects nothing | FR-06 |
| PB12-TC-10 | Inactive employee and employee who changed manager | FR-15 |
| PB12-TC-11 | Completed project: history readable, no writes | FR-15 |
| PB12-TC-12 | Overview, optional values and Delayed at local midnight | FR-07 |
| PB12-TC-13 | Completion for 0, 1, some and all tasks, and rounding | FR-08 |
| PB12-TC-14 | Activity totals and logged hours. Commits add no hours | FR-09 |
| PB12-TC-15 | Several test runs, a run with no tests and a count above the limit | FR-10 |
| PB12-TC-16 | Team rows, also for former members | FR-11 |
| PB12-TC-17 | Recent activity order and limit | FR-12 |
| PB12-TC-18 | Own manager, other manager, employee, signed out, unknown ID | FR-13 |
| PB12-TC-19 | GET, missing CSRF token and unauthorised POST | FR-13, NFR-01 |
| PB12-TC-20 | No timesheet queries, text or changes | FR-14 |
| PB12-TC-21 | Direct database writes that break a rule, also wrong lengths, numbers and times | NFR-02 |
| PB12-TC-22 | Upgrade through 0014 preserves rows and all earlier-story triggers | NFR-02, NFR-06 |
| PB12-TC-23 | HTML in sample text is escaped | NFR-01 |
| PB12-TC-24 | Query count stays the same for a larger project | NFR-04 |
| PB12-TC-25 | Time zone conversion | NFR-05 |
| PB12-TC-26 | Empty states and messages | FR-05, FR-07 to FR-12 |
| PB12-TC-27 | Six screen widths and keyboard use in Chrome | NFR-03 |
| PB12-TC-28 | Complete regression suite | NFR-06 |
| PB12-TC-29 | Progress page and PB02 suggestions use the same records | FR-01, FR-14 |
| PB12-TC-30 | Admin can view activity and runs but not change them | NFR-02 |
| PB12-TC-31 | Renamed project keeps its activity, also when another project takes the old name | FR-02, FR-15 |
| PB12-TC-32 | Scheduled command without a signed-in user, with an exit code | FR-16 |
| PB12-TC-33 | Run history: 0 new, failed, other project, project created later, completed | FR-17 |
| PB12-TC-34 | The complete workflow from project setup to submitted timesheet | FR-01 to FR-17 |

## 11. Known limitations

| Limitation | Effect | Possible next step |
| --- | --- | --- |
| No "inactive since" date | Work from a gap could be collected after reactivation | A PB11 change |
| PB02 records name no environment | The project is certain, but the first connected calendar or board is recorded | Store the environment with the source data |
| A PB02 record that is corrected to another project after collection | It is hidden on the first project and not moved to the new one. No screen can cause this today | Decide with the BA |
| PB02 records without a project ID | Never matched. Older sample records need `load_pb02_data`, others need a real ID | Real tools send the ID |
| All records are checked on every run | Fine for the sample. Slow for hundreds of thousands | Read only records that changed |
| Run history has no clean-up | About 35,000 short rows a year | A monthly clean-up (D-11) |
| D-04 not built | The status of an existing task can only be changed in admin. Adding a task changes completion too, because the total grows | BA decision |
| F05: a page view can clean up old messages in the sign-in session | No business data changes | None needed |
| F07: a database that stays locked for the whole run | The failed run is only in the log, not in the history | A separate log view |
| The limit of 1,000,000 tests for one run | Chosen by the developer's side | BA can change it |
| R04: `UPDATE OR REPLACE` typed directly into the database | A linked meeting, Jira record or environment can be exchanged for another one | Update guards on the three linked tables, in a new migration |
| R05: `INSERT OR REPLACE` on a project, typed directly into the database | A completed project can be reopened and its activity deleted | An insert guard on the project table, a PB11 change |
| R10: seven rules without their own test | A later mistake in one of them would not be noticed by the tests. See [Implementation notes](../03-Development/Implementation-Notes.md), section 7 | One test for each rule |
