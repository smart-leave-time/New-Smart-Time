# Automated tests and independent verification

**Smart Time and Leave Assistance** · Independent audit · 17 December 2026 · `main` at `1fe2e22`

[Master report](Master-Audit-Report.md) · [Evidence workbook](Requirements-Traceability-Matrix.xlsx) · [Defects and decisions](Defect-Register.xlsx) · [Manual checks](Manual-Testing-Checklist.xlsx)

## Result

All **229** repository tests passed. There were **0 failures, 0 errors and 0 skips**. The ordinary check and suite reported no warnings. A separate deployment check reported seven. No failing application result was removed from the independent evidence.

| Evidence set | Executed | Pass | Failure | Other |
| --- | ---: | ---: | ---: | --- |
| Django suite, T001–T229 | 229 | 229 | 0 | No skips or expected failures |
| Additional isolated client and data checks, I01–I52 | 52 | 45 | 1 | Six exploratory observations |
| Scripted Chrome checks, B01–B32 | 32 | 29 | 3 | One complete rerun |
| Human checklist, M01–M28 | 0 | — | — | All 28 pending |

These groups have different units. A single check can compare many rows. A separate confirmation of D01 using two staff permission settings is recorded below, outside these counts. I48 and I49 are measurements that exposed the high priority defect D01. They were exploratory and remain labelled OBSERVED. I30 exposed D02. B10, B09 and B07 exposed D03, D04 and D05 respectively. A requirement can have multiple observations, and one finding can affect multiple requirements.

## Execution record

The repository interpreter was `.venv\Scripts\python.exe` on Windows 11 build 26300. Python 3.14.6, Django 6.0.11 and SQLite 3.50.4 ran on 17 December. Times are local to Colombo, UTC+05:30. `python -m pip check` reported no broken requirements. The environment contained Django, asgiref 3.13.0, sqlparse 0.6.1 and tzdata 2026.6. Audit libraries were external to the application environment.

| Executed command | Start | Exit | Result |
| --- | --- | --- | --- |
| `python manage.py check` | 15:36:20 | 0 | No issues, zero silenced |
| `python manage.py makemigrations --check --dry-run` | 15:36:21 | 0 | No changes detected |
| `python manage.py migrate --check` | 15:36:22 | 0 | No unapplied migrations reported. No console output. |
| `python manage.py showmigrations` | 15:36:23 | 0 | 24 applied, including all six portal migrations |
| `python manage.py test --verbosity 2` | 15:36:25 | 0 | 229 found, 229 passed in 24.947 s |
| `python manage.py check --deploy` | 15:36:52 | 0 | 7 development settings warnings, detailed below |

Django announced the creation and destruction of `file:memorydb_default?mode=memory&cache=shared`. The suite's result is measured runtime, excluding the command's environment setup. The migration checks read the configured history. The audit never migrated the shared file.

~~~text
admin
 [X] 0001_initial
 [X] 0002_logentry_remove_auto_add
 [X] 0003_logentry_add_action_flag_choices
auth
 [X] 0001_initial
 [X] 0002_alter_permission_name_max_length
 [X] 0003_alter_user_email_max_length
 [X] 0004_alter_user_username_opts
 [X] 0005_alter_user_last_login_null
 [X] 0006_require_contenttypes_0002
 [X] 0007_alter_validators_add_error_messages
 [X] 0008_alter_user_username_max_length
 [X] 0009_alter_user_last_name_max_length
 [X] 0010_alter_group_name_max_length
 [X] 0011_update_proxy_permissions
 [X] 0012_alter_user_first_name_max_length
contenttypes
 [X] 0001_initial
 [X] 0002_remove_content_type_name
portal
 [X] 0001_initial
 [X] 0002_sqlite_integrity
 [X] 0003_pb02_data
 [X] 0004_pb02_integrity
 [X] 0005_pb03_storage
 [X] 0006_pb11_projects
sessions
 [X] 0001_initial
~~~

### Deployment check

The supplementary `check --deploy` exited 0 but reported W004 (HSTS), W008 (HTTPS redirection), W009 (development secret), W012 (session cookie), W016 (CSRF cookie), W018 (debug) and W020 (hosts). See `config/settings.py` and the [Django 6.0 deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/). Keep this configuration local. Before public use, supply a private replacement secret, configure hosts and HTTPS with appropriate cookies and transport policy, disable debug and check the actual deployment. Passwords and secrets are omitted. This review gives no production security certification.

## Repository regression results

