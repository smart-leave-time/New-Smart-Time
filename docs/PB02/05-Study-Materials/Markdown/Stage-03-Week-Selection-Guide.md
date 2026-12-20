# Week selection and automatic drafts

**Smart Time and Leave Assistance  /  PB-02 Stage 03**

Ravi clicks Load Week on Wednesday, 25 November 2026. His draft TS04 already has two hours. Maya chooses the same Wednesday and has no sheet for that week. How can the same button keep Ravi's hours and give Maya a new zero-hour draft?

The answer is a pair of values. Django looks for **the signed-in employee and the Monday of the week**. The date box supplies the day. The signed-in account supplies the employee. Follow these two values through the guide.

## How to use this book

| Start here | What you will learn |
| --- | --- |
| 01-04 | What the stage does and where the files live |
| 05-07 | How a date travels from the browser to Python |
| 08-09 | How HTML and CSS show a different page for each result |
| 10-16 | How dates, saved hours and duplicate prevention work |
| 17-22 | Who can open the page and which requests write data |
| 23-24 | All 14 new tests, their code and the actual results |
| 25-28 | Browser checks, terminal commands, troubleshooting and Git |
| 29-30 | Twenty-five viva questions and your completion checklist |

**Reading the code.** Each source heading gives the file and original lines. Numbers in the notes refer to those lines. Long lines wrap in the PDF. Use the Markdown version to copy the indentation exactly. Empty lines separate ideas. Closing brackets and end tags finish the section they started.

**First exercise.** Before reading further, guess whether using Next Week creates a row. Then check the GET branch in section 06 and test 4 in section 23.

---

## 01. What you are building

The employee can open My Timesheet, choose any day and see the matching Monday to Sunday. A missing week stays empty until the employee presses Load Week. A saved week keeps its reference, hours and status.

### 02. Business requirements

| Rule | What it means on this page |
| --- | --- |
| BR-01 / Employee access | Ravi sees his own sheets. Maya and Dev have separate records. A manager cannot open this employee page. |
| BR-02 / Local week | Start with today in Asia/Colombo. Use the Monday on or before the chosen day and the Sunday six days later. |
| BR-03 / One weekly sheet | Reopen a matching sheet. Create a draft with 0.00 hours only when missing on a valid POST. Other statuses are read-only. |
| BR-08 / Repeat visits | Keep the saved sheet when users return. This stage does not refresh suggestion rows. |
| BR-10 / Recorded hours | Loading a week never converts meetings or tasks into recorded work. |

### 03. What earlier work gives us

**PB-01** supplies login, employee and manager profiles, dashboard, status badges, detail pages and the Timesheet table. It already prevents two sheets for one employee and Monday. This stage changes the way employees find a sheet.

**PB-02 Stage 02** supplies meetings, Jira daily records, schedules, suggestions and seven SQLite triggers. A trigger is a check run automatically by SQLite. This page leaves those four tables alone. It neither changes an existing sheet's owner or week nor inserts suggestions.

**Try the three employees.** Ravi's TS01, Maya's TS02 and Dev's TS03 all start on 30 November 2026. They have 6.00, 4.00 and 7.00 hours respectively. All three are pending review. The Monday alone cannot identify the correct row.

References in this folder include [Requirements](../../01-Requirements/Requirements.md), [Business rules](../../01-Requirements/PB02-Business-Rules.pdf), [UML](../../02-Design/PB02-UML.pdf), [Wireframe](../../02-Design/PB02-UI-Wireframe.pdf) and [the Stage 02 guide](Stage-02-Database-Guide.md). The wider documents also describe later work. Here the suggestions area is a placeholder.

---

## 04. Find your way around the project

Paths below start at the folder containing manage.py. A Django app is a package of related features. The app in this project is called portal.

| Stage 03 file | Why you open it |
| --- | --- |
| portal/forms.py | Modified. Declares the date field and checks for a complete week. |
| portal/views.py | Modified. Receives the request, checks access, resolves the week and retrieves or creates a sheet. |
| portal/urls.py | Modified. Routes the employee address to the new view. |
| portal/templates/portal/workspace.html | Modified. Adds My Timesheet to the shared employee navigation and marks the active page. |
| portal/templates/portal/my_timesheet.html | New. Displays the form, dates, errors and result. |
| portal/static/portal/portal.css | Modified. Arranges the form, date range and panels on wide and narrow screens. |
| portal/test_pb02_week.py | New. Tests the entire flow and two simultaneous database connections. |

### Learn these five words first

- **Request** means a message from the browser. It contains the HTTP method, submitted data and information about the signed-in user.
- **View** means a Python function that receives a request and returns a response. In Django the HTML is usually in a separate template.
- **Form** means a Python object that checks input and turns text into useful Python values.
- **Model** means a Python description of a table. One Timesheet object represents one row.
- **Template** means HTML with Django instructions. Its context is a dictionary of values supplied by the view.

### Follow one click

Ravi clicks the link in workspace.html. The path in urls.py chooses my_timesheet in views.py. That view gives the date to WeekSelectionForm. On a valid Load Week submission the view calls load_employee_week. A successful save or lookup redirects to a GET. Django renders my_timesheet.html using the saved values.

No new model, migration, dependency or JavaScript file is required. The existing dashboard and sign-out action still use the shared header.

---

## 05. The form turns text into a date

**portal/forms.py | lines 1-4**

```python
from datetime import date, timedelta

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField
```

- 1 imports Python's calendar date and a length of time. The form uses date.max. The timedelta import here is unused. The view imports and uses its own timedelta.
- 3 brings in Django's form tools. Without it the class could not refer to forms.DateField.
- 4 belongs to the existing sign-in form. The new date form does not perform a login.

**portal/forms.py | lines 16-28**

```python
class WeekSelectionForm(forms.Form):
    date = forms.DateField(
        label="Choose a date",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    def clean_date(self):
        selected = self.cleaned_data["date"]
        # The last few days of year 9999 have no representable Sunday.
        if (date.max - selected).days < 6 - selected.weekday():
            raise forms.ValidationError("Choose a date in a complete Monday to Sunday week.")
        return selected
```

- 16. **class** defines a new kind of object. Inheriting forms.Form gives it validation and HTML rendering. It has no automatic database save.
- 17. The field name date becomes the browser input name and the key used by the view. DateField is required by default.
- 18. The label gives the person a readable instruction instead of a field name alone.
- 19. The accepted format uses a four-digit year, month and day. A browser may show a local format but sends a value such as 2026-12-10.
- 20-21. A **widget** controls the HTML input. DateInput requests a date picker. The format controls its displayed value in the generated HTML. Server validation still checks the submission.
- 23. **def** defines a method. Django calls clean_date after the built-in date check. **self** is this form instance.
- 24. cleaned_data contains a Python date. Trying to subtract dates from unvalidated text would fail.
- 25-26. The comment explains the limit. Compare days left before Python's maximum date with days needed to reach Sunday.
- 27. **raise** signals a validation problem. The form stores the message beside the date field. Without this guard a late date in year 9999 could overflow during addition.
- 28. **return** puts the checked date back into cleaned_data. Omitting it would leave the field value as None.

**Dev's example.** 29 February 2028 is valid. 29 February 2026 is rejected by DateField before clean_date runs. A blank submission is also rejected.

---

## 06. View code / imports

**portal/views.py | lines 1-20**

```python
from datetime import date, timedelta
from decimal import Decimal
from time import sleep
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import OperationalError
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import SignInForm, WeekSelectionForm, portal_role
from .models import TimesheetStatus
from .permissions import visible_timesheets
```

- 1 brings in date for the calendar limits and timedelta for adding or subtracting days.
- 2 supplies Decimal. It preserves the two-decimal representation of 0.00 hours.
- 3 imports sleep to pause briefly between attempts when SQLite is busy.
- 4 imports uuid4 to produce a random identifier. Section 14 explains the shortened reference.
- 5 supplies ZoneInfo so the view can name the Colombo timezone locally.
- 7 keeps the existing sign-in and sign-out actions. Line 8 imports the login check used on the new page.
- 9 catches errors from model validation. Line 10 catches database operation failures, including temporary locks. They need different handling.
- 11 supplies the HTTP 403 response for a signed-in person without permission.
- 12 brings in redirect to send the browser elsewhere and render to produce HTML.
- 13 turns a named route into a URL. Line 14 supplies Django's local date helper.
- 15 discourages caching private content. Line 16 lists HTTP method decorators. Only require_http_methods is applied to this new view.
- 18 imports the new form and the existing role helper. SignInForm still belongs to the login page.
- 19 supplies the existing status values. Line 20 reuses the function that limits which rows this account can see.

**Python reading tip.** The dot before forms, models or permissions means the module is in this app. An import makes a name available. It does not call the function. Without the relevant import Python cannot resolve the name when that line runs.

There are two new functions. Read my_timesheet first to understand the page. Then follow the call to load_employee_week in sections 12-16. Python stores the helper definition above the view in the actual file.

---

## 06. View code / opening the page

**portal/views.py | lines 132-150**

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
    context = {
        "role": "employee",
        "code": user.employeeprofile.employee_id,
        "name": user.get_full_name() or user.get_username(),
        "form": form,
    }
