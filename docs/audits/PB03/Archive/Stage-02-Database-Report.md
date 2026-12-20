# PB-03 Stage 02 · Database implementation and verification

**Smart Time and Leave Assistance · 15 December 2026 · Database layer only**

The migration applied successfully. **All 141 automated tests passed.** All 14 existing suggestions remain Unconfirmed. The 10 existing timesheets still contain 19.00 recorded hours. No employee workflow or automatic recalculation was added.

The starting branch was `feature/pb03-timesheet-confirmation` at `30a95b3`, which includes PB-02 merge `7cb4a2d`. The changes described here are local and uncommitted. The project used Python 3.14.6, Django 6.0.11 and SQLite 3.50.4 in the existing Windows virtual environment.

## 1. Files and scope

| File | Change |
| --- | --- |
| [portal/models.py](../../../../portal/models.py) | Modified two existing models, added one model and a set of status choices, and shared date and draft validation. |
| [portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py) | New Django migration. Changes the schema, copies earlier hours, restores existing triggers and adds new ones. |
| [portal/test_pb03_data.py](../../../../portal/test_pb03_data.py) | New file with 17 automated database tests. |
| `docs/audits/PB03/Archive/Stage-02-Database-Report.md` | New record of the design, verification and open questions. |
| `db.sqlite3` | Local ignored database upgraded from portal migration 0004 to 0005. |

Migrations 0001–0004 and all existing tests remain unchanged. The sample loaders, source files, week generator, permissions, admin, views, templates, CSS and JavaScript were left alone.

## 2. Fields and relationships

The existing `Timesheet.employee` link identifies the owner. Each weekly sheet can have many suggestions and many manual entries. A manual entry has no Calendar or Jira source. The two kinds of work are distinguishable without a second employee field or an extra origin flag.

| Model and field | Django type | Purpose |
| --- | --- | --- |
| `Timesheet.opening_hours` | DecimalField(5, 2), non-editable | Keeps the weekly amount that predates individual entries. For an existing sheet the migration copies `total_hours` once. For a fresh sheet the normal model save copies its initial total. |
| `TimesheetSuggestion.confirmation_status` | Existing CharField(16), changed choices | Stores `unconfirmed`, `confirmed` or `rejected`. `ConfirmationStatus` supplies the names and labels. It creates no table. |
| `TimesheetSuggestion.final_hours` | Nullable DecimalField(5, 2) | Stores the confirmed duration, which may differ from `suggested_hours`. |
| `TimesheetSuggestion.final_project_name` | CharField(100), blank by default | Stores the project chosen for the confirmed work. The original `project_name` stays available. |
| `ManualTimesheetEntry.id` | BigAutoField | Django’s automatically generated primary key for one manual row. |
| `ManualTimesheetEntry.timesheet` | ForeignKey to Timesheet, PROTECT | Links the row to one sheet. Read its owner through `entry.timesheet.employee`. Use `sheet.manual_entries` for the reverse lookup. A sheet with manual work is protected against deletion. |
| `ManualTimesheetEntry.activity_date` | DateField | Records the local work date inside the sheet’s Monday–Sunday week. |
| `ManualTimesheetEntry.project_name` | CharField(100) | Stores the named project for work entered without a suggestion. |
| `ManualTimesheetEntry.hours` | DecimalField(5, 2) | Stores the manual duration. |
| `ManualTimesheetEntry.save_id` | UUIDField | Identifies one intended save. A future caller must supply the same identifier when retrying it. |

A decimal field with five digits and two decimal places holds three digits before the decimal point and two after it. New final and manual hours must be nonnegative and fit that format. The SQLite precision and width checks protect writes that bypass normal model validation. **The BA has not approved new entry or daily limits.** Zero and 25.00 can be stored at this layer. The existing PB-01 weekly range of 0–168 and PB-02 source limits still apply to their original fields.

## 3. What the database protects

### One decision per existing suggestion

The existing `unique_sheet_source_day` rule identifies one suggestion by its sheet, source type, reference and date. Saving a decision updates that row. This keeps Monday and Friday JT01 separate and avoids a second table of recorded copies.

| Stored state | Final hours | Final project | Contribution to a future calculation |
| --- | --- | --- | --- |
| Unconfirmed | NULL | Empty | 0 |
| Confirmed | Required | Required, with non-whitespace text | The final hours once |
| Rejected | NULL | Empty | 0 |

The migration replaces `suggestion_unconfirmed` with `valid_suggestion_decision` and adds `valid_final_hours`. New rows must still begin Unconfirmed. A source date, reference, type or sheet cannot be reassigned. PB-02 may refresh the details of untouched suggestions. During and after a decision, the stored title, project, suggested hours, label and warning are protected. An outdated unconfirmed copy cannot reset a reviewed row or make it eligible for PB-02 cleanup.

### Manual work and ownership

`unique_manual_save` enforces uniqueness of the pair `(timesheet, save_id)`. Retrying the same identifier for the same sheet cannot create a second row. A later request handler must recognise that retry and compare the submitted values. There is no uniqueness rule on date and project because the BA has not decided how to treat similar work.

`manual_project_required` rejects blank project names. `valid_manual_hours` checks the stored duration. Django checks the saved sheet and date on every normal entry save. SQLite enforces the draft and week relationship on insert and update, prevents moving an entry to another sheet or changing its identifier, and prevents changing the week or owner of a sheet with manual work. A non-draft sheet cannot accept entry writes or deletions.

The database checks record relationships. It has no access to the signed-in browser user. Future employee requests still need to check that the active employee owns the draft and that the selected suggestion belongs to it.

