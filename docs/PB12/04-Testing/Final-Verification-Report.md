# PB12 final verification report

Collect work activities and monitor project progress · Jira MPMT-57 · 19 December 2026

> **Update of 20 December 2026.** This report describes 19 December 2026. Since then PB12 was merged into `main` with pull request 10 (19 December, 22:40), M01 collected project PR002 twice in the real database (4 new records, then none), and R04, R05 and R10 were corrected in the Sprint 1 review. See the [Implementation notes](../03-Development/Implementation-Notes.md), section 10.

Version 2.6 · Developer verification of commit `4a88bdb` on `feature/pb12-activity-monitoring`. It contains the earlier reassessment of `1ed2a87` and the corrections after the review of `fcc0d4e`. Tests and trials used separate copies or Django’s test database. The only change to the real database is described in section 10. Historical B-numbers describe the earlier browser run.

**What VERIFIED PASS means here.** Automated or browser checks of the developer's side passed for the cases they contain, with sample data. It does not mean that every possible case was tried, that QA has accepted it, or that another person has checked it.

## 1. Conclusion

**Ready for manual QA on a clean test copy.** The three PB12 criteria passed for the sample workflow with the proposed project rule for AC03. BA decision D-12 remains open. A sustained database lock can still prevent a failure record, and no 15-minute operating-system schedule is registered. Merge and acceptance remain separate decisions.

The independent review of `afc5be8` found serious faults despite passing tests. The reassessment of `1ed2a87` therefore used direct database writes, the real portal in a browser, an older revision and a row-by-row migration comparison as well as the suite. The review of `fcc0d4e` found R01 to R13, see section 9. **It was made by the tool that wrote most of PB12, so it was not independent.**

| Area | Status | Basis |
| --- | --- | --- |
| Technical development | Ready for controlled QA | FR-16 and FR-17 retain operational limits. See section 7 |
| Automated testing | 476 passed in 160.443 s, zero failures | 346 unchanged earlier tests, 125 PB12, five PB11 isolation tests. Before: 462 on `1ed2a87`, 471 on `fcc0d4e` |
| Browser | Passed the exercised paths | Chrome for the project list, the project page and the progress page of this version: 39 of 39 checks at 320, 375, 390, 768, 1024 and 1366 px. The complete workflow in Chrome and the Edge checks are from `fcc0d4e`. See [browser log](Evidence/browser-checks.txt) and [corrections](Evidence/review-corrections.txt) |
| SQLite | Copy integrity and rollback passed | 0014 blocks `INSERT OR REPLACE` and the unusual values. 59 triggers total. Two other commands remain possible (R04, R05, section 7) |
| Real database | At 0014 with complete project IDs | Sample loader run on 19 December 2026 after a new backup. `check_records` found no differences. Nothing collected there yet. See section 10 |
| Documentation | Developer updates | Human review remains open. See [consistency report](Documentation-Consistency-Report.md) |
| Manual QA | PENDING HUMAN APPROVAL | 0 of 26 checks done |
| Independent review | Only for the first version, `afc5be8` | **Open for this version.** Everything in this report is developer evidence |
| GitHub delivery | Branch pushed on Sanjay's instruction | Pull request and merge PENDING HUMAN APPROVAL. Jira not changed |

**Backlog source.** The PB-12 row in *Product Backlog.xlsx*, sheet *Product backlog*, A8:F8, matches in both *Final correct documents for Sprint 1* and *Sprint 1 Documentation*. D8 explicitly requires “Delayed”. The earlier criteria used in the repository covered privacy but omitted this label. The workbook leaves the meaning of “items” open. [PB11](../../PB11/01-Requirements/Requirements.md) defines an optional project end date, the Completed status and tasks without due dates.

## 2. Backlog criteria