PB01 accounts for 57 tests, PB02 for 67, PB03 for 54 and PB011 for 51. Classification uses the module under test, with the five original general modules assigned to PB01. Concurrency tests run later in the same suite. The workbook’s Django tests tab gives each fully qualified method in execution order.

| Backlog | Module | Passed / run | Method IDs |
| --- | --- | --- | --- |
| PB01 | `portal.test_acceptance` | 4 / 4 | T001–T004 |
| PB01 | `portal.test_access` | 15 / 15 | T005–T019 |
| PB01 | `portal.test_auth` | 11 / 11 | T020–T030 |
| PB01 | `portal.test_dashboard` | 9 / 9 | T031–T039 |
| PB02 | `portal.test_pb02_data` | 19 / 19 | T040–T058 |
| PB02 | `portal.test_pb02_regression` | 8 / 8 | T059–T066 |
| PB02 | `portal.test_pb02_suggestions` | 16 / 16 | T067–T081, T225 |
| PB02 | `portal.test_pb02_ui` | 10 / 10 | T082–T091 |
| PB02 | `portal.test_pb02_week` | 14 / 14 | T092–T104, T226 |
| PB03 | `portal.test_pb03_data` | 17 / 17 | T105–T120, T227 |
| PB03 | `portal.test_pb03_decisions` | 12 / 12 | T121–T132 |
| PB03 | `portal.test_pb03_manual` | 11 / 11 | T133–T143 |
| PB03 | `portal.test_pb03_ui` | 8 / 8 | T144–T151 |
| PB03 | `portal.test_pb03_workflow` | 6 / 6 | T152–T155, T228–T229 |
| PB011 | `portal.test_pb11_access` | 11 / 11 | T156–T166 |
| PB011 | `portal.test_pb11_models` | 16 / 16 | T167–T182 |
| PB011 | `portal.test_pb11_views` | 24 / 24 | T183–T206 |
| PB01 | `portal.tests` | 18 / 18 | T207–T224 |

The suite exercises invalid login and access, database constraints and bulk operations, sample loading, fixed dates, overlapping meetings, repeated and concurrent writes, stale suggestions, rollback, capacity and completed projects. T122 deliberately starts from inconsistent amounts and checks refusal. It does not verify that an authorised administrator cannot create that inconsistency. T226 tests concurrent creation of the **same** employee-week. I30 tests a generated reference collision across **different** weeks. T176 and B10 distinguish ordinary name duplicates from accented case pairs.

### Independent method and reproducible inputs

1. Bootstrap Django with the default database redirected to a fresh SQLite `:memory:` before any connection. Apply all migrations there. Load `load_demo_data` and `load_pb02_data`. Generate private test passwords. Use separate Django clients for two managers, multiple employees and anonymous sessions. Use strict CSRF clients for I16 and a test-only superuser in a rolled-back transaction for I48–I49. Model rejection checks use isolated transactions.
2. For I08–I29, use the PB02 sample clock of 12 December 2026 at noon in Colombo for suggestion generation. Select 7–13 December. Read the Expected worksheet separately and compare date, source, reference, title, project, hours, label, warning and status for each employee. Check daily values by hand independently of the application calculation. A one-hour warning is expected on E01 Wednesday and E02 Friday. Exclude MT05, MT06, MT07, MT08, JT05 and JT10 at that clock.
3. Follow the exact E01 steps in the master report. I19 checks the original repeated intent, the already reviewed decision and a new session. I22 uses 6 and 14 December, blank date, −1, zero, 1.001, blank hours, outsider project Analytics, empty project, malformed save ID and changed hours under a used ID. All eleven were refused, leaving one manual entry. I23–I24 start TS04 at 2.00, try 166.01, then 166.00 on Sunday and retry. I25 is a later, separate change after the required 4.25 checkpoint.
4. For I27–I29 place the 4.50 draft in each existing non-draft state temporarily and roll back between states. Read as M01, try both employee writes and attempt protected child changes. No submission or manager decision was executed. For I30, force `portal.views.uuid4` to return a single fixed candidate for 4 and 11 January 2027 with the client's exception propagation disabled. First 302, second 500 with ValidationError and one saved row. Restore the generator and retry, obtaining two rows. The comparison expected successful loads. A controlled recoverable response would also be reasonable.
5. Exercise M01 on PR001 with E02's existing 24 h on PR002. Check 0, 4, 8 and 168 h, as well as missing schedules, invalid numbers and E03. Test conflicting keys and import after a manual JT01. Compare inactive visibility with assignment eligibility. Complete an open project and repeat all five manager writes. In separate fixtures use a feedless employee and the privileged adjustment sequence. I52 checks relational integrity after the trials. A clean relational check does not detect a wrong derived amount.
6. For D01, post the existing admin change form with the same employee, Monday and state, changing only the total. Save 5.00 on E01’s 4.50 draft, then submit an otherwise valid manual entry. Independently save 7.00 on TS01 with opening 6.00 and inspect the manager detail. Both admin POSTs redirected successfully. Re-read stored values and compare against the underlying work. All writes used disposable databases.

