# PB12 final verification report

Collect work activities and monitor project progress · Jira MPMT-57 · 19 December 2026

Tested version: commit `147afd1` on `feature/pb12-activity-monitoring`. Later commits add documents only.

## 1. Conclusion

The PB12 software is built and all automated and browser checks pass. **PB12 as a whole is not complete.** Manual QA, BA confirmation, an independent review and GitHub delivery are open.

| Area | Status | Basis |
| --- | --- | --- |
| Technical development | VERIFIED PASS, except the running schedule | Sections 2 and 3. FR-16 is partial |
| Automated testing | VERIFIED PASS | 429 of 429 tests in a clean clone |
| Browser testing | VERIFIED PASS in Chrome | 40 of 40 results. Other browsers NOT VERIFIED |
| Database integrity | VERIFIED PASS | Upgrade test, `check_records`, 46 old triggers unchanged |
| Documentation | PENDING HUMAN APPROVAL | Complete and compared. No role has reviewed it |
| Manual QA | PENDING HUMAN APPROVAL | 0 of 26 checks done |
| Independent review | NOT VERIFIED | Only a self-review by the same AI tool |
| GitHub delivery | PENDING HUMAN APPROVAL | Nothing pushed |

Status words: VERIFIED PASS, FAIL, PARTIALLY IMPLEMENTED, NOT VERIFIED, BLOCKED, PENDING HUMAN APPROVAL. Nothing has the status FAIL.

## 2. Backlog criteria

| ID | Expected | Implemented | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| AC01 | Four kinds of activity, correct employee and project, never twice | Collection service with checks, unique rules and a write lock | TC-01 to TC-11, `sample-data-comparison.txt` | VERIFIED PASS | Sample data only |
| AC02 | Employees, tasks by status, completion, commits, tests, recent activity | Progress page | TC-12 to TC-17, B07, B12, B13 | VERIFIED PASS | A manager cannot change an existing task's status (D-04) |
| AC03 | Only project activity. Drafts private until submitted | No timesheet table is read | TC-18 to TC-20, B25, B26, B28 | VERIFIED PASS | None known |

## 3. Requirements

