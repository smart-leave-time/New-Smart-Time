# PB-02 · Automatic timesheet suggestions

[Start studying](../05-Study-Materials/README.md) · [Quick revision PDF](../05-Study-Materials/00-Start-Here.pdf) · [Download the study pack](../05-Study-Materials/PB02-Study-Materials.zip)

Sprint 1 · E2 Timesheet entry · High priority · Developer Sanjay · BA review pending

As an employee, I want the portal to suggest my weekly entries from my meetings and tasks so that I do not fill my timesheet from memory.

## Acceptance criteria from the backlog

| ID | What must happen | Workbook checks |
|---|---|---|
| AC-01 | Show the signed-in employee’s suggestions for the selected week. | QA01, QA13 |
| AC-02 | Identify the meeting or task behind every suggestion. | QA02 |
| AC-03 | Use sample calendar and Jira records. No live integrations are required. | QA03 |

## Proposed behaviour for development

1. Open My Timesheet from the employee dashboard. Default to the current Monday–Sunday week in Asia/Colombo. Check employee access on every request.
2. On Load week, reuse the employee’s sheet for the selected Monday. Create a draft with zero recorded hours only if missing. Display non-drafts read-only. Keep the PB-01 unique employee/week constraint.
3. Read only that employee’s eligible sample activities. Use the duration of accepted, finished meetings. Flag invalid intervals. Skip future, cancelled, declined and pending events.
4. Use positive daily Jira logs even when there was no other task activity. Skip inactive days without logged time. Keep unknown durations blank.
5. Keep each source once per employee, source type, reference and local date. Refresh only unconfirmed suggestions. Preserve recorded hours and review decisions.
6. Group results by date. Show activity, project, source type and ID, hours, label, status and warnings. New rows start Unconfirmed. Show an empty message when no rows qualify.
7. Keep all suggestion totals separate from recorded hours. Leave confirmation, editing, rejection and manual input to PB-03. No submission, approval or leave changes.

## Decisions for Warun

- [ ] Keep active Jira tasks with no worklog visible with blank hours.
- [ ] Mark both overlapping meetings and leave both durations blank. Touching endpoints do not overlap.
- [ ] Compare known hours against the employee’s weekday schedule. Warn only above capacity. Never cap logged hours or pad the day.

Record approval or revisions on page 3 of [Business rules](PB02-Business-Rules.pdf).

## Development and verification

| Stage | Work | Completion check |
|---|---|---|
| 01 | Set up the feature branch and capture the baseline | Existing Django checks and PB-01 tests pass. |
| 02 | Add sample sources, capacity and suggestion models, migrations and loader | Repeating the import keeps the same records and preserves PB-01 data. |
| 03 | Add the employee week selector and draft lookup | Reopening the same week reuses one draft. TS01 and TS04 retain their original hours and status. |
| 04 | Generate suggestions | Match the Expected, Excluded and Daily checks worksheets using the test clock. |
| 05 | Build My Timesheet | Compare desktop, mobile, empty and read-only screens to the wireframe. |
| 06 | Run regression and feature tests | Record the Django results and the developer’s manual checks separately from independent QA. |
| 07 | Prepare the pull request and handover | Supply build ID, setup instructions, evidence and known issues to Nusaiba. |

## Reference case

Use a separate test database. Fix the test clock at 12 December 2026, 12:00 Asia/Colombo for the sample results only. Never hardcode the clock in the portal. For E01 on 7–13 December, expect 9 unconfirmed suggestions, 16.00 known hours, 3 blank durations and 0.00 recorded hours on a new draft. Wednesday exceeds capacity by 1.00 hour. Results may change as future meetings finish when using the real clock.

[Workbook and 14 QA cases](PB02-Sample-Data.xlsx) · [Wireframe](../02-Design/PB02-UI-Wireframe.pdf) · [UML diagrams](../02-Design/PB02-UML.pdf) · The editable source `PB02-UML.drawio` is unavailable.