### D01 follow-up with limited staff permissions

A second, freshly migrated in-memory database isolated the permission boundary. A staff account without timesheet permissions received 403 on both the change page and the attempted update. TS01 stayed at 6.00 with zero admin log entries. With only `portal.change_timesheet` granted to a non-superuser staff account, the form returned 200 and the same POST returned 302. The saved total was 7.00 while opening work remained 6.00. One admin change log entry was created. Both cases used Django’s normal CSRF checks and were rolled back. The final total returned to 6.00. This confirms a data validation issue for an authorised editor. The normal staff permission check worked.

### Client and storage evidence

Arrays preserve observation order. For access checks the values are HTTP response codes. 302 indicates a redirect and 200 can be a form with errors. Saved state or message checks distinguish them. Hours may be decimal strings or numeric readings. I08 and I22 use the tuple of suggestion count, stored total and manual count. I34 records plan, combined load, overload and project member count. Boolean checks record whether the described condition was present. OBSERVED has no preset equality assertion.

| ID | Action | Expected or basis | Observed | Outcome |
| --- | --- | --- | --- | --- |
| I01 | Rerun seed commands | `["PB-01 profiles and timesheets created: 0.", "PB-11 projects, assignments and environments created: 0.", "Created 0 meetings, 0 Jira activities, 0 schedules."]` | `["PB-01 profiles and timesheets created: 0.", "PB-11 projects, assignments and environments created: 0.", "Created 0 meetings, 0 Jira activities, 0 schedules."]` | PASS |
| I02 | Role-specific sheet sets | `[["TS01", "TS04"], ["TS01", "TS02"], ["TS03"]]` | `[["TS01", "TS04"], ["TS01", "TS02"], ["TS03"]]` | PASS |
| I03 | Other employee, draft manager, other team and anonymous detail | `[403, 403, 403, 302]` | `[403, 403, 403, 302]` | PASS |
| I04 | Wrong password, blanks, inactive all generic | `[[true, false], [true, false], [true, false]]` | `[[true, false], [true, false], [true, false]]` | PASS |
| I05 | Session and private cache controls | `[405, true, 302, 302]` | `[405, true, 302, 302]` | PASS |
| I06 | Employee signs in again | `302` | `302` | PASS |
| I07 | Preview, invalid dates and manager role | `[200, 200, 200, 403, 4]` | `[200, 200, 200, 403, 4]` | PASS |
| I08 | One Monday sheet reused from Sunday and Wednesday | `[true, [9, "0.00", 0], "draft"]` | `[true, [9, "0.00", 0], "draft"]` | PASS |
| I09 | E01 workbook comparison, all nine display fields | `[9, true]` | `[9, true]` | PASS |
| I10 | E02 workbook comparison, all nine display fields | `[3, true]` | `[3, true]` | PASS |
| I11 | E03 workbook comparison, all nine display fields | `[3, true]` | `[3, true]` | PASS |
| I12 | Independent daily arithmetic | `[[3.5, 2, 9, 0, 1.5, 0, 0], 3, 16, [0, 0, 1, 0, 0, 0, 0]]` | `[[3.5, 2.0, 9.0, 0.0, 1.5, 0.0, 0.0], 3, 16.0, [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0]]` | PASS |
| I13 | Employee-specific Friday schedule and adjacent E03 meetings | `[1, [1, 1]]` | `[1.0, ["1.00", "1.00"]]` | PASS |
| I14 | Inactive and unfinished sources | `[]` | `[]` | PASS |
| I15 | Reject invalid date range at model save | `true` | `true` | PASS |
| I16 | CSRF on sign-in, sign-out, load, manual, decision, project add | `[403, 403, 403, 403, 403, 403]` | `[403, 403, 403, 403, 403, 403]` | PASS |
| I17 | Other employee, wrong sheet, manager and anonymous writes | `[403, 403, 403, 403, 302, [9, "0.00", 0]]` | `[403, 403, 403, 403, 302, [9, "0.00", 0]]` | PASS |
| I18 | Blank cannot be confirmed directly | `["unconfirmed", 0]` | `["unconfirmed", "0.00"]` | PASS |
| I19 | E01 start, MT01, JT01 edit, JT02 reject, manual, replay, new session | `[[0, 0.5, 3, 3, 4.25, 4.25, 4.25], 1]` | `[[0.0, 0.5, 3.0, 3.0, 4.25, 4.25, 4.25], 1]` | PASS |
| I20 | Original values, Friday and excluded decisions | `[3, "2.50", "JT01", "Portal", "rejected", "1.50", "unconfirmed", null]` | `["3.00", "2.50", "JT01", "Portal", "rejected", "1.50", "unconfirmed", null]` | PASS |
| I21 | Daily and remaining known amounts | `[[3, 1.25, 0, 0, 0, 0, 0], 12.5]` | `[[3.0, 1.25, 0.0, 0.0, 0.0, 0.0, 0.0], 12.5]` | PASS |
| I22 | 11 manual input and replay rejections | `[11, [9, "4.25", 1]]` | `[11, [9, "4.25", 1]]` | PASS |
| I23 | Deny 168.01, allow exact 168 and replay in separate week | `[200, 2]` | `[200, "2.00"]` | PASS |
| I24 | Exact total, undated opening, retry and Sunday boundary | `[168, 2, 1]` | `["168.00", "2.00", 1]` | PASS |
| I25 | Explicitly change project and supply missing hours | `["Internal", "Portal", "0.25", null, "4.50"]` | `["Internal", "Portal", "0.25", null, "4.50"]` | PASS |
| I26 | Seed task source and duplicate constraints | `[true, true, true, true]` | `[true, true, true, true]` | PASS |
| I27 | pending_review fixture, manager view, employee POST, model and bulk changes | `[200, true, 403, 403, true, true, "4.50"]` | `[200, true, 403, 403, true, true, "4.50"]` | PASS |
| I28 | approved fixture, manager view, employee POST, model and bulk changes | `[403, true, 403, 403, true, true, "4.50"]` | `[403, true, 403, 403, true, true, "4.50"]` | PASS |
| I29 | rejected fixture, manager view, employee POST, model and bulk changes | `[403, true, 403, 403, true, true, "4.50"]` | `[403, true, 403, 403, true, true, "4.50"]` | PASS |
| I30 | Two distinct weeks forced to share generated reference | `[302, 302, 2]` | `[302, 500, 1]` | FAIL |
| I31 | Normal retry after collision | `[302, 2]` | `[302, 2]` | PASS |
| I32 | Manager project restrictions and methods | `[403, 403, 403, 403, 405, 302, 403]` | `[403, 403, 403, 403, 405, 302, 403]` | PASS |
| I33 | Direct-report list and hours limits | `[true, 1]` | `[true, 1]` | PASS |
| I34 | Zero, equality, excess and maximum, one updated row | `[[0, 24, false, 2], [4, 28, false, 2], [8, 32, true, 2], [168, 192, true, 2]]` | `[[0.0, 24.0, false, 2], [4.0, 28.0, false, 2], [8.0, 32.0, true, 2], [168.0, 192.0, true, 2]]` | PASS |
| I35 | Inactive disappears from load and employee cards | `[false, 24]` | `[false, "24"]` | PASS |
| I36 | Missing schedule save and warning | `[true, true]` | `[true, true]` | PASS |
| I37 | Inactive assignee accepted and task visible to them | `Policy or design review` | `[true, false]` | OBSERVED |
| I38 | Valid optional assignee, duplicate key and outsider | `[302, 200, 200, 1]` | `[302, 200, 200, 1]` | PASS |
| I39 | Import preserves manual entry and deduplicates | `["Manual title", 6, "to_do"]` | `["Manual title", 6, "to_do"]` | PASS |
| I40 | Environment domain, duplicate and escaped label | `[200, 200, 302, true, 4]` | `[200, 200, 302, true, 4]` | PASS |
| I41 | Project constraints and same-day start/end | `[200, 200, 302, "PR005"]` | `[200, 200, 302, "PR005"]` | PASS |
| I42 | Duplicate project code and invalid status | `[true, true]` | `[true, true]` | PASS |
| I43 | Cannot replace project manager or code | `[true, true]` | `[true, true]` | PASS |
| I44 | Completed UI, five POST routes and DB guards | `[false, 5, true, true, true, true, true]` | `[false, 5, true, true, true, true, true]` | PASS |
| I45 | Completed project remains on active employee card and ordinary child deletion allowed | `Policy or design review` | `[true, true]` | OBSERVED |
| I46 | Existing draft unchanged by project activity | `["4.50", 9, 1]` | `["4.50", 9, 1]` | PASS |
| I47 | Assigned employee without Calendar or Jira names, active card / selectable choices / manual POST / saved | `Policy or design review` | `[true, 0, 200, 0]` | OBSERVED |
| I48 | Privileged draft adjustment, next employee save blocked with mismatch, count | `Policy or design review` | `[[302, 5.0], true, 1]` | OBSERVED |
| I49 | Privileged pending adjustment, opening and manager displays 7.00 | `Policy or design review` | `[[302, 7.0], 6.0, true]` | OBSERVED |
| I50 | 100/101 character and blank-name create validation | `[200, 200, 302]` | `[200, 200, 302]` | PASS |
| I51 | Model validation permits zero storage on draft | `Policy or design review` | `true` | OBSERVED |
| I52 | Foreign keys and integrity after fixtures | `[[], "ok"]` | `[[], "ok"]` | PASS |

