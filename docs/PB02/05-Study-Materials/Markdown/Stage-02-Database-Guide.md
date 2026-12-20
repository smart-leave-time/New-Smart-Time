# Smart Time and Leave Assistance

## PB-02 Stage 02 | Database study guide

**A practical guide for a second-year Django developer**

Start with Ravi's Jira task JT01. He logs 3 hours on Monday and 1.5 on Friday. Should the second log replace the first? Should either log change his timesheet? By the end of this guide you can explain why both answers are no and point to the code that makes this work.

### 1. Stage objectives

- Store calendar events, daily Jira logs and each employee's weekly schedule.
- Prepare a separate place for suggestions. Keep the employee's recorded hours intact.
- Load the same workbook repeatedly while preserving existing records.
- Enforce the rules even when a program skips normal Django validation.
- Verify that PB-01 still works using the complete test suite.

### How to study this guide

| Sections | What to practise |
| --- | --- |
| 2-3 | Follow a workbook row into the portal. |
| 4-7 | Draw the tables and explain each field. |
| 8-10 | Predict whether a save will succeed. |
| 11-12 | Explain why the second import adds zero rows. |
| 13-14 | Read a test and interpret its terminal output. |
| 15-18 | Troubleshoot, review Git changes and practise the viva. |

**Reading tip.** A model is a Python class that describes stored information. A table holds one kind of record. A row is one record and a column holds one field. Django's ORM translates Python operations into database queries. SQLite stores this project's tables in `db.sqlite3`.

Code excerpts come directly from this checkout. Open the named file beside the guide. Line numbers refer to this version. A multi-line Python call is one instruction even when its arguments occupy several lines.

---

## 2. Business requirements

PB-01 already knows who Ravi is, who manages him and which weekly timesheets he owns. PB-02 will eventually show employees suggested entries for their own selected week. Stage 02 stores the information that feature needs.

| Requirement | Stage 02 implementation |
| --- | --- |
| AC-01. Employee and week | A suggestion points to a sheet. Its owner and Monday determine the allowed employee and dates. |
| AC-02. Traceable origin | Source type, external ID, date and employee identify the original activity. |
| AC-03. Sample inputs | A JSON snapshot supplies Calendar and Jira data without live integrations. |
| BR-01 to BR-03 | Reuse PB-01 profiles and weekly uniqueness. Require a draft for suggestion writes. Screen permissions remain separate. |
| BR-04 to BR-07 | Store local times, responses, daily logs and capacity. Eligibility, overlap and excess-hour calculations come later. |
| BR-08 to BR-10 | Prevent duplicate rows, store labels and warnings, and keep suggestions separate from recorded totals. |

**Example.** MT02 and MT03 overlap. Both meetings belong in the input table. A future calculation can detect the conflict because both intervals are preserved. This stage creates no warnings or suggestions from them.

### 3. Files created and modified

Paths below are relative to `portal/`. The files form the implementation reviewed here.

| File | Role |
| --- | --- |
| models.py (modified) | Adds four tables, shared validation and allowed values. |
| migrations/0003_pb02_data.py | Creates the four tables and their constraints. |
| migrations/0004_pb02_integrity.py | Checks old links and installs seven SQLite triggers. |
| pb02_data.json | Stores selected values from the workbook. |
| management/commands/load_pb02_data.py | Adds missing records in one transaction. |
| test_pb02_data.py | Exercises the importer, models and database rules. |

PB-01's `permissions.py`, `load_demo_data.py`, original migrations and existing tests remain in use. The local database changes when migrations and imports run. It is separate from the source files.

**References** · Read the [stage plan](../../01-Requirements/Requirements.md), [business rules](../../01-Requirements/PB02-Business-Rules.pdf) and [sample workbook](../../01-Requirements/PB02-Sample-Data.xlsx). The [UML diagrams](../../02-Design/PB02-UML.pdf) and [wireframe](../../02-Design/PB02-UI-Wireframe.pdf) describe the wider feature. Proposed decisions in the rules still need business approval.

---

## 4. The four models

| Class | One row represents | Example |
| --- | --- | --- |
| CalendarMeeting | One employee's event on a date | MT01 on 7 December |
| JiraTaskActivity | One daily log for one employee and task | JT01 on 11 December |
| EmployeeWorkingHours | One recurring weekday capacity | Maya's Friday, 4 hours |
| TimesheetSuggestion | One possible entry linked to a weekly sheet | Test rows only at this stage |

### 5. Field dictionary | Inputs

Every new table has an automatic `id` (BigAutoField). This integer primary key uniquely identifies a row. A workbook code like JT01 can repeat on another date, so it cannot replace the primary key.

**portal/models.py | lines 107-115**

```python
class CalendarMeeting(ValidatedRecord):
    meeting_id = models.CharField(max_length=64)
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    meeting_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    activity_name = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    response_status = models.CharField(max_length=12, choices=MeetingResponse)
```

