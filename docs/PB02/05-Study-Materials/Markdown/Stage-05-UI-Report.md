# PB-02 Stage 05 | My Timesheet

**Updated 15 December 2026 · `feature/pb02-timesheet-suggestions`**

Employees can choose a week, see where each suggestion came from and compare suggested hours with the hours saved on their timesheet. The existing PB-01 header shows the signed-in employee, ID, role, dashboard link, active page and sign-out button.

## Reading the screen

[Desktop](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-1366.png) · [Tablet](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-768.png) · [Mobile](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-375.png)

### Review fixes

- **Interrupted loads.** If the browser stops loading the week, changing the date restores the button immediately. A five-second fallback lets the employee retry the original date. The browser sends no automatic retry.
- **Saved timesheets.** The [employee view](../../04-Testing/Reports/Stage-05-Screenshots/saved-mobile.png) keeps My Timesheet and Sign out. In the [manager view](../../04-Testing/Reports/Stage-05-Screenshots/manager-saved.png), the header identifies the manager while the record identifies the employee. Managers still have no My Timesheet link.
- **Keyboard navigation.** On small screens, the employee header places Dashboard, My Timesheet and Sign out on one line in Tab order.

### Workbook example

For the [workbook](../../01-Requirements/PB02-Sample-Data.xlsx) example, the test clock was set to **12 December 2026 at noon in Colombo**. E01 loaded the week of 7–13 December in an isolated test database.

| Card | Result | Meaning |
| --- | ---: | --- |
| Unconfirmed suggestions | 9 | All nine activities are still unconfirmed. |
| Suggested hours | 16.00 | Only activities with a known duration contribute. |
| Hours required | 3 entries | Two meetings overlap and one Jira task has no worklog. |
| Recorded hours | 0.00 | The new draft has no saved time. |

On Wednesday, 9 December, the service returned **9.00 suggested hours**, **8.00 hours of capacity** and **1.00 hour over capacity**. The warning shows all three values. The Jira worklog still shows its full 8.00 hours.

The date shown above each group applies to all its rows. A dash means the duration is unknown. A day can have 0.00 known hours even if an activity still needs hours. A missing schedule produces a separate warning for an affected day. A configured zero-hour day is a valid schedule.

## Files and implementation

| File | Change |
| --- | --- |
| `portal/templates/portal/my_timesheet.html` | Updated the heading, status, date range, reference, date form, four summary cards and messages for unloaded, empty, invalid and read-only weeks. |
| `portal/templates/portal/suggestions.html` | Added the capacity notices and weekly suggestions table. Each populated day has its own table body, date heading and daily totals. |
| `portal/templates/portal/metric.html` | Added an optional unit so the existing dashboard card can show a count of entries or a number of hours. |
| `portal/templates/portal/icon.html` | Added small SVG icons for Jira, warnings and recorded time. |
| `portal/static/portal/portal.css` | Updated the week controls, employee header on small screens, focus indicator, badges, table column widths and card layout. |
| `portal/static/portal/portal.js` | Added loading feedback, protection against rapid repeat submissions and recovery after an interruption. |
| `portal/views.py` | Reused the signed-in viewer's identity on dashboards, My Timesheet and permitted saved sheets. |
| `portal/test_access.py` | Updated the read-only page test to allow exactly one CSRF-protected sign-out form in the header and no forms in the record. |
| `portal/test_pb02_ui.py` | Added ten Django integration tests, including employee and manager detail headers. |
| `docs/PB02/05-Study-Materials/Markdown/Stage-05-UI-Report.md` and [screenshots](../../04-Testing/Reports/Stage-05-Screenshots) | Added this report and twelve browser screenshots. |

**HTML and Django.** The page extends `workspace.html` and reuses the existing status, icon and metric templates. Previous Week and Next Week are ordinary GET links. Load Week sends the existing date form and CSRF token by POST. Django still chooses the Monday, checks access and redirects after a successful load. Only drafts receive the Stage 04 summary.

The four cards read `unconfirmed_count`, `suggested_total`, `required_count` and `sheet.total_hours`. The template uses `days` for the rows, totals, capacity and excess. It formats hours to two decimals. The service still owns all calculations. Each row uses the saved source reference, activity, project, label, warning and status.

**CSS and accessibility.** A single table provides column, row and date group headings. At 920 pixels and below, CSS displays the same rows as cards. Long names and IDs can wrap. Text identifies each badge and warning. An unknown duration has a visible dash and the screen-reader text “Hours unknown”. The date input has a label and Django connects validation errors to the field.

**JavaScript.** On a valid submit, the button changes to “Loading…” and a status message announces the action. The date and CSRF token stay enabled. The browser can cancel a POST without sending the page an error event. The script therefore clears the loading state on a date edit, when the page is shown again, or after five seconds. A slow request can still be in progress when the button becomes available again. The server continues to enforce one sheet per employee and week. With JavaScript disabled, Django still handles the form and links.

## Verification

