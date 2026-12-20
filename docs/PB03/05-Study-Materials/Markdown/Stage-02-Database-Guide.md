# PB-03 Stage 02 · Database developer study guide

> **Reading this guide after integration** · The original lessons describe the stage at the time it was developed. The [15 December implementation update](#supplement-1) at the end covers later behaviour, including the final tests.

**Smart Time and Leave Assistance · 15 December 2026 · Python 3.14.6 · Django 6.0.11 · SQLite 3.50.4**

Follow Ravi’s week from a possible activity to a stored decision. See why a calculated 4.25 can coexist with a saved 0.00. The examples use the local implementation on top of `30a95b3`.

The [printable guide](../Stage-02-Database-Guide.pdf) contains the same lessons with numbered source lines, bookmarks and a drawn ER diagram.

## Contents

| Section | Topic | PDF page |
| ---: | --- | ---: |
| 01 | [Stage objectives](#chapter-1) | 3 |
| 02 | [Business requirements](#chapter-2) | 4 |
| 03 | [Files created and modified](#chapter-3) | 5 |
| 04 | [Existing PB-01 and PB-02 structure](#chapter-4) | 6 |
| 05 | [New and modified models](#chapter-5) | 7 |
| 06 | [Every field in the eight portal tables](#chapter-6) | 8 |
| 07 | [Foreign keys and ownership](#chapter-7) | 13 |
| 08 | [Updated entity–relationship diagram](#chapter-8) | 14 |
| 09 | [Read an actual save from the project](#chapter-9) | 15 |
| 10 | [Line by line through the model changes](#chapter-10) | 16 |
| 11 | [Django migrations and their purpose](#chapter-11) | 24 |
| 12 | [Validation and constraints](#chapter-12) | 30 |
| 13 | [SQLite triggers and compatibility](#chapter-13) | 32 |
| 14 | [Confirmed, corrected and rejected suggestions](#chapter-14) | 37 |
| 15 | [Manual timesheet entry storage](#chapter-15) | 38 |
| 16 | [Duplicate prevention](#chapter-16) | 39 |
| 17 | [Preserve the original suggestions](#chapter-17) | 40 |
| 18 | [Recorded hours calculation support](#chapter-18) | 41 |
| 19 | [Database backup and recovery](#chapter-19) | 42 |
| 20 | [All 17 new automated tests](#chapter-20) | 44 |
| 21 | [Actual test results and terminal commands](#chapter-21) | 62 |
| 22 | [Common errors and troubleshooting](#chapter-22) | 64 |
| 23 | [Git commands for reviewing the work](#chapter-23) | 65 |
| 24 | [Thirty viva questions with simple answers](#chapter-24) | 66 |
| 25 | [Stage completion checklist](#chapter-25) | 71 |

<!-- page -->

<a id="chapter-1"></a>

## 01 · Stage objectives

**How can a test calculate 4.25 hours and still expect the saved total to be 0.00?** The answer is the boundary of Stage 02. The database can hold every ingredient. The test adds them in Python. The running portal still reads the stored weekly total.

| By the end, you can | Try it with this example |
| --- | --- |
| Explain the data model | Trace an E01 activity from its source to one weekly sheet and one decision. |
| Separate source and choice | Describe how Monday JT01 can retain 3.00 suggested hours after a correction to 2.50. |
| Protect earlier work | Explain why a draft with no detailed entries can already hold 2.00 hours. |
| Follow a failed save | Predict whether Django or SQLite will report the error and which row stays unchanged. |
| Read a migration and a test | Find the copying step in 0005 and the assertions that check it. |

### Follow the hours in test 16

```text
PB-01   Weekly sheet  -> opening hours --------------------+
                                                           |
PB-02   Calendar and Jira -> suggestions                   |
                                  |                        v
PB-03   Confirmed rows only ------+-> final hours -----> test sum
        Manual entries -------------> manual hours --------^
```

The arrows show what the test reads. Rejected and unconfirmed suggestions stay on the sheet and contribute zero. No arrow writes the result back to the weekly total.

### A short Django vocabulary

A **model** is a Python class describing stored records. A **table** holds its rows. A **field** describes one value. A **query** asks the database for records. Django’s object-relational mapper, or **ORM**, translates Python operations on models into SQL, the language SQLite understands.

A **migration** records a change to the database’s structure or data. A **test** runs a controlled example and compares the actual result with what the developer expects.

> **How to study** · Read sections 04–08 with the diagram open. Then follow one save in 09–13. Try the arithmetic in 18 before reading test 16. Use the last two sections to rehearse your viva.

<!-- page -->

<a id="chapter-2"></a>

## 02 · Business requirements

Ravi Perera, employee E01, wants his weekly sheet to reflect the work he actually did. The [requirements](../../01-Requirements/Requirements.md) and [BA draft](../../01-Requirements/BA/01-Requirements-and-Rules.md) describe the intended employee experience. Here is the part the database can already support.

| Requirement | Evidence and remaining work |
| --- | --- |
| R01 · Confirm | An existing suggestion can store Confirmed and final values. No action button exists. |
| R02 · Correct hours | Keep the suggested number and store a final duration separately. Saving a correction before confirmation remains undecided. |
| R03 · Change project | Keep both names. The database has no employee project assignment list. |
| R04 · Reject | A reviewed row can store Rejected with no final values, even when suggested hours are unknown. |
| R05 · Add work | A manual row can link to a draft independently of any suggestion. There is no manual form. |
| R06 · Validate | Check required values, decimal format, sheet and week. Additional business limits await review. |
| R07 · Recalculate | Data exists for a calculation. Updating the weekly total automatically is future work. |
| R08 · Preserve | PB-02 refresh skips reviewed rows. Only the current decision is stored. |
| R09 · Avoid duplicates | Source identity and manual save identifiers prevent specific duplicates. A future caller must reuse the same identifier on retry. |
| R10 · Protect ownership | The sheet supplies the owner. A future employee action must verify the signed-in person against that owner. |

> **Still open** · D1 covers when edits confirm, D2 covers hour limits, D3 covers reopening, D4 covers intentional similar work and D5 covers submission. The BA has not approved the proposed positive-hours or 24-hour business limits.

<!-- page -->

<a id="chapter-3"></a>

## 03 · Files created and modified

The study snapshot is the working tree on `feature/pb03-timesheet-confirmation`. Its last commit is `30a95b3`, the Stage 01 documents. It includes PB-02 merge `7cb4a2d`. Stage 02 changes were local when this guide was verified. Checking out the commit alone would omit them.

| Project path | Role in Stage 02 |
| --- | --- |
| [portal/models.py](../../../../portal/models.py) | Modified. Two existing models gained storage and validation. One new model holds manual work. |
| [portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py) | Created. Upgrades SQLite, copies opening hours and installs or restores triggers. |
| [portal/test_pb03_data.py](../../../../portal/test_pb03_data.py) | Created. Sixteen tests exercise storage. One test exercises the upgrade. |
| [Stage-02-Database-Report.md](../../../audits/PB03/Archive/Stage-02-Database-Report.md) | Created under docs/PB03 during implementation. Records the earlier upgrade and its verification. |
| `db.sqlite3` | The ignored local database was upgraded during implementation. It was only read for this guide. |

### What remained in place

[PB-02 generation](../../../../portal/suggestions.py), [permissions](../../../../portal/permissions.py), both sample loaders, the earlier migrations, views, forms, HTML, CSS and existing tests kept their previous implementation. No dependency installation is needed to read the code excerpts.

### How to check the source

All Python excerpts come directly from the indicated file and inclusive line range. Keep indentation when comparing them. Some excerpts start inside a method. They are reading material, not independent programs. Long lines wrap in the PDF.

| Source at verification | First 16 characters of SHA-256 |
| --- | --- |
| `portal/models.py` | `26d4c0740f52233a` |
| `portal/migrations/0005_pb03_storage.py` | `e47aae5421c64e61` |
| `portal/test_pb03_data.py` | `6cf1d021b7b89c86` |

<!-- page -->

<a id="chapter-4"></a>

## 04 · Existing PB-01 and PB-02 structure

### PB-01 · Who owns the week?

A Django user signs in. An employee profile links that user to one manager. An employee can have many weekly sheets. The combination of employee and Monday identifies only one sheet.

| Sheet | Owner | Manager | Monday, 2026 | Status | Hours |
| --- | --- | --- | --- | --- | --- |
| TS01 | E01 | M01 | 30 Nov | Pending review | 6.00 |
| TS02 | E02 | M01 | 30 Nov | Pending review | 4.00 |
| TS03 | E03 | M02 | 30 Nov | Pending review | 7.00 |
| TS04 | E01 | M01 | 23 Nov | Draft | 2.00 |

In this sample E01 sees 8.00 across the two original weeks. Manager M01 sees TS01 and TS02, totalling 10.00. TS04 is private to E01 in the employee portal. Stage 02 must preserve this distinction.

### PB-02 · Where did the suggestions come from?

The [demo loader](../../../../portal/management/commands/load_demo_data.py) creates missing profiles and original sheets. The [PB-02 loader](../../../../portal/management/commands/load_pb02_data.py) reads [sample data](../../../../portal/pb02_data.json). Load Week can create a missing draft and refresh suggestions for the employee.

- A completed accepted Calendar meeting can supply an estimate. Two overlapping meetings can leave both durations unknown.

- Jira supplies daily logged work. An active task with a missing or zero log can still need hours.

- A weekday schedule supports warnings. Wednesday’s 9.00 known hours exceed E01’s 8.00 schedule by 1.00.

- The suggestion belongs to a sheet. Its saved source label, date and reference explain the recommendation.

> **Think first** · TS04 holds real saved time and has no itemized rows. Any later formula that counts only newly entered rows would lose those 2.00 hours.

<!-- page -->

<a id="chapter-5"></a>

## 05 · New and modified models

A small change to the weekly record, two new fields on each suggestion and one new table cover the storage needs.

| Model | What changed and why |
| --- | --- |
| `Timesheet` | `opening_hours` remembers work recorded before detailed entries existed. `total_hours` remains the value the existing dashboard uses. |
| `TimesheetSuggestion` | The existing status now has three choices. `final_hours` and `final_project_name` store the confirmed choice separately from the source. |
| `ManualTimesheetEntry` | New table for work without a matching Calendar or Jira activity. A required link gives it a week and employee. |

### Which Python names create tables?

| Name | Meaning |
| --- | --- |
| `Profile` and `ValidatedRecord` | Abstract classes. Their fields or methods are inherited. Each concrete subclass gets its own table. |
| `ConfirmationStatus` | A set of allowed strings and display labels. It creates no table. |
| `validate_draft_day` | A shared function. It reads the saved week before validating an entry. |
| `ManualTimesheetEntry` | A concrete subclass of ValidatedRecord. SQLite stores one row for each manual entry. |

### Follow the two routes

For **suggested work**, the employee decision sits on a row PB-02 already identified. A second copy could be counted twice. For **manual work**, there is no legitimate source key. A separate table avoids inventing a Jira task or weakening PB-02’s source checks.

> **What you will not find** · There is no revision counter, project catalogue, separate Edited status, approval action, complete decision history or automatic weekly recalculation in this implementation. Some were discussed in the Stage 01 proposals.

<!-- page -->

<a id="chapter-6"></a>

## 06 · Every field in the eight portal tables

The following dictionary covers all 56 columns belonging to the portal. The account in Django’s built-in `auth_user` table supplies identity and sign-in. Django also owns its session, permission, migration and admin tables. Those framework internals are outside the eight application tables.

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

**[portal/models.py](../../../../portal/models.py#L34-L38) · Lines 34–38**

```python
class EmployeeProfile(Profile):
    employee_id = models.CharField(max_length=32, unique=True)
    manager = models.ForeignKey(
        ManagerProfile, on_delete=models.PROTECT, related_name="employees"
    )
```

`class` defines a Python type. Inheriting `Profile` brings in the user field. `unique=True` prevents a second employee profile with the same code. `related_name` gives the manager a way to find all direct reports.

> **Name trap** · On ManagerProfile, `manager_id` is the code M01. On EmployeeProfile, `manager_id` is the numeric foreign key pointing to the manager. The same spelling has two different meanings.

<!-- page -->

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

**[portal/models.py](../../../../portal/models.py#L44-L48) · Lines 44–48**

```python
class TimesheetStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending_review", "Pending review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
```

These choices describe an entire week. Rejecting a single proposed activity is a different event. The employee can still be working on a Draft after rejecting one suggestion.

> **Read the type** · DecimalField(5, 2) is shorthand for five total digits, two after the decimal point. The weekly 168-hour constraint is a separate rule.

<!-- page -->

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

<!-- page -->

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

<!-- page -->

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

<!-- page -->

<a id="chapter-7"></a>

## 07 · Foreign keys and ownership

A **primary key** identifies one row. A **foreign key** stores another row’s primary key. In Django, `entry.timesheet` gives the related object. `entry.timesheet_id` gives the number. `entry.timesheet.timesheet_id` gives the public code such as TS04.

| Child → parent | Cardinality | Django deletion behaviour |
| --- | --- | --- |
| ManagerProfile.user → User | One-to-one | CASCADE from user |
| EmployeeProfile.user → User | One-to-one | CASCADE from user |
| EmployeeProfile.manager → ManagerProfile | Many to one | PROTECT |
| Timesheet.employee → EmployeeProfile | Many to one | PROTECT |
| CalendarMeeting, JiraTaskActivity and EmployeeWorkingHours → EmployeeProfile | Each many to one | PROTECT |
| TimesheetSuggestion.timesheet → Timesheet | Many to one | CASCADE, subject to triggers |
| ManualTimesheetEntry.timesheet → Timesheet | Many to one | PROTECT |

### Read a relationship backwards

Django’s `related_name` lets a parent find its children. A manager has `employees`. An employee has `timesheets`. A sheet has `suggestions` and `manual_entries`. Each can contain zero or many rows.

`PROTECT` makes Django raise ProtectedError when a referenced parent is deleted. `CASCADE` asks Django to delete related children with the parent. A SQLite trigger can still refuse a deletion, for example when a suggestion was reviewed.

> **Permission check** · E02 can have a task called JT01 too. A matching task ID alone cannot prove E02 owns E01’s row. The server will need to check the signed-in employee as well as the record relationships.

<!-- page -->

<a id="chapter-8"></a>

## 08 · Updated entity–relationship diagram

Read from a parent to its possible children. Every activity or weekly sheet has one employee. Each suggestion or manual row has one timesheet. The account can have at most one portal role.

```mermaid
erDiagram
    User ||--o| ManagerProfile : "may have"
    User ||--o| EmployeeProfile : "may have"
    ManagerProfile ||--o{ EmployeeProfile : manages
    EmployeeProfile ||--o{ Timesheet : owns
    EmployeeProfile ||--o{ CalendarMeeting : attends
    EmployeeProfile ||--o{ JiraTaskActivity : logs
    EmployeeProfile ||--o{ EmployeeWorkingHours : schedules
    Timesheet ||--o{ TimesheetSuggestion : suggests
    Timesheet ||--o{ ManualTimesheetEntry : contains
    User {
        int id PK
    }
    ManagerProfile {
        int id PK
        int user_id FK
        string manager_id UK
    }
    EmployeeProfile {
        int id PK
        int user_id FK
        int manager_id FK
        string employee_id UK
    }
    Timesheet {
        int id PK
        int employee_id FK
        date week_start
        decimal opening_hours
        decimal total_hours
        string status
    }
    CalendarMeeting {
        int id PK
        int employee_id FK
        string meeting_id
        date meeting_date
    }
    JiraTaskActivity {
        int id PK
        int employee_id FK
        string task_id
        date activity_date
    }
    EmployeeWorkingHours {
        int id PK
        int employee_id FK
        int weekday
        decimal working_hours
    }
    TimesheetSuggestion {
        int id PK
        int timesheet_id FK
        string source_type
        string source_reference_id
        date activity_date
        string confirmation_status
        decimal final_hours
        string final_project_name
    }
    ManualTimesheetEntry {
        int id PK
        int timesheet_id FK
        date activity_date
        string project_name
        decimal hours
        uuid save_id
    }
```

The diagram shows the key links. Section 06 lists all columns. A source match uses the sheet’s employee, the source type, the reference and the date. A suggestion matches a Calendar meeting **or** a Jira activity. A manual entry needs neither.

> **Try tracing** · Start at E01, follow one sheet for 7 December 2026, then follow its Monday JT01 suggestion. Read the task reference back against Jira for E01 on that same date.

<!-- page -->

<a id="chapter-9"></a>

## 09 · Read an actual save from the project

This excerpt is from a **test**. The code demonstrates how the model stores a correction. Run the test suite to reproduce it safely. Do not paste a write example into the project database.

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L71-L83) · Lines 71–83**

```python
    def test_corrected_values_keep_the_source_and_only_count_one_row(self):
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_hours = Decimal("2.50")
        self.task.final_project_name = "Test project"
        self.task.save()
        self.task.save()
        self.task.refresh_from_db()
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual((self.task.final_project_name, self.task.final_hours), ("Test project", Decimal("2.50")))
        self.assertEqual(self.sheet.suggestions.filter(confirmation_status="confirmed").count(), 1)
        friday = self.sheet.suggestions.get(source_reference_id="JT01", activity_date=date(2026, 12, 11))
        self.assertEqual(friday.confirmation_status, "unconfirmed")
        self.assertEqual(friday.suggested_hours, Decimal("1.50"))
```

**Read the result.** Lines 72–74 prepare three values in memory. Lines 75–76 save the same object twice. Line 77 reloads it from SQLite. Lines 78–83 verify the original project and 3.00, the final project and 2.50, exactly one confirmed row and Friday’s untouched 1.50.

### What runs inside save?

**[portal/models.py](../../../../portal/models.py#L105-L111) · Lines 105–111**

```python
class ValidatedRecord(models.Model):
    class Meta:
        abstract = True

    def save(self, **kwargs):
        self.full_clean()
        super().save(**kwargs)
```

`ValidatedRecord` provides a shared validation step to the existing PB-02 records and the new manual model. `self` is the current instance. `**kwargs` forwards named options such as `update_fields`. `super()` calls the parent implementation.

Without line 110, a regular model save would miss this project’s explicit validation pass. The database would still catch some invalid writes. It would be harder to give a useful field error.

> **Future use** · A view will need to select an authorised row, validate input and handle any error. This test exercises the database model directly. There is no employee confirmation view here.

<!-- page -->

<a id="chapter-10"></a>

## 10 · Line by line through the model changes

The source numbers in this section refer to [portal/models.py](../../../../portal/models.py). Lines that only close an expression are included with that expression. Empty lines separate blocks. Sections 11 and 13 continue through migration 0005. Section 20 covers the test code.

**[portal/models.py](../../../../portal/models.py#L7) · Line 7**

```python
from django.db.models.functions import Round
```

**[portal/models.py](../../../../portal/models.py#L62-L65) · Lines 62–65**

```python
    opening_hours = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, editable=False,
        help_text="Recorded hours that predate individual entries.",
    )
```

**[portal/models.py](../../../../portal/models.py#L80-L85) · Lines 80–85**

```python
            models.CheckConstraint(
                condition=models.Q(
                    opening_hours__range=(0, 168), opening_hours=Round("opening_hours", 2),
                ),
                name="valid_opening_hours",
            ),
```

**[portal/models.py](../../../../portal/models.py#L94-L99) · Lines 94–99**

```python
    def save(self, **kwargs):
        # Fresh PB-01 imports can already have hours. Never copy a later total.
        if self._state.adding:
            self.opening_hours = self.total_hours
        self.full_clean()
        super().save(**kwargs)
```

| Lines | How to read the code |
| --- | --- |
| 7 | Import Django’s database function `Round`. It creates a SQL expression for the checks below. |
| 62 | Add a decimal amount to Timesheet to remember earlier recorded work. |
| 63 | Five digits overall, two decimal places. Zero is the field default. `editable=False` keeps it out of ordinary generated forms. The database guard provides write protection. |
| 64–65 | `help_text` explains what the value represents. The closing parenthesis ends the field declaration. |
| 80–81 | `CheckConstraint` declares a database rule. `Q` groups conditions that must both hold. |
| 82 | Require 0–168 inclusive and equality with the amount rounded to two places. This comparison rejects excess precision. It does not silently fix it. |
| 83–85 | Close the condition and give the constraint a stable name for migrations and diagnostics. |
| 94–95 | Override save. The comment distinguishes a new import from a later edit. |
| 96–97 | `_state.adding` is true for a new instance. Copy its initial total before validation. On later saves the starting amount stays intact. |
| 98–99 | Run the existing checks and let Django write the row. Keyword arguments pass through. |

> **If the copy were missing** · A new import of TS04 would try to start with opening 0.00 and total 2.00. The new insertion trigger would refuse it. Rows already in the database need a separate migration step.

<!-- page -->

### Decision labels and a shared week check

**[portal/models.py](../../../../portal/models.py#L202-L217) · Lines 202–217**

```python
class ConfirmationStatus(models.TextChoices):
    UNCONFIRMED = "unconfirmed", "Unconfirmed"
    CONFIRMED = "confirmed", "Confirmed"
    REJECTED = "rejected", "Rejected"


def validate_draft_day(timesheet_id, activity_date):
    # Read the current status even when the caller cached an old draft.
    sheet = Timesheet.objects.filter(pk=timesheet_id).first()
    if not sheet or not isinstance(activity_date, date):
        return None  # Field validation reports missing or invalid values.
    if sheet.status != TimesheetStatus.DRAFT:
        raise ValidationError({"timesheet": "Entries require a draft timesheet."})
    if not 0 <= (activity_date - sheet.week_start).days < 7:
        raise ValidationError({"activity_date": "Date is outside the timesheet week."})
    return sheet
```

| Lines | How to read the code |
| --- | --- |
| 202 | `TextChoices` defines named text values. It creates no database table. |
| 203 | UNCONFIRMED stores `unconfirmed` and displays Unconfirmed. PB-02 uses this exact stored string. |
| 204 | CONFIRMED stores `confirmed`. This is the state with final hours and project. |
| 205 | REJECTED stores `rejected`. This refers to a suggestion, independently of the week’s review status. |
| 208–209 | Define a helper used by both entry types. It takes the parent’s numeric key and the activity date. |
| 210 | `objects` starts a query. `filter(pk=...)` restricts the rows. `first()` returns the current sheet or None. Querying again catches a change since the object was loaded. |
| 211–212 | If the sheet or date is unusable, stop before subtracting dates. Field and foreign key validation handle missing input separately. |
| 213–214 | Compare with PB-01’s Draft value. `raise` stops the save. The dictionary associates the message with the timesheet field. |
| 215 | Subtract dates to obtain a day difference. Only offsets 0 through 6 pass. |
| 216 | Attach a validation message to the activity date if it lies outside the week. |
| 217 | Return the sheet so the suggestion can also check who owns its source. |

> **Boundary exercise** · For Monday 7 December, Sunday 13 is offset 6 and valid. Monday 14 is offset 7 and fails. Without the fresh lookup, an old form might still think the sheet is a draft after it went for review.

<!-- page -->

### Keep the original beside the final choice

**[portal/models.py](../../../../portal/models.py#L220-L236) · Lines 220–236**

```python
class TimesheetSuggestion(ValidatedRecord):
    timesheet = models.ForeignKey(Timesheet, on_delete=models.CASCADE, related_name="suggestions")
    activity_date = models.DateField()
    source_type = models.CharField(max_length=10, choices=SourceType)
    source_reference_id = models.CharField(max_length=64)
    activity_name = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    suggested_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    suggestion_label = models.CharField(max_length=16, choices=SuggestionLabel)
    warning_message = models.TextField(blank=True)
    confirmation_status = models.CharField(
        max_length=16, choices=ConfirmationStatus, default=ConfirmationStatus.UNCONFIRMED
    )
    final_hours = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    final_project_name = models.CharField(max_length=100, blank=True)
```

| Lines | How to read the code |
| --- | --- |
| 220–221 | This existing PB-02 class inherits the validated save. The foreign key puts the row under `sheet.suggestions`. |
| 222–224 | Day, source type and reference complete the identity together with the parent sheet. Friday JT01 is distinct from Monday JT01. |
| 225–226 | Preserve the copied title and project. These fields show what the employee was offered. |
| 227 | The original optional decimal can be NULL. `null=True` allows missing data in SQLite. `blank=True` allows blank input during validation. |
| 228–229 | Keep the method of estimation and any warning as evidence. |
| 230–232 | Reuse the existing field and select the new named choices. The default keeps PB-02 generation unconfirmed. |
| 233–235 | Add an optional decimal for the final duration. `MinValueValidator(0)` rejects negative values. A state rule below decides when a value is compulsory. |
| 236 | Add a separate project up to 100 characters. Blank text is allowed for states without a final project. |

#### Why not update the original project directly?

In test 03 the source says Portal and 3.00. The saved choice says Test project and 2.50. Replacing the source would make it impossible to show what changed. A later screen can present both values side by side.

> **Scope** · Test project is a test string. No table establishes that E01 is assigned to that project. The BA still needs to identify the permitted list.

<!-- page -->

### Two valid shapes for a decision

**[portal/models.py](../../../../portal/models.py#L251-L274) · Lines 251–274**

```python
            models.CheckConstraint(
                condition=(
                    models.Q(
                        confirmation_status=ConfirmationStatus.CONFIRMED,
                        final_hours__isnull=False,
                        final_project_name__regex=r"\S",
                    )
                    | models.Q(
                        confirmation_status__in=[
                            ConfirmationStatus.UNCONFIRMED, ConfirmationStatus.REJECTED,
                        ],
                        final_hours__isnull=True,
                        final_project_name="",
                    )
                ),
                name="valid_suggestion_decision",
                violation_error_message="Only confirmed suggestions require final hours and a project.",
            ),
            models.CheckConstraint(
                condition=models.Q(final_hours__isnull=True) | models.Q(
                    final_hours__gte=0, final_hours__lt=1000, final_hours=Round("final_hours", 2),
                ),
                name="valid_final_hours",
            ),
```

| Lines | How to read the code |
| --- | --- |
| 251–253 | Start a named database check. The first `Q` describes a complete confirmation. |
| 254 | The row must be in the confirmed state for this branch. |
| 255 | `__isnull=False` requires an actual duration. A numeric zero is different from missing hours. |
| 256–257 | The raw string `r"\S"` asks the regular expression to find a non-whitespace character. A string of spaces fails. |
| 258 | The vertical bar combines the two Q expressions with logical OR. |
| 259–261 | `__in` lets either Unconfirmed or Rejected take the second branch. |
| 262–265 | For that branch, hours must be NULL and the final project must be an empty string. Close the two alternatives. |
| 266–268 | Name the decision check and give Django a validation message. |
| 269–270 | The next check accepts a missing amount or a number satisfying all the checks on line 271. The first check prevents a confirmed NULL. |
| 271 | `gte` means at least zero. `lt` means below 1000. Round checks the two-place format of a five-digit decimal. |
| 272–274 | Close and name the check `valid_final_hours`. |

> **Why both?** · Without the first check, a confirmed row could lack a project. Without the second, a bulk operation could bypass decimal validation. Neither check sets a daily business limit.

<!-- page -->

### Validate a new or existing suggestion

**[portal/models.py](../../../../portal/models.py#L280-L295) · Lines 280–295**

```python
    def clean(self):
        super().clean()
        sheet = validate_draft_day(self.timesheet_id, self.activity_date)
        if not sheet:
            return
        unconfirmed = self.confirmation_status == ConfirmationStatus.UNCONFIRMED
        if self._state.adding or self.pk is None:
            if not unconfirmed:
                raise ValidationError({"confirmation_status": "New suggestions must start unconfirmed."})
        else:
            original = TimesheetSuggestion.objects.filter(pk=self.pk).first()
            if original is None:
                raise ValidationError("This suggestion is no longer available.")
            if unconfirmed and original.confirmation_status != ConfirmationStatus.UNCONFIRMED:
                raise ValidationError("This suggestion has already been reviewed.")
            fixed = ["timesheet_id", "activity_date", "source_type", "source_reference_id"]
```

| Lines | How to read the code |
| --- | --- |
| 280–281 | `clean` holds rules involving several fields. Run the parent’s cleaning hook first. |
| 282 | Call the shared helper with the numeric sheet key and the source date. |
| 283–284 | Exit when the helper has no usable parent or date. The surrounding validation reports the missing field. |
| 285 | Store a Boolean indicating whether the proposed state is Unconfirmed. |
| 286 | An instance being added or one without a primary key must follow the new-row rule. |
| 287–288 | Reject a new row that tries to start reviewed. A complete-looking set of final values does not bypass this rule. |
| 289–290 | For an existing row, read the saved version with the same key. This is the reference for later comparisons. |
| 291–292 | A missing original can mean a refresh removed it. Signal the problem rather than recreating a vanished activity. |
| 293–294 | Catch an old unconfirmed copy trying to replace a reviewed decision. |
| 295 | Create the list of fields that always identify the source. Include the sheet so a row cannot move to another employee’s week. |

> **Two tabs** · One tab rejects JT01. The other still holds an old Unconfirmed object. The second save fails. A later screen should explain that the week changed. This check does not resolve every conflict between two already reviewed versions.

<!-- page -->

### Freeze the evidence and verify the source

**[portal/models.py](../../../../portal/models.py#L296-L319) · Lines 296–319**

```python
            # PB-02 can refresh source details only while the row is untouched.
            if not unconfirmed:
                fixed.extend([
                    "activity_name", "project_name", "suggested_hours",
                    "suggestion_label", "warning_message",
                ])
            if any(getattr(self, field) != getattr(original, field) for field in fixed):
                raise ValidationError("Keep the original suggestion and edit the final values.")

        # A reference alone cannot identify the employee or the day of a Jira log.
        if self.source_type == SourceType.CALENDAR:
            sources = CalendarMeeting.objects.filter(
                meeting_id=self.source_reference_id, meeting_date=self.activity_date
            )
        elif self.source_type == SourceType.JIRA:
            sources = JiraTaskActivity.objects.filter(
                task_id=self.source_reference_id, activity_date=self.activity_date
            )
        else:
            return
        if not sources.filter(employee_id=sheet.employee_id).exists():
            raise ValidationError({
                "source_reference_id": "No matching source for this employee and date."
            })
```

| Lines | How to read the code |
| --- | --- |
| 296–297 | PB-02 still needs to refresh untouched source details. Protect the extra fields whenever the proposed row is reviewed, including the moment of confirmation. |
| 298–301 | `extend` appends title, project, original duration, label and warning to the list of fixed fields. |
| 302 | `getattr` reads an attribute using its name. The generator compares each proposed value with the saved one. `any` stops on the first difference. |
| 303 | Refuse an attempt to change the evidence. A correction belongs in the final fields. |
| 305–309 | Keep the PB-02 check. A Calendar row must match the meeting ID and meeting date. |
| 310–313 | For Jira, match the task ID and activity date instead. |
| 314–315 | Leave an unknown source type to the field and database choices. |
| 316 | Add the saved sheet’s employee to the query. `exists()` asks whether at least one matching source exists. |
| 317–319 | If there is no match, report the error against the source reference. |

> **Why check the employee again?** · Test 12 deliberately gives E02 the same JT01 reference and Monday as E01. Matching day and reference alone cannot distinguish them. PB-03 keeps the original sheet link fixed too.

<!-- page -->

### Declare the manual work table

**[portal/models.py](../../../../portal/models.py#L322-L342) · Lines 322–342**

```python
class ManualTimesheetEntry(ValidatedRecord):
    # The sheet supplies the employee. A manual row has no Calendar or Jira source.
    timesheet = models.ForeignKey(Timesheet, on_delete=models.PROTECT, related_name="manual_entries")
    activity_date = models.DateField()
    project_name = models.CharField(max_length=100)
    hours = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0)])
    save_id = models.UUIDField(help_text="Reuse this identifier when retrying the same save.")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["timesheet", "save_id"], name="unique_manual_save"),
            models.CheckConstraint(
                condition=models.Q(hours__gte=0, hours__lt=1000, hours=Round("hours", 2)),
                name="valid_manual_hours",
            ),
            models.CheckConstraint(
                condition=models.Q(project_name__regex=r"\S"),
                name="manual_project_required",
                violation_error_message="Enter a project for the manual entry.",
            ),
        ]
```

| Lines | How to read the code |
| --- | --- |
| 322–323 | Inherit the common validated save. The sheet already carries the employee. A second employee field could disagree with it. |
| 324 | Link the parent through `ForeignKey`. `PROTECT` guards parent deletion. `manual_entries` is the reverse lookup. |
| 325–326 | Require the work date and project name. The project is plain text. |
| 327 | Require a nonnegative decimal duration. No NULL default is provided. |
| 328 | Require a UUID, a unique identifier supplied for this save. The field has no automatic default. The caller must retain the same value for retries. |
| 330–331 | The nested `Meta` class lists rules Django will include in the database schema. |
| 332 | The combination of sheet and save identifier must be unique. This protects against two inserts for one intended save. |
| 333–336 | Check the same decimal storage format as final hours. Here a duration is always required. |
| 337–338 | Require a project with at least one non-whitespace character. |
| 339–342 | Name the rule, provide a clear validation message and close the list. |

> **If line 332 disappeared** · Two simultaneous inserts could both pass an earlier application lookup. The database constraint is the final check. A future handler must also recognise the retry and respond appropriately.

<!-- page -->

### Keep the same sheet and save identifier

**[portal/models.py](../../../../portal/models.py#L344-L352) · Lines 344–352**

```python
    def clean(self):
        super().clean()
        validate_draft_day(self.timesheet_id, self.activity_date)
        if not self._state.adding and self.pk is not None:
            original = ManualTimesheetEntry.objects.filter(pk=self.pk).first()
            if original is None:
                raise ValidationError("This manual entry is no longer available.")
            if (self.timesheet_id, self.save_id) != (original.timesheet_id, original.save_id):
                raise ValidationError("A manual entry must keep its original sheet and save identifier.")
```

| Lines | How to read the code |
| --- | --- |
| 344–345 | Start the manual entry’s custom checks and invoke the inherited cleaning hook. |
| 346 | Use the same saved draft and Monday–Sunday check as suggestions. Only the validation side effect is needed here. |
| 347 | Compare identities only when editing an existing object with a primary key. |
| 348 | Read the original manual row by its internal key. A missing row gives None. |
| 349–350 | Stop an update if the saved row has disappeared. |
| 351 | Compare two tuples. Either a different parent or a different UUID makes them unequal. |
| 352 | Refuse a change of identity. SQLite also checks this when an update bypasses the model. |

#### What can a later feature rely on?

The original UUID continues to identify the same manual save. A new project or amount cannot be used to disguise a move to a different sheet. The schema can store changed details on a draft. Whether the employee may edit or delete manual work later remains a business decision.

#### Why the same idea appears twice

- A normal model save goes through `full_clean()` and can return a useful ValidationError.

- A direct queryset update bypasses that method. A trigger can still stop the change.

- The signed-in user is known to a Django request. A future view must verify the employee’s right to make that change.

> **Self-check** · If the manual and suggestion records were given their own independent employee fields, how many places would you need to update when checking the owner? Using one parent keeps the answer consistent.

<!-- page -->

<a id="chapter-11"></a>

## 11 · Django migrations and their purpose

A model describes the structure Django expects today. A migration provides steps that take an existing database from one version to the next. Changing a Python class alone cannot add a column to an existing SQLite file.

| Portal migration | What it contributes |
| --- | --- |
| [0001_initial](../../../../portal/migrations/0001_initial.py) | PB-01 employee and manager profiles and weekly sheets. |
| [0002_sqlite_integrity](../../../../portal/migrations/0002_sqlite_integrity.py) | SQLite checks for conflicting roles and excessive precision in recorded totals. |
| [0003_pb02_data](../../../../portal/migrations/0003_pb02_data.py) | Calendar, Jira, schedule and suggestion tables. |
| [0004_pb02_integrity](../../../../portal/migrations/0004_pb02_integrity.py) | Checks for matching sources, draft weeks and protected links. |
| [0005_pb03_storage](../../../../portal/migrations/0005_pb03_storage.py) | The new fields, decision states, manual table, starting amounts and trigger changes. |

### How the earlier implementation reached 0005

1. Model changes led Django to generate one migration. The developer named the new file `0005_pb03_storage.py` and included the custom copying and trigger operations.

2. SQLite needed to rebuild tables. Dependent triggers were suspended inside the migration and then restored.

3. The migration copied each old total into its opening amount, installed the new checks and kept all suggestions unconfirmed.

4. The project now records 0005 as applied. There is no reason to migrate the project database again to study these steps.

> **Reading order** · This section follows lines 1–40 and 62–134 of 0005. The SQL conditions on lines 43–59 are used by the trigger calls on lines 135–184. Read both together in section 13, followed by the reversal guard at line 185.

<!-- page -->

### Find the older trigger definitions

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L1-L21) · Lines 1–21**

```python
# Generated by Django 6.0.11 on 2026-12-15 10:55

from importlib import import_module

import django.core.validators
import django.db.models.deletion
import django.db.models.functions.math
from django.db import migrations, models
from django.db.migrations.exceptions import IrreversibleError


# SQLite replaces tables when constraints change. Suspend the triggers on
# those tables AND the Calendar/Jira triggers that refer to them. Reuse the
# frozen definitions from the earlier migrations in both directions.
pb01 = import_module("portal.migrations.0002_sqlite_integrity")
pb02 = import_module("portal.migrations.0004_pb02_integrity")
previous_guards = [
    op for op in pb01.Migration.operations + pb02.Migration.operations
    if isinstance(op, migrations.RunSQL)
    and op.reverse_sql.startswith(("DROP TRIGGER portal_timesheet_", "DROP TRIGGER pb02_"))
]
```

| Lines | How to read the code |
| --- | --- |
| 1 | Django recorded its version and generation time. This comment identifies the generated file. |
| 3 | `import_module` loads a Python module by text name. The numeric migration filenames make this convenient. |
| 5–7 | The generated definitions need Django’s validators, foreign key deletion behaviour and database math functions. |
| 8 | Import migration operations and model field definitions. |
| 9 | Import the specific exception raised when reversing would lose information. |
| 12–14 | The comment explains the SQLite risk. Some triggers belong to rebuilt tables. Others run on source tables but refer to a table being replaced. |
| 15–16 | Load the historical PB-01 and PB-02 migration modules so this version uses the same trigger SQL. |
| 17–18 | A list comprehension visits operations in both older migrations. |
| 19 | Keep only `RunSQL` operations. Python data checks are different operations. |
| 20–21 | Check the beginning of each reverse command. Keep the two weekly precision triggers and seven PB-02 triggers. Four profile triggers stay installed throughout. |

> **Why preserve the exact definitions?** · Rebuilding a table can drop its triggers. A trigger left on a different table can also refer to a temporarily missing table. Removing the affected nine in a controlled order and restoring them protects both earlier features.

<!-- page -->

### Copy earlier hours and protect a downgrade

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L24-L40) · Lines 24–40**

```python
def copy_opening_hours(apps, schema_editor):
    sheets = apps.get_model("portal", "Timesheet").objects.using(schema_editor.connection.alias)
    # A single update avoids changing the old updated_at timestamps.
    sheets.update(opening_hours=models.F("total_hours"))


def check_safe_reversal(apps, schema_editor):
    alias = schema_editor.connection.alias
    manual = apps.get_model("portal", "ManualTimesheetEntry").objects.using(alias)
    suggestions = apps.get_model("portal", "TimesheetSuggestion").objects.using(alias)
    sheets = apps.get_model("portal", "Timesheet").objects.using(alias)
    if (
        manual.exists()
        or suggestions.exclude(confirmation_status="unconfirmed").exists()
        or sheets.exclude(opening_hours=models.F("total_hours")).exists()
    ):
        raise IrreversibleError("PB-02 cannot preserve the recorded PB-03 data. Keep the current database.")
```

| Lines | How to read the code |
| --- | --- |
| 24 | Django supplies the historical app registry and the schema editor to this function. |
| 25 | `get_model` selects Timesheet as it exists at this point in the migration. `using` selects the same database connection as the migration. |
| 26–27 | `F("total_hours")` reads each row’s own total inside SQLite. One update copies every amount without calling model save or changing update timestamps. |
| 30–31 | Define the reverse safety check and identify the database alias. |
| 32–34 | Build querysets for manual entries, suggestions and weekly sheets using historical versions of the models. |
| 35–36 | Stop reversal if even one manual entry exists. PB-02 has nowhere to keep it. |
| 37 | `exclude` removes rows that match its condition. A remaining reviewed row cannot fit the old unconfirmed-only constraint. |
| 38 | Compare opening and recorded hours within each sheet. A difference means reversing could lose the starting amount. |
| 39–40 | If any condition was true, raise IrreversibleError before dismantling the storage. |

#### Why use historical models?

A later developer may rename a field in the live model. An old migration still needs the columns that existed at its own step. The registry gives that version. A direct import of the newest Timesheet could make an old upgrade fail.

> **Example** · TS01, TS02, TS03 and TS04 require four different opening amounts. A constant zero default alone would lose their starting balances. The field expression copies 6.00, 4.00, 7.00 and 2.00 individually.

<!-- page -->

### Start the schema change

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L62-L88) · Lines 62–88**

```python
class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0004_pb02_integrity'),
    ]

    operations = [
        *[migrations.RunSQL(op.reverse_sql, op.sql) for op in previous_guards],
        migrations.CreateModel(
            name='ManualTimesheetEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('activity_date', models.DateField()),
                ('project_name', models.CharField(max_length=100)),
                ('hours', models.DecimalField(decimal_places=2, max_digits=5, validators=[django.core.validators.MinValueValidator(0)])),
                ('save_id', models.UUIDField(help_text='Reuse this identifier when retrying the same save.')),
            ],
        ),
        migrations.RemoveConstraint(
            model_name='timesheetsuggestion',
            name='suggestion_unconfirmed',
        ),
        migrations.AddField(
            model_name='timesheet',
            name='opening_hours',
            field=models.DecimalField(decimal_places=2, default=0, editable=False, help_text='Recorded hours that predate individual entries.', max_digits=5),
        ),
```

| Lines | How to read the code |
| --- | --- |
| 62 | Define the migration class Django will load. |
| 64–66 | Declare 0004 as the dependency. It must exist before 0005 runs. |
| 68–69 | Begin the ordered operations. The star unpacks a list. Swapping each operation’s forward and reverse SQL makes the old DROP command run first. On reversal this order is undone. |
| 70–72 | Start creating ManualTimesheetEntry and its field list. |
| 73 | BigAutoField provides an increasing numeric primary key. Django supplies it automatically. `serialize=False` leaves it out of ordinary field serialization as a separate value. |
| 74–75 | Declare the work date and the 100-character project. |
| 76 | Declare five total decimal digits, two fractional digits and the nonnegative validator. |
| 77–79 | Add the save UUID with help text and finish the table definition. The parent link follows on lines 116–120. |
| 80–83 | Remove the old rule `suggestion_unconfirmed`. Otherwise the database would reject every confirmation and rejection. |
| 84–88 | Add the protected opening field to the existing sheet. Its initial default is zero. Line 133 later fills it for existing records. |

> **Order matters** · Removing the old rule is only part of the change. The next steps add the fields that the new decision constraint will inspect.

<!-- page -->

### Change fields and build the new checks

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L89-L109) · Lines 89–109**

```python
        migrations.AddField(
            model_name='timesheetsuggestion',
            name='final_hours',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True, validators=[django.core.validators.MinValueValidator(0)]),
        ),
        migrations.AddField(
            model_name='timesheetsuggestion',
            name='final_project_name',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AlterField(
            model_name='timesheetsuggestion',
            name='confirmation_status',
            field=models.CharField(choices=[('unconfirmed', 'Unconfirmed'), ('confirmed', 'Confirmed'), ('rejected', 'Rejected')], default='unconfirmed', max_length=16),
        ),
        migrations.AddConstraint(
            model_name='timesheet',
            constraint=models.CheckConstraint(condition=models.Q(('opening_hours', django.db.models.functions.math.Round('opening_hours', 2)), ('opening_hours__range', (0, 168))), name='valid_opening_hours'),
        ),
        migrations.AddConstraint(
            model_name='timesheetsuggestion',
```

| Lines | How to read the code |
| --- | --- |
| 89–93 | Add the nullable final duration to existing suggestions. Leaving it NULL preserves every untouched PB-02 record. |
| 94–98 | Add the optional final project. Existing rows receive empty text. |
| 99–103 | Alter the existing status field. Preserve the default and add Confirmed and Rejected choices. This operation does not review any records. |
| 104–107 | Add `valid_opening_hours`. Both range and precision must hold. The migration stores the same Round expression used in the model. |
| 108–109 | Start adding the decision constraint to TimesheetSuggestion. The full generated condition follows on the next page. |

#### Reading Django’s generated syntax

`model_name` identifies the model in the migration state. `name` identifies a field or a constraint. A `field` value describes the whole database field, including its options. Django often writes a long expression on one line. Read the field name first, then its type, then the arguments.

> **Why keep the old default?** · PB-02 creates rows from sources without an employee decision. A confirmed default would conflict with the new insertion trigger and misrepresent the source.

<!-- page -->

### Finish the constraints and restore old guards

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L110-L134) · Lines 110–134**

```python
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('confirmation_status', 'confirmed'), ('final_hours__isnull', False), ('final_project_name__regex', '\\S')), models.Q(('confirmation_status__in', ['unconfirmed', 'rejected']), ('final_hours__isnull', True), ('final_project_name', '')), _connector='OR'), name='valid_suggestion_decision', violation_error_message='Only confirmed suggestions require final hours and a project.'),
        ),
        migrations.AddConstraint(
            model_name='timesheetsuggestion',
            constraint=models.CheckConstraint(condition=models.Q(('final_hours__isnull', True), models.Q(('final_hours', django.db.models.functions.math.Round('final_hours', 2)), ('final_hours__gte', 0), ('final_hours__lt', 1000)), _connector='OR'), name='valid_final_hours'),
        ),
        migrations.AddField(
            model_name='manualtimesheetentry',
            name='timesheet',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='manual_entries', to='portal.timesheet'),
        ),
        migrations.AddConstraint(
            model_name='manualtimesheetentry',
            constraint=models.UniqueConstraint(fields=('timesheet', 'save_id'), name='unique_manual_save'),
        ),
        migrations.AddConstraint(
            model_name='manualtimesheetentry',
            constraint=models.CheckConstraint(condition=models.Q(('hours', django.db.models.functions.math.Round('hours', 2)), ('hours__gte', 0), ('hours__lt', 1000)), name='valid_manual_hours'),
        ),
        migrations.AddConstraint(
            model_name='manualtimesheetentry',
            constraint=models.CheckConstraint(condition=models.Q(('project_name__regex', '\\S')), name='manual_project_required', violation_error_message='Enter a project for the manual entry.'),
        ),
        migrations.RunPython(copy_opening_hours, migrations.RunPython.noop),
        *previous_guards,
```

| Lines | How to read the code |
| --- | --- |
| 110–111 | The generated OR expression encodes the two valid shapes from section 10. One shape needs final values. The other requires empty values. |
| 112–115 | Allow missing final hours where legal. Otherwise check decimal width, sign and precision. |
| 116–120 | Add the required Timesheet link. PROTECT prevents Django deleting a sheet that has manual entries. `manual_entries` gives the reverse name. |
| 121–124 | Create the unique sheet and save ID pair. Without it a retry could insert a second row. |
| 125–128 | Create the database check for manual duration. Bulk inserts still face this rule. |
| 129–132 | Require meaningful project text. The generated string escapes the backslash used in the regular expression. |
| 133 | Run the opening-hours copy now. The reverse function `noop` does nothing because the original total was retained. |
| 134 | Unpack and run all nine old guard definitions after rebuilding. Their reverse operations remove them before a reverse rebuild. |

> **Next** · The new SQLite rules use an existing helper from 0004. Read section 13 for each new trigger and the final reverse-only check.

<!-- page -->

<a id="chapter-12"></a>

## 12 · Validation and constraints

Imagine the employee tries to confirm JT02 while its hours are missing. Django and SQLite protect different parts of this operation.

| Layer | How it works | Example failure |
| --- | --- | --- |
| Field validation | Check type, required fields, decimal digits and validators. | A manual duration of –1 or 1.234 fails. |
| Model cleaning | `clean()` compares fields and related rows. | The parent has become Pending review. |
| Model constraints | `full_clean()` evaluates declared checks and uniqueness under normal saves. | Confirmed with missing final hours fails. |
| SQLite constraints | The table checks every inserted or updated value, including a bulk write. | A repeated manual save ID on one sheet violates uniqueness. |
| SQLite triggers | Check previous values and related tables at write time. | A reviewed row cannot be moved to another sheet. |

### Existing PB-01 and PB-02 checks still matter

- `unique_employee_week`, `week_starts_monday`, `valid_status` and `valid_week_hours` protect the parent. One employee cannot have two sheets for the same Monday.

- `unique_meeting_day`, `meeting_ends_later` and `valid_meeting_response` protect meetings. `unique_task_day` and `valid_logged_hours` protect Jira inputs.

- `unique_employee_weekday`, `valid_weekday` and `valid_working_hours` constrain schedules. Monday is 0 here. ISO weekday numbering for the sheet check uses 1 for Monday.

- `unique_sheet_source_day`, `valid_source_type`, `valid_suggestion_label` and `valid_suggested_hours` still protect PB-02 rows.

> **Predict the exception** · Calling the model’s save normally gives ValidationError on bad input. A queryset update or bulk insert can skip the Python hook. The database can still raise IntegrityError. This is why many tests exercise both routes.

<!-- page -->

### Which hours can this database store?

| Field | Format and range | Meaning |
| --- | --- | --- |
| `total_hours` and `opening_hours` | Five digits, two decimal places, 0–168 | The existing weekly range also protects the opening amount. |
| `working_hours` | Four digits, two decimal places, 0–24 | Scheduled hours on that weekday. |
| `logged_hours` and `suggested_hours` | Four digits, two decimal places, 0–24 or NULL | Unknown values can remain unresolved. |
| `final_hours` | Five digits, two decimal places, 0–999.99 when present | Required only for Confirmed. |
| Manual `hours` | Five digits, two decimal places, 0–999.99 | Every saved manual row needs an amount. |

#### Apply the rules to a proposed confirmation

| Final values | Storage check | Reason |
| --- | --- | --- |
| NULL, Portal | Fails | There is no numeric duration. |
| 2.50, spaces only | Fails | The project has no non-whitespace character. |
| 2.505, Portal | Fails | The duration has more than two fractional digits. |
| 0.00, Portal | Passes | Zero is representable. Business acceptance is still open. |
| 25.00, Portal | Passes | The BA has not approved a new 24-hour cap on manual or final values. |
| 1000.00, Portal | Fails | It exceeds the five-digit format with two decimal places. |

The 999.99 ceiling comes from field width. It does not describe a possible working day. The existing weekly field cannot store more than 168.00. The new schema does not check the sum of all entries against a daily or weekly limit.

> **Exam answer** · A field’s capacity describes what can be represented. A business rule describes what an employee may submit. These limits can differ.

<!-- page -->

<a id="chapter-13"></a>

## 13 · SQLite triggers and compatibility

A **trigger** runs automatically when a specified SQL operation reaches a table. A **constraint** checks which values a table may contain. Triggers can also consult a previous row or another table.

**[portal/migrations/0004_pb02_integrity.py](../../../../portal/migrations/0004_pb02_integrity.py#L40-L50) · Lines 40–50**

```python
def guard(name, event, table, condition, message):
    return migrations.RunSQL(
        sql=f"""
            CREATE TRIGGER {name} BEFORE {event} ON {table}
            WHEN {condition}
            BEGIN
                SELECT RAISE(ABORT, '{message}');
            END;
        """,
        reverse_sql=f"DROP TRIGGER {name}",
    )
```

| Lines | How to read the code |
| --- | --- |
| 40–42 | PB-02’s existing helper takes a name, event, table, condition and message. It returns a Django RunSQL operation. The f-string inserts the definitions supplied by the migration. |
| 43–44 | Create a named trigger before INSERT, UPDATE or DELETE. WHEN tells SQLite which condition should stop the write. |
| 45–48 | `RAISE(ABORT, ...)` stops the offending SQL statement and supplies the reason. The application still needs a transaction for multiple dependent writes. |
| 49–50 | Provide the matching DROP command for reversal. |

### Thirteen existing triggers

| Count | Original names, paired suffixes | Purpose |
| --- | --- | --- |
| 4 | `portal_employeeprofile_user_id_` and `portal_managerprofile_user_id_` with insert and update | An account cannot hold both portal roles. |
| 2 | `portal_timesheet_total_hours_` with insert and update | Reject excess decimal precision on the saved total. |
| 2 | `pb02_suggestion_` with insert and update | Require a matching employee, source, date and draft. |
| 4 | `pb02_calendar_` and `pb02_jira_` with delete and update | Protect referenced activities and their identifying fields. |
| 1 | `pb02_sheet_update` | Protect owner and week when suggestions exist. |

All 13 definitions matched the backup. Migration 0005 adds nine more, giving **22 SQLite triggers** in this database.

<!-- page -->

### Three reusable SQL conditions in 0005

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L43-L59) · Lines 43–59**

```python
MANUAL_DRAFT = """
    SELECT 1 FROM portal_timesheet t
    WHERE t.id = NEW.timesheet_id AND t.status = 'draft'
      AND NEW.activity_date BETWEEN t.week_start AND date(t.week_start, '+6 days')
"""

# IS NOT also catches changes to and from a NULL suggested duration.
SOURCE_CHANGED = """
    OLD.activity_name IS NOT NEW.activity_name OR OLD.project_name IS NOT NEW.project_name
    OR OLD.suggested_hours IS NOT NEW.suggested_hours
    OR OLD.suggestion_label IS NOT NEW.suggestion_label
    OR OLD.warning_message IS NOT NEW.warning_message
"""

LOCKED_SHEET = """
    EXISTS (SELECT 1 FROM portal_timesheet WHERE id = OLD.timesheet_id AND status != 'draft')
"""
```

| Lines | How to read the code |
| --- | --- |
| 43–44 | `MANUAL_DRAFT` is a SQL fragment. SELECT 1 asks for a matching row. `t` is the short table alias used below. |
| 45 | The proposed sheet must both match the parent key and currently have Draft status. |
| 46–47 | BETWEEN includes both endpoints. SQLite’s date function adds six days for Sunday. The triple quotes end the Python string. |
| 49–50 | `SOURCE_CHANGED` compares the stored version OLD with the proposed version NEW. IS NOT handles NULL safely. |
| 51 | Detect a title or original project change. |
| 52 | Detect a changed suggested duration, including a change to or from an unknown value. |
| 53–55 | Detect a changed label or warning. Any one change makes the combined OR condition true. |
| 57–59 | `LOCKED_SHEET` asks whether the parent of the row being removed is outside Draft. DELETE has an OLD row but no NEW version. |

> **NULL example** · If the old duration is NULL and the new value is 2.00, an ordinary SQL inequality can give an unknown answer. IS NOT detects the change. That matters for JT02, where the source supplied no duration.

These three strings are definitions. The calls on the following pages place them inside actual triggers. If they were missing, the migration could not construct those rules.

<!-- page -->

### Protect the parent sheet and initial state

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L135-L155) · Lines 135–155**

```python
        pb02.guard(
            "pb03_opening_insert", "INSERT", "portal_timesheet",
            "NEW.opening_hours != NEW.total_hours",
            "A new sheet must preserve its initial recorded hours",
        ),
        pb02.guard(
            "pb03_opening_update", "UPDATE", "portal_timesheet",
            "OLD.opening_hours != NEW.opening_hours",
            "Opening hours cannot be overwritten",
        ),
        pb02.guard(
            "pb03_sheet_update", "UPDATE", "portal_timesheet",
            """(OLD.employee_id != NEW.employee_id OR OLD.week_start != NEW.week_start)
               AND EXISTS (SELECT 1 FROM portal_manualtimesheetentry WHERE timesheet_id = OLD.id)""",
            "Cannot change the owner or week of a sheet with manual work",
        ),
        pb02.guard(
            "pb03_suggestion_insert", "INSERT", "portal_timesheetsuggestion",
            "NEW.confirmation_status != 'unconfirmed'",
            "New suggestions must start unconfirmed",
        ),
```

| Lines | How to read the code |
| --- | --- |
| 135–136 | Call the PB-02 helper to create `pb03_opening_insert` before a Timesheet insert. |
| 137–139 | Reject a mismatch between the initial total and opening balance. Without this, a bulk import could forget its earlier work. |
| 140–141 | Install `pb03_opening_update` on sheet updates. |
| 142–144 | Reject changes to the protected starting amount. The saved total can still change under its own checks. |
| 145–146 | Install `pb03_sheet_update` on the same parent table. |
| 147–150 | If owner or Monday changes, look for manual rows under the old ID. Abort when they exist. The old PB-02 sheet trigger only considers suggestions. |
| 151–152 | Install `pb03_suggestion_insert` for new suggestion rows. |
| 153–155 | Require the exact stored value unconfirmed, even if an import supplies otherwise valid final values. |

> **Connections** · A new empty PB-02 draft starts at 0.00 for both amounts. A fresh PB-01 import of TS04 starts at 2.00 for both. The same insertion rule supports both paths.

<!-- page -->

### Stop a reviewed suggestion losing its source

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L156-L169) · Lines 156–169**

```python
        pb02.guard(
            "pb03_suggestion_update", "UPDATE", "portal_timesheetsuggestion",
            f"""OLD.timesheet_id != NEW.timesheet_id OR OLD.activity_date != NEW.activity_date
                OR OLD.source_type != NEW.source_type
                OR OLD.source_reference_id != NEW.source_reference_id
                OR (OLD.confirmation_status != 'unconfirmed' AND NEW.confirmation_status = 'unconfirmed')
                OR (NEW.confirmation_status != 'unconfirmed' AND ({SOURCE_CHANGED}))""",
            "Keep the original suggestion and edit the final values",
        ),
        pb02.guard(
            "pb03_suggestion_delete", "DELETE", "portal_timesheetsuggestion",
            f"OLD.confirmation_status != 'unconfirmed' OR {LOCKED_SHEET}",
            "Only unreviewed draft suggestions can be removed",
        ),
```

| Lines | How to read the code |
| --- | --- |
| 156–157 | Install `pb03_suggestion_update`. The condition checks the proposed row against its saved version. |
| 158 | Refuse a different parent or activity day. Either change could attach the decision to different work. |
| 159–160 | Refuse a different source type or reference, even when a matching alternative source exists. |
| 161 | Refuse to reset a reviewed row to the disposable PB-02 Unconfirmed state. |
| 162 | When a row will be reviewed, apply the SOURCE_CHANGED condition. The parentheses group the OR comparisons before the AND check. |
| 163–164 | Pass the message to the trigger helper. The database rejects the write as one statement. |
| 165–166 | Install `pb03_suggestion_delete` on the suggestion table. |
| 167–169 | Reject removal of a reviewed row or any suggestion on a locked sheet. PB-02 can still remove an obsolete unreviewed draft row. |

#### Where the protection ends

The trigger protects the source evidence and prevents a reset to Unconfirmed. It does not keep every previous decision, compare two already reviewed versions or decide who may change a review. Reopening would need an agreed design if the team approves D3.

> **Why a deletion check?** · A rejected suggestion contributes no hours, but the fact that the employee rejected it is information. Removing it could let the generator propose it again as new work.

<!-- page -->

### Protect manual work and stop unsafe reversal

**[portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py#L170-L186) · Lines 170–186**

```python
        pb02.guard(
            "pb03_manual_insert", "INSERT", "portal_manualtimesheetentry",
            f"NOT EXISTS ({MANUAL_DRAFT})",
            "Manual work requires a matching draft week",
        ),
        pb02.guard(
            "pb03_manual_update", "UPDATE", "portal_manualtimesheetentry",
            f"""OLD.timesheet_id != NEW.timesheet_id OR OLD.save_id != NEW.save_id
                OR NOT EXISTS ({MANUAL_DRAFT})""",
            "Manual work must keep its draft week and save identifier",
        ),
        pb02.guard(
            "pb03_manual_delete", "DELETE", "portal_manualtimesheetentry",
            LOCKED_SHEET, "Manual work on a locked sheet cannot be removed",
        ),
        migrations.RunPython(migrations.RunPython.noop, check_safe_reversal),
    ]
```

| Lines | How to read the code |
| --- | --- |
| 170–171 | Install `pb03_manual_insert` before a manual entry is created. |
| 172–174 | NOT EXISTS turns a missing valid parent or date match into a reason to reject the insert. |
| 175–176 | Install `pb03_manual_update` for the proposed replacement values. |
| 177 | Compare the previous and proposed sheet keys and save identifiers. Neither identity may move. |
| 178–180 | Also check the current draft and date. An old object cannot write through a newly locked parent. |
| 181–182 | Install `pb03_manual_delete`. |
| 183–184 | Reject a deletion on a locked week. Draft deletion permission in an employee interface remains undecided. |
| 185–186 | Finish with a RunPython step. The forward direction does nothing. During reversal the opposite order makes `check_safe_reversal` run first, before any PB-03 records can be lost. |

**What would break without these checks?** A bulk update could move manual work, bypass the draft check or free an identifier for a duplicate save. An unsafe downgrade could discard a manual table that PB-02 cannot represent.

> **Count the guards** · Two opening triggers, one owner/week trigger, three suggestion triggers and three manual triggers make nine. Line 185 is a migration operation, not a tenth trigger.

<!-- page -->

<a id="chapter-14"></a>

## 14 · Confirmed, corrected and rejected suggestions

The label **Edited** describes something the employee might do. The database has three stored states. A correction can be seen by comparing the final values with the original fields on a confirmed row.

| Example row | Original source | Stored decision | Final values |
| --- | --- | --- | --- |
| Monday MT01 | Portal, 0.50 | Confirmed | Portal, 0.50 |
| Monday JT01 | Portal, 3.00 | Confirmed after correction | Portal, 2.50 |
| Monday JT02 | Portal, unknown | Rejected | Empty project and NULL hours |
| Friday JT01 | Portal, 1.50 | Unconfirmed | Empty project and NULL hours |

These are the states in the isolated worked example. The shared database still holds all 14 suggestions as Unconfirmed.

### A different test changes the project too

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L72-L80) · Lines 72–80**

```python
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_hours = Decimal("2.50")
        self.task.final_project_name = "Test project"
        self.task.save()
        self.task.save()
        self.task.refresh_from_db()
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual((self.task.final_project_name, self.task.final_hours), ("Test project", Decimal("2.50")))
        self.assertEqual(self.sheet.suggestions.filter(confirmation_status="confirmed").count(), 1)
```

The test places Test project in the final project field. Even after two saves, Portal remains the source project. The original estimate is available for a later side-by-side comparison. One row has one current set of final values.

### What a correction cannot do here

A confirmed duration can fill a missing suggestion. The original blank duration is still missing in the source columns. Rejection requires no duration. A row cannot keep final values while Unconfirmed or Rejected.

> **D1 and D3** · The database does not currently represent a separately saved, unconfirmed correction. It also prevents a reviewed row falling back into PB-02’s refreshable state. The team still needs to decide how saving and reopening should work.

<!-- page -->

<a id="chapter-15"></a>

## 15 · Manual timesheet entry storage

Imagine Ravi did 1.25 hours of Portal work on Tuesday 8 December. There is no corresponding meeting or Jira worklog. A manual row records that activity without inventing a source.

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L42-L48) · Lines 42–48**

```python
    def manual(self, **changes):
        values = dict(
            timesheet=self.sheet, activity_date=date(2026, 12, 8), project_name="Portal",
            hours=Decimal("1.25"), save_id=uuid4(),
        )
        values.update(changes)
        return ManualTimesheetEntry(**values)
```

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L139-L149) · Lines 139–149**

```python
    def test_manual_work_uses_the_sheet_owner_and_no_suggestion(self):
        entry = self.manual()
        entry.save()
        stored = self.sheet.manual_entries.get()
        self.assertEqual(stored.timesheet.employee, self.employee)
        self.assertEqual(stored.activity_date, date(2026, 12, 8))
        self.assertEqual((stored.project_name, stored.hours), ("Portal", Decimal("1.25")))
        self.assertFalse(self.other.manual_entries.exists())
        self.assertEqual(self.sheet.suggestions.count(), 9)
        with self.assertRaises(ProtectedError):
            self.sheet.delete()
```

### Follow the stored row

1. The helper builds a dictionary with the sheet, Tuesday’s date, Portal, 1.25 and a UUID. `Decimal("1.25")` creates an exact decimal from text.

2. `values.update(changes)` lets a test replace any default. `**values` unpacks the dictionary into named arguments for the model.

3. Constructing the instance only creates a Python object. `entry.save()` performs validation and writes to the separate test database.

4. The reverse relationship retrieves the stored entry. Following `timesheet.employee` reaches E01. E02’s sheet has no manual row.

5. The number of suggestions stays at nine. The protected foreign key prevents deleting a parent that still contains manual work.

> **An hour is 60 minutes** · 1.25 hours means 1 hour and 15 minutes. A decimal fraction of 0.25 times 60 equals 15. This matters when reading the example in a viva.

Future form handling must validate an employee’s input and reuse the identifier on retries. This helper creates test data only.

<!-- page -->

<a id="chapter-16"></a>

## 16 · Duplicate prevention

The project answers three separate questions. Is this the same week, the same source activity or a retry of the same manual save?

| Database rule | Fields compared | Example |
| --- | --- | --- |
| `unique_employee_week` | Employee and Monday | Two dates in one week can reuse the same sheet. |
| `unique_sheet_source_day` | Sheet, source type, reference and activity date | Monday JT01 and Friday JT01 are different rows. |
| `unique_manual_save` | Sheet and save UUID | The same UUID on the same week cannot insert a second manual row. |

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L180-L189) · Lines 180–189**

```python
    def test_repeated_manual_identifier_is_unique_per_sheet(self):
        key = uuid4()
        self.manual(save_id=key).save()
        with self.assertRaises(ValidationError):
            self.manual(save_id=key).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ManualTimesheetEntry.objects.bulk_create([self.manual(save_id=key, hours=2)])
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))
        self.manual(save_id=key, timesheet=self.other).save()
        self.assertEqual(self.other.manual_entries.count(), 1)
```

### Read the retry experiment

The test creates a UUID once. The second normal save raises ValidationError. A bulk insert using the same key but a different number of hours raises IntegrityError. Reading the original row still gives 1.25. The other sheet may use the same UUID because uniqueness is scoped to the sheet.

A UUID is a long identifier. In a later request flow, generating a fresh UUID for every retry would defeat this protection. A future handler needs to associate the identifier with the same intended save and check whether a retry sent different data.

> **Common misconception** · Two manual entries on Tuesday for Portal do not automatically describe the same work. There is no unique date/project constraint. D4 still needs a business answer for intentional similar entries.

<!-- page -->

<a id="chapter-17"></a>

## 17 · Preserve the original suggestions

PB-02 already checks the saved status when it refreshes a draft. These excerpts show where the PB-03 storage choices fit the existing generator.

**[portal/suggestions.py](../../../../portal/suggestions.py#L102-L116) · Lines 102–116**

```python
    for source, reference, day, details in source_rows(draft, now):
        row, created = draft.suggestions.get_or_create(
            source_type=source, source_reference_id=reference, activity_date=day,
            defaults=details,
        )
        active_ids.append(row.pk)
        if created or row.confirmation_status != "unconfirmed":
            continue
        changed = []
        for field, value in details.items():
            if getattr(row, field) != value:
                setattr(row, field, value)
                changed.append(field)
        if changed:
            row.save(update_fields=changed)
```

**[portal/suggestions.py](../../../../portal/suggestions.py#L118-L122) · Lines 118–122**

```python
    # Remove only obsolete draft suggestions, never their source records.
    obsolete = draft.suggestions.filter(confirmation_status="unconfirmed").exclude(pk__in=active_ids)
    # Avoid taking a SQLite write lock on unchanged weeks.
    if obsolete.exists():
        obsolete.delete()
```

| Lines | How to read the code |
| --- | --- |
| 102–106 | For each eligible source, `get_or_create` looks under this draft for the type, reference and date. The defaults supply source details only when creating a missing row. |
| 107 | Keep the row ID in the set of activities seen during this refresh. |
| 108–109 | A newly created row already has the correct values. A reviewed row must keep its evidence. `continue` skips the remaining update logic in both cases. |
| 110–116 | Collect changes for an untouched row. `setattr` assigns each changed attribute and `update_fields` restricts which columns are saved. |
| 118–122 | Find only Unconfirmed rows whose IDs are no longer active. Delete those obsolete suggestions. The original meeting or Jira activity remains in its source table. |

### Why this matters in the sample

Test 04 makes JT02 inactive and changes JT01 in Jira. After two refreshes, the rejected row still exists and the confirmed source project and 3.00 hours are intact. Seven of the nine suggestions remain unconfirmed.

> **Screen limitation** · `week_summary` reads only Unconfirmed rows. A reviewed record can still be present in SQLite while absent from that particular list. A future screen will need to retrieve reviewed rows and manual work separately.

<!-- page -->

<a id="chapter-18"></a>

## 18 · Recorded hours calculation support

The actual test below answers the opening question. It uses separate sets of confirmed suggestions and manual entries. It calculates an answer in a local Python variable.

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L258-L272) · Lines 258–272**

```python
    def test_worked_example_can_be_summed_without_changing_the_cached_total(self):
        self.sheet.suggestions.filter(source_reference_id="MT01").update(
            confirmation_status="confirmed", final_hours=Decimal("0.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(pk=self.task.pk).update(
            confirmation_status="confirmed", final_hours=Decimal("2.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(source_reference_id="JT02").update(confirmation_status="rejected")
        self.manual().save()
        confirmed = self.sheet.suggestions.filter(confirmation_status="confirmed")
        manual = self.sheet.manual_entries.all()
        self.sheet.refresh_from_db()
        total = self.sheet.opening_hours + sum(r.final_hours for r in confirmed) + sum(r.hours for r in manual)
        self.assertEqual(total, Decimal("4.25"))
        self.assertEqual(self.sheet.total_hours, 0)  # Recalculation belongs to a later stage.
```

| Step in the test | Contribution | Running sum |
| --- | --- | --- |
| Fresh draft opening | 0.00 | 0.00 |
| MT01, confirmed | +0.50 | 0.50 |
| Monday JT01, corrected | +2.50 | 3.00 |
| JT02, rejected | 0.00 | 3.00 |
| Tuesday manual work | +1.25 | **4.25** |
| Friday JT01, still unconfirmed | 0.00 | **4.25** |

**Line 271 expects 4.25. Line 272 expects 0.** The test computed 4.25 hours, equivalent to 4 hours 15 minutes. It never assigned the result to `sheet.total_hours`. The existing page continues to read the stored zero.

The existing [Django admin](../../../../portal/admin.py) still lets authorised staff change `total_hours`. A future calculation could overwrite a staff correction. The team needs to decide how to keep those adjustments.

> **TS04 exercise** · On a copy of the old draft, 2.00 opening + 1.25 genuinely new work would give 3.25. Reusing the previous calculated total as the next opening balance would count work twice. A later stage must update the entries and total together.

<!-- page -->

<a id="chapter-19"></a>

## 19 · Database backup and recovery

The [implementation report](../../../audits/PB03/Archive/Stage-02-Database-Report.md) records a backup made through SQLite’s backup facility before migration 0005. Its location is outside the Git repository. The backup and current database represent different stages.

```text
%LOCALAPPDATA%\SmartTime\Backups\PB03-Stage02-20261215-162342\before-0005.sqlite3
```

### Verify the existing copy without changing it

```powershell
$folder = Join-Path $env:LOCALAPPDATA 'SmartTime\Backups\PB03-Stage02-20261215-162342'
$backup = Join-Path $folder 'before-0005.sqlite3'
Get-FileHash -LiteralPath $backup -Algorithm SHA256
```

The verified backup SHA-256 fingerprint is shown below. Matching the fingerprint checks the file’s bytes. Comparing the old columns and running integrity checks verifies the records after a schema change.

```text
5b390c3520e26202b794ac55004ebf21867ce4021a4b33a37684faf5e0fc45ea
```

### Recovery procedure for a future problem

1. Stop writes. Preserve the current file and any later work before considering a restore. Keep database copies outside version control.

2. Validate the backup fingerprint. Open a separate recovery copy with the matching PB-02 schema and compatible code. Never practise on the live project file.

3. Check the migration history, foreign keys, SQLite integrity, totals, source links and row counts. Compare post-backup changes before choosing a replacement.

4. Rehearse the upgrade on that separate copy. Confirm that current records can be retained. An old backup alone cannot restore work saved after it was made.

> **Downgrade protection** · The earlier rehearsal succeeded on a disposable copy without new decisions. With a decision and a manual row present, the downgrade was blocked. This guide performed only read-only comparisons on the project database.

<!-- page -->

### Evidence from the actual database

The read-only comparison checked the original columns of every existing portal row, including timestamps and public references. SQLite returned `ok` for its integrity check and no foreign key violations.

| Measure | Before 0005 | Current snapshot |
| --- | --- | --- |
| Manager / employee profiles | 2 / 3 | 2 / 3 |
| Weekly sheets | 10 | 10 |
| Calendar meetings | 12 | 12 |
| Jira activity records | 11 | 11 |
| Schedule rows | 21 | 21 |
| Unconfirmed suggestions | 14 | 14 |
| Reviewed suggestions | 0 | 0 |
| Manual entries | No table | 0 |
| Recorded hours | 19.00 | 19.00 |
| Opening hours | No column | 19.00 |
| SQLite triggers | 13 | 22 |

#### Why one test shows nine suggestions

**[portal/test_pb02_suggestions.py](../../../../portal/test_pb02_suggestions.py#L24) · Line 24**

```python
CUTOFF = datetime(2026, 12, 12, 12, tzinfo=ZoneInfo("Asia/Colombo"))
```

The fixed clock is noon in Colombo on 12 December. E01 then has 9 suggestions for 7–13 December with 16.00 known hours and 3 blanks. The saved local week also includes Saturday MT07 and Sunday JT10, giving 11 suggestions, 17.00 known hours and 4 blanks. E02 has the other 3 rows and 5.00 known hours.

The 22.00 known suggested hours across both employees are separate from the earlier 19.00 recorded hours. All ten opening values equal the original weekly totals.

> **What the evidence proves** · Existing work and the old trigger definitions survived the upgrade. These counts say nothing about approval or about an employee completing a screen that has yet to be built.

<!-- page -->

<a id="chapter-20"></a>

## 20 · All 17 new automated tests

Read [portal/test_pb03_data.py](../../../../portal/test_pb03_data.py) as small experiments. Django creates a separate test database. The first class has 16 tests. The second class has one migration test. A test can deliberately attempt an invalid write and pass because the expected exception protected the data.

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L1-L21) · Lines 1–21**

```python
"""PB-03 storage tests. No employee actions or automatic total updates here."""

from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase

from .models import (
    ConfirmationStatus, EmployeeProfile, JiraTaskActivity, ManualTimesheetEntry,
    Timesheet, TimesheetStatus, TimesheetSuggestion,
)
from .suggestions import refresh_suggestions, week_summary
from .test_pb02_suggestions import CUTOFF
```

| Lines | How to read the code |
| --- | --- |
| 1 | The module description limits these tests to storage. It explicitly excludes employee actions and automatic total updates. |
| 3–4 | `date` represents a calendar day. `Decimal` lets a test compare fractional hours precisely. |
| 5–7 | StringIO captures command output in memory. `patch` temporarily replaces the clock. `uuid4` generates a random save identifier. |
| 9–10 | ValidationError represents invalid model input. `call_command` runs a Django management command in the test environment. |
| 11 | IntegrityError signals a database rule violation. `connection` accesses the test database. `transaction` gives a safe boundary for a deliberate failure. |
| 12–13 | MigrationExecutor changes schema versions. ProtectedError identifies an attempt to delete a protected parent. |
| 14 | TestCase isolates ordinary tests. TransactionTestCase allows the migration test to change the schema without TestCase’s outer transaction. |
| 16–19 | Import the status choices, employee, source, weekly sheet and both types of work record being tested. |
| 20–21 | Use the real PB-02 refresh and summary functions and import its fixed test time. Reusing them tests compatibility. |

<!-- page -->

### Build the shared test week

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L24-L48) · Lines 24–48**

```python
class EntryStorageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        call_command("load_pb02_data", stdout=StringIO())
        cls.monday = date(2026, 12, 7)
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.sheet = Timesheet.objects.create(
            timesheet_id="WEEK", employee=cls.employee, week_start=cls.monday, total_hours=0,
        )
        cls.other = Timesheet.objects.create(
            timesheet_id="OTHER", employee=EmployeeProfile.objects.get(employee_id="E02"),
            week_start=cls.monday, total_hours=0,
        )
        with patch("django.utils.timezone.now", return_value=CUTOFF):
            refresh_suggestions(cls.sheet)
        cls.task = cls.sheet.suggestions.get(source_reference_id="JT01", activity_date=cls.monday)

    def manual(self, **changes):
        values = dict(
            timesheet=self.sheet, activity_date=date(2026, 12, 8), project_name="Portal",
            hours=Decimal("1.25"), save_id=uuid4(),
        )
        values.update(changes)
        return ManualTimesheetEntry(**values)
```

| Lines | How to read the code |
| --- | --- |
| 24–26 | Define the first test class. `@classmethod` gives the setup routine the class as `cls`. Django prepares shared starting data for its tests. |
| 27–28 | Load PB-01 first because PB-02 needs employees. Capture the normal command output so test results stay readable. |
| 29–30 | Choose Monday 7 December and retrieve the E01 profile by its public code. |
| 31–33 | Create the zero-hour WEEK draft for E01. Its opening amount is also zero. |
| 34–37 | Create OTHER for E02 on the same Monday. This makes ownership checks meaningful. |
| 38–39 | While the temporary test clock is active, generate the real PB-02 suggestions for E01. |
| 40 | Get JT01 by reference and date. Looking up only the reference would also match Friday. |
| 42–43 | Define a test helper accepting named overrides. Build the starting dictionary. |
| 44–46 | Default to E01’s draft, Tuesday 8 December, Portal, 1.25 hours and a fresh UUID. |
| 47–48 | Apply overrides and return an unsaved manual instance. Each test chooses when to write. |

> **Test isolation** · WEEK and OTHER are test references. They do not identify extra records in the project’s local database. The real PB-01 samples and PB-02 generator supply the starting conditions.

<!-- page -->

### Tests 01–02 · New and stale suggestions

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L50-L69) · Lines 50–69**

```python
    def test_new_suggestions_start_unconfirmed_even_with_final_values(self):
        row = TimesheetSuggestion(
            timesheet=self.other, activity_date=self.monday, source_type="jira",
            source_reference_id="JT09", activity_name="Review styles", project_name="Mobile",
            suggestion_label="hours_required", confirmation_status="confirmed",
            final_hours=1, final_project_name="Mobile",
        )
        with self.assertRaises(ValidationError):
            row.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.bulk_create([row])

    def test_stale_unconfirmed_copy_cannot_erase_a_decision(self):
        saved = self.sheet.suggestions.filter(pk=self.task.pk)
        saved.update(confirmation_status="rejected")
        with self.assertRaises(ValidationError):
            self.task.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            saved.update(confirmation_status="unconfirmed")
        self.assertEqual(saved.get().confirmation_status, "rejected")
```

| Lines | How to read the code |
| --- | --- |
| 50 | Test 01 asks whether a fully populated confirmed suggestion can bypass the initial-state check. |
| 51–56 | Build a new JT09 for E02. It has an actual matching source, a final duration and a project. Its initial status is deliberately wrong. |
| 57–58 | `assertRaises` passes only when normal save raises the expected ValidationError. |
| 59–60 | `bulk_create` skips the usual save method. SQLite must reject the insert. The inner atomic block rolls back the failed statement so the test can continue. |
| 62 | Test 02 simulates an old object trying to overwrite a newer decision. |
| 63–64 | Select the stored task by key and reject it directly in the database. The in-memory task still says Unconfirmed. |
| 65–66 | Attempt to save that stale object. Model validation must stop it. |
| 67–68 | Try the same reset through a direct update. The trigger must reject this route too. |
| 69 | Read the stored row again. Rejected must have survived. |

#### Why both tests matter

PB-02 must begin with undecided activities, and an old copy must not silently turn a reviewed activity back into a suggestion. Without the second test, a regression could make a rejection disappear during a later refresh.

> **Read the context managers** · Python enters the exception expectation and then the inner transaction. On failure the transaction rolls back first. The test assertion then checks the exception type.

<!-- page -->

### Test 03 · One correction, one contribution

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L71-L83) · Lines 71–83**

```python
    def test_corrected_values_keep_the_source_and_only_count_one_row(self):
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_hours = Decimal("2.50")
        self.task.final_project_name = "Test project"
        self.task.save()
        self.task.save()
        self.task.refresh_from_db()
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual((self.task.final_project_name, self.task.final_hours), ("Test project", Decimal("2.50")))
        self.assertEqual(self.sheet.suggestions.filter(confirmation_status="confirmed").count(), 1)
        friday = self.sheet.suggestions.get(source_reference_id="JT01", activity_date=date(2026, 12, 11))
        self.assertEqual(friday.confirmation_status, "unconfirmed")
        self.assertEqual(friday.suggested_hours, Decimal("1.50"))
```

| Lines | How to read the code |
| --- | --- |
| 71 | Name the behaviour under test. Django discovers methods starting with `test_`. |
| 72 | Set Monday JT01’s decision to Confirmed. |
| 73 | Provide 2.50 as the employee’s final duration. The sample source says 3.00. |
| 74 | Supply a different test project to exercise correction of two independent values. |
| 75–76 | Call save twice on the same object. The primary key stays the same. |
| 77 | Read the database result back. Without this, the test could accidentally inspect only the values in memory. |
| 78 | Check that the original project remains Portal and the original worklog remains 3.00. |
| 79 | Check that the two final columns contain the separate employee choices. |
| 80 | Count confirmed records under this sheet. Exactly one should exist after two saves. |
| 81 | Retrieve JT01 specifically for Friday 11 December. |
| 82–83 | Check that Friday remains Unconfirmed at 1.50. |

#### What would fail if the date were missing?

The same task reference occurs on two days. An update based on the reference alone could change both. The test checks the exact row chosen and also checks a row that must stay unchanged.

> **Limit of this experiment** · Repeated saves on one model instance show that the same row can be updated. The test does not simulate two simultaneous browser requests.

<!-- page -->

### Test 04 · Refresh after the source changes

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L85-L105) · Lines 85–105**

```python
    def test_rejection_and_confirmation_survive_source_changes_and_refresh(self):
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_project_name = self.task.project_name
        self.task.final_hours = self.task.suggested_hours
        self.task.save()
        missing = self.sheet.suggestions.get(source_reference_id="JT02")
        missing.confirmation_status = ConfirmationStatus.REJECTED
        missing.save()
        JiraTaskActivity.objects.filter(task_id="JT02").update(has_activity=False)
        JiraTaskActivity.objects.filter(task_id="JT01").update(project_name="Changed", logged_hours=1)
        with patch("django.utils.timezone.now", return_value=CUTOFF):
            refresh_suggestions(self.sheet)
            refresh_suggestions(self.sheet)
        self.task.refresh_from_db()
        missing.refresh_from_db()
        self.assertEqual((self.task.confirmation_status, self.task.final_hours), ("confirmed", 3))
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual(missing.confirmation_status, "rejected")
        self.assertIsNone(missing.final_hours)
        self.assertEqual(self.sheet.suggestions.count(), 9)
        self.assertEqual(week_summary(self.sheet)["unconfirmed_count"], 7)
```

| Lines | How to read the code |
| --- | --- |
| 85–86 | Start with Monday JT01 and mark it Confirmed. |
| 87–89 | Copy its original project and hours to final values. Save the direct confirmation. |
| 90–92 | Find JT02, which has no duration. Reject it without filling in its missing hours. |
| 93 | Clear JT02’s activity flag. It no longer qualifies for ordinary generation. |
| 94 | Change the Jira source project and logged duration for JT01. The database now contains new source details. |
| 95–97 | Freeze time again and run PB-02’s refresh twice. This checks both changes and repeat visits. |
| 98–99 | Reload the confirmed and rejected suggestion objects from SQLite. |
| 100–101 | Assert the confirmation still counts 3.00 in its final field and the original suggestion still reads Portal and 3.00. |
| 102–103 | Assert JT02 is still Rejected and has no final duration. |
| 104–105 | Count all nine saved rows, then count seven outstanding rows in the PB-02 summary. |

> **What a failure means** · A count of eight could indicate that cleanup discarded JT02. A new project on Monday’s stored suggestion would point to the refresh path overwriting reviewed evidence. A future view must query more than the outstanding list.

<!-- page -->

### Test 05 · Invalid decision combinations

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L107-L122) · Lines 107–122**

```python
    def test_invalid_decisions_fail_validation_and_database_checks(self):
        for state, hours, project in [
            ("confirmed", None, "Portal"), ("confirmed", 1, ""), ("confirmed", 1, "  "),
            ("confirmed", -1, "Portal"), ("confirmed", Decimal("1.234"), "Portal"),
            ("rejected", 2, "Portal"), ("unconfirmed", 1, ""), ("unknown", None, ""),
        ]:
            with self.subTest(state=state, hours=hours, project=project):
                self.task.confirmation_status = state
                self.task.final_hours = hours
                self.task.final_project_name = project
                with self.assertRaises(ValidationError):
                    self.task.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.sheet.suggestions.filter(pk=self.task.pk).update(
                        confirmation_status=state, final_hours=hours, final_project_name=project,
                    )
```

| Lines | How to read the code |
| --- | --- |
| 107–108 | Run one test method over a list of state, duration and project combinations. |
| 109 | Try a confirmation with no duration, then an empty project, then a spaces-only project. |
| 110 | Try a negative number and a duration with three decimal places. |
| 111–112 | Give an invalid final value to a rejected or unconfirmed row, then try an unknown status. Finish the list. |
| 113 | `subTest` names the exact input that failed while keeping related checks in one test method. |
| 114–116 | Put the proposed values onto the in-memory task. Each loop sets all three fields. |
| 117–118 | The ordinary save must reject this combination during validation. |
| 119–122 | Use a queryset update to bypass the model hook. The table must reject the same invalid data. The smaller atomic block isolates that failure. |

#### What the eight examples prove

The state and its final values must agree. An employee cannot have a confirmed project with a missing duration. A rejected row cannot secretly hold a contribution. An unknown state cannot enter the table even when the caller bypasses the ordinary form and model route.

> **Why this test stays useful** · If a future developer adds an Edited state, the team must also define its valid fields, how refresh treats it and whether it counts. The examples show which earlier guarantees still need protection.

<!-- page -->

### Test 06 · Protect the original evidence

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L124-L137) · Lines 124–137**

```python
    def test_source_cannot_be_overwritten_during_or_after_review(self):
        row = self.sheet.suggestions.filter(pk=self.task.pk)
        self.task.confirmation_status = ConfirmationStatus.REJECTED
        self.task.suggested_hours = None
        with self.assertRaises(ValidationError):
            self.task.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            row.update(confirmation_status="rejected", suggested_hours=None)
        row.update(confirmation_status="rejected")
        for changes in ({"project_name": "Changed"}, {"warning_message": "Changed"}, {"activity_name": "X"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                row.update(**changes)
        with self.assertRaises(IntegrityError), transaction.atomic():
            row.delete()
```

| Lines | How to read the code |
| --- | --- |
| 124–125 | Select the existing Monday task by primary key. The queryset lets later lines bypass model save. |
| 126–127 | Try to reject and erase the original suggested duration together. |
| 128–129 | The model must identify the changed source and raise ValidationError. |
| 130–131 | The corresponding database update must also fail. This checks the transition itself. |
| 132 | Reject the same activity while leaving the source intact. This update should work. |
| 133 | Try changing the project, warning and title individually after the decision. |
| 134–135 | For each edit, unpack its dictionary into update. SQLite must reject the change. |
| 136–137 | Try deleting the reviewed row. The trigger should stop the deletion with IntegrityError. |

#### What can change and when?

An unreviewed suggestion can have its details refreshed by PB-02. Once the row is being reviewed or already reviewed, the title, original project, original hours, label and warning become protected. This test specifically exercises duration, project, warning, title and deletion. It does not individually exercise every protected column.

> **Example** · A rejected worklog still tells us what was considered and why it did not add time. If rejection simply removed the source reference, the next refresh could create an apparently new task.

<!-- page -->

### Test 07 · Store a manual activity

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L139-L149) · Lines 139–149**

```python
    def test_manual_work_uses_the_sheet_owner_and_no_suggestion(self):
        entry = self.manual()
        entry.save()
        stored = self.sheet.manual_entries.get()
        self.assertEqual(stored.timesheet.employee, self.employee)
        self.assertEqual(stored.activity_date, date(2026, 12, 8))
        self.assertEqual((stored.project_name, stored.hours), ("Portal", Decimal("1.25")))
        self.assertFalse(self.other.manual_entries.exists())
        self.assertEqual(self.sheet.suggestions.count(), 9)
        with self.assertRaises(ProtectedError):
            self.sheet.delete()
```

| Lines | How to read the code |
| --- | --- |
| 139–140 | Build an ordinary manual entry from the test helper. At this point it exists in memory only. |
| 141 | Save it through Django’s normal model validation. |
| 142 | Retrieve the one manual record through the E01 sheet. `get()` expects exactly one match. |
| 143 | Follow two related objects to check ownership. The manual row contains no duplicate employee field. |
| 144 | Confirm that Tuesday 8 December was stored correctly. |
| 145 | Check the named project and exact decimal amount together. |
| 146 | Use `exists()` to show that E02’s other week received no manual entry. |
| 147 | Make sure there are still nine suggestions. Manual work did not create a fake source row. |
| 148–149 | Attempt to delete the parent sheet. Django must raise ProtectedError because the manual child needs its parent. |

#### How to answer an examiner

If asked where manual work appears in the ER diagram, start at EmployeeProfile. Follow the one-to-many link to Timesheet and then follow the manual branch. The parallel suggestion branch is independent.

> **If the foreign key were missing** · There would be no reliable way to choose the employee or the week for this manual row. It could also be left behind if the parent were deleted.

<!-- page -->

### Test 08 · Missing fields and invalid hours

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L151-L164) · Lines 151–164**

```python
    def test_missing_manual_fields_and_invalid_hours(self):
        for changes in [
            {"timesheet": None}, {"activity_date": None}, {"project_name": ""},
            {"project_name": "  "}, {"save_id": None}, {"hours": None}, {"hours": -1},
            {"hours": Decimal("0.001")}, {"hours": Decimal("1000.00")},
        ]:
            with self.subTest(changes=changes):
                with self.assertRaises(ValidationError):
                    self.manual(**changes).save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    ManualTimesheetEntry.objects.bulk_create([self.manual(**changes)])
        for hours in ("abc", "NaN", "Infinity"):
            with self.assertRaises(ValidationError):
                self.manual(hours=hours).save()
```

| Lines | How to read the code |
| --- | --- |
| 151–152 | Prepare a sequence of deliberately bad manual rows. Each dictionary changes a small part of a valid example. |
| 153 | Omit the parent, omit the activity date or supply an empty project. |
| 154 | Try spaces for the project, a missing UUID, a missing duration and a negative number. |
| 155–156 | Try 0.001 for excess precision and 1000.00 for excess width. End the list. |
| 157 | Label the subtest with its input so a failure tells the developer which rule broke. |
| 158–159 | Build and save normally. Expect Django validation to stop the row. |
| 160–161 | Try bulk insertion in an isolated transaction. Expect SQLite to reject the invalid stored values. |
| 162–164 | Check the model path for nonnumeric text and the non-finite values NaN and Infinity. These last examples do not use the bulk path. |

#### Why a blank and zero behave differently

Blank or missing hours supply no amount. A numeric zero is an amount and passes the current storage checks. The difference matters when a later form needs to distinguish a user who entered zero from one who left a field untouched.

> **Debugging tip** · Check the individual subtest before changing a model. A failure for 0.001 points to decimal places. A failure for 1000.00 points to the number of digits.

<!-- page -->

### Tests 09–10 · Pending policy and retry keys

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L166-L189) · Lines 166–189**

```python
    def test_storage_does_not_decide_the_pending_hours_policy(self):
        # Zero and >24 are representable. The BA has not set business limits.
        for hours in (Decimal("0.00"), Decimal("25.00")):
            entry = self.manual(hours=hours)
            entry.save()
            entry.refresh_from_db()
            self.assertEqual(entry.hours, hours)
            self.task.confirmation_status = ConfirmationStatus.CONFIRMED
            self.task.final_project_name = "Portal"
            self.task.final_hours = hours
            self.task.save()
            self.task.refresh_from_db()
            self.assertEqual(self.task.final_hours, hours)

    def test_repeated_manual_identifier_is_unique_per_sheet(self):
        key = uuid4()
        self.manual(save_id=key).save()
        with self.assertRaises(ValidationError):
            self.manual(save_id=key).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ManualTimesheetEntry.objects.bulk_create([self.manual(save_id=key, hours=2)])
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))
        self.manual(save_id=key, timesheet=self.other).save()
        self.assertEqual(self.other.manual_entries.count(), 1)
```

| Lines | How to read the code |
| --- | --- |
| 166–168 | Test 09 documents the open policy. Iterate over two values that the proposed business limits might eventually reject, 0.00 and 25.00. |
| 169–172 | Save each amount in a manual row, read it back and compare the exact value. |
| 173–178 | Repeat the storage check on the confirmed task. Set the required final project, save and reload. |
| 180–182 | Test 10 generates one UUID and stores the default manual entry using it. |
| 183–184 | A second ordinary insert with the same sheet and UUID must fail validation. |
| 185–186 | Try a bulk insert with that identifier but a changed amount. SQLite must still reject it. |
| 187 | Verify the original 1.25 hours remain intact. |
| 188–189 | Use the identifier on OTHER. The pair is different, so E02’s sheet may hold its own row. |

> **Two different lessons** · Test 09 keeps unapproved limits out of the current storage logic. Test 10 proves uniqueness is scoped to one sheet. Neither case approves the business rules for eventual employee submissions.

<!-- page -->

### Test 11 · Check the Monday–Sunday boundary

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L191-L201) · Lines 191–201**

```python
    def test_manual_date_must_be_within_its_week(self):
        for day in (6, 14):
            entry = self.manual(activity_date=date(2026, 12, day))
            with self.assertRaises(ValidationError):
                entry.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                ManualTimesheetEntry.objects.bulk_create([entry])
        for day in (7, 13):
            self.manual(activity_date=date(2026, 12, day)).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.manual_entries.update(activity_date=date(2026, 12, 14))
```

| Lines | How to read the code |
| --- | --- |
| 191–192 | Select Sunday 6 and Monday 14 December, the two days just outside the chosen week. |
| 193 | Use the same valid manual entry but replace its date with the value being tested. |
| 194–195 | A regular save must raise a date validation error. |
| 196–197 | The manual insertion trigger must also stop a bulk insert outside the week. |
| 198–199 | Check the actual first and last dates, Monday 7 and Sunday 13. Both inserts succeed. |
| 200–201 | Try to move saved work to Monday 14 using a bulk update. The update trigger must reject it. |

| Activity date | Offset | Expected result |
| --- | --- | --- |
| 6 December | –1 | Outside the week |
| 7 December | 0 | Allowed boundary |
| 13 December | 6 | Allowed boundary |
| 14 December | 7 | Outside the week |

> **Why the update matters** · If the database checked only new inserts, someone could create a valid row first and then change its date to another week. The number of days in the week stays seven regardless of schedule.

<!-- page -->

### Test 12 · Keep the original employee

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L203-L217) · Lines 203–217**

```python
    def test_entries_cannot_move_even_if_the_other_employee_has_the_same_source(self):
        JiraTaskActivity.objects.create(
            employee=self.other.employee, task_id="JT01", activity_date=self.monday,
            task_title="Other", project_name="Mobile", has_activity=True,
        )
        entry = self.manual()
        entry.save()
        for record in (entry, self.task):
            record.timesheet = self.other
            with self.assertRaises(ValidationError):
                record.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                type(record).objects.filter(pk=record.pk).update(timesheet=self.other)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.manual_entries.update(save_id=uuid4())
```

| Lines | How to read the code |
| --- | --- |
| 203–207 | Give E02 a Jira activity also called JT01 on the same Monday as E01. The activity is deliberately valid for the second employee. |
| 208–209 | Create an E01 manual entry on the original draft. |
| 210–211 | Test both the manual row and the suggested task. Assign E02’s sheet in memory. |
| 212–213 | Call the normal save method. The saved parent comparison must reject reassignment. |
| 214–215 | `type(record)` selects the right model class for either kind of entry. Try a direct update by primary key. SQLite must reject the move too. |
| 216–217 | Try replacing the manual save identifier. The database must keep its original identity. |

#### Why create a matching task for E02?

Without the new fixture, E02 might lack a matching source. Then the older PB-02 trigger could reject the move and disguise a missing PB-03 identity check. The deliberate match lets the test exercise the stronger rule.

> **What remains for the portal** · This test protects an existing row’s parent. It never signs a browser user in. A future write route must also check the requester, particularly when first creating manual work.

<!-- page -->

### Test 13 · Protect a manual-only week

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L219-L225) · Lines 219–225**

```python
    def test_manual_only_sheet_keeps_its_owner_and_week(self):
        self.manual(timesheet=self.other).save()
        self.assertFalse(self.other.suggestions.exists())
        third = EmployeeProfile.objects.get(employee_id="E03")
        for change in [{"week_start": date(2026, 12, 14)}, {"employee": third}]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Timesheet.objects.filter(pk=self.other.pk).update(**change)
```

| Lines | How to read the code |
| --- | --- |
| 219–220 | Create work on OTHER. E02’s test sheet was created without running generation. |
| 221 | Check this starting condition explicitly. There must be no suggestion protecting the sheet. |
| 222 | Retrieve E03 as the potential new owner. This avoids an unrelated collision with E01’s existing sheet. |
| 223 | Try a new Monday and then a different employee as two separate updates. |
| 224–225 | Each update must fail with IntegrityError. A nested transaction isolates each failed attempt. |

#### Why this deserves its own test

The old PB-02 sheet trigger checks for linked suggestions. A week can now contain manual work alone, so a separate check must protect that week’s owner and dates too.

| Sheet contents | Owner or week protection | Reason |
| --- | --- | --- |
| Only suggestions | `pb02_sheet_update` | Preserve the original source relationship. |
| Only manual work | `pb03_sheet_update` | Keep the manual date and owner meaningful. |
| Both kinds | Both triggers apply | The parent must satisfy both protections. |

> **Mental experiment** · If the parent moved forward seven days without moving its entries, Tuesday 8 December would suddenly sit in a week beginning on 14 December. The manual row itself was never edited, so a child-only check would miss this.

<!-- page -->

### Test 14 · Recheck locked sheets

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L227-L244) · Lines 227–244**

```python
    def test_locked_sheets_reject_writes_even_with_cached_drafts(self):
        entry = self.manual()
        entry.save()
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            Timesheet.objects.filter(pk=self.sheet.pk).update(status=status)
            for record in (entry, self.manual(), self.task):
                with self.assertRaises(ValidationError):
                    record.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                ManualTimesheetEntry.objects.bulk_create([self.manual()])
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.manual_entries.update(hours=3)
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.manual_entries.all().delete()
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.suggestions.update(confirmation_status="rejected")
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.suggestions.all().delete()
```

| Lines | How to read the code |
| --- | --- |
| 227–229 | Save a manual entry while the sheet is a draft. Keep the in-memory sheet and suggestion. |
| 230–231 | Change the stored parent directly to Pending review, Approved and Rejected in turn. The older Python object can still say Draft. |
| 232–234 | Try to save an existing manual row, a new manual row and the original task. Each must fail because the current database status is checked. |
| 235–236 | Attempt a bulk manual insert. The manual draft trigger must reject it. |
| 237–238 | Try changing the saved hours directly. The sheet is still locked. |
| 239–240 | Attempt to delete all manual rows on this sheet. SQLite must refuse. |
| 241–242 | Try rejecting suggestions through a direct update. The PB-02 draft guard must still run. |
| 243–244 | Attempt to remove the suggestions. The separate delete guard must stop this too. |

> **If only the screen hid its buttons** · A stale page or an alternative write path could still try these changes. Testing both model saves and direct database operations verifies that the stored sheet state has the final say about entry writes.

<!-- page -->

### Test 15 · Import old hours only once

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L246-L256) · Lines 246–256**

```python
    def test_opening_amount_is_copied_once_on_fresh_import(self):
        self.assertEqual(self.sheet.opening_hours, 0)
        old = Timesheet.objects.get(timesheet_id="TS04")
        self.assertEqual((old.opening_hours, old.total_hours), (2, 2))
        old.total_hours = Decimal("3.25")
        old.save()
        call_command("load_demo_data", stdout=StringIO())
        old.refresh_from_db()
        self.assertEqual((old.opening_hours, old.total_hours), (2, Decimal("3.25")))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=old.pk).update(opening_hours=0)
```

| Lines | How to read the code |
| --- | --- |
| 246–247 | A freshly created empty sheet should start with zero opening hours. |
| 248–249 | Fetch PB-01 draft TS04. Both its opening amount and recorded amount should be 2.00. |
| 250–251 | Set the test record’s total to 3.25 explicitly and save it. No manual entry is inserted by these lines. |
| 252 | Run the real PB-01 loader again in the test database. Its normal console output is captured in memory. |
| 253–254 | Fetch the stored sheet. The opening amount must remain 2.00 while the changed total remains 3.25. |
| 255–256 | Try a direct update that would erase opening hours. The SQLite guard must refuse it. |

#### Two paths, one guarantee

A sheet that already exists before 0005 receives its opening amount through the migration. A sheet created later by the sample loader receives it through `Timesheet.save`. A repeated import skips an existing public ID.

> **What could go wrong?** · Copying the total on every update would change the starting amount to 3.25. A later recalculation could add the same new work a second time. The test distinguishes a first import from a later save.

<!-- page -->

### Test 16 · Prove the arithmetic and its limit

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L258-L272) · Lines 258–272**

```python
    def test_worked_example_can_be_summed_without_changing_the_cached_total(self):
        self.sheet.suggestions.filter(source_reference_id="MT01").update(
            confirmation_status="confirmed", final_hours=Decimal("0.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(pk=self.task.pk).update(
            confirmation_status="confirmed", final_hours=Decimal("2.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(source_reference_id="JT02").update(confirmation_status="rejected")
        self.manual().save()
        confirmed = self.sheet.suggestions.filter(confirmation_status="confirmed")
        manual = self.sheet.manual_entries.all()
        self.sheet.refresh_from_db()
        total = self.sheet.opening_hours + sum(r.final_hours for r in confirmed) + sum(r.hours for r in manual)
        self.assertEqual(total, Decimal("4.25"))
        self.assertEqual(self.sheet.total_hours, 0)  # Recalculation belongs to a later stage.
```

| Lines | How to read the code |
| --- | --- |
| 258–261 | Find MT01 in the test sheet and store a confirmed duration of 0.50 for Portal. |
| 262–264 | Choose the previously captured Monday JT01 by primary key. Store a final 2.50 for Portal. |
| 265 | Reject the source with no worklog, JT02. It needs no final duration. |
| 266 | Save the Tuesday manual example. The default helper supplies 1.25. |
| 267–268 | Build two separate collections, confirmed suggestions and manual entries. The first filter leaves out both Rejected and Unconfirmed. |
| 269 | Fetch the sheet again so the test sees the database’s saved total. |
| 270 | A generator expression reads one amount per row. Each `sum` adds one collection. Add the opening amount once. |
| 271 | Compare that temporary result with the expected Decimal of 4.25. |
| 272 | Confirm the stored total is still zero. The automatic update belongs to a later stage. |

> **Why two sums?** · Imagine two confirmed rows and two manual rows. Joining both child lists to the sheet in one flat result could produce four pairs. A separate sum per collection prevents those repeated pairs from multiplying the hours.

<!-- page -->

### Test 17 · Recreate a PB-02 database

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L275-L297) · Lines 275–297**

```python
class StorageMigrationTests(TransactionTestCase):
    def test_upgrade_preserves_existing_sheet_suggestion_and_triggers(self):
        previous = ("portal", "0004_pb02_integrity")
        current = ("portal", "0005_pb03_storage")
        executor = MigrationExecutor(connection)
        executor.migrate([previous])
        old = executor.loader.project_state([previous]).apps
        try:
            user = old.get_model("auth", "User").objects.create
            manager = old.get_model("portal", "ManagerProfile").objects.create(
                user=user(username="manager"), manager_id="M",
            )
            employee = old.get_model("portal", "EmployeeProfile").objects.create(
                user=user(username="employee"), employee_id="E", manager=manager,
            )
            monday = date(2026, 12, 7)
            sheet = old.get_model("portal", "Timesheet").objects.create(
                employee=employee, week_start=monday, total_hours=Decimal("2.75"), timesheet_id="OLD",
            )
            old.get_model("portal", "JiraTaskActivity").objects.create(
                employee=employee, activity_date=monday, task_id="TASK",
                task_title="Example", project_name="Portal", has_activity=True,
            )
```

| Lines | How to read the code |
| --- | --- |
| 275–276 | Use TransactionTestCase to exercise real schema changes in Django’s test database. |
| 277–278 | Name the two migration targets as app and migration pairs. |
| 279–281 | Build a MigrationExecutor, move the test database to 0004 and retrieve the historical model registry. |
| 282–283 | Start a try block. Save the historical User creation method for repeated use. |
| 284–286 | Create the manager account and its M profile. These short codes belong to this test only. |
| 287–289 | Create a separate employee account and E profile linked to that manager. |
| 290–293 | Create OLD for Monday 7 December with 2.75 recorded hours before the new column exists. |
| 294–297 | Add a matching Jira task for that employee and day, so the older source trigger has a valid reference. |

> **Why a separate migration test?** · Creating today’s model directly would exercise the new save method. It would not prove that upgrading yesterday’s data works. The next page checks the actual conversion.

<!-- page -->

### Test 17 continued · Verify the upgrade

**[portal/test_pb03_data.py](../../../../portal/test_pb03_data.py#L298-L321) · Lines 298–321**

```python
            row = old.get_model("portal", "TimesheetSuggestion").objects.create(
                timesheet=sheet, activity_date=monday, source_type="jira", source_reference_id="TASK",
                activity_name="Example", project_name="Portal", suggestion_label="hours_required",
            )
            with connection.cursor() as cursor:
                cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
                triggers = dict(cursor.fetchall())
        finally:
            MigrationExecutor(connection).migrate([current])
            # Release the referenced task before Django flushes this test database.
            self.addCleanup(TimesheetSuggestion.objects.all().delete)

        stored = Timesheet.objects.get(pk=sheet.pk)
        self.assertEqual(stored.opening_hours, Decimal("2.75"))
        self.assertEqual(stored.total_hours, sheet.total_hours)
        self.assertEqual(stored.updated_at, sheet.updated_at)
        suggestion = stored.suggestions.get(pk=row.pk)
        self.assertEqual(suggestion.confirmation_status, "unconfirmed")
        self.assertIsNone(suggestion.final_hours)
        self.assertEqual(suggestion.final_project_name, "")
        self.assertFalse(stored.manual_entries.exists())
        with connection.cursor() as cursor:
            cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
            self.assertTrue(triggers.items() <= dict(cursor.fetchall()).items())
```

| Lines | How to read the code |
| --- | --- |
| 298–301 | Create a matching old suggestion needing hours. It has no PB-03 final fields yet. |
| 302–304 | Use a database cursor to read trigger names and definitions from SQLite’s schema catalogue. Convert the pairs to a dictionary. |
| 305–306 | `finally` runs even after a setup error. Rebuild the executor and return the test database to migration 0005. |
| 307–308 | Register a cleanup method, without calling it now. It releases the fixture’s source reference before the test database is cleared. |
| 310–313 | Read the original sheet by key. Check opening 2.75, the same saved total and unchanged update timestamp. |
| 314–318 | Locate the old suggestion under its original sheet. Verify Unconfirmed, NULL final hours, empty final project and no automatic manual work. |
| 319–321 | Read the current triggers. The subset comparison requires every original name and SQL definition to remain, while allowing the nine new definitions. |

> **Evidence boundary** · All migration changes and the cleanup in this test run in an isolated test database. Do not copy the migration or cleanup commands into the shared project database.

<!-- page -->

<a id="chapter-21"></a>

## 21 · Actual test results and terminal commands

Run from the project directory containing `manage.py`. The first PowerShell command selects the project’s existing virtual environment for this terminal session.

```powershell
$env:Path = (Resolve-Path .\.venv\Scripts).Path + ";" + $env:Path
python manage.py check
python manage.py migrate --check
python manage.py test
```

| 15 December 2026 | Actual result of this guide run | Exit |
| --- | --- | --- |
| `check` | System check identified no issues (0 silenced). | 0 |
| `migrate --check` | No output. All known migrations are applied. | 0 |
| `test` | Ran 141 tests in 13.862s. OK. | 0 |

### Read the test runner output

```text
Ran 141 tests in 13.862s
OK
```

The full run found 141 tests and reported no failures, errors or skips. The environment was Windows PowerShell, Python 3.14.6, Django 6.0.11 and SQLite 3.50.4. Django created and removed its separate test database. The local `db.sqlite3` SHA-256 fingerprint was the same before and after.

```text
ef4512cb8ec20f2b0a474f3e4861fe313e3b98414ef17b33d750e28b788a981e
```

> **Why the report shows another time** · The earlier implementation run recorded 14.011 seconds. The guide verification is a new run of the same 141 tests. The time can vary between runs.

<!-- page -->

### Read the suite and choose a smaller test

| Area | Test modules in portal | Count |
| --- | --- | --- |
| PB-01 · Accounts, access and dashboard | tests, test_auth, test_access, test_acceptance, test_dashboard | 57 |
| PB-02 · Storage, weeks and generator | test_pb02_data, test_pb02_week, test_pb02_suggestions | 49 |
| PB-02 · Screens and regressions | test_pb02_ui, test_pb02_regression | 18 |
| PB-03 · Storage and upgrade | test_pb03_data | 17 |
| All areas | Full Django suite | 141 |

#### Optional commands for revision

```powershell
python manage.py showmigrations portal
python manage.py test portal.test_pb03_data
python manage.py test portal.test_pb03_data.StorageMigrationTests
```

The first lists migration names and marks applied migrations with an X. The second selects the 17 new tests. The last selects the class that upgrades historical data. These are study commands. The results on the preceding page came from the full run.

#### What was run earlier during implementation?

The [database report](../../../audits/PB03/Archive/Stage-02-Database-Report.md) records generating migration 0005, reviewing the plan, applying it and confirming that a dry run found no model changes. Those steps produced today’s database. They were not repeated to create this guide.

> **Common mix-up** · `migrate --check` asks whether migrations are pending. `makemigrations --check --dry-run` asks whether model changes still need a migration file. The ordinary `migrate` command can change the database.

<!-- page -->

<a id="chapter-22"></a>

## 22 · Common errors and troubleshooting

Start by reading the final line of the error. Check the proposed values, then the parent week, then the rule. Reproduce an invalid write in a test database only.

| Symptom | What to check |
| --- | --- |
| Python is missing or Django cannot be imported | Start in the folder containing manage.py. Select the existing virtual environment as in section 21 or use `.\.venv\Scripts\python.exe`. |
| No such column or table | Check the branch and whether 0005 exists here. Use showmigrations and migrate --check. Confirm which database file is configured before considering a schema change. |
| ValidationError on a confirmation | Check both final fields. The project must contain meaningful text, and the numeric duration must fit. New suggestions must start Unconfirmed. |
| ValidationError for a draft date | Read the stored parent again. Check Draft status and count days from the correct Monday. |
| IntegrityError on a manual save | Look at the named constraint or trigger. A reused UUID on the same sheet can mean the first save already succeeded. Compare the existing row. |
| ProtectedError on deletion | A manual row still needs its parent. Inspect the relationship. Avoid deleting records to clear the message. |
| A reviewed suggestion seems missing | Check the stored status. PB-02’s summary selects Unconfirmed rows only. |
| MultipleObjectsReturned for JT01 | Use the parent sheet, type, reference and activity date. Monday and Friday share the same ID. |
| IrreversibleError during a downgrade | The older schema cannot preserve the new data. Retain the current database. Follow section 19 on a separate copy. |
| SQLite reports a lock | Check for another writer, including an open database tool. Let that transaction finish and recheck saved data before retrying. |

> **A correct result that looks wrong** · A stored total of zero in test 16 is expected. Re-read line 270. Its left-hand side is a local variable. No assignment to the model’s weekly field occurs.

<!-- page -->

<a id="chapter-23"></a>

## 23 · Git commands for reviewing the work

Git tracks the source and migration history. The local database, generated test database and private backup are separate. The commands here inspect the working tree without staging or publishing work.

```powershell
git branch --show-current
git status --short --branch --untracked-files=all
git log -3 --oneline
git merge-base --is-ancestor 7cb4a2d HEAD
git diff -- portal/models.py
git diff --cached --stat
git ls-files -- portal/migrations
git check-ignore db.sqlite3
```

| Command or option | What to learn |
| --- | --- |
| `branch --show-current` | Check for feature/pb03-timesheet-confirmation before comparing the code. |
| `status` | M means a tracked file changed. Two question marks indicate an untracked path. Inspect new tests and migration files here too. |
| `log` | Read the last three commits. HEAD is the current checked-out commit. |
| `merge-base --is-ancestor` | Exit 0 means the PB-02 merge is included. In PowerShell, read `$LASTEXITCODE` immediately afterward. |
| `diff` | View the unstaged changes to models.py. An ordinary diff omits untracked files. Open the new files directly. |
| `diff --cached` | Review only changes already staged for a future commit. |
| `ls-files` | List tracked migrations. An untracked 0005 can still be applied locally by Django. |
| `check-ignore` | Check why the local SQLite file stays outside the tracked source. |

> **Practical check** · The migration file exists locally, Django records it as applied and Git reports it as untracked. These three observations can all be true. No commit or push was made for this guide.

<!-- page -->

<a id="chapter-24"></a>

## 24 · Thirty viva questions with simple answers

### The database structure

**01. What did Stage 02 deliver?**

It added storage and validation for employee decisions and manual work, preserved previous hours and tested the upgrade. The employee screen and automatic recalculation are future work.

**02. What is a Django model?**

A Python class that describes the fields, relationships and rules for a type of record. A concrete model normally has a table.

**03. Why does the portal have eight application tables?**

PB-01 has two profiles and a timesheet. PB-02 added meetings, tasks, schedules and suggestions. PB-03 added one manual entry table.

**04. How does a primary key differ from a foreign key?**

A primary key identifies this row. A foreign key stores the key of another row, such as the parent sheet.

**05. How is a manual entry’s employee identified?**

Follow the entry’s timesheet and then the sheet’s employee. This avoids storing an independent owner twice.

**06. Why can TS04 contain two hours with no entries?**

PB-01 stored weekly totals before individual entries existed. Opening hours preserve that previous amount.

> **Practise aloud** · Trace M01 to E01 to TS04. Explain why the relationship exists even though the manager cannot view that draft in the portal.

<!-- page -->

### Viva questions 07–12 · Decisions

**07. Why keep original and final hours?**

The original 3.00 explains what Jira supplied for Monday JT01. The final 2.50 explains the employee’s recorded choice.

**08. Which states can a suggestion store?**

Unconfirmed, Confirmed and Rejected. A new suggestion must begin Unconfirmed.

**09. How does the database represent an edited suggestion?**

A confirmed row can have different final hours or project. There is no separate Edited state or separately saved pending edit.

**10. Can an unknown suggestion be rejected?**

Yes. Rejection keeps the source reference and requires empty final values. JT02 is the example.

**11. Why does Friday JT01 survive a Monday correction?**

The source key includes the activity date. The two days belong to separate rows even though the task reference is identical.

**12. What prevents a refresh from overwriting a review?**

PB-02 skips updates to reviewed rows and deletes only obsolete unconfirmed ones. SQLite also protects reviewed evidence.

> **Practise aloud** · Point out the difference between a Rejected suggestion and a Rejected whole sheet. The latter blocks entry changes on the entire week.

<!-- page -->

### Viva questions 13–18 · Validation

**13. What does DecimalField(5, 2) mean here?**

Five digits in total and two places after the decimal point. The largest nonnegative value fitting this format is 999.99.

**14. Can manual work store 25.00 hours?**

Yes at this storage layer. The BA has not approved a new entry or daily cap. A storage test demonstrates the distinction.

**15. What is the difference between NULL and zero?**

NULL represents an unknown or absent value. Zero is a known numeric amount.

**16. Why call full_clean before saving?**

It runs field, model, uniqueness and constraint validation so ordinary saves get useful feedback. The project calls it explicitly.

**17. Why also use database checks?**

A bulk insert or queryset update can skip the model’s save method. Database constraints and triggers still apply.

**18. What prevents a duplicate manual entry?**

One save UUID may occur only once per sheet. The later caller must reuse that UUID for the same intended save.

> **Practise aloud** · Predict the outcome of confirming a row with hours 0.00 and a blank project. The project check still fails even though the duration can be stored.

<!-- page -->

### Viva questions 19–24 · Migration and recovery

**19. What does migration 0005 do?**

It adds fields and manual storage, changes the decision rules, copies old totals, restores older triggers and installs new ones.

**20. Why are old trigger definitions reused?**

SQLite can replace a table during a schema change. Reusing the earlier SQL restores the protections that the old tables and their neighbours need.

**21. How many triggers are present now?**

There are 22. The 13 original definitions survived and nine new ones protect PB-03 storage.

**22. Why use an F expression for opening hours?**

SQLite reads each row’s own saved total. A single update copies different values without calling every model’s save method.

**23. Why use historical models in a migration?**

They describe the table at the migration’s point in time. A newer model might refer to fields that do not exist yet.

**24. When is reversing 0005 blocked?**

When a manual row exists, a suggestion has been reviewed or a sheet’s opening and recorded totals differ. PB-02 cannot safely represent those changes.

> **Practise aloud** · Explain why restoring a backup made before Stage 02 could lose later decisions. Describe how a separate recovery copy helps you verify the records first.

<!-- page -->

### Viva questions 25–30 · Testing and scope

**25. Why do tests use a fixed time?**

The generator includes work as it becomes eligible. The fixed Colombo cutoff reproduces the same nine E01 suggestions on every run.

**26. Why does one test use TransactionTestCase?**

It changes the test schema through MigrationExecutor. That test needs real migration operations outside TestCase’s normal wrapping transaction.

**27. How is the worked total calculated?**

Start at 0.00, add 0.50 for MT01, 2.50 for Monday JT01 and 1.25 manual hours. JT02 and Friday JT01 contribute zero. The sum is 4.25.

**28. Why is the stored weekly total still zero in that test?**

The test adds the amounts in Python and checks the result. It does not assign the value to the sheet or save an updated total.

**29. How do you know earlier records survived?**

The read-only comparison matches the original columns with the backup. The 10 sheets still hold 19.00 hours and all 14 suggestions remain unconfirmed.

**30. What must later employee features still do?**

Check the signed-in owner and Draft state, follow agreed business rules, handle retries and save a decision and its recalculated total together.

> **Practise aloud** · Give a 30-second summary using three numbers, 19.00 old hours, 4.25 calculated hours in the test and 141 passing automated tests. Explain which database each number describes.

<!-- page -->

<a id="chapter-25"></a>

## 25 · Stage completion checklist

### Verified in the working tree

- [x] The feature branch contains PB-02 merge 7cb4a2d. The Stage 02 source changes remain local.

- [x] Migration 0005 is applied. All eight portal tables and 22 SQLite triggers were inspected.

- [x] Earlier weekly amounts survived. TS04 still has 2.00 opening and 2.00 recorded hours.

- [x] All 14 existing suggestions remain Unconfirmed. The manual table is empty.

- [x] The backup is outside the repository. Its fingerprint and the old portal columns were checked.

- [x] All 17 new test methods are explained. The full suite passed 141 tests.

- [x] The three requested Django commands returned exit code zero. The project database fingerprint stayed unchanged.

### Still open after Stage 02

- [ ] Record the BA’s decisions on confirmation timing, hours, reopening, intentional similar work and submission.

- [ ] Clarify allowed projects, manual corrections and how earlier weekly amounts affect future daily checks.

- [ ] Build and verify authenticated employee actions, automatic total updates and a screen for reviewed and manual rows in the appropriate later stages.

- [ ] Perform independent acceptance testing and record its outcome separately from automated developer tests.

### Continue reading

Use the [requirements](../../01-Requirements/Requirements.md), [worked example](../../01-Requirements/BA/02-Sample-Data.md), [QA cases](../../../audits/PB03/Archive/QA/01-Test-Cases.md), [technical analysis](../../../audits/PB03/Archive/Stage-01-Technical-Analysis.md) and [database report](../../../audits/PB03/Archive/Stage-02-Database-Report.md) together. The Stage 01 files describe proposals. The source excerpts and verification in this guide describe what is present now.

> **Final self-check** · Explain why the same suggestion can keep its original 3.00 hours, store a final 2.50 and still leave the weekly total unchanged in the existing portal. If you can explain all three, you understand the purpose of this stage.

# Stage 02 · Implementation update

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

See how the same database supports the employee actions. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-02-Database-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [From storage to employee actions](#supplement-1)
2. [Compare storage with an actual web save](#supplement-2)
3. [Commands, results and completion checklist](#supplement-3)

<a id="supplement-1"></a>

## 01 · From storage to employee actions

The original 71-page database guide records the exact Stage 02 implementation. Its statements about missing views, pending decisions and test counts describe that earlier point. This supplement explains how later work uses the unchanged schema.

### What changed after the storage stage?

Employee forms now require positive two-place input. The schema still allows nonnegative values. The source feeds supply the project choices, a correction requires explicit confirmation, and reopening is excluded. No new day cap was introduced.

Stage 03 added entries.py and a POST route. Stage 04 added the manual form, route and daily grouping. Stage 05 connected the templates. The current week_summary reads the reviewed and manual collections as well as unconfirmed suggestions. Its old filtering limitation on page 40 describes Stage 02 only.

```text
Employee -> POST -> record_work -> save_entry -> SQLite
                                       |         |
                                       +--- row and weekly total together
                GET after redirect -> week_summary -> daily and saved rows
```

> The Stage 02 model-only test can still calculate 4.25 while the saved week stays at zero. The employee endpoint calls a separate function to save the total inside the transaction.

<a id="supplement-2"></a>

## 02 · Compare storage with an actual web save

An employee has many weekly sheets. Two child collections refer to each week. The Django ORM loads a list of decimal values for each one.

**[portal/entries.py](../../../../portal/entries.py#L22-L27) · Lines 22–27**

```python
def recorded_hours(sheet):
    confirmed = sheet.suggestions.filter(confirmation_status=ConfirmationStatus.CONFIRMED)
    # Sum separately to avoid multiplying contributions in a join.
    return (sheet.opening_hours
            + sum(confirmed.values_list("final_hours", flat=True))
            + sum(sheet.manual_entries.values_list("hours", flat=True)))
```

**[portal/entries.py](../../../../portal/entries.py#L103-L107) · Lines 103–107**

```python
    total = recorded_hours(sheet)
    if sheet.total_hours != total:
        sheet.total_hours = total
        sheet.save(update_fields=["total_hours", "updated_at"])
    return sheet, result
```

| Lines | How to read the code |
| --- | --- |
| 22–23 | Select confirmed suggestions belonging to this sheet. |
| 24–27 | Start with the weekly opening amount. Read final hours and manual hours in separate queries, then use Python sum on each. |
| 103 | Calculate again after the validated row change. |
| 104–106 | Save the new total and its timestamp only when the amount differs. A rejection can leave both untouched. |
| 107 | Return the sheet and feedback to the calling view. |

> Without the parent update the dashboard would continue to display the old total. Stage 02 covered the storage shape. The newer manual and decision tests cover this web path.

<a id="supplement-3"></a>

## 03 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_data
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The existing 17 database tests and 19 PB-02 data tests passed together in 1.152 seconds. Migration 0005 was already applied.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

If SQLite reports a missing column, check showmigrations on the correct database. Never delete a live database or edit a historical migration to suppress an error.

### Stage checklist

- [x] Read the model constraints, reviewed state and manual save key.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.
