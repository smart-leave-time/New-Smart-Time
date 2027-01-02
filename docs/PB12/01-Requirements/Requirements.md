# Requirements

PB12 · Collect work activities and monitor project progress · Jira MPMT-57 · Epic E1 · Sprint 1 · Medium priority

Review owner: Warun, Business Analyst · v2.8 · 2 January 2027

> **Status: built, and accepted by the BA for the MVP on 2 January 2027.** QA sign-off is separate. Sanjay approved decisions D-02, D-03 and D-05 with changes at Checkpoint 01. Warun decided D-02 (button, no automatic schedule), D-04 (no status change on the progress page) and D-12 (Delayed), and wrote that the PB-12 requirements are acceptable for the MVP. Section 22 lists every decision. Version 2.1 contains the corrections after the independent review of 19 December 2026.

## 1. Feature overview

PB12 collects commits, Jira work, meetings and test runs from the sample data of each project's connected tools. It links every activity to the right employee and project once. The project's manager then sees one progress page with task completion, work activity, test results and the latest work of each team member.

## 2. Business problem

Managers need an explicit warning when work runs past a deadline. *Product Backlog.xlsx* requires “Delayed” but leaves “items” undefined. [PB11](../../PB11/01-Requirements/Requirements.md) gives the project an optional end date and a Completed status. Its tasks have no due dates. D-12 uses the project as the item. The BA decided this on 2 January 2027.

## 3. Business objective

Give each manager one page per project that shows what has happened and how much is finished, without exposing any employee's private timesheet.

## 4. Solution

- A **collection service** checks each sample record and saves the valid new ones. The command can run every 15 minutes when scheduled. It also runs on demand or from the manager's button. No schedule was registered during this review.
- A **run history** records every collection, also when nothing new was found or the run failed. One exception is listed as E5 in section 18.
- A **progress page** calculates its figures from saved tasks and activity. Opening it never changes business data.
- The page shows **Delayed** beside the original status when the project has an end date before today in Sri Lanka and its status is Planned, Active or On hold. A missing date, today, a future date or Completed suppresses the label. Task completion and collection history do not determine this flag.

## 5. The whole business workflow

| Step | Who | What happens | Story |
| ---: | --- | --- | --- |
| 1 | Manager | Signs in | PB01 |
| 2 to 4 | Manager | Creates the project, connects work environments, assigns employees and tasks | PB11 |
| 5 to 6 | Employee | Signs in and sees assigned projects and tasks | PB01, PB11 |
| 7 to 8 | Employee | Works in GitHub, Jira, Calendar and the test runner (sample data) | Sample data |
| 9 to 10 | Schedule | Collects, checks and stores eligible activity every 15 minutes | **PB12** |
| 11 | Manager | Monitors project progress | **PB12** |
| 12 | Portal | Offers the same meetings and Jira work as timesheet suggestions | PB02 |
| 13 to 14 | Employee | Confirms, edits, rejects or adds work | PB03 |
| 15 | Employee | Submits the timesheet | PB04 |
| 16 | Manager | Reviews the submitted timesheet | PB05 |

**Steps 11 and 12 are independent.** Both read the same meeting and Jira records. The employee can prepare a timesheet even if nothing was ever collected and no manager ever opened the progress page.

## 6. One source for each piece of data

| Business data | Only place it is stored | Used by |
| --- | --- | --- |
| Managers, employees, reporting lines | `ManagerProfile`, `EmployeeProfile` | All stories |
| Projects, environments, team, tasks | `Project`, `WorkEnvironment`, `ProjectAssignment`, `ProjectTask` | PB11, PB12 |
| **Meetings** | `CalendarMeeting` | PB02 suggestions and PB12 |
| **Jira work and logged hours** | `JiraTaskActivity` | PB02 suggestions, PB11 Load Jira tasks and PB12 |
| Commits and test runs | `ProjectActivity`, collected from `pb12_data.json` | PB12 |
| Which project a meeting or Jira record belongs to | `project_code` in the PB02 record, the project ID of the tool | PB12 |
| Collection results | `CollectionRun` | PB12 |
| Recorded working hours | `Timesheet` and its entries | PB01 to PB04. **PB12 never reads or changes them** |

For a meeting or Jira record PB12 stores a link and the project name at that time, never the title, time or hours. If the source record is corrected, the progress page shows the corrected value. A suggestion that the employee has not confirmed changes too. A confirmed one keeps the confirmed hours, so the two can differ. If the correction moves the record to another project, the old project no longer shows it.

