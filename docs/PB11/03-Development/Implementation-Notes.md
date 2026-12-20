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

- **Jira matching.** `matching_jira_work` needs the same project ID and the same name. The name comparison uses `project_name_key`, so capital letters and Unicode forms do not matter. Work without a project ID stays unmatched. The rename warning uses the same filter. The tests are in `test_pb11_name_reuse.py` and `test_sprint1_jira_matching.py`.
- **Capacity.** Weekly capacity is the sum of `EmployeeWorkingHours`. Planned load counts active assignments on projects that are not completed. A missing schedule is unknown capacity, never zero. The warning never blocks the save.
- **Completed projects.** The view refuses first. The model and the SQLite guards repeat the rule for admin, scripts and races, for updates, inserts and (since 0009) deletes. In the admin a completed project and its items are view-only. There is no reopen path.
- **Jira load.** Existing task keys are skipped, never overwritten. A manual task with the same key wins. The assignee is set only when the Jira employee is active on the team.

## Reassessment fixes (18 December 2026)

An independent reassessment found seven defects (N01 to N07). All are fixed on `fix/pb11-reassessment`. Tests are in `portal/test_pb11_fixes.py` (20 tests).

| ID | Problem | Fix |
| --- | --- | --- |
| N01 | Two saves at the same moment gave HTTP 500 "database is locked" and lost one save. A SQLite transaction that reads first cannot wait for another writer. | `projects.write_lock()` makes every PB-11 write transaction take the write lock first, so a second request waits. If the database stays busy, the page shows `PROJECT_BUSY`, keeps the input and saves nothing. |
| N02 | The admin could delete a completed project and everything in it. | SQLite delete guards in 0009. In the admin a completed project and its items are view-only, and the PB-11 admins have no bulk delete. |
| N03 | An employee moved to another manager stayed active on the old manager's projects, and nobody could remove them. | `pb11_member_moved` marks those assignments inactive. A former report can be marked inactive but never kept or made active. The employee admin says which assignments ended. |
| N04 | Deleting an assignment left that employee's tasks assigned to someone off the team, and the tasks could no longer be saved. | `pb11_member_removed` clears the assignee. The admin delete page lists the tasks that become unassigned. |
| N05 | A valid `HTTPS://` link was refused with a database constraint message. | `WorkEnvironment.clean` stores the scheme in lower case. |
| N06 | At 320 to 360 px the over-capacity hours broke into one character per line. | The hours and badge share a `.load-line` group that wraps between words. |
| N07 | Renaming a project could silently stop Jira task imports. | `renamed_activity_warning` warns only when the old name matched eligible Jira work. The rename is allowed. |

## Sprint 1 review (20 December 2026)

| Problem | Why it happened | Correction |
| --- | --- | --- |
| A manager could give a new task to an inactive member, and Load Jira tasks did the same. The employee could not open the project, so nobody saw the task | The form, the model, the loader and the database only asked “is there an assignment?”, not “is it active?” | All four now ask for an active assignment. Migration 0015 changes the two database rules. Earlier tasks stay as they are |
| After a project was renamed and another project took the old name, Load Jira tasks could copy old tasks into the new project | Records without a project ID were matched by name only, with some extra checks that did not cover every case | The project ID and the name must both match. The extra checks were removed, so the code is shorter |
| `INSERT OR REPLACE` on a completed project, typed directly into the database, could open it again | SQLite skips delete rules while it replaces a row | `PRAGMA recursive_triggers = ON` in `config/settings.py` |

An open question for the BA: should Load Jira tasks still find the work after a rename? The project ID alone would be enough for that. Today the name must match as well, because AC10 says so.

## Maintenance

Run `python manage.py test portal.test_pb11_models portal.test_pb11_access portal.test_pb11_views portal.test_pb11_fixes portal.test_pb11_name_reuse portal.test_sprint1_inactive_members portal.test_sprint1_jira_matching`, then the full suite. Any new PB-11 write should start its transaction with `write_lock()`. New tables avoid SQLite table rebuilds. If a later migration changes PB-11 constraints, suspend and recreate the PB-11 guards the same way 0005 does for PB-02.

`test_pb03_data.StorageMigrationTests` moved the test database back to 0005 and left it there, so any later migration broke the following `TransactionTestCase` classes. It now restores the latest migration in a cleanup. Its assertions are unchanged.
