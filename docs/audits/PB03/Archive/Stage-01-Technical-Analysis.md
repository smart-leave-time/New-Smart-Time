# PB-03 Stage 01 · Technical analysis

**Smart Time and Leave Assistance · 15 December 2026 · Existing code at `7cb4a2d`**

PB-02 can find a suggested activity and store it once. **The database currently allows only Unconfirmed as a suggestion status.** The main design problem is to store employee choices, keep the evidence behind them and calculate a total that still includes earlier work. Sections 1–4 describe the current system. Sections 5–8 explain what to reuse and what to consider next.

## 1. Branch, documents and baseline

| Check | Observed result |
| --- | --- |
| Branch | `feature/pb03-timesheet-confirmation`, tracking the matching origin branch. No tracked changes at the start. |
| PB-02 merge | `HEAD` was `7cb4a2d5555f232afbe5dcf73a57f2562ae44bb8`. Its parents are `1faff71` and `2253beb`. `git merge-base --is-ancestor 7cb4a2d HEAD` returned 0. |
| PB-03 inputs | All 10 original Markdown files were present as untracked files. Their Git content hashes matched the corresponding files in the stash’s untracked snapshot. A checkout of this commit alone lacks them. |
| PB-02 Stage 07 | Missing from the working tree and this commit. The latest numbered PB-02 report present is [Stage 06](../../../PB02/04-Testing/Reports/Stage-06-Developer-Test-Report.md). The stash contains `Stage-07-Final-Study-Guide.md` and `.pdf`, 24 files in `Developer-Documents/` and 16 files in `QA-Handover/` under `docs/PB02/`. |
| Stash inspection | One entry, `stash@{0}`, object `9382f33a2108c60591eeb4b164b5c51fdeb44fcc`, titled “On main: Backup PB02 and PB03 documents before updating branches”. Its untracked snapshot contains 42 PB-02 and 10 PB-03 files. Inspected using Git list, show, tree and hash commands. Nothing restored, dropped or applied. |
| Other missing document | [PB-02 Requirements](../../../PB02/01-Requirements/Requirements.md) links to `PB02-UML.drawio`. It is absent here and from the stash file list. [PB02-UML.pdf](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB02/02-Design/PB02-UML.pdf) is available. |

### Preparation material reviewed

- [Overview](../../../PB03/README.md) and [sprint tracker](../../../PB03/01-Requirements/Scrum-Master/01-Sprint-Tracker.md) define seven stages and roles.
- The BA supplied [AC1–AC8 and D1–D5](../../../PB03/01-Requirements/BA/01-Requirements-and-Rules.md), [worked data](../../../PB03/01-Requirements/BA/02-Sample-Data.md), a [wireframe](../../../PB03/02-Design/BA/03-Wireframe.md) and [diagrams](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB03/02-Design/BA/04-Diagrams.md).
- The developer supplied [a field mapping worksheet](Developer/01-Technical-Plan.md) and [a test report template](Developer/02-Test-Report.md).
- QA supplied [Q01–Q18](QA/01-Test-Cases.md) and a [run and sign-off template](QA/02-Run-Log-and-Sign-Off.md). Both remain pending.

The [PB-01 scope](../../../PB01/01-Requirements/Requirements.md), PB-02 requirements, [business rules](../../../PB02/01-Requirements/PB02-Business-Rules.pdf), [workbook](../../../PB02/01-Requirements/PB02-Sample-Data.xlsx), code and tests inform the analysis. The PB-02 PDF has no recorded reviewer, date or decision. Observed behaviour does not imply BA approval.

### Actual baseline run

Windows PowerShell used the existing `.venv`, Python 3.14.6, Django 6.0.11 and SQLite 3.50.4. Django uses [one local SQLite database](../../../../config/settings.py) and created and destroyed a separate database for the tests.

| Command run at the project root | Actual result | Exit |
| --- | --- | ---: |
| `python manage.py check` | System check identified no issues (0 silenced). | 0 |
| `python manage.py makemigrations --check --dry-run` | No changes detected | 0 |
| `python manage.py migrate --check` | No output. No unapplied migrations detected. | 0 |
| `python manage.py test` | Found 124 tests. Ran 124 tests in 14.881s. OK. | 0 |

The existing suite covers 57 PB-01 tests and 67 PB-02 tests. There were no failures, errors or skips reported. No PB-03 workflow exists to test. This run supplies a starting point for later comparison. The SHA-256 fingerprint of `db.sqlite3` before and after the run was `449645EC52C8007B2450CEE3620A03EE1B96D81B419761E4617975CA8B47A2E3`.

