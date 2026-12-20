# PB04 study guide

**Smart Time and Leave Assistance** · PB04    /    Submit and lock a weekly timesheet

Development / Development team · v1.0 · 18 December 2026 · Developer verification   /   Independent QA pending

## Sanjay’s walkthrough of a weekly submission

> Follow one week from an editable draft to a manager’s pending list. At each step ask who supplied the facts, what changed in SQLite and what the next person can see.

### The business problem

An employee can change a draft while gathering work. A manager needs a stable total to review. If E01 could change 4.25 into 6.00 after sending, the manager and the employee might remember two different submissions. PB04 gives them a clear handover point.

| Person | What they need | How to tell it worked |
| --- | --- | --- |
| E01, the employee | Read what counts, correct mistakes before sending and know when the week is locked. | The review lists the recipient and total. After sending, the same total and a timestamp survive a fresh login. |
| M01, the manager | See pending work from direct reports. | The new 4.25 row appears once. It is separate from the sum for all employees. |
| E02 and M02 | Work with their own records and team. | A copied link to E01’s private week does not grant access. |
| Staff | Inspect records without rewriting history. | Even a staff account with admin access gets read-only timesheet controls. |

### How to study the feature

Read the first four pages with the application open. Then follow the numbered source extracts. In VS Code, open the named file and use Ctrl+G to jump to the first line. Code was extracted from application commit 08a996e. A long line may wrap on paper. The Markdown copy keeps the original line breaks.

The final sections give you five defect demonstrations, ways to reproduce the checks safely, the Git history, exercises and 32 questions to practise aloud. Use the editable sequence diagram to explain the order of calls.

> A send means Pending review. This feature has no approval, return, reopening or leave action. The study examples use isolated test data.

[Open the diagram](../02-Design/Sequence-Diagram.pdf) · [Start the disposable demonstration](../04-Testing/QA-Handover/Test-Environment-Setup.md) · [Test references](../01-Requirements/Requirements-Traceability.md)

## 01   /   Demonstrate both acceptance criteria

Start the temporary server in QA-Handover/Test-Environment-Setup.md. Use separate browser profiles for E01 and M01 so the sessions cannot replace each other. A new demo contains four sample sheets. Your normal development database already contains other weeks.

| Step | Action in the isolated demo | What to point out |
| --- | --- | --- |
| 1 | Sign in as M01. Record the starting list. | TS01 and TS02 give 6.00 + 4.00 = 10.00. |
| 2 | As E01 open My Timesheet. Choose 7 December 2026 and Load Week. | The week runs through Sunday 13 December. The empty draft cannot be sent. |
| 3 | Confirm the 0.50 MT01 meeting. Change Monday JT01 from 3.00 to 2.50. Save that decision. Reject JT02. | Confirmed work totals 3.00. Leave Friday JT01 undecided. Dates distinguish the two JT01 suggestions. |
| 4 | Choose Add work. Enter Portal, 8 December, 1.25 hours. Save. | Opening 0.00 + confirmed 3.00 + manual 1.25 gives 4.25. This means four hours and fifteen minutes. |
| 5 | Choose Review and send. Read M01, the daily rows and the warnings. | 40.00 planned minus 4.25 gives a 35.75 shortfall. Wednesday’s 9 versus 8 warning concerns workload. Suggestions do not raise the recorded total. |
| 6 | Go back, open the review in two tabs and choose Send for review once. Try the other tab. | See Pending review and a timestamp. The second send adds no row. Reload, log out and return. Edit controls stay unavailable. |
| 7 | Refresh M01. Open E01’s new record. | Three pending rows total 14.25. This one is 4.25. M02 cannot open its private detail. E02 cannot change E01’s work. |
| 8 | Optional. As E01 send the week of 23 November, TS04. | Its 2.00 opening hours have no assigned day. M01 now totals 16.25. Starting with TS04 alone would have given 12.00. |

> After 13 December the demo has 11 suggestions before these decisions and eight afterwards. Earlier test clocks produce different counts. Record the date. Compare the confirmed hours first.

## 02   /   Why the layers fit together

A request is a message from a browser to a server. A response can contain HTML, a redirect or an error. Django connects these messages to Python functions. The database holds values after a browser closes.

| Layer | Job in the E01 example | Where to read |
| --- | --- | --- |
| Browser | Asks for a review using GET. Sends a confirmation using POST. | templates/portal/send_week.html |
| Router | Captures a public sheet reference from the address and chooses a view. | urls.py |
| View | Checks the role and method. Supplies page data or calls the service. Converts outcomes to messages. | views.py |
| Policy | Limits the database query by the active user and relationship. | permissions.py |
| Service | Calculates the total, warnings and signed version. Changes state and creates evidence together. | entries.py and submission.py |
| Model | Describes columns, relationships and checks on ordinary saves. | models.py and admin.py |
| Storage | Rejects prohibited writes, including writes that skip Python validation. | migrations/0007 and 0008 |
| Next request | Rebuilds the employee page or manager list from saved rows. | views.py and the templates |

### Read the relationships in plain English

An employee profile links the login to a manager and many weeks. One employee can have one sheet for a given Monday. A public reference such as TS04 identifies the week in a URL. A separate numeric primary key links related rows inside SQLite.

Each week can have several activities and manual entries. A send creates a TimesheetSubmission pointing to the week and the login that sent it. An older imported pending sheet can have a single LegacyPendingSheet marker. The marker says that historical evidence was unavailable.

> An ORM is an object-relational mapper. It turns calls such as filter into SQL queries and returns objects you can use in Python. QuerySets describe the rows you want. Evaluation reads them.

## 03   /   Find the code in the repository

All paths in this table start in portal/. “Existing” means the feature calls an earlier component without needing a PB04 change to that file.

| Change | Path or related paths | Responsibility |
| --- | --- | --- |
| Modified | models.py and admin.py | State, evidence, validation and read-only staff access. |
| Modified | urls.py and views.py | Routing, review display, feedback and read-only week data. |
| New | submission.py | Business decisions, signature, transaction and result. |
| Modified | templates/portal/my_timesheet.html and timesheet_detail.html | Entry to review, status, recorded hours and sent information. |
| New | templates/portal/send_week.html and sent_time.html | Review, confirmation form and reusable timestamp. |
| Modified | static/portal/portal.css | Review components and small-screen navigation. |
| New in PB04 | migrations/0007_pb04_submission.py | Evidence table and first update guard. It was already applied at the start of corrections. |
| New correction | migrations/0008_protect_submissions.py | Preflight checks, legacy markers and six additional guards. |
| Modified | management/commands/check_records.py and load_demo_data.py | Read-only diagnosis and correctly labelled imported fixtures. |
| New in PB04 | test_pb04_submission.py and test_pb04_protection.py | 24 original methods and 28 new cases. Two fixture expectations needed compatibility changes. |
| Existing | entries.py, permissions.py and forms.py | Totals, account visibility and the earlier data-entry forms. |