## 7. Scope

**Included:** scheduled and manual collection of four activity types, matching, duplicate prevention, run history, the progress page, access rules and timesheet privacy.

**Not included:**

- Real connections to GitHub, Jira, calendars or test tools, and live updates.
- Screenshots, keystrokes, browser history or any other employee surveillance.
- Productivity scores or rankings.
- Turning activity into timesheet hours, or showing timesheet hours on the progress page.
- Approved hours, weekly commit chart, month filter and an In review status (D-05).
- Changing the status of an existing task (D-04: the BA decided on 2 January 2027 that the progress page does not change it).
- Approving timesheets (PB05) and leave features.

## 8. User stories

**PB12-US-01.** As a manager, I want work activities from the connected environments collected for each project and shown as project progress, so that I can see what is happening and spot delays early.

**PB12-US-02.** As an employee, I want my draft timesheet to stay private while my project activity is shown, so that nobody judges hours I have not submitted. *(Derived from the third backlog criterion.)*

## 9. Functional requirements

The last column gives the backlog criterion (AC01, AC02 or AC03) that each requirement supports.

| ID | Requirement | Backlog |
| --- | --- | --- |
| PB12-FR-01 | Read commits and test runs from the sample file, and meetings and Jira work from the existing PB02 records, for each connected environment. | AC01 |
| PB12-FR-02 | Link each activity to the correct project by its project ID. Never use a project name for this. If the origin is not certain, count the record as unmatched. | AC01 |
| PB12-FR-03 | Link each activity to an employee by the exact employee ID, and only if that employee is on the project team. | AC01 |
| PB12-FR-04 | Save the same activity once, however often collection runs, also when two runs overlap. | AC01 |
| PB12-FR-05 | Leave out records that are invalid, unmatched or not allowed by a rule, and report how many and why. | AC01 |
| PB12-FR-06 | Let the project's manager start a collection with a button. Viewing the page never starts one. | AC01 |
| PB12-FR-07 | Show ID, name, client, type, status, dates, estimate, assigned employees and most recent activity. Show Delayed next to the status when BR-26 applies, also in the project list and on the project page. | AC02, AC03 |
| PB12-FR-08 | Show tasks by status and the completion percentage. | AC02 |
| PB12-FR-09 | Show commits, Jira worklogs with logged hours, meetings and test runs. | AC02 |
| PB12-FR-10 | Show tests executed, passed and failed, and the pass rate. | AC02 |
| PB12-FR-11 | Show each team member's role, activity counts and latest activity. | AC02 |
| PB12-FR-12 | Show the 10 most recent activities, newest first. | AC02 |
| PB12-FR-13 | Allow only the project's own manager to view progress or collect activity. | AC02, AC03 |
| PB12-FR-14 | Never read or show timesheets, suggestions, manual entries or their totals. | AC03 |
| PB12-FR-15 | Keep collected activity when a project is renamed or completed, or an employee leaves the team. | AC01, AC02 |
| PB12-FR-16 | Collect every open project on a schedule every 15 minutes, with nobody signed in and the web server stopped. | AC01 |
| PB12-FR-17 | Record every collection with its time, starter, counts and result. Show the last successful one on the page. Known exception: a failure while the database stays locked is only logged. | AC01, AC02 |

## 10. Non-functional requirements

| ID | Requirement | How it is measured |
| --- | --- | --- |
| PB12-NFR-01 | Safe requests | Collection accepts only POST with a CSRF token. Pages are not cached. Text from the sample data is escaped. |
| PB12-NFR-02 | Data integrity | Refuse duplicate activity, incorrect links, invalid values and changes to saved activity, including writes that skip form validation. Roll back a failed collection. See [Database design](../02-Design/Database-Design.md), section 3. |
| PB12-NFR-03 | Usable on every screen | No sideways scrolling or split words from 320 to 1366 px. Controls work by keyboard. Colour always has text beside it. |
| PB12-NFR-04 | Steady performance | The number of database queries of the **progress page** does not grow with the number of employees or activities. A collection needs more queries when it saves more. |
| PB12-NFR-05 | Consistent time | Every activity time has a time zone. Pages show Sri Lanka time, like the PB04 submission time. |
| PB12-NFR-06 | No regression | The 346 existing tests still pass, no applied migration is edited and no new dependency is added. |