## 2. What the database stores today

A Django **model** describes a table. A **primary key** identifies one row. A **foreign key** links it to a row in another table. [portal/models.py](../../../../portal/models.py) defines seven concrete portal models. `Profile` and `ValidatedRecord` are abstract base classes that share Python code. They have no tables of their own. Django manages users, sign-in sessions and its own supporting tables.

A read-only SQLite inspection found these counts. They describe the local database on the review date, which already contains weeks created after the sample import.

| Model | Rows | Relationships and purpose |
| --- | ---: | --- |
| `ManagerProfile` | 2 | One-to-one with a Django user. Unique manager code. Can have many direct reports. |
| `EmployeeProfile` | 3 | One-to-one with a user. Unique employee code and one required manager. |
| `Timesheet` | 10 | Many weeks per employee. One sheet per employee and Monday. Stores the recorded total and review status. |
| `CalendarMeeting` | 12 | Employee, meeting ID, date, start and end, title, project and response. |
| `JiraTaskActivity` | 11 | Employee, task ID, date, title, project, activity flag and optional daily log. |
| `EmployeeWorkingHours` | 21 | One capacity value per employee and scheduled weekday. Monday is 0, Sunday is 6. |
| `TimesheetSuggestion` | 14 | Many possible activities per sheet. All 14 are unconfirmed. Each identifies a source by type, reference, date and the sheet’s employee. |

Django uses `CASCADE` from user to profile and from sheet to suggestions. Deleting the parent through Django can therefore remove those children. `PROTECT` prevents deleting a manager with employees or an employee with sheets, sources or schedules. The source reference on a suggestion is text, with extra checks to match one of two tables. There is no Project, project assignment, manual work or separate decision table.

### Timesheet — the weekly record