### What counts as a form here?

Earlier forms validate typed work such as hours. The final confirmation is a small HTML form. It sends a CSRF token and a version. There is no editable total, manager, employee or status field. Django checks the request, then the service reloads the facts. A separate ModelForm for the send would have no user-editable business values to collect.

> The next pages quote working code. Trace what each line contributes. The real file includes surrounding branches and imports.

## Source 01   /   Use the URL to choose a view

### portal/urls.py   ·   lines 19–22

Keep addresses in one place. The angle brackets stand for a value taken from the incoming URL.

~~~python
    path(
        "employee/my-timesheet/<str:reference>/send/",
        views.send_for_review, name="send_week",
    ),
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 19 | path registers a pattern in the list of routes. |
| 20 | The str converter captures the reference up to the next slash. |
| 21 | Django calls send_for_review. A named route lets templates build the same URL. |
| 22 | The closing parenthesis finishes this route. The comma separates it from the next one. |

**Input** — An employee requests the address ending in /employee/my-timesheet/TS04/send/.

**Processing and output** — The URL resolver passes reference as the string TS04 to the view, alongside the HTTP request.

**Example and connection** — The form in send_week.html asks Django for portal:send_week. The name is stable even if the path changes.

> If removed — Links that use this name can raise NoReverseMatch. A URL match by itself never proves ownership.

## Source 02   /   Describe one weekly record

### portal/models.py   ·   lines 52–62

Model fields describe the values Django reads and writes. Other model constraints enforce the week and its ownership.

~~~python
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
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 52 | class defines a new type. models.Model supplies Django persistence. |
| 53 | CharField stores a text reference. unique disallows a second identical reference. |
| 54 | A ForeignKey connects a week to one employee profile. |
| 55 | PROTECT prevents removing a referenced profile. related_name names the reverse lookup. |
| 56 | This line closes the field definition. |
| 57 | DateField represents a date. This hint describes the expected start day. |
| 58 | DecimalField declares a fixed-precision weekly amount. |
| 59 | max_digits limits the total number of digits. |
| 60 | decimal_places reserves two digits for fractions of an hour. |
| 61 | Validators check the allowed range from zero to 168 hours. |
| 62 | This line ends the total field. |

**Input** — An employee profile, Monday, public reference and recorded amount.

**Processing and output** — The ORM maps an object to a timesheet row. A related entry can refer to its primary key.

**Example and connection** — For TS04, total_hours starts at 2.00. The next field in this file, opening_hours, explains where that total came from.

> If removed — The review would lose the stable owner, week or total needed for a reliable lookup. Help text alone cannot enforce a Monday.

## Source 03   /   Select only visible weeks

### portal/permissions.py   ·   lines 10–18

Authentication establishes the account. Authorisation determines what the account may see. Lines 7–8 already reject anonymous and inactive accounts.

~~~python
    role = portal_role(user)
    if role == "employee":
        return Timesheet.objects.filter(employee=user.employeeprofile)
    if role == "manager":
        return Timesheet.objects.filter(
            employee__manager=user.managerprofile,
            status=TimesheetStatus.PENDING,
        )
    return Timesheet.objects.none()
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 10 | Call the role helper for the active account. |
| 11 | Compare the role to the employee label. |
| 12 | Return only rows whose employee equals this login’s profile. |
| 13 | Take the manager branch for a manager profile. |
| 14 | Start a query restricted by two conditions. |
| 15 | A double underscore follows a relation from the sheet to its employee’s manager. |
| 16 | The status must also be Pending review. |
| 17 | Close the query. Both conditions must hold. |
| 18 | Return an empty QuerySet when no role applies. |

**Input** — The authenticated user from the Django session.

**Processing and output** — The function returns a restricted QuerySet. A view can further narrow it to a single reference.

**Example and connection** — When M02 follows a link to E01’s submitted sheet, the sheet is outside this set. The detail view denies access.

> If removed — A detail page that trusted only an address could disclose another team’s working hours.

## Source 04   /   Work out the real total

### portal/entries.py   ·   lines 22–28

Count confirmed final values. A suggestion can be rejected, unconfirmed or edited before confirmation.

~~~python
def hours_breakdown(sheet):
    """Compare the stored weekly total with the records that support it. Read-only."""
    confirmed = sheet.suggestions.filter(confirmation_status=ConfirmationStatus.CONFIRMED)
    # Sum separately to avoid multiplying contributions in a join.
    confirmed_hours = sum(confirmed.values_list("final_hours", flat=True), Decimal("0.00"))
    manual_hours = sum(sheet.manual_entries.values_list("hours", flat=True), Decimal("0.00"))
    calculated = sheet.opening_hours + confirmed_hours + manual_hours
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 22 | def starts a function with one argument. |
| 23 | The docstring describes its read-only purpose. |
| 24 | Follow the suggestions relation and select confirmed decisions. |
| 25 | The comment explains why the two groups are added separately. |
| 26 | flat returns just final amounts. A Decimal starting value handles an empty list. |
| 27 | Read the manual amounts separately and add them in decimal arithmetic. |
| 28 | Add earlier imported work once to the two new contributions. |

**Input** — One sheet and the records related to it.

**Processing and output** — The next lines return a dictionary containing the components, calculated total, stored value and whether they agree.

**Example and connection** — The review in submission.py gets 0.00 + (0.50 + 2.50) + 1.25. A join across two suggestions and two manual rows could count both groups twice.

> If removed — The application would have to trust the stored total or risk counting undecided suggestions.

## Source 05   /   Tell a warning from a refusal

### portal/submission.py   ·   lines 53–59

Give the employee the most relevant reason first. Warnings are assembled separately in submission_review.

