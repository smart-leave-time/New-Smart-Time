# PB-02 Stage 06 | Final developer testing and verification

**Smart Time and Leave Assistance · 15 December 2026 · Developer verification**

**124 Django tests passed, including 8 new regression tests.** Two additional Chrome checks passed. A separate test exposed one error when two different weeks were deliberately given the same generated timesheet ID. The previous records survived. Human testing and independent QA remain open.

## Testing objectives

- Check that PB-01 sign-in, permissions, saved timesheets and dashboard totals still work after loading suggestions.
- Follow a week from its calendar and Jira inputs through draft creation, calculation, storage and display. Verify the employee, date, source, hours and warnings at each step.
- Check repeated requests, invalid input, empty weeks, accessibility and smaller screens. Protect existing database records throughout the work.

### Material reviewed

I compared the code with [Requirements](../../01-Requirements/Requirements.md), the [business rules](../../01-Requirements/PB02-Business-Rules.pdf), all 12 sheets of the [sample workbook](../../01-Requirements/PB02-Sample-Data.xlsx), the [wireframe](../../02-Design/PB02-UI-Wireframe.pdf) and the [UML diagrams](../../02-Design/PB02-UML.pdf). I also reviewed the Markdown and PDF versions of the [Stage 02 database guide](../../05-Study-Materials/Markdown/Stage-02-Database-Guide.md), [Stage 03 week selection guide](../../05-Study-Materials/Markdown/Stage-03-Week-Selection-Guide.md), [Stage 04 suggestion guide](../../05-Study-Materials/Markdown/Stage-04-Suggestion-Generation-Guide.md) and [Stage 05 UI report](../../05-Study-Materials/Markdown/Stage-05-UI-Report.md), including the Stage 05 screenshots.

The implementation review covered settings, routes, authentication, permissions, models, migrations, sample loaders, views, [suggestion calculations](../../../../portal/suggestions.py), templates, CSS, JavaScript and existing tests. The workbook’s QA cases are reference scenarios. Its independent test results and approval fields were left untouched.

## Testing environment

| Item | Value |
| --- | --- |
| Branch | `feature/pb02-timesheet-suggestions` |
| Starting revision | `16cb51e PB-02: Complete responsive timesheet interface and suggestion display` |
| System | Windows 11 build 26300, PowerShell 5.1, Python 3.14.6 in the project virtual environment |
| Framework and database | Django 6.0.11, SQLite 3.50.4 |
| Test isolation | Django created a separate in-memory SQLite database. Demo and PB-02 sample imports ran there. Browser tests used a local Django test server. |
| Browser | Headless Chrome 159.0.8154.59 with Playwright 1.66.0. Viewport sizes were simulated. |
| Time | PB-02 uses Asia/Colombo. The workbook comparison used noon on 12 December 2026. A second test used noon on 15 December. The portal clock was unchanged. |

## Commands and automated results

These commands ran in PowerShell from the project root. The first line selected the existing virtual environment for that shell.

```powershell
$env:Path = (Resolve-Path .venv\Scripts).Path + ';' + $env:Path
git status -sb
git log -1 --oneline
Get-FileHash -LiteralPath db.sqlite3
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test
```

The initial Git status showed only `## feature/pb02-timesheet-suggestions...origin/feature/pb02-timesheet-suggestions`. The latest commit was `16cb51e`. The four Django commands ran before and after adding tests.

| Command | Actual result | Status |
| --- | --- | --- |
| `python manage.py check` | System check identified no issues (0 silenced). | Passed |
| `python manage.py makemigrations --check --dry-run` | No changes detected. | Passed |
| `python manage.py migrate --check` | No output, exit code 0. All migrations were already applied. | Passed |
| `python manage.py test` before additions | 116 tests in 21.171 seconds, OK. | Passed |
| `python manage.py test portal.test_pb02_regression --verbosity 2` | 8 tests in 0.843 seconds, OK. All four portal migrations applied to the fresh test database. | Passed |
| `python manage.py test --verbosity 2` | 124 tests in 13.593 seconds, OK. Used to verify the counts below. | Passed |
| `python manage.py test` final run | **124 passed, 0 failures, 0 errors, 0 skipped** in 13.924 seconds. Exit code 0. | Passed |

### Passed and failed tests by area

The counts describe one complete Django run. Repeated runs and the extra checks below are counted separately.

| Area | Test modules in `portal/` | Passed | Failed |
| --- | --- | ---: | ---: |
| PB-01 accounts, access, dashboards and saved records | `tests`, `test_auth`, `test_access`, `test_dashboard`, `test_acceptance` | 57 | 0 |
| Stage 02 database and imports | `test_pb02_data` | 19 | 0 |
| Stage 03 weeks and drafts | `test_pb02_week` | 14 | 0 |
| Stage 04 generation and calculations | `test_pb02_suggestions` | 16 | 0 |
| Stage 05 user interface | `test_pb02_ui` | 10 | 0 |
| Stage 06 regression checks | [test_pb02_regression.py](../../../../portal/test_pb02_regression.py) | 8 | 0 |
| **Total** | | **124** | **0** |

