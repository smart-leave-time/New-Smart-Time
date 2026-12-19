# User stories and acceptance criteria

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Warun, Business Analyst · v2.6 · 19 December 2026

> **Status: built, waiting for BA and QA review.** The backlog criteria are agreed text. The scenarios explain how each one is checked. This document states what is expected. Test results are in the [Developer test report](../02-Developer/Developer-Test-Report.md).

## User stories

**PB12-US-01, Manager.** As a manager, I want work activities from the connected environments collected for each project and shown as project progress, so that I can see what is happening and spot delays early.

**PB12-US-02, Employee.** As an employee, I want my draft timesheet to stay private while my project activity is shown, so that nobody judges hours I have not submitted.

## Backlog acceptance criteria

*Product Backlog.xlsx*, sheet *Product backlog*, row PB-12, D8. PB11 loads sample Jira tasks. PB12 reads those tasks for progress and collects Jira activity separately. The backlog requires the label. D-12 proposes the project date and status as its inputs.

| ID | Agreed text | Scenarios |
| --- | --- | --- |
| AC01 | Pulls sample commits, tasks, meetings, and tests with no duplicates. | PB12-AC-01 to 06, 15, 22, 23 |
| AC02 | Shows tasks by status, % done, and recent activity. | PB12-AC-07 to 13 |
| AC03 | Flags overdue items as "Delayed"; draft timesheets stay private. | PB12-AC-13, 14, 24, 25 |

## Scenarios for AC01: collection

### PB12-AC-01 · Four activity types (FR-01)

**Given** a fresh demo, **when** activity is collected, **then** PR001 gets 5 commits, 7 Jira records and 5 meetings, and PR003, which has a Test runner, gets 3 test runs. **And** each meeting and Jira record is a link to the existing PB02 record, not a copy.

### PB12-AC-02 · The right project (FR-02)

**Given** a meeting without a project ID, even if its project name is *Portal*, **when** activity is collected, **then** it is unmatched and not linked to the project *Portal*.

**Given** PR001 was renamed and PR003 of another manager now uses the name *Portal*, **when** activity is collected, **then** no old work of PR001 appears in PR003. **And** if a collected record is later corrected to another project, PR001 no longer shows it.

**Given** the two Portal test runs, **when** PR001 has no environment named *Portal test runs*, **then** both are counted as unmatched.

### PB12-AC-03 · The right employee (FR-03)

**Given** the PR001 repository contains a commit by E03, who works for another manager, and one by E99, who does not exist, **when** activity is collected, **then** neither is saved and neither is given to E01. Both are counted as unmatched.

### PB12-AC-04 · No duplicates (FR-04)

**Given** PR001 on a new demo, **when** M01 selects Load Jira tasks twice in project details, **then** the first load adds seven tasks and the second adds none. Collection leaves these task rows unchanged.

**Given** activity has already been collected, **when** it is collected again, or two collections run at the same moment, **then** every activity is saved once and every figure stays the same.

**Given** E01 and E02 both accepted the same meeting, **when** it is collected, **then** the project shows 1 meeting, and each of them has it in their own activity.

### PB12-AC-05 · Records left out (FR-05)

**Given** the sample file contains a missing time zone, an impossible date, an empty summary and a negative test count, **when** activity is collected, **then** the valid records are saved, these 4 are counted as invalid and the portal does not crash. The same happens with a meeting or Jira record whose project name is unreadable or too long.

**And** the counts add up: read = new + already collected + invalid + unmatched + skipped.

### PB12-AC-06 · The manager's button (FR-06)

**Given** M01 has PR001 progress open, **when** M01 selects Collect activity, **then** only PR001 is collected and the counts appear on the page. Opening or reloading changes no business records. Django may clear session messages.

**Given** the project is completed while the request waits, **then** nothing is saved and M01 reads that completed projects are read-only.

### PB12-AC-15 · History is kept (FR-15)

**Given** PR001 has collected activity, **when** the project is renamed, even if another project then takes the old name, **then** all saved activity stays with PR001 and nothing is collected twice.

**Given** E02 has collected activity on PR001, **when** E02 becomes inactive or moves to another manager, **then** that activity is still shown and nothing new is collected for E02. **When** a project is completed, **then** its activity stays readable and cannot be added to, changed or deleted in the portal. Known limitation: a command typed directly into the database file can reopen the project (finding R05).

### PB12-AC-22 · The schedule (FR-16)

**Given** nobody is signed in and the web server is stopped, **when** `python manage.py collect_project_activities --scheduled` runs, **then** all open projects are collected and the exit code is 0. If it fails, the exit code is not 0.

### PB12-AC-23 · Run history (FR-17)

| Collection | Saved in the history | Page shows |
| --- | --- | --- |
| 26 new records | Successful, with all counts | Its time as the last successful collection |
| Nothing new | Successful, 0 new | Show the successful time. If no activity is visible, explain that none currently matches |
| Unusable file or busy database | Roll back and save a failed run separately if writable | Retain earlier figures. Warn the manager. A persistent lock may leave only a log entry and the immediate warning |
| A run for another project only | Successful | No change on this project |