## Local browser run

Playwright drove Chrome 159.0.8154.59 against a loopback Django WSGI server and a fresh, migrated temporary SQLite file. The first instrumentation pass stopped on a logout selector. The selector was corrected in the external harness and the workflow was repeated from fresh data. Only the complete run is tabulated. It started at approximately 15:38 Colombo time. No application selector, template or JavaScript was changed.

The real test date of 17 December includes later activity. Expect 11 suggestions, 17 known hours and four blanks on the untouched week. The user actions then give 0.00, 0.50, 3.00, 3.00, 4.25 and 4.25 after a new login. For B15–B21 and B25 compare persisted values with the screen. The project cards should respect ownership, imports should be repeatable, errors should preserve saved work, empty or read-only states should show usable instructions, and the manager list should exclude E01’s draft.

For B03, B08, B14 and B27, each width maps to horizontal document overflow in CSS pixels. Expected zero. For B07, a negative y locates the warning above the viewport after navigation. B09 pairs the instructions with the number of write buttons. B10 expects a single project for the two spellings. B11, B23 and B31 report final path, login field and private page indicators. B24 and B32 are dashboard readings across sheets. UI observations were evaluated against these expectations independently of Django's assertions.

| ID | Action | Observed | Assessment |
| --- | --- | --- | --- |
| B01 | Toggle and blank login | `["text", "password", "Invalid user ID or password."]` | PASS |
| B02 | Manager dashboard | `["TS01", "TS02"]` | PASS |
| B03 | Owned cards at four widths | `[["PR001", "PR002", "PR004"], {"375": 0, "768": 0, "1024": 0, "1366": 0}]` | PASS |
| B04 | Generated project | `/manager/projects/PR005/` | PASS |
| B05 | Manager setup, link, assignment, named task | `["Active", "Training project", "Handbook", "Review notes", "AU1", "E01"]` | PASS |
| B06 | Import twice | `[[["JT01", "in_progress"], ["JT02", "in_progress"], ["JT03", "in_progress"], ["JT04", "in_progress"], ["JT05", "to_do"], ["JT08", "in_progress"], ["JT10", "in_progress"]], true]` | PASS |
| B07 | Capacity save and landing position | `["E02 is now planned for 32.00 h per week across active projects, above the weekly capacity of 28.00 h.", {"x": 93, "y": -384.8125, "width": 1180, "height": 48}, true]` | FAIL |
| B08 | Team detail overflow | `{"375": 0, "768": 0, "1024": 0, "1366": 0}` | PASS |
| B09 | Completed empty tasks | `["Tasks\nTo do\n0\nIn progress\n0\nDone\n0\n\nNo tasks yet. Add one or load tasks from Jira.", 0]` | FAIL |
| B10 | Accented name reuse | `[["PR006", "Café"], ["PR007", "CAFÉ"]]` | FAIL |
| B11 | Back after logout, settled page | `["/", 1, 0]` | PASS |
| B12 | Employee task and project visibility | `["PR001", "PR004", "PR005", "AU1", "Handbook", "JT01"]` | PASS |
| B13 | Week preview | `["2026-12-17", 4]` | PASS |
| B14 | Live week after all events | `[["11", "17.00 hours", "4 entries", "0.00 hours"], {"375": 0, "768": 0, "1024": 0, "1366": 0}]` | PASS |
| B15 | Initial | `[0, "0.00 hours"]` | PASS |
| B16 | Confirm MT01 | `[0.5, "0.50 hours"]` | PASS |
| B17 | Cancel and permitted projects | `[0.5, ["Choose a project", "Internal", "Portal"]]` | PASS |
| B18 | Change Monday JT01 | `[3, "3.00 hours"]` | PASS |
| B19 | Reject JT02 | `[3, "3.00 hours"]` | PASS |
| B20 | Invalid manual entry | `[" save adds a separate entry.\n\nCheck this entry before saving.\nWork date:\nProject:\nChoose a project\nInternal\nPortal\nHours:\nEnter hours greater than zero.\nSave entry\nCancel", 3]` | PASS |
| B21 | Save manual work | `[4.25, "4.25 hours"]` | PASS |
| B22 | Saved detail total | `true` | PASS |
| B23 | Back after logout, settled page | `["/", 1, 0]` | PASS |
| B24 | Dashboard after return | `["12.25 hours", "3", "1", "2"]` | PASS |
| B25 | Relogin and load twice | `[4.25, "4.25 hours"]` | PASS |
| B26 | Saved decisions and Friday | `[["2026-12-07", "JT01", 3, "confirmed", 2.5], ["2026-12-07", "JT02", null, "rejected", null], ["2026-12-07", "MT01", 0.5, "confirmed", 0.5], ["2026-12-11", "JT01", 1.5, "unconfirmed", null]]` | PASS |
| B27 | Keyboard cancel and responsive saved week | `[0, {"375": 0, "768": 0, "1024": 0, "1366": 0}]` | PASS |
| B28 | Pending sample read-only | `[true, 0]` | PASS |
| B29 | Empty draft | `[true, 1]` | PASS |
| B30 | No JavaScript Load Week | `[4.25, "4.25 hours"]` | PASS |
| B31 | Back after logout, settled page | `["/", 1, 0]` | PASS |
| B32 | Manager after decision saves | `[2, ["2", "10.00 hours", "2"]]` | PASS |

