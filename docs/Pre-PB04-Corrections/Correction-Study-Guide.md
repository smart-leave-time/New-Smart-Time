# Study guide: the Pre-PB04 corrections

**Smart Time and Leave Assistance** · Pre-PB04 corrections · 17 December 2026 · For second-year Django students

[Corrections](Defect-Correction-Report.md) · [Regression tests](Regression-Test-Report.md) · [Documentation gaps](Documentation-Gap-Report.md) · [PB04 readiness](PB04-Readiness-Reassessment.md)

This guide explains five bugs that an independent audit found in our project, and how we fixed them. Each section has the same parts:

1. **What went wrong:** the problem in plain words.
2. **The Django idea:** the concept you need to understand it.
3. **The fix:** the code, kept short.
4. **How the test proves it.**
5. **Try it yourself:** a small exercise.

You do not need to read the other reports first.

## Before you start: how the weekly total works

An employee's weekly timesheet has a **total** (`total_hours`). The total is not typed in by anyone. It is **calculated**:

```text
total = opening hours + confirmed suggestion hours + manual entry hours
```

- **Opening hours:** hours from old sheets created before entries existed.
- **Confirmed suggestions:** meetings and Jira work the employee accepted.
- **Manual entries:** work the employee typed in.

We store the total in the database so the manager can see it quickly. A stored value that is calculated from other rows is called a **derived value**. The golden rule for derived values:

> If you store a derived value, make sure nothing can change it except the code that calculates it.

Keep this rule in mind for bug D01.

## D01 · The admin could change the total (HIGH)

### What went wrong

Django's admin site gave staff an edit form for timesheets. The form had a box for `total_hours`. A staff user could type 7.00 over a total that the work entries said was 6.00. The manager then saw 7.00, which was false. The form could also change the owner, the week and the status, which should only change through the employee's own actions.

### The Django idea: admin permissions

A `ModelAdmin` asks three questions before it shows add, edit or delete screens:

```python
def has_add_permission(self, request): ...
def has_change_permission(self, request, obj=None): ...
def has_delete_permission(self, request, obj=None): ...
```

If `has_change_permission` returns `False`, the admin still lets you **view** the record, if you have view permission, but it shows no Save button. A POST to the edit page then returns **403 Forbidden**.

### The fix

```python
@admin.register(Timesheet)
class TimesheetAdmin(admin.ModelAdmin):
    readonly_fields = fields          # every field is read-only

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False                  # view only, no edit form

    def has_delete_permission(self, request, obj=None):
        return False
```

We also added **read-only columns** that show how the total is made up:

```python
@admin.display(description="Total matches entries", boolean=True)
def total_matches(self, obj):
    return self.breakdown(obj)["matches"]   # shows a green tick or a red cross
```

The calculation itself lives in **one place**, `hours_breakdown(sheet)` in `portal/entries.py`. The admin and the employee pages both use it, so they can never disagree.

We also added a small command that **only reads**:

```bash
python manage.py check_records
```

It lists any sheet whose stored total differs from its entries. It never changes data. If it finds a problem, it ends with an error code so that scripts notice.

### Why we did not just fix the totals automatically

If a total is wrong, someone made a mistake, and a person should look at it. Silently overwriting it would hide that. So we **report**, we do not **repair**. Deciding who may correct a wrong total is a business decision.

### How the test proves it

```python
def test_i48_draft_supported_by_450_cannot_become_500(self):
    self.build_450()                                   # a draft whose entries add up to 4.50
    response = self.admin_post(self.admin, self.sheet, total_hours="5.00")
    self.assertEqual(response.status_code, 403)        # refused
    self.total("4.50")                                 # the database still holds 4.50
    self.assertContains(self.manual("2026-12-09", "1.00"), "Manual entry saved.")
    self.total("5.50")                                 # a normal employee save still works
```

The test checks three things: the request is refused, the database still holds the right value, and the employee can still save normally afterwards.

### Try it yourself

1. Run `python manage.py createsuperuser`, start the server, open `/admin/portal/timesheet/` and open any sheet. Where is the Save button?
2. Run `python manage.py check_records`. What does it print?

## D02 · An unlucky random ID caused a server error (MEDIUM)

### What went wrong

When an employee clicks **Load Week**, the code creates a new draft with a random reference like `TS3F9A…`. References must be unique. If the random reference was **already used by another week**, the page crashed with **HTTP 500**. This is very rare, but the audit forced it to happen.

