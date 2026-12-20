# Portal data dictionary

> **Update of 20 December 2026.** This page describes the database after PB-03, with 56 columns. Later migrations added columns and tables: `employee_type` and `leave_balance` in EmployeeProfile plus LeaveRule and Holiday ([PB-01](../../PB01/03-Development/Data-Dictionary.md), Sprint 2 branch only), `project_code` in CalendarMeeting and JiraTaskActivity ([PB-12](../../PB12/03-Development/Data-Dictionary.md)), the submission tables ([PB-04](../../PB04/03-Development/Data-Dictionary.md)) and the project tables ([PB-11](../../PB11/03-Development/Data-Dictionary.md)).

All 56 application columns, including primary keys. Django relationship names omit the final _id in Python. Compare the stored names below with the field guide. Framework tables handle accounts, permissions and sessions separately.

| Model | Actual SQLite columns |
| --- | --- |
| ManagerProfile | id, manager_id, user_id |
| EmployeeProfile | id, employee_id, user_id, manager_id |
| Timesheet | id, timesheet_id, week_start, total_hours, status, created_at, updated_at, employee_id, opening_hours |
| CalendarMeeting | id, meeting_id, meeting_date, start_time, end_time, activity_name, project_name, response_status, employee_id |
| JiraTaskActivity | id, task_id, activity_date, task_title, project_name, has_activity, logged_hours, employee_id |
| EmployeeWorkingHours | id, weekday, working_hours, employee_id |
| TimesheetSuggestion | id, activity_date, source_type, source_reference_id, activity_name, project_name, suggested_hours, suggestion_label, warning_message, confirmation_status, timesheet_id, final_hours, final_project_name |
| ManualTimesheetEntry | id, activity_date, project_name, hours, save_id, timesheet_id |

### ManagerProfile

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Automatic numeric primary key, often written `pk` in Django. |
| `manager_id` | CharField(32) | Unique public manager code, such as M01. |
| `user` | OneToOneField | Unique link to a Django account. The stored column is `user_id`. |

### EmployeeProfile

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Numeric key used by sheets, schedules and activities. |
| `employee_id` | CharField(32) | Unique employee code shown in the portal, such as E01. |
| `user` | OneToOneField | Connects this employee to the account that signs in. |
| `manager` | ForeignKey | Required link to the employee’s manager. The database column `manager_id` holds the profile’s numeric key. |

### Read a field declaration

**portal/models.py · Lines 34–38**

```python
class EmployeeProfile(Profile):
    employee_id = models.CharField(max_length=32, unique=True)
    manager = models.ForeignKey(
        ManagerProfile, on_delete=models.PROTECT, related_name="employees"
    )
```

`class` defines a Python type. Inheriting `Profile` brings in the user field. `unique=True` prevents a second employee profile with the same code. `related_name` gives the manager a way to find all direct reports.

> **Name trap** · On ManagerProfile, `manager_id` is the code M01. On EmployeeProfile, `manager_id` is the numeric foreign key pointing to the manager. The same spelling has two different meanings.



### The weekly timesheet

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Internal numeric key referenced by suggestions and manual work. |
| `timesheet_id` | CharField(32) | Unique public reference, such as TS04. |
| `employee` | ForeignKey | Required owner. The database column is `employee_id`. |
| `week_start` | DateField | Monday of the sheet. Sunday is six days later. |
| `total_hours` | DecimalField(5, 2) | Saved weekly total from 0.00 through 168.00. Used by the existing pages. |
| `opening_hours` | DecimalField(5, 2) | New protected starting amount. Set from the original weekly total. |
| `status` | CharField(16) | One of draft, pending_review, approved or rejected. New sheets default to Draft. |
| `created_at` | DateTimeField | Django sets the creation time on insertion. |
| `updated_at` | DateTimeField | Django normally refreshes this on model save. The migration deliberately avoids changing it. |

#### Why two amounts are useful

TS04 had 2.00 saved hours before PB-03. Both amounts start at 2.00. A later edit of `total_hours` to 3.25 in a test leaves `opening_hours` at 2.00. The first value can change as work is recorded. The starting amount stays fixed.

**portal/models.py · Lines 44–48**

```python
class TimesheetStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending_review", "Pending review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
```

These choices describe an entire week. Rejecting a single proposed activity is a different event. The employee can still be working on a Draft after rejecting one suggestion.

> **Read the type** · DecimalField(5, 2) is shorthand for five total digits, two after the decimal point. The weekly 168-hour constraint is a separate rule.