## 11. Acceptance criteria

The three backlog criteria are kept word for word in [User stories and acceptance criteria](User-Stories-and-Acceptance-Criteria.md), with a scenario for every requirement above.

## 12. Business rules

See [Business rules](Business-Rules.md), PB12-BR-01 to PB12-BR-26.

## 13. Access rules

See [Access rules](Access-Rules.md).

## 14. Preconditions

The migrations are applied. The manager has an active account and manages the project. To collect anything, the project must be open, have a connected GitHub, Jira, Calendar or Test runner environment and have an active team member with sample activity.

## 15. Postconditions

After a successful collection, each new activity is saved once and the run is recorded. After a failed collection, no activity has changed and the failed run is recorded, with the exception in E5. Viewing progress never changes business data.

## 16. Main workflow

1. Every 15 minutes the schedule collects all open projects.
2. The manager signs in, opens **Projects**, then the project, then **View progress**.
3. The portal checks that the manager owns the project and shows the saved figures with the last collection time.
4. If the manager wants newer data immediately, they select **Collect activity**.
5. The page reloads with the updated figures and the counts.

## 17. Alternative workflows

| ID | Situation | Result |
| --- | --- | --- |
| A1 | The operator runs `collect_project_activities` | Every project is collected and the command prints the counts and reasons |
| A2 | Nothing is new | "No new activity found." The run is still recorded |
| A3 | The project has no tasks | "No tasks yet" instead of a percentage. Collecting adds no tasks, so an open project shows a link to add a task or load Jira tasks |
| A4 | The project has no supported environment | The page explains this and links to Add environment |
| A5 | The project is completed | History is shown and the Collect button is hidden |
| A6 | The employee opens My Timesheet before any collection | PB02 suggestions work as before |

## 18. Exception workflows

| ID | Situation | Result |
| --- | --- | --- |
| E1 | Signed out | Sent to the sign-in page |
| E2 | Employee, unknown project or another manager's project | Access denied (403). The last two look identical |
| E3 | A record has a missing ID or summary, unreadable text, an unusable project name, a wrong type of value, a bad time or bad test counts | Counted as invalid and not saved. The other records continue |
| E4 | Unknown employee, project or environment, or a meeting or Jira record without a certain project ID | Counted as unmatched. It is never given to someone else |
| E5 | The sample file has no usable structure, or the database stays busy | Nothing is saved. The failed run is recorded and the page shows it with the earlier figures. If the database stays locked the whole time, only the message and the log show the failure |
| E6 | Two collections overlap | The second waits, then saves only what the first one did not |
| E7 | The project is completed while the manager's request waits | Nothing is saved. The manager reads that completed projects are read-only |

## 19. Validation requirements

| Field | Rule |
| --- | --- |
| Commit or test run ID, and summary | Required, not blank. At most 64 and 200 characters |
| Date and time | A real date and time with a real time zone, such as `+05:30`. `+05:90` is refused |
| Employee ID | Compared exactly, also capitals and spaces |
| Project of a meeting or Jira record | The project ID in the PB02 record. Without it the record is unmatched |
| Project name of a meeting or Jira record | Required, readable and at most 100 characters. Otherwise the record is invalid |
| Passed and failed tests | Whole numbers from 0 to 1,000,000. Both can be 0. The upper limit was added after the independent review. The BA accepted it for the MVP on 2 January 2027 |
| Meeting times and logged hours | Already checked by the PB02 tables. PB12 does not store them again |

## 20. Dependencies

PB01 supplies accounts, roles and reporting lines. PB02 supplies meetings and Jira work. PB11 supplies projects, environments, assignments and tasks. A collection never creates a task. Tasks come from the task form or from Load Jira tasks on the project page. No new package is needed. The 15-minute schedule needs Windows Task Scheduler or cron, described in the [Scheduling guide](../03-Development/Scheduling-Guide.md).

## 21. Assumptions

- **A-01.** Employee IDs such as E01 identify people in the sample data. Display names are never used for matching.
- **A-02.** The environment name identifies the tool's data, so it must match the sample file exactly (for example *portal repository*). The web link is not proof of a match.
- **A-03.** Activity dated before the project start is kept, because project dates are plans that can change.
- **A-04.** Tests executed means passed plus failed.
- **A-05.** The calendar and Jira give the project ID with each record. The sample loader does this too.

## 22. Decisions

