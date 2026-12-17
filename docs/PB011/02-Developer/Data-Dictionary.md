# Data dictionary

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> Each section names a SQLite table. Field labels show the physical column followed by the Django field when different. Examples come from the existing database, read without modification. Times are stored under UTC settings.

## Project   /   portal_project

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| project_id | Char (16) | Required<br>no default | Public code, generated in the manager view ·  unique | PR001 |
| name | Char (100) | Required<br>no default | Project name for matching | Portal |
| description | Text | Optional<br>empty string | Free-text summary | Employee self-service portal. |
| manager_id<br>(manager) | ForeignKey to ManagerProfile | Required<br>no default | Owning manager · FK / PROTECT | 1 |
| start_date | Date | Required<br>no default | First project day | 2026-12-01 |
| end_date | Date | Optional<br>NULL | Last day or open-ended | 2027-03-31 |
| status | Char (12) | Required<br>planned | Lifecycle state | active |
| created_at | DateTime | Generated<br>automatic | Creation time | 2026-12-16 13:29:10.784297 |
| updated_at | DateTime | Generated<br>automatic | Most recent model save | 2026-12-16 13:29:10.784314 |

Global unique public code and Lower(name) index. Name requires non-space text. End ≥ start or absent. Status is planned, active, on_hold or completed.

The manager form generates the code and sets the manager. Required refers to the model value. Optional description allows a blank string. A nullable end date can store SQL NULL.

## WorkEnvironment   /   portal_workenvironment

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| project_id<br>(project) | ForeignKey to Project | Required<br>no default | Parent project · FK / CASCADE | 1 |
| environment_type | Char (12) | Required<br>no default | Tool category | jira |
| name | Char (100) | Required<br>no default | Link label | Portal board |
| url | Char (300) | Required<br>no default | Web link | https://jira.example.com/projects/PORTAL |

Unique project + environment_type + name. Nonblank name, valid HTTP(S) link. Types are jira, github, calendar, tests or other.

URLField is stored as text. The database checks the prefix. The server validates the URL. All children reference the numeric Project.id.

## ProjectAssignment   /   portal_projectassignment

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| project_id<br>(project) | ForeignKey to Project | Required<br>no default | Parent project · FK / CASCADE | 1 |
| employee_id<br>(employee) | ForeignKey to EmployeeProfile | Required<br>no default | Assigned employee · FK / PROTECT | 1 |
| role | Char (100) | Required<br>no default | Employee responsibility | Developer |
| planned_hours | Decimal (5,2) | Required<br>no default | Planned hours per week | 30.00 |
| is_active | Boolean | Required<br>True | Counts for load and employee visibility | 1 |
| assigned_at | DateTime | Generated<br>automatic | First assignment time | 2026-12-16 13:29:10.802822 |

Unique project + employee. Nonblank role and direct report. Hours from 0.00 to 168.00 in hundredths.

Decimal precision counts all digits, including those to the right of the decimal point. The range check limits the value further. The Boolean flag is stored as 1 or 0.

## ProjectTask   /   portal_projecttask

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| project_id<br>(project) | ForeignKey to Project | Required<br>no default | Parent project · FK / CASCADE | 1 |
| task_key | Char (64) | Required<br>no default | Manual key or Jira ID | JT01 |
| title | Char (200) | Required<br>no default | Task summary | Build sign-in form |
| status | Char (12) | Required<br>to_do | Lifecycle state | in_progress |
| source | Char (8) | Required<br>manual | Origin of task | jira |
| assignee_id<br>(assignee) | ForeignKey to EmployeeProfile | Optional<br>NULL | Optional team member · FK / PROTECT | 1 |
| created_at | DateTime | Generated<br>automatic | Creation time | 2026-12-16 13:33:40.247301 |

Unique project + task_key. Key and title require non-space text. Status is to_do, in_progress or done. Source is manual or jira. Optional assignee must be a member.

Example FK 1 points to an employee profile. Multiple activities can produce one task. A manual collision leaves the existing row unchanged.

## ManagerProfile   /   portal_managerprofile

Existing dependencies follow. They supply roles, reporting lines, capacity and activity. The built-in account table is outside the feature dictionary.

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| user_id<br>(user) | OneToOne to User | Required<br>no default | Django account · FK / CASCADE unique | 2 |
| manager_id | Char (32) | Required<br>no default | Public profile code ·  unique | M01 |

Unique manager code. One user per manager. An account may hold only one portal role.

## EmployeeProfile   /   portal_employeeprofile

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| user_id<br>(user) | OneToOne to User | Required<br>no default | Django account · FK / CASCADE unique | 4 |
| employee_id | Char (32) | Required<br>no default | Public profile code ·  unique | E01 |
| manager_id<br>(manager) | ForeignKey to ManagerProfile | Required<br>no default | Owning manager · FK / PROTECT | 1 |

Unique employee code. Each report has one manager. Profile user links are one-to-one.

## EmployeeWorkingHours   /   portal_employeeworkinghours

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| employee_id<br>(employee) | ForeignKey to EmployeeProfile | Required<br>no default | Related employee · FK / PROTECT | 1 |
| weekday | PositiveSmallInteger | Required<br>no default | Monday 0 to Sunday 6 | 0 |
| working_hours | Decimal (4,2) | Required<br>no default | Scheduled hours for day | 8.00 |

Unique employee and weekday pair. Weekday 0–6. Hours 0.00–24.00.

## JiraTaskActivity   /   portal_jirataskactivity

| Column | Django type | Presence and default | Meaning and keys | Example |
| --- | --- | --- | --- | --- |
| id | BigAuto | Generated<br>automatic | Internal row identifier · PK | 1 |
| task_id | Char (64) | Required<br>no default | Jira task identifier | JT01 |
| employee_id<br>(employee) | ForeignKey to EmployeeProfile | Required<br>no default | Related employee · FK / PROTECT | 1 |
| activity_date | Date | Required<br>no default | Activity day | 2026-12-07 |
| task_title | Char (200) | Required<br>no default | Imported work summary | Build sign-in form |
| project_name | Char (100) | Required<br>no default | Text used for name matching | Portal |
| has_activity | Boolean | Required<br>no default | Recorded activity flag | 1 |
| logged_hours | Decimal (4,2) | Optional<br>NULL | Daily Jira worklog | 3.00 |

Unique employee, task and activity date. Hours 0.00–24.00 or unknown. Project name has no foreign key.