[Timesheet](../../../../portal/models.py#L50) has an internal numeric `id` and a unique public `timesheet_id` of up to 32 characters, such as TS04. `employee` links to the saved profile. `week_start` is Monday. `total_hours` is decimal with five digits in total and two after the decimal point. `status` defaults to `draft` and may also be `pending_review`, `approved` or `rejected`. `created_at` and `updated_at` record creation and update times.

An employee can view every status on their own sheets. A manager can view only direct reports’ Pending review records. [The dashboard](../../../../portal/views.py#L67) sums visible `total_hours` values. [Saved details](../../../../portal/views.py#L98) and My Timesheet read the same field. None can reconstruct a weekly total from dated work today.

### TimesheetSuggestion — one proposed activity

[TimesheetSuggestion](../../../../portal/models.py#L188) points to its sheet via `timesheet`. The reverse lookup is `sheet.suggestions`. In this model `timesheet_id` means the numeric foreign key to `Timesheet.id`. To compare a public code like TS04, follow the relationship to `timesheet.timesheet_id`.

| Fields | What they mean today |
| --- | --- |
| `activity_date`, `source_type`, `source_reference_id` | Local day, `calendar` or `jira` and a reference up to 64 characters. Monday JT01 and Friday JT01 are different rows. |
| `activity_name`, `project_name` | Copied text, up to 200 and 100 characters respectively. No employee choice is stored separately. |
| `suggested_hours` | Decimal with four digits in total and two decimal places. A database NULL means unknown. |
| `suggestion_label`, `warning_message` | `logged`, `estimated` or `hours_required`, with explanatory text such as Overlap or No worklog. |
| `confirmation_status` | Only `unconfirmed` is a valid Django choice and database value. There are no final hours or final project fields. |

The [sample loaders](../../../../portal/management/commands) preserve existing records. [load_demo_data](../../../../portal/management/commands/load_demo_data.py) creates missing PB-01 profiles and sheets. [load_pb02_data](../../../../portal/management/commands/load_pb02_data.py) reads [the JSON snapshot](../../../../portal/pb02_data.json) and adds missing source and schedule rows by their keys. It does not generate suggestions. Neither loader was run against the local database during this review.

## 3. Constraints and triggers

A **constraint** is a rule the database enforces on stored values or combinations. A **trigger** runs automatically on a particular write. The local `django_migrations` table lists [0001](../../../../portal/migrations/0001_initial.py), [0002](../../../../portal/migrations/0002_sqlite_integrity.py), [0003](../../../../portal/migrations/0003_pb02_data.py) and [0004](../../../../portal/migrations/0004_pb02_integrity.py). The SQLite schema contains the following guards. `PRAGMA foreign_key_check` returned no violations.

### Table and model validation

| Where | Rules already enforced |
| --- | --- |
| Profiles | Unique code per role and unique user link per profile table. `Profile.clean()` checks the other role too. |
| Timesheet | Unique public ID. `unique_employee_week`, `week_starts_monday`, `valid_week_hours` (0–168 inclusive), `valid_status` (the four sheet statuses). |
| Calendar | `unique_meeting_day` on employee, meeting ID and date. `meeting_ends_later` requires end after start. `valid_meeting_response` allows accepted, declined, cancelled or pending. |
| Jira | `unique_task_day` on employee, task ID and date. `valid_logged_hours` permits 0–24 or NULL. |
| Schedule | `unique_employee_weekday`, nonnegative weekday and `valid_weekday` up to 6, `valid_working_hours` from 0 to 24. |
| Suggestion | `unique_sheet_source_day` on sheet, type, reference and date. `valid_source_type`, `valid_suggestion_label`, `valid_suggested_hours` (0–24 or NULL) and `suggestion_unconfirmed`. |

Model `save()` calls `full_clean()` here. [Suggestion validation](../../../../portal/models.py#L223) reads the current sheet again, checks Draft and a date from Monday through Sunday, then looks for the employee’s matching source on that date. Bulk operations such as `QuerySet.update()` can skip these Python checks. Django field precision and a SQLite range check are different guarantees. The existing explicit two-decimal triggers cover only `Timesheet.total_hours`.

### All 13 SQLite triggers

The names with braces below expand to one trigger for each listed ending.

| Migration | Trigger names | Count | When SQLite stops a write |
| --- | --- | ---: | --- |
| 0002 | `portal_employeeprofile_user_id_{insert,update}` and `portal_managerprofile_user_id_{insert,update}` | 4 | The user already has the opposite role. |
| 0002 | `portal_timesheet_total_hours_{insert,update}` | 2 | The weekly total differs from its value rounded to two decimal places. |
| 0004 | `pb02_suggestion_{insert,update}` | 2 | The sheet is missing or is no longer Draft, the date is outside the week, or the source does not match type, owner, reference and day. |
| 0004 | `pb02_calendar_{delete,update}` and `pb02_jira_{delete,update}` | 4 | A referenced source is deleted or its employee, reference or date changes. Its title, project, response or logged hours can still change. |
| 0004 | `pb02_sheet_update` | 1 | A sheet with suggestions changes owner or week. Status and total can still change subject to other checks. |

These triggers do not know the web user. They do not prevent every suggestion deletion, forbid all non-draft total updates, or protect a future manual-only week. A valid source link also does not establish that an activity still qualifies for generation. The employee action must enforce ownership, status and the intended transition.

## 4. Follow a week through PB-02

1. [portal/urls.py](../../../../portal/urls.py) sends `/employee/my-timesheet/` to [my_timesheet](../../../../portal/views.py#L151). A valid employee session is required. [WeekSelectionForm](../../../../portal/forms.py#L16) validates the date and checks that a complete week fits. The page uses Asia/Colombo for today even though project settings use UTC.
2. A GET previews a week and reads an existing sheet. It never refreshes sources. A POST on **Load Week** calls [load_employee_week](../../../../portal/views.py#L113). It uses the employee and Monday in `get_or_create()`. Only a new sheet starts at 0.00 in Draft. A non-draft stays read-only. After a successful POST, Django redirects the browser to the week page with Monday’s date in the URL.
3. [eligible_meetings](../../../../portal/suggestions.py#L19) selects that employee’s accepted, valid, finished meetings within the week. [overlapping_ids](../../../../portal/suggestions.py#L32) compares pairs on each day. If they overlap, both need hours. Touching endpoints are allowed. [meeting_hours](../../../../portal/suggestions.py#L46) divides seconds by 3,600 and rounds half up to two places.
4. [eligible_tasks](../../../../portal/suggestions.py#L53) reads that employee’s week through today. A positive log qualifies even if the activity flag is false. Active days with a zero or missing log get blank hours. Inactive days without positive time are skipped.
5. [source_rows](../../../../portal/suggestions.py#L71) yields type, reference, day and details. [suggestion_details](../../../../portal/suggestions.py#L61) labels missing hours as Hours required. Normal meetings are Estimated, positive Jira logs are Logged.
6. [refresh_suggestions](../../../../portal/suggestions.py#L92) runs in one transaction, rechecks the saved draft and owner, then gets or creates a row by sheet, type, reference and date. It updates changed source details only on unconfirmed rows and deletes only obsolete unconfirmed rows. It leaves `total_hours` untouched. Creation of the week and this refresh are separate operations.
7. [week_summary](../../../../portal/suggestions.py#L125) reads only unconfirmed rows. It groups seven days, counts blanks, sums known hours and compares the daily sum with that employee’s schedule. Equal capacity gives no excess. Zero scheduled hours means a day off. An absent schedule shows “Schedule unavailable.” These calculations never record time.

### Why two different suggestion counts are correct

| E01, 7–13 December 2026 | Suggestions | Known hours | Blank durations | Recorded |
| --- | ---: | ---: | ---: | ---: |
| [Fixed test cutoff](../../../../portal/test_pb02_suggestions.py) at noon on 12 December, Colombo | 9 | 16.00 | 3 | 0.00 |
| Local saved draft, read on 15 December | 11 | 17.00 | 4 | 0.00 |

Saturday MT07 adds 1.00 after it finishes. Sunday JT10 adds an unknown duration. The [later refresh test](../../../../portal/test_pb02_regression.py) covers this difference. Local E02 has the other three suggestions, 5.00 known hours and one blank. Keep the fixed clock in tests only.

## 5. Reuse and integration points

| Existing code | Reuse in PB-03 | Where care is needed |
| --- | --- | --- |
| [portal_role and SignInForm](../../../../portal/forms.py), [visible_timesheets](../../../../portal/permissions.py) | Keep saved roles, active-user checks and owner filtering. | Visibility includes an employee’s locked weeks and a manager’s pending reports. Require employee role and Draft for writing. |
| [views.py](../../../../portal/views.py) | Reuse `workspace_identity`, login redirects, `never_cache`, POST-only actions, CSRF protection and redirect after success. | Load Week can create a draft. A decision should locate an existing owned draft and should never create one. Leave the PB-01 detail route read-only. |
| [my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html) and [suggestions.html](../../../../portal/templates/portal/suggestions.html) | Keep date navigation, metrics, warnings, grouped dates, source labels and unknown hours. | The include is guarded by `unconfirmed_count`. A separate list of decisions and manual entries must remain visible even at zero. Distinguish “all reviewed” from “no suggestions”. |
| [workspace.html](../../../../portal/templates/portal/workspace.html), [metric.html](../../../../portal/templates/portal/metric.html), [status.html](../../../../portal/templates/portal/status.html) | Reuse signed-in identity, sign-out, skip link and summary style. | The existing badge represents the whole sheet. Label row decisions separately. |
| [dashboard.html](../../../../portal/templates/portal/dashboard.html), [timesheet_detail.html](../../../../portal/templates/portal/timesheet_detail.html) | Continue reading stored recorded hours. | Never sum unconfirmed hours into either page. Preserve manager scope. |
| [portal.css](../../../../portal/static/portal/portal.css), [portal.js](../../../../portal/static/portal/portal.js) | Preserve focus, cards at 920 px and below, the narrow layout, private page restore and ordinary HTML submission. | An actions column affects the fixed table widths, group heading span of 7 and mobile grid. The Load Week button’s JavaScript delay cannot enforce one save in SQLite. |
| [TimesheetAdmin](../../../../portal/admin.py) | Consider existing admin and sample import paths in the design. | Staff with change permission can edit the weekly total. Agree how to keep it consistent once entries supply the total. |

## 6. Proposed storage changes for later review

These are **design options only**. The application, models and migrations are unchanged. The exact field names and decision states are proposals. See the [open decisions](../../../PB03/01-Requirements/Requirements.md) before choosing a schema.

The missing information is a lasting decision, its final hours and project, independently dated manual work, a way to recognise repeated saves and a way to carry earlier hours forward. A small design can store the current decision on its existing suggestion and manual work in a separate table. This keeps one contribution per suggestion and fits PB-02’s existing refresh filters.

| Proposed location | Purpose and checks |
| --- | --- |
| `TimesheetSuggestion.confirmation_status` | Extend the Django choices **and replace** `suggestion_unconfirmed` with an allowed-state check. New PB-02 rows still start `unconfirmed`. Allow `confirmed` and `rejected` only through valid transitions. Model a protected editable state if D1 or D3 requires one. |
| `TimesheetSuggestion.final_hours` and `final_project_name` | Store final values separately. On direct confirmation, copy the valid proposed values. On an edit, use the employee’s validated choices. Keep the original project, suggestion, date, reference, name, label and warnings. Require non-NULL hours and a nonblank permitted project for confirmation. Unconfirmed and rejected rows contribute zero. |
| `ManualTimesheetEntry` | Proposed foreign key to the sheet, work date, project, decimal hours, save identifier and timestamps. Derive owner from the sheet. Require a date inside its week, valid hours and a permitted project. Use a unique pair of sheet and save identifier to catch retries. |
| `Timesheet.opening_hours` | Preserve the amount that predates itemized work, using the weekly decimal format and 0–168 range. Copy once for existing sheets. Start new, empty drafts at 0.00. Keep `total_hours` as the value existing pages read. |
| `Timesheet.revision` | A proposed counter for detecting old forms. A successful employee change advances it once. Also detect a PB-02 source refresh by comparing the displayed row version or source snapshot with the saved row. |
| Project choices | The source tables only contain names. Obtain the permitted choices from a BA-agreed source. If assignments require a catalogue, evaluate project and employee assignment tables with stable IDs and retain original text for history. |

A manual entry cannot be a fabricated Jira row. The current source-type check, source-link triggers and refresh cleanup all assume a real Calendar or Jira source. A separate manual table avoids changing those assumptions. Extend week and owner protections to sheets containing manual work, even if the last suggestion disappears. Consider database guards for draft-only writes, amount precision, moves and deletions alongside server checks. Validate both old and new parents if a link can change.

The proposed current-state design preserves the latest decision across reloads. It would not by itself retain a full history of prior choices. If history is required, consider a linked decision log and count only the current contribution. A separate decision table alone would leave PB-02 seeing `unconfirmed` unless its refresh, deletion and display queries were changed too.

### Refresh behaviour to protect

- Keep the current four-part unique key and the default Unconfirmed state. A source change may update or remove an untouched suggestion.
- Skip confirmed and rejected rows on update **and** cleanup, even when a source becomes inactive or a meeting is cancelled. Never replace an employee’s project with a refreshed source project. Keep manual rows outside generation.
- If D1 allows saved edits before confirmation or D3 allows reopening, distinguish that state from ordinary `unconfirmed`. Otherwise Load Week can replace or delete the work. A protected edit contributes zero until confirmation. Decide with the BA how to present changed or withdrawn sources.
- Keep PB-02’s outstanding suggestion statistics separate. Provide an additional read of decided and manual rows for display, daily recorded sums and the recorded total. Label suggested and recorded capacity warnings clearly.

### SQLite migration risk

Django’s installed SQLite schema editor can replace a table when a constraint changes. A rebuild can remove triggers on that table or leave a trigger on another table pointing to a temporarily missing table. For example, the Calendar and Jira triggers query `portal_timesheetsuggestion`, and suggestion checks query `portal_timesheet`.

In a later stage, inventory trigger definitions and dependencies before any rebuild. Plan reversible removal and recreation of affected guards in the correct order, including the PB-01 precision guards. Validate links and totals first. Rehearse forward and recovery paths on a disposable copy, inspect the resulting schema and exercise invalid writes. A successful migration command alone cannot prove the triggers still work. Avoid editing 0001–0004. A reverse path that would discard decisions or violate the old unconfirmed-only check needs a data-preserving recovery strategy.

## 7. Preserve recorded hours and save exactly once

### Evidence from the four PB-01 records

| Sheet | Owner | Monday | Status | Hours | Suggestions here |
| --- | --- | --- | --- | ---: | ---: |
| TS01 | E01 | 30 Nov 2026 | Pending review | 6.00 | 0 |
| TS02 | E02 | 30 Nov 2026 | Pending review | 4.00 | 0 |
| TS03 | E03 | 30 Nov 2026 | Pending review | 7.00 | 0 |
| TS04 | E01 | 23 Nov 2026 | Draft | 2.00 | 0 |

All six additional sheets currently have 0.00 recorded hours. Together the ten sheets hold 19.00 hours. E01 sees 8.00 across all visible weeks. M01 sees 10.00 pending from E01 and E02. These comparisons help detect accidental changes to totals and permissions.

### Proposed calculation

**Recorded hours = opening hours + sum of confirmed final hours + sum of saved manual hours.**

1. On a future upgrade, copy each existing `total_hours` once into opening hours before accepting itemized decisions. Keep IDs, ownership, weeks, totals, statuses and timestamps unchanged. Include non-drafts for consistency, without reopening or editing their work.
2. On a fresh installation, make sure an imported sheet with a pre-existing total also receives that opening amount. A database migration cannot backfill rows that a loader creates later. New empty weeks start at zero.
3. Use decimal arithmetic, treating an empty sum as 0.00. Sum confirmed work and manual work separately. A single query joining both collections can repeat rows when each side contains several entries. Never use the last calculated total as the next opening amount.
4. Check the proposed daily totals under D2 and enforce the existing weekly range 0–168. The stored opening value has no daily breakdown. Ask the BA how to check an older week against daily limits and possible overlapping work. Avoid inventing dates or allocations.

**Preservation example.** For an isolated copy of TS04, 2.00 opening hours plus 1.25 of genuinely new manual work would give 3.25. Repeating the save leaves 3.25. A calculation using only the new entry would lose 2.00. In a fresh week the [BA example](../../../PB03/01-Requirements/BA/02-Sample-Data.md) gives 0.00 + 0.50 + 2.50 + 1.25 = 4.25. Friday’s 1.50 and rejected JT02 contribute nothing.

### Proposed write sequence

1. Accept a POST with Django’s CSRF form token. Require an active, authenticated employee. Obtain the sheet through the signed-in user’s scope, require Draft and locate the suggestion through that sheet. Ignore client-supplied owner, total, status and source changes. Do not create a missing week here.
2. Validate the action using a Django form. Check the permitted project and decimal hours for confirmation, edits and manual work. Manual dates must be in the sheet’s week. Rejection needs no duration. Reject stale or invalid input without changing the database.
3. Inside `transaction.atomic()`, recheck the current owner, Draft status, row and version. A transaction means the decision and weekly total both succeed or both roll back. Check retries before applying a new effect. A conditional update on the expected sheet revision can claim the change. If no row matches, re-read and handle a replay or show that the week changed.
4. For a suggestion, update its one decision subject to the expected state. Repeating an identical confirmation has no additional effect. An old confirmation must never undo a later rejection or reopening. For a manual entry, reuse one server-issued save identifier for the same submission. Match payload and owner on replay, reject different data using that identifier, and issue a fresh identifier for intentional new work. A unique date/project pair could reject legitimate entries under D4.
5. Recompute the affected day and week from saved values in the transaction. Exclude the old contribution when replacing a decision. If validation fails after any write, roll the entire transaction back. Update the saved total and change time together, then redirect to the selected Monday. On errors keep entered values and display a clear message.
6. The installed SQLite backend reports `has_select_for_update = False`. PB-02 calls `select_for_update()`, but SQLite provides no row lock through it. Combine database uniqueness, conditional writes and transactions. On a transient lock, retry the whole operation only after rollback, with the same save identifier and a bounded retry policy. Re-read the current state before each attempt. Test two sessions and a busy database.

## 8. Compatibility risks and checks

| Risk | How to detect it in later work |
| --- | --- |
| An old draft is silently reset or a save counts twice. | Compare every sheet before and after upgrade, run the TS04 example, repeat a manual POST and replace one confirmed amount. Compare dashboard, details and week. |
| A model change weakens PB-02’s initial-state rule. | Keep the intent of [test_cannot_start_confirmed](../../../../portal/test_pb02_data.py). Generation must begin Unconfirmed. Test invalid direct creation and valid later transitions separately. Recheck source and week guards with bulk operations. |
| A refresh hides or removes reviewed activity. | Test changed and ineligible sources, zero outstanding rows, an empty draft with manual work and the same JT01 on two dates. Check that decisions survive GET, Load Week and a new session. |
| A user can write a sheet they may only view. | Test every action with another employee, manager, signed-out user, wrong sheet/row pair and all three non-draft states. Recheck status after a form was opened. Preserve uniform denials and private caching. |
| A failed save leaves a partial decision. | Simulate a failure between the entry and total writes. Check the complete previous state, including revision, on rollback. Compare simultaneous changes against a fresh sum. |
| An existing PB-02 week creation issue affects a demo. | The [Stage 06 diagnostic](../../../PB02/04-Testing/Reports/Stage-06-Developer-Test-Report.md) reported HTTP 500 for a deliberately repeated generated sheet reference across different weeks. Existing records survived. This earlier diagnostic sits outside the passing suite and was not repeated or fixed here. |

See the [requirements and pending BA questions](../../../PB03/01-Requirements/Requirements.md), [future stages and verification plan](Stage-01-Implementation-Plan.md) and beginner guide.
