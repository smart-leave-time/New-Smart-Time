# PB-03 Stage 04 · Manual entries

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Save missing work once and reconcile a week with its days. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-04-Manual-Entries-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Add missing work and count it once](#supplement-1)
2. [The manual form adds two fields](#supplement-2)
3. [Validate the selected week on the server](#supplement-3)
4. [Read the two collections independently](#supplement-4)
5. [Tell a retry from a new entry](#supplement-5)
6. [Prepare seven day groups](#supplement-6)
7. [Separate decisions from outstanding work](#supplement-7)
8. [Send the totals to My Timesheet](#supplement-8)
9. [Trace the actual calculation test](#supplement-9)
10. [Commands, results and completion checklist](#supplement-10)
11. [Viva practice · 1 to 5](#supplement-11)
12. [Viva practice · 6 to 10](#supplement-12)
13. [Viva practice · 11 to 15](#supplement-13)

<a id="supplement-1"></a>

## 01 · Add missing work and count it once

**Objective** · Add manual work to an owned draft while preserving every recorded hour. R05–R10 require valid dates, projects, durations, ownership, durable storage, accurate totals and safe retries.

### Files and database links

The manual route in portal/urls.py calls views.record_work. The same handler saves suggestions. ManualEntryForm in forms.py inherits the hours and project fields. entries.py validates the weekly amount and creates a ManualTimesheetEntry. suggestions.py builds the day groups. The new test_pb03_manual.py exercises eleven cases.

```text
Activity diagram
Add work -> GET editor -> fill in date, project and hours
   Cancel -> return to the same week without a write
   Save   -> POST -> owned draft? -> no -> deny
                       |
                      yes -> valid? -> no -> show field errors
                              |
                             yes -> same key? -> compare old values
                                     new key  -> check weekly amount
                                              -> save row and total
                                              -> redirect to week
```

> From the same blank week, an extra 1.25 means 1 hour and 15 minutes. An hour has 60 minutes. Multiply the decimal fraction 0.25 by 60.

<a id="supplement-2"></a>

## 02 · The manual form adds two fields

**[portal/forms.py](../../../../portal/forms.py#L57-L70) · Lines 57–70**

```python
class ManualEntryForm(EntryForm):
    activity_date = forms.DateField(
        label="Work date", input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    save_id = forms.UUIDField(initial=uuid4, widget=forms.HiddenInput)
    field_order = ["activity_date", "project_name", "hours", "save_id"]

    def __init__(self, sheet, *args, **kwargs):
        super().__init__(sheet, *args, **kwargs)
        self.fields["activity_date"].widget.attrs.update({
            "min": sheet.week_start.isoformat(),
            "max": (sheet.week_start + timedelta(days=6)).isoformat(),
        })
```

| Lines | How to read the code |
| --- | --- |
| 57 | Inherit from EntryForm. This reuses the valid project list and positive decimal rule. |
| 58–61 | DateField converts the submitted year-month-day string to a Python date. A DateInput widget draws an HTML date input. |
| 62 | UUIDField validates the submission key. Passing uuid4 without parentheses asks Django to generate an identifier for each new form. HiddenInput keeps it out of the visible fields. |
| 63 | field_order controls the order in the editor and keyboard navigation. |
| 65–66 | Initialise the shared fields and remember the selected sheet. |
| 67–70 | Add the Monday and Sunday in ISO format to the HTML date picker. Six days after Monday is Sunday. |

> A new save identifier distinguishes separate pieces of work. The UUID is not an employee identity. The server still finds the correct draft using the session and reference.

<a id="supplement-3"></a>

## 03 · Validate the selected week on the server

**[portal/forms.py](../../../../portal/forms.py#L72-L76) · Lines 72–76**

```python
    def clean_activity_date(self):
        day = self.cleaned_data["activity_date"]
        if not 0 <= (day - self.sheet.week_start).days < 7:
            raise forms.ValidationError("Choose a date inside the selected week.")
        return day
```

| Lines | How to read the code |
| --- | --- |
| 72 | Django automatically calls a method called clean_activity_date after it converts this field. |
| 73 | Retrieve the converted date from cleaned_data. A malformed date fails earlier. |
| 74 | Subtract the Monday. Keep day offsets from 0 through 6. The negative and next-week offsets are outside the selected week. |
| 75 | Raise a validation error on this field. A user can correct the input without losing the rest of the form. |
| 76 | Return the valid date for later saving. |

| Work date | Offset | Outcome |
| --- | --- | --- |
| Sunday 6 December | −1 | Outside this week |
| Monday 7 December | 0 | First allowed day |
| Tuesday 8 December | 1 | Example manual work |
| Sunday 13 December | 6 | Last allowed day |
| Monday 14 December | 7 | Outside this week |

> A browser date picker is a convenience. A request can arrive without it. The model and SQLite triggers also protect the relationship with the week.

<a id="supplement-4"></a>

## 04 · Read the two collections independently

**[portal/entries.py](../../../../portal/entries.py#L22-L34) · Lines 22–34**

```python
def recorded_hours(sheet):
    confirmed = sheet.suggestions.filter(confirmation_status=ConfirmationStatus.CONFIRMED)
    # Sum separately to avoid multiplying contributions in a join.
    return (sheet.opening_hours
            + sum(confirmed.values_list("final_hours", flat=True))
            + sum(sheet.manual_entries.values_list("hours", flat=True)))


def fits_week(form):
    if form.sheet.total_hours + form.cleaned_data["hours"] > Decimal("168"):
        form.add_error("hours", "This would exceed the weekly limit of 168 hours.")
        return False
    return True
```

| Lines | How to read the code |
| --- | --- |
| 22–23 | A reverse relationship selects confirmed suggestions on this sheet. An unconfirmed or rejected row cannot enter this calculation. |
| 24–25 | Begin with opening_hours, including any earlier PB-01 time. |
| 26 | Fetch only the chosen final amounts. flat=True gives a series of numbers for sum. |
| 27 | Fetch manual hours separately. There is no join multiplying rows between these collections. |
| 30–31 | Compare the current saved amount plus the proposed new work with the existing weekly ceiling. Earlier code verifies the current balance. Exactly 168 passes. |
| 32–34 | Attach the error to the hours field and return False if over. Otherwise return True. |

Imagine two confirmed rows and two manual rows. Joining both lists could give four pairs and repeat amounts. Independent sums prevent this error.

> A schedule supplies a warning. Never add scheduled hours to the total. The proposed 24-hour daily maximum has not been approved.

<a id="supplement-5"></a>

## 05 · Tell a retry from a new entry

**[portal/entries.py](../../../../portal/entries.py#L37-L51) · Lines 37–51**

```python
def add_manual(sheet, data):
    form = ManualEntryForm(sheet, data)
    if not form.is_valid():
        return form
    values = form.cleaned_data
    existing = sheet.manual_entries.filter(save_id=values["save_id"]).first()
    if existing:
        if any(getattr(existing, key) != value for key, value in values.items()):
            form.add_error(None, "This form was already saved. Choose Add work for a new entry.")
            return form
        return "This manual entry was already saved."
    if not fits_week(form):
        return form
    sheet.manual_entries.create(**values)
    return "Manual entry saved."
```

| Lines | How to read the code |
| --- | --- |
| 37–40 | Bind submitted data. Return field errors immediately if any value is invalid. |
| 41–42 | Keep the clean values. Look for this UUID inside the current sheet only. |
| 43–44 | Compare every submitted field with the existing row using any and getattr. One difference means this is a changed request using an old identifier. |
| 45–46 | add_error(None, ...) creates a whole-form message. The old entry remains unchanged. |
| 47 | Identical values mean the previous save worked. Return a message without inserting a row. |
| 48–49 | Only new work needs room in the week. A retry of a week already at 168 is still safe. |
| 50–51 | The reverse manager supplies the parent. Double stars turn the cleaned dictionary into named fields. Create one validated row and return feedback. |

> New forms may intentionally use the same date, amount and project. A database uniqueness constraint on those three values would discard legitimate work. The unique pair is the sheet and save ID.

<a id="supplement-6"></a>

## 06 · Prepare seven day groups

**[portal/suggestions.py](../../../../portal/suggestions.py#L13-L16) · Lines 13–16**

```python
from .models import (
    CalendarMeeting, ConfirmationStatus, EmployeeWorkingHours, JiraTaskActivity, MeetingResponse,
    SourceType, SuggestionLabel, Timesheet, TimesheetStatus,
)
```

**[portal/suggestions.py](../../../../portal/suggestions.py#L125-L136) · Lines 125–136**

```python
def week_summary(sheet):
    schedule = dict(EmployeeWorkingHours.objects.filter(
        employee_id=sheet.employee_id,
    ).values_list("weekday", "working_hours"))
    days = {}
    for weekday in range(7):
        day = sheet.week_start + timedelta(days=weekday)
        days[day] = {
            "date": day, "rows": [], "total": Decimal("0.00"),
            "capacity": schedule.get(weekday), "excess": None,
            "reviewed": [], "manual": [], "recorded": Decimal("0.00"),
        }
```

| Lines | How to read the code |
| --- | --- |
| 13–16 | Import the status choices alongside the PB-02 source, sheet and schedule models. A named choice avoids misspelling a stored value. |
| 125–128 | Read weekday and capacity for the sheet’s employee. dict builds a lookup keyed by weekday. |
| 129–131 | Begin an empty dictionary and loop seven times starting at zero. Add each offset to the Monday. |
| 132–134 | Provide a date, pending rows, zero known suggestion hours and optional schedule. None means no schedule was found. |
| 135–136 | Give each day its own reviewed list, manual list and recorded amount. Each starts empty or zero. |

> If all days shared a single list, Tuesday could show Monday’s work. New lists are created inside the loop. A zero-hour Saturday is distinct from no schedule.

<a id="supplement-7"></a>

## 07 · Separate decisions from outstanding work

**[portal/suggestions.py](../../../../portal/suggestions.py#L138-L159) · Lines 138–159**

```python
    rows = sheet.suggestions.order_by(
        "activity_date", "source_type", "source_reference_id",
    )
    required = unconfirmed = 0
    for row in rows:
        day = days[row.activity_date]
        if row.confirmation_status != ConfirmationStatus.UNCONFIRMED:
            day["reviewed"].append(row)
            if row.confirmation_status == ConfirmationStatus.CONFIRMED:
                day["recorded"] += row.final_hours
            continue
        unconfirmed += 1
        day["rows"].append(row)
        if row.suggested_hours is None:
            required += 1
        else:
            day["total"] += row.suggested_hours

    for entry in sheet.manual_entries.order_by("activity_date", "pk"):
        day = days[entry.activity_date]
        day["manual"].append(entry)
        day["recorded"] += entry.hours
```

| Lines | How to read the code |
| --- | --- |
| 138–141 | Order all suggestions by day, source and reference. Start separate counts for missing hours and pending rows. |
| 142–145 | For each source, find its day. Keep reviewed rows together so both confirmed and rejected decisions stay visible. |
| 146–148 | Add only a confirmed final duration. continue skips all remaining suggestion logic for both reviewed states. |
| 149–152 | Count the unconfirmed row, append it to the pending list and count unknown durations. |
| 153–154 | Add only known suggested time to the outstanding total. |
| 156–159 | Read manual rows in a stable order. Append each to its own day and add its hours once. |

> At the test cutoff the outstanding 16.00 loses the original 0.50 and 3.00 after reviewing MT01 and JT01. The new suggested total is 12.50. The confirmed correction of 2.50 goes into recorded time instead.

<a id="supplement-8"></a>

## 08 · Send the totals to My Timesheet

**[portal/suggestions.py](../../../../portal/suggestions.py#L161-L174) · Lines 161–174**

```python
    for day in days.values():
        # A missing schedule is different from a scheduled day off.
        if day["capacity"] is not None:
            day["excess"] = max(Decimal("0.00"), day["total"] - day["capacity"])
            day["recorded_excess"] = max(Decimal("0.00"), day["recorded"] - day["capacity"])

    return {
        "days": list(days.values()),
        "suggested_total": sum(day["total"] for day in days.values()),
        "unconfirmed_count": unconfirmed,
        "has_entries": any(day["reviewed"] or day["manual"] for day in days.values()),
        "calculated_total": sheet.opening_hours + sum(day["recorded"] for day in days.values()),
        "required_count": required,
    }
```

| Lines | How to read the code |
| --- | --- |
| 161–163 | Use a schedule only when the weekday has one. Zero is a valid capacity. |
| 164–165 | Calculate how much each total exceeds the schedule. max keeps negative differences at zero. These are separate warnings for known suggestions and recorded work. |
| 167–170 | Return a dictionary with ordered daily data, remaining known hours and unconfirmed count. |
| 171 | any tells the template if any reviewed or manual lines exist. This helps identify a completed review. |
| 172 | The cross-check is opening hours plus the seven recorded day amounts. Undated PB-01 amounts remain weekly only. |
| 173–174 | Return the number of pending rows needing hours and close the dictionary. |

> In a TS04 test copy, Tuesday 1.25 and undated 2.00 make 3.25. Assigning the opening amount to a particular day would invent data.

<a id="supplement-9"></a>

## 09 · Trace the actual calculation test

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L25-L39) · Lines 25–39**

```python
    def test_worked_example_and_dashboard(self):
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        page = self.add()
        self.total("4.25")
        days = page.context["days"]
        self.assertEqual([d["recorded"] for d in days], [3, Decimal("1.25"), 0, 0, 0, 0, 0])
        self.assertEqual(page.context["calculated_total"], Decimal("4.25"))
        self.assertEqual(page.context["suggested_total"], Decimal("12.50"))
        self.assertEqual(page.context["unconfirmed_count"], 6)
        dashboard = self.client.get(reverse("portal:employee"))
        self.assertEqual(dashboard.context["total_hours"], Decimal("12.25"))
        detail = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(detail, "4.25")
```

| Lines | How to read the code |
| --- | --- |
| 25–29 | Confirm MT01, correct Monday JT01 to 2.50, reject JT02 and submit the default Tuesday entry. |
| 30–32 | Read the saved amount, then compare each daily contribution. The remaining five days are zero. |
| 33–35 | The week must reconcile to 4.25 with 12.50 known suggested hours and six pending rows. |
| 36–37 | Ask for the dashboard. The two earlier sheets add 8.00, so the total across all visible weeks is 12.25. |
| 38–39 | Open the saved detail and verify the same 4.25 as My Timesheet. |

> If the screen simply added the submitted number without storing the parent, this test would catch the mismatch on a fresh request.

<a id="supplement-10"></a>

## 10 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_manual
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The manual stage passed 58 focused tests in 4.745 seconds. The 11 manual tests include TS04 and replay cases.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

For an invalid date, compare the chosen Monday and Sunday. For a retry conflict, inspect the existing row before opening another form.

### Stage checklist

- [x] Check the 4.25 example and TS04’s two-hour opening balance.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-11"></a>

## 11 · Viva practice · 1 to 5

**01. Which model stores manual work?**

ManualTimesheetEntry.

**02. How is its owner found?**

Follow the timesheet foreign key to the employee.

**03. Why not add an employee field?**

It could disagree with the sheet's owner.

**04. Which required values come from the user?**

The date, project and positive hours.

**05. Who creates the save key?**

The form uses uuid4 to produce one key for a new intention.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-12"></a>

## 12 · Viva practice · 6 to 10

**06. Why pass uuid4 without parentheses?**

Django should call it for each new form.

**07. What if a request is repeated?**

The same key and values return the original effect.

**08. What if the same key has changed data?**

The form reports a conflict and preserves the saved entry.

**09. Can separate entries share a day?**

Yes, distinct saves can describe different work.

**10. How many minutes is 1.25 hours?**

Seventy-five minutes.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-13"></a>

## 13 · Viva practice · 11 to 15

**11. Why choose Decimal?**

The calculation needs accurate hundredths of an hour.

**12. What goes into the weekly amount?**

Opening, confirmed final and saved manual hours.

**13. What happens to a rejected row?**

It stays visible and adds zero.

**14. Why separate sums?**

A join could repeat amounts when both collections have several rows.

**15. Does a warning cap hours?**

No. The existing weekly maximum still applies.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
