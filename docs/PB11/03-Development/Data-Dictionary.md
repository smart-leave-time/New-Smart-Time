# PB-11 data dictionary

PB-11 adds four tables. Earlier tables are unchanged. See the [PB-03 data dictionary](../../PB03/03-Development/Data-Dictionary.md) for them.

| Model | Actual SQLite columns |
| --- | --- |
| Project | id, project_id, client, project_type, estimated_hours, name, description, start_date, end_date, status, created_at, updated_at, manager_id |
| WorkEnvironment | id, environment_type, name, url, project_id |
| ProjectAssignment | id, role, planned_hours, is_active, assigned_at, employee_id, project_id |
| ProjectTask | id, task_key, title, status, source, created_at, assignee_id, project_id |

### Project

| Field | Django type | Purpose |
| --- | --- | --- |
| `project_id` | CharField(16), unique | Public code such as PR001. The manager can supply a code at creation. A blank code generates the next PR number. The code stays fixed. |
| `client` | CharField(120), optional | Client name. |
| `project_type` | CharField(80), optional | Type of project. |
| `estimated_hours` | DecimalField(10, 2), optional | Nonnegative estimate for the whole project. Blank means unknown. Zero is a recorded estimate. |
| `name` | CharField(100) | Load Jira tasks needs the same project ID and the same name. PB12 needs the project ID for calendar and Jira activity. Unique ignoring case (`unique_project_name` on `Lower(name)`). |
| `description` | TextField, blank | Optional summary. |
| `manager` | ForeignKey ManagerProfile, PROTECT | Owner of the project. Cannot change. |
| `start_date` | DateField | Required. |
| `end_date` | DateField, null | Optional. `project_dates_in_order` requires it on or after the start date. |
| `status` | CharField(12), `ProjectStatus` | planned, active, on_hold, completed. Default planned. Completed is final. |
| `created_at`, `updated_at` | DateTimeField | Set automatically. |

Migration 0010 added the three optional fields. The manager sees **Delayed** when the end date is before today in Sri Lanka and the saved status is not Completed. This label is calculated and has no database column.

### WorkEnvironment

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Owning project. |
| `environment_type` | CharField(12), `EnvironmentType` | jira, github, calendar, tests (Test runner), other. |
| `name` | CharField(100) | Label shown to users. Unique per project and type (`unique_project_environment`). |
| `url` | URLField(300) | http or https only (`environment_web_link`). An upper-case scheme such as `HTTPS://` is stored in lower case. |

### ProjectAssignment

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Project the employee works on. |
| `employee` | ForeignKey EmployeeProfile, PROTECT | Must report to the project's manager (model check and `pb11_member_*` guards). One row per project and employee (`unique_project_member`). |
| `role` | CharField(100) | For example Developer or Tester. Required. |
| `planned_hours` | DecimalField(5, 2) | Planned hours per week, 0.00 to 168.00, two decimals (`valid_planned_hours`). |
| `is_active` | BooleanField | Inactive rows are hidden from the employee, excluded from capacity and receive no new tasks. When an employee moves to another manager, their active rows on the old manager's open projects become inactive (`pb11_member_moved`). |
| `assigned_at` | DateTimeField | Set automatically. |

### ProjectTask

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Owning project. |
| `task_key` | CharField(64) | Jira task ID or manual key. Unique per project (`unique_project_task`). |
| `title` | CharField(200) | Required. For Jira, the title of the latest activity. |
| `status` | CharField(12), `TaskStatus` | to_do, in_progress, done. |
| `source` | CharField(8), `TaskSource` | manual or jira. |
| `assignee` | ForeignKey EmployeeProfile, PROTECT, null | Must be active on the project when they receive the task (`pb11_assignee_*` guards). A member who becomes inactive later keeps the task. Deleting that assignment clears the assignee (`pb11_member_removed`). |
| `created_at` | DateTimeField | Set automatically. |

### SQLite guards in 0006

| Trigger | Blocks |
| --- | --- |
| `pb11_project_update` | Any update to a completed project. |
| `pb11_workenvironment_insert/update`, `pb11_projectassignment_insert/update`, `pb11_projecttask_insert/update` | Writes to items of a completed project. |
| `pb11_member_insert/update` | An assignment whose employee does not report to the project manager. Since 0009 the update guard lets a former report's row be marked inactive. |
| `pb11_assignee_insert/update` | A task assignee who is not on the project team. Made stricter by 0015, see below. |

### SQLite guards in 0009 (reassessment fixes)

| Trigger | Effect |
| --- | --- |
| `pb11_project_delete` | Blocks deleting a completed project. |
| `pb11_workenvironment_delete`, `pb11_projectassignment_delete`, `pb11_projecttask_delete` | Block deleting the items of a completed project. |
| `pb11_member_update` (replaced) | Blocks keeping, making or moving an assignment of an employee who does not report to the project manager. Marking it inactive is allowed. |
| `pb11_member_moved` | After an employee's manager changes, marks their active assignments on other managers' open projects inactive. Completed projects are history and stay unchanged. |
| `pb11_member_removed` | After an assignment is deleted, clears that employee as assignee of the project's tasks. |

0009 adds triggers only. It changes no rows when applied, and reversing it restores the 0006 member guard exactly.

### SQLite guards in 0015 (Sprint 1 review)

| Trigger | Effect |
| --- | --- |
| `pb11_assignee_insert` (replaced) | Blocks a new task for somebody who is not an **active** member of the project. |
| `pb11_assignee_update` (replaced) | Blocks giving an existing task to somebody who is not active. A task that keeps its project and its assignee can still be updated, for example from To do to Done. |

0015 replaces these two triggers only. No table and no row changes. Reversing it restores the two 0006 triggers exactly.
