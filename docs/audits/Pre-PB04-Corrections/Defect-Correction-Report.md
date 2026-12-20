# Pre-PB04 defect correction report

**Smart Time and Leave Assistance** · Pre-PB04 corrections · 17 December 2026 · `main` at `1fe2e22` with uncommitted corrections

[Regression tests](Regression-Test-Report.md) · [Defect register](Updated-Defect-Register.xlsx) · [Manual retest](Manual-Retest-Checklist.xlsx) · [Documentation gaps](Documentation-Gap-Report.md) · [PB04 readiness](PB04-Readiness-Reassessment.md) · [Study guide](Correction-Study-Guide.md) · [Original audit](../Pre-PB04-Audit/Master-Audit-Report.md)

> **Result: all five audited defects are corrected in the working tree.** Each correction was checked by new automated tests, by an independent re-run of the audit scenarios on a fresh database, and in Google Chrome. This is developer verification. It is **not** independent QA approval, and the changes are **not committed**.

## 1. Summary

| ID | Severity | Problem found by the audit | Status | Main files | New tests |
| --- | --- | --- | --- | --- | --- |
| D01 | HIGH | Django admin could change a calculated weekly total, the owner, the week and the status | Corrected | `portal/admin.py`, `portal/entries.py`, new `check_records` command | 10 |
| D02 | MEDIUM | A reused generated reference stopped Load Week with HTTP 500 | Corrected | `portal/views.py` | 6 |
| D03 | MEDIUM | `Café` and `CAFÉ` could both be saved; Jira matching was ASCII-only | Corrected in the application | `portal/models.py`, `portal/forms.py`, `portal/projects.py` | 8 |
| D04 | LOW | A completed project invited the manager to add tasks | Corrected | `project_detail.html` | 3 |
| D05 | LOW | The capacity warning appeared above the visible screen after saving | Corrected | `views.py`, `messages.html`, `project_detail.html`, `portal.css`, `projects.py` | 5 |

One further test runs the complete E01 worked example (4.25 hours) from start to finish. In total, **33 new tests** were added. The **229 existing tests were not changed** and still pass. The full suite has 262 tests and all pass.

What was **not** done, as instructed:

- No database migration. No existing record was changed, merged, renamed or deleted. The SHA-256 of `db.sqlite3` was `108ef284…f7781446` before and after every step.
- No existing test was edited, deleted or weakened.
- No PB04, PB05 or PB12 work and no leave features.
- No commit, push, merge or branch change.

## 2. D01 · Calculated totals could be edited in Django admin (HIGH)

**Original issue.** The audit showed that the admin edit form accepted a new `total_hours` value even though no work entry supported it.

- **I48:** a draft supported by 4.50 h was saved as 5.00 h, and the employee's next save then stopped with a mismatch error.
- **I49:** a staff user with only the `change_timesheet` permission changed the pending sheet TS01 from 6.00 h to 7.00 h, and the manager saw 7.00 h.

**Root cause.**
- `TimesheetAdmin` used Django's default edit form, which locked only `timesheet_id`, `created_at` and `updated_at`.
- The weekly total is a *derived* value: opening hours + confirmed suggestion hours + manual entry hours. The admin treated it as an ordinary field.
- The same form could also change the owner, the week and the status. Those belong to the employee workflow and the future submit and review stories.

**Reproduced before the fix** (isolated database):

| Check | Before |
| --- | --- |
| I48 | POST returned 302 and saved 5.00. The next employee save was blocked. |
| I49 | Limited staff POST with a valid CSRF token returned 302 and saved 7.00. The manager detail page showed 7.00. |
| Extra (found while testing) | Changing the owner or week of a draft with manual work raised `IntegrityError: Cannot change the owner or week of a sheet with manual work`, which was an unhandled HTTP 500. The admin also accepted status changes, for example pending TS01 to approved. |

**Previous implementation.**

```python
readonly_fields = ("timesheet_id", "created_at", "updated_at")

def has_add_permission(self, request):
    return False
```

**Corrected implementation.**

- **Admin is view-only for timesheets.** It can no longer add, change or delete a timesheet, and the bulk delete action is gone. Searching, filtering and opening a record still work.
- **The view page shows how the total is made up:** opening hours, confirmed suggestion hours, manual entry hours, calculated total, and a yes/no icon "Total matches entries". The list adds "Calculated total" and the match icon to each row.
- **One shared calculation.** `hours_breakdown(sheet)` in `portal/entries.py` is a read-only function. `recorded_hours(sheet)`, which the employee save path already used, now returns its `calculated` value. Admin and employee pages therefore use the same arithmetic.
- **A read-only check command:** `python manage.py check_records`.
  - It lists every timesheet whose stored total differs from its entries.
  - It lists every group of projects whose names match ignoring case (see D03).
  - If something needs review, it exits with an error, so scripts can detect it.
  - It never changes data: every message ends with "No records were changed."