| Line and field | Purpose |
| --- | --- |
| 107 | Inherits the shared save behaviour explained in section 8. |
| 108 meeting_id | Calendar reference such as MT01, up to 64 characters. |
| 109 employee | The employee who owns the meeting. PROTECT blocks deleting a referenced employee through Django. |
| 110 meeting_date | The local calendar day. |
| 111 start_time | When the meeting begins on that day. |
| 112 end_time | When it ends. It must be later than the start. |
| 113 activity_name | Meeting title, for example Daily stand-up. |
| 114 project_name | Project shown alongside the activity, for example Portal. |
| 115 response_status | Accepted, Declined, Cancelled or Pending. |

`CharField` holds short text. `max_length` limits its length during validation. `DateField` and `TimeField` separate the day from the clock time. The workbook uses local times in Asia/Colombo. A meeting crossing midnight cannot fit this same-day rule.

`MeetingResponse` (lines 100-104) uses Django's `TextChoices`. For example, the database stores `accepted` and a person sees Accepted. The loader converts the workbook spelling to lowercase.

---

### 5. Field dictionary | Jira and schedules

**portal/models.py | lines 132-140**

```python
class JiraTaskActivity(ValidatedRecord):
    task_id = models.CharField(max_length=64)
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    activity_date = models.DateField()
    task_title = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    has_activity = models.BooleanField()
    # An unknown worklog is different from a recorded zero.
    logged_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
```

| Line and field | Purpose |
| --- | --- |
| 132 | The class represents a day of activity. |
| 133 task_id | External Jira code. A later day may use it again. |
| 134 employee | Owner of this particular daily record. |
| 135 activity_date | Local day to which the log belongs. |
| 136 task_title | Name of the task, such as Build sign-in form. |
| 137 project_name | Project associated with this work. |
| 138 has_activity | True or false for a separate task event. JT04 has no event but has 8 logged hours. |
| 139-140 logged_hours | Daily worklog total. The comment explains why a missing log stays empty. |

`DecimalField(max_digits=4, decimal_places=2)` allows four digits in total, two after the decimal point. The separate range check limits values to 0 through 24. `null=True` permits SQL NULL. `blank=True` lets Django validation accept an empty value.

**Compare JT02 with JT05.** JT02 has no value, represented by JSON null, Python None and SQL NULL. JT05 has the number 0. Converting both to zero would lose information.

**portal/models.py | lines 153-156**

```python
class EmployeeWorkingHours(ValidatedRecord):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    weekday = models.PositiveSmallIntegerField(help_text="Monday = 0, Sunday = 6")
    working_hours = models.DecimalField(max_digits=4, decimal_places=2)
```

| Line and field | Purpose |
| --- | --- |
| 153 | Defines a recurring schedule, independent of a specific week. |
| 154 employee | Whose schedule this is. |
| 155 weekday | Small non-negative integer. Monday is 0 and Sunday is 6. The help text explains the convention. |
| 156 working_hours | Required daily capacity. Zero is a scheduled day off. A missing schedule row is different. |

**Try it.** Which row would you read for Maya on Friday 11 December? Use E02 and weekday 4. The answer is 4 hours. The date itself is absent from this table because the schedule repeats each week.

---

### 5. Field dictionary | Suggestions

**portal/models.py | lines 181-193**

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
        max_length=16, choices=[("unconfirmed", "Unconfirmed")], default="unconfirmed"
    )
```

| Line and field | Purpose |
| --- | --- |
| 181 | Inherits automatic validation before a normal save. |
| 182 timesheet | Parent weekly sheet. Its employee also owns the suggestion. |
| 183 activity_date | Day of the work inside the sheet's week. |
| 184 source_type | Which table to check. Stored values are calendar and jira. |
| 185 source_reference_id | External meeting or task code, such as JT02. |
| 186 activity_name | Title stored on the suggestion for display. |
| 187 project_name | Project stored on the suggestion. |
| 188 suggested_hours | Optional decimal duration. Unknown hours remain blank. |
| 189 suggestion_label | Logged, Estimated or Hours required. |
| 190 warning_message | Optional text for a warning. An empty string is allowed. |
| 191-193 confirmation_status | Defaults to unconfirmed. It is the only permitted state in this stage. |

**portal/models.py | lines 170-178**

```python
class SourceType(models.TextChoices):
    CALENDAR = "calendar", "Calendar"
    JIRA = "jira", "Jira"


class SuggestionLabel(models.TextChoices):
    LOGGED = "logged", "Logged"
    ESTIMATED = "estimated", "Estimated"
    HOURS_REQUIRED = "hours_required", "Hours required"