```

- 132. A line starting with @ here is a **decorator**. It wraps the function. never_cache adds headers to discourage reuse of a private response.
- 133. login_required sends signed-out visitors to the named sign-in page. None suppresses the usual next-page query parameter.
- 134. Only GET and POST reach this function for an authenticated user. Other methods receive method-not-allowed handling.
- 135-136. Django passes request to the function. Its user comes from the authenticated session.
- 137-138. The existing portal_role helper must return employee. The != operator means unequal. A manager or account without a single valid role receives plain text and status 403. Hiding a link alone would leave the direct address reachable.
- 140. Get today's date in Asia/Colombo. Global settings stay unchanged. UTC can still be Sunday when Sri Lanka is already on Monday.
- 141. The expression picks submitted POST fields or GET query values. Mixing them could load a different week from the one submitted.
- 142-143. Only a GET without a date gets the default. isoformat produces year-month-day text. A supplied empty date stays empty so the user sees an error.
- 144. Passing data creates a bound form. That means the form has values to check, even when a submitted dictionary is empty.
- 145-150. Build a dictionary for HTML. The role enables employee navigation. Code identifies the profile. Name falls back to username if full name is empty. The form supplies the date box and any errors.

**Maya's example.** If she opens the address without a query, she sees today's date in the input and the full week below. If she submits an empty field, the view does not silently create a draft for today.

---

## 06. View code / choosing a response

**portal/views.py | lines 151-167**

```python
    if form.is_valid():
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
        if request.method == "POST":
            if load_employee_week(user, monday) is not None:
                return redirect(reverse("portal:my_timesheet", query={"date": monday.isoformat()}))
            form.add_error(None, "The database is busy. Please try Load Week again.")
        else:
            context["sheet"] = visible_timesheets(user).filter(week_start=monday).first()

        context.update(week_start=monday, week_end=sunday)
        if (monday - date.min).days >= 7:
            context["previous_week"] = monday - timedelta(days=7)
        if (date.max - sunday).days >= 7:
            context["next_week"] = monday + timedelta(days=7)
    return render(request, "portal/my_timesheet.html", context)
```

- 151. is_valid runs the form checks. A false result skips all calculations and writes, then reaches render on line 167.
- 152. Retrieve the checked Python date from cleaned_data.
- 153. Subtract the weekday number in days to reach Monday. Line 154 adds six days to reach Sunday.
- 155. Only a valid POST can enter the draft lookup and creation path. A GET cannot call the creation helper here.
- 156. A returned sheet means success. None means the retry limit was reached for a locked database.
- 157. reverse builds the URL using its route name and a date query. redirect returns an HTTP 302. The browser follows it with a GET for the Monday. Refreshing that page repeats the GET.
- 158. add_error with None attaches a message to the whole form. The date itself is valid. Without the message, a busy database could look like a missing week.
- 159-160. The else belongs to the POST check. On GET, start with allowed rows, filter by Monday and take the first match or None. No insert occurs.
- 162. Add both ends of the week to the context. A successful POST already returned, so its following GET prepares these values.
- 163-164. Offer a previous link only if a Monday seven days earlier exists.
- 165-166. Offer a next link only when the following Sunday fits in Python's calendar. Its target is the following Monday.
- 167. Combine the request, HTML template and context into the final response. On a validation error the context still contains the form and employee details.

**Ravi's example.** Submitting 25 November 2026 redirects to the Monday 23 November. The GET retrieves TS04. This explains why the date box can change from Wednesday to Monday after Load Week.

---

## 07. Routing a browser address

**portal/urls.py | lines 1-11**

```python
from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.sign_in, name="sign_in"),
    path("employee/", views.dashboard, {"role": "employee"}, name="employee"),
    path("employee/my-timesheet/", views.my_timesheet, name="my_timesheet"),
    path("manager/", views.dashboard, {"role": "manager"}, name="manager"),
```

- 1. path connects a URL pattern to a Python view. Line 3 gets the views module from this app.
- 5. app_name supplies the portal namespace. A name such as portal:my_timesheet lets Django distinguish routes in different apps.
- 7. urlpatterns is the list Django checks. The excerpt stops before the existing detail and sign-out routes.
- 8. The empty pattern names the sign-in page. A signed-in employee following Dashboard is redirected from there to the employee dashboard.
- 9. The existing employee route passes a role value to the shared dashboard.
- 10. This is the new line. The first argument is the path. The second is the view function, passed without calling it. The name is the short identifier used by reverse and the template url tag.
- 11. Managers keep their separate dashboard. The new view checks roles independently of the path text.

### Read this address

**/employee/my-timesheet/?date=2026-12-07**

| Part | Meaning |
| --- | --- |
| /employee/my-timesheet/ | The path selects the Django view. |
| ? | Starts the optional query string. |
| date | Field name expected by WeekSelectionForm. |
| 2026-12-07 | Text converted to the selected date. |

Deleting the new path would break named links and the successful POST redirect. Hardcoding a path in many files would make a future rename harder.

**Dev's example.** Dev and Ravi can open exactly the same address. There is no employee code in this route. Each session identifies the correct profile. On 30 November Dev receives TS03 and Ravi receives TS01.

---

## 08. Shared HTML / employee navigation

**portal/templates/portal/workspace.html | lines 8-17**

```html
        <nav aria-label="Main">
            <a href="{% url 'portal:sign_in' %}" {% if request.resolver_match.url_name == "employee" or request.resolver_match.url_name == "manager" %}aria-current="page"{% endif %}>
                {% include "portal/icon.html" with icon="grid" %} Dashboard
            </a>
            {% if role == "employee" %}
                <a href="{% url 'portal:my_timesheet' %}" {% if request.resolver_match.url_name == "my_timesheet" %}aria-current="page"{% endif %}>
                    {% include "portal/icon.html" with icon="calendar" %} My Timesheet
                </a>
            {% endif %}
        </nav>
```

- 8. The existing nav element identifies the main navigation region for assistive technology.
- 9. Dashboard points to the existing sign-in route. The new condition checks the currently matched URL name for either dashboard. aria-current marks only the active page.
- 10-11. Include the existing grid icon, display Dashboard and close the link.
- 12. Only the employee role gets the extra link. Removing this condition would show managers a link they cannot use.
- 13. The url tag builds the new address. The second condition gives it the active-page marker when the route name is my_timesheet.
- 14-15. Reuse the calendar icon and show My Timesheet. The closing anchor ends the clickable area.
- 16-17. End the employee-only branch and the navigation region.

### Why the previous Dashboard condition changed

Before this work the presence of a role was enough to mark Dashboard active. The new page also passes a role. Keeping the old check would make Dashboard look active on My Timesheet too.

**Read the symbols.** The braces with percent signs perform template instructions. The double equals compares values. The word or accepts either match. An include places another template's output at that location. The with argument passes a value just for the included icon.

The rest of workspace.html continues to provide the application brand, identity, skip link and sign-out form. These controls do not need to be duplicated inside the new page.

---

## 08. New HTML / the week picker

**portal/templates/portal/my_timesheet.html | lines 1-14**

```html
{% extends "portal/workspace.html" %}
{% block title %}My Timesheet{% endblock %}
{% block page %}
<h1>My Timesheet</h1>
<p>Choose any date to find its Monday to Sunday week.</p>
<section class="panel week-picker" aria-label="Week selection">
    <form method="post" action="{% url 'portal:my_timesheet' %}">
        {% csrf_token %}
        <div>{{ form.date.label_tag }}{{ form.date }}</div>
        <button class="primary" type="submit">Load Week</button>
    </form>
    {% if form.errors %}
        <div class="error" role="alert">{{ form.date.errors }}{{ form.non_field_errors }}</div>
    {% endif %}
```

- 1. extends tells Django to build the page inside the existing workspace.
- 2. Replace the title block used by the browser tab.
- 3. Begin the page block that the parent puts inside its main area.
- 4-5. Show a heading and explain that any day can select the week.
- 6. A labelled section groups the controls. panel reuses the old card design. week-picker applies the new layout.
- 7. Submit a POST to the named route. Without an explicit POST, an HTML form defaults to GET and cannot create a draft here.
- 8. Insert Django's hidden CSRF field. Section 19 shows why a valid submission needs it.
- 9. label_tag produces a label connected to the input. Rendering form.date uses the Python widget and keeps the bound date. Double braces insert values.
- 10-11. A submit button sends the form. The primary class reuses the existing button styling. Close the form before the error area.
- 12. Show the error area only if the form has errors.
- 13. Display date-specific and whole-form errors. The alert role announces important feedback. Omitting non_field_errors would hide the database-busy message.
- 14. End the error condition.

**Try reading it as Maya.** Choosing a date changes the input. The saved summary and week links still describe the last server response until she presses Load Week. There is no automatic save on changing the field.

---

## 08. New HTML / week links and result

**portal/templates/portal/my_timesheet.html | lines 15-34**

```html
    {% if week_start %}
        <div class="week-range">
            {% if previous_week %}<a href="?date={{ previous_week.isoformat }}">&larr; Previous Week</a>{% endif %}
            <strong>{{ week_start|date:"j M Y" }} &ndash; {{ week_end|date:"j M Y" }}</strong>
            {% if next_week %}<a href="?date={{ next_week.isoformat }}">Next Week &rarr;</a>{% endif %}
        </div>
    {% endif %}