| ID | Expected | Implemented | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| AC01 | Pulls sample commits, tasks, meetings, and tests with no duplicates. | PB11 loads Jira tasks. PB12 links work and collects commits, meetings and test runs. | Seven tasks then zero new. A fresh demo saved 7 commits, 10 Jira activities, 6 meetings and 3 test runs. A scheduled repeat kept the same 26 IDs. | **PASS** | Sample inputs only. Collecting adds no tasks. Without tasks the progress page says this and links to Load Jira tasks (R08) |
| AC02 | Shows tasks by status, % done, and recent activity. | Read saved task statuses and show the latest ten activities. | Chrome showed To do, In progress and Done with 1 of 3 done (33.3%). PR001 showed ten rows. Tests check local newest-first order and empty projects. | **PASS** | Editing existing tasks is a separate decision (D-04) |
| AC03 | Flags overdue items as "Delayed"; draft timesheets stay private. | Show Delayed next to the project status in the project list, on the project page and on the progress page. The progress page reads no timesheet tables. | The tests failed before each change and passed after. Chrome and Edge checked overdue and Completed cases. The draft URL returned 403 to M01 and repeat collection preserved all timesheet rows. | **PASS** | AC03 says overdue "items". Only the whole project is flagged (R01). BA confirmation pending (D-12) |

**AC03 boundary.** The tests simulate the last second of 18 December and midnight on 19 December in Sri Lanka. Planned, Active and On hold display the warning only after the end date. Completed, blank dates, today and future dates do not. The flag leaves the saved status unchanged, including when all tasks are Done. Chrome also verified the project forms, first without tasks and then with the only task Done. Editing the date updated the warning on the next view. Marking the project Completed removed it. No individual deadline was added.

See the [automated results](Evidence/automated-tests.txt), [browser results](Evidence/browser-checks.txt) and [QA cases](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Test-Cases.xlsx). The three results describe developer verification. BA and independent QA acceptance remain open.

## 3. Requirements

| ID | Expected | Implemented in | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Read four kinds of activity | `activities.py`, `pb12_data.json` | TC-01, TC-29 | VERIFIED PASS | The new sample file needs a yes (D-01) |
| FR-02 | Correct project, never guessed | `file_activity`, `pb02_activity`, `same_project` | TC-02, TC-31 | VERIFIED PASS | Corrected after F01 to F03. Records without a project ID are unmatched (D-10) |
| FR-03 | Correct employee on the team | `Lookups.check_team` | TC-03 | VERIFIED PASS | Corrected after F04. The ID must match exactly |
| FR-04 | Each activity once | Unique rules, `write_lock` | TC-04, TC-05, TC-08, `overlapping-runs.txt` | VERIFIED PASS | None known |
| FR-05 | Left-out records counted with a reason | `save_new_activity` | TC-06, TC-26 | VERIFIED PASS | Corrected after F09 and R06. Reasons are printed by the command, not stored |
| FR-06 | Button collects. Viewing never does | `project_collect`, `check_manager` | TC-09, TC-19, B05, B09 | VERIFIED PASS | Corrected after F06 and R09. A page view can save the sign-in session (F05) |
| FR-07 | Project overview and Delayed | `progress.py`, `project_progress.html`, `Project.is_delayed`, `project_status.html` | TC-12, M02, Chrome and Edge | VERIFIED PASS | D-12 is provisional. M02 awaits QA. Delayed in the list and on the project page after R07 |
| FR-08 | Tasks by status and completion | `task_progress` | TC-13, B04 | VERIFIED PASS | Completion stays low in normal use until D-04 is decided |
| FR-09 | Activity totals | `progress.py` | TC-14 | VERIFIED PASS | None known |
| FR-10 | Test results and pass rate | `progress.py` | TC-15 | VERIFIED PASS | Corrected after F10. At most 1,000,000 passed and 1,000,000 failed tests in one run |
| FR-11 | Activity of each team member | `team_activity` | TC-16, B12 | VERIFIED PASS | None known |
| FR-12 | 10 most recent activities | `visible_activity` | TC-17, B13 | VERIFIED PASS | The number 10 is D-08. Corrected after F02 and F08 |
| FR-13 | Only the project's own manager | `managed_project`, `role_required` | TC-18, TC-19, B18 to B20 | VERIFIED PASS | None known |
| FR-14 | No timesheet information | No timesheet model is used | TC-20, TC-34, B25 | VERIFIED PASS | None known |
| FR-15 | Activity is kept after changes | Protected links, triggers | TC-10, TC-11, TC-31 | VERIFIED PASS in the portal | No "inactive since" date. R05 with direct SQL. See section 7 |
| FR-16 | Every 15 minutes, nobody signed in | `collect_project_activities --scheduled` | TC-32, clean clone run | **PARTIALLY IMPLEMENTED** | The command works. A run started by Windows or Linux is NOT VERIFIED, because no schedule is registered |
| FR-17 | Record collections | `CollectionRun`, `last_runs` | TC-07, TC-33 | Partial | Persistent write failure may leave only a log and immediate warning. Empty activity and run history are now distinct |
| NFR-01 | Safe requests | CSRF, POST, escaping | TC-19, TC-23 | VERIFIED PASS | None known |
| NFR-02 | Database protection | Constraints and 13 PB12 triggers | TC-07, TC-21, TC-22, TC-30 | Verified for tested writes | **R04 and R05 are not refused.** SQLite only. No retroactive data repair. Project code length in PB02 relies on Django validation. Two rules of 0014 have no test of their own (R10) |
| NFR-03 | Responsive layout and keyboard | `portal.css` | Browser checks | Verified for tested paths | Desktop emulation. Real phones, screen readers, Firefox and Safari untested |
| NFR-04 | Steady number of queries of the progress page | `progress.py` | TC-24 | VERIFIED PASS | The page only. A collection needs more queries when it saves more. Very large data is NOT VERIFIED |
| NFR-05 | Sri Lanka time | `activity_time.html` | TC-25 | VERIFIED PASS | None known |
| NFR-06 | Earlier stories still work | 346 earlier tests unchanged | TC-22, TC-28 | VERIFIED PASS | 346 tests pass. PB02 has one new column in two tables, and its sample loader fills it. Load Jira tasks of PB11 leaves out records of other projects. Manual regression M23 is open |

