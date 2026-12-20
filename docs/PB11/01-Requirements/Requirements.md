# PB-11 · Project setup

**Smart Time and Leave Assistance · Sprint 1 · 18 December 2026**

## Project details update

The revised backlog allows managers to enter an ID on creation. To keep earlier forms working, a blank ID still generates a code. Enter up to 16 letters (A–Z), digits, hyphens or underscores, starting with a letter or digit. The form stores uppercase IDs and rejects duplicates. The ID stays fixed after creation.

Client and project type are optional text. Estimated hours cover the whole project, independently of weekly assignments. Enter a nonnegative value with up to two decimal places. A blank estimate means unknown, while zero is a recorded estimate. Migration 0010 leaves these fields unset for older projects.

## Open decisions for the BA (20 December 2026)

The wording of AC3, AC4 and AC10 below is the approved wording and has **not** been changed. The code of the Sprint 1 review follows a stricter reading, because the approved text leaves three points open. The BA must decide each point. Until then the code behaves as the "What the code does now" column says.

**Decision record, 20 December 2026.** The developer confirmed option A of D1, D2 and D3 as the team's provisional technical implementation decision, so that the Sprint 1 code could be merged. This is **not** a BA approval. The approved wording of AC3, AC4 and AC10 is unchanged, and the BA's formal decision is still open. If the BA chooses another option, the code is changed in a later pull request.

| # | Approved text | What it leaves open | What the code does now | Recommendation |
| --- | --- | --- | --- | --- |
| D1 (AC3) | "Assignments can be marked inactive." | Can an inactive member still receive a new task? | No. They are not offered, and the form, the model and the database refuse it. Tasks they already have stay | **Yes, keep it.** An inactive employee cannot open the project, so they would never see the task |
| D2 (AC4) | "The assignee must be on the project team." | Does an inactive assignment count as being on the team? What happens to open tasks of a member who becomes inactive? | Only an active member can be the assignee of a new task. A task whose member becomes inactive keeps its assignee and can still be updated | **Active only, and keep the old tasks.** Do not unassign them silently; the manager can reassign |
| D3 (AC10) | "`project_name` matches the project name, ignoring case. A recorded project ID must also agree. Older name-only rows pass additional ownership checks." | Should Jira work without a project ID ever be loaded by its name? | No. The project ID and the name must both match. Work without an ID is not loaded and not shown. It is used as soon as the ID is known | **Both must match.** A reused project name has already shown that a name alone can give private work to the wrong project |

The full options, the effect of each and the related questions (P11-2 to P11-4) are in [Remaining BA decisions](../../Sprint-1-Review/Remaining-BA-Decisions.md). Only the BA and the Product Owner can confirm the wording. The documents in `03-Development` and `04-Testing` describe what the code does today and say so.

## Goal

As a manager, I want to set up my projects with their work environments, team members and tasks so that my team knows what to work on and later stories can collect activity per project.

As an employee, I want to see the projects I am assigned to, my role, my planned hours, the environment links and my own tasks.

A **project** belongs to one manager. Its **name** is used for Jira task imports. PB12 requires a project ID before collecting meetings or Jira work. A **work environment** is a link to a tool used by the project, such as a Jira board or a GitHub repository. An **assignment** puts one of the manager's direct reports on the project with a role and planned weekly hours. A **task** is a unit of work, entered by hand or loaded from Jira.

PB-01 access rules stay unchanged. Timesheets are not linked to projects in this story.

## Acceptance criteria