```

Lines 170-172 define two source options. Lines 175-178 define three labels. In each pair, the left string is saved and the right string is the readable name. The uppercase name lets Python code refer to an option consistently.

**Important distinction.** The choices limit vocabulary. They do not calculate a label, check every possible label and duration combination, or automatically copy edited source titles. A future generator must choose consistent values. No confirmation or rejection workflow exists here.

A suggestion has no independent employee or recorded-hours column. The employee comes from the sheet. Recorded time stays in `Timesheet.total_hours`. No Stage 02 save adds a duration to that total.

---

## 6. Foreign keys and PB-01

A foreign key stores the primary key of a related row. Many meetings can point to one employee. Django lets you work with a Python object while SQLite stores its numeric ID.

**Watch the two meanings of employee_id.** On EmployeeProfile it is a workbook code such as E01. On a meeting, `employee_id` is the stored foreign key to the profile's numeric primary key. The loader looks up E01 first and passes the matching profile to Django.

### 7. Entity relationship diagram

```text
User (PB-01) 1 ------ 0..1 EmployeeProfile
ManagerProfile 1 ---- 0..* EmployeeProfile
                              |
EmployeeProfile (id) 1 -------+---- 0..* CalendarMeeting (employee_id)
                              +---- 0..* JiraTaskActivity (employee_id)
                              +---- 0..* EmployeeWorkingHours (employee_id)
                              +---- 0..* Timesheet (employee_id)
                                              |
                                    Timesheet (id) 1
                                              |
                                              +-- 0..* TimesheetSuggestion
                                                       (timesheet_id)

TimesheetSuggestion ... CalendarMeeting OR JiraTaskActivity
                    by employee + type + reference + date
```

Read `1` as one, `0..1` as optional one, and `0..*` as zero or many. Repeated names represent the same table. Dots show a checked source reference. There is no single foreign key pointing into two tables.

| PB-01 model | Fields used to understand the link |
| --- | --- |
| EmployeeProfile | id is the primary key. user links to the login. employee_id is the public code. manager links to ManagerProfile. |
| Timesheet | id is the primary key. timesheet_id is a code such as TS04. employee owns the sheet. week_start is Monday. total_hours stores recorded hours. status controls editing. created_at and updated_at track creation and saves. |

**Deletion rules.** PROTECT stops Django deleting an employee with dependent records. CASCADE tells Django to remove a sheet's suggestions when deleting that sheet. The reverse name `suggestions` lets tests access related rows from the sheet. Separate triggers protect referenced activities.

---

## 8. Reading a normal save

**portal/models.py | lines 91-97**

```python
class ValidatedRecord(models.Model):
    class Meta:
        abstract = True

    def save(self, **kwargs):
        self.full_clean()
        super().save(**kwargs)
```

- 91 defines a parent class shared by the four models.
- 92-93 tell Django to inherit the code without creating a fifth table.
- 95 defines the save method. `self` means the current row. `**kwargs` collects named save options.
- 96 runs field validation, custom checks, uniqueness and database constraint validation where supported.
- 97 calls Django's original save method with the same options. A validation exception stops execution before this line.

### How the selected sheet is checked

**portal/models.py | lines 216-225**

```python
    def clean(self):
        super().clean()
        # Check the current status even when the caller cached an old draft.
        sheet = Timesheet.objects.filter(pk=self.timesheet_id).first()
        if not sheet or not isinstance(self.activity_date, date):
            return  # Field validation reports missing or invalid values.
        if sheet.status != TimesheetStatus.DRAFT:
            raise ValidationError({"timesheet": "Suggestions require a draft timesheet."})
        if not 0 <= (self.activity_date - sheet.week_start).days < 7:
            raise ValidationError({"activity_date": "Date is outside the timesheet week."})
```

- 216-217 define the extra checks and keep the parent behaviour.
- 218-219 fetch the current sheet using its primary key. A copy already in memory might still say Draft after the database status changed.
- 220-221 leave invalid dates and missing sheets to Django's field validation. `date` is imported from Python's datetime module.
- 222-223 reject a write if the sheet is pending review, approved or rejected. The dictionary associates the error with the timesheet field.
- 224-225 subtract Monday from the activity date. Results 0 through 6 are allowed. A result of 7 belongs to next Monday.

**Work it out.** A sheet starts on 7 December 2026. The 13th gives 6, so Sunday is inside. The 14th gives 7, so it is outside. Passing this check alone is insufficient. A matching source must also exist.

**Access and data accuracy are separate.** PB-01's `visible_timesheets` limits what a signed-in person may see. This validation compares stored records. It does not identify the person making a web request.

---

### 8. Finding the right source

**portal/models.py | lines 227-241**

```python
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

- 227-231 choose meetings and filter by meeting code and local day.
- 232-235 use task code and activity day for Jira. `filter` describes the matching rows.
- 236-237 leave unsupported source choices to normal field validation.
- 238 narrows the search to the sheet's employee. `exists()` asks whether at least one matching row exists.
- 239-241 raise a field-specific error if the search fails. The braces hold a Python dictionary.

**Why use all these checks?** JT07 exists on Monday 7 December. It belongs to Dev. Ravi's sheet covers the same day, but a suggestion for Ravi using JT07 fails the employee check.

## 9. Django migrations