~~~python
def send_problems(calculated, stored):
    """Reasons the week cannot be sent. An empty list means it can be sent."""
    if calculated != stored:
        return [TOTAL_DIFFERS]
    if calculated == 0:
        return [EMPTY_WEEK]
    return []
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 53 | The two parameters are the reconstructed amount and the stored amount. |
| 54 | The docstring says an empty list indicates success. |
| 55 | The inequality operator compares the two values. |
| 56 | Return immediately with one mismatch message. |
| 57 | Only a consistent amount reaches the zero test. |
| 58 | A zero amount produces the empty-week message. |
| 59 | An empty Python list is false in a condition. |

**Input** — The two totals returned by hours_breakdown in entries.py.

**Processing and output** — The caller receives a list of blocking problems. Both GET and POST apply these checks.

**Example and connection** — 4.25 against 4.25 passes even with a 40-hour schedule. A stored 4.25 with 3.00 of supporting work is refused.

> If removed — An empty or inconsistent week might appear eligible. Hiding the submit button alone would leave a direct POST unchecked.

## Source 06   /   Open the review safely

### portal/views.py   ·   lines 568–579

Read the facts for the page and its signature within the same SQLite transaction. GET must leave the work unchanged.

~~~python
@transaction.atomic
def review_page(request, reference):
    # The displayed values and the signed version must use the same SQLite snapshot.
    sheet = visible_timesheets(request.user).select_related("employee__manager__user").filter(
        timesheet_id=reference,
    ).first()
    if sheet is None:
        return send_denied(request)
    if sheet.status != TimesheetStatus.DRAFT:
        messages.info(request, locked_message(sheet))
        return redirect(week_link(sheet.week_start))
    review = submission_review(sheet)
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 568 | The @ decorator runs this view inside an atomic database block. |
| 569 | The view receives a request and the reference from urls.py. |
| 570 | The comment explains why display and signature must agree. |
| 571 | Start with visible weeks and fetch the employee, manager and user together. |
| 572 | Filter on the public reference supplied in the URL. |
| 573 | first returns one matching object or None. |
| 574 | is None asks whether there was no accessible sheet. |
| 575 | Return the denial response immediately. |
| 576 | A different status means this is no longer an editable draft. |
| 577 | Put a status message in Django’s message queue. |
| 578 | Send the browser back to that week. |
| 579 | Calculate the components, problems and warnings. |

**Input** — The authenticated request for a draft.

**Processing and output** — The following lines render the template with the review and version. A missing or locked sheet takes a different path.

**Example and connection** — If a second tab sends first, this view redirects to the locked week when reopened. The service checks again on POST.

> If removed — A page assembled from several changing reads could show one recipient and sign another.

## Source 07   /   Bind the week and recipient

### portal/submission.py   ·   lines 126–134

A version is a compact signature of what the employee reviewed. It helps the server detect a changed page without storing a copy of the form.

~~~python
def review_version(sheet, review):
    """Sign everything the summary shows, so a week that changed later is not sent."""
    employee = sheet.employee
    manager = employee.manager
    facts = (
        sheet.pk, sheet.timesheet_id, sheet.week_start, sheet.status,
        employee.pk, employee.employee_id, employee.user_id,
        manager.pk, manager.manager_id, manager.user_id, manager.user.get_full_name(),
        sheet.total_hours, sheet.opening_hours,
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 126 | Take the database sheet and the calculated summary. |
| 127 | The docstring states the purpose of signing. |
| 128 | Follow the relationship to the employee. |
| 129 | Read the current manager profile. |
| 130 | Open an ordered tuple of facts. |
| 131 | Include the primary key, public reference, week and status. |
| 132 | Include the profile key, employee code and account key. |
| 133 | Include the manager key, code, account and displayed full name. |
| 134 | Include both recorded and opening amounts. |

**Input** — An employee’s current draft from review_page and its review dictionary.

**Processing and output** — These lines build the start of a tuple, an ordered collection. The next source extract completes the tuple and returns the signature.

**Example and connection** — If the company moves E01 from M01 to M02 before confirmation, this tuple changes even if the total stays 4.25.

> If removed — A confirmation could silently go to somebody other than the manager displayed on the original page.

## Source 08   /   Finish the signed version

### portal/submission.py   ·   lines 135–147

Make the comparison sensitive to a changed breakdown even when the numeric total is identical. A signature does not encrypt data.

~~~python
        tuple(sheet.suggestions.order_by("pk").values_list(
            "pk", "activity_date", "source_type", "source_reference_id", "activity_name",
            "project_name", "confirmation_status", "suggested_hours", "final_hours",
            "final_project_name", "warning_message",
        )),
        tuple(sheet.manual_entries.order_by("pk").values_list(
            "pk", "activity_date", "project_name", "hours",
        )),
        tuple(day["capacity"] for day in review["days"]),
        tuple(review["problems"]),
        tuple(warning["text"] for warning in review["warnings"]),
    )
    return signing.Signer(salt="portal.submission").signature(repr(facts))
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 135 | Order suggestions by primary key. values_list returns selected columns. |
| 136 | Record each activity’s identity, source, day and label. |
| 137 | Include its project, decision, suggestion and final value. |
| 138 | Include the final project and warning message. |
| 139 | Finish the query and turn the results into a tuple. |
| 140 | Order the manual entries in a predictable way. |
| 141 | Include identity, date, project and hours for every manual entry. |
| 142 | Close the manual tuple. |
| 143 | A generator expression reads the capacity of each day. |
| 144 | Include all refusal messages. |
| 145 | Include warning text in display order. |
| 146 | Finish the outer tuple begun on line 130. |
| 147 | repr converts these facts to text. Signer uses a secret and a purpose-specific salt to compute a signature. |

**Input** — The tuple begun on the preceding page, plus dated work and the calculated review.

**Processing and output** — The template gets a signature string. On POST the service computes the signature again and compares the two strings.

**Example and connection** — Changing a project while keeping 1.25 hours still changes the signed input. Sorting avoids a mismatch caused by an arbitrary row order.

> If removed — A stale review might pass despite a schedule change, a different suggestion decision or a revised manual entry.

## Source 09   /   Read the confirmation form

### portal/templates/portal/send_week.html   ·   lines 74–79

The employee chooses whether to send. The form carries the review version and the browser’s CSRF protection.