### The Django idea: `get_or_create` and two different problems

`get_or_create(employee=…, week_start=…)` either finds the week's sheet or creates it. Creating can fail for two different reasons:

| Problem | What really happened | The right reaction |
| --- | --- | --- |
| A **race** | Another request created this same week a moment ago | Use that sheet |
| A **collision** | The random reference belongs to a different week | Try again with a new reference |

The old code only knew about the race. When the week still did not exist, it raised the error, and the user saw a crash.

There is also a small trap: `get_or_create` only catches `IntegrityError`, but our models run `full_clean()` and raise `ValidationError`. So we catch both.

### The fix

```python
for attempt in range(LOAD_ATTEMPTS):              # at most 6 tries
    reference = new_timesheet_reference()          # a fresh random ID each time
    try:
        sheet, created = sheets.get_or_create(..., defaults={"timesheet_id": reference, ...})
    except (ValidationError, IntegrityError):
        sheet = sheets.filter(week_start=monday).first()
        if sheet is None:                          # not a race...
            if not Timesheet.objects.filter(timesheet_id=reference).exists():
                raise                              # ...and not a collision: a real error
            continue                               # collision: try a new reference
    return sheet
raise WeekNotLoaded("A new timesheet reference could not be created. Nothing was saved. ...")
```

Three good habits are shown here:

- **Bounded retries.** Never loop forever. Six tries are plenty.
- **Do not hide real errors.** Unknown problems are raised again.
- **Friendly failure.** If all tries fail, the page shows a clear message instead of a crash, and nothing half-finished is saved.

### How the test proves it

The test makes `uuid4()` return the **same** value twice. That forces a collision on purpose:

```python
with patch("portal.views.uuid4", side_effect=[USED, USED, FRESH]):
    self.client.post(url, {"date": "2027-01-04"})   # first week uses USED
    self.client.post(url, {"date": "2027-01-11"})   # USED again → retry → FRESH
```

`patch` (from `unittest.mock`) temporarily replaces a function. This lets a test create rare situations on demand.

### Try it yourself

Read `test_retry_exhaustion_shows_feedback_and_saves_nothing` in `portal/test_pre_pb04_week.py`. Why does it check `call_count == LOAD_ATTEMPTS`?

## D03 · "Café" and "CAFÉ" were allowed together (MEDIUM)

### What went wrong

The rule says project names must be unique **ignoring case**: `Portal` and `PORTAL` are the same name. But `Café` and `CAFÉ` were both accepted.

### The idea: databases and Unicode

SQLite's `lower()` and Django's `iexact` lookup on SQLite only change **ASCII** letters (A–Z). `É` is not ASCII, so `CAFÉ` became `cafÉ`, which is not equal to `café`.

Python's `str.casefold()` understands all letters:

```python
>>> "CAFÉ".casefold() == "Café".casefold()
True
```

There is one more trap. `é` can be stored in **two** ways: as one character, or as `e` plus an accent mark. **Unicode normalisation** (`unicodedata.normalize`) turns both into the same form.

### The fix

```python
def project_name_key(name):
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", name.strip()).casefold())
```

We use this **same** function in three places, so they always agree:

- the form (`ProjectForm.clean_name`)
- the model (`Project.clean`), which also covers the admin
- the Jira import (`load_jira_tasks`)

**Accents still count.** `Cafe` and `Café` are different names. Making them equal would be a new business rule, and only the business analyst can decide that.

We did **not** change any existing project, and we added no migration. The check command reports matching names if any exist, and a person decides what to do.

### Try it yourself

In `python manage.py shell`:

```python
from portal.models import project_name_key
project_name_key("CAFÉ") == project_name_key("café")   # ?
project_name_key("Cafe") == project_name_key("Café")   # ?
```

## D04 · A finished project said "Add one" (LOW)

### What went wrong

A **completed** project is read-only: no add buttons, and the server refuses changes. But an empty task list still said "No tasks yet. Add one or load tasks from Jira." That text invited the manager to do something impossible.

### The idea: the template should match the state

Every message on a page should match what the user can actually do.

### The fix

```django
{% if tasks %}
    ...table...
{% elif project.is_read_only %}
    <p class="section-empty">No tasks were recorded for this project.</p>
{% else %}
    <p class="section-empty">No tasks yet. Add one or load tasks from Jira.</p>
{% endif %}
```