The manual command and the scheduled command completed on isolated copies. An empty `--project=` returned exit code 1. TC numbers are explained in the [test cases](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Test-Cases.xlsx), B numbers in the [browser results](Evidence/browser-checks.txt).

## 4. Business Workflow Consistency Verification

This section checks the result against the workflow approved at Checkpoint 01.

### 4.1 The 16 steps

| Step | Who | What | Story | Verified by | Status |
| ---: | --- | --- | --- | --- | --- |
| 1 | Manager | Signs in | PB01 | Existing tests, browser run | VERIFIED PASS |
| 2 | Manager | Creates a project | PB11 | `test_complete_scenario` | VERIFIED PASS |
| 3 | Manager | Connects work environments | PB11 | `test_complete_scenario` | VERIFIED PASS |
| 4 | Manager | Assigns employees | PB11 | `test_complete_scenario` | VERIFIED PASS |
| 5 | Employee | Signs in | PB01 | Existing tests, B21 | VERIFIED PASS |
| 6 | Employee | Sees assigned projects and tasks | PB11 | B21, B22 | VERIFIED PASS |
| 7 | Employee | Works in GitHub, Jira, calendar, test runner | Sample data | Simulated. No real tool is connected | VERIFIED PASS with sample data |
| 8 | Employee | The work leaves activity records | Sample data | 46 sample records | VERIFIED PASS with sample data |
| 9 | Schedule | Collects every 15 minutes | **PB12** | Command verified. Timed run not | **PARTIALLY IMPLEMENTED** |
| 10 | Portal | Checks, matches and stores activity | **PB12** | TC-01 to TC-08, separate calculation | VERIFIED PASS |
| 11 | Manager | Monitors progress | **PB12** | TC-12 to TC-17, B02 to B13 | VERIFIED PASS |
| 12 | Portal | Offers meetings and Jira work as suggestions | PB02 | `test_complete_scenario`, B23 | VERIFIED PASS |
| 13 | Employee | Confirms, edits or rejects | PB03 | `test_complete_scenario`, B24 | VERIFIED PASS |
| 14 | Employee | Adds missing work | PB03 | Existing tests | VERIFIED PASS |
| 15 | Employee | Submits the week | PB04 | `test_complete_scenario`, B28 | VERIFIED PASS |
| 16 | Manager | Reviews the submitted timesheet | PB05 | Opening it works. Approval is not built | Outside PB12 |