A model describes the desired structure in Python. A migration is an ordered set of steps that changes an existing database. Editing a class alone does not update SQLite.

**portal/migrations/0003_pb02_data.py | lines 7-16**

```python
class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0002_sqlite_integrity'),
    ]

    operations = [
        migrations.CreateModel(
            name='CalendarMeeting',
            fields=[
```

Lines 7-11 tell Django to apply the previous PB-01 integrity migration first. Line 13 begins the ordered work. Lines 14-16 start the first table definition. The generated migration records the field definitions as they were when the migration was made.

| 0003 lines | Table created | What to look for |
| --- | --- | --- |
| 14-30 | CalendarMeeting | Auto ID, meeting fields, owner and checks |
| 31-42 | EmployeeWorkingHours | Day and capacity constraints |
| 43-58 | JiraTaskActivity | Nullable hours and daily uniqueness |
| 59-77 | TimesheetSuggestion | Sheet link, choices and source uniqueness |

The migration order is 0001 initial tables, 0002 PB-01 protections, 0003 PB-02 tables, then 0004 PB-02 protections. `makemigrations` prepares changes, `migrate` applies them, and `showmigrations` lists what has run. Keep applied files intact and use a new migration for future changes.

---

## 10. Validation and constraints

A constraint is a database rule. A normal save can report a helpful Django ValidationError. SQLite can also reject an invalid write with IntegrityError. Two layers matter because bulk inserts and queryset updates bypass the normal save method.

**portal/models.py | lines 117-129**

```python
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "meeting_id", "meeting_date"], name="unique_meeting_day"
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")), name="meeting_ends_later"
            ),
            models.CheckConstraint(
                condition=models.Q(response_status__in=MeetingResponse.values),
                name="valid_meeting_response",
            ),
        ]
```

- 117-118 put database rules in the model's Meta settings.
- 119-121 make the combination of employee, meeting code and day unique.
- 122-124 compare the two columns. `Q` builds a condition, `__gt` means greater than, and `F` reads another field in this row.
- 125-128 use `__in` to allow only the four response values. Each rule has a name for identifying it in the database.
- 129 closes the list.

### Remaining rules in models.py

| Lines | What SQLite enforces |
| --- | --- |
| 142-150 | One task per employee and day for each task ID. A known log must be within 0-24. |
| 158-167 | One capacity per employee and weekday. The positive field allows zero. The upper check stops at 6. Hours must be 0-24. |
| 195-214 | One suggestion for the sheet, type, reference and date. Check source type, label, unconfirmed status and known hours from 0 to 24. |

`__range` includes both endpoints. The nullable columns may remain NULL. A SQL range check on NULL does not evaluate to false. The required capacity column separately prohibits NULL.

### Why a second migration?

A simple row check cannot find the owner in another table. SQLite triggers run automatically before specified database operations. Migration 0004 adds seven of them to cover relationships and writes that skip Python validation.

---

### 10. Reading the SQLite checks

**portal/migrations/0004_pb02_integrity.py | lines 7-25**

```python
VALID_LINK = """
    SELECT 1 FROM portal_timesheet t
    WHERE t.id = NEW.timesheet_id
      AND NEW.activity_date BETWEEN t.week_start AND date(t.week_start, '+6 days')
      AND (
        (NEW.source_type = 'calendar' AND EXISTS (
            SELECT 1 FROM portal_calendarmeeting m
            WHERE m.employee_id = t.employee_id
              AND m.meeting_id = NEW.source_reference_id
              AND m.meeting_date = NEW.activity_date
        ))
        OR (NEW.source_type = 'jira' AND EXISTS (
            SELECT 1 FROM portal_jirataskactivity j
            WHERE j.employee_id = t.employee_id
              AND j.task_id = NEW.source_reference_id
              AND j.activity_date = NEW.activity_date
        ))
      )
"""
```

- 7-9 store a SQL query as text. `t` is short for the timesheet table. NEW is the proposed suggestion. SELECT 1 only needs to find a match.
- 10 checks Monday through Monday plus six days. SQL BETWEEN includes Sunday.
- 11-17 check a calendar source. `m` is the meeting. Owner, reference and date must all match.
- 18-23 check the Jira alternative. `j` is the daily task activity. The matching column names are different.
- 24-25 close the grouped alternatives and the Python string.

**portal/migrations/0004_pb02_integrity.py | lines 28-37**

```python
def check_existing_links(apps, schema_editor):
    # A sheet can have changed status since the suggestion was created.
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"""
            SELECT NEW.id FROM portal_timesheetsuggestion AS NEW
            WHERE NOT EXISTS ({VALID_LINK}) LIMIT 1
        """)
        invalid = cursor.fetchone()
        if invalid:
            raise RuntimeError(f"Review the source and week of suggestion {invalid[0]}.")
```