| ID | Expected | Implemented in | Evidence | Status | Limitation |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Read four kinds of activity | `activities.py`, `pb12_data.json` | TC-01, TC-29 | VERIFIED PASS | The new sample file needs a yes (D-01) |
| FR-02 | Correct project, never guessed | `file_activity`, `pb02_activity` | TC-02, TC-31 | VERIFIED PASS | PB02 stores a project name. New records with an old name are unmatched (D-10) |
| FR-03 | Correct employee on the team | `Lookups.check_team` | TC-03 | VERIFIED PASS | None known |
| FR-04 | Each activity once | Unique rules, `write_lock` | TC-04, TC-05, TC-08, `overlapping-runs.txt` | VERIFIED PASS | None known |
| FR-05 | Left-out records counted with a reason | `save_new_activity` | TC-06, TC-26 | VERIFIED PASS | Reasons are printed by the command, not stored |
| FR-06 | Button collects. Viewing never does | `project_collect` | TC-09, B05, B09 | VERIFIED PASS | None known |
| FR-07 | Project overview | `project_progress.html` | TC-12, B07 | VERIFIED PASS | None known |
| FR-08 | Tasks by status and completion | `task_progress` | TC-13, B04 | VERIFIED PASS | Completion stays low in normal use until D-04 is decided |
| FR-09 | Activity totals | `progress.py` | TC-14 | VERIFIED PASS | None known |
| FR-10 | Test results and pass rate | `progress.py` | TC-15 | VERIFIED PASS | None known |
| FR-11 | Activity of each team member | `team_activity` | TC-16, B12 | VERIFIED PASS | None known |
| FR-12 | 10 most recent activities | `visible_activity` | TC-17, B13 | VERIFIED PASS | The number 10 is D-08 |
| FR-13 | Only the project's own manager | `managed_project`, `role_required` | TC-18, TC-19, B18 to B20 | VERIFIED PASS | None known |
| FR-14 | No timesheet information | No timesheet model is used | TC-20, TC-34, B25 | VERIFIED PASS | None known |
| FR-15 | Activity is kept after changes | Protected links, triggers | TC-10, TC-11, TC-31 | VERIFIED PASS | No "inactive since" date, see section 7 |
| FR-16 | Every 15 minutes, nobody signed in | `collect_project_activities --scheduled` | TC-32, clean clone run | **PARTIALLY IMPLEMENTED** | The command works. A run started by Windows or Linux is NOT VERIFIED, because no schedule is registered |
| FR-17 | Every collection recorded | `CollectionRun` | TC-07, TC-33, B29 | VERIFIED PASS | No clean-up, about 96 rows a day (D-11) |
| NFR-01 | Safe requests | CSRF, POST, escaping | TC-19, TC-23 | VERIFIED PASS | None known |
| NFR-02 | Database refuses wrong data | Constraints, 6 triggers | TC-07, TC-21, TC-22, TC-30 | VERIFIED PASS | Triggers work in SQLite only |
| NFR-03 | 320 to 1366 px, keyboard | `portal.css` | TC-27, B09, B14, B15, B17, B30 | VERIFIED PASS | Chrome only. Screen readers, real phones, Firefox and Safari are NOT VERIFIED |
| NFR-04 | Steady number of queries | `progress.py` | TC-24 | VERIFIED PASS | Very large data is NOT VERIFIED |
| NFR-05 | Sri Lanka time | `activity_time.html` | TC-25 | VERIFIED PASS | None known |
| NFR-06 | Earlier stories still work | No existing test changed | TC-22, TC-28 | VERIFIED PASS | Manual regression M23 is open |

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
| Viewing a page never changes data | `test_viewing_never_changes_data`, B05 | VERIFIED PASS |
| One source for each piece of data | Meetings and Jira work exist only in the PB02 tables. `test_activity_links_to_the_pb02_record_without_copying_it`, `test_sample_file_has_no_meetings_or_worklogs` | VERIFIED PASS |
| Both paths use the same records | `test_complete_scenario` compares the linked records with the suggestions | Same IDs. VERIFIED PASS |
| A corrected PB02 record is correct on the page | `test_page_follows_corrections_in_the_pb02_record` | VERIFIED PASS |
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

26 + 2 + 4 + 9 + 5 = 46. A separate calculation without portal code gave the same counts, reasons and saved records. The clean clone gave the same counts again.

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
| D-10 | After a project is renamed, new PB02 records must use the new name | **New, not confirmed.** Built as proposed |
| D-11 | Run history is not cleaned up | **New, not confirmed.** Built as proposed |

## 7. Known limitations

- The schedule is not registered, so nothing is collected automatically yet.
- Completion changes only when a task is added as Done or edited in Django admin (D-04).
- There is no "inactive since" date. If a person is made active again, sample work from the gap can be collected.
- PB02 records name no board or calendar, and only a project name. This is the reason for D-09 and D-10.
- If a project name in a PB02 record is corrected after collection, the activity stays with the first project.
- All records are read on every run. This is fine for the sample and slow for hundreds of thousands.
- The `.drawio` files passed a structure check but were not opened in draw.io.
- The real database has migration 0011, but no activity has been collected in it.
- The same AI tool wrote the code, the tests and the separate calculation.

## 8. What must happen next

| Who | Action |
| --- | --- |
| Sanjay | Review the code. Decide about push, pull request and schedule |
| Warun | Decide D-04. Confirm D-01 and D-06 to D-11 |
| Nusaiba | Do the 26 [manual checks](03-QA/Manual-Testing-Checklist.xlsx) and sign |
| Another person or tool | Independent review |
| Miyashi | Close the Definition of Done and update Jira |
