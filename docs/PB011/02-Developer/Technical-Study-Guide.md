# Technical study guide

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> Start with one question. If Maya already has 24.00 hours on Mobile, why can Anu still assign her 8.00 hours on Portal?

The manager needs a realistic picture of the team’s commitments. PB011 saves valid commitments and reports overload. Maya has a 28.00 hour schedule. Her plan becomes 32.00 hours. Her timesheet does not change.

## How to use the lessons

Read the route, follow the permission check, then trace a value from an HTML field through a Python object to SQLite. Each lesson uses an exact excerpt from main at 1fe2e22. Long source lines may wrap visually in the PDF. The Markdown preserves the original lines. Each numbered explanation refers to its original source line.

| Lessons | Question to answer |
| --- | --- |
| 01–03 | Where does a request go and which rows can it see? |
| 04–08 | Who supplies the code, dates and permitted employees? |
| 09–11 | How does a save lead to a weekly warning? |
| 12–14 | How are imports and completed history protected? |
| 15–18 | How does Django render a personal view and how do we test it? |

## Three terms to keep separate

**Project.id** is the internal database key. **Project.project_id** is PR001. **ProjectAssignment.project_id** is the internal numeric key pointing at Project.

**Planned** means intended work. **Scheduled** means weekly capacity. **Recorded** is actual timesheet work handled separately.

**Active assignment** controls employee visibility. **Active project** is one of four project states. Planned and On hold also count toward load while the assignment is active.

## File guide

| Source under portal/ | Job in the feature |
| --- | --- |
| admin.py | Register four models and inlines. Keep owner and code read-only on existing projects. |
| forms.py | ProjectForm validates dates and name. EnvironmentForm, AssignmentForm and TaskForm use separate prefixes and scoped choices. |
| management/commands/load_demo_data.py | Seed four projects, four assignments and eight links using defaults on creation. |
| migrations/0006_pb11_projects.py | Create four tables, constraints and eleven guard triggers. |
| models.py | ValidatedRecord, project and task choices, date and identity checks, links and team rules. |
| permissions.py | Filter visible projects and resolve only a manager’s own code. |
| projects.py | Compute next code, load and warnings. Save assignments and import local Jira rows. |
| static/portal/portal.css | Status badges, warning styles, detail layouts and compact spacing at 680 px. |
| templates/portal/access_denied.html | Allow a project denial message while retaining timesheet fallback. |
| templates/portal/icon.html | Add navigation and tool icons. |
| templates/portal/messages.html | Show status messages, warnings and errors with appropriate roles. |
| templates/portal/my_projects.html | Render employee cards, permitted links, personal tasks and empty states. |

## File guide continued

| Source under portal/ | Job in the feature |
| --- | --- |
| templates/portal/project_add_form.html | Reusable expandable POST form with CSRF and field errors. |
| templates/portal/project_detail.html | Show lock state, team load, link list, task counts, import and add controls. |
| templates/portal/project_form.html | Create or edit fields, error summary and cancel destination. |
| templates/portal/projects.html | Manager portfolio with dates, active team and task counts. |
| templates/portal/workspace.html | Route Projects and My Projects to separate role views. |
| test_pb03_data.py | Restore migration graph leaves after the older storage test. |
| test_pb11_access.py | Check role, session, ownership, method and CSRF behaviour. |
| test_pb11_models.py | Seed, validation, admin, storage guards and weekly load tests. |
| test_pb11_views.py | Check HTTP forms, redirects, capacity, task import and employee visibility. |
| urls.py | Map nine named routes, including three section endpoints. |
| views.py | Resolve permissions, validate, save, queue messages and render or redirect. |

Outside portal, manage.py starts commands, config/settings.py selects the SQLite file and middleware, and config/urls.py delegates portal routes. The earlier load_pb02_data.py command reads portal/pb02_data.json. It seeds activities and schedules without contacting Jira.

## 01   /   Follow a section URL

**portal/urls.py** · lines 34–37 · PB011-BR-03

**Purpose.** Resolve the path and select the correct branch in one shared view. **Input.** A manager submits /manager/projects/PR001/team/ with a CSRF token.

