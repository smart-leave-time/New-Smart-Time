# Business rules

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Warun, Business Analyst · v2.7 · 20 December 2026

> **Status: built, and accepted by the BA for the MVP on 2 January 2027.** Decision numbers refer to section 22 of [Requirements](Requirements.md).

## Collecting activity

| Rule | What the system does | Basis |
| --- | --- | --- |
| PB12-BR-01 Sources | Collects commits (GitHub), Jira work (Jira), meetings (Calendar) and test runs (Test runner). Environments of type Other have no activity. | Backlog |
| PB12-BR-02 Commits | Saves the commit ID, employee, message, time and the Jira task it names. Never saves source code and never gives a commit any hours. | Brief |
| PB12-BR-03 Jira work | Uses the PB02 rule: a record counts if it has logged hours above 0 or activity on that day. Only hours above 0 are a worklog. A record without hours is shown as "No hours logged". | Brief |
| PB12-BR-04 Meetings | Uses the PB02 rule: only meetings the employee **accepted** that have **finished**. Overlapping meetings are both counted, but no meeting hours are added up. | Brief |
| PB12-BR-05 Test runs | Saves the run ID, tester, name, time and the passed and failed counts, each from 0 to 1,000,000. A run with 0 tests is valid. Test time is never working time. | Brief |
| PB12-BR-06 Connected tools only | Collects only from a type of environment that the project has connected. | Backlog |
| PB12-BR-20 Starting it | Runs every 15 minutes by schedule, by command, or with the manager's Collect activity button. All three use the same service. Viewing a page never collects. | D-02, approved |
| PB12-BR-24 Run history | Save starter, times, result and counts, including zero additions. Keep the last successful time visible when current activity is empty. On failure roll back, try to save the failure separately and log it if SQLite remains unavailable. | D-02 approved. D-11 pending |
| PB12-BR-25 One source | Never copies a meeting or Jira record. It links to the PB02 record, so the suggestion and the progress page start from the same data. Hours that the employee confirmed stay as confirmed, also after a later correction in Jira. | Checkpoint 01 |

## Matching and duplicates

| Rule | What the system does | Basis |
| --- | --- | --- |
| PB12-BR-07 Employee | Matches the employee ID exactly, also capitals and spaces. An ID that does not match is unmatched. The employee must also be on the project team. Names are never used. | Brief |
| PB12-BR-08 Project | **Commits and test runs** match project ID + tool type + environment name. **Meetings and Jira work** match the project ID in the PB02 record. A project name is never enough, because a name can be changed and used again. If the ID is missing, or the name belongs to another project today, the record is unmatched. Renaming a project changes nothing. If a linked record is later corrected to another project, the old project no longer shows it. | Checkpoint 01 and independent review. D-09 and D-10 accepted by the BA for the MVP on 2 January 2027 |
| PB12-BR-09 Duplicates | A commit or test run is unique by **environment + activity ID**. Each PB02 record can be linked only once, to only one project. A shared meeting has one record for each participant and counts as one meeting. | Backlog. D-07 accepted by the BA for the MVP on 2 January 2027 |
| PB12-BR-10 Left-out records | Counts each record read exactly once, in one of the five groups below. One bad record never stops the others. A file without the expected structure stops the run, and nothing is saved. | Brief |
| PB12-BR-21 Inactive or moved employee | Keeps everything already collected. Collects nothing new while the assignment is inactive. PB11 marks the assignment inactive when the employee changes manager. | D-03, approved |
| PB12-BR-19 Completed project | Keep history readable. Refuse new, changed or deleted activity. Migration 0014 also blocks `INSERT OR REPLACE` on saved activity and on its linked environment, meeting or Jira record. Since 20 December 2026 the two other SQL commands of findings R04 and R05 are blocked as well, see the [Implementation notes](../03-Development/Implementation-Notes.md), section 10. | Brief |

**The five groups.** The first reason that applies decides.

| Group | When |
| --- | --- |
| Already collected | The activity is already saved or linked |
| Unmatched | Unknown or missing project ID, project ID and name that do not agree, environment not connected, unknown employee, or employee not on the team |
| Invalid | Missing ID or summary, unreadable text, wrong type of value, bad time, no time zone, or bad test counts. Also a meeting or Jira record whose project name is missing, unreadable or longer than 100 characters |
| Skipped | Completed project, inactive assignment, meeting not accepted, work not finished yet, or a Jira record with neither hours nor activity |
| **New** | Everything else. It is saved |