The same was done for environments and team. Note that the **server** still refuses writes to completed projects. Hiding a button is never enough security on its own.

## D05 · The warning was printed where nobody was looking (LOW)

### What went wrong

1. The manager saves a team member.
2. The page reloads and jumps down to the **Team** section (`#team`).
3. The "over capacity" warning was printed at the **top** of the page, which had scrolled out of view.

### The Django idea: messages with tags

`django.contrib.messages` stores a short message and shows it on the next page. Each message can carry **extra tags**:

```python
messages.warning(request, warning, extra_tags="team")
```

Our `messages.html` template now shows only the messages for its section:

```django
{% for message in messages %}
    {% if message.extra_tags|default:"" == section|default:"" %}
        <p class="feedback {{ message.level_tag }}">{{ message }}</p>
    {% endif %}
{% endfor %}
```

The project page includes it inside each section:

```django
{% include "portal/messages.html" with section="team" %}
```

Messages without a tag, such as "Completed projects are read-only.", still show at the top.

We also made the warning say **how much** the employee is over: "That is 4.00 h over capacity." Numbers help people decide.

### A small CSS lesson (N01)

In the Team table the name and ID ran together: "Maya FernandoE02". The CSS rule `td small { display: block; }` styled only `td` cells, but the employee cell is a `th`. One extra selector fixed it:

```css
td small, th[scope="row"] small { display: block; color: var(--muted); }
```

**Lesson:** after any UI change, look at the page yourself, on a wide screen and a narrow one.

## How we checked everything

| Check | What it is | Result |
| --- | --- | --- |
| `python manage.py check` | Django looks for configuration problems | No issues |
| `makemigrations --check --dry-run` | Did a model change need a migration? | No changes |
| `python manage.py test` | All automated tests | 262 of 262 pass |
| New tests on the old code | Proves the tests catch the bugs | 23 of 33 fail on the old code, as they should |
| Independent scenario script | Repeats the audit steps on a fresh database | 17 of 17 pass |
| Chrome browser checks | Real pages, wide and narrow screens | 20 of 20 pass |

**Why run new tests on the old code?** A test that passes on both old and new code might not test anything. When a test **fails** on the old code and **passes** on the new code, you have proof that it detects the bug. The 10 tests that pass on both are **preservation tests**. They make sure we did not break something that already worked.

**Why a separate database?** Tests must never touch real data. Django's test runner uses a temporary in-memory database. Our browser checks used a throwaway file. We compared the real database's fingerprint (a SHA-256 hash) before and after, and it never changed.

## Five lessons to remember

1. **Protect derived values.** If a value is calculated, block every other way to change it, including the admin.
2. **Tell different errors apart.** "Someone else created it" and "this ID is taken" need different reactions.
3. **Know your database.** SQLite's case rules are ASCII-only. Python's `casefold()` is not.
4. **Say only what the user can do.** Hide impossible actions and also remove text that suggests them.
5. **Show feedback where the user is looking,** and include the important numbers.

## Check your understanding

1. Why does making the admin "view only" not stop someone with direct database access?
2. In D02, why is it important to re-raise an error that is neither a race nor a collision?
3. Why is `iexact` not enough for `Café` and `CAFÉ` on SQLite?
4. Why does the server still refuse writes to completed projects, even though the buttons are hidden?
5. What does `extra_tags` do, and how does our template use it?

**Answers:**

1. The admin rules run inside Django's admin site only. A shell or SQL command does not go through them. That is why `check_records` exists: to detect differences.
2. Otherwise a real bug, such as bad data, would be hidden or retried for no reason.
3. SQLite's case folding only covers ASCII letters, and `É` is not ASCII.
4. Anyone can send a POST request without the page, for example with a script. Security must live on the server.
5. It adds a label to a message. Our template shows a message only in the section whose name matches the label.

## Words used in this guide

| Word | Meaning |
| --- | --- |
| Derived value | A stored value calculated from other data |
| 403 Forbidden | The server understood the request but refuses it |
| 500 Internal Server Error | The server crashed while handling the request |
| Race | Two requests try the same thing at the same moment |
| Collision | Two different things end up with the same "unique" ID |
| Bounded retry | Trying again a fixed, small number of times |
| Unicode normalisation | Making different encodings of the same letter identical |
| Case folding | Turning letters into a form where upper and lower case match |
| Preservation test | A test that passes before and after a change, guarding existing behaviour |