### 4.2 The rules of the workflow

| Rule from Checkpoint 01 | How it was checked | Result |
| --- | --- | --- |
| Viewing progress is never needed for a timesheet | `test_timesheet_never_waits_for_collection_or_the_manager` creates suggestions with no collection and no manager visit, then compares them after a collection | Identical. VERIFIED PASS |
| Viewing a page never changes business data | `test_viewing_never_changes_data`, B05 | VERIFIED PASS. The sign-in session can be saved (F05) |
| One source for each piece of data | Meetings and Jira work exist only in the PB02 tables. `test_activity_links_to_the_pb02_record_without_copying_it`, `test_sample_file_has_no_meetings_or_worklogs` | VERIFIED PASS |
| Both paths use the same records | `test_complete_scenario` compares the linked records with the suggestions | Same IDs. VERIFIED PASS. The shown hours can differ when a record is corrected after the employee confirmed it, because confirmed hours never change |
| A corrected PB02 record is correct on the page | `test_page_follows_corrections_in_the_pb02_record`, `test_meeting_moved_to_a_later_end_no_longer_counts`, `test_work_corrected_to_another_project_is_hidden` | VERIFIED PASS after F02 and F08 |
| One shared service for schedule, command and button | All three call `collect_activities` | VERIFIED PASS |
| PB12 does not bypass PB02 and PB03 | After collection the timesheet total is 0.00 h until the employee confirms | VERIFIED PASS |
| Activity is never changed into working hours | `test_commits_meetings_and_tests_never_add_hours`, B27 | VERIFIED PASS |
| A submitted week never changes | `test_complete_scenario` collects twice after submission and compares every field | VERIFIED PASS |
| History is kept, nothing new for inactive people (D-03) | `test_inactive_assignment`, `test_employee_who_moves_to_another_manager` | VERIFIED PASS |
| The employee's menu is unchanged | B22 | VERIFIED PASS |
| Approved hours, weekly chart, month filter and In review are left out (D-05) | Page and code | VERIFIED PASS |
| D-04 is not built before the BA confirms | No status control on the page | VERIFIED PASS |
| No schedule registered without permission | 0 tasks registered | VERIFIED PASS |

### 4.3 The documents

| Document | Describes the 16 steps or its part of them |
| --- | --- |
| Requirements, section 5 | All 16 steps |
| Activity diagram, sheet 1 | All 16 steps with two separate paths |
| Sequence diagram, sheet 3 | Schedule and timesheet as independent parts |
| Use case diagram | Schedule as its own actor. Viewing does not include collecting |
| Study guide, chapter 2 | All 16 steps |
| Test plan and test case TC-34 | The complete workflow |

The full comparison is in the [Documentation consistency report](Documentation-Consistency-Report.pdf).

## 5. The 46 sample records

| Collection | Read | New | Already collected | Invalid | Unmatched | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 46 | 26 | 2 | 4 | 9 | 5 |
| Second | 46 | 0 | 28 | 4 | 9 | 5 |

The demo read 23 file records and 23 PB02 records. The first import saved 10 file activities and 16 links. PR001 had 5 commits, 5 worklogs, 15.50 Jira hours, 5 meetings and 2 further Jira records without hours. PR003 passed 38 of 40 tests (95%). The fixture includes a future commit on 15 January 2030, so expectations are date dependent.

The copy of the existing database already assigned E02 to PR001. It gave 27 new, 2 duplicates, 4 invalid, 8 unmatched and 5 skipped. Both scheduled-command repeats and project-specific repeats added zero. The example project with one Done task out of three showed 33.3%. The project warning uses the end date independently of this percentage.

## 6. Decisions

