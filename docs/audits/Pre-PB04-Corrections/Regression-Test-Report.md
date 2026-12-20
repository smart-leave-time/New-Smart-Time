# Regression test report

**Smart Time and Leave Assistance** · Pre-PB04 corrections · 17 December 2026 · `main` at `1fe2e22` with uncommitted corrections

[Corrections](Defect-Correction-Report.md) · [Defect register](Updated-Defect-Register.xlsx) · [Manual retest](Manual-Retest-Checklist.xlsx) · [Documentation gaps](Documentation-Gap-Report.md) · [PB04 readiness](PB04-Readiness-Reassessment.md) · [Study guide](Correction-Study-Guide.md) · [Evidence folder](Evidence)

> **Result: no regressions found.** All 262 automated tests pass, all 17 independent scenario re-checks pass and all 20 Chrome checks pass. PB01, PB02, PB03 and PB11 still work together. These results come from the developer who made the corrections. They are **not** independent QA approval, and manual acceptance is still pending.

## 1. Summary

| Area | Result |
| --- | --- |
| Django system check | No issues, exit 0 |
| Migrations | No model changes detected. All 24 migrations applied, including portal 0001–0006. |
| Automated tests | **262 run, 262 passed, 0 failed, 0 errors, 0 skipped** (29.1 s) |
| Original audited tests | 229 of 229 pass. None were changed or removed. |
| New tests | 33 of 33 pass. 23 of them fail on the uncorrected code, which proves they detect the defects. |
| Independent re-run of audit scenarios | 17 of 17 pass |
| Browser checks (Chrome 159) | 20 of 20 pass |
| E01 worked example | 4.25 h reached and kept: in tests, in the independent re-run and in Chrome |
| Record check on the project database | "Checked 11 timesheets and 4 projects. No differences found. No records were changed." |
| Project database | Unchanged. The SHA-256 was identical before and after every step. |

## 2. Test environment and isolation

| Item | Value |
| --- | --- |
| Machine | Windows 11 Home 10.0.26300 |
| Software | Python 3.14.6, Django 6.0.11, SQLite (bundled), Google Chrome 159.0.8154.59 (installed, headless, driven by Playwright) |
| Code | `main` at `1fe2e22` plus the uncommitted corrections. No commit, push or branch change. |
| Automated tests | Django's in-memory test database `file:memorydb_default?mode=memory&cache=shared` |
| Independent re-run | A fresh in-memory database loaded with `load_demo_data` and `load_pb02_data`. Sample clock 12 December 2026 12:00 (Asia/Colombo), as in the audit. |
| Browser checks | A disposable SQLite file in a temporary folder, migrated and seeded fresh for each run, with random one-time passwords. The project `db.sqlite3` was never opened. |
| Project database | SHA-256 `108ef284ebd2188c88ac02e230b6c1675ced24d8ebddd02a161a07fcf7781446` before and after all work |

## 3. Django commands

Each command ran on its own and its real exit code was recorded ([command results](Evidence/stage08-command-results.txt)).

| Command | Exit code | Output |
| --- | --- | --- |
| `python manage.py check` | 0 | System check identified no issues (0 silenced). |
| `python manage.py makemigrations --check --dry-run` | 0 | No changes detected |
| `python manage.py migrate --check` | 0 | No unapplied migrations |
| `python manage.py showmigrations` | 0 | 24 of 24 applied: admin 3, auth 12, contenttypes 2, portal 6 (0001–0006), sessions 1 |
| `python manage.py test --verbosity 2` | 0 | Found 262, ran 262, OK (full log unavailable in Git, see [command results](Evidence/stage08-command-results.txt)) |
| `python manage.py check_records` | 0 | Checked 11 timesheets and 4 projects. No differences found. No records were changed. |
| `python manage.py check --deploy` (for information) | 0 | 7 deployment warnings, the same as in the audit (gap G04). Not a regression. |

## 4. Automated tests by feature

