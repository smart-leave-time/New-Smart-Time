# Database design

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.1 · 19 December 2026

Migration `0011_pb12_activity` adds two tables, one index of its own and six triggers. Django adds indexes for the foreign keys and SQLite for the unique rules. It changes no existing table, row or trigger.

Migration `0012_pb12_project_origin` corrects findings F01 to F03 of the independent review. It adds three empty columns and one trigger. No existing row or trigger changes. All fields are listed in the [Data dictionary](Data-Dictionary.md). The relationships are drawn in the [ER diagram](ER-Diagram.pdf).

## 1. ProjectActivity

One row is one activity of one employee on one project.

| Type | What the row stores |
| --- | --- |
| Meeting | Environment, employee and a link to one `CalendarMeeting` |
| Jira work | Environment, employee and a link to one `JiraTaskActivity` |
| Commit | Environment, employee, ID, message, time and optional task key |
| Test run | Environment, employee, ID, name, time, passed and failed |

The project is not stored, because the environment already belongs to exactly one project. For a meeting or Jira record, the row also keeps the project name at that time in `source_project_name`. A later difference shows that the record was corrected.

| Constraint | Protects |
| --- | --- |
| `unique_source_activity` | One commit or test run ID for each environment |
| One-to-one links `meeting` and `jira_work` | Each PB02 record can be collected once, for one project |
| `activity_fields_match_type` | Only the fields that fit the activity type can be filled |
| `PROTECT` on every foreign key | An employee, environment or PB02 record with collected activity cannot be deleted |

### The project ID in the PB02 records

`CalendarMeeting` and `JiraTaskActivity` had only a project name. Migration 0012 adds `project_code`, for example `PR001`. Older records stay empty, because their origin is unknown. Running `load_pb02_data` again fills it for sample records that nobody edited. A record without it is never matched.

## 2. CollectionRun

One row is one collection, also when it found nothing new or failed.

| Constraint | Protects |
| --- | --- |
| `run_times_in_order` | The end is not before the start |
| `run_counts_add_up` | Read = new + already collected + invalid + unmatched + skipped |
| `failed_run_has_reason` | A failed run has a reason and no counts |
| `valid_run_trigger` | A manager run has a user and a project. A schedule or command run has no user |

The index `collection_run_finished` finds the latest runs quickly.

## 3. Triggers

A trigger is a small rule inside the database. It also works when code skips Django's validation, for example with `bulk_create`, `update()` or direct SQL.

| Trigger | Refuses |
| --- | --- |
| `pb12_activity_insert` | Activity for a completed project, an employee who is not active on the team, a wrong environment type, or a PB02 record of another employee |
| `pb12_activity_source` | A PB02 record of another project, or a wrong saved project name |
| `pb12_activity_update` | Every change to saved activity |
| `pb12_activity_delete` | Deleting activity of a completed project |
| `pb12_environment_update` | Changing the project, type or name of an environment that has activity |
| `pb12_calendar_update` | Changing the employee, ID or date of a linked meeting |
| `pb12_jira_update` | Changing the employee, ID or date of linked Jira work |

The 46 triggers of earlier stories are unchanged. There are now 53.

Corrections to a linked meeting's title, time or response, or to logged hours, are still allowed. The page then shows the corrected value. If the project is corrected, or a meeting gets a later end, the page hides the record.

**Limit (F11).** SQLite does not check text length or whole numbers by itself. Django's validation does. Only direct SQL could save an ID of 65 characters or 1.5 tests.

## 4. Transactions and simultaneous runs

1. The service opens a transaction and takes the SQLite write lock before it reads anything.
2. A second run waits for that lock, up to the project's existing timeout.
3. All new activity and the run row are saved together, or not at all.
4. If anything fails, the changes are undone. The failed run is then saved in a second, separate transaction.

If the database is so busy that even the failed run cannot be saved, the reason is written to the log only (F07).

## 5. Migration result

| Check | Result |
| --- | --- |
| Rehearsal on a copy | 24 to 26 tables, 46 to 52 triggers, all old triggers identical, integrity check OK |
| Rows changed in existing tables | Only Django's own migration, content type and permission tables |
| Migration 0012 on a copy | Three columns added, 52 to 53 triggers, old triggers and all old values identical, integrity check OK |
| Undo to 0011 on the copy | Clean |
| Undo to 0010 on the copy | Clean. Both tables and the six triggers are removed |
| Real `db.sqlite3` | Backed up, then migrated to **0011** with the same result. **0012 has not been applied to it** |

The backup is `backups/db-before-0011-2026-12-19.sqlite3`. It stays on this computer and is ignored by Git.

**Undoing 0011 deletes collected activity and the run history.** Projects, tasks and timesheets are not affected.