| ID | Subject | Status |
| --- | --- | --- |
| D-01 | Data source. PB02 tables for meetings and Jira work, new file `pb12_data.json` for commits and test runs | Follows the Checkpoint 01 rule. **The new file needs a yes** |
| D-02 | Schedule, command and button | Approved 19 December 2026 |
| D-03 | Keep history, nothing new for inactive people | Approved 19 December 2026 |
| D-04 | Let managers change a task's status | **Waiting for the BA. Not built** |
| D-05 | Parts of the mockup that are left out | Approved 19 December 2026 |
| D-06 | Percentages with one decimal, half up | **Not confirmed.** Built as proposed |
| D-07 | The first version of a commit or test run is kept. PB02 records are shown live | **Not confirmed.** Built as proposed |
| D-08 | 10 recent activities | **Not confirmed.** Built as proposed |
| D-09 | The first connected board or calendar is recorded for PB02 records | **New, not confirmed.** Built as proposed |
| D-10 | PB02 records match by project ID, so renaming a project changes nothing. Without a certain ID they are unmatched | **Changed** after the review, on Sanjay's instruction. BA confirmation open |
| D-11 | Run history is not cleaned up | **New, not confirmed.** Built as proposed |
| D-12 | Use the project end date and saved status to identify overdue work. Include Planned and On hold. Ignore task completion percentage. | **BA confirmation pending.** Implemented and tested |

## 7. Known limitations

- The schedule is not registered, so nothing is collected automatically yet.
- The status of an existing task can only be changed in Django admin (D-04). Adding any task changes completion, because the total grows.
- There is no "inactive since" date. If a person is made active again, sample work from the gap can be collected.
- PB02 records name no board or calendar. The first connected one is recorded (D-09).
- PB02 records without a project ID are never matched. After `migrate`, `load_pb02_data` must run once to complete the sample records. It leaves unclear records empty.
- If a PB02 record is corrected to another project after collection, it is hidden and not moved to the other project.
- **F05.** If many messages are waiting, viewing a page can save the sign-in session. Business data does not change.
- **F07.** If the database stays locked during the whole run, the failed run is only in the log.
- **R04.** `UPDATE OR REPLACE`, typed directly into the database file, can give another meeting, Jira record or environment the ID of a linked one. The linked record is lost, and the saved activity shows the other one. Migration 0014 guards only `INSERT`.
- **R05.** `INSERT OR REPLACE` on a project, typed directly into the database file, can replace a completed project with an open one. Its activity can then be deleted. The PB11 guard does not run for a replacement.
- **R10.** Seven rules work, but no automated test fails if one of them is removed: the ownership check of the Collect address (the service refuses too), four rules of Load Jira tasks in PB11 for old records without a project ID, and two rules of migration 0014.
- No page, admin list or command of the portal can cause R04 or R05. They need write access to the database file.
- The limit of 1,000,000 tests for one run was chosen by the developer's side. The BA has not confirmed it.
- The value checks protect new writes. They do not inspect all historical data or defend against removal of the SQLite schema by a file administrator.
- All records are read on every run. This is fine for the sample and slow for hundreds of thousands.
- The `.drawio` files passed a structure check but were not opened in draw.io.
- A database that is still at 0011 must be migrated first. Otherwise pages that read meetings or Jira work stop with an error.
- No live integration, large-volume performance, Firefox, Safari, screen reader or real-device claim is made. The existing favicon request still returns 404.
- PB11 retains a limited fallback for legacy rows without IDs. Old custom names with no surviving ownership evidence are ambiguous. Confirm project IDs for non-demo records. See [Implementation notes](../03-Development/Implementation-Notes.md), section 8.

## 8. What must happen next

| Who | Action |
| --- | --- |
| Sanjay | Decide about the pull request, the merge, the first collection in the real database and the schedule |
| Warun | Decide D-04. Confirm D-01 and D-06 to D-12. For D-12 and R01: AC03 says overdue "items". Is it enough to flag the whole project? |
| Nusaiba | Do the 26 [manual checks](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Manual-Testing-Checklist.xlsx) and sign |
| Independent reviewer | Review this version with the [brief](Independent-Reassessment-Brief.md). The reviewer must not be the tool that wrote the code |
| Miyashi | Close the Definition of Done and update Jira |


