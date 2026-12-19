# PB12 final verification report

Collect work activities and monitor project progress · Jira MPMT-57 · 19 December 2026

Version 2.3, after Sanjay's decisions about N01 to N03 and PB11. The complete test suite was run on the code of commit `e8600c9` on `feature/pb12-activity-monitoring`. The browser checks, the fault check and the checks of the sample data and of overlapping runs were done on `dafd63c`. They were not repeated, because only one message and one filter in PB11 changed since then.

**What VERIFIED PASS means here.** Automated or browser checks of the developer's side passed for the cases they contain, with sample data. It does not mean that every possible case was tried, that QA has accepted it, or that another person has checked it.

## 1. Conclusion

The PB12 software is built and all its automated and browser checks pass. **PB12 as a whole is not complete.** Manual QA, BA confirmation, a second independent review, the update of the real database and GitHub delivery are open.

The first version also passed all its tests, and version 2.0 of this report called it verified. The independent review then found three serious faults and said the version was **not ready for manual QA**. Version 2.0 claimed more than its tests had shown. Section 9 lists the findings.

| Area | Status | Basis |
| --- | --- | --- |
| Technical development | VERIFIED PASS for the checked cases, except the running schedule | Sections 2 and 3. FR-16, FR-17 and NFR-02 are partial. Limits in section 7 |
| Automated testing | VERIFIED PASS | 462 of 462 tests in a separate copy |
| Browser testing | VERIFIED PASS in Chrome | 40 of 40 results. Other browsers NOT VERIFIED |
| Database integrity | VERIFIED PASS for links, duplicates, activity types, changes, text length, whole numbers and times. Known exceptions N01 and N02 | Upgrade tests, a check on fresh copies, 46 old triggers unchanged, 56 in total |
| Real database on Sanjay's computer | PENDING HUMAN APPROVAL | Has migration 0011. Migrations 0012 and 0013 and the sample loader were tested together on fresh copies only |
| Documentation | PENDING HUMAN APPROVAL | The review found 29 wrong or too strong statements. They are corrected. No role has reviewed the documents |
| Manual QA | PENDING HUMAN APPROVAL | 0 of 26 checks done |
| Independent review | Done on `afc5be8`. Corrections NOT VERIFIED | Another AI tool. 13 findings, 10 corrected, 3 accepted as limitations by Sanjay. Sanjay approved the first eight corrections. A [second review](Independent-Reassessment-Brief.md) is prepared. The re-check by the same AI tool does not replace it |
| GitHub delivery | PENDING HUMAN APPROVAL | Nothing pushed |

Status words: VERIFIED PASS, FAIL, PARTIALLY IMPLEMENTED, NOT VERIFIED, BLOCKED, PENDING HUMAN APPROVAL. Nothing has the status FAIL in the checks of the corrected version.

## 2. Backlog criteria

| ID | Expected | Implemented | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| AC01 | Four kinds of activity, correct employee and project, never twice | Collection service with checks, unique rules and a write lock | TC-01 to TC-11, TC-31, `sample-data-comparison.txt` | VERIFIED PASS | Sample data only. PB02 records need a project ID |
| AC02 | Employees, tasks by status, completion, commits, tests, recent activity | Progress page | TC-12 to TC-17, B07, B12, B13 | VERIFIED PASS | A manager cannot change an existing task's status (D-04) |
| AC03 | Only project activity. Drafts private until submitted | No timesheet table is read. Matching by project ID | TC-18 to TC-20, TC-31, B25, B26, B28 | VERIFIED PASS | F01 and F02 broke "only project activity" in the first version. Corrected, not reviewed again |

## 3. Requirements