~~~html
        <form method="post" class="work-save" action="{% url 'portal:send_week' sheet.timesheet_id %}">
            {% csrf_token %}
            <input type="hidden" name="version" value="{{ version }}">
            <button class="primary" type="submit">Send for review</button>
            <a href="{{ week_url }}">Back to the week</a>
        </form>
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 74 | The form posts to the named route with this sheet’s public reference. |
| 75 | Django renders a cross-site request forgery token for the POST. |
| 76 | The hidden field sends the signed version. Hidden inputs can still be edited by a browser user. |
| 77 | A submit button sends the form, including by keyboard. |
| 78 | An ordinary link returns to the week without posting. |
| 79 | The closing tag ends the form. |

**Input** — Template context from views.py, including sheet, version and week_url.

**Processing and output** — The browser sends form fields. Django’s CSRF middleware checks the token. The service separately checks account, state and version.

**Example and connection** — Removing the token produces a 403 in the enforced-CSRF test. An old version reaches the service but cannot send a changed week.

> If removed — Without the form there is no normal confirmation path. A CSRF token and a signed review solve different problems.

## Source 10   /   Handle an incoming request

### portal/views.py   ·   lines 528–539

Use the view for HTTP concerns. The service is responsible for deciding what can be saved.

~~~python
@role_required("employee")
@require_http_methods(["GET", "POST"])
def send_for_review(request, reference):
    """GET shows what will be sent and any warnings. POST sends it, once."""
    review_path = reverse("portal:send_week", args=[reference])
    if request.method == "POST":
        # SQLite has no row locks. Retry the whole transaction with fresh reads.
        for attempt in range(SEND_ATTEMPTS):
            try:
                sheet, outcome, message = send_week(request.user, reference, request.POST.get("version", ""))
            except PermissionDenied:
                return send_denied(request)
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 528 | The first decorator requires an employee role. |
| 529 | The next decorator permits only GET and POST. |
| 530 | Django passes the request and the captured reference. |
| 531 | The docstring separates reading from changing state. |
| 532 | reverse constructs an address using the named route. |
| 533 | Check for the write method. |
| 534 | SQLite needs a fresh attempt after a temporary lock. |
| 535 | range provides attempt numbers starting at zero. |
| 536 | try starts code whose expected errors can be handled. |
| 537 | Unpack the three service results. get uses an empty string if the version is missing. |
| 538 | Catch the specific access exception. |
| 539 | Return a standard denial response. |

**Input** — The session user, public reference and form version.

**Processing and output** — GET reaches review_page below this block. POST calls send_week. Outcomes become a redirect with helpful feedback.

**Example and connection** — Posting a fabricated total has no effect. None of the parameters passed to the service is an amount supplied by the browser.

> If removed — An unguarded endpoint might allow an unsupported method or leave the browser with no response after a refused request.

## Source 11   /   Begin the transaction

### portal/submission.py   ·   lines 180–188

Atomic means all the operations in this block succeed together or the database undoes the incomplete work.

~~~python
    committing = False
    try:
        with transaction.atomic():
            sheet = (visible_timesheets(user).select_for_update()
                     .select_related("employee__manager__user").filter(timesheet_id=reference).first())
            if sheet is None or sheet.employee.user_id != user.pk:
                raise PermissionDenied
            if sheet.status != TimesheetStatus.DRAFT:
                return sheet, "locked", locked_message(sheet)
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 180 | Track whether both writes have completed inside the block. |
| 181 | try will distinguish programming errors from expected database problems. |
| 182 | with opens a transaction and arranges commit or rollback on exit. |
| 183 | Read visible sheets. select_for_update requests row locking where supported. |
| 184 | Fetch related accounts and narrow the result to the requested sheet. |
| 185 | Short-circuit or avoids reading attributes on a missing sheet. Compare the user keys. |
| 186 | raise stops the operation with a permission exception. |
| 187 | Check the latest saved status again. |
| 188 | Return an informational outcome instead of writing again. |

**Input** — The user, reference and previously signed version supplied by the view.

**Processing and output** — The service either rejects access, returns a locked outcome or continues with an owned draft.

**Example and connection** — Two tabs can start with the same page. SQLite does not provide a row lock for select_for_update. A conditional update, transaction and retries cover that limitation.

> If removed — Two separate committed writes could leave a pending row without evidence if the second write failed.

## Source 12   /   Recheck before changing state

### portal/submission.py   ·   lines 189–199

Trust the freshly calculated database values. Check the version immediately before the write.

~~~python
            review = submission_review(sheet)
            if review["problems"]:
                return sheet, "refused", " ".join(review["problems"])
            if version != review_version(sheet, review):
                return sheet, "changed", WEEK_CHANGED
            now = timezone.now()
            total = review["hours"]["calculated"]
            if not lock_week(sheet, total, now):
                return sheet, "changed", WEEK_CHANGED
            record_submission(sheet, user, total, now)
            committing = True
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 189 | Recalculate the current review. |
| 190 | A non-empty list of problems means sending must stop. |
| 191 | Join the reasons into a readable response. |
| 192 | Compare the posted signature with a fresh one. |
| 193 | Return changed if any material fact differs. |
| 194 | Read one timezone-aware instant for both records. |
| 195 | Take the calculated amount from the new summary. |
| 196 | Try the conditional update. A false result means the row no longer qualifies. |
| 197 | Return without recording a submission if the condition failed. |
| 198 | Create the event using the same amount and instant. |
| 199 | Mark that execution has reached the commit boundary. |

**Input** — An owned draft, a version and a fresh review from the current transaction.

**Processing and output** — On a valid send the parent and event change together. Refused and changed outcomes request a new review.

**Example and connection** — With TS04 moved to another Monday, the old version fails before lock_week runs. T23–T28 cover stale and competing requests.

> If removed — The application could accept a valid old signature for facts the employee never saw.

## Source 13   /   Win a competing submission once

### portal/submission.py   ·   lines 160–164

Make a condition part of the write itself. A check performed only in an earlier Python statement can become outdated.

~~~python
def lock_week(sheet, total, when):
    """Draft to Pending review, but only if the row is still the draft that was checked."""
    return Timesheet.objects.filter(
        pk=sheet.pk, status=TimesheetStatus.DRAFT, total_hours=total,
    ).update(status=TimesheetStatus.PENDING, updated_at=when) == 1
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 160 | Define the operation with a row, checked amount and shared time. |
| 161 | Describe the permitted state transition. |
| 162 | Start a QuerySet covering only matching sheets. |
| 163 | Require the same key, Draft status and checked total. |
| 164 | Execute one SQL update. Compare the number of matched rows to one. |

**Input** — An eligible draft carrying 4.25 and the current time.

