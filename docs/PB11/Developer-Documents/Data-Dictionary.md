# PB-11 data dictionary

PB-11 adds four tables. Earlier tables are unchanged. See the [PB-03 data dictionary](../../PB03/Developer-Documents/Data-Dictionary.md) for them.

| Model | Actual SQLite columns |
| --- | --- |
| Project | id, project_id, name, description, start_date, end_date, status, created_at, updated_at, manager_id |
| WorkEnvironment | id, environment_type, name, url, project_id |
| ProjectAssignment | id, role, planned_hours, is_active, assigned_at, employee_id, project_id |
| ProjectTask | id, task_key, title, status, source, created_at, assignee_id, project_id |

### Project

| Field | Django type | Purpose |
| --- | --- | --- |
| `project_id` | CharField(16), unique | Public code such as PR001. Generated as the next PR number. Cannot change. |
| `name` | CharField(100) | Same text as `project_name` in Calendar and Jira. Unique ignoring case (`unique_project_name` on `Lower(name)`). |
| `description` | TextField, blank | Optional summary. |
| `manager` | ForeignKey ManagerProfile, PROTECT | Owner of the project. Cannot change. |
| `start_date` | DateField | Required. |
| `end_date` | DateField, null | Optional. `project_dates_in_order` requires it on or after the start date. |
| `status` | CharField(12), `ProjectStatus` | planned, active, on_hold, completed. Default planned. Completed is final. |
| `created_at`, `updated_at` | DateTimeField | Set automatically. |

### WorkEnvironment

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Owning project. |
| `environment_type` | CharField(12), `EnvironmentType` | jira, github, calendar, tests (Test runner), other. |
| `name` | CharField(100) | Label shown to users. Unique per project and type (`unique_project_environment`). |
| `url` | URLField(300) | http or https only (`environment_web_link`). |

### ProjectAssignment

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Project the employee works on. |
| `employee` | ForeignKey EmployeeProfile, PROTECT | Must report to the project's manager (model check and `pb11_member_*` guards). One row per project and employee (`unique_project_member`). |
| `role` | CharField(100) | For example Developer or Tester. Required. |
| `planned_hours` | DecimalField(5, 2) | Planned hours per week, 0.00 to 168.00, two decimals (`valid_planned_hours`). |
| `is_active` | BooleanField | Inactive rows are hidden from the employee and excluded from capacity. |
| `assigned_at` | DateTimeField | Set automatically. |

### ProjectTask

| Field | Django type | Purpose |
| --- | --- | --- |
| `project` | ForeignKey Project, CASCADE | Owning project. |
| `task_key` | CharField(64) | Jira task ID or manual key. Unique per project (`unique_project_task`). |
| `title` | CharField(200) | Required. For Jira, the title of the latest activity. |
| `status` | CharField(12), `TaskStatus` | to_do, in_progress, done. |
| `source` | CharField(8), `TaskSource` | manual or jira. |
| `assignee` | ForeignKey EmployeeProfile, PROTECT, null | Must have an assignment on the project (`pb11_assignee_*` guards). |
| `created_at` | DateTimeField | Set automatically. |

### SQLite guards in 0006

| Trigger | Blocks |
| --- | --- |
| `pb11_project_update` | Any update to a completed project. |
| `pb11_workenvironment_insert/update`, `pb11_projectassignment_insert/update`, `pb11_projecttask_insert/update` | Writes to items of a completed project. |
| `pb11_member_insert/update` | An assignment whose employee does not report to the project manager. |
| `pb11_assignee_insert/update` | A task assignee who is not on the project team. |