```python
class TimesheetAdmin(admin.ModelAdmin):
    fields = ("timesheet_id", "employee", "week_start", "status", "total_hours", "opening_hours",
              "confirmed_hours", "manual_hours", "calculated_total", "total_matches",
              "created_at", "updated_at")
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
```

```python
def hours_breakdown(sheet):
    """Compare the stored weekly total with the records that support it. Read-only."""
    confirmed = sheet.suggestions.filter(confirmation_status=ConfirmationStatus.CONFIRMED)
    confirmed_hours = sum(confirmed.values_list("final_hours", flat=True), Decimal("0.00"))
    manual_hours = sum(sheet.manual_entries.values_list("hours", flat=True), Decimal("0.00"))
    calculated = sheet.opening_hours + confirmed_hours + manual_hours
    return {"opening": sheet.opening_hours, "confirmed": confirmed_hours, "manual": manual_hours,
            "calculated": calculated, "stored": sheet.total_hours,
            "difference": sheet.total_hours - calculated, "matches": sheet.total_hours == calculated}
```

**Why this design.**

- **Only workflow screens change these fields.** The total must only change through the employee's entries, and the status only through the submit and review workflow (PB04 and PB05). Admin is kept for finding and inspecting records, not as a second, unchecked way to change them.
- **No silent fixes.** A mismatch is shown and reported. It is never overwritten automatically.
- **Unchanged areas.** Legacy opening hours are untouched. Admin for employees, managers, projects, assignments, tasks and environments is unchanged.

**Tests added** (`portal/test_pre_pb04_admin.py`, 10):

| Test | What it proves |
| --- | --- |
| `test_i48_draft_supported_by_450_cannot_become_500` | 403, the total stays 4.50, and the next employee save works (4.50 → 5.50) |
| `test_i49_pending_sheet_supported_by_600_cannot_become_700` | Limited staff with CSRF gets 403. TS01 stays 6.00 and the manager still sees 6.00. |
| `test_owner_week_and_status_cannot_be_changed` | Owner, week and every status value are refused on a draft and on a pending sheet |
| `test_staff_without_timesheet_permission_is_denied` | Staff without the permission cannot open the page |
| `test_no_add_delete_or_bulk_delete` | Add and delete pages return 403. No bulk delete action. |
| `test_view_page_shows_read_only_breakdown` | No Save button. The breakdown is shown. |
| `test_legacy_opening_hours_stay_intact` | Opening hours on legacy sheets are unchanged |
| `test_portal_users_cannot_change_pending_sheet` | Employee POSTs to a pending sheet are still refused |
| `test_every_total_matches_its_components` | Every sample sheet reconciles |
| `test_older_difference_is_reported_but_never_overwritten` | `check_records` reports an existing difference and leaves it untouched |

**Actual results after the fix.**

| Check | Before | After |
| --- | --- | --- |
| I48 | 302, saved 5.00, next save blocked | **403**, stays 4.50, next employee save 302 and 5.50, total matches entries |
| I49 | 302, saved 7.00, manager saw 7.00 | Page 200 (view only), POST **403**, stays 6.00, manager sees 6.00 |
| I27–I29 admin POST on pending, approved and rejected sheets | Accepted | **403** in all three states, total unchanged |
| Owner or week change on a draft with manual work | HTTP 500 | **403** |
| Chrome: admin view page | Edit form | "View timesheet", Close button only, breakdown 0.00 + 3.00 + 1.25 = 4.25 ✓, add page 403, forced POST 403 |
| `check_records` on the project database | Not available | "Checked 11 timesheets and 4 projects. No differences found. No records were changed." |

**Remaining limitations.**

- **Admin layer only.** The protection covers the admin site. A direct database write (Django shell, SQL, a data migration) can still create a mismatch. `check_records` finds it, and the employee page already shows "The stored total differs from the entries".
- **No correction route.** There is no approved way to correct a mismatched total. Who may correct it, and how the correction is recorded, is a business decision (see the [gap report](Documentation-Gap-Report.md)).
- **Admin list cost.** The list runs two small queries per row to build the breakdown. That is fine at MVP size (11 sheets). Use a database annotation if volumes grow.
- **Manager changes still move pending sheets.** Changing an employee's manager in the employee admin moves their pending sheets to the new manager's queue. This is unchanged and is a PB05 business decision.