The original suite passed **106 tests in 14.886 seconds** before development. The first Stage 05 implementation passed 114 tests. After the three review fixes, the suite passed **116 tests in 13.079 seconds**.

| Command using the project virtual environment | Result |
| --- | --- |
| `python manage.py check` | Passed with no issues. |
| `python manage.py makemigrations --check --dry-run` | Passed with no changes detected. |
| `python manage.py migrate --check` | Exit code 0. No pending migrations. |
| `python manage.py test portal.test_pb02_ui` | All 10 new tests passed. |
| `python manage.py test` | All 116 tests passed. |

The new tests cover the header, navigation, date controls, two employees’ different totals, source references, labels, unresolved hours, both overlap warnings, capacity and missing schedules. They also check a saved 4.25-hour draft, empty weeks, invalid input, pending, approved and rejected sheets, and manager access.

The SHA-256 checksum of the project’s `db.sqlite3` was identical before and after testing. The view changes provide header information only. No models, migrations, services, forms, permissions, URLs or dependencies changed.

### Chrome checks

A temporary Playwright test ran against Django’s local test server with an in-memory SQLite database and demo accounts. The browser was headless Chrome 159.0.8154.59 on Windows. Each link opens a full-page screenshot.

| Viewport | Observed result |
| --- | --- |
| [375 × 812](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-375.png) | Wrapped header, two summary columns and individual activity cards. |
| [768 × 1024](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-768.png) | Two summary columns and full-width cards with visible references and warnings. |
| [1024 × 768](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-1024.png) | Four summaries in a row and a seven-column table. |
| [1366 × 820](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-1366.png) | Week controls on one line and aligned daily totals. |
| [1440 × 900](../../04-Testing/Reports/Stage-05-Screenshots/timesheet-1440.png) | The dashboard’s maximum content width keeps the table centred. |

No horizontal page overflow was detected at these widths or at 320 pixels. A separate layout check used long names and a 64-character source reference. The content wrapped and stayed within the page.

The browser checks covered the skip link, keyboard focus, week navigation, opening a saved sheet, sign-out and manager denial. Tab order matched the visible header controls at all five widths and at 320 pixels. Rapid repeated submissions produced one POST. After an interrupted POST, the button recovered after five seconds. On a second interruption a date edit immediately restored the button. A manual retry kept the same sheet reference and nine rows. A second employee loaded a week, navigated and signed out with JavaScript disabled.

Other screenshots show an [unloaded week](../../04-Testing/Reports/Stage-05-Screenshots/unloaded.png), an [empty draft](../../04-Testing/Reports/Stage-05-Screenshots/empty-desktop.png), a [pending sheet](../../04-Testing/Reports/Stage-05-Screenshots/pending-desktop.png), an [invalid date](../../04-Testing/Reports/Stage-05-Screenshots/invalid.png) and [E02 without JavaScript](../../04-Testing/Reports/Stage-05-Screenshots/no-js.png).

## How to check manually

Use a disposable development copy with the demo accounts and PB-02 sample data. **Load Week can create a draft and refresh suggestions** in the connected database. Browsing adjacent weeks only previews them.

1. From the project root, run `.\.venv\Scripts\python.exe manage.py runserver`. Open [the local portal](http://127.0.0.1:8000/) and sign in as E01.
2. Open **My Timesheet** from the employee dashboard. Check the active link, name, role and ID. Use Tab and Enter to move between weeks.
3. Choose 10 December 2026 and select **Load Week**. Check the displayed Monday and Sunday, reference and draft badge. Load the same week again and compare the reference.
4. Check MT01, JT01, JT02, MT02, MT03 and JT04. Both overlapping meetings and the task without a worklog should show a dash and **Hours required**. Check Wednesday’s excess and compare the saved hours with the dashboard.
5. Load 2 December 2026. TS01 should show **Pending review**, 6.00 recorded hours and a working **View saved sheet** link. On 25 November, TS04 should retain its 2.00 recorded hours.
6. Sign in as E02 and load 25 November 2026 for an empty draft. Open [an invalid date](http://127.0.0.1:8000/employee/my-timesheet/?date=invalid) and check the error beside the date field.
7. Repeat at the five widths above and with JavaScript disabled. Sign in as M01 and open [My Timesheet](http://127.0.0.1:8000/employee/my-timesheet/) directly. Expect access denied.

## Limits and Git summary

The portal uses the real Colombo clock. Later activity can change the workbook example. With the original sample data, MT07 and JT10 become eligible after the test cutoff. Use the focused Django tests to reproduce the fixed example. Browser checks used simulated viewport sizes. Physical devices, other browser engines and screen-reader software were not tested.

Only Stage 05 presentation and testing are included. Confirmation, editing, rejection actions, time entry, submission, manager approval and leave workflows remain outside this change.

`git diff --stat` reported seven modified tracked files with 308 insertions and 116 deletions. The two new code files, this report and twelve PNGs are separate untracked files. No commit or push was made.