| ID | Expected | Implemented in | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Read four kinds of activity | `activities.py`, `pb12_data.json` | TC-01, TC-29 | VERIFIED PASS | The new sample file needs a yes (D-01) |
| FR-02 | Correct project, never guessed | `file_activity`, `pb02_activity`, `same_project` | TC-02, TC-31 | VERIFIED PASS | Corrected after F01 to F03. Records without a project ID are unmatched (D-10) |
| FR-03 | Correct employee on the team | `Lookups.check_team` | TC-03 | VERIFIED PASS | Corrected after F04. The ID must match exactly |
| FR-04 | Each activity once | Unique rules, `write_lock` | TC-04, TC-05, TC-08, `overlapping-runs.txt` | VERIFIED PASS | None known |
| FR-05 | Left-out records counted with a reason | `save_new_activity` | TC-06, TC-26 | VERIFIED PASS | Corrected after F09. Reasons are printed by the command, not stored |
| FR-06 | Button collects. Viewing never does | `project_collect`, `check_manager` | TC-09, TC-19, B05, B09 | VERIFIED PASS | Corrected after F06. A page view can save the sign-in session (F05) |
| FR-07 | Project overview | `project_progress.html` | TC-12, B07 | VERIFIED PASS | None known |
| FR-08 | Tasks by status and completion | `task_progress` | TC-13, B04 | VERIFIED PASS | Completion stays low in normal use until D-04 is decided |
| FR-09 | Activity totals | `progress.py` | TC-14 | VERIFIED PASS | None known |
| FR-10 | Test results and pass rate | `progress.py` | TC-15 | VERIFIED PASS | Corrected after F10. At most 1,000,000 passed and 1,000,000 failed tests in one run |
| FR-11 | Activity of each team member | `team_activity` | TC-16, B12 | VERIFIED PASS | None known |
| FR-12 | 10 most recent activities | `visible_activity` | TC-17, B13 | VERIFIED PASS | The number 10 is D-08. Corrected after F02 and F08 |
| FR-13 | Only the project's own manager | `managed_project`, `role_required` | TC-18, TC-19, B18 to B20 | VERIFIED PASS | None known |
| FR-14 | No timesheet information | No timesheet model is used | TC-20, TC-34, B25 | VERIFIED PASS | None known |
| FR-15 | Activity is kept after changes | Protected links, triggers | TC-10, TC-11, TC-31 | VERIFIED PASS | No "inactive since" date, see section 7 |
| FR-16 | Every 15 minutes, nobody signed in | `collect_project_activities --scheduled` | TC-32, clean clone run | **PARTIALLY IMPLEMENTED** | The command works. A run started by Windows or Linux is NOT VERIFIED, because no schedule is registered |
| FR-17 | Every collection recorded | `CollectionRun` | TC-07, TC-33, B29 | **PARTIALLY IMPLEMENTED** | Works for successful and normal failed runs. If the database stays locked, the failed run is only in the log (F07). The history can look different from the figures (F12). No clean-up, about 96 rows a day (D-11) |
| NFR-01 | Safe requests | CSRF, POST, escaping | TC-19, TC-23 | VERIFIED PASS | None known |
| NFR-02 | Database refuses wrong data | Constraints, 10 triggers | TC-07, TC-21, TC-22, TC-30 | **PARTIALLY IMPLEMENTED** | Works for normal SQL commands. `INSERT OR REPLACE` gets around it (N01), and three unusual values are accepted (N02). Rows saved before migration 0013 are not checked again. `project_code` has no length check in the database. Triggers work in SQLite only |
| NFR-03 | 320 to 1366 px, keyboard | `portal.css` | TC-27, B09, B14, B15, B17, B30 | VERIFIED PASS | Chrome only. Screen readers, real phones, Firefox and Safari are NOT VERIFIED |
| NFR-04 | Steady number of queries of the progress page | `progress.py` | TC-24 | VERIFIED PASS | The page only. A collection needs more queries when it saves more. Very large data is NOT VERIFIED |
| NFR-05 | Sri Lanka time | `activity_time.html` | TC-25 | VERIFIED PASS | None known |
| NFR-06 | Earlier stories still work | No existing test changed | TC-22, TC-28 | VERIFIED PASS | 346 tests pass. PB02 has one new column in two tables, and its sample loader fills it. Load Jira tasks of PB11 leaves out records of other projects. Manual regression M23 is open |

TC numbers are explained in the [test cases](03-QA/Test-Cases.xlsx), B numbers in the [browser results](Evidence/browser-checks.txt).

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

26 + 2 + 4 + 9 + 5 = 46. A separate calculation without portal code gave the same counts, reasons and saved records. The clean clone gave the same counts again. They are valid until 15 January 2030, because one sample commit is dated then.

The Checkpoint 01 draft expected 23 new records. The 46 records changed when PB02 records became the only source for meetings and Jira work, so the expected result changed too.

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

## 7. Known limitations

