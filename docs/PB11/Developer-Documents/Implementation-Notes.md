# PB-11 implementation notes

PB-11 adds project setup next to the PB-01 to PB-03 timesheet code. No earlier model, view or migration changes behaviour. One earlier test gained a cleanup line (see the end of this page).

| File in portal | What to inspect |
| --- | --- |
| models.py | `ProjectStatus`, `Project`, `EnvironmentType`, `WorkEnvironment`, `ProjectAssignment`, `TaskStatus`, `TaskSource`, `ProjectTask`. All extend `ValidatedRecord`. `validate_open_project` reads the saved status so a cached copy cannot write to a completed project. |
| migrations/0006_pb11_projects.py | Four tables, their constraints and SQLite guards: completed projects are read-only, an assignment must use the project manager's direct report, a task assignee must be on the team. Reuses the frozen `guard` helper from 0004. |
| permissions.py | `visible_projects(user)`: a manager sees projects they manage, an employee sees projects with an active assignment. `managed_project(user, project_id)` returns a project only to its own manager, so a missing and a forbidden ID look the same. |
| projects.py | `next_project_id`, `capacity_status`, `capacity_warning`, `save_assignment` (add or update) and `load_jira_tasks` (one task per new Jira ID, inside one transaction). |
| forms.py | `ProjectForm` checks the case-insensitive name and the date order on the field. `EnvironmentForm` and `TaskForm` check duplicates within the project. `AssignmentForm` offers only the manager's direct reports. Each section form has its own prefix so the three forms can share one page. |
| views.py | `role_required` gives the PB-01 `Access denied.` response for a wrong role. `project_list`, `project_create`, `project_edit`, `project_detail`, `project_add` (one POST view for the three sections), `project_load_jira` and `my_projects`. Invalid section forms re-render the detail page with the bound form open. Successful writes redirect with a message. |
| urls.py | `/manager/projects/…` for managers and `/employee/projects/` for employees. |
| templates/portal | `projects.html`, `project_form.html`, `project_detail.html`, `project_add_form.html`, `my_projects.html` and `messages.html`. `workspace.html` adds the Projects / My Projects link. `access_denied.html` accepts an optional `denied_message` and keeps the PB-01 text by default. |
| static/portal/portal.css | A `PB-11 projects` block of badges, sections and forms that reuses the existing colour tokens. |
| management/commands/load_demo_data.py | `load_projects` adds PR001 to PR004, their assignments and environments with `get_or_create`. The PB-01 count line is unchanged and a second line reports PB-11 records. |
| admin.py | All four models are registered. A project's ID and manager are read-only after creation. |

## Rules worth remembering

- **Name matching.** The project name is the link to Calendar and Jira. Names are unique ignoring case and Jira matching uses `iexact`.
- **Capacity.** Weekly capacity is the sum of `EmployeeWorkingHours`. Planned load counts active assignments on projects that are not completed. A missing schedule is unknown capacity, never zero. The warning never blocks the save.
- **Completed projects.** The view refuses first. The model and the SQLite guard repeat the rule for admin, scripts and races. There is no reopen path.
- **Jira load.** Existing task keys are skipped, never overwritten. A manual task with the same key wins. The assignee is set only when the Jira employee is on the team.

## Maintenance

Run `python manage.py test portal.test_pb11_models portal.test_pb11_access portal.test_pb11_views`, then the full suite. New tables avoid SQLite table rebuilds. If a later migration changes PB-11 constraints, suspend and recreate the PB-11 guards the same way 0005 does for PB-02.

`test_pb03_data.StorageMigrationTests` moved the test database back to 0005 and left it there, so any later migration broke the following `TransactionTestCase` classes. It now restores the latest migration in a cleanup. Its assertions are unchanged.