### New regression tests

A regression test checks that something which works today keeps working after a future change. The eight additions cover the following gaps.

1. Compare every imported meeting, Jira activity and employee schedule with the workbook, including records deliberately excluded from suggestions.
2. Reimport sample data after suggestions exist. Reload two dates in the week and compare all nine saved rows, including their IDs.
3. Open December, switch to November and return. Check the correct sources and the PB-01 dashboard total before and after.
4. Use the same reference on the same date for a Calendar meeting and a Jira activity. Keep both sources separate on repeat loads.
5. Move the test clock past the weekend. Check an hour on a scheduled day off and a Sunday task with unknown hours.
6. Load E02's empty week twice. Check that E02 gets one draft and E01 keeps TS04.
7. Sign out of a populated week, then try the same links and posted identifiers as E02 and M01. Check access to the saved draft and suggestions.
8. Simulate a locked database during refresh. Check the retry message, then load successfully using the same draft.

### Additional checks outside the Django suite

These were temporary local scripts. They used the existing Playwright installation or Python's SQLite tools. They are outside the repository and do not run with `manage.py test`.

```powershell
python "$env:TEMP\pb02_stage06_verify\browser_check.py"
python "$env:TEMP\pb02_stage06_verify\accessibility_check.py"
python "$env:TEMP\pb02_stage06_verify\collision_check.py"
$env:PYTHONPATH = (Get-Location).Path
python "$env:TEMP\pb02_stage06_verify\integrity.py"
Get-FileHash -LiteralPath db.sqlite3
```

| Check | Actual result | Status |
| --- | --- | --- |
| Browser workflow | 1 passed in 17.537 seconds. All 17 rendered workbook rows matched across E01, E02 and E03. | Passed |
| Keyboard and long text | 1 passed in 4.528 seconds. Tab and Enter loaded the week. Long text stayed inside the page. | Passed |
| Forced duplicate generated ID | 1 failed in 0.195 seconds. The second week returned HTTP 500. | **Failed** |
| Existing SQLite database | Integrity returned `ok`. No broken foreign keys, duplicate employee weeks, duplicate suggestions or invalid source links were found. | Passed |

Two earlier attempts to run the browser script stopped because of mistakes in the test script. A database query ran inside Playwright's asynchronous context, and a text search counted both row and cell descriptions. The corrected check inspected the preview in the browser and counted three distinct cells named “Hours unknown”. The Django navigation test separately checked that previews wrote no records.

### Database protection

The existing `db.sqlite3` was inspected in read-only mode. `PRAGMA integrity_check` and `PRAGMA foreign_key_check` checked the file and its relationships. Additional queries checked the employee, source, date and week links. The database contained 8 sheets and 11 suggestions, all unconfirmed. It had 4 applied portal migrations and 13 triggers that guard database writes.

The SHA-256 file fingerprint below was identical before and after testing. No existing records were deleted or reset.

```text
44967241A9CE2E47221544907E5E98B0AE151AC96ED3627A76D229793D1F2356
```

## Requirements coverage

The QA numbers refer to the workbook. “Passed” means the stated developer checks produced the expected result. No manual sign-off is implied.

