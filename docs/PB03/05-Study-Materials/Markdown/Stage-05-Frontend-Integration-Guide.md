# PB-03 Stage 05 · Frontend integration

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Follow a click from the weekly table to a saved decision. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-05-Frontend-Integration-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Connect the page to the backend](#supplement-1)
2. [Select an editor without saving](#supplement-2)
3. [Give the template a bound form](#supplement-3)
4. [Load or display the selected week](#supplement-4)
5. [Keep navigation and feedback clear](#supplement-5)
6. [Include the right sections](#supplement-6)
7. [The row action form](#supplement-7)
8. [One template for two forms](#supplement-8)
9. [Show errors next to the inputs](#supplement-9)
10. [Seven recorded amounts](#supplement-10)
11. [Saved decisions keep their evidence](#supplement-11)
12. [Manual lines and the optional script](#supplement-12)
13. [Fit the extra column](#supplement-13)
14. [Style the recorded panel](#supplement-14)
15. [Controls, focus and responsive layouts](#supplement-15)
16. [Adapt actions to the screen](#supplement-16)
17. [Commands, results and completion checklist](#supplement-17)
18. [Viva practice · 1 to 5](#supplement-18)
19. [Viva practice · 6 to 10](#supplement-19)
20. [Viva practice · 11 to 15](#supplement-20)

<a id="supplement-1"></a>

## 01 · Connect the page to the backend

**Objective** · Connect R01–R10 to the My Timesheet screen. Keep PB-01 navigation, PB-02 suggestions and the separate Load Week form. Make actions usable with a keyboard and when JavaScript is disabled.

### Files and responsibilities

Changed portal/views.py prepares dates, forms and row versions. Under templates/portal, workspace.html, my_timesheet.html and suggestions.html were updated. New entry_form.html and recorded_work.html provide the editor and saved work. Under static/portal, portal.css and portal.js extend the existing design. The new test_pb03_ui.py checks rendered behaviour.

```text
Sequence diagram
Employee    Browser             Django                 SQLite
   | Edit -> GET week + row ---> draft_context -------> read rows
   |       <-------------------- HTML + initial form <-----|
   | Save -> POST + token -----> record_work
   |                             save_entry ----------> row + total
   |       <-------------------- redirect on success <----|
   |         GET week ---------> week_summary --------> read days
   |       <-------------------- HTML with saved decision
```

A sheet owns both reviewed suggestions and manual rows. The view groups them by date. Opening hours remain separate because they have no stored activity dates.

> Follow a real example. Edit JT01, leave hours empty, read the error, then enter 2.50 and explicitly confirm. The browser never computes or decides the saved total.

<a id="supplement-2"></a>

## 02 · Select an editor without saving

**[portal/views.py](../../../../portal/views.py#L150-L163) · Lines 150–163**

```python
@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_http_methods(["GET", "POST"])
def my_timesheet(request):
    user = request.user
    if portal_role(user) != "employee":
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    today = timezone.localdate(timezone=ZoneInfo("Asia/Colombo"))
    data = request.POST if request.method == "POST" else request.GET
    if request.method == "GET" and "date" not in data:
        data = {"date": today.isoformat()}
    form = WeekSelectionForm(data)
    return week_page(request, form, load=request.method == "POST")
```

| Lines | How to read the code |
| --- | --- |
| 150–153 | The existing view stays private, requires login and permits only GET and POST. |
| 154–156 | An employee role is required even for viewing this page. Other roles receive 403. |
| 158–161 | Use the Colombo date only if no date was supplied on a GET. A missing POST date remains an error. |
| 162–163 | Validate through WeekSelectionForm and call the shared rendering helper. Only a picker POST sets load to True. |

> Clicking Edit or Add work sends a GET. If every page view ran generation, refreshing an error could change the source while the employee is correcting it.

<a id="supplement-3"></a>

## 03 · Give the template a bound form

**[portal/views.py](../../../../portal/views.py#L166-L180) · Lines 166–180**

```python
def draft_context(sheet, query, entry_form, edit_id):
    context = week_summary(sheet)
    selected_row = str(edit_id or query.get("edit", ""))
    if isinstance(entry_form, ManualEntryForm) or (entry_form is None and "add" in query):
        context["entry_form"] = entry_form or ManualEntryForm(sheet)
        selected_row = ""
    for day in context["days"]:
        for row in day["rows"]:
            row.version = source_version(row)
            if str(row.pk) == selected_row:
                context["editing"] = row
                context["entry_form"] = entry_form or EntryForm(sheet, initial={
                    "hours": row.suggested_hours, "project_name": row.project_name,
                })
    return context
```

| Lines | How to read the code |
| --- | --- |
| 166–168 | Start with the day summary. An invalid POST supplies edit_id. Otherwise look for the edit query parameter. |
| 169–171 | A failed manual form or the add link selects a manual editor. Reuse the invalid form when present. Clear the edit target. |
| 172–174 | Loop over remaining suggestions and attach their source versions for the hidden fields. |
| 175–176 | Match the requested key against only the visible, untouched rows. Make that one suggestion available as editing. |
| 177–179 | Display either the attempted data or a fresh form with suggested hours and project as initial values. |
| 180 | Return the completed context dictionary. |

> Initial values are defaults for an unbound form. Replacing a bound form after an error would erase the attempted duration, project and error messages.

<a id="supplement-4"></a>

## 04 · Load or display the selected week

**[portal/views.py](../../../../portal/views.py#L183-L206) · Lines 183–206**

```python
def week_page(request, form, *, load=False, entry_form=None, edit_id=None):
    user = request.user
    context = {**workspace_identity(user), "form": form}
    if form.is_valid():
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
        if load:
            if load_employee_week(user, monday) is not None:
                return redirect(reverse("portal:my_timesheet", query={"date": monday.isoformat()}))
            form.add_error(None, "The database is busy. Please try Load Week again.")
        else:
            context["sheet"] = visible_timesheets(user).filter(week_start=monday).first()
            if context["sheet"] and context["sheet"].status == TimesheetStatus.DRAFT:
                context.update(draft_context(context["sheet"], request.GET, entry_form, edit_id))
                if entry_form is not None:
                    context["week_path"] = reverse("portal:my_timesheet")

        context.update(week_start=monday, week_end=sunday)
        if (monday - date.min).days >= 7:
            context["previous_week"] = monday - timedelta(days=7)
        if (date.max - sunday).days >= 7:
            context["next_week"] = monday + timedelta(days=7)
    return render(request, "portal/my_timesheet.html", context)
```

| Lines | How to read the code |
| --- | --- |
| 183–186 | Named options after the star make calls easier to read. Combine the identity dictionary with the picker form. Only proceed for a valid date. |
| 187–189 | Subtract the weekday index to find Monday and add six days to find Sunday. |
| 190–193 | On Load Week, reuse the PB-02 loader. Redirect after success or attach the busy message to the picker. |
| 194–197 | For a read, find the current viewer’s sheet. Only a draft receives the grouped data and editor. |
| 198–199 | An invalid POST lives at a different address. Supply the normal week URL so the navigation links still target the right page. |
| 201–205 | Store week bounds and previous or next Mondays only when Python can represent them. |
| 206 | Render the existing template with the context. |

> Without the Draft condition a locked week could show controls that cannot work. The write view still checks status again.

<a id="supplement-5"></a>

## 05 · Keep navigation and feedback clear

**[portal/templates/portal/workspace.html](../../../../portal/templates/portal/workspace.html#L13-L13) · Lines 13–13**

```html
                <a href="{% url 'portal:my_timesheet' %}" {% if request.resolver_match.url_name == "my_timesheet" or entry_form %}aria-current="page"{% endif %}>
```

| Lines | How to read the code |
| --- | --- |
| 13 | aria-current marks My Timesheet as the current page even when a failed entry POST is displaying a form. |

**[portal/templates/portal/my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html#L18-L20) · Lines 18–20**

```html
            {% if previous_week %}<a href="{{ week_path }}?date={{ previous_week.isoformat }}"><span aria-hidden="true">&larr;</span> Previous Week</a>{% endif %}
            <strong>{{ week_start|date:"j M Y" }} &ndash; {{ week_end|date:"j M Y" }}</strong>
            {% if next_week %}<a href="{{ week_path }}?date={{ next_week.isoformat }}">Next Week <span aria-hidden="true">&rarr;</span></a>{% endif %}
```

**[portal/templates/portal/my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html#L35-L38) · Lines 35–38**

```html
{% for message in messages %}
    <p class="feedback {{ message.tags }}" role="{% if message.tags == 'error' %}alert{% else %}status{% endif %}">{{ message }}</p>
{% endfor %}
{% if sheet.status == "draft" %}
```

| Lines | How to read the code |
| --- | --- |
| 18–20 | Build the earlier and later week links with week_path when supplied. Keep the selected range readable. |
| 35–37 | Loop over Django messages. Use an alert for errors and a status for routine feedback. The CSS class uses the message tag. |
| 38 | Only draft sheets enter the editing branch. |

> A screen reader can announce feedback using its role. A visible message also helps a sighted user distinguish a failed write from an unchanged total.

<a id="supplement-6"></a>

## 06 · Include the right sections

**[portal/templates/portal/my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html#L39-L49) · Lines 39–49**

```html
    <dl class="metrics employee week-metrics" aria-label="Weekly timesheet summary">
        {% include "portal/metric.html" with label="Unconfirmed suggestions" value=unconfirmed_count icon="file" %}
        {% include "portal/metric.html" with label="Suggested hours" value=suggested_total|floatformat:2 icon="clock" %}
        {% include "portal/metric.html" with label="Hours required" value=required_count unit=required_count|pluralize:"entry,entries" icon="warning" %}
        {% include "portal/metric.html" with label="Recorded hours" value=sheet.total_hours|floatformat:2 unit="hours" icon="recorded" %}
    </dl>
    {% url 'portal:my_timesheet' as week_url %}
    {% include "portal/recorded_work.html" %}
    {% if entry_form %}{% include "portal/entry_form.html" %}{% endif %}
    {% if unconfirmed_count %}
        {% include "portal/suggestions.html" %}
```

**[portal/templates/portal/my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html#L55-L55) · Lines 55–55**

```html
                <p>{% if has_entries %}No suggestions left to review.{% else %}No suggestions for this week.{% endif %}{% if not sheet.total_hours %} This draft has no recorded time.{% endif %}</p>
```

| Lines | How to read the code |
| --- | --- |
| 39–44 | The four existing metric fragments show pending count, known suggestions, missing durations and saved weekly time. floatformat:2 is for display. |
| 45 | Build the normal week URL once for the child templates. |
| 46 | Include the seven daily totals and any saved decisions. This works even without suggestions. |
| 47 | Include the editor only if the view supplied a form. |
| 48–49 | Show the original source table when any unconfirmed rows remain. |
| 55 | Distinguish no rows from no rows left to review. Say when the recorded amount is zero. |

> Hiding the manual form inside the suggestions loop would make it impossible to record work on an empty week.

<a id="supplement-7"></a>

## 07 · The row action form

**[portal/templates/portal/suggestions.html](../../../../portal/templates/portal/suggestions.html#L20-L20) · Lines 20–20**

```html
        <p>Use Edit to fill missing hours. Confirm and Reject are final.</p>
```

**[portal/templates/portal/suggestions.html](../../../../portal/templates/portal/suggestions.html#L31-L32) · Lines 31–32**

```html
                <th scope="col" class="confirmation">Status</th>
                <th scope="col">Actions</th>
```

**[portal/templates/portal/suggestions.html](../../../../portal/templates/portal/suggestions.html#L39-L39) · Lines 39–39**

```html
                        <th scope="rowgroup" colspan="8">
```

**[portal/templates/portal/suggestions.html](../../../../portal/templates/portal/suggestions.html#L72-L83) · Lines 72–83**

```html
                            <td class="actions">
                                <form class="work-save" method="post" action="{% url 'portal:decision' sheet.timesheet_id row.pk %}"
                                      aria-label="{{ row.activity_name }} on {{ row.activity_date|date:'j M' }}">
                                    {% csrf_token %}
                                    <input type="hidden" name="version" value="{{ row.version }}">
                                    {% if row.suggested_hours != None %}
                                        <button type="submit" name="action" value="confirm">Confirm</button>
                                    {% endif %}
                                    <a href="{{ week_url }}?date={{ week_start.isoformat }}&amp;edit={{ row.pk }}#entry-editor">Edit</a>
                                    <button type="submit" name="action" value="reject">Reject</button>
                                </form>
                            </td>
```

| Lines | How to read the code |
| --- | --- |
| 20 | Explain the effect of a final decision before offering the actions. |
| 31–32 | Keep the status heading and add an Actions column. |
| 39 | The date heading now spans all eight table columns. |
| 72–74 | Open one form for this suggestion with a URL made from the sheet reference and row key. An accessible name includes the day and activity. |
| 75–76 | Add the CSRF token and the displayed source version. These serve different checks. |
| 77–79 | Only offer direct confirmation when hours are known. The clicked button submits the action name. |
| 80 | Use a GET link to open the editor, retaining the selected week. The fragment points to its heading area. |
| 81–83 | Reject remains available even for unknown hours. Close this form before starting another row. |

> Controls hidden by a template are a convenience. Direct requests still need server-side checks.

<a id="supplement-8"></a>

## 08 · One template for two forms

**[portal/templates/portal/entry_form.html](../../../../portal/templates/portal/entry_form.html#L1-L19) · Lines 1–19**

```html
<section id="entry-editor" class="panel entry-editor" tabindex="-1" aria-labelledby="editor-title">
    {% if editing %}
        {% url 'portal:decision' sheet.timesheet_id editing.pk as save_url %}
        <h2 id="editor-title">Edit suggestion</h2>
        <p>{{ editing.activity_name }} &middot; {{ editing.get_source_type_display }} / {{ editing.source_reference_id }} &middot; {{ editing.activity_date|date:"D j M" }}</p>
        <p>Original &middot; {{ editing.project_name }} &middot; {% if editing.suggested_hours == None %}Hours required{% else %}{{ editing.suggested_hours|floatformat:2 }} h{% endif %}</p>
    {% else %}
        {% url 'portal:manual_entry' sheet.timesheet_id as save_url %}
        <h2 id="editor-title">Add manual entry</h2>
        <p>Enter work missing from this week. Each save adds a separate entry.</p>
    {% endif %}
    <form method="post" class="work-save" action="{{ save_url }}#entry-editor" novalidate>
        {% csrf_token %}
        {% if editing %}
            <input type="hidden" name="version" value="{{ editing.version }}">
            <input type="hidden" name="action" value="edit_confirm">
        {% else %}
            {{ entry_form.save_id }}
        {% endif %}
```

| Lines | How to read the code |
| --- | --- |
| 1 | The section has an ID for the link target and uses its heading as an accessible name. Negative tabindex allows focus without adding another tab stop. |
| 2–6 | When editing, build a decision URL and show the original activity, source ID, date, project and hours. Unknown durations are labelled. |
| 7–11 | For manual work use the manual URL and explain the effect of a separate save. |
| 12–13 | Post to the selected URL. novalidate lets Django show consistent errors. CSRF middleware still checks the token. |
| 14–16 | An edit sends the current version and the explicit edit_confirm intent. |
| 17–19 | Manual work sends the rendered UUID field. Its value persists across validation failures. |

> If the UUID were generated again after every error, a retry might look like a different submission.

<a id="supplement-9"></a>

## 09 · Show errors next to the inputs

**[portal/templates/portal/entry_form.html](../../../../portal/templates/portal/entry_form.html#L20-L36) · Lines 20–36**

```html
        {% if entry_form.errors %}
            <div class="error" role="alert">
                {% if entry_form.save_id.errors %}Invalid submission. Open Add work again.{% else %}Check this entry before saving.{% endif %}
                {{ entry_form.non_field_errors }}
            </div>
        {% endif %}
        <div class="entry-fields">
            {% for field in entry_form.visible_fields %}
                <div>{{ field.label_tag }}{{ field }}{{ field.errors }}</div>
            {% endfor %}
        </div>
        <div class="entry-buttons">
            <button type="submit" class="back">{% if editing %}Save and confirm{% else %}Save entry{% endif %}</button>
            <a href="{{ week_url }}?date={{ week_start.isoformat }}#recorded">Cancel</a>
        </div>
    </form>
</section>
```

| Lines | How to read the code |
| --- | --- |
| 20–25 | Show one form-level alert. A damaged hidden key needs a fresh form. Render any whole-form conflicts such as a changed retry. |
| 26–30 | Iterate over visible fields. label_tag uses the matching input ID. Place the control and field errors next to that label. |
| 31–32 | Use an actual submit button. Its words explain whether the action confirms a suggestion or creates a manual row. |
| 33–36 | Cancel goes to a read of the same Monday. It posts nothing. Close the action area, form and section. |

> On a phone, Tab from Hours reaches the save button, then Cancel. In the browser check, Enter on Cancel left the recorded value at zero.

<a id="supplement-10"></a>

## 10 · Seven recorded amounts

**[portal/templates/portal/recorded_work.html](../../../../portal/templates/portal/recorded_work.html#L1-L19) · Lines 1–19**

```html
<section class="panel recorded-work" id="recorded" aria-labelledby="work-title">
    <div class="work-header">
        <h2 id="work-title">Recorded by day</h2>
        <a class="back" href="{{ week_url }}?date={{ week_start.isoformat }}&amp;add=1#entry-editor">+ Add work</a>
    </div>
    <dl class="day-totals">
        {% for day in days %}
            <div>
                <dt>{{ day.date|date:"D j" }}</dt>
                <dd>{{ day.recorded|floatformat:2 }} h</dd>
            </div>
        {% endfor %}
    </dl>
    {% if sheet.opening_hours %}
        <p>The weekly total also includes {{ sheet.opening_hours|floatformat:2 }} h of earlier work without daily dates.</p>
    {% endif %}
    {% if calculated_total != sheet.total_hours %}
        <p class="feedback error" role="alert">The stored total differs from the entries. Please ask for a review before saving.</p>
    {% endif %}
```

| Lines | How to read the code |
| --- | --- |
| 1–5 | The panel has a labelled heading. Add work selects the form with add=1 in a link that includes the Monday. |
| 6–13 | A description list pairs each date with its amount. Loop over seven day dictionaries. Use two decimal places consistently. |
| 14–16 | Explain any earlier undated amount so the weekly sum can be reconciled with daily work. |
| 17–19 | Warn when the independent day calculation differs from total_hours. The transaction also checks this mismatch. |

> An original TS04 can legitimately display zero for each dated day and a weekly 2.00. Without the explanation this would look like a calculation bug.

<a id="supplement-11"></a>

## 11 · Saved decisions keep their evidence

**[portal/templates/portal/recorded_work.html](../../../../portal/templates/portal/recorded_work.html#L20-L40) · Lines 20–40**

```html
    {% for day in days %}
        {% if day.recorded_excess %}
            <p class="capacity-warning">{{ day.date|date:"l" }} &middot; Recorded work exceeds the schedule by {{ day.recorded_excess|floatformat:2 }} h.</p>
        {% elif day.recorded and day.capacity == None and not day.rows %}
            <p class="capacity-warning">{{ day.date|date:"l" }} &middot; Schedule unavailable.</p>
        {% endif %}
        {% for row in day.reviewed %}
            <div class="saved-line">
                <span class="badge {{ row.confirmation_status }}">{{ row.get_confirmation_status_display }}</span>
                <div>
                    <strong>{{ row.activity_date|date:"D j M" }} &middot; {{ row.activity_name }}</strong>
                    <small>{{ row.get_source_type_display }} / {{ row.source_reference_id }} &middot; Original {{ row.project_name }} &middot; {% if row.suggested_hours == None %}Hours unknown{% else %}{{ row.suggested_hours|floatformat:2 }} h{% endif %}{% if row.warning_message %} &middot; {{ row.warning_message }}{% endif %}</small>
                </div>
                {% if row.confirmation_status == "confirmed" %}
                    <span>{% if row.final_hours != row.suggested_hours or row.final_project_name != row.project_name %}Edited &middot; {% endif %}{{ row.final_project_name }}</span>
                    <strong>{{ row.final_hours|floatformat:2 }} h</strong>
                {% else %}
                    <span>Excluded</span><strong>0.00 h</strong>
                {% endif %}
            </div>
        {% endfor %}
```

| Lines | How to read the code |
| --- | --- |
| 20–25 | For each day, report recorded excess or a missing schedule. The last condition avoids repeating a missing-schedule warning already shown with suggestions. |
| 26–28 | Loop through reviewed records. Display a text badge using the stored choice label. |
| 29–32 | Print the original date, title, source type, reference, project, known duration or unknown label and any source warning. |
| 33–35 | Confirmed values are shown separately. Compare both final fields against the original to decide whether to show Edited. |
| 36–40 | A rejected row is visible and excluded. Show zero for its contribution and finish this loop. |

> Edited is a comparison on a confirmed row. It is not a fourth database status. Changing only the project is enough to display the label.

<a id="supplement-12"></a>

## 12 · Manual lines and the optional script

**[portal/templates/portal/recorded_work.html](../../../../portal/templates/portal/recorded_work.html#L41-L50) · Lines 41–50**

```html
        {% for entry in day.manual %}
            <div class="saved-line">
                <span class="badge manual">Manual</span>
                <strong>{{ entry.activity_date|date:"D j M" }}</strong>
                <span>{{ entry.project_name }}</span>
                <strong>{{ entry.hours|floatformat:2 }} h</strong>
            </div>
        {% endfor %}
    {% endfor %}
</section>
```

| Lines | How to read the code |
| --- | --- |
| 41–46 | Read the day’s manual rows. Print the Manual badge, date, project and decimal amount without inventing a Calendar or Jira ID. |
| 47–50 | Close the manual entry and day loops, then close the panel. |

**[portal/static/portal/portal.js](../../../../portal/static/portal/portal.js#L45-L55) · Lines 45–55**

```javascript
// Keep the clicked button's action in the POST. Ignore a second submit.
for (const form of document.querySelectorAll(".work-save")) {
    form.addEventListener("submit", (event) => {
        if (form.hasAttribute("aria-busy")) {
            event.preventDefault();
            return;
        }
        form.setAttribute("aria-busy", "true");
        setTimeout(() => form.removeAttribute("aria-busy"), 5000);
    });
}
```

| Lines | How to read the code |
| --- | --- |
| 45–47 | Find only work forms. Register a submit listener on each. |
| 48–51 | If the form is already busy, prevent the second submission and exit the callback. |
| 52–55 | Mark it busy. Clear the attribute after five seconds in case navigation is cancelled. The clicked button stays enabled so its action is included. |

> This improves a double-click. Database uniqueness and the closed decision rule still work if the script is disabled.

<a id="supplement-13"></a>

## 13 · Fit the extra column

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L340-L346) · Lines 340–346**

```css
.suggestions thead th:first-child { border-radius: 12px 0 0; width: 15%; }
.suggestions thead th:last-child { border-radius: 0 12px 0 0; width: 13.5rem; }
.suggestions .project { width: 10%; }
.suggestions .duration { width: 4.6rem; text-align: right; font-weight: 700; }
.suggestions .label { width: 8.5rem; }
.suggestions .warning { width: 11%; }
.suggestions .confirmation { width: 9rem; }
```

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L375-L377) · Lines 375–377**

```css
    .suggestions thead th:last-child { width: 11.5rem; }
    .suggestions .label { width: 7rem; }
    .suggestions .confirmation { width: 8.5rem; }
```

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L396-L396) · Lines 396–396**

```css
        grid-template-areas: "activity hours" "source project" "label status" "warning warning" "actions actions";
```

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L435-L435) · Lines 435–435**

```css
    .suggestion { grid-template-columns: 1fr; grid-template-areas: "activity" "hours" "source" "project" "label" "warning" "status" "actions"; }
```

| Lines | How to read the code |
| --- | --- |
| 340–341 | Keep rounded header corners. Give the source and actions columns explicit room. |
| 342–346 | Reserve space for project, amount, label, warning and status. Align numbers to the right. |
| 375–377 | Reduce action and status widths at smaller desktop sizes while keeping the eight-column layout. |
| 396 | The existing phone card gains an actions row across both columns. Repeating a grid area name spans those cells. |
| 435 | At very narrow widths put every area on its own row, including actions. |

> CSS media queries choose layout using the viewport width. One HTML row serves both a table and a phone card. Duplicating the form would risk duplicate IDs and inconsistent values.

<a id="supplement-14"></a>

## 14 · Style the recorded panel

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L439-L465) · Lines 439–465**

```css
/* Owned drafts only. Keep the existing weekly cards and table. */
.recorded-work, .entry-editor { padding: 16px 20px; margin-bottom: 18px; }
.work-header, .entry-buttons, .actions form { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }
.work-header { justify-content: space-between; }
.work-header h2, .entry-editor h2 { padding: 0; font-size: 1.1rem; }
.work-header .back, .entry-buttons .back { min-height: 44px; padding: 9px 16px; font-size: .94rem; }
.day-totals { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin: 12px 0 0; }
.day-totals div { padding: 9px; border-radius: 8px; background: #f5f8fc; text-align: center; }
.day-totals dt, .saved-line small { display: block; color: var(--muted); font-size: .84rem; }
.day-totals dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
.saved-line {
    display: grid;
    grid-template-columns: 8rem 2fr 1fr 5rem;
    align-items: center;
    gap: 8px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
    font-size: .94rem;
}
.saved-line .badge { justify-self: start; }
.saved-line strong:last-child { text-align: right; }
.confirmed, .feedback.success { color: #086457; background: #def5ef; }
.manual { color: #5445bb; background: #efedff; }
.feedback { padding: 12px 16px; border-radius: 9px; }
.workspace .feedback.error, .entry-editor .errorlist { color: #922236; }
.recorded-work .capacity-warning { color: var(--amber); }
```

| Lines | How to read the code |
| --- | --- |
| 439–440 | Limit new spacing to recorded work and the editor. |
| 441–444 | Flexbox aligns headings and action groups. Allow wrapping, keep 44-pixel minimum target height and reuse the blue link style. |
| 445–448 | Seven equal grid tracks show days. Light backgrounds, muted labels and equal-width digits aid comparison. |
| 449–458 | One saved row uses four tracks for decision, source, project and amount. Gaps and a top border separate entries. |
| 459–462 | Align badges and amounts. Use green for confirmed or successful and purple for manual. Text still names each state. |
| 463–465 | Style feedback and restore readable error and warning colours inside the signed-in layout. |

> Removing scoped selectors could change unrelated dashboard or sign-in styles.

<a id="supplement-15"></a>

## 15 · Controls, focus and responsive layouts

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L466-L490) · Lines 466–490**

```css
.entry-editor { scroll-margin-top: 15px; border-color: #92bcec; }
.entry-editor form { margin-top: 16px; }
.entry-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 16px; }
.entry-fields input, .entry-fields select {
    width: 100%;
    min-width: 0;
    min-height: 46px;
    margin: 6px 0 0;
    padding: 8px 10px;
    border: 1px solid var(--line);
    border-radius: 9px;
    background: white;
    color: var(--ink);
    font: inherit;
}
.entry-editor .errorlist { padding-left: 18px; margin: 6px 0; }
.entry-buttons { margin-top: 16px; gap: 20px; }
.entry-buttons a, .actions a, .actions button {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    color: var(--action);
    font-weight: 600;
    text-decoration: none;
}
```

| Lines | How to read the code |
| --- | --- |
| 466–467 | A scroll margin leaves space above a linked editor. Add a visible boundary and form spacing. |
| 468 | Grid auto-fit puts controls side by side where possible and lets them stack when space runs out. |
| 469–473 | Let inputs and selectors fill the track and shrink on small screens. Keep a comfortable minimum height. |
| 474–480 | Use consistent padding, border, corners, colours and inherited font. Native form controls otherwise vary by browser. |
| 481–482 | Separate error lists and actions from adjacent text. |
| 483–490 | Align buttons and links, use the shared action colour and ensure a visible target height. Existing focus-visible rules provide a keyboard outline. |

> At 375 pixels a wide date control should shrink with the form. A hard minimum width on the input could push the save button off screen.

<a id="supplement-16"></a>

## 16 · Adapt actions to the screen

**[portal/static/portal/portal.css](../../../../portal/static/portal/portal.css#L491-L515) · Lines 491–515**

```css
.actions { grid-area: actions; }
.actions form { justify-content: flex-end; gap: 4px; font-size: .88rem; }
.actions a, .actions button { padding: 3px 6px; background: transparent; }
.actions button[value="confirm"] { color: #086457; }
.actions button[value="reject"] { color: #a02538; }
.entry-buttons a:hover, .actions button:hover { text-decoration: underline; }
.work-save[aria-busy="true"] { opacity: .7; cursor: progress; }
@media (min-width: 921px) {
    .suggestions .suggestion > *, .suggestions thead th { padding-inline: 8px; }
    .suggestions .suggestion > :first-child, .suggestions thead th:first-child { padding-left: 15px; }
    .suggestions .suggestion > :last-child, .suggestions thead th:last-child { padding-right: 15px; }
}
@media (max-width: 920px) {
    .actions form { justify-content: space-between; border-top: 1px solid var(--border); padding-top: 5px; }
    .actions a, .actions button { margin: 0; padding-inline: 10px; font-size: .94rem; }
    .saved-line { grid-template-columns: 1fr 1fr; }
    .saved-line div { grid-column: 1 / -1; }
    .saved-line strong:last-child { grid-area: 1 / 2; }
}
@media (max-width: 680px) {
    .day-totals { grid-template-columns: repeat(4, 1fr); }
    .day-totals div { padding: 6px 2px; font-size: .88rem; }
    .recorded-work, .entry-editor { padding: 14px; }
    .work-header h2 { font-size: 1rem; }
}
```

| Lines | How to read the code |
| --- | --- |
| 491–493 | Put actions into their named grid area. Align buttons and links as one group with small gaps. |
| 494–497 | Colour confirmation and rejection separately, underline on hover and show a progress cursor for a busy form. |
| 498–502 | Above 920 pixels, tighten horizontal padding so desktop actions still fit. |
| 503–505 | At 920 pixels and below, separate actions with a line and spread the controls across the card. |
| 506–509 | Switch saved rows to two tracks, give source details full width and place the amount in the first row. |
| 510–515 | At 680 pixels and below, wrap the seven days onto two rows. Reduce padding and the heading size. |

> Test the transitions as well as a screenshot. The developer browser run measured 375, 768, 1024, 1366 and 1440 pixels in three different states.

<a id="supplement-17"></a>

## 17 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_ui
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The integrated screen run passed 49 tests in 3.648 seconds. The eight new UI checks include accessible errors and no pending editor after review.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

If a link targets a POST URL, check week_path. For a missing button, check the selected week, duration and review state before changing CSS.

### Stage checklist

- [x] Verify keyboard Cancel, field errors and the five target widths.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-18"></a>

## 18 · Viva practice · 1 to 5

**01. What is a Django template?**

HTML with instructions for inserting data and choosing content.

**02. What does include do?**

It renders another template with the supplied context.

**03. What is a context?**

A dictionary of values made available to the template.

**04. Why use a named URL?**

Django can build the right path without repeating it in every template.

**05. Why keep two forms separate?**

Load Week and saving an entry have different effects.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-19"></a>

## 19 · Viva practice · 6 to 10

**06. How does Cancel work?**

A link reads the selected week without posting changes.

**07. What is label_tag?**

It builds a label associated with its field’s input.

**08. What is role alert for?**

It identifies feedback that should be announced promptly.

**09. Why text badges?**

Colour alone cannot reliably convey the decision.

**10. Where is the day calculated?**

The backend summary groups entries by activity date.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-20"></a>

## 20 · Viva practice · 11 to 15

**11. Why a media query?**

It adapts layout to a smaller or larger viewport.

**12. What changes below 921 pixels?**

The table becomes grouped cards with an action row.

**13. Does saving need JavaScript?**

No. Django handles ordinary HTML form posts.

**14. Why keep the clicked button enabled?**

Its action name and value must be submitted.

**15. Why keep a database duplicate check?**

Clicks can repeat after a timeout or when the script is off.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