~~~python
    path(
        "manager/projects/<str:project_id>/team/",
        views.project_add, {"section": "member"}, name="project_member",
    ),
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 34 | Start a path declaration. |
| 35 | Match the manager URL and capture PR001 as project_id. |
| 36 | Select the view, set section to member and register the URL name. |
| 37 | Close the argument list and continue urlpatterns. |

**Keywords.** path registers a route. Angle brackets capture a string. name gives reverse() a stable lookup key.

**Output and worked example.** PR001 and the constant member reach views.project_add. The template builds this address from portal:project_member.

**If removed.** The Team form loses its named destination and reversing the URL may fail.

## 02   /   Separate role and identity

**portal/views.py** · lines 265–274 · PB011-BR-12

**Purpose.** Wrap each project view so authentication and role checks run consistently. **Input.** A signed-in E01 tries a manager URL. An anonymous visitor can request it too.

~~~python
def role_required(role):
    """Signed-out users go to sign-in. Every other role gets the PB-01 403 response."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if portal_role(request.user) != role:
                return HttpResponseForbidden("Access denied.", content_type="text/plain")
            return view(request, *args, **kwargs)
        return never_cache(login_required(login_url="portal:sign_in", redirect_field_name=None)(wrapped))
    return decorator
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 265 | Capture the required role in a function. |
| 266 | Describe the two denial paths. |
| 267 | Accept the view to protect. |
| 268 | Preserve the view name and other metadata. |
| 269 | Define a replacement with the same request interface. |
| 270 | Compare the actual role to the required role. |
| 271 | Return the short denial on mismatch. |
| 272 | Otherwise pass the request and route parameters on. |
| 273 | Apply login and cache controls to the wrapper. |
| 274 | Return the decorator for use above each view. |

**Keywords.** A decorator receives a function and returns another function. *args and **kwargs forward positional and named route parameters.

**Output and worked example.** portal_role in forms.py supplies employee. E01 receives 403. A visitor reaches sign-in first. Ownership is checked separately.

**If removed.** A caller could reach a handler without the intended role barrier. Ownership checks alone do not protect every route.

## 03   /   Limit the rows early

**portal/permissions.py** · lines 26–33 · PB011-BR-11

**Purpose.** Filter in the database before the template receives records. **Input.** A valid authenticated account is already known. E01 has two active links.

~~~python
    role = portal_role(user)
    if role == "manager":
        return Project.objects.filter(manager=user.managerprofile)
    if role == "employee":
        return Project.objects.filter(
            assignments__employee=user.employeeprofile, assignments__is_active=True,
        ).distinct()
    return Project.objects.none()
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 26 | Resolve the profile role once. |
| 27 | Choose the manager branch. |
| 28 | Match the foreign key to this manager only. |
| 29 | Choose the employee branch. |
| 30 | Begin a query over assignments. |
| 31 | Require this employee and an active link in the same filter. |
| 32 | Return each matching project once. |
| 33 | For other roles return an empty QuerySet. |

**Keywords.** A QuerySet describes a query. Double underscores traverse relations. distinct removes repeated projects after a join.

**Output and worked example.** views.my_projects receives PR001 and PR004 for E01. M01 receives the three owned projects through project_list.

**If removed.** A broad query could disclose another person’s work. The template cannot repair data already sent to it.

## 04   /   Allocate the public code

**portal/projects.py** · lines 16–22 · PB011-BR-01

**Purpose.** Read existing numeric suffixes and choose the next display code. **Input.** The seed contains PR001 through PR004.

~~~python
def next_project_id():
    numbers = [
        int(match.group(1))
        for code in Project.objects.values_list("project_id", flat=True)
        if (match := re.fullmatch(r"PR(\d+)", code))
    ]
    return f"PR{max(numbers, default=0) + 1:03d}"
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 16 | Define a no-argument helper. |
| 17 | Start a list comprehension. |
| 18 | Convert the captured digits to an integer. |
| 19 | Read one column as a flat sequence. |
| 20 | Keep a full PR-plus-digits match and remember it. |
| 21 | Finish building the list. |
| 22 | Use zero when empty, add one and pad with zeros. |

**Keywords.** A comprehension builds a list. The walrus operator stores the regex match. An f-string formats an integer with a minimum of three digits.

**Output and worked example.** project_create in views.py uses PR005. Database uniqueness is a separate safeguard when two requests race.

**If removed.** The form has no editable project code. Without another generator creation loses its identifier.

## 05   /   Check names in the form

**portal/forms.py** · lines 124–129 · PB011-BR-01

**Purpose.** Give a field error before saving a duplicate. **Input.** A user submits PORTAL on New project or edits the current project.

~~~python
    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        others = Project.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError("A project with this name already exists.")
        return name
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 124 | Define the hook for the name field. |
| 125 | Remove surrounding whitespace. |
| 126 | Look for a matching name while excluding this record. |
| 127 | Ask whether any match exists. |
| 128 | Raise an error attached to this field. |
| 129 | Pass the validated name back. |

**Keywords.** self is this form. cleaned_data contains parsed values. iexact requests case-insensitive equality. pk is the primary key.

**Output and worked example.** ProjectForm returns a stripped name to views.py or rejects PORTAL. The observed Café case in D01 needs separate handling.

**If removed.** The database may reject a duplicate later and the manager may lose the friendly field error.

## 06   /   Compare two form fields

**portal/forms.py** · lines 131–136 · PB011-BR-06

**Purpose.** Compare dates after each field has been converted into a Python date. **Input.** The manager enters 20 December as start and 10 December as end.

~~~python
    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be before the start date.")
        return cleaned
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 131 | Define the cross-field hook. |
| 132 | Keep the parent validation result. |
| 133 | Read both optional dictionary entries safely. |
| 134 | Check both exist and compare them. |
| 135 | Add a specific end-date error. |
| 136 | Return the cleaned mapping. |

**Keywords.** super calls the parent implementation. get returns None for an unavailable field. and stops as soon as a condition fails.

**Output and worked example.** project_form.html shows the end-date error with typed values. Equal dates are allowed.

**If removed.** The model constraint remains, but the targeted correction may be lost.

## 07   /   Define weekly assignment inputs

**portal/forms.py** · lines 160–165 · PB011-BR-03

**Purpose.** Convert posted text into typed values before the service uses it. **Input.** M01 enters E02, Tester, 8.00 and checks Active.

~~~python
    employee = forms.ModelChoiceField(queryset=EmployeeProfile.objects.none(), empty_label="Choose an employee")
    role = forms.CharField(max_length=100)
    planned_hours = forms.DecimalField(
        label="Planned hours per week", min_value=0, max_value=168, max_digits=5, decimal_places=2,
    )
    is_active = forms.BooleanField(label="Active on this project", required=False, initial=True)
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 160 | Begin with no eligible employees until a project is provided. |
| 161 | Require role text up to 100 characters. |
| 162 | Start a decimal input definition. |
| 163 | Set inclusive limits, total digit count and fractional scale. |
| 164 | Finish declaring the decimal field. |
| 165 | Start checked on a fresh form and allow an unchecked value. |

**Keywords.** ModelChoiceField returns a model object. DecimalField preserves hundredths. required=False lets an unchecked box represent False.

**Output and worked example.** AssignmentForm.__init__ on lines 167–171 supplies M01’s employees. save_assignment receives a Decimal and Boolean.

**If removed.** Without these checks invalid text could reach the service or inactive assignments could be impossible to submit.

## 08   /   Protect direct-report membership

**portal/models.py** · lines 488–496 · PB011-BR-03

**Purpose.** Verify membership even for ordinary model saves outside the manager form. **Input.** A ProjectAssignment has a project FK and employee FK.

~~~python
    def clean(self):
        super().clean()
        validate_open_project(self.project_id)
        if self.project_id and self.employee_id:
            same_team = EmployeeProfile.objects.filter(
                pk=self.employee_id, manager__projects__pk=self.project_id,
            ).exists()
            if not same_team:
                raise ValidationError({"employee": "Assign only the project manager's direct reports."})
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 488 | Override the model validation hook. |
| 489 | Run inherited checks. |
| 490 | Look up the persisted completed state. |
| 491 | Proceed only if both keys are set. |
| 492 | Build a candidate employee query. |
| 493 | Match the employee and follow their manager to the target project. |
| 494 | Reduce results to a Boolean. |
| 495 | Handle a reporting mismatch. |
| 496 | Attach an explanatory error to employee. |

**Keywords.** A model clean method validates a record. exists asks for a yes or no. ValidationError can map a message to one field.

**Output and worked example.** ValidatedRecord.save invokes full_clean. E03 reports to M02 so an assignment to PR001 fails. Migration 0006 repeats the relationship check.

**If removed.** Normal model code could attempt a cross-team write and meet a less helpful database error.

## 09   /   Choose an insert or update

**portal/projects.py** · lines 57–65 · PB011-BR-03

**Purpose.** Reuse the existing pair or construct one unsaved row. **Input.** A project instance and the cleaned E02 assignment fields arrive.

~~~python
    assignment = project.assignments.filter(employee=values["employee"]).first()
    created = assignment is None
    if created:
        assignment = ProjectAssignment(project=project, employee=values["employee"])
    assignment.role = values["role"]
    assignment.planned_hours = values["planned_hours"]
    assignment.is_active = values["is_active"]
    assignment.save()
    return assignment, created
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 57 | Find this employee among the project’s assignments. |
| 58 | Record whether the query returned no row. |
| 59 | Enter the creation path only for a new member. |
| 60 | Construct an unsaved assignment with both foreign keys. |
| 61 | Copy the role. |
| 62 | Copy the weekly hours. |
| 63 | Copy the active flag. |
| 64 | Run model validation and persist. |
| 65 | Return both the row and the creation flag. |

**Keywords.** first returns a row or None. is checks identity. A comma in return packs a tuple.

**Output and worked example.** project_add unpacks the assignment and created flag for its message. A later submission changes 8.00 to 4.00 in one row.

**If removed.** Unconditional inserts could collide with unique_project_member. Skipping save loses changes.

## 10   /   Protect the write transaction

**portal/views.py** · lines 400–409 · PB011-BR-07

**Purpose.** Keep invalid input visible and group valid changes into a transaction. **Input.** A section form has been built for a POST to the detail page.

~~~python
    if not form.is_valid():
        return project_page(request, project, {f"{section}_form": form, "open_form": section})

    try:
        with transaction.atomic():
            if section == "member":
                assignment, created = save_assignment(project, form.cleaned_data)
            else:
                form.save()
    except (ValidationError, IntegrityError) as error:
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 400 | Validate the bound form. |
| 401 | On failure re-render with its section and values. |
| 402 | Blank line separates failure from the save path. |
| 403 | Begin handling expected exceptions. |
| 404 | Start the atomic write boundary. |
| 405 | Check which section submitted. |
| 406 | Use the assignment helper for a member. |
| 407 | Choose the remaining model forms otherwise. |
| 408 | Persist the new environment or task. |
| 409 | Catch validation and integrity errors outside the transaction. |

**Keywords.** with enters a context manager. atomic commits on success and rolls back on exceptions. try and except select error handling.

**Output and worked example.** Invalid input reopens the matching section in project_detail.html. A valid member goes through projects.py. The following handler redirects with a safe message.

**If removed.** Partial operations and unhandled database errors could disrupt the user workflow.

## 11   /   Compute load and capacity

**portal/projects.py** · lines 27–39 · PB011-BR-08

**Purpose.** Sum planned work and scheduled time independently. **Input.** E02 has 24.00 on Mobile and 8.00 on Portal. The schedule is 6, 6, 6, 6, 4, 0, 0.

~~~python
    planned = ProjectAssignment.objects.filter(employee=employee, is_active=True).exclude(
        project__status=ProjectStatus.COMPLETED,
    ).aggregate(total=Sum("planned_hours"))["total"] or Decimal("0.00")
    hours = list(EmployeeWorkingHours.objects.filter(employee=employee).values_list(
        "working_hours", flat=True,
    ))
    # A missing schedule is unknown capacity, not zero capacity.
    capacity = sum(hours, Decimal("0.00")) if hours else None
    return {
        "planned": planned,
        "capacity": capacity,
        "over": capacity is not None and planned > capacity,
    }
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 27 | Filter to this employee’s active assignments. |
| 28 | Exclude completed projects only. |
| 29 | Sum hours or use decimal zero if no assignments qualify. |
| 30 | Read the employee’s working-hour rows. |
| 31 | Select only the numeric working_hours column. |
| 32 | Materialise the sequence into a list. |
| 33 | Explain why missing rows differ from a zero schedule. |
| 34 | Sum the rows if present or use None. |
| 35 | Start returning a dictionary. |
| 36 | Expose the planned total. |
| 37 | Expose the available weekly capacity. |
| 38 | Only compare known capacity and use strict greater-than. |
| 39 | Finish the dictionary. |

**Keywords.** aggregate asks the database for a summary. Decimal avoids binary float comparisons. None represents unavailable information.

**Output and worked example.** capacity_warning and project_page use planned 32, capacity 28 and over True. An empty schedule produces None.

**If removed.** The manager could assign an overloaded employee without useful feedback or see a false zero capacity.

## 12   /   Group local Jira rows

**portal/projects.py** · lines 75–81 · PB011-BR-10

**Purpose.** Group rows before choosing a title and creating tasks. **Input.** The existing task keys, team members and PB-02 activity are available.

~~~python
    team = set(project.assignments.values_list("employee_id", flat=True))
    existing = set(project.tasks.values_list("task_key", flat=True))
    grouped = {}
    for activity in JiraTaskActivity.objects.filter(project_name__iexact=project.name).order_by(
        "activity_date", "pk",
    ):
        grouped.setdefault(activity.task_id, []).append(activity)
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 75 | Read the assignment employee keys into a set. |
| 76 | Collect task keys already in this project. |
| 77 | Start an empty mapping. |
| 78 | Filter activity by matching name without case for ordinary ASCII names. |
| 79 | Sort by day and then row ID. |
| 80 | Iterate over ordered results. |
| 81 | Append this row to the list for its Jira ID. |

**Keywords.** set supports quick membership tests. A dictionary maps IDs to lists. setdefault returns the existing list or installs an empty one.

**Output and worked example.** The next loop receives two JT01 activities together. It reads the latest row last. Inactive members are included in the current team lookup.

**If removed.** Creating per activity would repeat JT01 or violate the project-key constraint.

## 13   /   Create only missing tasks

**portal/projects.py** · lines 83–96 · PB011-BR-10

**Purpose.** Create at most one task per new ID inside the atomic service. **Input.** The import holds the grouped rows, known keys and team keys.

~~~python
    created = 0
    for key, activities in sorted(grouped.items()):
        if key in existing:
            continue  # Never duplicate or overwrite a task the manager already has.
        latest = activities[-1]
        worked = any(a.has_activity or (a.logged_hours or 0) > 0 for a in activities)
        ProjectTask.objects.create(
            project=project, task_key=key, title=latest.task_title,
            status=TaskStatus.IN_PROGRESS if worked else TaskStatus.TO_DO,
            source=TaskSource.JIRA,
            assignee_id=latest.employee_id if latest.employee_id in team else None,
        )
        created += 1
    return created
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 83 | Begin a count of inserted tasks. |
| 84 | Process ID groups in stable order. |
| 85 | Check if this task already exists. |
| 86 | Skip existing keys including manual ones. |
| 87 | Select the last row for title and employee. |
| 88 | Look across every activity for activity or a positive log. |
| 89 | Begin an ORM insert. |
| 90 | Supply project, ID and latest title. |
| 91 | Pick In progress for work and To do otherwise. |
| 92 | Record Jira as source. |
| 93 | Keep the latest employee only when present on the team. |
| 94 | Finish the create call. |
| 95 | Count this successful insert. |
| 96 | Return the result after the loop. |

**Keywords.** continue skips one loop iteration. any stops on the first true item. The conditional expression picks a value based on a condition.

**Output and worked example.** project_load_jira reports seven new tasks on the clean Portal then zero. JT04 counts as work through its log. JT05 is To do.

**If removed.** A reload could duplicate or overwrite a manual record, or display a misleading task status.

## 14   /   Add a database guard

**portal/migrations/0006_pb11_projects.py** · lines 27–31 · PB011-BR-09

**Purpose.** Prevent updates to a project already marked completed. **Input.** SQLite is applying migration 0006 on top of the earlier schema.

~~~python
def project_guards():
    operations = [pb02.guard(
        "pb11_project_update", "UPDATE", "portal_project",
        "OLD.status = 'completed'", "Completed projects are read-only",
    )]
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 27 | Define the guard factory. |
| 28 | Start the operation list with the earlier helper. |
| 29 | Set trigger name, event and table. |
| 30 | Supply the previous-state condition and failure text. |
| 31 | Close the first operation. Child guards follow. |

**Keywords.** A migration records schema operations. OLD refers to the previous row in a SQLite trigger. The helper returns a reversible operation.

**Output and worked example.** The helper imported from migration 0004 defines pb11_project_update. A direct update to completed PR004 fails.

**If removed.** A bulk update could bypass model validation and alter a closed project.

## 15   /   Filter related rows for display

**portal/views.py** · lines 455–463 · PB011-BR-11

**Purpose.** Load project cards without leaking other people’s tasks. **Input.** The role wrapper already verified an employee request.

~~~python
def my_projects(request):
    me = request.user.employeeprofile
    projects = visible_projects(request.user).select_related("manager__user").prefetch_related(
        Prefetch("assignments", queryset=ProjectAssignment.objects.filter(employee=me), to_attr="mine"),
        Prefetch("environments", queryset=WorkEnvironment.objects.order_by("environment_type", "name"),
                 to_attr="links"),
        Prefetch("tasks", queryset=ProjectTask.objects.filter(assignee=me).order_by("task_key"),
                 to_attr="my_tasks"),
    ).order_by("project_id")
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 455 | Begin the employee view. |
| 456 | Read the employee profile once. |
| 457 | Apply visible_projects and include the manager’s user. |
| 458 | Keep the employee’s own assignment as mine. |
| 459 | Build an ordered environment lookup. |
| 460 | Name that collection links. |
| 461 | Restrict tasks by assignee and order by key. |
| 462 | Store the result as my_tasks. |
| 463 | Order all cards by public project code. |

**Keywords.** select_related joins a single relation. Prefetch fetches filtered collections separately. to_attr gives a template-friendly list name.

**Output and worked example.** my_projects.html receives E01’s mine, links and my_tasks lists. A teammate’s task is absent from my_tasks.

**If removed.** A template using an unfiltered related manager might show every task on a shared project.

## 16   /   Render a personal task list

**portal/templates/portal/my_projects.html** · lines 36–45 · PB011-BR-11

**Purpose.** Use a conditional and loop to show work or an empty state. **Input.** The employee view supplies a project with a my_tasks list.

~~~html
        <h3>My tasks</h3>
        {% if project.my_tasks %}
            <ul class="task-list">
                {% for task in project.my_tasks %}
                    <li><strong>{{ task.task_key }}</strong> <span>{{ task.title }}</span> <span class="badge {{ task.status }}">{{ task.get_status_display }}</span></li>
                {% endfor %}
            </ul>
        {% else %}
            <p class="section-empty">No tasks assigned to you.</p>
        {% endif %}
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 36 | Introduce the section heading. |
| 37 | Check whether any assigned tasks exist. |
| 38 | Start the styled list. |
| 39 | Visit each allowed task. |
| 40 | Display its key, title and readable status with a badge. |
| 41 | End iteration. |
| 42 | Close the list. |
| 43 | Choose the empty branch. |
| 44 | Show the empty-state sentence. |
| 45 | Close the condition. |

**Keywords.** Template tags control flow. Double braces print escaped values. get_status_display supplies the readable choice label.

**Output and worked example.** With tasks, E01 sees JT01 and its status. PR004 displays No tasks assigned to you.

**If removed.** An empty card could confuse users, or the page could lose the personal task list.

## 17   /   Adapt spacing on small screens

**portal/static/portal/portal.css** · lines 552–557 · PB011-BR-15

**Purpose.** Reduce horizontal spacing while retaining the same content. **Input.** A project card opens on a 375 px wide screen.

~~~css
@media (max-width: 680px) {
    .project-section > h2, .project-section > .work-header { padding: 16px 16px 8px; }
    .link-list, .task-list, .section-empty { padding-inline: 16px; }
    .add-item, .task-totals, .project-section h3 { margin-inline: 16px; }
    .project-section .fields { margin: 0 16px; }
}
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 552 | Apply these rules through 680 px inclusive. |
| 553 | Reduce section heading and header padding. |
| 554 | Adjust lists and empty messages. |
| 555 | Adjust add forms, counts and subsection headings. |
| 556 | Reduce field margins inside project sections. |
| 557 | End the media query. |

**Keywords.** A media query activates rules for a viewport. The child selector targets immediate children. Inline padding affects the horizontal edges here.

**Output and worked example.** project_detail.html and my_projects.html reuse the shared selectors. At 1366 px these overrides do not apply.

**If removed.** Desktop spacing may waste limited phone space. Independent keyboard checks still matter.

## 18   /   Test the saved warning

**portal/test_pb11_views.py** · lines 160–168 · PB011-BR-08

**Purpose.** Assert both feedback and database state using a Django TestCase. **Input.** ProjectCase loads both fixtures. The manager is logged in by setUp.

~~~python
    def test_over_capacity_is_saved_with_warning(self):
        """AC8"""
        response = self.assign(self.e2, "8.00")
        self.assertContains(response, "E02 added to the team.")
        self.assertContains(response, "E02 is now planned for 32.00 h per week across active projects, "
                                      "above the weekly capacity of 28.00 h.")
        self.assertContains(response, "Over capacity")
        assignment = self.portal.assignments.get(employee=self.e2)
        self.assertEqual((assignment.role, assignment.planned_hours), ("Tester", Decimal("8.00")))
~~~

### Processing, line by line

| Line | What happens |
| --- | --- |
| 160 | Name the discovered test method. |
| 161 | Identify the original criterion. |
| 162 | Submit an 8.00 h active assignment through the helper. |
| 163 | Check success feedback. |
| 164 | Start checking the warning sentence. |
| 165 | Complete the expected capacity text and assertion. |
| 166 | Check the visible badge text in the response HTML. |
| 167 | Read the saved assignment through the related manager. |
| 168 | Compare stored role and Decimal value. |

**Keywords.** self is the test instance. assertContains searches response content. assertEqual compares expected and actual values.

**Output and worked example.** The test client follows the Team redirect. The Django suite passes while Chrome demonstrates that the warning can be above the viewport.

**If removed.** A change could drop the warning or the saved assignment without this regression signal.

## Trace one complete request without looking at the code

1. M01 signs in. The session identifies Anu on the next request. Choose Projects and open PR001. Django resolves the URL, checks the manager role and looks up a project owned by M01.

2. The detail view queries links, team and tasks. The template inserts a CSRF token and renders named inputs. The employee choice is an internal profile key paired with a readable employee label.

3. Select E02, enter Tester and 8.00, keep Active checked and press Save assignment. The browser sends member-prefixed form data to /manager/projects/PR001/team/.

4. Middleware verifies the token. The wrapper verifies the role again. managed_project checks ownership and the view checks the lock before AssignmentForm validates the submitted values.

5. The transaction inserts the new assignment. The model checks team membership and SQLite checks the constraints. On validation failure the browser receives a form with errors. A failed transaction cannot keep partial changes.

6. After the save, the service computes 24.00 + 8.00 against 6 + 6 + 6 + 6 + 4. Messages record the successful change and excess. The redirect asks for the detail URL again. The browser uses #team to select a location on that page.

7. Sign out and switch to E02. Active membership exposes PR001 and PR002. Portal tasks assigned only to Ravi remain invisible to Maya. No timesheet row changed during this workflow.

## Revision exercise

Change the Portal assignment to 4.00 on paper. The row is updated, total load equals 28.00 and the strict greater-than test returns False. Now deactivate it. The load falls to 24.00 and PR001 disappears from Maya’s page. A missing schedule would return unknown, whereas a seven-day schedule of zeroes gives a real zero.
