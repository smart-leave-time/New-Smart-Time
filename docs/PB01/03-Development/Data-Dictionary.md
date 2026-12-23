# Physical data dictionary and ER diagram

Verified against `portal/models.py`, `portal/migrations/0001_initial.py`, `0002_sqlite_integrity.py` and SQLite table metadata at `7a9aa76`. These are all 15 physical fields of the three portal tables. `Profile` is abstract and contributes `user` to both concrete profiles. `TimesheetStatus` supplies choices. Neither has a table. Django owns `auth_user` and the framework tables.

## Relationships

```mermaid
erDiagram
    auth_user ||--o| portal_managerprofile : "user_id"
    auth_user ||--o| portal_employeeprofile : "user_id"
    portal_managerprofile ||--o{ portal_employeeprofile : "manager_id"
    portal_employeeprofile ||--o{ portal_timesheet : "employee_id"
```

The two user links are mutually exclusive. A user may have no profile, for example an administrator. Exactly one is required for portal sign-in. One manager can supervise zero or more employees. Each employee needs one manager. An employee may have zero or more sheets. Every sheet has one owner. Each foreign key below targets the other table's **id**.

**Reading the tables.** PK means primary key. FK means foreign key. All columns are NOT NULL. A dash means no declared value or no applicable limit. Defaults describe Django behaviour. SQLite reports no explicit column DEFAULT for any of these fields. Integer primary keys are generated automatically. Django validates character lengths even though SQLite does not enforce a varchar length by itself.

## ManagerProfile / portal_managerprofile

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal manager row identifier |
| manager_id -> manager_id | CharField / varchar(32) | 32 | No | - | No | Yes | - | Required manager code such as M01 |
| user -> user_id | OneToOneField / INTEGER | - | No | auth_user | No | Yes | - | Individual account, CASCADE, cannot also be an employee |

## EmployeeProfile / portal_employeeprofile

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal employee row identifier |
| employee_id -> employee_id | CharField / varchar(32) | 32 | No | - | No | Yes | - | Required employee code such as E01 |
| user -> user_id | OneToOneField / INTEGER | - | No | auth_user | No | Yes | - | Individual account, CASCADE, cannot also be a manager |
| manager -> manager_id | ForeignKey / bigint | - | No | portal_managerprofile | No | No | - | Required reporting line, PROTECT, reverse name employees |

## Timesheet / portal_timesheet

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal sheet row identifier |
| timesheet_id -> timesheet_id | CharField / varchar(32) | 32 | No | - | No | Yes | - | Required public reference used in detail URLs |
| employee -> employee_id | ForeignKey / bigint | - | No | portal_employeeprofile | No | With week_start | - | Owner, PROTECT, reverse name timesheets |
| week_start -> week_start | DateField / date | - | No | - | No | With employee | - | Monday starting the working week |
| total_hours -> total_hours | DecimalField / decimal | 5 digits, 2 decimal places | No | - | No | No | - | Weekly hours from 0 through 168 inclusive |
| status -> status | CharField / varchar(16) | 16 | No | - | No | No | draft | Required workflow label from the four choices below |
| created_at -> created_at | DateTimeField / datetime | - | No | - | No | No | auto_now_add | Creation time on first save |
| updated_at -> updated_at | DateTimeField / datetime | - | No | - | No | No | auto_now | Updated on normal model save |

**Common viva trap.** `EmployeeProfile.employee_id` is text such as E01. `Timesheet.employee_id` stores the numeric employee primary key. Likewise `EmployeeProfile.manager_id` is numeric while `ManagerProfile.manager_id` is text. `week_end` is calculated in Python. The workbook's team and employee type columns are not stored.

## Integrity and migrations

- `0001_initial` depends on Django's user model. It creates the three tables. `unique_employee_week` prevents two rows per employee and Monday. `week_starts_monday` checks the weekday. `valid_week_hours` enforces the inclusive range. `valid_status` allows `draft` (Draft), `pending_review` (Pending review), `approved` (Approved) and `rejected` (Rejected).
- `Profile.save()` and `Timesheet.save()` call `full_clean()`. `Profile.clean()` checks for the opposite role. MinValueValidator and MaxValueValidator check hours. No specific M, E or TS prefix format is required by these models.
- `0002_sqlite_integrity` runs `check_existing_rows` before installing six triggers. `guards` generates an insert and a relevant-column update trigger for each profile user link and for hours precision. These also protect writes that skip model validation.
- Django CASCADE follows a deleted user to its profile. PROTECT can block deletion of a manager with reports or an employee with sheets. These are ORM deletion policies. User accounts, sessions and permissions are managed by Django.

## SignInAttempt / portal_signinattempt (Sprint 1 fix, added December 2026, migration 0019)

The statement at the top that the dictionary covers three tables describes the baseline before this fix. Migration `0019_sign_in_attempts` adds one more table. It has no foreign key. `user_key` is plain text so that an ID that does not exist can be counted too.

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal row identifier |
| user_key -> user_key | CharField / varchar(150) | 150 | No | - | No | Yes | - | The typed user ID, stripped and lower-cased |
| tries -> tries | PositiveSmallIntegerField / smallint | - | No | - | No | No | - | Tries since the count started, 1 to 5 |
| last_try_at -> last_try_at | DateTimeField / datetime | - | No | - | No | No | - | Time of the newest recorded try |
| locked_until -> locked_until | DateTimeField / datetime | - | No | - | Yes | No | - | Set when `tries` reaches 5. Empty before |

Two check constraints protect the rows: `sign_in_tries_1_to_5` and `sign_in_lock_only_at_five_tries` (a lock exists exactly when `tries` is 5). Rows are short-lived. They are deleted after a successful sign-in, when a lock ends, and 15 minutes after the last try of an unlocked ID.