### Earlier recorded hours

`valid_opening_hours` keeps the PB-01 weekly range and precision. A new sheet’s opening amount must match its initial total. SQLite protects the opening value against later changes. Code using `bulk_create` bypasses the model’s `save` method, so an import with a nonzero initial total must also supply that opening amount.

The stored fields support **opening hours + confirmed final hours + manual hours**. Sum the two sets of entries separately so joining several rows from both sets cannot multiply the total. In the isolated BA example, 0.00 + 0.50 + 2.50 + 1.25 gives 4.25. For an isolated copy of TS04, its 2.00 opening hours plus 1.25 would give 3.25.

Only the test calculates the example. Stage 02 leaves `total_hours` unchanged when entries are stored. Later work must save the decision and recalculate that total together. Staff can still edit `total_hours` through the existing admin. Agree how to handle those adjustments before enabling recalculation.

## 4. Migration and recovery

Before migration, a SQLite backup was made under `%LOCALAPPDATA%\SmartTime\Backups\PB03-Stage02-20261215-162342\before-0005.sqlite3`, outside the repository. The logical dump matched the source. The backup passed SQLite integrity and foreign-key checks. Its SHA-256 is `5b390c3520e26202b794ac55004ebf21867ce4021a4b33a37684faf5e0fc45ea`.

SQLite can rebuild tables while changing constraints. Within the migration transaction, 0005 temporarily removes nine dependent triggers and then restores them from the earlier migrations. Four profile guards stay in place. The 13 original trigger definitions matched the backup exactly after migration.

| Nine new triggers | Protection |
| --- | --- |
| `pb03_opening_insert`, `pb03_opening_update` | Preserve the opening amount. |
| `pb03_sheet_update` | Protect owner and week on sheets containing manual work. |
| `pb03_suggestion_insert`, `pb03_suggestion_update`, `pb03_suggestion_delete` | Preserve the initial state, source and reviewed rows. Keep locked sheets read-only. |
| `pb03_manual_insert`, `pb03_manual_update`, `pb03_manual_delete` | Check the draft, date, sheet and save identifier. Prevent deletion from a locked week. |

A disposable copy passed upgrade, reversal to 0004 and a second upgrade. After adding a test decision and manual row, a downgrade raised `IrreversibleError` and both records survived. The migration refuses reversal when manual rows, reviewed suggestions or a difference between opening and recorded hours would be lost.

For recovery, stop writes, retain a copy of the current database and verify the backup in a separate location with the matching code and migration version. Compare any work added after the backup before switching databases. This pre-migration backup cannot contain later employee decisions. No rollback was run on the project database.

## 5. Verification results

| Command | Actual result |
| --- | --- |
| `python manage.py test` before changes | 124 passed in 12.884 seconds. |
| `python manage.py check` | System check identified no issues (0 silenced). |
| `python manage.py makemigrations` | Generated one 0005 migration, renamed to `0005_pb03_storage` and extended for data and triggers. A repeat run found no changes. |
| `python manage.py migrate --plan` | Only `portal.0005_pb03_storage` was pending. |
| `python manage.py migrate` | Applying portal.0005_pb03_storage... OK |
| `python manage.py makemigrations --check --dry-run` | No changes detected. |
| `python manage.py migrate --check` | No output, exit code 0. |
| `python manage.py test portal.test_pb03_data portal.test_pb02_data` | 36 tests passed in 1.218 seconds on the final focused run. |
| `python manage.py test` after migration | **141 passed in 14.011 seconds**. No failures, errors or skips reported. |

The focused tests are included in the full suite. The 17 new tests cover valid decisions and manual entries, invalid and missing fields, duplicate saves, source preservation, PB-02 refresh, stale copies, week boundaries, ownership, locked sheets, fresh imports, the worked example and an upgrade from 0004. Django used a separate test database.

### Existing data comparison

Every pre-existing portal row matched its backup across all original columns, including IDs, timestamps, owners, statuses and hours. Original rows in the other Django tables were also present. The migration adds its own history and Django metadata.

| Local records | Before | After |
| --- | ---: | ---: |
| Managers / employees | 2 / 3 | 2 / 3 |
| Sheets, including 7 drafts and 3 pending | 10 | 10 |
| Calendar meetings / Jira activities / schedule rows | 12 / 11 / 21 | 12 / 11 / 21 |
| Unconfirmed suggestions | 14 | 14 |
| Confirmed or rejected suggestions | 0 | 0 |
| Manual entries | No table | 0 |
| Recorded hours | 19.00 | 19.00 |
| SQLite triggers | 13 | 22 |

All ten opening amounts equal their original recorded amounts. TS01, TS02 and TS03 still hold 6.00, 4.00 and 7.00 pending hours. TS04 remains a 2.00-hour draft. All final suggestion values are empty. SQLite reported `integrity_check = ok` and no foreign-key violations.

## 6. Open decisions

The [business questions](../../../PB03/01-Requirements/Requirements.md) remain open. D1 covers whether saving a correction confirms it. The current fields hold final choices only for confirmed work. An independently saved edit would need a protected state. D2 covers entry limits, daily totals and warnings. D3 covers reopening and any history requirement. The current row keeps the latest decision, without a change history. D4 covers intentional similar manual entries. D5 covers submission.

Project permissions, manual corrections, future dates and daily allocation of older weekly hours still need clarification. There is no project assignment list in the current database. No BA approval, independent QA sign-off or Stage 03 implementation is claimed.