## 3. D02 · Reference collision caused HTTP 500 (MEDIUM)

**Original issue.**
- Load Week creates a draft with a random reference `"TS" + 16 hex characters`.
- In I30 the audit forced the same reference for two different weeks (4 and 11 January 2027).
- The second request returned **HTTP 500**. Only one sheet existed. A normal retry then worked.

**Root cause.**
- Any error raised while creating the sheet was treated as "another request created this week first". If the week still did not exist, the error was raised again.
- A reference already owned by *another* week is a different problem, and the cure is simply a new reference.
- `get_or_create` only catches `IntegrityError`, but the model's validation raises `ValidationError`, so the collision escaped as an unhandled error.

**Previous implementation.**

```python
max_attempts = 6
for attempt in range(max_attempts):
    try:
        try:
            sheet, created = sheets.get_or_create(..., defaults={
                "timesheet_id": "TS" + uuid4().hex[:16].upper(), ...})
        except ValidationError:
            sheet = sheets.filter(week_start=monday).first()
            if sheet is None:
                raise
        ...
    except OperationalError as error:
        ...
        if attempt == max_attempts - 1:
            return None
```

**Corrected implementation.** Each attempt makes a fresh reference. After a failed insert, the code takes one of three paths:

1. **The week now exists:** another request created it at the same moment, so use that sheet (the T226 behaviour is unchanged).
2. **The reference already belongs to another sheet:** it is a collision, so try again with a new reference.
3. **Anything else:** raise the error again. Real validation problems are never hidden.

The retries are limited to `LOAD_ATTEMPTS = 6`, the same limit the existing "database busy" retry used.

- **When the retries run out,** the view raises `WeekNotLoaded`. The page shows a clear message with status 200 and nothing is saved: "A new timesheet reference could not be created. Nothing was saved. Please try Load Week again."
- **Database busy** now uses the same mechanism with its existing message.
- **Atomic attempts.** `get_or_create` runs each insert in its own transaction, so a failed attempt leaves no partial data. The one-sheet-per-employee-per-week constraint is unchanged.

```python
for attempt in range(LOAD_ATTEMPTS):
    reference = new_timesheet_reference()
    try:
        try:
            sheet, created = sheets.get_or_create(employee=..., week_start=monday,
                                                  defaults={"timesheet_id": reference, ...})
        except (ValidationError, IntegrityError):
            sheet = sheets.filter(week_start=monday).first()
            if sheet is None:
                if not Timesheet.objects.filter(timesheet_id=reference).exists():
                    raise
                continue  # Another week owns this reference. Nothing was saved.
        ...
raise WeekNotLoaded(WEEK_REFERENCE_FAILED)
```

**Tests added** (`portal/test_pre_pb04_week.py`, 6):

| Test | What it proves |
| --- | --- |
| `test_i30_second_week_gets_a_fresh_reference` | The second week is created with a new reference, and the first week is unchanged |
| `test_reference_used_by_another_employee` | A reference owned by another employee's sheet is also handled |
| `test_reopening_the_same_week_reuses_the_sheet` | Load Week on an existing week returns the same sheet |
| `test_retry_exhaustion_shows_feedback_and_saves_nothing` | Six collisions: status 200 with the message, nothing saved, then an ordinary retry works (I31) |
| `test_other_validation_errors_are_not_hidden` | A real validation error is still raised |
| `test_two_requests_for_one_week_after_a_reference_collision` | Two concurrent requests after a collision create exactly one sheet for the week |

**Actual results.** I30 is now `[302, 302]` with two sheets and the first week unchanged (before: `[302, 500]`, one sheet). I31 returns 200 with the message and saves nothing, and a retry gives 302 with one sheet. T226 (`test_two_connections_load_one_draft`) still passes.

**Remaining limitations.**
- A real collision is extremely unlikely, because 16 hex characters give 64 random bits.
- The six attempts are shared between "database busy" and collisions. If the database stays locked, the employee sees the busy message and tries again.
- The reference format is unchanged.

## 4. D03 · Accented case variants of project names (MEDIUM)

**Original issue.**
- PB11 AC1 says project names are unique ignoring case. The audit nevertheless saved `Café` and `CAFÉ` as two projects (B10).
- AC10 matches Jira rows by project name ignoring case, but `project_name__iexact` did not match accented capitals either.

**Root cause.** SQLite's `lower()`, `LIKE` and `iexact` change only ASCII letters. `É` stays `É`, so the database rule, the form check and the Jira import all treated `Café` and `CAFÉ` as different names.

**Previous implementation.** The form used a database comparison:

```python
others = Project.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
if others.exists():
    raise forms.ValidationError("A project with this name already exists.")
```