**Processing and output** — One changed row gives True. No matching row gives False. The caller writes evidence only after success.

**Example and connection** — If a competing request has already sent the week, the status no longer matches. A temporary SQLite lock causes a fresh attempt in views.py.

> If removed — Two requests could both act on their earlier read. The evidence guard is additional protection against duplication.

## Source 14   /   Store the evidence

### portal/models.py   ·   lines 375–382

TimesheetSubmission stores the facts of the send. Its primary key identifies the event. The sheet and user references answer which week and who.

~~~python
    timesheet = models.ForeignKey(Timesheet, on_delete=models.PROTECT, related_name="submissions")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="timesheet_submissions",
    )
    submitted_at = models.DateTimeField()
    total_hours = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(168)],
    )
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 375 | ForeignKey links the event to the sheet. PROTECT blocks removal of a referenced sheet through Django. |
| 376 | Begin a separate relation for the person who sent it. |
| 377 | Use the configured user model. Protect that account too. |
| 378 | Finish the user reference. |
| 379 | Store the event’s date and time. |
| 380 | Describe the amount captured at the instant of submission. |
| 381 | Use two decimal places and validators for the weekly range. |
| 382 | End the amount definition. |

**Input** — The record_submission helper in submission.py passes the sheet, session user, one timestamp and calculated amount.

**Processing and output** — The ORM attempts an insert. Model validation and SQLite check the links and reject inconsistent data.

**Example and connection** — E01’s event must have 4.25 and the same instant as the state change. The sent_time.html template uses the saved evidence for display.

> If removed — A pending label alone would not prove who sent the week or what total was sent. The current feature permits only one send cycle.

## Source 15   /   Reject an ordinary change

### portal/models.py   ·   lines 95–99

Prevent ordinary Django saves from changing the parent after submission. The save method below calls full_clean before delegating to Django.

~~~python
    def clean(self):
        super().clean()
        # The SQLite guards also cover writes that bypass model validation.
        if self.pk and TimesheetSubmission.objects.filter(timesheet_id=self.pk).exists():
            raise ValidationError("A submitted week is read-only.")
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 95 | clean is Django’s hook for model-level validation. |
| 96 | Call the parent implementation via super. |
| 97 | The comment points to the independent storage checks. |
| 98 | An existing key and at least one linked event identify protected work. exists asks only whether a match exists. |
| 99 | Raise a validation error before saving. |

**Input** — An existing Timesheet instance passed to save.

**Processing and output** — For a sent week, validation stops the save. For an unsent draft, normal validations still apply. New imports initialise opening_hours once.

**Example and connection** — Changing TS04 to 3.00 after submitting 2.00 now fails. QuerySet.update skips save, which is why the next page matters.

> If removed — Ordinary code would lose the early, understandable error and have to depend on a database exception.

## Source 16   /   Add guards without rewriting 0007

### portal/migrations/0008_protect_submissions.py   ·   lines 80–84

Migration 0007 created the event table and prevented event updates. Migration 0008 depends on it and adds more protection. A trigger runs when SQLite receives a matching write.

~~~python
        migrations.RunPython(verify_and_mark_legacy, migrations.RunPython.noop),
        guard("pb04_sheet_update", "UPDATE", "portal_timesheet", HAS_EVENT,
              "A submitted week is read-only"),
        guard("pb04_sheet_delete", "DELETE", "portal_timesheet", HAS_EVENT,
              "A submitted week cannot be removed"),
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 80 | Run a data check and mark known imports. The reverse action here does nothing because the marker table is removed on reversal. |
| 81 | Install an UPDATE guard on the weekly table when an event exists. |
| 82 | Set the refusal message for the update. |
| 83 | Install a DELETE guard under the same condition. |
| 84 | Set a separate refusal message for deletion. |

**Input** — Existing rows and the schema at migration 0007. The earlier CreateModel operation in 0008 creates the marker table.

**Processing and output** — The preflight rejects inconsistent evidence. Three imported pending rows receive markers. Parent changes and deletes are refused for actual sends.

**Example and connection** — TS01–TS03 have no invented sender or time. A separate replacement guard catches SQLite inserts that would replace an existing protected key. Another guard protects the sender account link.

> If removed — Bulk or direct writes could bypass Python validation. Always rehearse rollback on a disposable copy. Never edit an applied migration.

## Source 17   /   Guard the history at storage level

### portal/migrations/0008_protect_submissions.py   ·   lines 97–106

Append-only means a valid new event can be added, while previously recorded evidence cannot be changed or removed.

~~~python
        guard("pb04_submission_delete", "DELETE", "portal_timesheetsubmission",
              "1", "Submission history cannot be removed"),
        # PB04 has only one pending cycle. A future return/resend migration
        # can scope this guard to the current cycle without dropping history.
        guard("pb04_submission_insert", "INSERT", "portal_timesheetsubmission", f"""
            NOT EXISTS ({MATCHING_WEEK})
            OR EXISTS (SELECT 1 FROM portal_legacypendingsheet WHERE timesheet_id = NEW.timesheet_id)
            OR EXISTS (SELECT 1 FROM portal_timesheetsubmission
                       WHERE timesheet_id = NEW.timesheet_id OR id = NEW.id)
        """, "Submission must match one new pending week"),
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 97 | Register a DELETE trigger on the event table. |
| 98 | The condition 1 is always true. Refuse every removal. |
| 99 | This comment records the present single cycle. |
| 100 | A future authorised design could check one cycle at a time. |
| 101 | Start a guard on event insertion. The f-string embeds a fixed SQL condition. |
| 102 | Reject an event unless its new values match an eligible pending week. |
| 103 | Reject an event for a marked legacy week. |
| 104 | Check whether the evidence table already has a conflicting row. |
| 105 | Match an existing event for this week or an existing event key. |
| 106 | Set the database error message when a condition holds. |

**Input** — SQLite exposes the proposed row as NEW. MATCHING_WEEK checks owner, state, timestamp, amount and supporting work.

**Processing and output** — A valid first event passes. A draft event, mismatched employee, changed total or duplicate aborts the write.

**Example and connection** — bulk_create can skip model validation. This trigger still sees its insert. The existing 0007 guard also refuses updates.

> If removed — Deleting the evidence would undermine both the audit record and the rule that recognises a submitted parent.

## Source 18   /   Tell rollback from uncertainty

### portal/submission.py   ·   lines 200–209