| Requirement | Expected result | Actual result | Status |
| --- | --- | --- | --- |
| 1. PB-01 compatibility · QA11, QA14 | Keep existing access, dashboard and saved hours. | 57 PB-01 tests passed. E01's dashboard stayed at 8.00 hours after two additional drafts. | Passed |
| 2. Authentication and authorization · BR-01, QA10 | Require a valid employee account for My Timesheet. | Signed-out requests returned to sign-in. Managers and accounts without a profile received access denied. Tests covered inactive users, sign-out and protected forms. | Passed |
| 3. Week selection and drafts · AC-01, BR-02/03, QA01, QA13 | Select a Colombo Monday–Sunday week. Preview without writing. Create or reuse one draft on Load Week. | Previous and Next worked. 10 December selected 7–13 December. A new draft started at 0.00. MT12 and JT08 appeared only in the earlier week. | Passed for normal loads |
| 4. Accepted meetings · AC-02, BR-04, QA02 | Use the completed meeting duration and identify the source. | Calendar / MT01, Daily stand-up, Portal, 09:00–09:30 displayed 0.50 Estimated. Invalid intervals were rejected. | Passed |
| 5. Excluded activities · BR-04, QA04 | Skip cancelled, declined, unfinished, pending and future events. | MT05, MT06, MT07, MT08 and future task JT10 were absent at the cutoff. MT07 appeared after it finished. | Passed |
| 6. Jira hours · BR-05, QA02, QA05 | Use actual logs. Leave missing time unknown. | JT01 showed 3.00 Logged on Monday and 1.50 on Friday. JT04 kept 8.00 without separate activity. JT02 and JT09 stayed blank. Inactive JT05 was absent. | Passed |
| 7. Meeting conflicts · BR-06, QA06 | Leave both conflicting durations blank. Allow touching endpoints. | MT02 and MT03 both showed overlap warnings. MT10 and MT11 contributed 1.00 each. Contained and chained overlaps also passed. | Passed |
| 8. Daily capacity · BR-07, QA07, QA08 | Compare known hours with that employee's schedule. Warn only above capacity. | E01 had 9.00 against 8.00 and E02 had 5.00 against 4.00. Each warned by 1.00. E03 had 7.00 against 7.00 with no warning. | Passed |
| 9. Missing hours and warnings · BR-09, QA05–07 | Distinguish unknown time, overlap and missing schedules. | Three unknown durations displayed a dash and Hours required. JT02 showed No worklog. A missing schedule produced a separate notice. A scheduled zero was treated as zero. | Passed |
| 10. Duplicate prevention · BR-08, QA09 | Keep one sheet per employee/week and one row per source type, reference and day. | Repeated imports, reloads and two concurrent requests preserved one populated draft with nine rows. A forced ID clash across different weeks prevented the second load. | **Passed for repeats. Failed for forced ID clash.** |
| 11. Employee isolation · BR-01, QA10 | Ignore another employee's posted ID and protect their saved draft. | E02 saw MT09 and could not see E01's MT01 or draft detail. M01 could view permitted pending records only. | Passed |
| 12. Unconfirmed status · BR-10, QA14 | Leave suggestions unconfirmed without editing or submission controls. | All nine E01 rows were Unconfirmed. The draft provided no confirm, edit, reject or submit actions. | Passed |
| 13. Recorded hours · BR-03/10, QA11, QA14 | Preserve existing hours and decisions. | TS01 stayed Pending review at 6.00. TS04 stayed Draft at 2.00. A test draft retained 4.25 on refresh. Pending, approved and rejected views were read-only. | Passed |
| 14. Empty weeks and invalid dates · BR-09, QA12 | Show an empty message. Reject invalid input without creating sheets. | Repeating 23–29 November as E02 produced one empty 0.00 draft. Missing, malformed and impossible dates showed errors without writes. | Passed |
| 15. Responsive UI and accessibility · BR-09 | Keep content, controls, warnings and keyboard focus usable. | Six Chrome widths passed layout checks. Accessible labels, error links, focus order and keyboard loading were checked. Physical devices and screen readers remain open. | Partial coverage |
| 16. Database integrity and migrations | Match the models and keep existing records intact. | No missing or pending migrations. Integrity and relationship checks passed. The database fingerprint stayed the same. | Passed |
| 17. Stages 02–05 · AC-03, QA03 | Use the local workbook data through import, selection, calculation and display. | 12 meetings, 11 Jira activity records and 21 weekday schedules matched. The tests matched 17 expected suggestions, 6 exclusions and 11 daily checks. No live Calendar or Jira service was needed. | Passed |

### Why the demo can show different totals

Both rows below use E01 and the same 7–13 December 2026 draft. Each result followed **Load Week** in the test environment.

| Colombo test clock | Unconfirmed | Suggested hours | Entries missing hours | Recorded hours |
| --- | ---: | ---: | ---: | ---: |
| 12 December at noon, workbook example | 9 | 16.00 | 3 | 0.00 |
| 15 December at noon | 11 | 17.00 | 4 | 0.00 |

At the workbook cutoff, Monday contributed 3.50 hours, Tuesday 2.00, Wednesday 9.00 and Friday 1.50. Later, Saturday's MT07 added 1.00 hour against a zero-hour schedule. Sunday's JT10 added one entry with unknown time. **Estimated** describes a calendar duration. Jira suggestions use logged time or show **Hours required**. The portal never fills a missing Jira log with an estimate.

## Responsive UI and accessibility evidence

The browser loaded E01's nine rows at each width. It measured horizontal scrolling and checked the header, date controls, summaries, warnings and suggestion cells for overlap. The same dates, activities, source IDs, projects, hours, labels, warnings and statuses were present at all six widths.

| Chrome viewport | Summary and activity layout | Horizontal overflow | Overlap detected |
| --- | --- | ---: | --- |
| 320 × 760 | One column, stacked date and button, cards | 0 px | No |
| 375 × 812 | Two columns, date and button on one line, cards | 0 px | No |
| 768 × 1024 | Two columns and full-width cards | 0 px | No |
| 1024 × 768 | Four columns and a seven-column table | 0 px | No |
| 1366 × 820 | Four columns and a seven-column table | 0 px | No |
| 1440 × 900 | Four columns and a centred table | 0 px | No |

