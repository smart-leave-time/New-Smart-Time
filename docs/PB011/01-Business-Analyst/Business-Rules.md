# Business rules

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Business Analyst / Warun · v1.0 · 17 December 2026 · AI draft pending role review

> Rules 01–13 interpret the repository requirements. Rules 14–16 are proposed quality checks. Examples use fresh fixtures unless a change is stated.

## PB011-BR-01   /   Project identity

**Rule.** Generate a PR code and store one owner, a unique name ignoring case, optional description, start, optional end and Planned, Active, On hold or Completed status. **Reason.** Stable project references support name-based import.

**When** a manager supplies a new name and dates and the project is saved, issue the next code and preserve all fields. Reject case duplicates, missing names and an end before start.

**Exception or boundary.** An equal end date or no end date is valid. **Example.** PR005 Website starts and ends 14 Dec 2026.  PB011-AC-01

## PB011-BR-02   /   Work environments

**Rule.** Save a named HTTP or HTTPS link of type Jira, GitHub, Calendar, Test runner or Other. Enforce type plus name per project. **Reason.** People need a clear tool directory.

**When** the manager opens a writable project and a named environment is added, show the link once. Reject invalid links and repeated type/name pairs.

**Exception or boundary.** Another project may reuse the pair. **Example.** PR001 already has Jira / Portal board.  PB011-AC-02

## PB011-BR-03   /   Team assignments

**Rule.** Allow one assignment per project and direct report. Store role, active flag and weekly hours of 0.00–168.00 with at most two decimal places. **Reason.** Avoid double-counting planned effort.

**When** the employee reports to the owner and the manager saves an assignment again, update the same row, including inactive status. Reject outsiders, blank roles and invalid hours.

**Exception or boundary.** Both endpoints are valid. Zero does not mean inactive. **Example.** E01 on PR001 changes from 30.00 to 12.50 h.  PB011-AC-03

## PB011-BR-04   /   Project tasks

**Rule.** Store a project-unique key, title, status, source and optional team assignee. Use To do, In progress or Done and Manual or Jira. **Reason.** Each piece of work needs one reference.

**When** an open project has a team and a manager adds a task, keep one key per project and require any named assignee to be on that team.

**Exception or boundary.** Unassigned is valid. Inactive member eligibility is unresolved. **Example.** PT-1 on PR001 may go to E01. E03 is outside the team.  PB011-AC-04

## PB011-BR-05   /   Manager list

**Rule.** List only the manager’s own projects with code, name, status, dates, active team size and all task counts. **Reason.** Avoid exposing another manager’s portfolio.

**When** M01 is signed in and Projects opens, show PR001, PR002 and PR004 once each, with counts independent of the number of joined rows.

**Exception or boundary.** An owner with no projects sees an empty list. **Example.** PR003 belongs only to M02.  PB011-AC-05

## PB011-BR-06   /   Create and edit

**Rule.** Allow creation and edits to name, description, dates and status. Keep the manager and code fixed. Preserve invalid input with field errors and no save. **Reason.** Protect identity and make correction easy.

**When** M01 has an editable record and a change is submitted, save valid changes only. Keep values and show the relevant error for invalid dates or a duplicate name.

**Exception or boundary.** Completed records follow AC09. **Example.** An end of 10 Dec before a 20 Dec start must fail.  PB011-AC-06

## PB011-BR-07   /   Detail page

**Rule.** Show Work environments, Team and Tasks, each with its own add form on writable projects. **Reason.** A manager should see the result beside the form.

**When** the owner opens a writable project and a section is empty or invalid, show a useful empty state or reopen that form with errors. Keep the other sections intact.

**Exception or boundary.** Hide all write controls after completion. **Example.** A duplicate Portal board keeps Add environment open.  PB011-AC-07

## PB011-BR-08   /   Weekly capacity

**Rule.** Sum active assignments across every non-completed project. Compare with the sum of scheduled hours. Warn after saving if above capacity or schedule unknown. Flag overload in Team. **Reason.** Highlight overload while preserving a manager’s decision.

**When** E02 has 24.00 h planned and 28.00 h scheduled and M01 assigns 8.00 more hours, save 32.00 h of total load and warn. At exactly 28.00 h show no overload.