### What "inactive" can and cannot use

The portal knows when an assignment was created and whether it is active now. It does not store the date it became inactive. Therefore:

- The event date is used to leave out activity that has not happened yet.
- The current assignment status decides whether new activity may be collected.
- The creation date is **not** used as a start date, because teams are often entered in the portal after the work began.

**Limitation.** If an employee is inactive for a while and then active again, work from the gap would be collected. Solving this needs an "inactive since" date, which would change PB11.

## Calculating progress

| Rule | What the system does | Basis |
| --- | --- | --- |
| PB12-BR-11 Completion | Done tasks ÷ all tasks × 100. One decimal place, rounded half up. With no tasks it shows "No tasks yet". | Checkpoint 01. D-06 accepted by the BA for the MVP on 2 January 2027 |
| PB12-BR-12 Task status | Counts tasks as To do, In progress and Done, the three PB11 statuses. | Backlog |
| PB12-BR-13 Commits | Counts each saved commit once. | Backlog |
| PB12-BR-14 Test results | Pass rate = passed ÷ (passed + failed) × 100. Without any test run the page shows "No test runs yet". If runs exist but executed no tests, the rate is "Not available". | Backlog |
| PB12-BR-15 Recent activity | Shows the 10 newest activities, newest first. A Jira record has a date but no time, so it comes after the timed activities of that day. | D-08 accepted by the BA for the MVP on 2 January 2027 |
| PB12-BR-22 Hours | Keeps three kinds of hours apart: **estimated** project hours, hours **logged in Jira**, and **timesheet** hours, which PB12 never shows. | Brief |
| PB12-BR-26 Delayed | Show **Delayed** beside Planned, Active or On hold if the project end date is before today in Sri Lanka. Managers see it in the project list, on the project page and on the progress page. Employees do not. Hide it for Completed and for a blank, current or future end date. Keep the saved status even with zero tasks or 100% done. No task deadlines or new status. | AC03, D-12 **decided by the BA** on 2 January 2027 |
| PB12-BR-23 Meaning | Only task status decides completion. Commits, meetings and tests are supporting information. Nobody is ranked, scored or called productive. | Brief |

## Access and privacy

| Rule | What the system does | Basis |
| --- | --- | --- |
| PB12-BR-16 Managers | See and collect only for projects they manage. The server checks this on every request. | Backlog |
| PB12-BR-17 Employees | Keep the existing pages and menu. They get no progress page. | Checkpoint 01 |
| PB12-BR-18 Timesheet privacy | Never reads timesheets, suggestions, manual entries or their totals. Never confirms, changes, submits or approves hours. | Backlog |

## How activity collection and timesheet suggestions work together

| Source | Progress page (PB12) | Timesheet suggestion (PB02) |
| --- | --- | --- |
| Jira record with hours | Worklog and its logged hours | Suggested with the logged hours |
| Jira record without hours | "No hours logged" | "Hours required" |
| Accepted, finished meeting | One meeting, with its times | Suggested with its duration, or "Hours required" if it overlaps |
| Commit | Count, message and task key | **Nothing** |
| Test run | Passed and failed tests | **Nothing** |

**No double counting.** Hours on the progress page come from Jira worklogs only. Commit `9f2c41a` names task JT01, but the 3.00 h of JT01 are counted once. Meetings, commits and tests add no hours.

**No new dependency.** PB02 reads its tables directly, exactly as before. It does not need PB12 to run first.

## Worked examples

All figures come from [Sample-Data.xlsx](Sample-Data.xlsx).

| Example | Calculation | Result |
| --- | --- | --- |
| Completion with 10 tasks, 6 done | 6 ÷ 10 × 100 | 60% |
| Completion with 3 tasks, 1 done | 1 ÷ 3 × 100 = 33.333… | 33.3% |
| Completion with no tasks | No division | No tasks yet |
| PR001 pass rate after adding E02 to the team and connecting its test runner | 44 + 48 = 92 passed, 4 + 4 = 8 failed, 92 ÷ 100 × 100 | 92% |
| PR003 pass rate, including one run with no tests | 18 + 20 + 0 = 38 passed, 2 failed, 38 ÷ 40 × 100 | 95% from 3 runs |
| PR001 hours logged in Jira | 3.00 + 2.00 + 8.00 + 1.50 + 1.00 | 15.50 h |
| First collection on a fresh demo | 26 new + 2 already collected + 4 invalid + 9 unmatched + 5 skipped | 46 records read |