</section>
{% if sheet %}
    <section class="panel week-summary" aria-label="Weekly timesheet">
        <div class="detail-title">
            <h2>{{ sheet.timesheet_id }}</h2>
            {% include "portal/status.html" %}
        </div>
        <p>Total recorded hours <strong>{{ sheet.total_hours|floatformat:2 }}</strong></p>
        {% if sheet.status != "draft" %}
            <p>This timesheet is read-only.</p>
        {% endif %}
        <a href="{% url 'portal:timesheet_detail' sheet.timesheet_id %}">View saved sheet</a>
    </section>
```

- 15-16. Only a valid week can show the date range and its links. The div groups them for CSS.
- 17. If previous_week exists, the link sets the query date to that Monday. isoformat produces the machine-readable date. The HTML entity displays a left arrow.
- 18. strong gives the range emphasis. The date filter formats day, abbreviated month and year. The middle entity renders a dash.
- 19. The next link follows the same rule with next_week and a right arrow.
- 20-22. Close the range, the valid-week condition and the picker. These anchors use GET. They do not submit the form.
- 23-24. A sheet object opens a labelled summary. Without this condition an empty week could show blank reference and hours fields.
- 25-28. Use the existing title layout. The heading displays the saved public reference. The included status template reads the same sheet for the badge.
- 29. floatformat:2 prints two decimal places from total_hours. This filter changes only the display.
- 30-32. Any saved status other than draft gets a read-only message. There are no time editing controls for drafts in this stage either.
- 33-34. Build the existing PB-01 detail URL with the public reference and close the summary. The detail view rechecks access.

**Dev's example.** Selecting 2 December 2026 displays 30 Nov 2026 through 6 Dec 2026. Dev sees TS03, Pending review, 7.00 and the read-only message. The same range shows Maya's TS02 when Maya signs in.

---

## 08. New HTML / understanding empty states

**portal/templates/portal/my_timesheet.html | lines 35-50**

```html
    {% if sheet.status == "draft" %}
        <section class="panel">
            <h2>Suggestions</h2>
            <div class="empty">
                {% include "portal/icon.html" with icon="calendar" %}
                <p>Suggestions are not available yet.</p>
            </div>
        </section>
    {% endif %}
{% elif not form.errors %}
    <div class="panel empty">
        {% include "portal/icon.html" with icon="file" %}
        <p>No timesheet for this week. Select Load Week to create a draft.</p>
    </div>
{% endif %}
{% endblock %}
```

- 35. Inside the existing sheet branch, a second condition selects Draft only.
- 36-37. Create a panel and give it a Suggestions heading.
- 38-40. The existing empty class and calendar icon accompany a message that suggestions are unavailable. This is a fixed placeholder. The view has not queried or counted suggestions.
- 41-43. Close the inner container, the panel and the Draft condition.
- 44. elif belongs to the outer sheet condition on line 23. It means otherwise, if. It runs only when no sheet was supplied and no errors are present.
- 45-47. Use an empty panel, file icon and instruction to create the draft by pressing Load Week.
- 48-50. Close that container, the outer branch and the inherited page block.

### Predict the visible state

| Situation | What the user sees |
| --- | --- |
| Ravi opens TS04 | Draft, 2.00 hours, saved-sheet link and the placeholder. |
| Maya previews a missing week | No reference or made-up total. A prompt explains how to create a draft. |
| Dev opens TS03 | Pending review, 7.00 hours, read-only message and saved-sheet link. |
| An invalid date reaches the server | An error. The page does not claim a sheet is missing. |
| A lock persists during loading | Whole-form error inviting another attempt. No false success message. |

**Why check form.errors?** A lookup that could not run tells us nothing about whether a sheet exists. Without that check, the error page could also tell the employee to create a draft.

---

## 09. CSS / arranging the controls

**portal/static/portal/portal.css | lines 159-175**

```css
/* Weekly timesheet */
.week-picker, .week-summary { margin: 24px 0; padding: 22px 26px; }
.week-picker form, .week-range { display: flex; gap: 16px; flex-wrap: wrap; align-items: end; }
.week-picker form > div { flex: 1; min-width: 180px; }
.week-picker input { margin-bottom: 0; }
.week-picker .primary { width: auto; padding-inline: 28px; margin: 0; }
.week-picker .error { margin: 16px 0 0; }
.week-picker ul { margin: 0; padding-left: 18px; }
.week-range {
    justify-content: space-between;
    border-top: 1px solid var(--border);
    padding-top: 18px;
    margin-top: 20px;
}
.week-range a, .week-summary a { color: var(--action); font-weight: 600; }
.week-summary a { display: inline-block; margin-top: 14px; }
.panel.week-summary h2 { padding: 0; }
```

- 159. A CSS comment marks the start of the new rules. A dot before a word selects an HTML class.
- 160. A comma applies the same spacing to two panels. Margin adds space outside. Padding adds space inside. Pairs give vertical then horizontal sizes.
- 161. Flex puts the form items and range items in rows. Gap separates them, wrap lets them move onto another line and end aligns their lower edges.
- 162. The greater-than symbol selects a direct child div. flex: 1 lets the date group take spare space. Its minimum width keeps the input usable.
- 163. Remove the input's old bottom margin so its lower edge lines up with the button.
- 164. The existing primary class normally fills the row. Here the button sizes to its content with room on both sides and no extra margin.
- 165-166. Separate errors from the form and indent the error-list items without large default margins.
- 167-168. Start the range rule. Distribute links and dates across the available width.
- 169-172. Draw a thin line using the existing border colour. Put space above and below the divider. The closing brace finishes the rule.
- 173. Give date links and the detail link the shared action colour and a heavier font.
- 174. inline-block lets the detail link accept a top margin without filling the row.
- 175. Two joined class names require both classes on one element. Remove extra padding around the reference heading inside the already padded summary.

**Without these rules** the form would inherit the sign-in button's full width and the default input margins. The server would still work but the controls would take up more room and could be harder to scan.

---

## 09. CSS / narrow screens and JavaScript

**portal/static/portal/portal.css | lines 176-182**

```css
@media (max-width: 680px) {
    .topbar nav:has(a + a) { width: 100%; order: 3; justify-content: space-around; }
    .week-picker, .week-summary { padding: 18px; }
    .week-range strong { order: -1; width: 100%; }
    .week-range { gap: 12px; font-size: .9rem; }
    .week-picker .primary { width: 100%; }
}
```

- 176. A media query activates when the viewport is 680 CSS pixels wide or narrower.
- 177. :has checks whether the nav contains a link immediately after another link. That matches the employee's two links. Give the nav a full row, place it later in the flex layout and share space around the links.
- 178. Reduce the internal space of the picker and summary on a narrow screen.
- 179. Give the date range its own full row. Negative order moves it before the navigation links visually.
- 180. Reduce gaps and use 0.9 times the root font size for the range.
- 181. Make Load Week fill the available width for a larger touch target.
- 182. End the media query. Wider windows keep the earlier layout.

**A visual detail.** CSS order changes the visible arrangement. It does not rewrite the HTML or keyboard order. Check both when testing on a phone. If a browser ignores :has, the existing navigation styles still apply.

### JavaScript changes

There were **no Stage 03 JavaScript changes**. The date control comes from the browser's date input. Anchors send GET requests. A submit button sends a POST. Django calculates the week and returns a page.

The existing portal.js still handles the sign-in password toggle and private-page history behaviour. These are earlier features. The week selector has no new script to copy or install.

### Quick experiment

Imagine Maya edits the date without pressing Load Week and selects Next Week. The link was already rendered using the displayed Monday. It navigates relative to the displayed week. It does not read an unsent input value.

---

## 10. Calculate the week by hand

The three lines below are the calculation inside the valid-form branch. Python treats a date as a calendar value. A timedelta is a distance between dates.

**portal/views.py | lines 152-154**

```python
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
```

- 152 takes the converted date. The incoming string is no longer needed for arithmetic.
- 153 gets a number from 0 through 6, turns it into a number of days, then moves backwards that far.
- 154 adds six days to the Monday. Adding seven would reach the following Monday.

| Selected day | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
| --- | --- | --- | --- | --- | --- | --- | --- |
| weekday() | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| Days back | 0 | 1 | 2 | 3 | 4 | 5 | 6 |

### 11. Worked examples

**Ravi chooses Monday 7 December 2026.** Subtract zero days. Monday stays 7 December and Sunday is 13 December. Choosing Sunday 13 December subtracts six days and finds the same Monday. The lookup key stays the same.

**Maya chooses Wednesday 2 December 2026.** Her weekday number is 2. Two days earlier is Monday 30 November. Six days later is Sunday 6 December. Date arithmetic handles the different month lengths.

**Dev chooses Friday 1 January 2027.** His weekday number is 4. Four days earlier is Monday 28 December 2026. Sunday is 3 January 2027. There is no special January branch.

**Leap year.** Tuesday 29 February 2028 belongs to 28 February through 5 March. In 2026 the same day and month fail date validation.

**Colombo time.** At 19:00 UTC on Sunday 6 December 2026, it is 00:30 on Monday 7 December in Colombo. The test fixes only its own clock. The application always asks for the real local date.

---

## 12. Automatic draft creation

**portal/views.py | lines 101-116**

```python
def load_employee_week(user, monday):
    sheets = visible_timesheets(user)
    for attempt in range(4):
        try:
            # get_or_create wraps the insert in a transaction. The existing
            # employee/week constraint decides which concurrent insert wins.
            sheet, _ = sheets.get_or_create(
                employee=user.employeeprofile,
                week_start=monday,
                defaults={
                    "timesheet_id": "TS" + uuid4().hex[:16].upper(),
                    "total_hours": Decimal("0.00"),
                    "status": TimesheetStatus.DRAFT,
                },
            )
            return sheet
