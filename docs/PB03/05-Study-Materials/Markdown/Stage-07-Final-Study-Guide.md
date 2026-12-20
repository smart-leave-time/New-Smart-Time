# PB-03 Stage 07 · Final study guide

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Demonstrate the feature and explain the evidence to a reviewer. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-07-Final-Study-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Tell the story of one week](#supplement-1)
2. [Trace ownership in the database](#supplement-2)
3. [Preserve the original and the decision](#supplement-3)
4. [Store work without a suggestion](#supplement-4)
5. [Explain the upgrade without running it](#supplement-5)
6. [Why Load Week preserves decisions](#supplement-6)
7. [Explain the dashboard result](#supplement-7)
8. [Demonstrate the feature in a QA copy](#supplement-8)
9. [Prepare the handover](#supplement-9)
10. [Commands, results and completion checklist](#supplement-10)
11. [Viva practice · 1 to 5](#supplement-11)
12. [Viva practice · 6 to 10](#supplement-12)
13. [Viva practice · 11 to 15](#supplement-13)

<a id="supplement-1"></a>

## 01 · Tell the story of one week

**Objective** · Demonstrate the working feature, explain the code behind it and hand over a reproducible set of expectations. R01–R10 cover decisions, manual work, correctness, retries and access. Independent acceptance and GitHub integration remain separate tasks.

### What Stage 07 supplied

Developer-Documents contains fourteen technical files. QA-Handover contains six Markdown files and five workbooks. The [handover folder](../../04-Testing/Reports/Handovers) has a ZIP for each team. [Development progress](../../04-Testing/Reports/Development-Progress.md) records the stages. The seven paired study guides connect the stages. No new runtime feature belongs to this stage.

```text
Application architecture
Browser -> Django routes -> employee and sheet checks
                         -> forms and entry transaction -> SQLite
Browser <- HTML and CSS  <- week summary <-----------------+
                         <- dashboard reads saved total
```

### Read the code in order

1. Stage 01 compares business goals and the PB-02 baseline.

2. Stage 02 explains every storage field, the migration and its tests.

3. Stages 03 and 04 explain decisions, manual work and hours.

4. Stage 05 connects the web page and Stage 06 reproduces the tests.

5. Use this guide to check the sample, communicate limitations and prepare a review.

> Show the difference between suggested time and an employee’s saved time before describing any code.

<a id="supplement-2"></a>

## 02 · Trace ownership in the database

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

A Django account can have one employee or manager profile. Each employee has one manager, and can own many sheets. The sheet foreign key tells us the owner of each suggestion and manual row. The diagram shows key columns. The complete field list is in the data dictionary.

> PK identifies one row. FK points to another table. Source references match activities using the employee, type, reference and local date.

<a id="supplement-3"></a>

## 03 · Preserve the original and the decision

**[portal/models.py](../../../../portal/models.py#L225-L243) · Lines 225–243**

```python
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

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["timesheet", "source_type", "source_reference_id", "activity_date"],
                name="unique_sheet_source_day",
            ),
```

| Lines | How to read the code |
| --- | --- |
| 225–229 | Keep the source title, project, optional duration, label and warning. NULL lets the database represent unknown hours. |
| 230–232 | confirmation_status stores one of three choices. Creation defaults to Unconfirmed. |
| 233–236 | A separate final duration and project hold the employee’s confirmation. Model storage permits zero. Positive input is enforced by the later employee form. |
| 238–243 | Meta groups database rules. Uniqueness combines sheet, source type, reference and date. Two days of JT01 are independent. |

A source can still say Portal and 3.00 after the employee explicitly confirms Internal and 2.50. Keep both pieces of evidence. A rejected row retains the source but has no final project or hours.

> Without separate final values, correcting one activity could erase the original suggestion. There is no separate Edited state.

<a id="supplement-4"></a>

## 04 · Store work without a suggestion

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
| 322–324 | Inherit the shared validation hook. The required parent supplies the owner. PROTECT guards deletion. manual_entries is the reverse accessor. |
| 325–328 | Declare date, project, decimal amount and UUID. Each describes one manual entry. |
| 330–332 | Prevent a second insert with the same sheet and save ID. A new intended save has a different key. |
| 333–336 | Check nonnegative values, width and precision at the database. Round supplies a value for comparison. |
| 337–342 | Require a non-whitespace character in the project. The form also validates it against the employee’s choices. |

> A manual row is already counted when saved. It does not need a suggestion, a fake source or a second confirmation. Changing saved manual records is outside this MVP.

<a id="supplement-5"></a>

## 05 · Explain the upgrade without running it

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
| 24–25 | A data migration asks the historical app registry for Timesheet and selects the database being upgraded. |
| 26–27 | Update opening_hours using each row’s own total_hours. F is a database field expression. This preserves the earlier timestamp. |
| 30–34 | The reversal check locates the three relevant tables in the historical schema. |
| 35–39 | Look for manual work, a reviewed suggestion or a difference between opening and stored totals. |
| 40 | Stop an unsafe downgrade with IrreversibleError instead of silently losing work. |

The Stage 02 migration is already installed. No further migration was required. The existing backup belongs outside Git. Keep later changes separately and rehearse recovery on a disposable copy.

> In the verified project, the ten sheets hold 19.00 earlier hours. A global zero default would have destroyed the meaning of those old records.

<a id="supplement-6"></a>

## 06 · Why Load Week preserves decisions

**[portal/suggestions.py](../../../../portal/suggestions.py#L102-L122) · Lines 102–122**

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

    # Remove only obsolete draft suggestions, never their source records.
    obsolete = draft.suggestions.filter(confirmation_status="unconfirmed").exclude(pk__in=active_ids)
    # Avoid taking a SQLite write lock on unchanged weeks.
    if obsolete.exists():
        obsolete.delete()
```

| Lines | How to read the code |
| --- | --- |
| 102–106 | Read an eligible PB-02 activity. Find the matching row on this draft or create one using source defaults. |
| 107–109 | Keep the active ID. A created or reviewed row needs no refresh edits. continue moves to the next activity. |
| 110–116 | Compare fields of an untouched suggestion. Only changed names are included in update_fields when saving. |
| 118–122 | Limit obsolete rows to unconfirmed suggestions outside the active IDs. Delete them only when any exist. |

> If the final filter ignored status, a rejected task with a missing worklog could disappear on reload. Reviewed rows and manual work are queried separately for the page.

<a id="supplement-7"></a>

## 07 · Explain the dashboard result

**[portal/views.py](../../../../portal/views.py#L69-L79) · Lines 69–79**

```python
def dashboard(request, role):
    # Recheck on every visit, including direct links and role changes.
    if portal_role(request.user) != role:
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    # The table needs all visible rows. Reuse that one query for every summary.
    sheets = visible_timesheets(request.user).select_related("employee__user").order_by(
        "-week_start", "timesheet_id"
    )
    for sheet in sheets:
        sheet.week_end = sheet.week_start + timedelta(days=6)
```

**[portal/views.py](../../../../portal/views.py#L88-L94) · Lines 88–94**

```python
    return render(request, "portal/dashboard.html", {
        "summary": summary,
        "timesheets": sheets,
        "record_count": len(sheets),
        "total_hours": sum((sheet.total_hours for sheet in sheets), Decimal("0.00")),
        **workspace_identity(request.user),
    })
```

| Lines | How to read the code |
| --- | --- |
| 69–72 | The dashboard view checks the current role on every visit. A mismatch is forbidden. |
| 74–77 | visible_timesheets supplies the allowed records. select_related fetches the employee and account together. Order by the newest Monday first. |
| 78–79 | Derive each final Sunday from the Monday. |
| 88–94 | Render a template using all permitted rows, their count, the sum of stored totals and the viewer’s identity. |

| Screen | Worked example |
| --- | --- |
| My Timesheet | Monday 3.00 and Tuesday 1.25 yield 4.25 for the selected draft. |
| Employee dashboard | TS01 6.00 plus TS04 2.00 plus the new 4.25 gives 12.25. |
| Manager M01 | Pending TS01 and TS02 give 10.00. A direct report’s new draft remains private. |

> The dashboard has no second calculation of line items. A successful transaction updates its source of truth.

<a id="supplement-8"></a>

## 08 · Demonstrate the feature in a QA copy

Follow QA-Handover/Test-Environment-Setup.md using an isolated project database. Set private demo credentials interactively. From the project directory, start the server and open the local address shown.

```powershell
python manage.py runserver
```

1. Sign in as E01. Choose 7 December 2026 and Load Week. At the controlled cutoff there are nine suggestions. After the weekend there are eleven. Neither state records time automatically.

2. Confirm Monday MT01 for 0.50. Check the badge and the date.

3. Choose Edit on Monday JT01. Set Internal and 2.50. Choose Save and confirm. Compare the original Portal 3.00 with the final values.

4. Reject JT02. Explain why no hours are needed for a rejection.

5. Add work on Tuesday 8 December. Use Portal and 1.25. Show the 4.25 week and the remaining Friday JT01.

6. Reload, visit saved details, then open Dashboard. Sign out, sign in and revisit the week. Check M01 in a separate session.

> A confirmed or rejected row cannot be reopened. Always rehearse in a private disposable database so the next demo can start from the same initial state.

<a id="supplement-9"></a>

## 09 · Prepare the handover

| Evidence | What it proves |
| --- | --- |
| Developer report | System checks, migration state, test counts, the initial concurrency failure and its retest. |
| Manual workbook | The 56 cases have expected results and space for independent observations. A dropdown is not execution evidence. |
| Regression workbook | A subset of 29 shared IDs for reruns. Count each distinct scenario once. |
| Technical documentation | Source map, calculation, rule limits, dictionary, history, tests, traceability and AI assistance. |
| QA package | Setup, account IDs, cases, expected data, defect tracking, acceptance criteria and pending decision form. |
| Git status | The active branch has local changed and new files. The original commit alone does not contain this build. |

### Decisions to communicate

An employee's own feeds supply the demo list. The BA has not specified a production catalogue, additional day cap, handling of old undated work or submission process. There is no manual correction workflow, approval, leave or reporting change.

> The tested working tree is local. Independent QA must record its own actual results against an identified build. Review, acceptance and merge have not happened.

<a id="supplement-10"></a>

## 10 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_workflow
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The local application passed the Stage 06 full suite after the concurrency correction. No independent execution or approval has been recorded.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

If the demo cannot save, verify the active account, private fixture, schema and project choices. An old spreadsheet expectation might depend on the controlled test clock.

### Stage checklist

- [x] Supply the developer and QA folders, guides, packages and evidence.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-11"></a>

## 11 · Viva practice · 1 to 5

**01. How would you describe PB-03 in one sentence?**

Employees review suggested work and add missing time on their own draft.

**02. Why keep the original source?**

It explains the suggestion even after an employee correction.

**03. Why is Edited a comparison?**

Confirmed final fields can differ from the original without needing another status.

**04. What prevents double counting?**

Unique source identities, manual save keys and independent sums.

**05. What makes the calculation atomic?**

The parent and child saves run in one database transaction.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-12"></a>

## 12 · Viva practice · 6 to 10

**06. Which sheet proves preservation?**

TS04 has an opening two hours without a daily split.

**07. Why do 4.25 and 12.25 coexist?**

The first is the week and the second includes earlier E01 sheets.

**08. What does M01 see?**

The original two pending reports totalling 10.00 hours.

**09. Who supplies demo projects?**

The current employee’s own Calendar and Jira feeds.

**10. What happens after six lock failures?**

The server returns 503 and asks the user to retry the same form.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-13"></a>

## 13 · Viva practice · 11 to 15

**11. Is a 24-hour daily cap enforced?**

No additional cap has been approved.

**12. Which migration added manual storage?**

Portal migration 0005_pb03_storage.

**13. Why is the base commit insufficient?**

The implementation and handover are local working-tree changes.

**14. Can the team claim independent QA?**

No. The workbook is pending and the reviewer must record the outcome.

**15. What belongs to a later backlog?**

Submission policy, manager approval, reporting and leave changes remain separate.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