### Additional navigation check on fresh data

A separate, focused Chrome run at 15:52 Colombo time used new temporary sample data and is outside the 32 primary readings. It also recorded zero uncaught page errors.

| Check | Saved state and resulting interface |
| --- | --- |
| Dashboard links and breakpoints | M01 and E01 each opened TS01 and returned to /manager/ and /employee/ respectively. Both dashboards had zero horizontal document overflow at the four measured widths. |
| Project creation and edit | New project Cancel returned to the list. Attempting to rename Portal to Mobile showed a duplicate-name error and preserved Mobile in the input. The database retained Portal. Cancel returned to PR001 and All projects returned to the list. Three external links had noopener and noreferrer. No external service was contacted to validate their destinations. |
| Previous and next | The current date field started at 17 December. Previous Week selected Monday 7 December and Next Week selected Monday 14 December. The database still contained four seed sheets after the previews. |
| Narrow viewport | At 375 × 812 the employee loaded the fresh week, entered 1.25 Portal hours on 8 December and saw “Manual entry saved.” The stored total changed from zero to 1.25. This separate navigation trial started with no confirmed work. |

## Evidence limits and missing regression tests

- **First priority** — Add an admin POST regression covering both sheets in I48–I49. Reconcile component totals before and after the attempt, then verify an ordinary employee save and a manager read. Add a deterministic two-week identifier test and a bounded failure case for I30.
- **Project setup** — Include Unicode duplicate and import behaviour, visibility of overload feedback after redirect, completed empty instructions, active membership decisions, retention and two simultaneous project allocations. The last scenario was not stress tested here.
- **Business rules** — Obtain leave scope and samples, an agreed manual fallback for employees without feeds, and agreed overlap and warning semantics before writing release acceptance assertions. Remaining Jira estimates had no example or field to exercise. The repository has no executable proof of PB04 or PB05 transitions, which are future work.
- **Browser and manual QA** — Automated navigation covered key controls, signed-out Back at rest, selected widths, keyboard cancel and a JavaScript-disabled path. Transient private frames, second browser engines, hardware phones, screen readers, all keyboard paths, every link at every width and sustained production load were not verified. Existing screenshots and historical reports were context only. No human execution or team acceptance is claimed.

See the [readiness assessment](PB04-Readiness-Report.md) for separation of corrections from new work.