```

- 101. The helper receives the signed-in user and the calculated Monday. It has no HTML work to do.
- 102. visible_timesheets returns a QuerySet, a description of which rows Django may retrieve for this account.
- 103. range(4) supplies attempt numbers 0, 1, 2 and 3. The first successful return ends the loop immediately.
- 104-106. try starts the operation that may fail. The comments explain the transaction and the existing database constraint.
- 107. get_or_create returns two values. The sheet goes into sheet. The underscore is the conventional name for the unused created flag.
- 108. Use the signed-in profile as an explicit lookup field. This also supplies the owner when a new row is inserted.
- 109. Use the Monday rather than whichever day the person clicked. All seven dates now reach the same key.
- 110. defaults starts a dictionary of initial values. They are used for creation only.
- 111. Generate a candidate public reference. Section 14 breaks down the expression.
- 112. Use Decimal for exactly 0.00 recorded hours. There is no sum of calendar or Jira data.
- 113-115. Apply the existing Draft choice, close the dictionary and close the method call.
- 116. Return the saved or newly created row. Without this return, the caller would treat a successful operation as a busy database.

**Ravi versus Maya.** Ravi's 23 November sheet already exists, so Django returns TS04 with 2.00 hours. In the original demo data Maya has no sheet for that Monday. A valid POST for Maya creates one with her own ID as owner and 0.00 hours.

---

## 13. Read get_or_create like a question

**Does the signed-in employee already have a timesheet for this Monday?** The answer determines what happens to defaults.

| Part of the call | Existing row | Missing row |
| --- | --- | --- |
| employee and week_start | Find the matching row. | Set the two fields on the new row. |
| timesheet_id in defaults | Keep the saved reference. | Store the generated reference. |
| total_hours in defaults | Keep the saved hours. | Store 0.00. |
| status in defaults | Keep any saved status. | Start in Draft. |
| created flag | False | True |

The caller needs a sheet in both cases. That is why the helper ignores the flag. If status were a required search condition, a pending sheet might look missing and an attempted insert could conflict with the weekly constraint.

### 14. Decode the reference

**portal/views.py | lines 111-111**

```python
                    "timesheet_id": "TS" + uuid4().hex[:16].upper(),
```

- The quoted TS is the project's prefix. The plus joins text.
- uuid4() produces a random UUID. A UUID is a value commonly used to identify records independently.
- .hex gives 32 hexadecimal characters. The slice [:16] keeps the first 16. upper() makes letters uppercase. The final reference has 18 characters.
- The comma completes one dictionary entry. The Timesheet field accepts at most 32 characters.

Python evaluates the expression when preparing the call, even for an existing week. Only creation stores the value. A database unique constraint prevents two rows sharing a saved public reference. The generator never counts existing rows.

### Known limitation in this checkout

An earlier isolated review forced the generator to repeat an ID on two different weeks. The database prevented the duplicate, but the second request raised a ValidationError and returned a server error. The weekly recovery path cannot find a row for that different week. No special ID retry is present. This rare case is not one of the 90 passing tests.

---

## 15. Prevent duplicates and handle competing requests

**portal/views.py | lines 117-129**

```python
        except ValidationError:
            # PB-01's full_clean can see a concurrent insert before SQLite does.
            existing = sheets.filter(week_start=monday).first()
            if existing is None:
                raise
            return existing
        except OperationalError as error:
            # SQLite can briefly lock the table when two requests read then write.
            if "locked" not in str(error).lower():
                raise
            if attempt == 3:
                return None
            sleep(0.05 * (attempt + 1))
```

- 117. except runs when Django raises ValidationError during the attempted load. This is a model error, separate from a date form error.
- 118. The comment refers to PB-01's full_clean. Another request may already have saved this week's row by the time model checks run.
- 119. Search the already scoped employee rows again for this Monday.
- 120-121. If the result is None, a bare raise passes the original problem upwards. That avoids pretending a different validation error was a successful weekly lookup.
- 122. If another request saved the desired row, return it instead of creating a second one.
- 123-124. Catch a database OperationalError as a separate case. SQLite can hold a short lock during writes.
- 125-126. Convert the error text to lowercase. Only a message containing locked qualifies for retry. Other errors are raised again.
- 127-128. On the fourth failed lock attempt, return None. Line 158 in the view adds a friendly form error.
- 129. Wait 0.05, 0.10 or 0.15 seconds before the next attempt. These are the explicit pauses. SQLite may also wait internally.

### 16. What is a transaction?

A transaction groups database work so a failed attempt can be rolled back. Django's get_or_create performs the creation attempt inside an atomic block. The view does not wrap the whole request in its own transaction. The initial search and the browser redirect are separate steps.

**Imagine Ravi double-clicking.** Two requests may both find an empty week. The employee/week constraint permits only one row. Django can retrieve the winning row following a uniqueness conflict. The extra code above also covers earlier model validation and brief SQLite locks. The retry loop alone cannot guarantee uniqueness.

**Refresh is a different problem.** The redirect makes refresh repeat a GET. Database uniqueness still matters when two separate POST requests arrive.

---

## 17. Authentication and authorization

Authentication asks who signed in. Authorization asks whether that account is allowed to do this. The new view uses both. These two short helpers already existed in PB-01.

**portal/forms.py | lines 7-13**

```python
def portal_role(user):
    """Only accounts with exactly one profile have a portal role."""
    employee = hasattr(user, "employeeprofile")
    manager = hasattr(user, "managerprofile")
    if employee == manager:
        return None
    return "employee" if employee else "manager"
```

- 7-8 define the role helper and describe the one-profile rule.
- 9-10 use hasattr to check the two profile relationships.
- 11-12 reject both equal cases. Having both profiles or neither gives no role.
- 13 returns employee when the employee profile exists, otherwise manager after the earlier check.

**portal/permissions.py | lines 5-18**

```python
def visible_timesheets(user):
    """Start every portal timesheet query with the current user's access rules."""
    if not user.is_authenticated or not user.is_active:
        return Timesheet.objects.none()

    role = portal_role(user)
    if role == "employee":
        return Timesheet.objects.filter(employee=user.employeeprofile)
    if role == "manager":
        return Timesheet.objects.filter(
            employee__manager=user.managerprofile,
            status=TimesheetStatus.PENDING,
        )
    return Timesheet.objects.none()
```

- 5-8 reject inactive and anonymous accounts by returning an empty QuerySet.
- 10-12 restrict employee records to that employee's profile.
- 13-17 let managers see pending sheets for direct reports in existing PB-01 pages. The double underscore follows the employee relationship to manager.
- 18 gives no rows to any other case.

### Why both checks matter

The employee view checks the role before calling the helper. Otherwise the manager's legitimate PB-01 pending list could be used on a page that should be employee-only. Hiding My Timesheet in workspace.html is only the navigation part of this rule.

Ravi's profile comes from request.user.employeeprofile. The view does not use an employee code typed into a URL or added to the POST. A joined detail link still goes through the existing detail view's own permission checks.

**Remember.** An ordinary signed-out GET returns to sign-in. An authenticated manager opening this page receives 403. A POST can also be rejected by CSRF middleware before the view is reached.

---

## 18. GET, POST and the redirect

| Action | Request | Result in this project |
| --- | --- | --- |
| Open My Timesheet | GET without date | Use today's local date and look for a sheet. |
| Previous or Next Week | GET with a date | Show a different week. A missing week stays empty. |
| Submit empty or invalid date | Invalid POST | Show errors. Skip creation. |
| Load Week | Valid POST | Retrieve or create the signed-in employee's sheet. |
| Follow success redirect | GET for Monday | Read the saved sheet, display it and allow safe refresh. |

**Step by step.** Maya submits 25 November. Django receives her POST, calculates 23 November and finds or creates the sheet. It sends a 302 response with the new location. The browser then requests that location with GET. A normal refresh repeats the final GET.

This is called POST-Redirect-GET. A successful redirect contains the Monday in the location. It does not contain the employee's ID or hours.

### 19. CSRF protection

**portal/templates/portal/my_timesheet.html | lines 7-10**

```html
    <form method="post" action="{% url 'portal:my_timesheet' %}">
        {% csrf_token %}
        <div>{{ form.date.label_tag }}{{ form.date }}</div>
        <button class="primary" type="submit">Load Week</button>
```

- 7 makes the target and write method explicit.
- 8 inserts a hidden form field. CSRF stands for cross-site request forgery. The Django middleware checks the submitted token against the matching browser state.
- 9 provides the date. The form does not need a field for the employee's identity.
- 10 submits the form, including the token. If the token is missing or invalid, a protected POST can receive 403 before any draft is created.

CSRF checks and employee permissions solve different problems. A valid token does not turn a manager into an employee. A signed-in employee also needs a valid token for a normal form submission. Test 13 checks both the missing-token and valid-token paths.

**Self-check.** Which operation changes a missing week into a draft? Only the helper reached from a valid employee POST. Clicking an adjacent week link never reaches that branch.

---

## 20. Template inheritance and context

```text
portal/base.html              Browser title, CSS and shared script
        |
        +-- portal/workspace.html       Header, navigation and identity
                    |
                    +-- portal/my_timesheet.html     Page content
                           |
                           +-- portal/status.html    Saved status badge
                           +-- portal/icon.html      Calendar or file icon