If acknowledgement fails at commit time, a caller may be unable to tell which changes survived. The application should avoid a false failure message.

~~~python
    except ProgrammingError:
        raise
    except DatabaseError as error:
        if committing:
            raise SubmissionUncertain(sheet.week_start) from error
        raise
    # Both writes succeeded. A further read could fail after a successful commit.
    sheet.status = TimesheetStatus.PENDING
    sheet.updated_at = now
    return sheet, "sent", f"{sheet.timesheet_id} was sent to your manager for review."
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 200 | Catch a programming error first because it is also a database error. |
| 201 | Re-raise it so a developer sees the defect. |
| 202 | Catch other database errors and give the object a local name. |
| 203 | Check whether both writes had already run. |
| 204 | Raise a distinct exception with the week date. from retains the original cause. |
| 205 | Otherwise let the view handle the failure after rollback. |
| 206 | The comment explains why the code avoids a fresh query. |
| 207 | Update the in-memory sheet to reflect the committed status. |
| 208 | Reuse the saved timestamp on that object. |
| 209 | Return the object, outcome label and a message. |

**Input** — A transaction that completed, rolled back or raised an exception at the commit boundary.

**Processing and output** — Normal success returns without another read. An uncertain result tells the view to send the user back to the week.

**Example and connection** — T18–T22 simulate failures. If a connection drops at commit, open the week to see whether it is still Draft before resending.

> If removed — A refresh error after a successful commit could make a saved submission look lost.

## Source 19   /   Recover from a busy database

### portal/views.py   ·   lines 542–554

Avoid retrying a write whose outcome may already be successful. Only the known lock condition can retry.

~~~python
            except SubmissionUncertain as error:
                logger.warning("PB04 commit outcome unknown. Check the saved week before retrying.")
                messages.warning(request, SEND_UNCERTAIN)
                return redirect(week_link(error.week_start))
            except (ValidationError, DatabaseError) as error:
                locked = isinstance(error, OperationalError) and "locked" in str(error).lower()
                if locked and attempt + 1 < SEND_ATTEMPTS:
                    sleep(uniform(0.025, 0.075) * (attempt + 1))
                    continue
                # Log the stage and exception type only. The error text can contain private data.
                logger.warning("PB04 rolled back after %d attempt(s) (%s)", attempt + 1, type(error).__name__)
                messages.error(request, SEND_BUSY if locked else SEND_FAILED)
                return redirect(review_path)
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 542 | Handle a possible commit separately from retryable failures. |
| 543 | Record a warning without user data or the review version. |
| 544 | Queue a neutral instruction for the employee. |
| 545 | Return to the saved week to check the result. |
| 546 | Catch expected validation or database errors from a failed attempt. |
| 547 | Limit retries to an OperationalError describing a lock. |
| 548 | Check that the next attempt is within the limit. |
| 549 | Pause briefly. Random variation reduces simultaneous retries. |
| 550 | continue restarts the loop and the entire transaction. |
| 551 | The comment documents why technical details are limited. |
| 552 | Log only the count and exception type. |
| 553 | Choose either the busy message or the failure message. |
| 554 | Redirect to the review after a known failure. |

**Input** — An exception from the service.

**Processing and output** — At most six attempts run for a lock. Other known failures lead to feedback. Earlier programming errors propagate.

**Example and connection** — If a second tab wins, a fresh read sees the pending week. If every attempt stays busy, the user can return later.

> If removed — Blind retries could increase contention. Logging raw error text could expose private data.

## Source 20   /   Build the manager dashboard

### portal/views.py   ·   lines 89–94

The manager list is read from the same table the employee updated. No separate inbox copy needs synchronising.

~~~python
    # The table needs all visible rows. Reuse that one query for every summary.
    sheets = visible_timesheets(request.user).select_related("employee__user").order_by(
        "-week_start", "timesheet_id"
    )
    for sheet in sheets:
        sheet.week_end = sheet.week_start + timedelta(days=6)
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 89 | The comment sets out why one query is reused. |
| 90 | Filter by the current user. select_related loads the employee’s user with that query. |
| 91 | Sort by descending Monday and then by the text reference. |
| 92 | Finish the order_by call. |
| 93 | Iterate over the permitted rows. |
| 94 | Add six days to Monday to show Sunday on the page. |

**Input** — M01’s active session and the rows returned by permissions.py.

**Processing and output** — The next part of dashboard passes these rows and a summary to dashboard.html. Only current direct reports with Pending review qualify.

**Example and connection** — M01 sees 6.00, 4.00 and 4.25. The new row is present once after refresh. A later reporting-line change can move visibility to the new manager.

> If removed — If the view used all sheets, a manager could see drafts or another team’s hours. If the list never refreshed, a real send could appear missing.

## Source 21   /   Keep navigation readable

### portal/static/portal/portal.css   ·   lines 434–440

Make room for complete words on a phone-sized screen while leaving links usable by keyboard.

~~~css
/* Let links wrap at spaces, never inside a navigation word. */
.topbar nav a { overflow-wrap: normal; text-align: center; justify-content: center; }
@media (max-width: 560px) {
    .topbar nav { width: 100%; justify-content: space-between; }
    .topbar nav a { flex: 1 1 0; padding-inline: 3px; }
    .topbar nav svg { display: none; }
}
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 434 | CSS comments explain the intended wrapping rule. |
| 435 | Restore ordinary wrapping on links and centre the link contents. |
| 436 | Apply the enclosed rules at 560 CSS pixels or less. |
| 437 | Use the available row width and distribute free space. |
| 438 | Share the width evenly and reduce padding on both inline edges. |
| 439 | Remove the decorative SVG icons from this navigation. The text links remain. |
| 440 | End the media query. |

**Input** — The viewport width, top bar HTML and navigation labels.

**Processing and output** — At 375 pixels a two-word label can wrap at its space. Further rules below 360 pixels stack some controls.

**Example and connection** — Compare Evidence/before-review-375.png with after-review-375.png. Tab through the actual links. Narrow desktop emulation still needs real phone follow-up.

> If removed — Dashboard and Timesheet could break inside words and become harder to read.

## Source 22   /   Read a passing test critically

### portal/test_pb04_submission.py   ·   lines 118–126

Exercise the public submission behaviour in a disposable Django test database. The method follows arrange, act and assert.