## 9. Reassessment and corrections

The study guide includes code, manual checks and viva explanations. The detailed tests are in [Test-Cases.xlsx](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Test-Cases.xlsx). All checks below used copies.

| Finding | Result and evidence |
| --- | --- |
| F01 · Project identity | Verified. ID required by PB12. Reused names, moved staff and conflicting IDs are covered. The loader now checks all sample fields before tagging a legacy row. Editing JT03 left its code empty while 22 untouched records were completed. |
| F02 · Corrected sources | Verified. Changing the source project hides its data from the old dashboard. The link is retained and never silently moved. |
| F03 · Foreign links | Both model validation and a database write bypassing validation refused a foreign source. |
| F04 · Employee IDs | Exact comparison kept the spaced and unspaced IDs distinct. |
| F05 · Read-only pages | Business data preserved. With queued messages, the GET changed only `django_session` and read no timesheet table. Keep standard Django session behavior. |
| F06 · Authorization | Employees, inactive managers and other managers were refused. New check after the write lock also denied a manager deactivated while reading the sample. No activity or run was saved. |
| F07 · Failures | Ordinary errors roll back and record failure separately. A real second SQLite writer blocked both saves. The manager saw the busy warning and no history row was written. Scope and time are now logged. A simulated unexpected error produced a safe page. Persistent lock remains a limit. |
| F08 · Meeting end | Tested before, at and after the end time. A moved end hides an unfinished meeting from both suggestions and progress. |
| F09 · Bad data | Malformed structures fail the run. Individual invalid items are counted. A NUL summary previously passed. Now that row is rejected and its valid neighbor is saved. |
| F10 · Test counts | Counts up to 1,000,000 per passed or failed field work. Extreme counts are rejected and the dashboard remains readable. |
| F11 · Database values | Existing length and integer guards passed. Additional time and text checks are covered under N02. |
| F12 · History | Confirmed contradictory messages. A project created during file reading now sees the run. An empty or fully hidden list after success states that no activity currently matches. A first failure makes no claim about earlier figures. |
| F13 · Empty scope | Empty and whitespace-only `--project` arguments fail without collecting anything. |
| N01 · Replacement | Reproduced replacement of a saved activity, linked meeting, worklog and environment. 0014 refused all four and conflicts on the unique source key and run ID. This is true for `INSERT OR REPLACE` only, see R04. |
| N02 · Invalid SQL values | Reproduced NUL text, hour 24, year zero, a bare decimal point and a source name on file activity. 0014 refuses these and excessive fractional precision. Valid microseconds and the existing count boundaries pass. |
| N03 · Rename warning | The earlier four-test replay on `f42cf15` had three failures. Current tests pass. The message now considers only Jira work eligible for that project. |
| PB11 · Import | Before the loader, PR003 previously obtained seven Portal titles after a rename. It now gets zero, including after E01 moves. The ordinary Portal import creates seven tasks once. The repeat preserves manager edits. |

### Review of commit `fcc0d4e`

Made by Claude Code on 19 December 2026 at Sanjay's request. Not independent. Sanjay decided what to fix and what to document. The outputs are in [review-corrections.txt](Evidence/review-corrections.txt).

| Finding | Result and evidence |
| --- | --- |
| R01 · Meaning of "items" | **Open.** Only the whole project is flagged, because tasks have no due date. Warun decides (D-12). |
| R02 · Missing project IDs | Done. After a new backup the sample loader filled 23 project IDs in the real database. All other values are the same. |
| R03 · Database copy not ignored | Fixed in `3b59911`. `git check-ignore` now matches `db.sqlite3.backup-pb12`. The file was never committed. |
| R04 · `UPDATE OR REPLACE` | Known limitation. Reproduced on a copy for a linked meeting, Jira record and environment. |
| R05 · Reopened project | Known limitation. Reproduced on a copy with `INSERT OR REPLACE` on the project table. |
| R06 · Unusable project name | Fixed in `7475077`. A meeting or Jira record with an unreadable, too long or empty project name is counted as invalid, and the other records are saved. |
| R07 · Delayed only on one page | Fixed in `4a88bdb`. One rule and one template for the project list, the project page and the progress page. Employee pages are unchanged. |
| R08 · Source of tasks unclear | Fixed in `5b799db`. The page says that collecting adds no tasks and links to the task section. Manual check M09 now covers Load Jira tasks. |
| R09 · Wrong message | Fixed in `c9b659f`. The project's own manager reads that completed projects are read-only. Other managers and closed accounts still get Access denied. Nothing is saved in any case. |
| R10 · Rules without a test | Known limitation. 45 of 52 deliberate faults were noticed. In the review it was 36 of 44. The test for R09 closed one of the 8 gaps. |
| R11, R12 · Documents | Corrected. See the [consistency report](Documentation-Consistency-Report.md), section 6. |
| R13 · Branch for PB05 | Not changed. PB05 is outside this work. Its branch should contain PB12 before a migration is made there. |