| Feature | Test modules | Tests | Result |
| --- | --- | --- | --- |
| PB01 sign-in, access, dashboard | `test_acceptance` 4, `test_access` 15, `test_auth` 11, `test_dashboard` 9, `tests` 18 | 57 | 57 pass |
| PB02 weekly suggestions | `test_pb02_data` 19, `test_pb02_regression` 8, `test_pb02_suggestions` 16, `test_pb02_ui` 10, `test_pb02_week` 14 | 67 | 67 pass |
| PB03 confirm, edit, reject, manual | `test_pb03_data` 17, `test_pb03_decisions` 12, `test_pb03_manual` 11, `test_pb03_ui` 8, `test_pb03_workflow` 6 | 54 | 54 pass |
| PB11 projects | `test_pb11_access` 11, `test_pb11_models` 16, `test_pb11_views` 24 | 51 | 51 pass |
| Pre-PB04 corrections (new) | `test_pre_pb04_admin` 10, `test_pre_pb04_week` 6, `test_pre_pb04_projects` 16, `test_pre_pb04_workflow` 1 | 33 | 33 pass |
| **Total** | 21 modules | **262** | **262 pass** |

### Proof that the new tests detect the defects

The 33 new tests were also run against a copy of the uncorrected audited code (`1fe2e22`). Only the names the new tests import were added to that copy; its behaviour was not changed ([baseline summary](Evidence/baseline-new-tests-summary.txt)).

| On the uncorrected code | Tests | Meaning |
| --- | --- | --- |
| Fail | 23 | They detect D01–D05. Examples: I48 and I49 returned 302 instead of 403. I30 returned 500. `Café`, `CAFÉ` and `Café` were all saved. The warning was outside the Team section. |
| Pass | 10 | Preservation tests that must pass both before and after. Examples: open projects keep their task instructions, a reopened week reuses its sheet, `Cafe` and `Café` stay different, page-level messages stay at the top. |
| After the corrections | 33 of 33 pass | |

### Audit tests named in the brief

| Audit ID | Test | Result |
| --- | --- | --- |
| T226 | `test_pb02_week.ConcurrentDraftTests.test_two_connections_load_one_draft`: two connections loading the same week make one draft | Pass |
| T122 | `test_pb03_decisions.DecisionTests.test_existing_total_discrepancy_blocks_write` | Pass |
| T176 | `test_pb11_models.ProjectRecordTests.test_name_is_unique_ignoring_case` | Pass |

## 5. Independent re-run of the audit scenarios

A separate script repeated the audit's scenarios against the corrected code ([results](Evidence/independent-recheck-after.json)). It used separate signed-in clients for each role, and none of the project test code.

| ID | Scenario | Expected and observed | Result |
| --- | --- | --- | --- |
| I19 | E01: start, confirm MT01, edit JT01 to 2.50, reject JT02, manual Portal 1.25, replay, new session | Totals 0 → 0.50 → 3.00 → 3.00 → 4.25 → 4.25 → 4.25, one manual entry | PASS |
| I20 | Original values kept, Friday kept separate, rejected work excluded | As expected | PASS |
| E01-BRK | Breakdown of 4.25 | opening 0.00 + confirmed 3.00 + manual 1.25 | PASS |
| E01-OTH | E02 tries to decide or add work on E01's draft | Refused | PASS |
| E01-MGR | M01 looks for E01's draft | Not on the dashboard. Detail page refused. | PASS |
| E01-PEN | E01 writes to pending TS01 | 403, and TS01 stays 6.00 | PASS |
| I25 | Change MT02's project and supply missing hours | Internal (source Portal), 0.25 h, total 4.50 | PASS |
| I48 | Admin changes the 4.50 draft to 5.00 | 403, stays 4.50. Next employee save 302 → 5.50. Matches entries. | PASS |
| I49 | Limited staff (change_timesheet, CSRF) changes pending TS01 to 7.00 | Page 200 (view only), POST 403, total and opening 6.00, manager sees 6.00 | PASS |
| I27 | Pending review: manager view, employee POSTs, model, bulk and admin changes | Manager 200 and listed. Employee 403/403. Model and bulk refused. Admin 403. Total 5.50. | PASS |
| I28 | Approved: same checks | Manager 403 (only pending sheets are shown). Employee 403/403. Model and bulk refused. Admin 403. Total 5.50. | PASS |
| I29 | Rejected: same checks | Same as I28 | PASS |
| I30 | Two weeks forced to share one generated reference | 302, 302, two sheets, first week unchanged | PASS |
| I31 | Collisions until the retries run out, then a normal retry | 200 with the message, nothing saved. Retry 302, one sheet. | PASS |
| B10 | Create `Café`, `CAFÉ`, `café` | 302, 200, 200. One project. | PASS |
| B09 | Empty completed project | Neutral text, no invitation, no Load Jira button, write refused, 0 tasks | PASS |
| CHK | `check_records` after all scenarios | No differences | PASS |