## Scenarios for AC02: progress

### PB12-AC-07 · Project overview (FR-07)

**Given** M01 owns PR001, **when** M01 opens its progress, **then** the page shows the ID, name, client, type, status, dates, estimated hours, number of active employees and most recent activity. A missing client or estimate shows *Not specified* or *Not estimated*.

### PB12-AC-08 · Completion (FR-08)

| Tasks | Done | Expected |
| ---: | ---: | --- |
| 10 (1 To do, 3 In progress, 6 Done) | 6 | 60% and "6 of 10 tasks done" |
| 3 | 1 | 33.3% |
| 5 | 5 | 100% |
| 1 | 0 | 0% |
| 0 | 0 | "No tasks yet" and no percentage. An open project shows a link to add a task or load Jira tasks |

### PB12-AC-09 · Work activity (FR-09)

**Given** PR001 after the first collection, **when** M01 opens its progress, **then** it shows 5 commits, 5 worklogs with 15.50 h logged in Jira, 5 meetings, 0 test runs and "2 more Jira records without logged hours". Estimated project hours are shown separately. Commits, meetings and tests add no hours.

### PB12-AC-10 · Test results (FR-10)

**Given** two test runs with 44 passed and 4 failed, and 48 passed and 4 failed, **when** the manager opens progress, **then** it shows 2 runs, 100 tests, 92 passed, 8 failed and a 92% pass rate. **Given** only a run with no tests, **then** the pass rate shows *Not available*.

### PB12-AC-11 · Team activity (FR-11)

**Given** E01 and E02 are on PR001, **when** M01 opens its progress, **then** each has one row with a role, four counts and the latest activity with its time. A member with no activity shows *None yet*. Nobody is ranked or scored.

### PB12-AC-12 · Recent activity (FR-12)

**Given** a project has more than 10 activities, **when** the manager opens progress, **then** the 10 newest are shown, newest first, each with time, employee, type, text and details.

### PB12-AC-13 · Access (FR-13)

| Who | Opens | Expected |
| --- | --- | --- |
| M01 | PR001 progress | 200, the progress page |
| M01 | PR003 (owned by M02) or PR999 (unknown) | The same 403 page for both |
| M02 | PR001 | 403 |
| E01 | PR001 | 403 |
| Signed out | PR001 | Sign-in page |

The same rules apply to Collect activity, and a refused request saves nothing.

## AC03 scenarios for overdue projects and privacy

### PB12-AC-25 · Project end date (FR-07, BR-26, D-12 pending)

**Given** a project ending on 18 December, **when** its manager opens progress at 23:59:59 in Sri Lanka that day, **then** there is no warning. At 00:00 on 19 December, Planned, Active and On hold each show **Delayed** alongside the saved status. The result applies both without tasks and with all tasks Done.

**Given** the same overdue project marked Completed, **then** the page shows Completed alone. A project without an end date or ending today or later also has no warning. Viewing progress changes no project or task records.

**And** the project list and the project page show the same label at the same time. The pages of employees show no label.

### PB12-AC-14 · Timesheets stay private (FR-14)

**Given** E01 has a draft week with confirmed, manual and unconfirmed hours, **when** M01 opens PR001 progress or collects activity, **then** no timesheet reference, entry or total appears, and the page never queries a timesheet table. **And** the draft's status, entries and total are unchanged.

### PB12-AC-24 · Progress and timesheets agree but stay independent (FR-01, FR-14)

**Given** an employee's meetings and Jira work on a project, **when** PB12 collects them, **then** they are the same records that PB02 offers as suggestions. **And** the suggestions are the same before, after and without any collection. **And** collecting again never changes confirmed or submitted hours. If a record is corrected after the employee confirmed it, the confirmed hours stay and can differ from the progress page.

## Quality scenarios

| ID | Given / when | Then |
| --- | --- | --- |
| PB12-AC-16 (NFR-01) | Collect is requested with GET, or with POST but no CSRF token | 405 or 403. Nothing is saved |
| PB12-AC-17 (NFR-02) | Insert an invalid link, duplicate, excessive count, NUL, invalid time or wrong type-specific detail. Attempt to replace saved activity or its linked records with `INSERT OR REPLACE` | SQLite refuses each case and keeps the existing row. `UPDATE OR REPLACE` on a linked record is not refused. This is a known limitation (finding R04) |
| PB12-AC-18 (NFR-03) | The page is used at 320, 375, 390, 768, 1024 and 1366 px, and by keyboard | No sideways scrolling, split words or unreachable controls |
| PB12-AC-19 (NFR-04) | A project has 1 or 81 commits and one or two employees | The same number of queries |
| PB12-AC-20 (NFR-05) | An activity is stored at 20:00 UTC on 14 December | It is shown at 01:30 on 15 December, Sri Lanka time |
| PB12-AC-21 (NFR-06) | The complete test suite runs | All 346 existing tests still pass with the new ones |