| ID | Question | Answer | Status |
| --- | --- | --- | --- |
| D-01 | Where does the activity come from? | Meetings and Jira work: the existing PB02 tables, through links. Commits and test runs: the new file `pb12_data.json`, because no table held them. This replaces the first proposal, which would have copied PB02 records. | Follows the "single source" instruction. Accepted for the MVP, 2 January 2027 |
| D-02 | When is activity collected? | With the manager's button or by command. No automatic schedule in the MVP. Opening the page only reads. | **Approved** 19 December, with changes. **BA decided** 2 January 2027 |
| D-03 | What happens when an employee becomes inactive or changes manager? | Keep collected activity. Collect nothing new while the assignment is inactive. | **Approved** 19 December |
| D-04 | How does a task become Done? | The manager chooses the status when creating the task. The progress page does not change it. Staff can change it in the Django admin site, except on a completed project. | **BA decided** 2 January 2027 |
| D-05 | Which parts of UI mockup 9 are left out? | Approved hours, the weekly commit chart, the month filter and the In review status. | **Approved** 19 December |
| D-06 | How are percentages rounded? | One decimal place, half up, without a trailing .0: 60%, 33.3%. | **Accepted for the MVP**, 2 January 2027. Built as proposed |
| D-07 | What if a saved commit or test run changes later in the source? | Keep the first version. Meetings and Jira work show the current PB02 record, as long as it still belongs to the project. | **Accepted for the MVP**, 2 January 2027. Built as proposed |
| D-08 | How many recent activities are shown? | 10 for the project, and the latest one of each team member. | **Accepted for the MVP**, 2 January 2027. Built as proposed |
| D-09 | PB02 records do not say which board or calendar they came from. Which environment is recorded? | The first connected one of that type. The project comes from the project ID. | **Accepted for the MVP**, 2 January 2027. Built as proposed |
| D-10 | What happens to new meetings and Jira work after a project is renamed? | They still reach the project, because its ID never changes. If the ID is missing, or the name belongs to another project today, the record is unmatched. The first version matched by name, and the independent review showed that this could give old work to another manager. | **Changed** after the review, on Sanjay's instruction. Accepted for the MVP, 2 January 2027 |
| D-11 | How long is the run history kept? | No automatic clean-up. The schedule adds about 96 short rows a day. | **Accepted for the MVP**, 2 January 2027. Built as proposed |
| D-12 | What is overdue in AC03? | Delayed means the end date has passed in Sri Lanka and the status is not Completed, even if all tasks are Done. Only the whole project is flagged, because tasks have no due date (finding R01). | **BA decided** 2 January 2027 |

D-12 is a display rule. A change to it does not require migrating project or task records.

### D-04: proposed PB11 supporting enhancement, not part of the MVP

**BA decision, 2 January 2027.** The manager chooses a task's status when creating it. The progress page does not change it. The condition was that another way to update it must exist: the Django admin site, for staff accounts. The proposal below is kept as the record of what was asked.

**The gap.** A manager can choose a status only when adding a task. Load Jira tasks creates To do or In progress, never Done. Today an existing task can only be changed in Django admin, so completion stays low in normal use.

**The proposal.** Add a small status selector for each task on the existing project page. It would reuse `ProjectTask`, allow only the responsible manager, refuse completed projects, check the value on the server and use POST with a CSRF token. Load Jira tasks already skips tasks that exist, so it would never overwrite the manager's choice. Commits, meetings and tests would never complete a task.

**Result.** The selector is not built. Demonstrations use tasks added with the status Done.

## Sources and evidence

| Source | What it settles |
| --- | --- |
| *Product Backlog.xlsx*, Product backlog, A8:F8, PB-12 | Project Progress Tracking, story, three criteria in D8, Medium, Sprint 1. Both supplied folders agree |
| *Product backlog template.xlsx*, 18 December 2026, row PB-12 | The same story in plainer words. No conflict found |
| *Sprint-1-UC-PB-12-Activities-and-monitoring.png* | Actors and use cases. The first version drew collection inside every page view. D-02 replaces that, and the [current version](../Diagrams/Sprint-1-UC-PB-12-Activities-and-monitoring.png) shows collection as an optional step |
| *Smart-Time-UI-Mockups.pdf*, screens 5, 7 and 9 | The View progress button and the progress page |
| Checkpoint 01 instruction from Sanjay, 19 December 2026 | The 16-step workflow, single source rule, D-02, D-03 and D-05 |