## 6. E01 worked example

The brief asked for: 0.00 → MT01 0.50 → JT01 changed to 2.50 and confirmed → JT02 rejected → manual Portal 1.25 = **4.25**.

| Check | Automated test | Independent re-run | Chrome, real date 17 Dec 2026 |
| --- | --- | --- | --- |
| Step totals | 0.00, 0.50, 3.00, 3.00, 4.25 | Same | Same |
| Refresh keeps 4.25 | Yes | Yes | Yes |
| Sign out and in keeps 4.25 | Yes | New session: yes | Yes. While signed out, the week page sends you to sign-in. |
| Duplicate saves do not add | Same save ID counted once | Yes | Replayed manual save and replayed MT01 confirm both return 302 with "This manual entry was already saved." and "This suggestion has already been reviewed." The total stays 4.25 with one manual line. |
| Other employee cannot change it | Yes | Yes | E02: view 403, decision 403, manual 403. E01 still 4.25. |
| Manager cannot see the draft | Yes | Yes | M01: not on the dashboard, detail 403 |
| Pending records protected | Yes | Yes | TS01 forced manual POST 403, stays 6.00 |
| Admin shows a matching breakdown | Yes | Yes | 0.00 + 3.00 + 1.25 = 4.25, match icon ✓ |

## 7. Browser checks (Chrome 159)

Fresh disposable database, real clock ([results](Evidence/browser-checks-after.json), [screenshots](Evidence)).

| ID | Check | Observed | Result |
| --- | --- | --- | --- |
| B07-1366 | E02 overload saved on PR001 at 1366 × 850 | Warning inside Team, top 136.8 px, fully visible. Exact text ends "That is 4.00 h over capacity." Success message in Team. One warning on the page, none at the top. Name and ID on separate lines. No horizontal overflow. | PASS |
| B07-375 | Same at 375 × 812 | Top 131 px, fully visible, "5.00 h over capacity", same other checks | PASS |
| B10-UI | Create `Café`, then `CAFÉ`, `  café  ` and `PORTAL` | Café saved (PR005). The other three are refused with "A project with this name already exists." One Café in the list. | PASS |
| PB11-SCOPE | M01 project list and M02's PR003 | Lists PR001, PR002, PR004 and PR005. PR003 returns 403. | PASS |
| PB11-SETUP | Add environment, team member and task on Café | Each saved. Each message shown in its own section. | PASS |
| PB11-JIRA | Load Jira tasks twice on PR001 | 0 → "7 Jira tasks loaded." → 7. Second load: "No new Jira tasks found for Portal.", still 7. | PASS |
| PB11-EMP | E01 My projects | Sees PR001, PR004 and Café, Café's Staging link and own task CAFE-1. Sees own PR001 Jira tasks only. | PASS |
| PB11-INACTIVE | M01 marks E01 inactive on Café | Team shows Inactive. Café disappears from E01's list. | PASS |
| B09-UI | Empty project completed through Edit | Neutral text in all three sections. No add forms, Load Jira button or Edit link. Forced POST shows "Completed projects are read-only." Still 0 tasks. | PASS |
| E01-UI | E01 flow at the real date | 0.00, 0.50, 3.00, 3.00, 4.25. Refresh 4.25. | PASS |
| E01-DUP | Replay manual save and MT01 confirm | 302 and 302, total 4.25, one manual line | PASS |
| E01-LOGIN | Sign out and in | Week page sends you to sign-in, then shows 4.25 | PASS |
| E01-PEN | E01 forced write to pending TS01 | 403, stays 6.00 | PASS |
| E01-OTH | E02 against E01's draft | View 403, decision 403, manual 403. E01 still 4.25. | PASS |
| E01-MGR | M01 against E01's draft | Not on the dashboard, detail 403 | PASS |
| D01-UI | Admin as superuser | "View timesheet" page, no total input, no Save button. Add page 403. No delete action. Forced POST 403. TS01 6.00 = 6.00. Draft 4.25 = 0.00 + 3.00 + 1.25. All rows match. | PASS |
| WIDTH-375 | 9 manager and employee pages | No horizontal overflow | PASS |
| WIDTH-768 | Same pages | No horizontal overflow | PASS |
| WIDTH-1024 | Same pages | No horizontal overflow | PASS |
| WIDTH-1366 | Same pages | No horizontal overflow | PASS |

