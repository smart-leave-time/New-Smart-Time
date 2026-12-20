# Database design

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.7 · 20 December 2026

Migration `0011_pb12_activity` adds two tables, one index of its own and six triggers. Django adds indexes for the foreign keys and SQLite for the unique rules. It changes no existing table, row or trigger.

Migration `0012_pb12_project_origin` corrects findings F01 to F03 of the independent review. It adds three empty columns and one trigger. No existing row or trigger changes. All fields are listed in the [Data dictionary](../03-Development/Data-Dictionary.md). The relationships are drawn in the [ER diagram](ER-Diagram.pdf).

Migration `0013_pb12_value_checks` corrects findings F10 and F11. It adds three triggers that check values. No table, column or row changes.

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

`CalendarMeeting` and `JiraTaskActivity` had only a project name. Migration 0012 adds `project_code`, for example `PR001`. Older records stay empty, because their origin is unknown. A record without it is never matched.

Running `load_pb02_data` again fills the missing ID of sample records. It follows four rules:

| Rule | Reason |
| --- | --- |
| A nonempty ID is never replaced | It may be a correction |
| Any changed sample field leaves the ID empty | The sample no longer describes it |
| `PR001` is used only if PR001 is called Portal in this database too. The same rule applies to the other projects | PR001 can be another project, or Portal can have been renamed |
| Records that are not in the sample stay empty | Nobody knows their project |

The command then shows how many records still have no project ID.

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
| `pb12_activity_update` | Every UPDATE of saved activity |
| `pb12_activity_delete` | Deleting activity of a completed project |
| `pb12_environment_update` | Changing the project, type or name of an environment that has activity |
| `pb12_calendar_update` | Changing the employee, ID or date of a linked meeting |
| `pb12_jira_update` | Changing the employee, ID or date of linked Jira work |
| `pb12_activity_values` | New activity with a text that is too long, a test count that is not a whole number from 0 to 1,000,000, or an impossible time |
| `pb12_calendarmeeting_replace`, `pb12_jirataskactivity_replace`, `pb12_workenvironment_replace` | A new row that takes the ID of a linked meeting, Jira record or environment |
| `pb12_calendarmeeting_id`, `pb12_jirataskactivity_id`, `pb12_workenvironment_id` | Giving a saved meeting, Jira record or environment another ID |
| `pb12_run_insert`, `pb12_run_update` | A collection run with a reason over 200 characters, a count that is not a whole number, or an impossible time |

PB12 left the 46 triggers of earlier stories unchanged. There were 56 after migration 0013 and 59 after migration 0014. The Sprint 1 review of 20 December 2026 replaced two of PB11 (0015) and added three for PB12 (0016). **There are 62 now.** On the branch `feature/pb07-leave-data`, migration 0017 adds two more (`pb01_details_insert` and `pb01_details_update`), so there are 64 there.

Corrections to a linked meeting's title, time or response, or to logged hours, are still allowed. The page then shows the corrected value. If the project is corrected, or a meeting gets a later end, the page hides the record.

### Why the value checks are triggers

SQLite checks neither the length of a text nor that a number is whole. A normal check constraint could do it, but Django must rebuild the table to add one. This was tried in a separate copy of the code. The migration stopped with "error in trigger pb12_environment_update: no such table", because that trigger uses the activity table. Triggers need no rebuild, and earlier stories already use them.

Migration `0014_pb12_protect_history` strengthens the three 0013 triggers and adds three insert guards. The 46 earlier-story triggers and the six from 0011 keep their definitions.

**N01.** SQLite `INSERT OR REPLACE` can resolve a duplicate by deleting a row. The activity guard checks the primary key, both source links and the environment plus external ID. The run guard checks the primary key. One insert guard on each linked table blocks reuse of a referenced ID. A foreign key alone would still see a valid ID after replacement. No new tables or row edits are needed.

**R04, corrected on 20 December 2026.** The three guards on the linked tables run for `INSERT`, not for `UPDATE`. With `UPDATE OR REPLACE` somebody could give another meeting, Jira record or environment the ID of a linked one. SQLite then deleted the linked record without a message, and the saved activity pointed to the other one. Migration `0016_pb12_linked_ids` adds one small rule for each of the three tables: the ID of a saved record cannot change.

