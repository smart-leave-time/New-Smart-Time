# PB-03 Stage 03 · Suggestion decisions

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Trace the difference between an original source and a final choice. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-03-Suggestion-Decisions-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Turn an employee choice into one write](#supplement-1)
2. [Which URL receives the button?](#supplement-2)
3. [The view’s toolbox](#supplement-3)
4. [Validate a project and a duration](#supplement-4)
5. [Build the selector from the right employee](#supplement-5)
6. [Detect a changed source](#supplement-6)
7. [Find the suggestion or refuse](#supplement-7)
8. [Direct or edited confirmation](#supplement-8)
9. [The all-or-nothing transaction](#supplement-9)
10. [POST and temporary database locks](#supplement-10)
11. [Return an error or a new week](#supplement-11)
12. [Commands, results and completion checklist](#supplement-12)
13. [Viva practice · 1 to 5](#supplement-13)
14. [Viva practice · 6 to 10](#supplement-14)
15. [Viva practice · 11 to 15](#supplement-15)

<a id="supplement-1"></a>

## 01 · Turn an employee choice into one write

**Objective** · Trace confirmation, editing and rejection through the Django request. Find where the employee’s original Calendar or Jira evidence is protected. Requirements R01–R04 and R06–R10 cover these actions.

### Files created and changed

The new portal/entries.py contains decision and calculation functions. Changes in forms.py, urls.py and views.py connect them to HTML. The new test_pb03_decisions.py checks twelve scenarios. Sections on manual work and lock retries refer to the final integrated version of the same code.

```text
Timesheet decision workflow
Unconfirmed -> Confirm known hours -------> Confirmed
            -> Edit -> Save and confirm --> Confirmed
                    -> Cancel ------------> Unconfirmed
            -> Reject --------------------> Rejected
```

Only Confirmed contributes time. There is no reopen action. The original source stays attached to every outcome.

### Try Ravi’s Monday

On E01’s draft for 7 December 2026, confirm MT01 at 0.50. Change JT01 from 3.00 on Portal to 2.50 on Internal and choose Save and confirm. Reject JT02 because the worklog is missing. The result is 3.00. Friday’s JT01 still has 1.50 suggested.

> An employee owns many sheets. Each sheet has many suggestions. Look up the parent before the child. A row ID on its own does not tell the view who may change it.

<a id="supplement-2"></a>

## 02 · Which URL receives the button?

A URL pattern maps a browser address to a Python function. Django fills the angle-bracket parts using the submitted address.

**[portal/urls.py](../../../../portal/urls.py#L7-L18) · Lines 7–18**

```python
urlpatterns = [
    path("", views.sign_in, name="sign_in"),
    path("employee/", views.dashboard, {"role": "employee"}, name="employee"),
    path("employee/my-timesheet/", views.my_timesheet, name="my_timesheet"),
    path(
        "employee/my-timesheet/<str:reference>/suggestions/<int:row_id>/",
        views.record_work, name="decision",
    ),
    path(
        "employee/my-timesheet/<str:reference>/manual/",
        views.record_work, name="manual_entry",
    ),
```

| Lines | How to read the code |
| --- | --- |
| 7–10 | The list retains the existing sign-in, dashboard and week picker. Load Week has its own route. |
| 11–12 | Start the decision path. The public sheet reference is a string. The row key is an integer. |
| 13–14 | Call the shared record_work view. The name decision lets templates and tests build the URL with reverse. |
| 15–18 | The manual route omits the child key. The view uses the default None. There is no suggestion to look up. |

> Without separate routes, a button could accidentally call Load Week. That path regenerates suggestions and cannot record a decision.

<a id="supplement-3"></a>

## 03 · The view’s toolbox

Follow the imports before reading the decorators. Existing names and new names appear together because the same file still serves the dashboard.

**[portal/views.py](../../../../portal/views.py#L8-L24) · Lines 8–24**

```python
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, OperationalError
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .entries import save_entry, source_version
from .forms import EntryForm, ManualEntryForm, SignInForm, WeekSelectionForm, portal_role
from .models import TimesheetStatus
from .permissions import visible_timesheets
from .suggestions import refresh_suggestions, week_summary
```

| Lines | How to read the code |
| --- | --- |
| 8–10 | messages stores feedback across a redirect. Login and logout manage sessions. login_required blocks anonymous use. |
| 11–13 | PermissionDenied stops forbidden operations. ValidationError describes bad values. Database exceptions distinguish integrity problems from operational failures. Response objects can carry a status. |
| 14–16 | render returns HTML, redirect requests another page, reverse builds an address, and timezone supplies the clock. |
| 17–18 | never_cache protects private output. The request decorators restrict allowed HTTP methods. |
| 20–21 | A leading dot imports from this application. Reuse the entry functions, forms and role checks. |
| 22–24 | Import sheet states, the shared visibility query, the generator and the page summary. |

> A decorator is a wrapper placed above a function with @. The decorator runs even when someone bypasses the visible page and calls its address directly.

<a id="supplement-4"></a>

## 04 · Validate a project and a duration

The shared form has required fields. A class collects their declarations. Each request creates a fresh instance.

**[portal/forms.py](../../../../portal/forms.py#L1-L8) · Lines 1–8**

```python
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from .models import CalendarMeeting, JiraTaskActivity
```

**[portal/forms.py](../../../../portal/forms.py#L35-L44) · Lines 35–44**

```python
class EntryForm(forms.Form):
    project_name = forms.ChoiceField(label="Project")
    hours = forms.DecimalField(
        min_value=Decimal("0.01"), max_digits=5, decimal_places=2,
        error_messages={"min_value": "Enter hours greater than zero."},
    )

    def __init__(self, sheet, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sheet = sheet
```

| Lines | How to read the code |
| --- | --- |
| 1–3 | Dates support the week. Decimal represents hours without binary rounding. uuid4 supplies a manual form identifier. |
| 5–8 | Import Django forms and existing login helpers. The two activity models supply project choices. |
| 35–36 | Inherit Django’s Form class. ChoiceField accepts only an offered value. |
| 37–40 | DecimalField allows five digits overall and two fractional places. The smallest allowed form value is 0.01. The database has separate storage rules. |
| 42–44 | The constructor receives a sheet. Pass positional and named arguments to the parent, then retain the sheet for date and hours checks. |

> A blank JT02 needs input before confirmation. Zero supplies no work. A negative duration could wrongly reduce the total. None of these cases needs a new migration.

<a id="supplement-5"></a>

## 05 · Build the selector from the right employee

**[portal/forms.py](../../../../portal/forms.py#L45-L54) · Lines 45–54**

```python
        # Demo choices come only from this employee's two activity feeds.
        projects = set()
        for source in (CalendarMeeting, JiraTaskActivity):
            names = source.objects.filter(employee_id=sheet.employee_id).values_list(
                "project_name", flat=True,
            )
            projects.update(name for name in names if name.strip())
        self.fields["project_name"].choices = [("", "Choose a project")] + [
            (name, name) for name in sorted(projects)
        ]
```

| Lines | How to read the code |
| --- | --- |
| 45–46 | Start with an empty set. A set stores a repeated name only once. |
| 47 | Loop over the CalendarMeeting and JiraTaskActivity classes. |
| 48–50 | Each model’s objects manager builds a query. Filter on the parent employee key. flat=True returns plain strings instead of one-item tuples. |
| 51 | A generator expression keeps names containing visible text. update adds them to the set. |
| 52–54 | Assign a blank prompt and sorted pairs. The first value in each pair is submitted. The second is the visible label. |

Ravi can choose Internal and Portal. Maya sees Mobile. The form rebuilds its choices during POST validation too. An employee with no project-bearing source has no available choice.

> Removing the employee filter could expose another team’s project names. The selector is a demo based on existing sources. A real assignment register would require a separate decision.

<a id="supplement-6"></a>

## 06 · Detect a changed source

**[portal/entries.py](../../../../portal/entries.py#L1-L19) · Lines 1–19**

```python
"""Save an employee's decision and the matching weekly amount together."""

from decimal import Decimal

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .forms import EntryForm, ManualEntryForm
from .models import ConfirmationStatus, TimesheetStatus
from .permissions import visible_timesheets


def source_version(row):
    # A PB-02 refresh can change an untouched suggestion between display and POST.
    fields = (row.pk, row.timesheet_id, row.activity_date, row.source_type,
              row.source_reference_id, row.activity_name, row.project_name,
              row.suggested_hours, row.suggestion_label, row.warning_message)
    return signing.Signer(salt="portal.suggestion").signature(repr(fields))
```

| Lines | How to read the code |
| --- | --- |
| 1–3 | The module documents its purpose and uses exact decimal numbers. |
| 5–7 | Import signing, the two exceptions and transaction support. |
| 9–11 | Reuse the entry forms, model choices and PB-01 visibility function. |
| 14–15 | Define a version for the displayed source. An untouched suggestion can change during Load Week. |
| 16–18 | Form a tuple with the primary key, parent, identity, activity, project, hours, label and warning. |
| 19 | repr creates a repeatable string for the loaded values. Signer calculates a signature for this specific purpose. The template posts it back. |

Imagine a 3.00-hour JT01 tab. Another tab loads the week after Jira changes to 4.00. The old version no longer matches the stored suggestion. The server asks for a fresh review.

> A version detects stale information. The login, ownership, CSRF and draft checks are still needed.

<a id="supplement-7"></a>

## 07 · Find the suggestion or refuse

**[portal/entries.py](../../../../portal/entries.py#L54-L65) · Lines 54–65**

```python
def decide(sheet, row_id, data):
    row = sheet.suggestions.select_for_update().filter(pk=row_id).first()
    if row is None:
        raise PermissionDenied
    if row.confirmation_status != ConfirmationStatus.UNCONFIRMED:
        raise ValidationError("This suggestion has already been reviewed.")
    if data.get("version") != source_version(row):
        raise ValidationError("The suggestion changed. Review the updated values before saving.")
    action = data.get("action")
    if action == "reject":
        row.confirmation_status = ConfirmationStatus.REJECTED
        message = "Suggestion rejected."
```

| Lines | How to read the code |
| --- | --- |
| 54–55 | The row key must belong to this sheet’s suggestions. first returns a matching row or None. select_for_update requests a lock on databases that support it. |
| 56–57 | Refuse a private, unrelated or missing row without naming its owner. |
| 58–59 | A reviewed row is closed. A second confirmation or conflicting rejection cannot overwrite it. |
| 60–61 | Compare the posted version with the current source. Ask for review on any difference. |
| 62 | Read the clicked action. Using get avoids an exception if the key is absent. |
| 63–65 | Rejection changes only the decision. Its empty final values stay empty. Set a feedback message. |

> The row is kept because the decision has meaning. Deleting it could let the next PB-02 refresh suggest the same work again. SQLite has no row-level SELECT FOR UPDATE lock. The retry loop is covered later.

<a id="supplement-8"></a>

## 08 · Direct or edited confirmation

**[portal/entries.py](../../../../portal/entries.py#L66-L83) · Lines 66–83**

```python
    else:
        if action == "confirm":
            if row.suggested_hours is None:
                raise ValidationError("Hours required. Use Edit to enter the missing hours.")
            values = {"hours": row.suggested_hours, "project_name": row.project_name}
        elif action == "edit_confirm":
            values = data
        else:
            raise PermissionDenied
        form = EntryForm(sheet, values)
        if not form.is_valid() or not fits_week(form):
            return form
        row.final_hours = form.cleaned_data["hours"]
        row.final_project_name = form.cleaned_data["project_name"]
        row.confirmation_status = ConfirmationStatus.CONFIRMED
        message = "Suggestion confirmed."
    row.save(update_fields=["confirmation_status", "final_hours", "final_project_name"])
    return message
```

| Lines | How to read the code |
| --- | --- |
| 66–70 | For direct confirmation, require a known duration and construct values from the saved row. Ignore posted replacements. |
| 71–74 | Only edit_confirm may supply a replacement project and hours. Refuse unknown actions. |
| 75–77 | Validate fields before checking the weekly limit. Python or stops as soon as the first condition is true. Return the bound form when correction is needed. |
| 78–81 | Use the cleaned Decimal and choice. Set status to Confirmed and prepare feedback. |
| 82–83 | Save only the three decision fields. Return the message. The same save also serves rejection. |

The original reference, date, project and suggested amount remain available. The edited label on screen comes from comparing the original and final values.

> Using the suggested amount after an edit would count 3.00 instead of 2.50. A second recorded copy would risk counting both.

<a id="supplement-9"></a>

## 09 · The all-or-nothing transaction

**[portal/entries.py](../../../../portal/entries.py#L86-L107) · Lines 86–107**

```python
@transaction.atomic
def save_entry(user, reference, row_id, data):
    sheet = visible_timesheets(user).select_for_update().filter(
        timesheet_id=reference, status=TimesheetStatus.DRAFT,
    ).first()
    if sheet is None:
        raise PermissionDenied
    if recorded_hours(sheet) != sheet.total_hours:
        raise ValidationError("The stored total differs from the entries. Please ask for a review.")

    if row_id is None:
        result = add_manual(sheet, data)
    else:
        result = decide(sheet, row_id, data)
    if isinstance(result, EntryForm):
        return sheet, result

    total = recorded_hours(sheet)
    if sheet.total_hours != total:
        sheet.total_hours = total
        sheet.save(update_fields=["total_hours", "updated_at"])
    return sheet, result
```

| Lines | How to read the code |
| --- | --- |
| 86–87 | @transaction.atomic groups these queries and writes. An exception escaping the function rolls the whole group back. |
| 88–90 | Narrow the permitted sheets to one reference and Draft status. Read the current row before using it. |
| 91–92 | Stop if the sheet is missing or inaccessible. |
| 93–94 | Compare the stored amount to the current entries and opening balance. A difference may be a staff adjustment. Protect it from an accidental overwrite. |
| 96–99 | Pick the manual function when no row key is present. Otherwise process the scoped suggestion. |
| 100–101 | An invalid form carries values and errors back. This route returns before any entry write. |
| 103–107 | Recalculate from the database. If the amount changed, update the parent and timestamp. Return both the sheet and the result. |

> If the weekly save fails after a decision, atomic rolls back the decision. Test failed_parent_write_undoes_decision makes this happen deliberately.

<a id="supplement-10"></a>

## 10 · POST and temporary database locks

**[portal/views.py](../../../../portal/views.py#L209-L229) · Lines 209–229**

```python
@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_POST
def record_work(request, reference, row_id=None):
    user = request.user
    if portal_role(user) != "employee" or (row_id is not None and row_id > 2**63 - 1):
        raise PermissionDenied
    # SQLite has no row locks. Retry the entire transaction with fresh reads.
    for attempt in range(6):
        try:
            sheet, result = save_entry(user, reference, row_id, request.POST)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            if attempt == 5:
                return HttpResponse(
                    "Could not save. The database is busy. Go back and retry the same form.",
                    status=503, content_type="text/plain",
                )
            sleep(uniform(0.025, 0.075) * (attempt + 1))
            continue
```

| Lines | How to read the code |
| --- | --- |
| 209–211 | Prevent caching, require a signed-in session and accept only POST. Django’s CSRF middleware checks submitted forms. |
| 212–215 | Read the current user. Require the employee role and reject a row key beyond SQLite’s signed integer range. |
| 216–219 | Loop at most six times. Each call begins a fresh atomic transaction with the same submitted data. |
| 220–222 | Catch operational failures. Re-raise a different database problem so it cannot be mistaken for a lock. |
| 223–227 | Attempt numbers start at zero. After the last lock failure, return a plain 503 response with retry advice. |
| 228–229 | Wait a short random interval that increases with attempts. continue returns to the loop. |

> Concurrent manual tests found a real failure with one attempt. Retrying the entire operation checks ownership, the latest stored balance and the UUID again. Retrying only the last SQL statement could use an old amount.

<a id="supplement-11"></a>

## 11 · Return an error or a new week

**[portal/views.py](../../../../portal/views.py#L230-L245) · Lines 230–245**

```python
        except (ValidationError, IntegrityError) as error:
            # The transaction has rolled back. Never expose database details.
            sheet = visible_timesheets(user).filter(timesheet_id=reference).first()
            if not sheet:
                raise PermissionDenied
            message = "Could not save. Reload the week and try again."
            if isinstance(error, ValidationError):
                message = " ".join(error.messages)
            messages.error(request, message)
        else:
            if isinstance(result, EntryForm):
                week = WeekSelectionForm({"date": sheet.week_start})
                return week_page(request, week, entry_form=result, edit_id=row_id)
            messages.success(request, result)
        break
    return redirect(reverse("portal:my_timesheet", query={"date": sheet.week_start.isoformat()}))
```

| Lines | How to read the code |
| --- | --- |
| 230–231 | Catch validation and integrity errors outside the transaction, after rollback. |
| 232–234 | Query only visible sheets. If there is no safe target, deny access instead of disclosing its week. |
| 235–238 | Use generic feedback for database failures. For validation, join the user-facing messages. Queue the error for display. |
| 239–242 | Python’s try-else runs when the try block succeeded. On a bound invalid form, rebuild the selected week with that very form. This retains attempted values. |
| 243–244 | Queue the success message and exit the retry loop. |
| 245 | Build the Monday URL and redirect. Refreshing the resulting GET does not resubmit the POST. |

> The form error path and the redirect path have different jobs. One keeps entered values for correction. The other separates a successful save from the next page refresh.

<a id="supplement-12"></a>

## 12 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_decisions
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The first focused run passed 59 tests in 4.653 seconds. The 12 decision tests are part of the full suite.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

For a denied request, check login, the current owner, Draft status, CSRF and the selected row. A stale signature needs a fresh review.

### Stage checklist

- [x] Test confirmation, explicit edits, missing hours, rejection and stale tabs.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-13"></a>

## 13 · Viva practice · 1 to 5

**01. What starts confirmation?**

An explicit POST on an existing suggestion.

**02. Why is Edit a link?**

Opening a form should not change recorded time.

**03. When is the change saved?**

When Save and confirm submits valid values.

**04. What if hours are missing?**

Use Edit to supply a duration or reject the suggestion.

**05. What does rejection store?**

A Rejected status, original evidence and empty final values.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-14"></a>

## 14 · Viva practice · 6 to 10

**06. Can a reviewed row reopen?**

The employee interface leaves reviewed rows closed.

**07. Why a source signature?**

It detects a changed suggestion after another tab refreshed it.

**08. Does the signature prove ownership?**

No. The current user and sheet relation supply the permission check.

**09. What is CSRF protection for?**

It helps prevent another website from submitting a form using the employee’s session.

**10. Why use a transaction?**

The entry and total must succeed or fail together.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-15"></a>

## 15 · Viva practice · 11 to 15

**11. What happens when a direct confirmation sends fake hours?**

The server uses the stored source values.

**12. What is select_for_update?**

A query requesting row locks where supported. SQLite needs separate lock handling.

**13. Why reload the draft?**

Its current status may differ from the page opened earlier.

**14. Why redirect after saving?**

Refreshing the new GET avoids repeating the completed POST.

**15. What is a bound form?**

A form holding submitted data and any validation errors.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
