# Physical data dictionary and ER diagram

Updated on 20 December 2026 for migration `0017_pb01_leave_data` (Sprint 2 branch, provisional, see [Stored leave data](../01-Requirements/Requirements.md#stored-leave-data-sprint-2-provisional)). The first version described `0001_initial` and `0002_sqlite_integrity` at `7a9aa76`. These are the fields that PB-01 owns: three tables from the first version and two tables for leave data. `portal_timesheet` also has `opening_hours`, see the [PB-03 dictionary](../../PB03/03-Development/Data-Dictionary.md). The daily hours are in `portal_employeeworkinghours`, described there as well. `Profile` is abstract and contributes `user` to both concrete profiles. `TimesheetStatus` supplies choices. Neither has a table. Django owns `auth_user` and the framework tables.

## Relationships

```mermaid
erDiagram
    auth_user ||--o| portal_managerprofile : "user_id"
    auth_user ||--o| portal_employeeprofile : "user_id"
    portal_managerprofile ||--o{ portal_employeeprofile : "manager_id"
    portal_employeeprofile ||--o{ portal_timesheet : "employee_id"
    portal_employeeprofile ||--o{ portal_employeeworkinghours : "employee_id"
    portal_employeeprofile {
        varchar employee_id UK
        varchar employee_type "may be empty"
        decimal leave_balance "days, may be empty"
    }
    portal_leaverule {
        varchar rule_id UK
        varchar employee_type
        varchar name
        decimal value
        varchar unit
        bool is_confirmed
    }
    portal_holiday {
        varchar holiday_id UK
        date holiday_date UK
        varchar name
        bool is_confirmed
    }
```

`portal_leaverule` and `portal_holiday` have no foreign key. A rule belongs to a job type, not to one person, and a holiday is for everybody.

The two user links are mutually exclusive. A user may have no profile, for example an administrator. Exactly one is required for portal sign-in. One manager can supervise zero or more employees. Each employee needs one manager. An employee may have zero or more sheets. Every sheet has one owner. Each foreign key below targets the other table's **id**.

**Reading the tables.** PK means primary key. FK means foreign key. All columns are NOT NULL unless the table says otherwise. A dash means no declared value or no applicable limit. Defaults describe Django behaviour. SQLite reports no explicit column DEFAULT for any of these fields. Integer primary keys are generated automatically. Django validates character lengths even though SQLite does not enforce a varchar length by itself.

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
| employee_type -> employee_type | CharField / varchar(16) | 16 | No | - | Yes | No | - | Job type: `permanent`, `consultant`, `project_based` or `other`. Empty means not known yet |
| leave_balance -> leave_balance | DecimalField / decimal | 5 digits, 2 decimal places | No | - | Yes | No | - | Leave days the employee still has, 0 or more. Empty means not known yet |

Why are these two columns nullable? Old employees have no value, and a guess such as 0 days would be wrong. There is also a technical reason. SQLite can add an empty column directly. For a required column Django would rebuild the table, and the table would lose its triggers.

## LeaveRule / portal_leaverule

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal row identifier |
| rule_id -> rule_id | CharField / varchar(16) | 16 | No | - | No | Yes | - | Code such as R01 |
| employee_type -> employee_type | CharField / varchar(16) | 16 | No | - | No | With name | - | The job type the rule is for |
| name -> name | CharField / varchar(100) | 100 | No | - | No | With employee_type | - | For example “Maximum leave per request” |
| value -> value | DecimalField / decimal | 5 digits, 2 decimal places | No | - | No | No | - | 0 or more |
| unit -> unit | CharField / varchar(32) | 32 | No | - | No | No | - | For example “working days” |
| is_confirmed -> is_confirmed | BooleanField / bool | - | No | - | No | No | False | True only after the stakeholder has confirmed the rule as policy |

## Holiday / portal_holiday

| Field -> column | Django / SQLite | Max | PK | FK target | Null | Unique | Default | Validation and purpose |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id -> id | BigAutoField / INTEGER | - | Yes | - | No | Yes | Auto | Internal row identifier |
| holiday_id -> holiday_id | CharField / varchar(16) | 16 | No | - | No | Yes | - | Code such as H01 |
| holiday_date -> holiday_date | DateField / date | - | No | - | No | Yes | - | One holiday for each date |
| name -> name | CharField / varchar(100) | 100 | No | - | No | No | - | For example “Demo holiday A” |
| is_confirmed -> is_confirmed | BooleanField / bool | - | No | - | No | No | False | True only after the real calendar was confirmed |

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

**Common viva trap.** `EmployeeProfile.employee_id` is text such as E01. `Timesheet.employee_id` stores the numeric employee primary key. Likewise `EmployeeProfile.manager_id` is numeric while `ManagerProfile.manager_id` is text. `week_end` is calculated in Python. The workbook's team column is not stored, because the manager link already says which team an employee is in.

## Integrity and migrations

- `0001_initial` depends on Django's user model. It creates the three tables. `unique_employee_week` prevents two rows per employee and Monday. `week_starts_monday` checks the weekday. `valid_week_hours` enforces the inclusive range. `valid_status` allows `draft` (Draft), `pending_review` (Pending review), `approved` (Approved) and `rejected` (Rejected).
- `Profile.save()` and `Timesheet.save()` call `full_clean()`. `Profile.clean()` checks for the opposite role. MinValueValidator and MaxValueValidator check hours. No specific M, E or TS prefix format is required by these models.
- `0002_sqlite_integrity` runs `check_existing_rows` before installing six triggers. `guards` generates an insert and a relevant-column update trigger for each profile user link and for hours precision. These also protect writes that skip model validation.
- `0017_pb01_leave_data` adds the two nullable employee columns and the two leave tables. The triggers `pb01_details_insert` and `pb01_details_update` refuse an unknown job type or a negative balance. The new tables use normal check constraints instead.
- Django CASCADE follows a deleted user to its profile. PROTECT can block deletion of a manager with reports or an employee with sheets. These are ORM deletion policies. User accounts, sessions and permissions are managed by Django.