- The header followed Skip to content, Dashboard, My Timesheet and Sign out in keyboard order, with visible focus. At 375 px, Enter on the skip link focused the main content. Tab reached both week links, the date and Load Week. Enter loaded all nine rows.
- Chrome exposed seven column headings and three cells named “Hours unknown”. The invalid date field pointed to its error message. Eight sampled colour combinations for warnings, labels and controls had calculated contrast ratios from 6.20 to 9.01 against their backgrounds.
- A second layout run used a 64-character reference and long activity and project names in the browser only. The checked elements stayed inside the page at all six widths.
- E02 loaded and opened a saved week and signed out with JavaScript disabled. Rapid repeat submissions sent one request. After an interrupted request, the button recovered after five seconds or immediately on a date edit. Retrying preserved the same reference and nine rows.

## Issues discovered

### Open issue · Two different weeks can receive the same generated reference

**Impact** — An employee can get a server error when creating the second draft. The Stage 03 guide already identified this risk. It required a deliberately forced ID in this run. Normal reloads and concurrent requests for the same week passed.

**How to reproduce in an isolated Django test**

1. Load both demo datasets in a fresh test database, sign in as E01 and set the workbook clock.
2. Set `client.raise_request_exception = False` so the test can inspect the HTTP response. Use `patch("portal.views.uuid4", return_value=UUID(int=0))` for both requests.
3. Post `2026-12-07` and then `2026-11-16` to `/employee/my-timesheet/`. These are two different weeks without existing sheets.
4. Check that the second request handles the duplicate ID without a server error. Compare saved sheets and suggestions before and after that request.

The first request redirected normally with HTTP 302. The second returned **HTTP 500** with a `timesheet_id` validation error. All five existing test sheets and nine suggestions matched their previous values. The second week was unavailable.

In [load_employee_week](../../../../portal/views.py), the recovery step looks for an existing sheet for the requested week. A matching ID on a different week leaves that lookup empty, so the error is raised again. A future fix could retry with a fresh reference and show a clear message if creation still fails. Application behaviour was left unchanged.

### Missing test coverage and pending decisions

- Browser automation covered Chrome on Windows. Physical phones, touch interaction, other browser engines, high zoom and spoken output from a screen reader remain unverified. The checks do not establish full accessibility compliance.
- Two simultaneous loads and a simulated database lock were tested. Sustained multi-user traffic and long-running database contention were outside this run.
- The three proposed business rules for unknown Jira time, overlapping meetings and employee-specific capacity still await business analyst approval. This report evaluates the current proposal.
- The workbook's independent QA cases remain open for a human tester. The editable UML file linked in Requirements was absent. The three diagrams in the supplied PDF were available.

## Manual testing checklist

**All items below are pending.** Use a disposable copy with the sample accounts. Load Week can create or refresh records. Record the tester, date, device, expected result, actual result and evidence for each check.

- [ ] Sign in as E01. Check the name, ID, dashboard total and current Colombo week. Preview both adjacent weeks before loading.
- [ ] Load 7–13 December, then load another date in the same week. Check that the reference stays the same. Compare the totals with the correct test clock above.
- [ ] Inspect MT01, JT01, JT02, MT02, MT03 and JT04. Read both overlap warnings and Wednesday's capacity warning. Check that each activity has a source and status.
- [ ] Switch to 16–22 November, then return. Confirm that MT12 and JT08 stay in November and recorded hours stay unchanged.
- [ ] Open TS01 and TS04. Check 6.00 pending and 2.00 draft hours, the saved-sheet links and the return to the dashboard.
- [ ] Sign out and use Back. Sign in as E02 and try E01's saved draft link. Load 23–29 November twice. Check one empty draft and try an invalid date.
- [ ] Sign in as M01. Check the pending list and try My Timesheet directly. Confirm that personal suggestions stay private.
- [ ] Repeat the employee flow on a phone, tablet and desktop, with keyboard only, high zoom and a screen reader. Check focus, date errors, warning text and the announcement of unknown hours.

## Final developer assessment

The normal PB-02 workflow is suitable for a second-year university MVP demonstration. The strongest example is E01's weekly view. It shows how a meeting and a Jira log contribute to suggested time, why some hours remain unknown and why the employee's saved total stays unchanged.

The forced reference collision remains a reliability issue. The manual checklist and independent QA are still outstanding. Stage 06 added only the regression tests and this report. No application code, migrations, dependencies or existing database records changed. No commit or push was made. Work stopped at Stage 06.