- 28-31 run a query through the migration's database connection. A cursor is the object that sends SQL and reads results.
- 32-34 give existing rows the alias NEW so the same query works here. Find at most one broken link.
- 35-37 fetch the result. Stop migration and identify the record if a link is invalid. This check does not require an old sheet to still be a draft.

The draft check is added for new inserts and updates. Existing suggestions can stay when a sheet changes status.

---

### 10. How the seven triggers work

**portal/migrations/0004_pb02_integrity.py | lines 40-50**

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

- 40 receives a trigger name, event, table, condition and error message.
- 41-43 use RunSQL to install a trigger before the specified event. The f-string inserts values defined inside this migration.
- 44-47 run the body only when the condition is true. RAISE with ABORT cancels that statement.
- 48-50 finish the SQL and provide the reverse instruction to drop the trigger if the migration is reversed.

**portal/migrations/0004_pb02_integrity.py | lines 63-69**

```python
    changed = f"""(NEW.employee_id != OLD.employee_id
                   OR NEW.{reference} != OLD.{reference} OR NEW.{day} != OLD.{day})"""
    message = "Source is referenced by a timesheet suggestion"
    return [
        guard(f"pb02_{kind}_delete", "DELETE", table, linked, message),
        guard(f"pb02_{kind}_update", "UPDATE", table, f"{changed} AND {linked}", message),
    ]
```

Lines 53-62 build `linked` by joining suggestions to sheets and matching the old employee, type, code and day. OLD is the stored row. NEW is the proposed replacement.

Lines 63-64 detect a change of identity. Line 65 supplies the error text. Lines 66-69 return two operations. One guards deletion and the other guards changes to identity fields. A change to the project title alone is still allowed.

| Registration in 0004 | Triggers | Purpose |
| --- | --- | --- |
| 72-76 | 0 | Depend on 0003 and run the existing-link check. |
| 77-84 | 2 | Require a matching source and draft week before suggestion insert or update. |
| 85-86 | 4 | Protect both Calendar and Jira against deletion and changes of owner, reference or day. |
| 87-93 | 1 | Prevent moving a sheet with suggestions to another employee or week. |

The star before a list expands its operations into the migration. The guards are specific to SQLite. A future database change would require a review of this SQL.

---

## 11. Loading sample data

Run from the folder containing manage.py after migrations and PB-01 profile setup. This command writes missing rows to the selected database.

```powershell
.\.venv\Scripts\python.exe manage.py load_pb02_data
```

Django finds the command by its filename under management/commands. The command reads JSON. The workbook was used to prepare this snapshot. Editing Excel alone will not update an import.

**portal/management/commands/load_pb02_data.py | lines 12-23**

```python
class Command(BaseCommand):
    help = "Add missing sample activities and employee schedules from PB02-Sample-Data.xlsx."

    @transaction.atomic
    def handle(self, *args, **options):
        # The JSON snapshot keeps workbook column order and omits leave balances.
        path = Path(__file__).resolve().parents[2] / "pb02_data.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        employees = EmployeeProfile.objects.in_bulk(field_name="employee_id")
        missing = set(data["schedules"]) - employees.keys()
        if missing:
            raise CommandError("Missing employee profiles: " + ", ".join(sorted(missing)))
```

- 12-13 inherit Django's BaseCommand and provide help text.
- 15 wraps the import in one transaction. An unhandled error rolls back the changes from this run.
- 16 is the entry point Django calls. The extra arguments accept command options.
- 17-18 start from the command file, go up to portal and locate the JSON file. Path handles directory names.
- 19 reads UTF-8 text and converts JSON to Python lists and dictionaries.
- 20 fetches existing employee profiles into a dictionary keyed by E01, E02 and E03 in this sample.
- 21 subtracts the available employee codes from those needed by schedules.
- 22-23 stop with a clear CommandError if any required profile is missing. The command creates no accounts.

### Reading the three groups

| JSON group | Workbook order and conversion |
| --- | --- |
| meetings | Reference, employee, day, start, end, title, project, response. Dates and times are text in JSON. |
| tasks | Reference, employee, day, title, project, activity flag, daily hours. Yes and No became booleans. Empty hours became null. |
| schedules | Employee code maps to seven numbers in Monday to Sunday order. Manager rows and leave balances are omitted. |

The Expected and Excluded tabs are examples for later checks. Loading those as suggestions would give misleading results.

---

## 12. Why importing twice is safe

**portal/management/commands/load_pb02_data.py | lines 25-35**

```python
        # Only identify rows by their unique keys. Defaults preserve manual edits on reload.
        meetings = tasks = schedules = 0
        for ref, code, day, start, end, title, project, response in data["meetings"]:
            _, created = CalendarMeeting.objects.get_or_create(
                employee=employees[code], meeting_id=ref, meeting_date=day,
                defaults={
                    "start_time": start, "end_time": end, "activity_name": title,
                    "project_name": project, "response_status": response.lower(),
                },
            )
            meetings += created
```