- The schedule is not registered, so nothing is collected automatically yet.
- The status of an existing task can only be changed in Django admin (D-04). Adding any task changes completion, because the total grows.
- There is no "inactive since" date. If a person is made active again, sample work from the gap can be collected.
- PB02 records name no board or calendar. The first connected one is recorded (D-09).
- PB02 records without a project ID are never matched. After `migrate`, `load_pb02_data` must run once to complete the sample records. It leaves unclear records empty.
- If a PB02 record is corrected to another project after collection, it is hidden and not moved to the other project.
- **F05.** If many messages are waiting, viewing a page can save the sign-in session. Business data does not change.
- **F07.** If the database stays locked during the whole run, the failed run is only in the log.
- The limit of 1,000,000 tests for one run was chosen by the developer's side. The BA has not confirmed it.
- **F12.** A project created during a run, or a project whose activity is all hidden, can show a successful run next to "no activity collected yet".
- **N01.** The SQL command `INSERT OR REPLACE` gets around the protection of saved activity, linked PB02 records and work environments. It needs write access to the database file. The portal never uses it.
- **N02.** With direct SQL the database accepts a text over the limit if it contains a NUL character, the time `24:00:00`, and a source project name on a commit.
- All records are read on every run. This is fine for the sample and slow for hundreds of thousands.
- The `.drawio` files passed a structure check but were not opened in draw.io.
- The real database has migration 0011 but not 0012 and 0013, and no activity has been collected in it. With the new code, pages that read meetings or Jira work fail until `migrate` is run.
- The same AI tool wrote the code, the corrections, the tests and the separate calculation.
- **Load Jira tasks** of PB11 leaves out records with the ID of another project. Records without an ID are still found by name only, so this protects a database only after migration 0012 and the sample loader. See the [Implementation notes](02-Developer/Implementation-Notes.md), section 8.

## 8. What must happen next

| Who | Action |
| --- | --- |
| Sanjay | Approve migrations 0012 and 0013 and the sample loader for the real database. Decide about push, pull request and schedule |
| Warun | Decide D-04. Confirm D-01 and D-06 to D-11 |
| Nusaiba | Do the 26 [manual checks](03-QA/Manual-Testing-Checklist.xlsx) and sign |
| Another person or tool | Do the second review with the [brief](Independent-Reassessment-Brief.md) |
| Miyashi | Close the Definition of Done and update Jira |

## 9. Independent review

Another AI tool reviewed commit `afc5be8` on 19 December 2026 in its own clones. It confirmed the 429 and 346 test results, the sample figures and that D-04 and PB05 are not built. It also reported 13 findings. Sanjay decided which ones to correct. On 19 December 2026 Sanjay approved the first eight corrections and asked for F10 and F11 too.

| ID | Severity | Finding | Result |
| --- | --- | --- | --- |
| F01 | High | Old work could reach another manager's project after a rename | Corrected |
| F02 | High | A record corrected to another project stayed visible | Corrected |
| F03 | High | Model and database accepted a record of another project | Corrected |
| F04 | Medium | Employee IDs were changed before matching | Corrected |
| F05 | Low | A page view can write to the sign-in session | Known limitation |
| F06 | Medium | The service accepted any user as manager | Corrected |
| F07 | Medium | A locked database loses the failed run | Known limitation |
| F08 | Medium | An unfinished meeting could count after a correction | Corrected |
| F09 | Medium | Malformed content was not handled safely | Corrected |
| F10 | Medium | Extreme test counts stop the page | Corrected |
| F11 | Medium | The database does not check every value | Corrected |
| F12 | Low | History and figures can look different | Known limitation |
| F13 | Low | An empty `--project` collected everything | Corrected |

**How the corrections were checked**

- 19 new tests for the eight findings. On the old code 16 of them fail: 13 because of the findings and 3 only because the new columns are missing there. The other 3 protect behaviour that was already correct. See `Evidence/review-tests-before-fix.txt`.
- 8 newer tests for F10, F11 and the sample loader. On the version before them 7 fail, and 1 protects behaviour that was already correct.
- Two more tests for the upgrades to migrations 0012 and 0013.
- A check of both migrations and the sample loader on fresh copies of the real database. All older records stayed identical. See `Evidence/database-copy-check.txt`.
- 42 deliberate faults, all noticed.
- The complete suite, the 40 browser checks, the separate calculation and the overlap check were repeated on the corrected code.
- 4 tests for N03 and the correction in PB11. On the version before them 3 fail, and 1 protects behaviour that was already correct. See `Evidence/decisions-check.txt`.

The reviewer could not confirm the browser checks, the fault check, a running schedule or human decisions, because only their written results were available.

**Re-check by the same AI tool**

The AI tool that wrote PB12 later repeated the review with new scripts on copies, without a browser. **This was not an independent review.** All ten corrections held. Three more points were found, and Sanjay decided about them on 19 December 2026.

| ID | Severity | Finding | Result |
| --- | --- | --- | --- |
| N01 | Medium | `INSERT OR REPLACE` gets around the protection of saved activity | Known limitation |
| N02 | Low | Three unusual values can be saved with direct SQL | Known limitation |
| N03 | Low | The message after a project rename was out of date | Corrected |
| PB11 | Medium | A project name that is used again could load the tasks of another project | Corrected, with 3 tests |