**Exception or boundary.** A missing schedule gives an unknown warning. Inactive rows and completed projects contribute zero. **Example.** E01 has 36.00 h including Planned PR004.  PB011-AC-08

## PB011-BR-09   /   Completed records

**Rule.** Keep completed details visible. Remove write forms and refuse edit, add and import with a message and no change. Enforce these writes in the database too. **Reason.** Protect finished work.

**When** a saved project is Completed and a manager revisits an old form or attempts a write, show read-only feedback and preserve the record. Reject equivalent database writes.

**Exception or boundary.** No reopen operation is in scope. **Example.** PR004 still shows Team calendar after completion.  PB011-AC-09

## PB011-BR-10   /   Jira task load

**Rule.** Match local activity by project name ignoring case. Group by task ID, use the latest title, infer work from any activity or positive log, and assign only a team employee. **Reason.** Daily activity should not duplicate work.

**When** the sample activities are loaded and M01 loads PR001 twice, create seven tasks then zero. Set In progress for work, otherwise To do. Keep all existing keys unchanged.

**Exception or boundary.** An off-team employee leaves the task unassigned. A manual key wins. **Example.** JT01 spans two dates. JT05 remains To do.  PB011-AC-10

## PB011-BR-11   /   Employee view

**Rule.** Show only active assignments with role, hours, links and tasks assigned to the viewer. **Reason.** Limit each person’s view to relevant work.

**When** E01 has two active assignments and My Projects opens, show PR001 and PR004 with personal details. Hide other employees’ tasks and unassigned work.

**Exception or boundary.** An inactive assignment disappears even if tasks remain. **Example.** Clean E02 sees only PR002.  PB011-AC-11

## PB011-BR-12   /   Access decisions

**Rule.** Require sign-in and the correct role. Check ownership on every project read and write. **Reason.** Links and forms must apply the same privacy rules.

**When** the caller lacks the correct role or ownership and a project URL is requested, redirect signed-out users to sign-in. Give a wrong role plain 403 Access denied. Give unknown and foreign IDs the same 403 page. Save nothing.

**Exception or boundary.** An assigned employee still cannot use manager routes. **Example.** M02 gets the same denial for PR001 and PR999.  PB011-AC-12

## PB011-BR-13   /   Demo records

**Rule.** Load PR001 Portal, PR002 Mobile, PR003 Analytics and PR004 Internal with four assignments and eight environments. Preserve existing edits on repeat. **Reason.** Give demos a repeatable baseline.

**When** an empty migrated sandbox is available and load_demo_data runs twice, create 16 project-related rows then zero. Keep the original five accounts and four sheets on repeat.

**Exception or boundary.** Jira rows and schedules use load_pb02_data separately. **Example.** Re-running retains edited E01 hours.  PB011-AC-13

## PB011-BR-14   /   Safe submissions

**Rule.** Require POST and a valid CSRF token for section writes and Jira loading. Prevent caching private project pages. **Reason.** Avoid unintended changes or stale private screens.

**When** a user is signed in and a section action receives GET or a POST missing the token, return 405 or 403 respectively and persist nothing. Return private pages with no-cache controls.

**Exception or boundary.** GET remains appropriate for viewing forms. **Example.** A GET to PR001/team/ cannot add E02.  PB011-AC-14

## PB011-BR-15   /   Readable feedback

**Rule.** Make labels, messages and actions usable by keyboard at 375 and 1366 px. Make feedback visible after navigation and match instructions to available actions. **Reason.** A manager may otherwise miss overload or try a locked action.

**When** the page is narrow or has scrolled to a section and a form is submitted or a completed project has no tasks, show usable fields and immediate feedback without horizontal page overflow. Offer only available actions.

**Exception or boundary.** No task creation hint on a completed project. **Example.** A warning should be visible after saving E02.  PB011-AC-15

## PB011-BR-16   /   Isolation and regression

**Rule.** Keep project planning separate from recorded time. Preserve previous sign-in, suggestion and entry behaviour. **Reason.** Planning hours must never change payroll evidence.

**When** a timesheet already exists and a project assignment or Jira task is saved, leave the sheet, its totals and previous access rules intact.

**Exception or boundary.** An employee may still record work separately through the existing timesheet workflow. **Example.** TS01 stays at 6.00 h in a clean demo.  PB011-AC-16