- 25-26 start three counters at zero.
- 27 unpacks one meeting list into eight named variables in workbook order.
- 28-29 look up an existing row using only employee, meeting ID and day. The underscore discards the object because the command needs only the created flag.
- 30-34 supply the remaining values only for a new row. Lowercase matches the response choices. An edited title on an existing row survives.
- 35 adds one when created is True and zero when False.

**portal/management/commands/load_pb02_data.py | lines 37-45**

```python
        for ref, code, day, title, project, active, hours in data["tasks"]:
            _, created = JiraTaskActivity.objects.get_or_create(
                employee=employees[code], task_id=ref, activity_date=day,
                defaults={
                    "task_title": title, "project_name": project,
                    "has_activity": active, "logged_hours": hours,
                },
            )
            tasks += created
```

Lines 37-39 use task ID and activity date with the employee. Lines 40-44 keep the activity flag and hours separate, including zero and missing values. Line 45 counts new rows. JT01 on 7 December and JT01 on 11 December have different keys. Both survive.

**portal/management/commands/load_pb02_data.py | lines 47-52**

```python
        for code, week in data["schedules"].items():
            for weekday, hours in enumerate(week):
                _, created = EmployeeWorkingHours.objects.get_or_create(
                    employee=employees[code], weekday=weekday, defaults={"working_hours": hours}
                )
                schedules += created
```

Lines 47-48 visit each employee and number the seven values from zero. Lines 49-51 use employee and weekday as the key. Line 52 counts additions. Lines 54-56 print all three counts.

**Two protections.** get_or_create handles repeated imports. Unique constraints also prevent duplicate inserts from other code. Changing a key can make the original workbook row appear missing. The importer does not reconcile renamed keys.

---

## 13. Reading the automated tests

Django's TestCase uses a separate test database. Each test starts from a controlled starting point. Think of a test as prepare data, perform an action and check the result.

**portal/test_pb02_data.py | lines 16-27**

```python
def load_samples():
    output = StringIO()
    call_command("load_pb02_data", stdout=output)
    return output.getvalue()


class SampleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.before = list(Timesheet.objects.order_by("pk").values())
        load_samples()
```

- 16-19 capture command output in StringIO, a text buffer in memory. call_command runs the same loader without opening a terminal.
- 22-24 define the test class and prepare shared test data. `cls` refers to the class.
- 25 loads PB-01 demo data inside the test database.
- 26 saves an ordered snapshot of all timesheet fields. list evaluates the query now so later changes cannot alter the snapshot.
- 27 imports the Stage 02 data.

**portal/test_pb02_data.py | lines 64-72**

```python
    def test_reload_preserves_edits_and_timesheets(self):
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        meeting.activity_name = "Edited"
        meeting.save()
        self.assertIn("0 meetings, 0 Jira activities, 0 schedules", load_samples())
        meeting.refresh_from_db()
        self.assertEqual(meeting.activity_name, "Edited")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), self.before)
        self.assertFalse(TimesheetSuggestion.objects.exists())
```

- 64-67 pick MT01, change its title and save the edit.
- 68 checks that the repeated import reports zero additions in all three groups.
- 69-70 read the row back from SQLite and compare the title.
- 71 compares every timesheet with the earlier snapshot.
- 72 verifies that the loader generated no suggestions.

### What the other SampleTests cover

Lines 29-53 check meeting values, missing and zero logs, activity flags and both dates of JT01. Lines 54-63 compare the complete schedules. `assertCountEqual` compares values including repetitions without depending on order.

Lines 74-79 simulate a missing employee. Lines 80-101 exercise invalid intervals, hours and weekdays, including a valid 24. Lines 102-107 try duplicate bulk inserts for all three input models.

---

### 13. Reading suggestion tests

**portal/test_pb02_data.py | lines 120-127**

```python
    def suggestion(self, **changes):
        fields = dict(
            timesheet=self.sheet, activity_date=date(2026, 12, 7),
            source_type="jira", source_reference_id="JT02", activity_name="Style dashboard",
            project_name="Portal", suggestion_label="hours_required",
        )
        fields.update(changes)
        return TimesheetSuggestion(**fields)
```

Lines 110-118 create a test-only draft for E01 on 7 December with two hours already recorded. Lines 120-125 describe a valid JT02 suggestion. Line 126 replaces only the values a particular test needs. Line 127 uses `**fields` to pass the dictionary as named arguments. This returns an unsaved object.

**portal/test_pb02_data.py | lines 183-190**

```python
    def test_bulk_update_and_duplicate_on_sunday(self):
        row = self.suggestion(source_reference_id="JT10", activity_date=date(2026, 12, 13))
        TimesheetSuggestion.objects.bulk_create([row])
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.filter(pk=row.pk).update(source_reference_id="JT02")
        row.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.bulk_create([row])
```

- 183-185 insert JT10 for Sunday. This verifies the week boundary. It does not test whether a later generator would consider the activity eligible.
- 186-187 expect a database failure when the reference changes to JT02 on a day where it has no matching log.
- 188 clears the Python object's primary key so the next operation attempts a new row.
- 189-190 expect the database to reject the duplicate source key.