~~~python
    def test_send_moves_the_draft_to_pending_review_once(self):
        self.e01_week()
        response = self.send()
        self.assertRedirects(response, self.week_url(), fetch_redirect_response=False)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (PENDING, Decimal("4.25")))
        record = self.sheet.submissions.get()
        self.assertEqual((record.submitted_by, record.submitted_at, record.total_hours),
                         (self.employee.user, CUTOFF, Decimal("4.25")))
~~~

| Line | What Python, Django or the browser does |
| --- | --- |
| 118 | A method starting with test_ is discovered by the test runner. |
| 119 | Arrange a known E01 draft. |
| 120 | Act by sending the form through the test helper. |
| 121 | Check the redirect destination without fetching the next page. |
| 122 | Read the persisted row again to avoid trusting an outdated Python object. |
| 123 | Assert both the state and the decimal amount. |
| 124 | get with no filter requires exactly one related event. |
| 125 | Compare the event’s sender, timestamp and amount as one tuple. |
| 126 | The expected tuple uses the fixture user, controlled clock and 4.25. |

**Input** — The test class supplies its isolated fixture and a reproducible time.

**Processing and output** — A passing assertion confirms the redirect, stored state and one matching event for this case.

**Example and connection** — refresh_from_db is useful for a test checking storage. The user-facing service avoids a fallible refresh after committing. Separate methods check double-clicks and concurrent attempts.

> If removed — An HTTP redirect could look successful even if no event was saved. A happy-path test alone cannot prove the lock works.

## Lab   /   Explain each correction

Use these examples only with the disposable fixtures or the Django test suite. Read the original observation first, then explain which line blocks it now.

| Defect | Before the correction | After the correction | Prove it |
| --- | --- | --- | --- |
| D01 High | TS04 went from 2.00 to 3.00 by save and to 7.00 by update. Resetting status reopened work. | Check model saves and use SQLite guards against updates, deletes, replacement and account changes. | T05 T07 T13 T14 T16 T17 |
| D02 High | Deleting a send left no evidence. Another employee’s 8.00 event and a draft bulk insert were accepted. | Verify event identity, time, status, components and uniqueness on insert. Block deletion and report discrepancies. Preserve 0007 update guard. | T01–T04 T06 T08–T12 T15 T50 |
| D03 Medium | After an M01 to M02 switch or a week change the old form still sent. | Sign owner, recipient, week and all material review fields. Read fresh values transactionally. | T23–T28 T43 T44 B04 B17 |
| D04 Medium | Simulated database errors gave 500 on rollback and after a successful write. | Remove the refresh. Bound lock retries, log categories, roll back failed writes and give neutral guidance when acknowledgement is lost. | T18–T22 T46 T48 B06 |
| D05 Low | At 375 px Dashboard, Timesheet and Projects broke inside words. | Allow breaks at spaces, reduce gaps, hide redundant icons at tight widths and retain keyboard links. | B03 and six matched widths |

### What the migration proves

The original thirteen application tables compared identically before and after the development upgrade. All 34 earlier triggers remained and six were added. Two disposable rehearsals exercised forward migration, reversal, a prior valid send and refusal of invalid evidence. Only the disposable copy went backwards.

The application prevents invalid sends through the supported service. A direct database write to an unsent draft can still create an unmarked pending row. The read-only check_records command reports this. It cannot safely invent evidence or determine who performed the write.

> Production configuration is a separate question. Seven deployment warnings remain under the development settings. The successful Django tests do not certify a public deployment.

## Lab   /   Diagnose a surprising result

From the project directory, activate the project virtual environment in PowerShell. Keep the application database separate from any experimental fixture.

| Command | What the result tells you |
| --- | --- |
| .\.venv\Scripts\Activate.ps1 | Use this project’s Python and Django dependencies. Check the interpreter if a module is missing. |
| python manage.py check | Look for configuration and model issues. |
| python manage.py makemigrations --check --dry-run | Find model changes that have no migration file. No file should be created. |
| python manage.py showmigrations portal | An X shows an applied migration. Check that 0007 and 0008 appear. |
| python manage.py migrate --check | A failure indicates unapplied migrations. This invocation does not apply them. |
| python manage.py test portal.test_pb04_protection | Run the 28 additional Django regression tests on an isolated database. |
| python manage.py test --verbosity 2 | Run the whole suite and identify individual failures and skips. |
| python manage.py check_records | Compare records and evidence. Record discrepancies and investigate without repairing data in place. |
| python manage.py check --deploy | Read environment warnings separately from functional failures. |

### Common development errors

| Symptom | First useful check |
| --- | --- |
| 403 after a form post | Verify the login, CSRF token, role and ownership. Never disable the middleware to make a form work. |
| The summary changed | Reload before confirming. Compare the Monday, recipient, project, schedule and activity decisions. |
| Recorded total is lower than expected | Check final decisions, date and opening balance. Suggested work can affect a warning without becoming recorded time. |
| Wrong manager total | Count the new row separately. Confirm the starting sample and the current reporting relationship. |
| Database is busy | Check the saved status first. Close long-running development transactions and re-open the week. Keep the database intact. |

## Lab   /   Test, review and publish responsibly

### How much evidence do we have?

The original tests covered PB01, PB02, PB03, PB11, earlier corrections and the first 24 submission tests. All 286 original methods still pass. The 28 new methods bring the total to 314. Four concurrency cases ran together in 15 extra rounds. Counting those repetitions as extra features would overstate the coverage.

Read the 21 automated Chrome observations separately. They exercised the actual rendered screens and user actions. M01–M25 in Manual-Testing.xlsx are human test identifiers. In a test-account column M01 refers to the manager. Keep results unfilled until a tester runs each case.

### Read the commit sequence

| Commit | What it preserves |
| --- | --- |
| 1fe2e22 | Main branch at inspection. |
| 2116eb2 | Earlier corrections, one commit beyond main. The feature starts here. |
| 1f3b1ae | The original PB04 implementation, including 0007. |
| 1e79498 | Parent and evidence protection, validation and migration 0008. |
| 08a996e | Stale review and database feedback fixes, responsive CSS and new tests. |
| Handover | Use git log -1 -- docs/PB04 to see the documentation commit. |

### From local branch to pull request

Use git status -sb to check the branch and working files. Use git diff --check and git diff --cached --check to spot whitespace problems. The index is the selected content for the next commit. A commit records local history. A push publishes it to another repository.