| ID | Requirement | Observable result |
| --- | --- | --- |
| AC1 | Project record | A manager may enter a unique ID or leave it blank for automatic numbering (PR001, PR002, …). A project has a name, an optional description, its manager, a start date, an optional end date and a status: Planned, Active, On hold or Completed. Names are unique ignoring case. The end date cannot be before the start date. |
| AC2 | Work environments | A project can list environments of type Jira, GitHub, Calendar, Test runner or Other, each with a name and an http(s) link. The same type and name cannot be added twice to one project. |
| AC3 | Team assignments | An assignment links one employee to a project once, with a role and planned weekly hours from 0.00 to 168.00 (two decimals). Only the project manager's direct reports can be assigned. Saving the same employee again updates the role and hours. Assignments can be marked inactive. |
| AC4 | Tasks | A task has a key that is unique within its project, a title, a status (To do, In progress, Done), a source (Manual or Jira) and an optional assignee. The assignee must be on the project team. |
| AC5 | Manager list | **My projects** lists only the signed-in manager's projects with ID, name, status, dates, active team size and task count. Since PB12 the list and the project page also show **Delayed** beside the status after the end date, until the project is completed. |
| AC6 | Create and edit | The manager can create a project and edit its name, description, client, project type, estimated hours, dates and status. Invalid input shows the error next to the field, keeps the entered values and saves nothing. The ID and manager cannot be changed. |
| AC7 | Project detail | The detail page shows **Work environments**, **Team** and **Tasks** with a form to add an item to each section. |
| AC8 | Capacity warning | Weekly capacity is the sum of the employee's working schedule. If the employee's planned hours on all active assignments of projects that are not completed exceed it, the assignment is **still saved** and a warning is shown. If the employee has no schedule, a warning says the capacity could not be checked. The Team table marks members who are over capacity. |
| AC9 | Completed projects are read-only | A completed project shows no edit or add forms. Any edit, add or load request is refused with a message and changes nothing. The database also rejects these writes. |
| AC10 | Load Jira tasks | **Load Jira tasks** creates one task per distinct Jira task ID whose `project_name` matches the project name, ignoring case. A recorded project ID must also agree. Older name-only rows pass additional ownership checks described in the [PB12 implementation notes](../../PB12/03-Development/Implementation-Notes.md). The title comes from the latest eligible activity. The status is In progress if any activity shows work, otherwise To do. The assignee is the Jira employee if they are on the team. Loading again creates no duplicates and leaves existing tasks unchanged. |
| AC11 | Employee view | **My projects** for an employee lists only projects with an active assignment, showing the role, planned hours, environment links and only the tasks assigned to that employee. |
| AC12 | Access | A user with the wrong role gets HTTP 403 **Access denied.** A manager opening or posting to another manager's project, or an unknown ID, gets the 403 access-denied page and nothing changes. Signed-out users are sent to sign-in. |
| AC13 | Sample data | `load_demo_data` adds PR001 Portal, PR002 Mobile, PR003 Analytics and PR004 Internal with their assignments and environments. Running it again creates nothing. |

## Access rules

| Request | Outcome |
| --- | --- |
| Manager, own project | View, edit, add and load, unless the project is completed. |
| Manager, another manager's project or unknown ID | 403 access-denied page. No change. |
| Employee, manager pages | 403 **Access denied.** |
| Employee, My projects | Only projects with an active assignment; only their own tasks. |
| Manager on the employee page | 403 **Access denied.** |
| Signed out | Redirect to sign-in. |

## Sample data

| ID | Name | Manager | Status | Team (role, planned h/week) | Environments |
| --- | --- | --- | --- | --- | --- |
| PR001 | Portal | M01 | Active | E01 Developer 30.00 | Jira, GitHub, Calendar |
| PR002 | Mobile | M01 | Active | E02 Developer 24.00 | Jira, GitHub |
| PR003 | Analytics | M02 | Active | E03 Data analyst 32.00 | Jira, Test runner |
| PR004 | Internal | M01 | Planned | E01 Team member 6.00 | Calendar |

Schedules from PB-02 give weekly capacities of E01 40.00, E02 28.00 and E03 35.00 hours. Example: assigning E02 to Portal with 8.00 planned hours gives 32.00 > 28.00. The assignment saves and a capacity warning is shown.

With PB-02 data loaded, **Load Jira tasks** on PR001 creates seven tasks: JT01, JT02, JT03, JT04, JT05, JT08 and JT10, all assigned to E01. JT01 has activity on two days but becomes one task. JT05 has no activity and no logged hours, so it is To do. The other six are In progress. A second load creates nothing.

## Out of scope

Deleting projects, linking timesheet hours to projects, live Jira or GitHub integrations and reopening completed projects.