**Why use two context managers?** The inner `transaction.atomic()` rolls back the failed operation. The outer `assertRaises` verifies that the expected error occurred. Without a rollback the remaining queries in the test could fail because the transaction is broken.

| Test lines | Behaviour verified |
| --- | --- |
| 129-147 | Unknown hours, default status, separate recorded hours and duplicate suggestion rejection |
| 148-167 | Other employees, out-of-week dates, stale draft copies and forbidden initial confirmation |
| 168-182 | Bulk writes with invalid owner, absent source, incorrect day, prior week or approved sheet |
| 192-210 | Editing the project succeeds. Reassigning or deleting a linked source fails until the suggestion is removed. Both source types are covered. |
| 211-220 | The sheet's owner and week are protected. A status change succeeds. A later suggestion edit fails. |

**Reading an assertion.** assertEqual compares values. assertIsNone checks for an unknown value. assertRaisesMessage checks the exception type and part of its message. An expected rejection is a passing test.

---

## 14. Commands and verified results

Use PowerShell at the project root. The explicit Python path uses the project's virtual environment without needing to activate it.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py showmigrations portal
.\.venv\Scripts\python.exe manage.py test portal.test_pb02_data
.\.venv\Scripts\python.exe manage.py test
```

The first command checks configuration. The second asks if model changes need another migration without writing one. The third fails if migrations are pending. The fourth shows applied files. The last two run the focused and full suites.

### Observed during guide preparation

```text
System check identified no issues (0 silenced).
No changes detected
```

The migration check returned exit code 0. The complete suite reported the following result. Runtime varies by machine.

```text
Ran 76 tests in 10.156s

