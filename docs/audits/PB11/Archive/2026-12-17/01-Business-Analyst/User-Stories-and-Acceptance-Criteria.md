# User stories and acceptance criteria

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Business Analyst / Warun · v1.0 · 17 December 2026 · AI draft pending role review

> Use docs/PB11/01-Requirements/Requirements.md dated 16 December 2026 as the working feature baseline. AC1–AC13 keep their numbers below. The three extra quality criteria are proposals for review.

### PB011-US-01   /   Manager

As a manager, I want to set up projects, tools, people and tasks so that my team knows what to work on and I can see planned load.

### PB011-US-02   /   Employee

As an employee, I want to see my assigned projects, hours, tools and tasks so that I can find my work without seeing another person’s task list.

### PB011-US-03   /   Demo operator

As a demonstration operator, I want repeatable fictional records so that the team can verify the same example safely.

## Reading the scenarios

US-01 covers AC-01 to AC-10. US-02 covers AC-11. Both portal roles share AC-12 and the quality checks. US-03 covers AC-13. The traceability matrix splits compound criteria into individual tests. All outcomes here are expectations.

### PB011-AC-01   /   PB011-FR-01   /   Project identity

**Given** a manager supplies a new name and dates, **when** the project is saved, **then** issue the next code and preserve all fields. Reject case duplicates, missing names and an end before start. An equal end date or no end date is valid.

### PB011-AC-02   /   PB011-FR-02   /   Work environments

**Given** the manager opens a writable project, **when** a named environment is added, **then** show the link once. Reject invalid links and repeated type/name pairs. Another project may reuse the pair.

### PB011-AC-03   /   PB011-FR-03   /   Team assignments

**Given** the employee reports to the owner, **when** the manager saves an assignment again, **then** update the same row, including inactive status. Reject outsiders, blank roles and invalid hours. Both endpoints are valid. Zero does not mean inactive.

## Acceptance scenarios

### PB011-AC-04   /   PB011-FR-04   /   Project tasks

**Given** an open project has a team, **when** a manager adds a task, **then** keep one key per project and require any named assignee to be on that team. Unassigned is valid. Inactive member eligibility is unresolved.

### PB011-AC-05   /   PB011-FR-05   /   Manager list

**Given** M01 is signed in, **when** Projects opens, **then** show PR001, PR002 and PR004 once each, with counts independent of the number of joined rows. An owner with no projects sees an empty list.

### PB011-AC-06   /   PB011-FR-06   /   Create and edit

**Given** M01 has an editable record, **when** a change is submitted, **then** save valid changes only. Keep values and show the relevant error for invalid dates or a duplicate name. Completed records follow AC09.

### PB011-AC-07   /   PB011-FR-07   /   Detail page

**Given** the owner opens a writable project, **when** a section is empty or invalid, **then** show a useful empty state or reopen that form with errors. Keep the other sections intact. Hide all write controls after completion.

### PB011-AC-08   /   PB011-FR-08   /   Weekly capacity

**Given** E02 has 24.00 h planned and 28.00 h scheduled, **when** M01 assigns 8.00 more hours, **then** save 32.00 h of total load and warn. At exactly 28.00 h show no overload. A missing schedule gives an unknown warning. Inactive rows and completed projects contribute zero.

### PB011-AC-09   /   PB011-FR-09   /   Completed records

**Given** a saved project is Completed, **when** a manager revisits an old form or attempts a write, **then** show read-only feedback and preserve the record. Reject equivalent database writes. No reopen operation is in scope.

## Acceptance scenarios

### PB011-AC-10   /   PB011-FR-10   /   Jira task load

**Given** the sample activities are loaded, **when** M01 loads PR001 twice, **then** create seven tasks then zero. Set In progress for work, otherwise To do. Keep all existing keys unchanged. An off-team employee leaves the task unassigned. A manual key wins.

### PB011-AC-11   /   PB011-FR-11   /   Employee view

**Given** E01 has two active assignments, **when** My Projects opens, **then** show PR001 and PR004 with personal details. Hide other employees’ tasks and unassigned work. An inactive assignment disappears even if tasks remain.

### PB011-AC-12   /   PB011-FR-12   /   Access decisions

**Given** the caller lacks the correct role or ownership, **when** a project URL is requested, **then** redirect signed-out users to sign-in. Give a wrong role plain 403 Access denied. Give unknown and foreign IDs the same 403 page. Save nothing. An assigned employee still cannot use manager routes.

### PB011-AC-13   /   PB011-FR-13   /   Demo records

**Given** an empty migrated sandbox is available, **when** load_demo_data runs twice, **then** create 16 project-related rows then zero. Keep the original five accounts and four sheets on repeat. Jira rows and schedules use load_pb02_data separately.

## Proposed quality scenarios

### PB011-AC-14   /   PB011-NFR-01   /   Safe submissions

**Given** a user is signed in, **when** a section action receives GET or a POST missing the token, **then** return 405 or 403 respectively and persist nothing. Return private pages with no-cache controls. GET remains appropriate for viewing forms.

### PB011-AC-15   /   PB011-NFR-02   /   Readable feedback

**Given** the page is narrow or has scrolled to a section, **when** a form is submitted or a completed project has no tasks, **then** show usable fields and immediate feedback without horizontal page overflow. Offer only available actions. No task creation hint on a completed project.

### PB011-AC-16   /   PB011-NFR-03   /   Isolation and regression

**Given** a timesheet already exists, **when** a project assignment or Jira task is saved, **then** leave the sheet, its totals and previous access rules intact. An employee may still record work separately through the existing timesheet workflow.