The model kept only the ASCII-only constraint `UniqueConstraint(Lower("name"))`, and the import used `JiraTaskActivity.objects.filter(project_name__iexact=project.name)`.

**Corrected implementation.**
- **One Python comparison key**, used by the form, the model and the Jira import:
  - `project_name_key(name)` trims the name, normalises it (NFD), applies `casefold()` and normalises again (NFC).
  - `project_name_taken(name, exclude_pk)` compares that key against every other project.
- **Model and admin paths.** `Project.clean()` uses the rule, so the admin and any `full_clean()` path are covered as well as the form.
- **Existing records are protected.** The rule checks only new projects and projects whose name key changes. An older matching pair, if one existed, stays editable and is reported by `check_records`. Nothing is merged, renamed or deleted.
- **Accents still count.** `Cafe` and `Café` remain different names. Treating them as equal would be a new business rule.

```python
def project_name_key(name):
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", name.strip()).casefold())
```

**Existing records.** `check_records` on the project database found no matching names among the 4 projects. No migration was needed, and the database constraint is unchanged.

**Tests added** (`ProjectNameTests` in `portal/test_pre_pb04_projects.py`, 8): accented case variants refused through the form (B10); `Cafe` versus `Café` allowed; model, admin and import paths using the same rule; rename rules (a case-only rename of the same project is allowed, a rename onto another project's name is refused); an older matching pair kept editable and reported; Jira import matching accented case variants only; and the sample Portal import unchanged.

**Actual results.**
- **Independent re-check B10:** create `Café`, `CAFÉ`, `café` → `[302, 200, 200]`, one project (before: two projects).
- **Chrome:** `Café` is created. `CAFÉ`, `  café  ` and `PORTAL` are each refused with "A project with this name already exists." The list shows one `Café`.

**Remaining limitations.**
- **ASCII-only database constraint.** The database constraint still folds only ASCII. Bulk writes that skip validation (`bulk_create`, `update()`) are not checked by the new rule.
- **Simultaneous creations.** Two managers creating variant names at the same instant could both pass the application check. That is very unlikely in this MVP. A production database with a Unicode collation could enforce the rule itself (see the gap report).
- **Python-side comparison.** The comparison loads all project names, which is fine at MVP size.
- **Jira matching now ignores surrounding spaces.** A Jira row whose project name is `"Portal "` now matches `Portal`. Before, it did not.

## 5. D04 · Completed project suggested unavailable actions (LOW)

**Original issue.** On a completed project with no tasks, the page said "No tasks yet. Add one or load tasks from Jira." The buttons were hidden and the server refused writes, so the text was misleading (B09).

**Root cause.** The empty-state text in `project_detail.html` did not check whether the project was read-only.

**Corrected implementation.** Completed projects now show neutral past-tense text in each empty section:

- "No work environments were added to this project."
- "No team members were assigned to this project."
- "No tasks were recorded for this project."

Open projects keep their existing guidance. The server-side protection is unchanged: `project_add` and `project_load_jira` still refuse with "Completed projects are read-only."

```django
{% elif project.is_read_only %}
    {# D04: a completed project has no task controls, so do not suggest adding any. #}
    <p class="section-empty">No tasks were recorded for this project.</p>
{% else %}
    <p class="section-empty">No tasks yet. Add one or load tasks from Jira.</p>
{% endif %}
```

**Tests added** (`CompletedProjectWordingTests`, 3): `test_b09_completed_empty_task_list`, `test_completed_project_with_no_items`, `test_open_project_keeps_task_instructions`.

**Actual results.**
- **Independent re-check B09:** neutral text shown, no invitation, no Load Jira button, the forced write is refused, and the task count stays 0.
- **Chrome:** the same on a project completed through the Edit page. There are no add forms and no Edit link, and a forced POST shows "Completed projects are read-only."

**Remaining limitations.** Wording only. No behaviour changed.

## 6. D05 · Capacity warning out of view after saving (LOW)

**Original issue.**
- After a team member was saved, the page jumped to `#team`, but every message was printed at the top of the page.
- In Chrome the warning started **384.8 px above** the visible area at 1366 × 850, and **426.5 px above** at 375 × 812.
- The manager could miss the overload.

**Root cause.** One message block at the top of the page showed all messages, and the redirect anchor scrolled past it.

**Corrected implementation.**
- **Section tags.** Each section message carries a tag through `extra_tags`: `environments`, `team` or `tasks`.
- **Messages shown inside their section.** `messages.html` shows only messages whose tag matches its `section` value, and `project_detail.html` includes it inside each section.
- **Page-level messages stay at the top.** Untagged messages, such as "Completed projects are read-only.", still appear there.
- **The amount over capacity is stated.** The warning now ends with "That is 4.00 h over capacity."
- **Name and ID separated (N01).** In the browser retest the Team table showed "Maya FernandoE02", because the CSS that puts the ID on its own line only styled `td` cells. The ID now sits under the name, as on the dashboard. This is a CSS-only change.

```python
messages.warning(request, warning, extra_tags="team")
```

```django
{% if message.extra_tags|default:"" == section|default:"" %}
    <p class="feedback {{ message.level_tag }}" role="...">{{ message }}</p>
{% endif %}
```

**Tests added** (`SectionFeedbackTests`, 5):

| Test | What it proves |
| --- | --- |
| `test_b07_pr001_e02_overload_warning_is_in_the_team_section` | The exact overload warning paragraph is inside `#team` (PR001 and E02) |
| `test_missing_schedule_warning_is_in_the_team_section` | The "no working schedule" warning is inside `#team` |
| `test_environment_and_task_feedback_follow_their_sections` | Environment and task messages appear inside their own sections |
| `test_page_level_messages_stay_at_the_top` | Untagged messages still show at the top |
| `test_within_capacity_save_has_no_warning` | No warning when the employee stays within capacity |

**Actual results (Chrome 159, PR001, E02 overload).**

| Viewport | Before | After |
| --- | --- | --- |
| 1366 × 850 | Warning top at −384.8 px (hidden) | Top at 136.8 px, fully visible, inside Team, with "E02 added to the team." above it |
| 375 × 812 | Warning top at −426.5 px (hidden) | Top at 131 px, fully visible, inside Team, with "E02's assignment updated." above it |

The warnings read in full:

- **1366 px:** "E02 is now planned for 32.00 h per week across active projects, above the weekly capacity of 28.00 h. That is 4.00 h over capacity."
- **375 px:** the same sentence with 33.00 h and "5.00 h over capacity".

At both widths there is exactly one warning on the page, nothing left over at the top, and no horizontal scrolling.

**Remaining limitations.**
- **Browser coverage.** Checked in headless Chrome with emulated screen sizes only. A real phone, Firefox or Safari, and a screen reader have not been used. Warnings use `role="alert"`, but that has not been tested with assistive technology.
- **Narrow team cards (N02).** On 375 px cards, "33.00 h of 28.00 h" wraps over four short lines next to the badge. This was already the case before and was not changed.
- **Warning wording.** The sentence says "across active projects", but the calculation includes every project that is not Completed (Planned, Active and On hold), as PB11 AC8 defines. The wording is for the BA to confirm.

## 7. Other findings during the correction work

| ID | Finding | Action |
| --- | --- | --- |
| N01 | Team table showed the employee name and ID run together ("Maya FernandoE02"). This dates from PB11. | Corrected under D05 (CSS only). Checked in Chrome at 1366 px and 375 px. |
| N02 | At 375 px the "All active projects" value wraps over four lines. | Not corrected. Cosmetic. Recorded in the register. |
| N03 | Admin owner or week change on a draft with manual work raised an unhandled `IntegrityError` (HTTP 500). | Corrected by D01. The request is now refused with 403. |

## 8. Files changed

| File | Change | Defect |
| --- | --- | --- |
| `portal/admin.py` | Timesheet admin made view-only, with a read-only hours breakdown | D01 |
| `portal/entries.py` | `hours_breakdown()` added. `recorded_hours()` uses it. | D01 |
| `portal/management/commands/check_records.py` (new, 41 lines) | Read-only check for total mismatches and matching project names | D01, D03 |
| `portal/views.py` | Bounded collision retry with `WeekNotLoaded`. Section tags on project messages. | D02, D05 |
| `portal/models.py` | `project_name_key()`, `project_name_taken()`, name check in `Project.clean()` | D03 |
| `portal/forms.py` | `ProjectForm.clean_name()` uses the shared rule | D03 |
| `portal/projects.py` | Jira import uses the shared rule. The warning states the amount over capacity. | D03, D05 |
| `portal/templates/portal/project_detail.html` | Completed-project wording. Messages inside each section. | D04, D05 |
| `portal/templates/portal/messages.html` | Section filter | D05 |
| `portal/static/portal/portal.css` | Section message spacing. Employee ID under the name. | D05, N01 |
| `portal/test_pre_pb04_admin.py`, `…_week.py`, `…_projects.py`, `…_workflow.py` (new) | 33 tests | All |

Totals: 9 existing files changed (186 lines added, 43 removed) and 5 new files (41 lines of production code and 654 lines of tests). There are no migrations and no changes to existing tests.