```

The base template owns the outer document. The workspace fills its layout block. The new child fills the title and page blocks. An include inserts a smaller piece where needed. Inheritance avoids copying the header, sign-out form and styles into each page.

| Context value | Source and effect |
| --- | --- |
| request | Existing Django context processor. The workspace reads the matched route to mark the current link. |
| role | The view sets employee after checking access. Controls the shared navigation. |
| code | Public profile code such as E03. Shown in the header. |
| name | Full name or username fallback. The shared header also uses the first letter. |
| form | Bound WeekSelectionForm. Supplies field, label and errors. |
| week_start and week_end | Monday and Sunday supplied for a valid week. |
| previous_week and next_week | Optional Mondays used as link targets. Omitted at calendar limits. |
| sheet | Object or None on a valid GET. Missing on invalid input and a busy POST. A successful POST redirects instead of rendering. |

The template reads fields such as sheet.timesheet_id and sheet.total_hours only when sheet is present. A filter after a vertical bar changes the way a value looks. It does not update SQLite.

**Trace a missing variable.** Without code, the identity area would lack the employee ID. Without week_start, the template would skip the range. Without sheet, even an existing draft could appear missing on an otherwise valid page.

---

## 21. Database relationships

```text
User  1 ----- 0 or 1  EmployeeProfile
                           |
                           +---- many Timesheets, one per Monday
                           |          |
                           |          +---- many TimesheetSuggestions
                           |
                           +---- many CalendarMeetings
                           +---- many JiraTaskActivity rows
                           +---- many EmployeeWorkingHours rows
