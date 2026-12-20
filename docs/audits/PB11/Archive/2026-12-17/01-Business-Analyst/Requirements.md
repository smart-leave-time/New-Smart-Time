# Requirements

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Business Analyst / Warun · v1.0 · 17 December 2026 · AI draft pending role review

> The repository uses PB-11. Its requirements, migration 0006, feature commit and Sprint 1 manual workbook agree on the feature. PB011 is the requested package label. The mapping is evidence-based and awaits team confirmation.

## Business problem and objective

Surge Global Project Scenarios, Scenario 03, describes staff reconstructing time from memory and managers planning with incomplete availability information. The project plan also distinguishes project managers who need effort information. This item gives the team a shared plan for work and exposes overloaded assignments before people rely on them.

## Proposed solution and boundaries

Give each project one manager. Let that manager maintain the record, link work tools, allocate weekly hours and create or import tasks. Give employees a personal read-only project view. A manager here uses the existing ManagerProfile. There is no separate project-manager login.

Exclude project deletion, reopening, actual effort reporting, project-linked timesheets, leave decisions, monitoring, live tool synchronisation and task editing unless separately agreed. A link is a reference to a tool. The import reads local sample activity.

## Actors, dependencies and preconditions

M01 Anu Silva manages E01 Ravi Perera and E02 Maya Fernando. M02 Isha Dias manages E03 Dev Costa. Use private test credentials only.

PB-01 provides active accounts, roles and reporting lines. Apply migrations through portal.0006 in an isolated environment. PB-02 provides schedules and Jira activity for the full example. Missing activity may yield no tasks. The demo operator runs setup commands outside the portal.

## Postconditions

A valid change persists once with a success message. A warning may accompany a successful assignment. A failed validation or denial must leave data unchanged. Reopening an employee page reflects current assignment visibility.

## Source authority

Use docs/PB11/01-Requirements/Requirements.md dated 16 December 2026 as the working feature baseline. AC1–AC13 keep their numbers below. The three extra quality criteria are proposals for review.

The 7 December merged product backlog ends at PB-10. Jira MPMT-1 through MPMT-55 and the Sprint 1 query contain no PB-11 story. MPMT-11 is PB-05. Priority, committed effort and formal sprint inclusion remain unverified.

## Functional requirements

| Requirement | Capability | Expected behaviour |
| --- | --- | --- |
| PB011-FR-01 | Project identity | Generate a PR code and store one owner, a unique name ignoring case, optional description, start, optional end and Planned, Active, On hold or Completed status. |
| PB011-FR-02 | Work environments | Save a named HTTP or HTTPS link of type Jira, GitHub, Calendar, Test runner or Other. Enforce type plus name per project. |
| PB011-FR-03 | Team assignments | Allow one assignment per project and direct report. Store role, active flag and weekly hours of 0.00–168.00 with at most two decimal places. |
| PB011-FR-04 | Project tasks | Store a project-unique key, title, status, source and optional team assignee. Use To do, In progress or Done and Manual or Jira. |
| PB011-FR-05 | Manager list | List only the manager’s own projects with code, name, status, dates, active team size and all task counts. |
| PB011-FR-06 | Create and edit | Allow creation and edits to name, description, dates and status. Keep the manager and code fixed. Preserve invalid input with field errors and no save. |
| PB011-FR-07 | Detail page | Show Work environments, Team and Tasks, each with its own add form on writable projects. |
| PB011-FR-08 | Weekly capacity | Sum active assignments across every non-completed project. Compare with the sum of scheduled hours. Warn after saving if above capacity or schedule unknown. Flag overload in Team. |
| PB011-FR-09 | Completed records | Keep completed details visible. Remove write forms and refuse edit, add and import with a message and no change. Enforce these writes in the database too. |
| PB011-FR-10 | Jira task load | Match local activity by project name ignoring case. Group by task ID, use the latest title, infer work from any activity or positive log, and assign only a team employee. |
| PB011-FR-11 | Employee view | Show only active assignments with role, hours, links and tasks assigned to the viewer. |
| PB011-FR-12 | Access decisions | Require sign-in and the correct role. Check ownership on every project read and write. |
| PB011-FR-13 | Demo records | Load PR001 Portal, PR002 Mobile, PR003 Analytics and PR004 Internal with four assignments and eight environments. Preserve existing edits on repeat. |

## Quality requirements proposed for review

| Requirement | Quality target | Expected behaviour |
| --- | --- | --- |
| PB011-NFR-01 | Safe submissions | Require POST and a valid CSRF token for section writes and Jira loading. Prevent caching private project pages. |
| PB011-NFR-02 | Readable feedback | Make labels, messages and actions usable by keyboard at 375 and 1366 px. Make feedback visible after navigation and match instructions to available actions. |
| PB011-NFR-03 | Isolation and regression | Keep project planning separate from recorded time. Preserve previous sign-in, suggestion and entry behaviour. |

## Main workflow

1. M01 signs in, chooses Projects and opens PR001. For a new project, enter the project details and save before adding any children.

2. Check the tool links. Assign E02 as Tester for 8.00 hours. Confirm that Team shows 32.00 h against a schedule of 28.00 h.

3. Add an optional manual task or load Jira tasks. Verify the count and refresh.

4. Sign out and open My Projects as E01. Verify the role, links, weekly hours and personal tasks.

## Alternatives and exceptions

To change a role, resubmit the employee with the new values. Clear Active on this project to hide it from the employee. Re-enable the same row to restore access. An unassigned task stays on the manager page.

When input is invalid, correct the highlighted field and resubmit. With no schedule, save and warn. For an absent or inaccessible project, return to the permitted list. For a completed project, inspect existing items only.

## Constraints and decisions to confirm

The prototype uses Django and SQLite. A project rename changes future name matching. Confirm how to handle historical names, non-ASCII case comparisons, incomplete schedules, inactive assignees and same-day Jira ties. Decide whether the external manual sheet expands scope to client, budget, billing and task edits.

> Observed gaps remain open. Café and CAFÉ both save. A completed empty task list suggests writes. A Team redirect can hide the warning above the viewport. See Defect-Log.xlsx.