Review fix/pre-pb04-corrections first. While it is separate from main, a feature pull request can target that branch to show just PB04. Once the earlier changes land, inspect ancestry and the diff again before targeting main. Run the suite on the integrated candidate.

Obtain separate permission for publishing and opening a pull request. Wait for review, QA acceptance and explicit permission before merging. Keep MPMT-10 in Review/Testing while the team checks the work.

> A clean branch is a useful checkpoint. It says nothing about whether a human tester has accepted the behaviour.

## Viva   /   Business decisions

Cover the answer first. Explain it using E01 or TS04, then check your explanation.

### 01   What problem does PB04 solve?

It gives a manager stable recorded work to inspect and gives the employee a clear point at which editing ends.

### 02   What are the two acceptance outcomes?

The employee sees a locked pending week. The responsible manager sees that week once.

### 03   What does Pending review mean?

Submission succeeded. No decision about approval or return has been made.

### 04   How do you calculate 4.25?

Add 0.50 for MT01, 2.50 for Monday JT01 and 1.25 for Portal. The example starts with zero opening hours.

### 05   Why exclude Friday JT01?

It has its own activity date and remains unconfirmed. Monday’s choice does not confirm Friday.

### 06   What is an opening balance?

Recorded time imported before detailed entries existed. It contributes once to the week without inventing a day.

### 07   Why can a short week be sent?

The current business rule allows a positive, consistent amount and warns about the remaining planned hours.

### 08   How can there be a daily overload on a short week?

Daily planned workload and weekly recorded work answer different questions. A busy day may include suggestions still awaiting confirmation.

## Viva   /   Django requests

Cover the answer first. Explain it using E01 or TS04, then check your explanation.

### 09   Why use a named URL?

Templates and views can ask for the same route by name. A changed address then needs fewer changes.

### 10   How is GET different from POST here?

GET reads a summary. POST asks to perform the transition using a fresh check.

### 11   Where is the submission form class?

Confirmation uses an HTML form with CSRF and version fields. The existing typed work forms serve the editing stage.

### 12   How does a user obtain permission?

Django supplies a session identity. The portal checks the role and the sheet’s ownership or current reporting relationship.

### 13   Why check permissions in the service too?

A second caller could invoke the service directly. The service checks the owner before any write.

### 14   What does a QuerySet represent?

A database query that can be filtered and evaluated to retrieve matching rows.

### 15   What does select_related do?

It fetches single related objects with the main query, reducing additional reads.

### 16   What does a CSRF token protect?

It helps Django reject forged browser requests. The server must still check the user and the version.

## Viva   /   Database design

Cover the answer first. Explain it using E01 or TS04, then check your explanation.

### 17   Why use Decimal for hours?

Decimal values represent tenths and hundredths exactly in Python. Decimal hours still need conversion when explaining minutes.

### 18   What is a foreign key?

It links a child row to an existing parent key. An event links to a sheet and a user.

### 19   What is a one-to-one relationship here?

A particular imported week can have only one marker describing missing historical evidence.

### 20   Why does 0008 follow 0007?

0007 had already been applied. A new migration lets existing and fresh installations reach the same next schema.

### 21   Why is a model save check insufficient?

QuerySet.update, some bulk operations and direct SQL can skip it. A database guard also sees those writes.

### 22   Why check SQLite replacement separately?

A conflicting replacement can remove a row without invoking the ordinary delete guard. The insert guard detects that conflict.

### 23   Why keep a separate event?

It records the sender, send time and amount independently of the current display of the week.

### 24   Can you correct missing evidence by inventing a date?

No. Record the discrepancy, protect the data and obtain an authorised decision. Only known imports get markers.

## Viva   /   Risk and delivery

Cover the answer first. Explain it using E01 or TS04, then check your explanation.

### 25   Why sign the manager’s identity?

Reassignment between review and confirmation changes the recipient even if all hours stay unchanged.

### 26   Does a signature make something private?

No. It helps detect changed input. Access controls and careful handling protect private information.

### 27   What does atomic guarantee here?

A failure before commit rolls back both the state transition and the event creation together.

### 28   How does SQLite handle two simultaneous sends?

The conditional update, transaction, fresh retry after a lock and duplicate guard allow one successful send. SQLite has no per-row select_for_update lock.

### 29   What if the network fails at commit?

Check the saved week before trying again. A lost response alone cannot prove that the write failed.

### 30   Why repeat concurrency tests?

Thread timing can vary. Several successful rounds increase confidence but cannot prove every possible scheduling order.

### 31   How do you show mobile evidence?

Compare paired widths, inspect complete words and target positions, then test keyboard behaviour and a physical phone separately.

### 32   When can the story be marked Done?

Only after the team’s Definition of Done is met, including the required review, human acceptance and authorised integration.

## Practice   /   Show what you understand

Use a fresh disposable demo for each exercise that changes a record. Keep your working database and the master manual workbook untouched.

| Exercise | Your task | Check your answer |
| --- | --- | --- |
| A · Predict | Change Monday JT01 to 2.00 instead of 2.50. Keep the other demonstration entries. | The week is 3.75. The gap is 36.25. M01’s combined hours become 13.75 after the send. |
| B · Trace | Draw a request with a valid CSRF token but an outdated recipient. | The request reaches the service, the signature changes, no event is created and the user must review again. |
| C · Diagnose | Imagine a pending row with a 3.00 total but a 2.00 event. Identify three places to inspect. | Read the hours breakdown, parent guard and event diagnostics. Do not edit the record to make the report pass. |
| D · Explain | Open two reviews before sending. Send from the first and then the second. | Only one event survives. Explain why a hidden button alone could never provide that guarantee. |
| E · Compare | Look at the 375 pixel captures and navigate by keyboard. | Identify the complete labels and explain why hiding a decorative icon leaves the action available. |
| F · Audit | Compare git log --oneline 2116eb2..HEAD with git diff --stat 2116eb2..HEAD. | The log describes the sequence of decisions. The diff shows their combined effect on files. |

### Final knowledge checklist

•  I can trace one GET and one POST from the browser to SQLite and back.

•  I can compute recorded, scheduled and manager totals without mixing them up.

•  I can explain ownership, warnings, signatures and the two storage writes.

•  I can show how each of the five defects was reproduced and retested.

•  I can explain the purpose of both migrations and the three legacy markers.

•  I can separate automated evidence from independent QA and publication decisions.

> Finish by showing the saved week and the manager’s row side by side. Explain why the two amounts agree even after a repeated request.