## 8. Before and after the corrections

| Audit check | Before (uncorrected code) | After |
| --- | --- | --- |
| I48 | 302, saved 5.00, next employee save blocked | 403, stays 4.50, next save works |
| I49 | 302, saved 7.00, manager saw 7.00 | 403, stays 6.00, manager sees 6.00 |
| I30 | 302, then **500**, one sheet | 302, 302, two sheets, first unchanged |
| I31 | Not reachable (500 first) | 200 with feedback, nothing saved, then a working retry |
| B10 | `Café` and `CAFÉ` both saved | Second name refused, one project |
| B09 | "No tasks yet. Add one or load tasks from Jira." | "No tasks were recorded for this project." |
| B07 | Warning at −384.8 px (1366) and −426.5 px (375), outside the screen | 136.8 px and 131 px, inside Team and fully visible |

## 9. Problems in my own checks, fixed during verification

- **Bad selectors in the first browser run.** Two checks were wrong, not the application:
  - A selector matched both the "Load Jira tasks" and "Add task" buttons.
  - The admin sidebar's "Add" links for other models were counted as Timesheet add links.

  The selectors were corrected and the whole run repeated on a new database: 20 of 20 passed.
- **N01 found in the screenshots.** The browser screenshots showed the Team table running the employee name and ID together. It was corrected (CSS) and the full browser run was repeated.
- **Unreliable exit codes in an early log.** One early command log recorded exit codes in a way that does not work in `cmd`. All commands were run again one at a time with the real exit codes captured. Section 3 shows those results.

## 10. Not covered

- **Real devices and other browsers.** No real phone or tablet, and no Firefox, Safari or Edge. Screen sizes were emulated in headless Chrome.
- **Assistive technology.** No screen reader or keyboard-only walkthrough. Warnings use `role="alert"`, but that was not heard in a screen reader.
- **People.** No human acceptance testing, and no independent QA retest. The [manual retest checklist](Manual-Retest-Checklist.xlsx) covers what a tester still needs to do.
- **Production.** No production-like environment: DEBUG is on and SQLite is used.
- **PB04, PB05 and PB12.** No scenario that depends on them was tested.

## Appendix · Screenshots after the corrections (Chrome 159, disposable database)

**D05 at 1366 × 850.** Straight after saving E02 on PR001, the Team section shows the success message and the overload warning, and the employee ID sits under each name.

![D05 at 1366 px](Evidence/d05-after-1366.png)

**D05 at 375 × 812.** The same after updating E02 to 9.00 h. Note N02: the "All active projects" value wraps on narrow cards.

![D05 at 375 px](Evidence/d05-after-375.png)

**D04.** An empty project completed through Edit shows neutral wording, no controls, and the refusal of a forced write.

![D04 completed project](Evidence/d04-after-1366.png)

**D01.** The admin view of E01's 4.25 draft: read-only fields, the breakdown and a Close button only.

![D01 admin view](Evidence/d01-admin-view-1366.png)