Four of the five new tests failed on `fcc0d4e`. The fifth checks behaviour that was already correct.

## 10. Data preservation and migration readiness

### The real database on 19 December 2026

| Time | Step | Result |
| --- | --- | --- |
| 20:08 | Migrations 0012 to 0014 applied | Before the review of `fcc0d4e`. The state before is kept in `db.sqlite3.backup-pb12` |
| 22:03 | New backup | `backups/db-before-project-ids-20261219-220315.sqlite3`, the same SHA-256 as the database |
| 22:03 | `load_pb02_data` | 23 missing project IDs filled: 16 for PR001, 3 for PR002, 3 for PR003 and 1 for PR004. Nothing else created |
| 22:03 | `check_records` | 11 timesheets and 4 projects, no differences |
| 22:03 | Comparison with the backup | Every other value of 254 rows in 26 tables, the tables and all triggers are the same. Integrity and links are correct |

The steps were rehearsed on a copy first. No collection was run, so the database holds no activity yet. SHA-256 after the last step: `A755A5333C5BAB7EC14BDFB539F7EF383A7134AE49CE1A577A6B1E6382C53BC3`. It changes as soon as somebody uses the portal.

### The earlier rehearsal on copies

During the reassessment of `1ed2a87` the real database stayed at 0011. Its SHA-256 before and after was `3FF435B7CE8FA601FABEBEA9ECA82AD19F00875E5CC85D0CD1EF926EE39E0D5C`.

- The starting copy contained 26 application and Django tables and 251 rows, including 11 timesheets, 14 suggestions, three manual entries and three legacy pending markers. It contained no PB04 submission event. The separate Chrome workflow created and locked a new submission.
- The upgrade left every original business value intact. Trigger counts progressed from 52 to 53, 56 and 59. All 52 starting definitions survived. The sample loader changed only 23 empty codes. The second load changed nothing.
- Only the activity and collection tables changed during collection. `check_records`, SQLite integrity and foreign key checks passed. Reverse 0014 restored the 56 prior definitions without losing rows. Reapplying and rolling back to 0011 on the test copy preserved the starting records. Rolling back 0012 drops the new source fields. Keep a verified backup.
- **Migration readiness is conditional.** Stop writers, take a new recoverable backup, review the 0014 SQL and obtain authorization. Follow the [upgrade instructions](../README.md) on the approved target only. No real upgrade was performed during that reassessment.

## 11. Simplicity and maintainability

| Decision | Reason |
| --- | --- |
| KEEP | One collector, existing PB02 links, permissions, unique keys, SQLite write lock, separate failure transaction, window query for latest activity and submission protection. Tests cover distinct failure and access paths. |
| SIMPLIFY | One Jira selector for import and warning. One loader helper compares all fixture fields. Parse the sample time once. Use one conditional empty state. Reuse the existing SQL value guards. |
| KEEP with a trade-off | 0014 adds one insert guard per linked table. Model validation and ordinary foreign keys cannot detect replacing an existing row with a different row using the same ID. No new framework, table or background job. |
| REMOVE CANDIDATE | Repeated history, long numbered code samples and duplicate status summaries in Markdown and PDF add maintenance work. Consolidate only with approval. Keep the existing tests and protections. |