### Calendar meetings and weekday schedules

#### CalendarMeeting

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Internal key. PB-02 uses it when comparing meeting overlaps. |
| `meeting_id` | CharField(64) | Source reference such as MT01. Its employee and date complete the identity. |
| `employee` | ForeignKey | Employee whose calendar contains the activity. |
| `meeting_date` | DateField | Local date on which the meeting occurs. |
| `start_time` | TimeField | Beginning of the meeting, for example 09:00. |
| `end_time` | TimeField | Must be later on that date, for example 09:30. |
| `activity_name` | CharField(200) | Meeting title such as Daily stand-up. |
| `project_name` | CharField(100) | Original project supplied by Calendar. |
| `response_status` | CharField(12) | Accepted, declined, cancelled or pending. Only eligible completed meetings are suggested. |

#### EmployeeWorkingHours

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Internal key for one schedule record. |
| `employee` | ForeignKey | Owner of this weekday schedule. |
| `weekday` | PositiveSmallIntegerField | 0 is Monday, 6 is Sunday. One record per employee and weekday. |
| `working_hours` | DecimalField(4, 2) | Scheduled capacity for the day, between 0.00 and 24.00. |

> **Example** · E01 has 0.00 scheduled hours on Saturday. That is a known day off. A missing schedule row means the capacity is unknown. PB-02 displays these situations differently.



### Jira activity and manual work

#### JiraTaskActivity

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Internal key for a single employee’s daily task record. |
| `task_id` | CharField(64) | Task reference such as JT01. It may repeat on another date. |
| `employee` | ForeignKey | The employee responsible for this activity. |
| `activity_date` | DateField | Day of the Jira activity or worklog. |
| `task_title` | CharField(200) | Title copied into the suggestion, such as Build sign-in form. |
| `project_name` | CharField(100) | Original project supplied by Jira. |
| `has_activity` | BooleanField | True or false. An active task can qualify without a positive worklog. |
| `logged_hours` | DecimalField(4, 2) | Optional daily log from 0 to 24. A missing log is stored as NULL. |

#### ManualTimesheetEntry

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Automatic row key generated when an entry is inserted. |
| `timesheet` | ForeignKey | Required protected parent. The stored column is `timesheet_id`. |
| `activity_date` | DateField | Required day from the parent’s Monday through Sunday. |
| `project_name` | CharField(100) | Required project text containing a non-space character. |
| `hours` | DecimalField(5, 2) | Required nonnegative decimal amount. |
| `save_id` | UUIDField | Caller-supplied unique identifier for an intended save within this week. A retry must reuse it. |

> **Two identifiers** · The database allocates the row ID after insertion. The caller needs the save identifier before the first attempt so it can recognise a retry even if it never received a response.



### The suggestion and its decision

| Field | Django type | Purpose |
| --- | --- | --- |
| `id` | BigAutoField | Key for one suggestion, reused when the decision changes. |
| `timesheet` | ForeignKey | Parent sheet. Its employee identifies whose source must match. |
| `activity_date` | DateField | Source day within the week. Part of the unique key. |
| `source_type` | CharField(10) | `calendar` or `jira`. Chooses the correct source table. |
| `source_reference_id` | CharField(64) | Meeting ID or Jira task ID, such as MT01 or JT01. |
| `activity_name` | CharField(200) | Snapshot of the source title. |
| `project_name` | CharField(100) | Snapshot of the project PB-02 suggested. |
| `suggested_hours` | DecimalField(4, 2) | Source duration from 0 to 24, or NULL when unknown. |
| `suggestion_label` | CharField(16) | `logged`, `estimated` or `hours_required`. Describes how to interpret the duration. |
| `warning_message` | TextField | Optional text such as Overlap or No worklog. |
| `confirmation_status` | CharField(16) | The current decision. Starts unconfirmed. May hold confirmed or rejected. |
| `final_hours` | DecimalField(5, 2) | New optional field. Required on a confirmed row. Other states store NULL. |
| `final_project_name` | CharField(100) | New text field. Required on confirmation. Other states store an empty string. |

**NULL** is the database’s missing value. Django usually presents it as `None`. **Blank text** is a string of length zero. The distinction matters when checking a missing duration and an empty project.

> **Memory check** · Read Monday JT01 across three columns. The suggestion can say 3.00, the final choice can say 2.50, and the decision can say Confirmed. The values answer three separate questions.