```

A foreign key links one row to its parent. The diagram uses readable plurals. Only the employee and timesheet relationship is needed for Stage 03 draft creation. The three source tables and suggestions remain available for later work.

**portal/models.py | lines 50-65**

```python
class Timesheet(models.Model):
    timesheet_id = models.CharField(max_length=32, unique=True)
    employee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, related_name="timesheets"
    )
    week_start = models.DateField(help_text="Monday of the working week")
    total_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(168)],
    )
    status = models.CharField(
        max_length=16, choices=TimesheetStatus, default=TimesheetStatus.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

- 50-51. The existing model has a unique public reference. The automatic numeric primary key used in tests as pk is a separate identifier.
- 52-54. A sheet belongs to one EmployeeProfile. PROTECT stops deletion of a referenced profile through Django. related_name supplies the reverse name timesheets.
- 55. week_start stores a date. The Sunday is derived by the view, so the table needs no week_end column.
- 56-61. The total is a decimal with two fractional places. Validators allow 0 through 168 hours per week.
- 62-65. Status uses existing choices and defaults to Draft. Creation and update timestamps are filled by Django on saves.

**portal/models.py | lines 69-71**

```python
            models.UniqueConstraint(
                fields=["employee", "week_start"], name="unique_employee_week"
            ),
```

This existing rule makes the employee and week_start pair unique. It still permits Maya and Dev to have different sheets for the same Monday. PB-01 also checks that week_start is a Monday. Reopening a sheet does not call save on it, so timestamps and linked records are preserved.

---

## 22. Activity diagram / what happens next?

Read downward. A branch on the right is an alternative outcome. Boxes describe the current implementation. No activity calculation runs here.

```text
                 Browser requests My Timesheet
                              |
         POST token check fails? -------- yes ---> 403
                              |
                    Signed in? ------------ no ---> Sign-in redirect
                              |
                  GET or POST? ------------ no ---> 405
                              |
                  Employee role? ---------- no ---> 403
                              |
                Choose form input
             GET without date uses local today
                              |
                     Valid date? ---------- no ---> Show form errors
                              |
                  Resolve Monday and Sunday
                              |
               +--------------+-----------------+
               |                                |
              GET                              POST
               |                                |
     Find own sheet by Monday          Get own sheet or create
               |                       zero-hour draft if missing
               |                                |
     Add dates and available            +-------+--------+
     week links to context              |                |
               |                     Success        Lock limit
               |                        |                |
     Render one page state          302 to GET      Show busy error
       |       |         |          for Monday      with week links
       |       |         |
    Missing   Draft   Other status
       |       |         |
    Prompt   Summary   Read-only summary
             and       and saved-sheet link
             placeholder
```

**Where the checks live.** Django middleware handles the token. Decorators check login and HTTP method. The view checks the role and form. load_employee_week handles the database. my_timesheet.html chooses the visible state.

**Exception path.** The diagram shows normal outcomes and the handled busy case. Unexpected database errors and unrelated validation failures are raised again. Section 14 describes the known forced-ID case.

---

## 22. Sequence diagram / Maya loads a missing week

Time runs from top to bottom. Read each arrow as a message or return. The view column includes the form check and the helper column includes Django's database operations.

```text
Browser            View + form          Helper / ORM           SQLite
   |                    |                     |                   |
   |-- GET Nov 25 ----->|                     |                   |
   |                    |-- lookup E02, Monday Nov 23 ----------->|
   |                    |<---------------------------- no row ----|
   |<-- empty prompt ---|                     |                   |
   |                    |                     |                   |
   |-- POST + token --->|                     |                   |
   |                    | validate Nov 25     |                   |
   |                    | resolve Nov 23      |                   |
   |                    |-- load E02, Nov 23 >|                   |
   |                    |                     |-- look up ------->|
   |                    |                     |<-- missing -------|
   |                    |                     |-- insert draft -->|
   |                    |                     |<-- saved row -----|
   |                    |<-- sheet -----------|                   |
   |<-- 302 Nov 23 -----|                     |                   |
   |-- GET Nov 23 ----->|                     |                   |
   |                    |-- lookup E02, Monday Nov 23 ----------->|
   |                    |<-------------------------- draft -------|
   |<-- HTML, 0.00 -----|                     |                   |
```

### Run the same sequence for Ravi

On 25 November 2026 the lookup for E01 finds TS04. The helper returns that row and skips the insert. The redirect still occurs. The HTML shows 2.00. On the following week the lookup finds TS01, and the HTML shows 6.00 with the read-only message.

### What the diagram leaves out

For readability this shows the logical calls, not every SQL statement. Django may issue additional queries for authentication, model validation and constraints. An invalid POST ends at the form instead of calling the helper. Neither path generates suggestions.

---

## 23. Read the tests / setup

All new test code comes from portal/test_pb02_week.py. Django creates a separate test database. Test-only drafts, status changes and passwords belong there. A test prepares data, performs an action and checks the result with assertions.

**portal/test_pb02_week.py | lines 1-15**

```python
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import EmployeeProfile, Timesheet, TimesheetStatus, TimesheetSuggestion
from .views import load_employee_week
```

- 1 runs two workers. Line 2 supplies dates, a precise instant and UTC. Line 3 supplies exact hours. Line 4 captures command output in memory.
- 5 synchronizes workers so they start together. Line 6 temporarily substitutes a clock value.
- 8 obtains the configured user model. Line 9 runs the existing demo loader. Line 10 gives workers access to their database connections.
- 11 imports a simulated browser and two kinds of database test. Line 12 builds URLs from route names.
- 14 imports the four model-related names used by assertions. Line 15 lets the final test exercise the real draft helper directly.

**portal/test_pb02_week.py | lines 18-26**

```python
class WeekSelectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.client.force_login(self.employee.user)
```

- 18 groups the first 13 tests under Django TestCase. Each gets an isolated starting point.
- 19-20. @classmethod receives the class as cls. setUpTestData prepares shared starting data for this group.
- 21 loads PB-01 demo rows. StringIO keeps normal loader output out of the test report.
- 22 retrieves Ravi by his public code. Line 23 stores the real named URL so tests follow routing changes.
- 25-26. Before each test, force_login gives the simulated client Ravi's session without asking for a password. Otherwise employee tests would stop at the sign-in redirect.

A method name starting with test_ makes it discoverable by Django's test runner. An assertion is a statement of what must be true. If it fails, Django shows the method and line so you can investigate.

---

## 23. Tests 1 and 2 / page and clock

**portal/test_pb02_week.py | lines 28-35**

```python
    def test_employee_navigation_and_private_page(self):
        dashboard = self.client.get(reverse("portal:employee"))
        self.assertContains(dashboard, f'href="{self.url}"')
        page = self.client.get(self.url)
        self.assertTemplateUsed(page, "portal/workspace.html")
        for text in ["My Timesheet", "Ravi Perera", "E01", "Sign out", "Load Week"]:
            self.assertContains(page, text)
        self.assertIn("no-store", page["Cache-Control"])
```

- 28 names the navigation test. Line 29 requests the employee dashboard using its route name.
- 30 searches the HTML for the correct link. The f before the string inserts the actual URL into the expected text.
- 31 opens My Timesheet. Line 32 verifies reuse of the shared workspace.
- 33-34 loop through the expected title, Ravi's identity and the two actions. Each must appear in the response.
- 35 checks the Cache-Control header for no-store. A normal successful page alone would not prove this private-page setting was present.

**portal/test_pb02_week.py | lines 37-43**

```python
    def test_default_uses_colombo_monday_while_utc_is_sunday(self):
        instant = datetime(2026, 12, 6, 19, tzinfo=timezone.utc)
        with patch("django.utils.timezone.now", return_value=instant):
            page = self.client.get(self.url)
        self.assertEqual(page.context["week_start"], date(2026, 12, 7))
        self.assertEqual(page.context["week_end"], date(2026, 12, 13))
        self.assertContains(page, 'value="2026-12-07"')
```

- 37 names the important timezone difference. Line 38 constructs Sunday 6 December at 19:00 UTC, which is Monday 00:30 in Colombo.
- 39. with patch temporarily replaces Django's clock. return_value supplies that one instant. The change ends on leaving the indented block.
- 40 opens the page without sending a date. This forces the real default-date logic to run.
- 41-42 compare the template context with the expected Monday and Sunday.
- 43 checks that the rendered input also contains Monday's ISO date.

**What would escape detection?** A test at midday might pass even if the application used UTC by mistake. At this chosen instant the two timezones fall into different weeks, so the difference becomes visible.

---

## 23. Tests 3 and 4 / dates and links

**portal/test_pb02_week.py | lines 45-56**

```python
    def test_week_boundaries(self):
        for selected, monday, sunday in [
            ("2026-12-07", date(2026, 12, 7), date(2026, 12, 13)),
            ("2026-12-13", date(2026, 12, 7), date(2026, 12, 13)),
            ("2026-12-02", date(2026, 11, 30), date(2026, 12, 6)),
            ("2027-01-01", date(2026, 12, 28), date(2027, 1, 3)),
            ("2028-02-29", date(2028, 2, 28), date(2028, 3, 5)),
        ]:
            with self.subTest(selected=selected):
                page = self.client.get(self.url, {"date": selected})
                self.assertEqual(page.context["week_start"], monday)
                self.assertEqual(page.context["week_end"], sunday)
```

- 45-46 name the test and unpack a selected string, expected Monday and expected Sunday from each example.
- 47-48 check the two ends of one week. Line 49 crosses November and December. Line 50 crosses New Year. Line 51 checks a leap day.
- 52 ends the list. Line 53 gives each subTest its own date label so failures identify the specific case.
- 54 sends a GET query. Lines 55-56 compare the two Python dates supplied to the template.

**portal/test_pb02_week.py | lines 58-66**

```python
    def test_navigation_only_previews_weeks(self):
        before = list(Timesheet.objects.order_by("pk").values())
        page = self.client.get(self.url, {"date": "2026-12-30"})
        self.assertContains(page, "No timesheet for this week")
        for monday in ("2026-12-21", "2027-01-04"):
            self.assertContains(page, f'href="?date={monday}"')
            preview = self.client.get(self.url + "?date=" + monday)
            self.assertEqual(preview.context["week_start"], date.fromisoformat(monday))
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)
```

- 58-59 save every existing sheet field in primary-key order. list forces the query to run before navigation.
- 60-61 preview the week containing 30 December and look for the missing-sheet prompt.
- 62 checks the preceding and following Mondays on opposite sides of New Year.
- 63 confirms each URL was printed. Line 64 follows the corresponding query. Line 65 converts the expected ISO text to a date and compares it.
- 66 compares the final database rows with the original snapshot. It would detect a new draft or an edit caused by browsing.

**Why check both?** The date calculation could be correct while the HTML link points to the wrong week. These tests cover the calculated values, links and absence of changes.

---

## 23. Tests 5 and 6 / reject or create

**portal/test_pb02_week.py | lines 68-76**

```python
    def test_invalid_or_missing_dates_do_not_write(self):
        for value in ("", "invalid", "2026-02-29", "9999-12-31"):
            for method in (self.client.get, self.client.post):
                page = method(self.url, {"date": value})
                self.assertEqual(page.status_code, 200)
                self.assertIn("date", page.context["form"].errors)
                self.assertContains(page, 'role="alert"')
        self.assertContains(self.client.post(self.url, {}), "This field is required")
        self.assertEqual(Timesheet.objects.count(), 4)
```

- 68-69 select an empty string, arbitrary text, an impossible leap day and an incomplete week at the calendar limit.
- 70-71 run each through both GET and POST. Line 72 expects an ordinary HTTP 200 response containing the error page.
- 73 checks the field errors. Line 74 checks their visible alert container. Line 75 submits no field at all.
- 76 confirms the count stayed at the original four. Without it, an error message could hide an accidental insert.

**portal/test_pb02_week.py | lines 78-91**

```python
    def test_post_creates_own_zero_hour_draft_then_redirects(self):
        response = self.client.post(self.url, {"date": "2026-12-10", "employee_id": "E02"})
        self.assertRedirects(response, self.url + "?date=2026-12-07")
        sheet = Timesheet.objects.get(week_start=date(2026, 12, 7))
        self.assertEqual(sheet.employee, self.employee)
        self.assertEqual(sheet.total_hours, Decimal("0.00"))
        self.assertEqual(sheet.status, TimesheetStatus.DRAFT)
        self.assertTrue(sheet.timesheet_id)
        self.assertIsNotNone(sheet.created_at)
        self.assertIsNotNone(sheet.updated_at)
        page = self.client.get(response.url)
        for text in [sheet.timesheet_id, "Draft", "0.00", "Suggestions"]:
            self.assertContains(page, text)
        self.assertFalse(TimesheetSuggestion.objects.exists())
```

- 78-79 submit Thursday 10 December as Ravi with an extra E02 value. The server should still use Ravi.
- 80 checks the redirect to Monday 7 December. Line 81 retrieves the single new row for that date in this test data.
- 82 checks ownership. Lines 83-84 require zero hours and Draft. Line 85 requires a nonempty reference.
- 86-87 check both timestamps. Line 88 opens the redirect destination.
- 89-90 require the real reference, Draft, 0.00 and Suggestions to appear. Line 91 checks that the suggestion table remains empty.

**Key point.** Showing a draft on screen would not prove that the stored employee, timestamps and hours were correct. The test checks both the model and the rendered page.

---

## 23. Tests 7 and 8 / reuse and preservation

**portal/test_pb02_week.py | lines 93-100**

```python
    def test_repeat_load_and_refresh_reuse_id(self):
        first = self.client.post(self.url, {"date": "2026-12-07"})
        original = self.client.get(first.url).context["sheet"]
        self.client.post(self.url, {"date": "2026-12-13"})
        self.assertEqual(self.client.get(first.url).context["sheet"].pk, original.pk)
        self.assertEqual(Timesheet.objects.count(), 5)
        other = self.client.post(self.url, {"date": "2026-12-14"}, follow=True)
        self.assertNotEqual(other.context["sheet"].timesheet_id, original.timesheet_id)
```

- 93-94 submit Monday. Line 95 follows the returned URL and keeps the first sheet object.
- 96 submits Sunday of the same week. Line 97 reloads the original URL and compares primary keys.
- 98 expects four existing sheets plus one new draft.
- 99 loads the following Monday. follow=True tells the client to follow the redirect automatically.
- 100 compares the two public references. It checks distinct IDs in this example but never forces the generator to repeat one.

**portal/test_pb02_week.py | lines 102-110**

```python
    def test_existing_draft_and_pending_sheet_unchanged(self):
        before = list(Timesheet.objects.order_by("pk").values())
        for day, ref, hours in [("2026-11-25", "TS04", "2.00"), ("2026-12-01", "TS01", "6.00")]:
            page = self.client.post(self.url, {"date": day}, follow=True)
            self.assertContains(page, ref)
            self.assertContains(page, hours)
            self.assertNotContains(page, "TS02")
            self.assertNotContains(page, "TS03")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)
```

- 102-103 save all original fields before loading anything.
- 104 picks Wednesday in Ravi's draft week and Tuesday in his pending week. Each tuple contains a date, reference and expected hours.
- 105 submits the date and follows the redirect. Lines 106-107 check reference and hours.
- 108-109 ensure that Maya's TS02 and Dev's TS03 are absent.
- 110 compares all rows and fields, including status and timestamps. Comparing only totals would miss some unintended changes.

**Try explaining the two identifiers.** A primary key proves that the same database row came back. The public timesheet reference is what Ravi sees. The tests use both because a person could otherwise see a changed reference on the same row.

---

## 23. Tests 9 and 10 / status and ownership

**portal/test_pb02_week.py | lines 112-121**

```python
    def test_all_non_draft_states_are_read_only(self):
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            row = Timesheet.objects.filter(timesheet_id="TS01")
            row.update(status=status)
            before = row.values().get()
            page = self.client.post(self.url, {"date": "2026-12-06"}, follow=True)
            self.assertContains(page, status.label)
            self.assertContains(page, "read-only")
            self.assertEqual(row.values().get(), before)
            self.assertEqual(Timesheet.objects.count(), 4)
```

- 112-113 run the same checks for Pending review, Approved and Rejected.
- 114-115 locate TS01 and change its status inside the test database to prepare each case.
- 116 captures the prepared row as a dictionary. Line 117 loads its Sunday.
- 118-119 check the human-readable label and read-only text. Line 120 compares the full row with its prepared state.
- 121 ensures a second sheet was not created. These assertions would catch a reset of saved hours or replacement with a draft.

**portal/test_pb02_week.py | lines 123-129**

```python
    def test_employee_cannot_choose_another_owner(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        data = {"date": "2026-11-23", "employee_id": "E01", "timesheet_id": "TS04"}
        self.assertNotContains(self.client.get(self.url, data), "TS04")
        page = self.client.post(self.url, data, follow=True)
        self.assertEqual(page.context["sheet"].employee.employee_id, "E02")
        self.assertNotContains(page, "TS04")
```

- 123-124 change the simulated session from Ravi to Maya.
- 125 sends Ravi's identifiers as extra data along with the desired week.
- 126 requires the GET response to exclude TS04.
- 127 submits the same data. Line 128 checks the resulting sheet actually belongs to E02. Line 129 checks Ravi's reference stays hidden.

**Why this matters.** The lookup must start with the signed-in profile. Checking the page text alone would not establish who owns a newly saved row. Checking the stored owner alone would miss a display error.

---

## 23. Tests 11 and 12 / roles and sessions

**portal/test_pb02_week.py | lines 131-140**

```python
    def test_manager_and_unprofiled_account_denied(self):
        self.client.force_login(self.employee.manager.user)
        self.assertNotContains(self.client.get(reverse("portal:manager")), self.url)
        for user in (self.employee.manager.user, get_user_model().objects.create_user("no_profile")):
            self.client.force_login(user)
            for method in (self.client.get, self.client.post):
                page = method(self.url, {"date": "2026-12-07"})
                self.assertEqual(page.status_code, 403)
                self.assertIn("no-store", page["Cache-Control"])
        self.assertEqual(Timesheet.objects.count(), 4)
```

- 131-132 use Ravi's manager. Line 133 checks that the manager dashboard does not link to the employee route.
- 134 tests two accounts, a manager and a newly created test user with no profile.
- 135-137 sign in each account and try GET and POST.
- 138 requires 403. Line 139 checks the private cache setting even on denial. Line 140 confirms no drafts were added.

**portal/test_pb02_week.py | lines 142-156**

```python
    def test_logout_and_sign_in_preserve_draft(self):
        user = self.employee.user
        user.set_password("only-in-test-db")
        user.save()
        self.client.logout()
        self.client.force_login(user)
        loaded = self.client.post(self.url, {"date": "2026-12-08"}, follow=True)
        self.assertEqual(loaded.context["sheet"].status, TimesheetStatus.DRAFT)
        self.client.post(reverse("portal:sign_out"))
        self.assertRedirects(self.client.get(self.url), reverse("portal:sign_in"))
        self.client.post(reverse("portal:sign_in"), {
            "username": user.username, "password": "only-in-test-db",
        })
        reopened = self.client.get(self.url, {"date": "2026-12-07"})
        self.assertEqual(reopened.context["sheet"].pk, loaded.context["sheet"].pk)
```

- 142-145 take the test employee, set a test-only password and save the account. This supports a real sign-in form submission later in the test.
- 146-147 clear the old session and start a fresh one. Changing the password invalidates the old authentication state.
- 148-149 load a week and confirm it is a draft.
- 150 posts to sign-out. Line 151 confirms a signed-out GET redirects to sign-in.
- 152-154 use the actual login endpoint with the temporary test credentials.
- 155 reopens the Monday in that week. Line 156 compares the saved primary key with the earlier result.

**What this proves.** The draft survives because it is a database row. A value held only in the session would disappear at logout. The temporary password in this test is unrelated to your development accounts.

---

## 23. Test 13 / form token

**portal/test_pb02_week.py | lines 158-167**

```python
    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        client.get(self.url)
        data = {"date": "2026-12-07"}
        self.assertEqual(client.post(self.url, data).status_code, 403)
        self.assertEqual(Timesheet.objects.count(), 4)
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.url, data).status_code, 302)
        self.assertEqual(Timesheet.objects.count(), 5)
```

- 158-159 create a separate client with real CSRF checks enabled. The ordinary Django test client relaxes these checks.
- 160 signs in the employee. Line 161 requests the page so the template can set the CSRF cookie.
- 162 prepares only a date. Line 163 sends it without a submitted token and expects 403.
- 164 verifies the original four sheets remain.
- 165 adds the test client's token value under the field name checked by Django.
- 166 repeats the submission and expects the success redirect. Line 167 expects exactly one additional draft.

### Why run two requests?

A page that rejected every POST would pass the first half. A page that allowed every POST would pass the second half. Checking both outcomes demonstrates that the token matters.

| What stays the same | What changes |
| --- | --- |
| Employee and selected date | The second submission includes the token. |
| My Timesheet route | The response changes from 403 to 302. |
| Original demo rows | The total rises from four to five only on success. |

**In the browser** Django's csrf_token template instruction creates the hidden field. The test builds its own POST dictionary because the simulated client does not click the rendered HTML button.

---

## 23. Test 14 / two database connections

**portal/test_pb02_week.py | lines 170-187**

```python
class ConcurrentDraftTests(TransactionTestCase):
    def test_two_connections_load_one_draft(self):
        call_command("load_demo_data", stdout=StringIO())
        start = Barrier(2, timeout=10)

        def load():
            try:
                user = get_user_model().objects.get(username="E01")
                start.wait()
                return load_employee_week(user, date(2026, 12, 7)).pk
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(load) for _ in range(2)]
            ids = [request.result() for request in requests]
        sheet = Timesheet.objects.get(week_start=date(2026, 12, 7))
        self.assertEqual(ids, [sheet.pk, sheet.pk])
```

- 170. TransactionTestCase allows the workers to observe committed database changes across connections. This test needs different transaction behaviour from the first group.
- 171-172 start the test and load demo records.
- 173. A Barrier is a meeting point. Both workers must arrive before either continues. Timeout 10 avoids waiting forever if one cannot arrive.
- 175-177 define a small worker function. Each worker retrieves its own user object from the test database.
- 178 waits for the other worker. Line 179 calls the real helper for Ravi and one Monday, then returns the row's primary key.
- 180-181. finally runs even after an error. Close the worker's connections so they do not interfere with later database cleanup.
- 183 opens a pool with two worker threads. A thread lets one task make progress while another task is waiting.
- 184 submits the same worker twice. The underscore means the loop counter is unused.
- 185 waits for both results. Exceptions in a worker are reported here.
- 186 asks for exactly one row for that date in this test setup. A missing or duplicated row would make get fail.
- 187 requires both returned keys to match that one row.

**Scope of this evidence.** The test runs two helper calls using separate connections. It exercises simultaneous lookup and creation. It cannot guarantee every timing, force every retry branch or simulate a large deployment.

---

## 24. Actual test results

These results come from a fresh run in the project virtual environment during guide preparation. Django created and destroyed a separate test database. The output below is an excerpt, with progress dots omitted.

```text
Ran 90 tests in 10.655s

OK
```

| Group | Passed | What it checks |
| --- | --- | --- |
| PB-01 | 57 | Earlier accounts, permissions, dashboards and records |
| PB-02 Stage 02 | 19 | Database models, import and integrity protections |
| PB-02 Stage 03 | 14 | Thirteen page tests and one concurrent creation test |
| Total | 90 | Zero failures or errors in this run |

### Other checks in the same review

```text
System check identified no issues (0 silenced).
No changes detected
```

The first line came from check. The second came from makemigrations --check --dry-run. The migrate --check command exited with code 0. No migrations were applied while preparing this guide.

**Why the earlier total was 76.** PB-01 contributed 57 and Stage 02 added 19. Stage 03 added 14 named tests. A test can check multiple dates or statuses, so the number of cases discussed in the requirements can exceed the number of test methods.

### What a green run cannot tell you

The tests use Django's simulated client. They do not measure screen layout in a real phone browser. They also do not force a random reference collision or every lock failure. The browser checklist remains open. The previous review's forced collision remains a known limitation.

Test execution time varies by computer and run. The dates fixed in tests are examples. No test clock was added to the application.

---

## 25. Manual browser testing checklist

These are exercises for a local development or disposable demo environment. They are not recorded as completed browser checks. Use existing authorized test accounts. Do not paste account passwords into a report.

### Inspect existing data first

- [ ] Start the local server as described in section 26. Open http://127.0.0.1:8000/ and sign in as Ravi.
- [ ] Check that Dashboard and My Timesheet both appear, the active link changes and Sign out is available.
- [ ] Confirm the initial Monday and Sunday match the current Colombo week. The input initially shows today's date.
- [ ] Select 25 November 2026 and press Load Week. With the original demo records, expect TS04, Draft and 2.00.
- [ ] Load 2 December 2026. Expect TS01, Pending review, 6.00 and read-only text. Check View saved sheet.
- [ ] Sign in separately as Maya and Dev. For 2 December expect TS02 with 4.00 and TS03 with 7.00 respectively.
- [ ] Use adjacent week links across December and January. Check the displayed ranges and verify browsing alone adds no drafts.
- [ ] Clear the date and try to submit. The browser may stop you first. Django's invalid input cases are also covered by test 5.

### Creation exercise / use a disposable copy

- [ ] Pick a verified missing week. Before submitting, expect the empty prompt. Load Week creates a real row in the connected database.
- [ ] Record the generated reference. Check Draft, 0.00 and the placeholder.
- [ ] Refresh, select Sunday of the same week and load it again. Compare IDs. Sign out and back in and check it again.
- [ ] As a manager, confirm the link is absent and opening /employee/my-timesheet/ directly returns 403. Signed-out visits should go to sign-in.

### Layout exercise

- [ ] Try a wide window and a 375-pixel mobile width. Check name, date field, reference, buttons, focus outline, readable date order and sign-out.
- [ ] Tab through the links and button with a keyboard. Check that long content wraps without hiding a control.

---

## 26. Terminal commands

Run these in PowerShell from the folder containing manage.py. Using the explicit virtual environment path avoids relying on the system Python. The -B option used in the verification run prevents Python from writing bytecode cache files.

### Check the project

```powershell
.\.venv\Scripts\python.exe -B manage.py check
.\.venv\Scripts\python.exe -B manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -B manage.py migrate --check
.\.venv\Scripts\python.exe -B manage.py showmigrations portal
```

- check inspects Django's configuration.
- makemigrations with these flags checks for missing migration files without writing them.
- migrate --check reports whether migrations are pending. It does not apply them.
- showmigrations portal lists the app's migration history. An X marks an applied migration.

### Run tests

```powershell
.\.venv\Scripts\python.exe -B manage.py test portal.test_pb02_week
.\.venv\Scripts\python.exe -B manage.py test
```

The first command selects the new module. The second runs the whole suite, including earlier stages. A focused run is useful while studying a particular test. Use the full suite before concluding that earlier functionality still works.

### Open the local development site

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ in a browser. Use Ctrl+C in the terminal to stop the server. The running web app normally uses the development database. The test command uses a separate one. Remember this difference before clicking Load Week on a missing week.

---

## 27. Common errors and troubleshooting

| What you see | What to check first |
| --- | --- |
| Python or Django cannot be found | Open the project directory and use the virtual environment path from section 26. |
| Page not found / 404 | Check the employee path and trailing slash. Compare it with portal/urls.py line 10. |
| NoReverseMatch | Django could not build a named URL. Check the portal namespace, my_timesheet name and the existing detail route's reference argument. |
| Back at sign-in | The session may have expired. Sign in with the intended employee profile. |
| Access denied / 403 on GET | Check whether the account has exactly one employee profile. Managers have a different dashboard. |
| CSRF failure / 403 on POST | Reload the form after signing in and check that cookies are available. Keep CSRF checks enabled. |
| Date required or invalid | Select a real date using the browser control. Check the submitted year-month-day value and the complete-week guard. |
| Date changes after submission | The redirect uses Monday. Compare the full range before assuming the selected week changed. |
| No sheet after Next Week | Browsing uses GET. A valid Load Week POST can create the missing row. |
| Database is busy | Allow the other write to finish. Close a database editor holding an open transaction. Retry Load Week once the lock clears. |
| Timesheet ID already exists | A forced collision on a different week can raise an unhandled validation error. Preserve the data and report the problem. The current helper has no ID-specific retry. |
| Draft shows no suggestions | Expected at this stage. The placeholder does not query the source tables. |
| Wrong test count | Check that the full suite was selected and that portal/test_pb02_week.py exists. The focused module alone has 14 tests. |

**When debugging, start with the earliest failing step.** Check the role, then the date, then the employee and Monday pair, and finally the template context. Keep the existing database and migrations intact.

---

## 28. Git commands and explanations

These are reference commands for your own review. No staging, commit or push was performed to prepare this guide.

### Inspect without changing anything

```powershell
git branch --show-current
git status --short --branch
git diff --stat
git diff -- portal/forms.py portal/views.py portal/urls.py
git diff --check
```

- The branch should be feature/pb02-timesheet-suggestions.
- Status shows tracked changes and new files. M means modified. Two question marks mean untracked.
- The summary counts changes in tracked files. A new template or test file may be absent until staged.
- The path-limited diff focuses on Python changes. Read new files directly as well.
- The final check reports whitespace problems in the unstaged diff.

### Optional documentation-only staging

```powershell
git add docs/PB02/05-Study-Materials/Markdown/Stage-03-Week-Selection-Guide.md
git add docs/PB02/05-Study-Materials/Stage-03-Week-Selection-Guide.pdf
git diff --cached --stat
git diff --cached --check
git diff --cached --name-only
```

git add selects a file for the next commit. The cached commands show the selected changes. Review the list carefully because other work might already be staged. A PDF is a binary document, so open it separately for a visual check.

### What a commit would do

```powershell
git commit -m "Document PB-02 Stage 03 week selection and draft creation"
```

This example would record the staged snapshot locally if you later choose to run it. Use that message only when the staged files match it. A push publishes commits to a remote repository. Neither action is necessary to read this guide.

Keep db.sqlite3, backups and virtual environment files outside the staged changes. Avoid a broad add when the working tree includes application edits you are still reviewing.

---

## 29. Viva practice / the request

### 1. What does Stage 03 add?

Employees select a week and load their own sheet. A valid Load Week submission creates a zero-hour draft if that week is missing.

### 2. Why use a Django form instead of reading a string directly?

The form checks required input and real calendar dates. It gives the view a Python date and provides useful errors to the template.

### 3. What does clean_date do?

It rejects a date whose week would extend beyond the largest representable Sunday. It returns the checked date when valid.

### 4. How does the application choose today's date?

It asks Django for the local date in Asia/Colombo. This keeps the global timezone unchanged.

### 5. Why subtract weekday()?

Monday is zero. Subtracting the selected day's weekday number moves back to the Monday in the same week.

### 6. Why add six days instead of seven?

Monday is already day one. Six more days reach Sunday. Seven would reach the next Monday.

### 7. What is a named URL?

It is a stable name for a route. Python reverse and Django's template url tag use it to build the actual address.

### 8. How do GET and POST differ here?

GET previews a week. POST can create a missing draft after access and validation checks. Both can retrieve an existing sheet.

### 9. Why redirect after Load Week?

The browser lands on a GET address for Monday. Refreshing that page repeats the lookup without resubmitting the form.

---

## 29. Viva practice / the database

### 10. What identifies a weekly sheet?

The signed-in employee and the Monday date together. Maya and Ravi can both own a sheet for the same Monday.

### 11. What does get_or_create return?

A model object and a Boolean telling us whether Django created it. Here the caller needs only the object.

### 12. Why put total_hours inside defaults?

It gives a new row 0.00. A saved draft such as Ravi's TS04 keeps its existing 2.00 hours.

### 13. Why generate an ID independently of the row count?

Two requests can see the same count and deleted rows can leave gaps. This project uses a UUID-based candidate with a database uniqueness rule.

### 14. What happens if two generated references match?

The database prevents duplicates. If the conflict belongs to a different week, the current helper can raise an error. The lock retry does not solve that case.

### 15. How is a duplicate week prevented?

The lookup reuses the existing record. A database constraint protects the employee and Monday pair even when requests overlap.

### 16. Why use a transaction?

It lets a failed creation attempt roll back. Django handles the insert attempt within get_or_create. The constraint still decides whether the row is unique.

### 17. Why does the code pause briefly?

SQLite may be busy with another writer. A short pause gives that writer time to finish. The code limits attempts so the loop ends.

---

## 29. Viva practice / access and evidence

### 18. What is the difference between authentication and authorization?

Authentication identifies the signed-in user. Authorization decides whether that user can open this page and which sheets are visible.

### 19. Why is hiding a link insufficient?

Someone can type the address directly. The view checks the employee role every time it handles a request.

### 20. What does the CSRF token do?

It lets Django check a submitted form against the browser's expected token. The employee role is checked separately.

### 21. What is template inheritance?

A child template fills named blocks in a parent. The new page inherits the existing workspace header, navigation and sign-out form.

### 22. What is the context?

It is a dictionary the view gives the template. For example, week_start supplies the Monday and sheet supplies the saved reference and hours.

### 23. What happens when Dev opens TS03?

Dev sees his own pending sheet with 7.00 hours and a read-only message. Loading it does not create a new draft.

### 24. Why test two workers at once?

Two requests might both see a missing week. The test verifies that both calls return the same saved row through separate database connections.

### 25. How do you demonstrate that earlier functionality still works?

Run all 90 tests, including the 76 earlier tests. Show the checks comparing TS01 and TS04 before and after loading. Explain that browser layout and the forced-ID exception are separate checks.

---

## 30. Stage completion checklist

### Evidence from code and automated checks

- [x] The employee dashboard links to the new route. Manager navigation stays separate.
- [x] The default date uses Colombo time. Monday, Sunday, month, year and leap-day cases have tests.
- [x] Invalid entries show errors. Browsing adjacent weeks preserves existing rows.
- [x] A valid POST retrieves or creates a sheet for the signed-in employee.
- [x] New drafts start at 0.00. Reopening a week preserves the saved primary key.
- [x] The existing records and non-draft statuses have regression checks.
- [x] CSRF, sign-out, sign-in and role checks run in the test suite.
- [x] Two concurrent helper calls returned one sheet in the automated test.
- [x] The complete run passed 90 tests. System and migration checks passed.
- [x] No Stage 03 schema change, new client script or suggestion generation is required.

### Outstanding checks and known limitation

- [ ] Record your real browser observations using section 25.
- [ ] Keep the rare generated-reference collision on the issue list. A deliberate collision across different weeks was not handled gracefully in the earlier isolated review. This guide does not change that code.

### A one-minute explanation in your own words

Ravi and Maya can choose the same Wednesday. The form checks their input. The view finds Monday, then uses the signed-in profile and that Monday to find the right sheet. A GET only looks. A valid POST can create a new draft. Defaults apply only to new rows, so Ravi keeps his two hours and Maya can start at zero. Django redirects each browser to its own view of Monday. The database prevents duplicate weekly sheets.

**Final exercise.** Open views.py at line 156. Follow the helper to line 107, the saved fields to models.py, the redirect back to the GET branch, and the result to my_timesheet.html. Explain each step without looking at the answer above.