OK
```

There were 57 PB-01 tests and 19 PB-02 tests, including nine SampleTests and ten SuggestionTests. The earlier focused run passed all 19.

### Database evidence

| Check | Observed |
| --- | --- |
| Original first import | 12 meetings, 11 daily task records, 21 weekday rows |
| Repeat on an in-memory copy during guide preparation | Created 0 meetings, 0 Jira activities, 0 schedules. |
| Current database | 44 sample rows, 0 suggestions, 7 PB-02 triggers |
| Compared to pre-stage backup | All 6 users, 3 employees, 2 managers and 4 sheets unchanged |
| Recorded hours | TS01 6, TS02 4, TS03 7 pending review. TS04 2 draft. |

Employee schedules from Monday to Sunday are E01 [8,8,8,8,8,0,0], E02 [6,6,6,6,4,0,0] and E03 [7,7,7,7,7,0,0]. SQLite reported integrity OK and zero foreign key violations.

---

## 15. Common errors and troubleshooting

| Symptom | What to check |
| --- | --- |
| Python cannot find Django | Use the explicit virtual environment path in section 14 from the folder containing manage.py. |
| Unknown command | Check the app and the spelling load_pb02_data. Run from this project's manage.py. |
| No such table | Check showmigrations portal. Verify the database path and make an external backup before applying pending migrations. |
| Missing employee profiles | Check the reported public codes against PB-01. Do not create duplicate accounts or change passwords. |
| JSON file missing | Check portal/pb02_data.json and its filename. The command never opens Excel. |
| ValidationError | Read the field name. Check weekday, interval, draft status, owner and source day as appropriate. |
| IntegrityError | Inspect the unique key or trigger message. Bulk writes can fail directly in SQLite. |
| Source is referenced | A linked suggestion depends on this identity. Inspect the link before changing the code, day or owner. Keep protections enabled. |
| Migration reports invalid suggestion | Inspect the named row against its sheet and source. Preserve the backup and resolve the mismatch before retrying. |
| Database is locked | Finish other writes and close SQLite editors with open transactions before retrying. |
| Zero created | Normal on a complete import. Check counts and keys before assuming data is missing. |
| No suggestions visible | Expected here. There is no generation or frontend work in Stage 02. |

### Applying existing migrations on a setup that needs them

```powershell
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py migrate
```

Review the plan first. The second command changes the database. Back up SQLite outside the repository before applying migrations. This checkout already had migrations 0001 through 0004 applied. Never delete the existing database to solve a migration error.

---

## 16. Git commands for this project

Start with read-only inspection. Confirm the branch is `feature/pb02-timesheet-suggestions`.

```powershell
git branch --show-current
git status --short --branch
git diff -- portal/models.py
git diff --check
```

The branch command identifies the active branch. Status lists changed and untracked files. The diff shows unstaged edits to the tracked model file. The final command checks for whitespace problems. New untracked files do not appear in a normal diff.

### Optional staging and review

These are reference commands for a future commit. They were not executed while writing this guide. For a documentation-only commit, use only the two docs paths.

```powershell
git add portal/models.py portal/pb02_data.json
git add portal/management/commands/load_pb02_data.py
git add portal/migrations/0003_pb02_data.py
git add portal/migrations/0004_pb02_integrity.py
git add portal/test_pb02_data.py
git add docs/PB02/05-Study-Materials/Markdown/Stage-02-Database-Guide.md
git add docs/PB02/05-Study-Materials/Stage-02-Database-Guide.pdf
git diff --cached --stat
git diff --cached --check
git diff --cached
```

`git add` selects files for the next commit. The cached commands show the staged summary, whitespace check and actual text changes. Open the PDF separately because Git treats it as binary. Keep the database, database backups and virtual environment out of the commit.

### Optional commit after review

```powershell
git commit -m "PB-02 Stage 02 database models, sample data, tests and study guide"
```

A commit records the staged snapshot locally. It does not publish the branch. Adapt the message to what you actually staged.

---

## 17. Viva practice | Questions 1-10

### 1. What did you build in Stage 02?

I stored calendar, Jira and schedule data and prepared a table for future suggestions. I also added validation, a repeatable import and tests.

### 2. Why reuse PB-01?

It already stores the official employee and weekly sheet. Reusing those rows avoids creating a second version of the same person or sheet.

### 3. What is a Django model?

It is a Python class that describes stored data and its rules. A CalendarMeeting instance represents one meeting row.

### 4. What is a primary key?

It uniquely identifies one row. Django adds an integer id to each new table.

### 5. What is a foreign key?

It links a row to another table. A meeting stores the ID of its employee profile.

### 6. Why does a suggestion have no separate employee field?

Its timesheet already has an employee. A second owner field could disagree with the sheet.

### 7. Why can JT01 occur twice?

The employee, task and day form the unique key. Monday and Friday identify two separate logs.

### 8. Why use decimal fields?

They express hours with a defined number of decimal places. A separate check enforces the daily limit.

### 9. How do NULL and zero differ?

NULL means no value is known. Zero is a known value. JT02 has missing hours and JT05 has zero.

### 10. Why store cancelled meetings?

The source table preserves the workbook. Later eligibility rules can exclude cancelled meetings while the original evidence remains available.

---

## 17. Viva practice | Questions 11-20

### 11. How do you know a date is in the week?

Subtract the sheet's Monday. A difference from zero through six days is valid.

### 12. Why is the base model abstract?

The four models share the same save logic. An abstract parent gives them that code without creating a separate table.

### 13. What does full_clean do?

It runs validation before the shared save method writes a row. The custom clean method checks relationships as part of that process.

### 14. Why are triggers needed?

Bulk writes can skip the Python save method. SQLite triggers still check the linked sheet and source.

### 15. How many triggers were added?

Seven. Two protect suggestion writes, four protect the two source tables, and one protects the sheet's owner and week.

### 16. What is a migration?

It records an ordered database change that another developer can apply. Here 0003 creates tables and 0004 adds protections.

### 17. Why is the loader safe to repeat?

It searches by each unique key and supplies initial values only when creating a missing row.

### 18. Why use a transaction?

If a later operation fails, earlier changes from that same import are rolled back. This avoids a partial import.

### 19. How do you know suggestions leave recorded hours alone?

The test saves a suggestion and reloads a sheet that already has two hours. The total is still two.

### 20. What evidence shows the stage is complete?

All 76 tests passed, the sample counts match, repeated loading added zero rows and the PB-01 records matched the backup. Future generation is outside this evidence.

---

## 18. Stage completion checklist

### Database and data

- [x] Four new models reuse EmployeeProfile and Timesheet.
- [x] Existing employee and week uniqueness remains in place.
- [x] Migrations 0003 and 0004 are applied. Seven triggers are present.
- [x] The earlier workbook comparison matched the JSON and all 44 input rows.
- [x] All 21 weekday capacities are present for the three employees.
- [x] Unknown hours remain distinct from zero.
- [x] A repeat import creates zero new rows.
- [x] The existing database contains zero suggestions.

### Verification and scope

- [x] Full suite passed with 57 existing and 19 new tests.
- [x] System checks and migration checks passed.
- [x] PB-01 accounts, profiles and TS01 through TS04 match the backup.
- [x] No week selection, automatic draft creation, suggestion calculations or frontend changes were introduced in this guide.
- [x] Confirmation, rejection, submission, approval and leave workflows remain outside this stage.

### One-minute explanation to practise

Ravi has two JT01 logs. The loader keeps both because the dates differ. When the command runs again it finds the same keys and creates nothing. A future suggestion would need a draft sheet for Ravi, a matching source and a date inside that week. Django checks normal saves and SQLite checks bulk writes. The suggestion has its own hours field, so importing or storing a suggestion never adds those hours to Ravi's recorded total.

**Final self-check.** Explain why Monday's JT01 log cannot replace Friday's log, why JT02 is blank, and why a complete Stage 02 database has zero suggestions. If you can point to the relevant model, loader and test for each answer, you are ready to demonstrate this stage.