The Django structure and sample scope fit a second-year MVP. The most advanced parts are the SQLite rules and latest-activity query. They serve concrete integrity and query-count requirements. Showing team progress without turning activity counts into hours matches the business problem.

## 12. Manual verification on a test copy

1. Follow [QA setup](QA-Handover.md). Begin with M03 and M25. Sign in as M01 and reload PR001 progress. Before any collection, load 7 December 2026 as E01 and check the suggestions.
2. Run `python manage.py collect_project_activities`, then repeat with `--scheduled` and `--project PR001`. Compare section 5. Load Jira tasks twice. Expect seven and then zero new tasks. Before that, the progress page links to the tasks (M09).
3. As E01, confirm one suggestion, edit another, reject the rest and add manual time. Only confirmed and manual amounts count. M01 cannot open the draft. Submit it and compare the saved total after another collection. M02 cannot open it.
4. Try the manager’s button, a missing sample file on the copy, a repeat after restoring it, a completed project and an empty project. Check the messages in section 9. Check widths from 320 to 1366 px and use the keyboard.
5. On a separate test project, compare yesterday, today, tomorrow and no end date. Check delayed states before marking the overdue project Completed. Check the saved status after each view, and compare the project list and the project page (M02).
6. Run the 26 manual checks separately. Preserve their execution status until QA records actual results.

## 13. Git and delivery

All changes are committed on `feature/pb12-activity-monitoring`. The [Git version history](../03-Development/Git-Version-History.md) lists 20 commits. The branch was pushed on Sanjay's instruction. There is no pull request, nothing is merged into `main`, Jira was not changed and no schedule is registered.

```powershell
git log --oneline 2ea1c87..feature/pb12-activity-monitoring       # all commits
git diff --stat 2ea1c87...feature/pb12-activity-monitoring        # everything PB12 changed
git diff fcc0d4e 4a88bdb -- portal .gitignore                     # the last corrections
```

The merge should wait for the team’s acceptance. PB05 and Sprint 2 development remain outside this work.

### Documents changed in commit 14, `fcc0d4e`

All entries below are existing files under `docs/`. Files with a shared name are grouped by extension. For the documents of the last version, use `git show --stat` with the newest commit.

| Folder | Files |
| --- | --- |
| `PB11` | Requirements (.md) |
| `PB11/Developer-Documents` | Implementation-Notes (.md) |
| `PB12` | Development-Progress, Final-Verification-Report, README (.md) |
| `PB12` | Documentation-Consistency-Report (.md and .pdf) |
| `PB12/01-Business-Analyst` | Activity-Diagram, Sequence-Diagram, UI-Wireframes, Use-Case (.drawio and .pdf) |
| `PB12/01-Business-Analyst` | Business-Rules, Requirements, User-Stories-and-Acceptance-Criteria (.md and .pdf) |
| `PB12/01-Business-Analyst` | Sample-Data (.xlsx) |
| `PB12/02-Developer` | AI-Use-Log, Activity-Collection-Logic, Architecture-and-Technology, Data-Dictionary, Database-Design, Demo-and-Viva-Guide, Developer-Test-Report, Git-Version-History, Implementation-Notes, Progress-Calculation-Logic, QA-Handover, Technical-Design, Technical-Study-Guide, Validation-and-Access-Rules (.md and .pdf) |
| `PB12/03-QA` | Defect-Register, Manual-Testing-Checklist, Requirements-Traceability-Matrix, Test-Cases, Test-Execution-Report (.xlsx) |
| `PB12/03-QA` | QA-Sign-Off-Template, Regression-Test-Report, Test-Evidence, Test-Plan (.md and .pdf) |
| `PB12/04-Scrum-Master` | Definition-of-Done, Definition-of-Ready, Sprint-Review-Contribution (.md and .pdf) |
| `PB12/04-Scrum-Master` | Risk-and-Impediment-Register, Sprint-Backlog-Extract, Task-Breakdown (.xlsx) |
| `PB12/Evidence` | automated-tests, browser-checks, database-copy-check (.txt) |