**R05, corrected on 20 December 2026.** `INSERT OR REPLACE` on `portal_project` could replace a completed project with an open one of the same ID. Its activity could then be deleted. PB11 has a guard for this in migration 0009, but it runs for `DELETE`, and SQLite skips delete rules while it replaces a row. One setting in `config/settings.py` turns them on:

```python
'init_command': 'PRAGMA recursive_triggers = ON',
```

It works for every table. Entries of a sent week and items of a completed project had the same gap and are protected as well.

**Which connections have this setting, and which do not.** Django runs `init_command` every time it opens a database connection. It was checked on 20 December 2026:

| Connection | `recursive_triggers` | `foreign_keys` | How it was checked |
| --- | --- | --- | --- |
| The portal and its management commands (main thread) | 1 | 1 | `ConnectionSettingTests` and a probe on a copy of the database file |
| Another thread (the development server answers each request in a thread) | 1 | 1 | `ConnectionSettingTests` and the same probe |
| A second connection that Django opens | 1 | 1 | `ConnectionSettingTests` |
| **A tool outside Django**: the `sqlite3` command, DB Browser, a Python script that calls `sqlite3.connect` | **0** | **0** | The probe, with a plain `sqlite3` connection. SQLite's defaults apply |

The three tests fail if the line in `config/settings.py` is switched off. The setting protects the portal. It cannot protect the file from other programs. In such a tool:

- The ordinary guards for `INSERT`, `UPDATE` and `DELETE` still run, because they are triggers stored in the file.
- `INSERT OR REPLACE` and `REPLACE INTO` can delete a row **without** running the delete guards. In the probe of 20 December 2026, with the current migrations, a plain connection (both settings off) lost 35 rows. With `recursive_triggers` on but `foreign_keys` off, 2 rows were still lost. With both on, 0 rows were lost.
- Before any manual work in such a tool, run `PRAGMA recursive_triggers = ON;` and `PRAGMA foreign_keys = ON;` first, never use `REPLACE`, and work on a copy. Prefer the Django admin site or `manage.py shell`, which use the protected connection.

Both needed a person who typed SQL into the database file. No page, admin list or command of the portal did this. **What remains:** the setting belongs to each connection. Django always sets it, but another program that opens the file may not. Protect the file and keep backups.

**N02.** The existing checks now also reject NUL characters, year 0000, hour 24, empty or excessive fractional seconds and a source project name on file activities. No schema can protect against an operator who can remove its safeguards. These checks apply to new writes and do not repair earlier data.

The new insert guards are `pb12_calendarmeeting_replace`, `pb12_jirataskactivity_replace` and `pb12_workenvironment_replace`. The reverse migration restores the exact SQL from 0013.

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
| 0011 → 0014 on a copy | 52 → 56 → 59 triggers. All original column values preserved. Only 23 sample codes filled by the loader. A second load changed nothing |
| Rollback | 0014 → 0013 restored all 56 definitions and all rows. Reapplying worked. Returning to 0011 discards the 0012 columns. The original 52 triggers and all earlier business rows matched |
| Undo to 0010 on the copy | Clean. Both tables and the six triggers are removed |
| Real `db.sqlite3` | At 0014 since 19 December 2026, 20:08. At 22:03, after a new backup, the loader filled 23 missing project IDs. Every other value, row, table and trigger stayed the same. At 22:42 M01 collected PR002 twice: 4 new records, then none |
| 0014 → 0016 on a copy of that database, 20 December 2026 | 59 → 62 triggers. All 262 old rows kept every value. Going back to 0014 restored the 59 old triggers exactly |

See `Evidence/database-copy-check.txt` for the copies and `Evidence/review-corrections.txt` for the real database. The backups stay on Sanjay's computer and are ignored by Git:

| Backup | State |
| --- | --- |
| `backups/db-before-0011-2026-12-19.sqlite3` | Before PB12 |
| `db.sqlite3.backup-pb12` | At 0011, before 0012 to 0014 |
| `backups/db-before-project-ids-20261219-220315.sqlite3` | At 0014, before the project IDs were filled |

**Undoing 0011 deletes collected activity and the run history.** Projects, tasks and timesheets are not affected.
