# Technical study guide

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Written for Sanjay, Developer · v2.6 · 19 December 2026

This guide teaches the PB12 code from the beginning. You only need basic Python, HTML and CSS. Every code excerpt is copied from the real files. The line numbers are correct for commit `4a88bdb` of 19 December 2026, the last change of the code.

## How to use this guide

1. Read chapters 1 to 4 first. They explain the story and the folders.
2. Open each file in VS Code beside the guide. Press `Ctrl+G` and type the line number.
3. After each chapter, close the guide and explain the code aloud in your own words.
4. Do the exercises before you read the viva answers.

| Part | Chapters | You will understand |
| --- | --- | --- |
| The story | 1 to 4 | Why PB12 exists and where everything is |
| The data | 5 to 7 | Tables, rules, migrations and JSON |
| The logic | 8 to 13 | Collecting, matching and calculating |
| The page | 14 to 20 | From a click to a finished page |
| Quality | 21 to 25 | Integration, testing, debugging and Git |
| Presentation | 26 to 27 | Demonstration and viva |

Each important code block has a table called **About this block**. It always answers the same questions: purpose, keywords, input, processing, output, connections, business rule, example, what happens if it is removed, and common mistakes.

# Part 1: The story

## Chapter 1. The problem and the solution

**The problem.** A manager plans a project in PB11. Then the team works in GitHub, Jira, a calendar and a test runner. To see what is happening, the manager must open four tools. A late project may be noticed too late.

**The solution.** PB12 reads the activity of those tools, checks it, links it to the right project and employee, and shows one progress page.

**What PB12 is not.** It does not watch employees, take screenshots, count keystrokes or score people. It does not create working hours. It never shows a draft timesheet.

The backlog has three criteria. Learn them by heart.

| ID | In one sentence |
| --- | --- |
| AC01 | Load sample commits, tasks, meetings and tests without duplicates |
| AC02 | Show the manager tasks, completion, activity, tests and recent work |
| AC03 | Flag overdue items as Delayed and keep drafts private |

## Chapter 2. The business workflow

The whole system has 16 steps. PB12 owns three of them.

| Steps | Who | What | Story |
| --- | --- | --- | --- |
| 1 to 4 | Manager | Sign in, create a project, connect tools, assign people and tasks | PB01, PB11 |
| 5 to 8 | Employee | Sign in, see projects and tasks, work in the tools | PB01, PB11 |
| **9 to 10** | Schedule | Collect, check and store activity every 15 minutes | **PB12** |
| **11** | Manager | Monitor progress | **PB12** |
| 12 | Portal | Offer meetings and Jira work as timesheet suggestions | PB02 |
| 13 to 15 | Employee | Review, confirm and submit | PB03, PB04 |
| 16 | Manager | Review the submitted timesheet | PB05, not built |

**The most important idea.** Steps 11 and 12 do not depend on each other. Both read the same meeting and Jira tables. If the manager never opens the progress page, the employee can still prepare a timesheet.

```text
                     ┌──> PB12 collects ──> manager sees progress
meetings, Jira work ─┤
                     └──> PB02 suggests ──> employee reviews ──> submits
```

## Chapter 3. Architecture

Django splits an application into layers. Think of a restaurant.

| Restaurant | Django | PB12 file |
| --- | --- | --- |
| Menu with table numbers | URLs | `portal/urls.py` |
| Waiter | View | `portal/views.py` |
| Kitchen | Services | `portal/activities.py`, `portal/progress.py` |
| Storage room with labelled shelves | Models and database | `portal/models.py`, `db.sqlite3` |
| The plate | Template | `project_progress.html` |

The waiter does not cook. In the same way, the view does not calculate. It checks who is asking, calls a service and returns a page.

**Why this helps.** The button, the command and the schedule all need the same collection. Because the logic is in `collect_activities`, it is written once and all three use it.

## Chapter 4. Folders and files

| File | Job | Read in chapter |
| --- | --- | --- |
| `portal/models.py` | Tables and rules | 5 |
| `portal/migrations/0011_pb12_activity.py` | Creates the tables and triggers | 6 |
| `portal/migrations/0012_pb12_project_origin.py` | Adds the project ID to the PB02 records | 6 |
| `portal/migrations/0013_pb12_value_checks.py` | Adds three triggers that check values | 6 |
| `portal/migrations/0014_pb12_protect_history.py` | Extends value checks and blocks `INSERT OR REPLACE` on saved history | 6 |
| `portal/pb12_data.json` | Sample commits and test runs | 7 |
| `portal/activities.py` | Collects activity | 8 to 10 |
| `portal/progress.py` | Calculates figures | 11 to 13 |
| `portal/views.py` | Answers the browser | 14 |
| `portal/urls.py` | Connects addresses to views | 15 |
| `portal/templates/portal/project_progress.html` | The page | 16 |
| `portal/templates/portal/project_status.html` | The saved status and the Delayed label | 16 |
| `portal/static/portal/portal.css` | The look | 17 |
| `portal/permissions.py` | Who may see what | 18 |
| `portal/management/commands/collect_project_activities.py` | The command | 8 |
| `portal/test_pb12_*.py` | 125 tests | 22 |

# Part 2: The data

## Chapter 5. Models

A **model** is a Python class that describes one database table. Each attribute is a column. Each object is a row.

| Word | Meaning | PB12 example |
| --- | --- | --- |
| Class | A plan for objects | `ProjectActivity` |
| Object, or instance | One thing made from the plan | Commit `9f2c41a` |
| Method | A function inside a class | `clean` |
| Field | One column | `summary` |
| ForeignKey | Many rows point to one row | Many activities belong to one employee |
| OneToOneField | One row points to one row, and only once | One activity links one meeting |

### 5.1 The four kinds of activity

**File:** [portal/models.py](../../../portal/models.py#L669) · **lines 669 to 681**

```text
669  class ActivityType(models.TextChoices):
670      COMMIT = "commit", "Commit"
671      JIRA = "jira", "Jira work"
672      MEETING = "meeting", "Meeting"
673      TEST_RUN = "test_run", "Test run"
674
675
676  # Each kind of activity can only come from one kind of work environment.
677  ACTIVITY_TYPES = {
678      EnvironmentType.GITHUB: ActivityType.COMMIT,
679      EnvironmentType.JIRA: ActivityType.JIRA,
680      EnvironmentType.CALENDAR: ActivityType.MEETING,
681      EnvironmentType.TESTS: ActivityType.TEST_RUN,
```

| Lines | Explanation |
| --- | --- |
| 669 | Defines a list of allowed values. `TextChoices` is a Django class for this |
| 670 | The database stores `commit`. People see `Commit` |
| 671 | Stored as `jira`, shown as `Jira work` |
| 677 | Starts a dictionary. The key is the kind of tool, the value is the kind of activity |
| 678 | A GitHub environment can only give commits |

| About this block | |
| --- | --- |
| Purpose | One place that says which activity comes from which tool |
| Keywords | `class`, inheritance in brackets, dictionary `{key: value}` |
| Input | None. These are fixed values |
| Processing | Django turns the class into choices for a field |
| Output | `ActivityType.COMMIT` can be used everywhere instead of the text `"commit"` |
| Connections | `ProjectActivity.activity_type`, `progress.py`, the admin filter |
| Business rule | BR-01: only four kinds of activity |
| Example | `ActivityType.JIRA.label` gives `Jira work` |
| If removed | Every file would type the text by hand. One spelling mistake would hide activity |
| Common mistakes | Comparing with the label `"Commit"` instead of the value `"commit"` |

### 5.2 The activity table

**File:** [portal/models.py](../../../portal/models.py#L689) · **lines 689 to 715**

```text
689  class ProjectActivity(ValidatedRecord):
690      """One activity collected for a project. Saved once and never changed."""
691      environment = models.ForeignKey(WorkEnvironment, on_delete=models.PROTECT, related_name="activities")
692      employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT, related_name="project_activities")
693      activity_type = models.CharField(max_length=8, choices=ActivityType)
694      # Links to the PB-02 records. One record can belong to only one project.
695      meeting = models.OneToOneField(
696          CalendarMeeting, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
697      )
698      jira_work = models.OneToOneField(
699          JiraTaskActivity, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
700      )
701      # The project name in that record when it was linked. A later difference means the record was
702      # corrected, so progress.py can hide it. Empty for commits and test runs.
703      source_project_name = models.CharField(max_length=100, null=True, blank=True)
704      # Commits and test runs have no PB-02 table, so their details are stored here.
705      source_id = models.CharField(max_length=64, blank=True, help_text="Commit or test run ID in the source.")
706      summary = models.CharField(max_length=200, blank=True)
707      occurred_at = models.DateTimeField(null=True, blank=True)
708      task_key = models.CharField(max_length=64, blank=True, help_text="Jira task named in the commit.")
709      tests_passed = models.PositiveIntegerField(
710          null=True, blank=True, validators=[MaxValueValidator(MAX_TEST_COUNT)],
711      )
712      tests_failed = models.PositiveIntegerField(
713          null=True, blank=True, validators=[MaxValueValidator(MAX_TEST_COUNT)],
714      )
715      collected_at = models.DateTimeField(auto_now_add=True)
```

| Lines | Explanation |
| --- | --- |
| 689 | Creates the table `portal_projectactivity`. `ValidatedRecord` checks every row before saving |
| 691 | Which tool it came from. The tool belongs to one project, so the project is known too |
| 692 | Who did the work. `related_name` lets you write `employee.project_activities` |
| 693 | One of the four values above |
| 695 to 696 | A link to a PB02 meeting. `null=True` allows it to be empty for commits |
| 698 | A link to a PB02 Jira record |
| 703 | The project name in the PB02 record when it was linked. A later difference shows a correction |
| 705 | The commit or test run ID in the source |
| 707 | When it happened. Empty for meetings and Jira work, because PB02 has the date |
| 709 to 712 | Only for test runs. `PositiveIntegerField` refuses -1 |
| 715 | `auto_now_add` writes the current time when the row is created |

| About this block | |
| --- | --- |
| Purpose | Stores one activity of one employee on one project |
| Keywords | `ForeignKey`, `OneToOneField`, `on_delete`, `PROTECT`, `null`, `blank`, `related_name` |
| Input | Values from `activities.py` |
| Processing | Django creates SQL `INSERT` and `SELECT` statements for you |
| Output | Rows in `portal_projectactivity` |
| Connections | `WorkEnvironment` and `EmployeeProfile` of earlier stories, the two PB02 tables |
| Business rule | BR-25: meetings and Jira work are linked, never copied |
| Example | `activity.environment.project.name` gives `Portal` |
| If removed | There is nowhere to save commits, and nothing says which project a meeting belongs to |
| Common mistakes | Thinking `null=True` means optional in forms. That is `blank=True`. `null` is for the database |

**Why link instead of copy?** Suppose a meeting is copied and later moved from 10:00 to 11:00 in PB02. The copy would still say 10:00. The manager and the employee would see different times. A link always shows the real record.

**What is PROTECT?** It refuses to delete an employee who has collected activity. The other choice, `CASCADE`, would silently delete the activity too.

### 5.3 Checking a new activity

**File:** [portal/models.py](../../../portal/models.py#L754) · **lines 754 to 773**

```text
754  def clean(self):
755      super().clean()
756      if not self._state.adding:
757          raise ValidationError("Collected activity cannot be changed.")
758      environment = WorkEnvironment.objects.select_related("project").filter(pk=self.environment_id).first()
759      if environment is None or not self.employee_id:
760          return  # Field validation reports missing values.
761      validate_open_project(environment.project_id)
762      if ACTIVITY_TYPES.get(environment.environment_type) != self.activity_type:
763          raise ValidationError({"activity_type": "This activity does not fit the work environment."})
764      if not ProjectAssignment.objects.filter(
765          project_id=environment.project_id, employee_id=self.employee_id, is_active=True,
766      ).exists():
767          raise ValidationError({"employee": "The employee must be active on the project team."})
768      source = self.meeting or self.jira_work
769      if source and source.employee_id != self.employee_id:
770          raise ValidationError({"employee": "The source record belongs to another employee."})
771      if source and source.project_code != environment.project.project_id:
772          raise ValidationError({"environment": "The source record belongs to another project."})
773      self.source_project_name = source.project_name if source else None
```

| Lines | Explanation |
| --- | --- |
| 754 | Django calls `clean` before saving, because `ValidatedRecord.save` calls `full_clean` |
| 755 | Runs the parent's checks first |
| 756 | `adding` is True only for a new row. An old row may not be changed |
| 758 | Reads the tool from the database. `.first()` gives `None` if it does not exist |
| 761 | Refuses completed projects. PB11 already had this function |
| 762 | A commit must come from GitHub, a meeting from a calendar |
| 764 | The employee must be active on this project |
| 768 | Takes whichever link is filled |
| 769 | The linked record must belong to the same employee |
| 771 | It must also carry the ID of this project |
| 773 | Remembers the project name of this moment |

| About this block | |
| --- | --- |
| Purpose | Gives a clear error before the database refuses the row |
| Keywords | `raise`, `ValidationError`, `super()`, `exists()` |
| Input | The activity object that is being saved |
| Processing | Six checks, one after the other |
| Output | Nothing if everything is correct. An error if not |
| Connections | `ProjectAssignment` from PB11. The trigger in chapter 6 repeats the rules |
| Business rule | BR-07, BR-19, BR-21 |
| Example | Saving a commit of E03 on PR001 raises "The employee must be active on the project team." |
| If removed | The database would still refuse the row, but with a technical message |
| Common mistakes | Forgetting that `bulk_create` and `update` do not call `clean`. That is why triggers exist |

### 5.4 The run table

`CollectionRun` stores what one collection did. Its best rule is that the counts must add up.

**File:** [portal/models.py](../../../portal/models.py#L817) · **lines 817 to 823**

```text
817  models.CheckConstraint(
818      condition=models.Q(
819          read_count=models.F("new_count") + models.F("duplicate_count") + models.F("invalid_count")
820          + models.F("unmatched_count") + models.F("skipped_count"),
821      ),
822      name="run_counts_add_up",
823  ),
```

| Lines | Explanation |
| --- | --- |
| 817 | A rule that the database checks for every row |
| 819 to 820 | `F("new_count")` means the value of that column in the same row |
| 822 | The name of a constraint appears in the error, so you know which rule failed |

| About this block | |
| --- | --- |
| Purpose | Makes sure no record is lost or counted twice |
| Keywords | `CheckConstraint`, `Q`, `F` |
| Input | The six counts of a run |
| Processing | The database adds five numbers and compares them with the first |
| Output | The row is saved, or refused |
| Connections | `collect_activities` fills the counts |
| Business rule | BR-10 and BR-24 |
| Example | 46 = 26 + 2 + 4 + 9 + 5 is accepted. 46 = 26 + 2 + 4 + 9 + 4 is refused |
| If removed | A counting mistake in the code could stay unnoticed for months |
| Common mistakes | Writing `"new_count"` without `F`. That is only text, not the column |

## Chapter 6. Migrations and constraints

A **migration** is a file that changes the database step by step. Django remembers which files it has already run in the table `django_migrations`.

| Command | What it does |
| --- | --- |
| `makemigrations` | Compares the models with the migrations and writes a new file |
| `migrate` | Runs the files that are not applied yet |
| `migrate portal 0010` | Goes back to number 0010 |

**Golden rule.** Never edit a migration that is already applied. Other computers would not notice the change. PB12 therefore adds file 0011 and leaves 0001 to 0010 alone. The corrections after the independent review are in new files too, 0012 through 0014, because 0011 was already applied.

### 6.1 Three levels of protection

| Level | Example | Stops |
| --- | --- | --- |
| Model `clean` | "must be active on the project team" | Normal saving |
| Constraint | `unique_source_activity`, `run_counts_add_up` | Duplicates and impossible values, also from bulk writes |
| Trigger | `pb12_activity_insert` | Rules that need other tables |

A check constraint looks at one row. A unique constraint compares the rows of one table. A **trigger** can also look at other tables. It is a small program inside the database.

### 6.2 A trigger that protects saved activity

**File:** [portal/migrations/0011_pb12_activity.py](../../../portal/migrations/0011_pb12_activity.py#L50) · **lines 50 to 53**

```text
50  guard("pb12_activity_update", "UPDATE", "portal_projectactivity", "1",
51        "Collected activity cannot be changed"),
52  guard("pb12_activity_delete", "DELETE", "portal_projectactivity", COMPLETED_PROJECT,
53        "Completed projects are read-only"),
```

| Lines | Explanation |
| --- | --- |
| 50 | `guard` is a helper from PB02. It builds the trigger and also knows how to remove it |
| 51 | The message of the error |
| 52 | Runs before a delete. The condition `COMPLETED_PROJECT` is true for completed projects |

The fourth value of the first guard is `"1"`. In SQL, 1 means true. So every update is refused.

| About this block | |
| --- | --- |
| Purpose | Keeps collected activity as evidence |
| Keywords | Trigger, `UPDATE`, `DELETE`, `OLD` (the row before), `NEW` (the row after) |
| Input | Any SQL that changes the table, also from outside Django |
| Processing | SQLite checks the condition before the change |
| Output | The change is made, or an error is raised |
| Connections | The table `portal_projectactivity` |
| Business rule | BR-19 |
| Example | `ProjectActivity.objects.update(summary="x")` fails |
| If removed | Someone could change a commit message after it was collected |
| Common mistakes | Thinking `save()` is the only way to change data. `update()` skips `clean` |

### 6.3 How the migration was tested

The test in `test_pb12_database.py` goes back to 0010, copies every row, runs 0011 and compares. All old rows and all 46 old triggers must be the same. There are 52 triggers afterwards.

A second test does the same for 0012. It adds three empty columns and one trigger, `pb12_activity_source`, so there are 53 now. This trigger refuses a PB02 record of another project. Old PB02 records get no project ID, because the migration cannot know it. `load_pb02_data` completes the sample records. It uses an ID only if ID and name belong together in this database, and it never replaces an ID.

The count rises to 56 at 0013. Migration 0014 updates the three value guards and adds three guards for linked rows. The final count is 59.

### 6.4 Checking values in the database

SQLite is relaxed. A column of the type `varchar(64)` accepts 65 characters, and a whole number column accepts 1.5. Django checks this, but direct SQL skips Django. Migration 0013 closes this gap.

**File:** [portal/migrations/0013_pb12_value_checks.py](../../../portal/migrations/0013_pb12_value_checks.py#L14) · **lines 14 to 26**

```text
14  def text_up_to(column, length):
15      return f"(typeof(NEW.{column}) = 'text' AND length(NEW.{column}) <= {length})"
16
17
18  def whole_number(column, limit):
19      return f"(typeof(NEW.{column}) = 'integer' AND NEW.{column} BETWEEN 0 AND {limit})"
20
21
22  def moment(column):
23      """A real date and time as Django writes it, such as 2026-12-14 05:30:00 or 05:30:00.123456."""
24      text, seconds = f"NEW.{column}", f"substr(NEW.{column}, 1, 19)"
25      fraction = f"rtrim(substr({text}, 20), '0123456789') = '.'"
26      return f"(datetime({seconds}) IS {seconds} AND (length({text}) = 19 OR {fraction}))"
```

| Lines | Explanation |
| --- | --- |
| 14 | Builds a piece of SQL: the new value is text and not too long |
| 19 | A whole number. 1.5 has the type `real` and is refused |
| 19 | Not negative and not above the limit, 1,000,000 for tests |
| 24 | The first 19 characters are the date and time without fractions |
| 26 | SQLite calculates the date again. 30 February becomes 2 March, so the two differ and the value is refused |

| About this block | |
| --- | --- |
| Purpose | Refuses values that make no sense, also from direct SQL |
| Keywords | `typeof`, `length`, `BETWEEN`, f-string |
| Input | The name of a column and its limit |
| Processing | The pieces are joined with `AND`. The trigger refuses a row if the result is not true |
| Output | The row is saved, or the error "An activity value is too long, not a whole number or not a valid time" |
| Connections | `guard` from migration 0004, the tables of migration 0011 |
| Business rule | NFR-02, findings F10 and F11 |
| Example | A run with 1.5 passed tests is refused |
| If removed | Direct SQL could save 1.5 tests, or counts so large that the progress page stops |
| Common mistakes | Assuming a foreign key can detect replacing a linked row with a different one using the same ID. The ID still exists. Migration 0014 checks an `INSERT` before SQLite removes the original. It does not check `UPDATE OR REPLACE` (known limitation R04) |

## Chapter 7. JSON data

**JSON** is a text format for data. It looks like Python lists and dictionaries.

| JSON | Python |
| --- | --- |
| `{ }` | Dictionary, `dict` |
| `[ ]` | List, `list` |
| `"text"` | String, `str` |
| `44` | Integer, `int` |
| `true` | `True` |
| `null` | `None` |

### 7.1 One group of the sample file

**File:** [portal/pb12_data.json](../../../portal/pb12_data.json#L24) · **lines 24 to 29**

```text
24  "project": "PR001",
25  "type": "tests",
26  "name": "Portal test runs",
27  "activities": [
28    {"id": "TR-101", "employee": "E02", "time": "2026-12-16T15:00:00+05:30", "summary": "Sign-in tests", "passed": 44, "failed": 4},
29    {"id": "TR-102", "employee": "E02", "time": "2026-12-17T15:30:00+05:30", "summary": "Navigation tests", "passed": 48, "failed": 4}
```

| Lines | Explanation |
| --- | --- |
| 24 | The project ID. Never the name, because a name can change |
| 25 | The kind of tool |
| 26 | Must be equal to the environment name in the portal |
| 27 | A list starts |
| 28 | One dictionary is one record. `+05:30` is the Sri Lanka time zone |

**Why is a meeting not in this file?** PB02 already has the meetings in a table. A second copy could disagree. The service even refuses meetings in this file.

### 7.2 Reading the file safely

**File:** [portal/activities.py](../../../portal/activities.py#L47) · **lines 47 to 60**

```text
47  def read_sample_file():
48      """Return the environment groups. One bad record is handled later, one bad file stops here."""
49      try:
50          groups = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))["environments"]
51          if not isinstance(groups, list) or not groups:
52              raise TypeError
53          for group in groups:
54              if not all(isinstance(group[key], str) for key in ("project", "type", "name")):
55                  raise TypeError
56              if not isinstance(group["activities"], list):
57                  raise TypeError
58      except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
59          raise SampleFileError("The sample activity file is missing or not readable.") from error
60      return groups
```

| Lines | Explanation |
| --- | --- |
| 50 | Reads the text, turns it into Python data with `json.loads`, and takes the key `environments` |
| 53 | Visits each group |
| 51 | There must be a list with at least one group. `{}`, `""` and `null` are refused |
| 54 | `all` is True only if every value is text |
| 56 | The records must be a list |
| 58 | Five kinds of problem: file missing, bad JSON, key missing, wrong type, brackets nested too deeply |
| 59 | Turns them into one clear error. `from error` keeps the original for developers |

| About this block | |
| --- | --- |
| Purpose | Stops early if the file cannot be used |
| Keywords | `try`, `except`, `raise … from`, `isinstance`, `all` |
| Input | `pb12_data.json` |
| Processing | Read, convert, check the structure |
| Output | A list of groups |
| Connections | Called by `collect_activities` |
| Business rule | BR-10: a bad **record** is counted, a bad **file** stops the run |
| Example | `{"environments": 5}` raises `SampleFileError` |
| If removed | The manager would see a technical error page |
| Common mistakes | Using `except:` without a type. It would also hide programming mistakes |

# Part 3: The logic

## Chapter 8. Collecting activity

### 8.1 The plan

Before you read code, know the plan in plain words.

```text
read the sample file
begin a transaction and take the write lock
read projects, teams, tools and saved IDs
for each record:
    check it
    if it is fine: save it, count "new"
    otherwise: count the group and the reason
save the run with its counts
commit
```

### 8.2 The main function

**File:** [portal/activities.py](../../../portal/activities.py#L263) · **lines 263 to 299**

```text
263  def collect_activities(project=None, trigger=RunTrigger.COMMAND, started_by=None, now=None):
264      """Collect one project, or every project. Saves and returns a CollectionRun.
265
266      All new activity and the run are saved together or not at all. The write lock comes
267      first, so a second run waits, then finds everything already collected. A failed run
268      is recorded separately, after the rollback, and the error is raised again.
269      """
270      if trigger == RunTrigger.MANAGER:
271          check_manager(project, started_by)
272      run = CollectionRun(
273          started_at=timezone.now(), trigger=trigger, started_by=started_by, project=project,
274      )
275      try:
276          groups = read_sample_file()
277          with transaction.atomic():
278              write_lock()
279              if project:
280                  project = Project.objects.get(pk=project.pk)  # Recheck the saved name and status.
281              if trigger == RunTrigger.MANAGER:
282                  # Access can change while the sample is read or the writer waits.
283                  check_manager(project, started_by)
284                  if project.is_read_only:
285                      raise PermissionDenied("Completed projects are read-only.")
286              results = save_new_activity(project, groups, now or run.started_at)
287              for (group, _), count in results.items():
288                  setattr(run, f"{group}_count", getattr(run, f"{group}_count") + count)
289              run.read_count = results.total()
290              run.outcome = RunOutcome.SUCCESS
291              run.finished_at = timezone.now()
292              run.save()
293      except PermissionDenied:
294          raise
295      except Exception as error:
296          record_failure(run, error)
297          raise
298      run.reasons = results
299      return run
```

| Lines | Explanation |
| --- | --- |
| 263 | Four optional inputs. `project=None` means every project |
| 271 | A manager run is only allowed for the active manager of the project. The page checks this too |
| 272 to 273 | Makes a run object in memory. It is not saved yet |
| 276 | Reads the JSON file first. No database is needed for that |
| 277 | Everything inside is saved together, or not at all |
| 278 | Takes the right to write. A second run waits here |
| 280 | Reads the project again. It may have been completed while we waited |
| 286 | Checks and saves all records. `results` counts them |
| 287 | Each key is a pair (group, reason). `_` means "I do not need this value" |
| 288 | Adds the count to `new_count`, `duplicate_count` and so on |
| 289 | All records together |
| 290 to 292 | Marks the run as successful and saves it in the same transaction |
| 295 | Runs after the rollback |
| 296 | Saves a failed run in a new transaction |
| 297 | Passes the error on, so the page or the command can report it |
| 298 | Adds the reasons for the command. They are not stored |

| About this block | |
| --- | --- |
| Purpose | The one place where activity is collected |
| Keywords | Default values, `with`, `transaction.atomic`, `try/except`, f-string |
| Input | Project or `None`, who started it, and a time for tests |
| Processing | Lock, check, save, count |
| Output | A saved `CollectionRun` |
| Connections | Called by the command and by the view `project_collect` |
| Business rule | BR-20 and BR-24 |
| Example | First run on a fresh demo: 46 read, 26 new |
| If removed | Nothing can be collected |
| Common mistakes | Saving the failed run inside the same transaction. The rollback would delete it |

**Transaction in simple words.** You move money from one account to another. Both steps must happen, or none. A transaction gives this promise for database changes.

**Why does the lock come first?** SQLite allows one writer. If two runs read first and write later, one of them fails at once. If both ask for the lock first, the second simply waits.

### 8.3 The loop over all records

**File:** [portal/activities.py](../../../portal/activities.py#L239) · **lines 239 to 252**

```text
239      results = Counter()
240      for build, arguments in records:
241          try:
242              activity = build(lookups, *arguments, now)
243              activity.save()
244          except LeftOut as record:
245              results[record.args] += 1
246          except ValidationError as error:  # For example an ID that is longer than the field.
247              results[(INVALID, " ".join(error.messages))] += 1
248          else:
249              if activity.source_id:
250                  lookups.saved.add((activity.environment_id, activity.source_id))
251              results[(NEW, "Collected")] += 1
252      return results
```

| Lines | Explanation |
| --- | --- |
| 239 | A dictionary that counts. A missing key starts at 0 |
| 240 | `build` is a function: `file_activity` or `pb02_activity` |
| 242 | `*arguments` unpacks the tuple into separate inputs |
| 243 | `full_clean` and the INSERT happen here |
| 244 | The record was refused. `record.args` is (group, reason) |
| 246 | A value does not fit, for example an ID of 65 characters |
| 248 | Runs only if there was no error |
| 250 | Remembers the ID, so a second copy in the same file is a duplicate |
| 251 | Counts it as new |

| About this block | |
| --- | --- |
| Purpose | One bad record must not stop the other 45 |
| Keywords | `Counter`, `for`, `try / except / else`, `*arguments` |
| Input | A list of pairs (function, inputs) |
| Processing | Build, save, count |
| Output | A `Counter` such as `{("new", "Collected"): 26, …}` |
| Connections | `file_activity` and `pb02_activity` |
| Business rule | BR-10: each record is counted exactly once |
| Example | Commit `28d6c3f` has the date 32 December. It is counted as invalid and the loop continues |
| If removed | The first bad record would stop the whole run |
| Common mistakes | Putting `try` around the whole loop instead of inside it |

### 8.4 The command

**File:** [portal/management/commands/collect_project_activities.py](../../../portal/management/commands/collect_project_activities.py#L20) · **lines 20 to 34**

```text
20  def handle(self, *args, **options):
21      project = None
22      if options["project"] is not None:  # An empty value must not mean every project.
23          if not options["project"].strip():
24              raise CommandError("--project needs a project ID, for example PR001.")
25          project = Project.objects.filter(project_id=options["project"]).first()
26          if project is None:
27              raise CommandError(f"There is no project {options['project']}.")
28      try:
29          run = collect_activities(
30              project, RunTrigger.SCHEDULED if options["scheduled"] else RunTrigger.COMMAND,
31          )
32      except Exception as error:
33          # The failed run is already recorded. A non-zero exit code tells the scheduler.
34          raise CommandError(failure_text(error)) from error
```

| Lines | Explanation |
| --- | --- |
| 20 | Django calls this method when you run the command |
| 22 | Only if `--project` was typed |
| 23 | An empty value is an error. Before the review it meant all projects (F13) |
| 27 | A clear message and exit code 1 |
| 30 | The short form of if and else |
| 34 | The schedule sees exit code 1 and knows that the run failed |

| About this block | |
| --- | --- |
| Purpose | Lets the schedule or a person collect without a browser |
| Keywords | `BaseCommand`, `handle`, options, exit code |
| Input | `--project` and `--scheduled` |
| Processing | Finds the project, then calls the service |
| Output | Text on the screen and an exit code |
| Connections | Task Scheduler or cron starts it |
| Business rule | BR-20 and D-02 |
| Example | `manage.py collect_project_activities --project PR001` |
| If removed | Collection would need a signed-in manager, which breaks D-02 |
| Common mistakes | Copying the collection code into the command instead of calling the service |

## Chapter 9. Preventing duplicates

The same activity can arrive twice in three ways.

| Way | Protection |
| --- | --- |
| Twice in the same file | `lookups.saved` is updated after each save |
| In a second run | `lookups.saved` is filled from the database at the start |
| In two runs at the same moment | The write lock, and the database constraint as the last protection |

### 9.1 The unique rule

**File:** [portal/models.py](../../../portal/models.py#L721) · **lines 721 to 725**

```text
721  models.UniqueConstraint(
722      fields=["environment", "source_id"], condition=~models.Q(source_id=""),
723      name="unique_source_activity",
724      violation_error_message="This activity has already been collected.",
725  ),
```

| Lines | Explanation |
| --- | --- |
| 721 | No two rows may have the same values |
| 722 | The pair must be unique. The same ID in another tool is allowed |
| 722 | `~` means not. Rows without an ID are ignored, because meetings use the link instead |

| About this block | |
| --- | --- |
| Purpose | The database itself refuses a duplicate |
| Keywords | `UniqueConstraint`, `Q`, `~` |
| Input | A new row |
| Processing | SQLite looks in an index |
| Output | Saved, or `IntegrityError` |
| Connections | `activities.py` checks first, so this normally never fires |
| Business rule | BR-09 |
| Example | `TR-302` is in the sample file twice. It is saved once |
| If removed | A bug in the Python check could save duplicates |
| Common mistakes | Making only `source_id` unique. Two tools may use the same ID |

**Why not use the commit message?** Two different commits can have the message "Fix test". An ID identifies, a message describes.

**Shared meetings.** PB02 stores one row for each participant. PB12 links each row once. For the project, the page counts different pairs of meeting ID and date, so a meeting with three people is one meeting.

## Chapter 10. Matching projects and employees

### 10.1 A commit or test run

**File:** [portal/activities.py](../../../portal/activities.py#L133) · **lines 133 to 171**

```text
133  def file_activity(lookups, group, record, now):
134      """Turn one commit or test run from the file into an unsaved activity, or raise LeftOut."""
135      project = lookups.projects.get(group["project"])
136      if project is None:
137          raise LeftOut(UNMATCHED, "Unknown project")
138      environment = lookups.environments.get((project.pk, group["type"], group["name"]))
139      if environment is None:
140          raise LeftOut(UNMATCHED, "Environment is not connected")
141      if not isinstance(record, dict):
142          raise LeftOut(INVALID, "Record is not readable")
143      source_id = text(record, "id")
144      if (environment.pk, source_id) in lookups.saved:
145          raise LeftOut(DUPLICATE, "Already collected")
146
147      activity = ProjectActivity(
148          environment=environment, source_id=source_id, summary=text(record, "summary"),
149          occurred_at=event_time(record),
150      )
151      if group["type"] == EnvironmentType.GITHUB:
152          activity.activity_type = ActivityType.COMMIT
153          # A commit without a task is fine. False, 0 or a list is a wrong value.
154          activity.task_key = "" if record.get("task") in (None, "") else text(record, "task")
155      elif group["type"] == EnvironmentType.TESTS:
156          activity.activity_type = ActivityType.TEST_RUN
157          activity.tests_passed = test_count(record, "passed")
158          activity.tests_failed = test_count(record, "failed")
159      else:
160          # A second copy of a meeting or worklog could disagree with the PB-02 record.
161          raise LeftOut(INVALID, "The file may only hold commits and test runs")
162      employee = record.get("employee")
163      if not isinstance(employee, str) or not employee:
164          raise LeftOut(INVALID, "Missing employee")
165      activity.employee_id = lookups.employees.get(employee)  # Exactly, also with its spaces.
166      if activity.employee_id is None:
167          raise LeftOut(UNMATCHED, "Unknown employee")
168      lookups.check_team(project, activity.employee_id)
169      if activity.occurred_at > now:
170          raise LeftOut(SKIPPED, "Has not happened yet")
171      return activity
```

| Lines | Explanation |
| --- | --- |
| 135 | Looks for the project ID in a dictionary. `.get` gives `None` instead of an error |
| 137 | Stops here. The loop counts the reason |
| 138 | Project, type and name must all be equal |
| 143 | `text` refuses a missing, blank or unreadable value |
| 144 | Already collected |
| 147 to 148 | Builds the object, but does not save it |
| 151 | Only commits have a task key |
| 155 | Only test runs have counts |
| 161 | Meetings belong in PB02, not in this file |
| 163 | The employee ID must be text |
| 165 | Finds the employee by the exact ID. `E01` with a space in front is another ID |
| 168 | Open project? On the team? Still active? |
| 169 | Work from the future is not finished |
| 171 | Everything is fine |

| About this block | |
| --- | --- |
| Purpose | Turns one dictionary into one checked activity |
| Keywords | `dict.get`, `raise`, `if / elif / else`, early exit |
| Input | Lookups, the group, the record, the time |
| Processing | All checks in a fixed order |
| Output | An unsaved `ProjectActivity`, or `LeftOut` |
| Connections | `save_new_activity` calls it |
| Business rule | BR-07, BR-08, BR-10, BR-21 |
| Example | Commit `a64e9b0` is by E99. Result: unmatched, "Unknown employee" |
| If removed | Commits and test runs cannot be collected |
| Common mistakes | Giving an unknown record to the project manager "for now". BR-08 forbids guessing |

### 10.2 A meeting or Jira record

**File:** [portal/activities.py](../../../portal/activities.py#L174) · **lines 174 to 216**

```text
174  def pb02_activity(lookups, source, now):
175      """Link one PB-02 meeting or Jira record to its project, or raise LeftOut.
176
177      Only the project ID decides. A name can be changed and then used by another project, so
178      matching by name could show old work to the wrong manager. When the ID is unknown, or the
179      name belongs to a different project today, the origin is unclear and nothing is linked.
180      """
181      if hasattr(source, "project_activity"):
182          raise LeftOut(DUPLICATE, "Already collected")
183      if not source.project_code:
184          raise LeftOut(UNMATCHED, "Project ID is missing")
185      project = lookups.projects.get(source.project_code)
186      if project is None:
187          raise LeftOut(UNMATCHED, "Unknown project")
188      # The link keeps a copy of this name, so the database must be able to store it (BR-10).
189      text({"project name": source.project_name}, "project name")
190      if project.pk not in lookups.names.get(project_name_key(source.project_name), {project.pk}):
191          raise LeftOut(UNMATCHED, "Project ID and name do not agree")
192      meeting = isinstance(source, CalendarMeeting)
193      kind = EnvironmentType.CALENDAR if meeting else EnvironmentType.JIRA
194      # PB-02 does not say which board or calendar was used. The first connected one is recorded.
195      environment = lookups.first_of_type.get((project.pk, kind))
196      if environment is None:
197          raise LeftOut(UNMATCHED, "Environment is not connected")
198      lookups.check_team(project, source.employee_id)
199
200      # The same eligibility as the PB-02 suggestions. A test compares both.
201      local = now.astimezone(SRI_LANKA)
202      if meeting:
203          if source.response_status != MeetingResponse.ACCEPTED:
204              raise LeftOut(SKIPPED, "Meeting was not accepted")
205          if datetime.combine(source.meeting_date, source.end_time, SRI_LANKA) > local:
206              raise LeftOut(SKIPPED, "Has not happened yet")
207          return ProjectActivity(environment=environment, employee_id=source.employee_id,
208                                 activity_type=ActivityType.MEETING, meeting=source,
209                                 source_project_name=source.project_name)
210      if not source.logged_hours and not source.has_activity:
211          raise LeftOut(SKIPPED, "No work was recorded")
212      if source.activity_date > local.date():
213          raise LeftOut(SKIPPED, "Has not happened yet")
214      return ProjectActivity(environment=environment, employee_id=source.employee_id,
215                             activity_type=ActivityType.JIRA, jira_work=source,
216                             source_project_name=source.project_name)
```

| Lines | Explanation |
| --- | --- |
| 181 | `project_activity` exists only if a link is already saved |
| 183 | Without a project ID the origin is unknown: never guess |
| 185 | Finds the project by its ID. An ID never changes |
| 189 | `text` raises `LeftOut` with the group Invalid if the name is missing or unreadable. The result is not needed here |
| 190 | The name belongs to another project today. ID and name do not agree, so the record is left out |
| 192 | True for a meeting, False for Jira work |
| 195 | PB02 does not say which calendar. The first one is recorded (D-09) |
| 201 | PB02 dates are Sri Lanka dates |
| 203 | Only accepted meetings |
| 205 | The meeting must have ended |
| 207 | Saves the link and a copy of the project name. No title, no time, no hours |
| 209 | With the name filled in here, validation also refuses a name longer than 100 characters, and only this record is left out |
| 210 | Hours or activity is needed. `None` and 0 both count as no hours |

| About this block | |
| --- | --- |
| Purpose | Links a PB02 record to its project |
| Keywords | `hasattr`, `isinstance`, `dict.get`, time zone |
| Input | One `CalendarMeeting` or `JiraTaskActivity` |
| Processing | Match by project ID, check the team, check the PB02 rules |
| Output | A link, or `LeftOut` |
| Connections | PB02 tables. `suggestions.py` uses the same eligibility |
| Business rule | BR-03, BR-04, BR-08, BR-25 |
| Example | JT05 has 0 hours and no activity. Result: skipped, "No work was recorded" |
| If removed | The progress page would show no meetings and no worklogs |
| Common mistakes | Matching by project name. A name can be changed and used again |

**What happens after a rename?** Nothing. The project ID stays the same, so old and new work stay with the project.

**What was finding R06?** Line 189 was missing. One record with an unreadable project name then reached the database, the database refused it, and the whole collection stopped. BR-10 says that one bad record never stops the others. Now only this record is counted as invalid.

**What went wrong in the first version?** It matched by project name. The independent review renamed Portal, gave the name *Portal* to a project of M02 and moved E01 there. M02 could then see old work of M01's project. This was finding F01, and it was the most serious one.

### 10.3 The shared team rule

**File:** [portal/activities.py](../../../portal/activities.py#L85) · **lines 85 to 92**

```text
85      def check_team(self, project, employee_pk):
86          """The shared rules: an open project and an employee who is active on its team (D-03)."""
87          if project.is_read_only:
88              raise LeftOut(SKIPPED, "Project is completed")
89          if (project.pk, employee_pk) not in self.team:
90              raise LeftOut(UNMATCHED, "Employee is not on the project team")
91          if not self.team[(project.pk, employee_pk)]:
92              raise LeftOut(SKIPPED, "Assignment is inactive")
```

| Lines | Explanation |
| --- | --- |
| 87 | Completed projects get nothing new |
| 89 | `self.team` is a dictionary with pairs as keys |
| 91 | The value is True for active and False for inactive |

| About this block | |
| --- | --- |
| Purpose | The same three rules for all four kinds of activity |
| Keywords | Tuple as a dictionary key, `in`, `not` |
| Input | Project and employee |
| Processing | Two quick dictionary lookups |
| Output | Nothing, or `LeftOut` |
| Connections | Used by both functions above |
| Business rule | BR-07, BR-19, BR-21, D-03 |
| Example | E02 becomes inactive. Their 3 saved records stay and nothing new is added |
| If removed | A commit of a stranger could appear on the page |
| Common mistakes | Asking the database for each record. 46 records would need 46 queries |

## Chapter 11. Calculating progress

### 11.1 Percentages

**File:** [portal/progress.py](../../../portal/progress.py#L34) · **lines 34 to 38**

```text
34  def percentage(part, whole):
35      """Part of whole as a percentage with one decimal, or None when there is no whole."""
36      if not whole:
37          return None
38      return (Decimal(100) * part / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
```

| Lines | Explanation |
| --- | --- |
| 34 | Two inputs, for example 6 and 10 |
| 36 | 0 is False in Python. This prevents a division by zero |
| 37 | "There is no answer". The page then shows a sentence |
| 38 | Multiplies first, divides, then rounds to one decimal |

| About this block | |
| --- | --- |
| Purpose | One correct percentage for tasks and tests |
| Keywords | `Decimal`, `quantize`, `ROUND_HALF_UP`, `None` |
| Input | Two whole numbers |
| Processing | 100 × part ÷ whole |
| Output | `Decimal("60.0")` or `None` |
| Connections | `task_progress` and `progress_figures` |
| Business rule | BR-11 and BR-14 |
| Example | 1 of 3 gives 33.3 |
| If removed | The same formula would be written twice |
| Common mistakes | Returning 0 for no tasks. 0% means "nothing is done", which is a different fact |

**Why Decimal?** A `float` stores many numbers only approximately. Try `0.1 + 0.2` in Python. `Decimal` is exact for decimal numbers.

### 11.2 Tasks by status

**File:** [portal/progress.py](../../../portal/progress.py#L41) · **lines 41 to 50**

```text
41  def task_progress(project):
42      counts = {value: 0 for value in TaskStatus.values}
43      counts.update(project.tasks.values_list("status").annotate(total=Count("pk")))
44      total = sum(counts.values())
45      return {
46          "total": total,
47          "done": counts[TaskStatus.DONE],
48          "by_status": [(value, label, counts[value]) for value, label in TaskStatus.choices],
49          "completion": percentage(counts[TaskStatus.DONE], total),
50      }
```

| Lines | Explanation |
| --- | --- |
| 42 | Starts every status with 0, so a missing status is shown as 0 |
| 43 | The database groups the tasks by status and counts them |
| 44 | All tasks |
| 48 | A list of (value, label, count) for the page |
| 49 | Done ÷ all |

| About this block | |
| --- | --- |
| Purpose | The task part of the page |
| Keywords | Dictionary comprehension, `values_list`, `annotate`, `sum` |
| Input | A project |
| Processing | One query and one division |
| Output | A dictionary with total, done, by_status and completion |
| Connections | `ProjectTask` from PB11 |
| Business rule | BR-11 and BR-12 |
| Example | 1 To do, 3 In progress, 6 Done gives 60% |
| If removed | AC02 fails |
| Common mistakes | Counting a commit as a finished task. BR-23 forbids it |

## Chapter 12. The Django ORM

**ORM** means Object Relational Mapper. You write Python and Django writes SQL.

| Python | SQL idea |
| --- | --- |
| `Project.objects.all()` | All rows |
| `.filter(status="active")` | `WHERE status = 'active'` |
| `.exclude(source_id="")` | `WHERE NOT …` |
| `.order_by("-finished_at")` | Newest first. The minus sign means descending |
| `.first()` | One row or `None` |
| `.exists()` | Is there at least one? |
| `employee__user` | Two underscores follow a relationship |

A **QuerySet** is a question to the database that has not been asked yet. Django asks only when you need the answer, for example in a `for` loop. You can therefore add filters step by step.

### 12.1 The base question of the page

**File:** [portal/progress.py](../../../portal/progress.py#L53) · **lines 53 to 69**

```text
53  def same_project(link, project):
54      """The linked PB-02 record still belongs to this project.
55
56      Its ID must fit. Its name must be the one it had when it was linked, so renaming the project
57      hides nothing, or the project's name today. Any other name means the record was corrected.
58      """
59      name = f"{link}__project_name"
60      return Q(**{f"{link}__project_code": project.project_id}) & (
61          Q(**{name: F("source_project_name")}) | Q(**{f"{name}__iexact": project.name})
62      )
63
64
65  def finished(now):
66      """The meeting has ended, as in the PB-02 suggestions."""
67      return Q(meeting__meeting_date__lt=now.date()) | Q(
68          meeting__meeting_date=now.date(), meeting__end_time__lte=now.time(),
69      )
```

| Lines | Explanation |
| --- | --- |
| 53 | `link` is `meeting` or `jira_work`, so one function serves both |
| 60 | The linked record must still carry this project's ID |
| 61 | Its name is the one from the time of linking. So renaming the project hides nothing |
| 61 | Or its name is the project's name today, in capitals or not |
| 65 | The meeting has ended. PB02 uses the same rule |

**Why check again when showing?** A PB02 record can be corrected after collection. If it now belongs to another project, its title and hours are none of this manager's business. This was finding F02.

**File:** [portal/progress.py](../../../portal/progress.py#L78) · **lines 78 to 89**

```text
78      return ProjectActivity.objects.filter(environment__project=project).filter(
79          Q(meeting__isnull=True)
80          | Q(meeting__response_status=MeetingResponse.ACCEPTED) & finished(now) & same_project("meeting", project),
81          Q(jira_work__isnull=True) | same_project("jira_work", project),
82          Q(jira_work__isnull=True) | Q(jira_work__logged_hours__gt=0) | Q(jira_work__has_activity=True),
83      ).annotate(
84          day=Coalesce(
85              TruncDate("occurred_at", tzinfo=SRI_LANKA), "meeting__meeting_date", "jira_work__activity_date",
86          ),
87          # A Jira record has a date but no time.
88          clock=Coalesce(TruncTime("occurred_at", tzinfo=SRI_LANKA), "meeting__start_time"),
89      )
```

| Lines | Explanation |
| --- | --- |
| 78 | Activity → environment → project |
| 79 | Either it is not a meeting, or the next line must be true. The sign `\|` means or |
| 80 | Still accepted, finished, and still of this project. The sign `&` means and |
| 81 | Jira work must still belong to this project |
| 82 | Either it is not Jira work, or it still has hours or activity |
| 84 | Takes the first value that is not empty: commit date, meeting date or Jira date |
| 88 | The same for the time. Jira work has none |

| About this block | |
| --- | --- |
| Purpose | One definition of "activity that counts", used by every figure |
| Keywords | `filter`, `Q`, `\|`, `annotate`, `Coalesce`, `TruncDate` |
| Input | A project |
| Processing | Joins the two PB02 tables and adds two calculated columns |
| Output | A QuerySet |
| Connections | Totals, team table and recent list all start here |
| Business rule | BR-03, BR-04, BR-25 |
| Example | A meeting is cancelled after collection. It disappears from the page and from the suggestions |
| If removed | Every figure would need its own filter, and they could disagree |
| Common mistakes | Writing `and` or `or` between `Q` objects. Use `&` and `\|` |

## Chapter 13. Aggregation and filtering

**Aggregation** turns many rows into one number: count, sum or maximum.

### 13.1 Counting in the database

**File:** [portal/progress.py](../../../portal/progress.py#L19) · **lines 19 to 31**

```text
19  COMMITS = Q(activity_type=ActivityType.COMMIT)
20  WORKLOGS = Q(activity_type=ActivityType.JIRA, jira_work__logged_hours__gt=0)
21  JIRA_WITHOUT_HOURS = Q(activity_type=ActivityType.JIRA) & ~Q(jira_work__logged_hours__gt=0)
22  MEETINGS = Q(activity_type=ActivityType.MEETING)
23  TEST_RUNS = Q(activity_type=ActivityType.TEST_RUN)
24
25  ACTIVITY_COUNTS = {
26      "commits": Count("pk", filter=COMMITS),
27      "worklogs": Count("pk", filter=WORKLOGS),
28      "logged_hours": Sum("jira_work__logged_hours", filter=WORKLOGS, default=Decimal("0.00")),
29      "without_hours": Count("pk", filter=JIRA_WITHOUT_HOURS),
30      "test_runs": Count("pk", filter=TEST_RUNS),
31  }
```

| Lines | Explanation |
| --- | --- |
| 19 | A condition with a name |
| 20 | Jira work with hours above 0. `gt` means greater than |
| 21 | Jira work that has activity but no hours |
| 26 | Counts only rows that match the condition |
| 28 | Adds the hours in the PB02 table. `default` is used when there are no rows |

| About this block | |
| --- | --- |
| Purpose | The same counting rules for the project and for each employee |
| Keywords | `Q`, `Count`, `Sum`, `filter`, `default` |
| Input | The QuerySet of chapter 12 |
| Processing | SQLite counts all types in one query |
| Output | Numbers |
| Connections | `progress_figures` and `team_activity` |
| Business rule | BR-13 and BR-22 |
| Example | 3.00 + 2.00 + 4.00 + 2.50 = 11.50 h |
| If removed | Python would load all rows and count them, which becomes slow |
| Common mistakes | Adding meeting hours here. Only Jira worklogs have hours on this page |

`aggregate` gives one result for all rows. `annotate` adds a result to each row or group. The team table uses `annotate` with `values("employee_id")`, so each employee gets one group.

### 13.2 All figures together

**File:** [portal/progress.py](../../../portal/progress.py#L142) · **lines 142 to 170**

```text
142  @transaction.atomic
143  def progress_figures(project):
144      """Every figure on the page, read from one consistent view of the database."""
145      now = timezone.localtime(timezone=SRI_LANKA)
146      activity = visible_activity(project, now)
147      tests = activity.filter(TEST_RUNS).aggregate(
148          passed=Sum("tests_passed", default=0), failed=Sum("tests_failed", default=0),
149      )
150      tests["executed"] = tests["passed"] + tests["failed"]
151      tests["pass_rate"] = percentage(tests["passed"], tests["executed"])
152      # Two people in one meeting are two activities but still one meeting.
153      meetings = activity.filter(MEETINGS).values("meeting__meeting_id", "meeting__meeting_date").distinct().count()
154      team = team_activity(project, activity)
155      recent = [
156          describe(row) for row in activity.select_related("employee__user", "meeting", "jira_work").order_by(
157              *NEWEST_FIRST,
158          )[:RECENT_LIMIT]
159      ]
160      return {
161          "tasks": task_progress(project),
162          "activity": {**activity.aggregate(**ACTIVITY_COUNTS), "meetings": meetings},
163          "tests": tests,
164          "team": team,
165          "assigned_count": sum(member["is_active"] for member in team),
166          "recent": recent,
167          "latest": recent[0] if recent else None,
168          "has_source": project.environments.filter(environment_type__in=ACTIVITY_TYPES).exists(),
169          **last_runs(project),
170      }
```

| Lines | Explanation |
| --- | --- |
| 142 | A decorator. All queries see the same moment, even if a collection finishes between them |
| 145 to 146 | The local time in Sri Lanka decides whether a meeting has finished |
| 147 | Adds passed and failed over all runs |
| 151 | Uses the same function as the tasks |
| 153 | Counts different pairs of meeting ID and date |
| 155 to 159 | Sorts, takes 10 rows and prepares their text |
| 162 | `**` copies the entries of one dictionary into another |
| 169 | Adds `last_success` and `last_failure` |

| About this block | |
| --- | --- |
| Purpose | Gives the page everything it needs in one dictionary |
| Keywords | Decorator, `aggregate`, `distinct`, slicing `[:10]`, `**` |
| Input | A project |
| Processing | A fixed number of queries. A collection is different: it needs more queries when it saves more |
| Output | A dictionary with ten keys: eight from here and two from `last_runs` |
| Connections | The view passes it to the template |
| Business rule | BR-11 to BR-15, BR-24 |
| Example | `figures["tests"]["pass_rate"]` is `Decimal("92.0")` |
| If removed | The page has no figures |
| Common mistakes | Averaging the pass rates of runs. Add the tests first, then divide once |

**Why not average?** Run A: 1 of 1 passed, 100%. Run B: 0 of 99 passed, 0%. The average says 50%. The truth is 1 of 100, which is 1%.

### 13.3 When a project is Delayed

**File:** [portal/models.py](../../../portal/models.py#L512) · **lines 512 to 516**

```text
512  @property
513  def is_delayed(self):
514      """PB12-BR-26: the end date has passed in Sri Lanka and the project is not completed."""
515      today = timezone.localdate(timezone=ZoneInfo("Asia/Colombo"))
516      return not self.is_read_only and self.end_date is not None and self.end_date < today
```

| Lines | Explanation |
| --- | --- |
| 512 | `@property` lets a template write `project.is_delayed` without brackets |
| 515 | Today's date in Sri Lanka. The server itself counts in UTC, which is 5 hours and 30 minutes behind |
| 516 | Three conditions: not completed, an end date exists, and the end date is before today |

| About this block | |
| --- | --- |
| Purpose | Decides in one place whether a project is late |
| Keywords | `@property`, `and`, `is not None`, time zone |
| Input | The saved status and the end date of the project |
| Processing | Compares two dates. Nothing is saved |
| Output | `True` or `False` |
| Connections | `project_status.html`, used by the project list, the project page and the progress page |
| Business rule | BR-26. D-12 is not confirmed by the BA |
| Example | End date 18 December, status Active. At 23:59 on 18 December the answer is False, at 00:00 on 19 December it is True |
| If removed | No page can show Delayed, and AC03 is not met |
| Common mistakes | Using `date.today()`. Between 00:00 and 05:30 in Sri Lanka a server in UTC still has the day before |

**Why a property and not a column?** The answer changes at midnight without anybody saving the project. A stored value would be wrong the next morning.

**Why does it look at the whole project?** Tasks have no due date. AC03 says "items", so the BA must confirm this reading (D-12, finding R01).

# Part 4: The page

## Chapter 14. Views

A **view** is a function that receives a request and returns a response.

### 14.1 Showing the page

**File:** [portal/views.py](../../../portal/views.py#L572) · **lines 572 to 581**

```text
572  @role_required("manager")
573  @require_safe
574  def project_progress(request, project_id):
575      """Viewing only reads. Collection runs on the schedule or through project_collect."""
576      project = managed_project(request.user, project_id)
577      if project is None:
578          return project_denied(request)
579      return render(request, "portal/project_progress.html", {
580          **workspace_identity(request.user), "project": project, **progress_figures(project),
581      })
```

| Lines | Explanation |
| --- | --- |
| 572 | A decorator from PB11. It runs before the view and checks sign-in and role |
| 573 | Only GET and HEAD are allowed. POST gets 405 |
| 574 | `project_id` comes from the address |
| 576 | The project, but only if this manager owns it |
| 578 | The 403 page |
| 579 | Fills the template with values and returns HTML |
| 580 | Adds all figures to the values |

| About this block | |
| --- | --- |
| Purpose | Answers "View progress" |
| Keywords | Decorator `@`, `request`, `render`, `None` |
| Input | The request and the project ID |
| Processing | Check, calculate, render |
| Output | An HTML page or 403 |
| Connections | `permissions.py`, `progress.py`, the template |
| Business rule | BR-16 and BR-20: viewing never changes business data |
| Example | M01 opens PR003, which belongs to M02: 403 |
| If removed | The button leads to an error |
| Common mistakes | Using `Project.objects.get(project_id=…)`. Every manager could then open every project |

### 14.2 Collecting with the button

**File:** [portal/views.py](../../../portal/views.py#L584) · **lines 584 to 610**

```text
584  @role_required("manager")
585  @require_POST
586  def project_collect(request, project_id):
587      project = managed_project(request.user, project_id)
588      if project is None:
589          return project_denied(request)
590      if project.is_read_only:
591          messages.error(request, READ_ONLY_PROJECT)
592          return progress_redirect(project)
593      try:
594          run = collect_activities(project, RunTrigger.MANAGER, request.user)
595      except PermissionDenied:
596          # While this request waited, the project was completed or is no longer the manager's own.
597          project = managed_project(request.user, project_id)
598          if project is None or not project.is_read_only:
599              return project_denied(request)
600          messages.error(request, READ_ONLY_PROJECT)
601      except (SampleFileError, DatabaseError, ValidationError) as error:
602          # A persistent lock can prevent even the separate failure record.
603          messages.error(request, f"Activity was not collected. {failure_text(error)}")
604      except Exception:
605          logger.exception("Unexpected collection failure for %s", project.project_id)
606          messages.error(request, "Activity was not collected. Please try again or contact the administrator.")
607      else:
608          messages.add_message(request, messages.SUCCESS if run.new_count else messages.INFO,
609                               collection_message(run))
610      return progress_redirect(project)
```

| Lines | Explanation |
| --- | --- |
| 585 | A link or a page reload can never start a collection |
| 587 | The same ownership check as before |
| 590 | A completed project is refused, even if someone sends the request by hand |
| 594 | Calls the shared service and records who pressed the button |
| 595 to 600 | The service checks again after waiting for the database. If the project was completed in the meantime, its manager reads why. Everybody else gets Access denied |
| 601 | Known problems become a message |
| 608 | Stores one message for the next page. Green for new records, blue for none |

| About this block | |
| --- | --- |
| Purpose | Collects one project for its manager |
| Keywords | `POST`, `try / except / else`, `messages`, `redirect` |
| Input | The request and the project ID |
| Processing | Check, collect, prepare a message |
| Output | A redirect to the progress page |
| Connections | `activities.py` |
| Business rule | BR-16, BR-19, BR-20 |
| Example | "3 new activities collected. 18 already collected. Left out: 3 invalid, 2 unmatched, 5 skipped." |
| If removed | Managers must wait for the next schedule |
| Common mistakes | Returning the page directly. Then a reload would send the form again |

**Post, Redirect, Get.** After a POST the server answers "go to this address". The browser then makes a GET. Reloading repeats only the GET, which is harmless.

## Chapter 15. URLs

**File:** [portal/urls.py](../../../portal/urls.py#L50) · **lines 50 to 51**

```text
50  path("manager/projects/<str:project_id>/progress/", views.project_progress, name="project_progress"),
51  path("manager/projects/<str:project_id>/progress/collect/", views.project_collect, name="project_collect"),
```

| Part | Explanation |
| --- | --- |
| `path(` | Connects one address to one view |
| `<str:project_id>` | A variable part. `PR001` is given to the view as `project_id` |
| `name="project_progress"` | A name for templates: `{% url 'portal:project_progress' project.project_id %}` |

| About this block | |
| --- | --- |
| Purpose | Tells Django which function answers which address |
| Keywords | `path`, converter `str:`, `name` |
| Input | The address in the browser |
| Processing | Django compares it with each line from top to bottom |
| Output | A call of the view |
| Connections | `views.py` and every link in the templates |
| Business rule | BR-20: reading and collecting have different addresses |
| Example | `/manager/projects/PR001/progress/` |
| If removed | 404, and templates with the name fail |
| Common mistakes | Typing addresses by hand in templates. With names, an address can change in one place |

## Chapter 16. Templates

A **template** is HTML with two kinds of marks.

| Mark | Meaning | Example |
| --- | --- | --- |
| `{{ value }}` | Print a value | `{{ project.name }}` |
| `{% tag %}` | Do something | `{% if %}`, `{% for %}` |
| `\|filter` | Change a value before printing | `{{ hours\|floatformat:2 }}` |

### 16.1 The task section

**File:** [portal/templates/portal/project_progress.html](../../../portal/templates/portal/project_progress.html#L48) · **lines 48 to 61**

```text
48      <h2 id="progress-title">Task progress</h2>
49      {% if tasks.total %}
50          <div class="completion">
51              <p><strong>{{ tasks.completion|floatformat }}%</strong> complete. {{ tasks.done }} of {{ tasks.total }} task{{ tasks.total|pluralize }} done.</p>
52              <progress max="100" value="{{ tasks.completion }}" aria-label="Tasks done">{{ tasks.completion|floatformat }}%</progress>
53          </div>
54          <dl class="day-totals task-totals">
55              {% for value, label, count in tasks.by_status %}
56                  <div><dt>{{ label }}</dt><dd>{{ count }}</dd></div>
57              {% endfor %}
58          </dl>
59      {% else %}
60          <p class="section-empty">No tasks yet. Completion is calculated once the project has tasks.{% if not project.is_read_only %} Collecting activity does not add tasks. <a class="text-link" href="{% url 'portal:project_detail' project.project_id %}#tasks">Add a task or use Load Jira tasks</a>{% endif %}</p>
61      {% endif %}
```

| Lines | Explanation |
| --- | --- |
| 49 | 0 is False, so this part is shown only if tasks exist |
| 51 | `floatformat` removes a useless `.0`, so 60.0 becomes 60 |
| 52 | A standard HTML element for a bar. `aria-label` names it for screen readers |
| 55 | Repeats the box for each status |
| 60 | The sentence for a project without tasks. Collecting adds no tasks, so an open project gets a link to the task section of the project page |

| About this block | |
| --- | --- |
| Purpose | Shows completion and the three statuses |
| Keywords | `if`, `for`, `else`, filter, `pluralize` |
| Input | The dictionary `tasks` from `progress_figures` |
| Processing | Prints values. It does not calculate |
| Output | HTML |
| Connections | Chapter 11 and the CSS of chapter 17 |
| Business rule | BR-11 and BR-12 |
| Example | "**60%** complete. 6 of 10 tasks done." |
| If removed | The manager cannot see completion |
| Common mistakes | Calculating in the template. Rules belong in `progress.py`, where tests can reach them |

### 16.2 Project status, Delayed and the collection button

**File:** [portal/templates/portal/project_progress.html](../../../portal/templates/portal/project_progress.html#L11) · **lines 11 to 17**

```text
11          {% include "portal/project_status.html" %}
12          {% if not project.is_read_only %}
13              <form method="post" class="work-save" action="{% url 'portal:project_collect' project.project_id %}">
14                  {% csrf_token %}
15                  <button type="submit" class="back">Collect activity</button>
16              </form>
17          {% endif %}
```

| Lines | Explanation |
| --- | --- |
| 11 | Inserts a small template, shown below. The project list and the project page use the same one |
| 12 | Completed projects show no button |
| 13 | A form, because collecting changes data |
| 14 | A secret value that proves the form came from this site |

**File:** [portal/templates/portal/project_status.html](../../../portal/templates/portal/project_status.html#L1) · **line 1**

```text
1  <span class="status-line"><span class="badge {{ project.status }}">{{ project.get_status_display }}</span>{% if project.is_delayed %} <span class="badge delayed" title="The project end date has passed">Delayed</span>{% endif %}</span>
```

It shows the saved status. If `project.is_delayed` is true, it adds a second label with the word Delayed. The saved status never changes. `title` shows the reason when the mouse rests on the label.

**What is CSRF?** Another website could contain a hidden form that sends a request to the portal with your cookies. It cannot know the secret token, so Django refuses it.

**Automatic escaping.** If a commit message contains `<script>`, Django prints it as harmless text. Never turn this off with the filter `safe` for text from outside.

## Chapter 17. CSS and responsive design

PB12 reuses the PB11 sections and the PB04 number boxes. Only a few new rules were needed.

**File:** [portal/static/portal/portal.css](../../../portal/static/portal/portal.css#L635) · **lines 635 to 638**

```text
635  @media (max-width: 680px) {
636      .completion { padding-inline: 16px; }
637      .activity-totals { margin-inline: 16px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
638  }
```

| Lines | Explanation |
| --- | --- |
| 635 | These rules apply only to narrow screens |
| 636 | Less space at the left and right |
| 637 | Two equal columns. `minmax(0, 1fr)` lets a box become smaller than its text |

**Tables on a phone.** A wide table does not fit. Below 920 px the existing CSS turns each row into a card. The column name comes from the HTML attribute `data-label`. This is why each cell has one.

| Width | Layout |
| --- | --- |
| 1366 px | Normal tables, five boxes in one row |
| 768 px | Each table row is a card |
| 320 px | Boxes in two columns, buttons below each other |

**Common mistakes.** Using a fixed width such as `width: 600px`. Using colour alone to show a state. Each badge on the page also has text.

## Chapter 18. Authentication and permissions

| Word | Question | Example |
| --- | --- | --- |
| Authentication | Who are you? | Sign in as M01 |
| Authorisation | What may you do? | M01 may open PR001, but not PR003 |

**File:** [portal/permissions.py](../../../portal/permissions.py#L36) · **lines 36 to 40**

```text
36  def managed_project(user, project_id):
37      """Return the project only to its own manager. Missing and forbidden look the same."""
38      if portal_role(user) != "manager":
39          return None
40      return visible_projects(user).filter(project_id=project_id).first()
```

| Lines | Explanation |
| --- | --- |
| 38 | An employee never gets a project here |
| 40 | Starts with the manager's own projects, then looks for the ID. `.first()` gives `None` if it is not there |

| About this block | |
| --- | --- |
| Purpose | One secure way to find a project |
| Keywords | `filter`, `first`, `None` |
| Input | The user and a project ID from the address |
| Processing | Searches only inside the allowed projects |
| Output | The project or `None` |
| Connections | All PB11 and PB12 project views |
| Business rule | BR-16 |
| Example | PR003 for M01 gives `None`. PR999 gives `None` too |
| If removed | Each view would need its own check, and one could be forgotten |
| Common mistakes | Only hiding a link. Anyone can type an address, so the server must check |

**Why the same answer for PR003 and PR999?** If one said "forbidden" and the other "not found", a person could find out which projects exist.

## Chapter 19. Privacy

Draft timesheets are private (AC03). PB12 protects them by design: the collection and progress files do not import any timesheet model. Code cannot leak what it never reads.

| Also left out | Why |
| --- | --- |
| Names in "left out" messages | They could belong to another manager's team |
| Meetings without a certain project | They may be personal, or belong to another manager |
| PB02 records that were corrected to another project | They are not this manager's business any more |
| Rankings and scores | Counting commits says nothing about good work |
| Screenshots, keystrokes, browser history | Not needed for project progress |

A test proves this. It records every database question of the page and fails if one names a timesheet table. You can read it in chapter 22.

## Chapter 20. From a click to a page

You select **View progress** for PR001. This happens:

| Step | Where | What |
| ---: | --- | --- |
| 1 | Browser | Sends `GET /manager/projects/PR001/progress/` with the session cookie |
| 2 | Django middleware | Finds the signed-in user from the cookie |
| 3 | `urls.py` | Finds the view `project_progress` |
| 4 | `role_required` | Signed in? Manager? |
| 5 | `require_safe` | Is it a GET? |
| 6 | `managed_project` | Does PR001 belong to this manager? |
| 7 | `progress_figures` | Asks the database and calculates |
| 8 | Template | Puts the values into HTML |
| 9 | Browser | Receives status 200, loads the CSS and draws the page |

**Request** means what the browser sends. **Response** means what the server returns. The whole way is the **request and response lifecycle**.

| Status | Meaning | When in PB12 |
| ---: | --- | --- |
| 200 | OK | Own project |
| 302 | Go to another address | Signed out, or after collecting |
| 403 | Forbidden | Other project, employee, or missing CSRF token. Django checks the token before the view runs, so even a signed-out POST without a token gets 403 |
| 405 | Wrong method | GET on the collect address |

# Part 5: Quality

## Chapter 21. Integration with earlier stories

| Story | What PB12 takes | What PB12 must never do |
| --- | --- | --- |
| PB01 | Accounts, roles, reporting lines | Change them |
| PB02 | Meetings and Jira work | Copy them or change suggestions |
| PB03 | Nothing | Confirm, edit or reject entries |
| PB04 | The look of the totals | Send a week or open a draft |
| PB11 | Projects, tools, team, tasks | Change a task's status |

**One activity, two uses.** Jira record JT01 has 3.00 h. The progress page shows it under "Hours logged in Jira". The timesheet shows it as a suggestion. Only when the employee confirms it does it become recorded time. The two numbers are never added.

**Commit and Jira task.** Commit `9f2c41a` names JT01. It is evidence that something was done. It adds no hours, so the 3.00 h are not counted twice.

**Three small PB11 changes.** The project list and the project page show Delayed beside the saved status. Load Jira tasks leaves out records with the ID of another project, and restricts the fallback for records without IDs. See the final review below. And an environment with collected activity keeps its project, type and name. Otherwise later records would no longer match, because the file uses the old name. A second environment with the old name could even collect the same commits again.

## Chapter 22. Automated testing

A **test** is code that runs your code and checks the result. An **assertion** is one check, for example `assertEqual(a, b)`.

| Step | Name | Meaning |
| --- | --- | --- |
| 1 | Arrange | Prepare data |
| 2 | Act | Run the code |
| 3 | Assert | Compare with the expected result |

Django creates a separate empty database for tests and removes it afterwards. Your real data is never touched.

### 22.1 A small unit test

**File:** [portal/test_pb12_progress.py](../../../portal/test_pb12_progress.py#L34) · **lines 34 to 41**

```text
34      def test_percentages(self):
35          """AC02"""
36          for part, whole, expected in (
37              (0, 0, None), (0, 1, "0.0"), (1, 1, "100.0"), (6, 10, "60.0"), (92, 100, "92.0"),
38              (1, 3, "33.3"), (2, 3, "66.7"), (1, 16, "6.3"), (199, 200, "99.5"), (0, 5, "0.0"),
39          ):
40              with self.subTest(part=part, whole=whole):
41                  self.assertEqual(percentage(part, whole), expected and Decimal(expected))
```

| Lines | Explanation |
| --- | --- |
| 36 | One test with ten examples |
| 37 | Special cases first: nothing, zero and all |
| 40 | If one example fails, the others still run |
| 41 | `expected and Decimal(expected)` keeps `None` as `None` |

| About this block | |
| --- | --- |
| Purpose | Proves the rounding rule |
| Keywords | `subTest`, `assertEqual`, tuple |
| Input | Parts and wholes |
| Processing | Calls `percentage` |
| Output | Pass or fail |
| Connections | Chapter 11 |
| Business rule | BR-11, BR-14 |
| Example | 1 of 16 must be 6.3, not 6.2 |
| If removed | Someone could change the rounding without noticing |
| Common mistakes | Testing only a normal case such as 6 of 10 |

### 22.2 A privacy test

**File:** [portal/test_pb12_progress.py](../../../portal/test_pb12_progress.py#L459) · **lines 459 to 465**

```text
459      def test_page_reads_no_timesheet_table(self):
460          self.collect()
461          private = [model._meta.db_table for model in (Timesheet, TimesheetSuggestion, ManualTimesheetEntry)]
462          with CaptureQueriesContext(connection) as queries:
463              self.client.get(url())
464          for query in queries.captured_queries:
465              self.assertFalse([table for table in private if table in query["sql"]], query["sql"])
```

| Lines | Explanation |
| --- | --- |
| 461 | The names of the private tables |
| 462 | Records every SQL question |
| 463 | A test browser opens the page |
| 465 | No question may contain a private table name |

| About this block | |
| --- | --- |
| Purpose | Checks draft privacy under AC03 |
| Keywords | Test client, context manager, list comprehension |
| Input | The progress page of PR001 |
| Processing | Opens the page and reads the SQL |
| Output | Pass or fail |
| Connections | Views, progress service, template |
| Business rule | BR-18 |
| Example | If someone adds approved hours to the page, this test fails |
| If removed | A later change could leak a draft |
| Common mistakes | Checking only that the word "draft" is missing from the page |

### 22.3 Running the tests

```powershell
.\.venv\Scripts\python.exe manage.py test                            # all 476
.\.venv\Scripts\python.exe manage.py test portal.test_pb12_progress  # one file
.\.venv\Scripts\python.exe manage.py test --verbosity 2              # with names
```

| Kind | Example in PB12 |
| --- | --- |
| Unit test | `test_percentages` |
| Database test | `test_same_activity_twice_is_refused` |
| View test | `test_managers_open_only_their_own_projects` |
| Integration test | `test_complete_scenario`, from project setup to a submitted week |
| Regression test | The 346 tests of earlier stories |

**How good are the tests?** 42 faults were put into copies of the code on purpose, for example "no duplicate check". The tests find all 42. An earlier run with 30 faults missed one, so one test was corrected. Later a new set of 52 faults was tried, and the tests found only 45. Seven rules work but have no test of their own. This is the known limitation R10. Even so, the independent review found ten faults that no test had looked for. Tests only prove what they check.

## Chapter 23. Manual testing

Automated tests do not see whether a page is clear or pleasant. QA therefore also tests by hand with the [manual checklist](../04-Testing/Manual-Testing-Checklist.xlsx).

A good manual test has an ID, a precondition, steps, an expected result, an actual result, evidence and a status. Write the actual result before you decide whether it passed. If it failed, add a defect with the steps to repeat it.

## Chapter 24. Debugging

Read the **last line** of a Python error first. It names the problem. The lines above show the way to it.

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `no such table: portal_projectactivity` | Migration 0011 is not applied | Run `manage.py migrate` |
| `no such column: … project_code` | The project ID columns from 0012 are missing | Back up the database, run `manage.py migrate` and `manage.py load_pb02_data` |
| `NoReverseMatch` | A wrong name in `{% url %}` | Compare it with `urls.py` |
| `TemplateDoesNotExist` | Wrong file name or folder | Check `portal/templates/portal/` |
| 403 after Collect activity | Wrong manager, or the CSRF token is missing | Check the account and `{% csrf_token %}` |
| 405 | GET was used instead of POST | Use the button, not the address bar |
| `IntegrityError` with a sentence such as "The source record belongs to another project" | Code skipped validation and a trigger refused it. The sentence comes from the trigger, its name is not shown | Search for the sentence in `portal/migrations` |
| A commit is missing | It was left out | Run the command and read the reasons |
| "Project ID is missing" | A PB02 record from before migration 0012, or one whose project is not certain | Run `manage.py load_pb02_data`. It says how many records stay without an ID |
| "Test counts are too large" | More than 1,000,000 in one run | Correct the sample file |
| "Environment is not connected" | The name is different by one letter or a capital | Compare it with `pb12_data.json` |
| Completion does not change | Tasks are not Done | Remember: commits never change completion |
| "No tasks yet" after a successful collection | Collecting adds no tasks | Use Load Jira tasks on the project page, or add a task |
| The page shows old figures | No collection since then | Look at "Last successful collection" |

**A useful method.** Make the problem small. Ask one question at a time in the shell.

```text
.\.venv\Scripts\python.exe manage.py shell
>>> from portal.models import ProjectActivity, CollectionRun
>>> ProjectActivity.objects.filter(environment__project__project_id="PR001").count()
>>> CollectionRun.objects.order_by("-finished_at").first()
```

These lines only read. Do not call `.delete()` or `.update()` on the shared database.

**Example.** The manager says: "Maya's commit is missing on Portal." Run the command. It prints `unmatched: Employee is not on the project team (2)`. Open the project page. Maya is not in the team. Add her and collect again. The commit appears.

## Chapter 25. Git and GitHub

| Word | Meaning |
| --- | --- |
| Repository | The project folder with its history |
| Commit | A saved step with a message |
| Branch | A separate line of work, here `feature/pb12-activity-monitoring` |
| Push | Send commits to GitHub |
| Pull request | Ask the team to review and merge a branch |
| Merge | Join a branch into `main` |

```powershell
git status                 # What changed?
git diff                   # What exactly changed?
git log --oneline -8       # The last steps
git diff main --stat       # Everything PB12 changed
```

| Rule | Reason |
| --- | --- |
| Never work directly on `main` | `main` must always work |
| Never use force push | It can delete other people's work |
| Never commit `db.sqlite3` or a copy such as `db.sqlite3.backup-pb12` | It holds local data and password hashes |
| One topic for each commit | It is easier to review and to undo |

The PB12 branch is on GitHub. The pull request and the merge into `main` still need Sanjay's approval.

# Part 6: Presentation

## Chapter 26. Demonstration

Use the detailed script in the [Demo and viva guide](Demo-and-Viva-Guide.md). Remember this short order:

1. **Story.** Say the problem in one sentence.
2. **Setup.** Show the project page: tools, team, tasks.
3. **Collect.** Run the command, or select Collect activity.
4. **Read.** Explain each section of the progress page.
5. **Repeat.** Collect again. "No new activity found" proves there are no duplicates.
6. **Protect.** Sign in as M02 and open PR001. Access denied.
7. **Privacy.** Show an employee's draft. It is not on the progress page.
8. **Honest end.** Name the limitations and the open decisions.

## Chapter 27. Viva questions and answers

Cover the answers and try first. Short and correct is better than long.

### The story

**1. What does PB12 do?**
It collects activity from sample GitHub, Jira, calendar and test data, links it to the right project and employee, and shows the manager one progress page.

**2. Who uses it?**
Managers view progress and may collect. The schedule collects automatically. Employees see nothing new.

**3. Why is it useful?**
The manager sees tasks, activity and test results in one place and can notice a delay earlier.

**4. Does it use the real GitHub or Jira?**
No. It uses sample data. Real connections are outside this story.

**5. What are the three acceptance criteria?**
Collect four kinds of activity correctly and only once. Show tasks, completion, activity, tests and recent work. Keep draft timesheets private.

### Design

**6. Why is the logic in services and not in views?**
The schedule, the command and the button need the same rules. A service is written once and can be tested without a browser.

**7. Why do meetings have no copy in your table?**
PB02 already stores them. Two copies could disagree. I store a one-to-one link.

**8. Why one activity table and not four?**
One duplicate rule and one recent list are enough. A check constraint says which fields each type may use.

**9. Why is the project not stored in `ProjectActivity`?**
The environment belongs to one project. Storing it twice could create a contradiction.

**10. What is the difference between ForeignKey and OneToOneField?**
With a ForeignKey, many rows can point to the same row. With a OneToOneField, only one can.

**11. What does `on_delete=PROTECT` do?**
It refuses to delete a record that is still used.

**12. Why did you save collection runs?**
The page must show when data was last collected. The newest activity does not tell this, because a run can find nothing new.

### Collecting

**13. How do you prevent duplicates?**
The service checks saved IDs. The write lock orders simultaneous runs. A unique constraint in the database is the last protection.

**14. What happens if two collections start at the same time?**
The second waits for the write lock. It never saves the same activity again. If it covers more projects, it can still find new activity there. Both runs are recorded.

**15. How do you match an employee?**
By the exact employee ID, such as E01. The employee must also be on the project team.

**16. What happens with an unknown employee?**
The record is counted as unmatched and not saved. It is never given to someone else.

**17. What happens if a project is renamed?**
Nothing. Everything matches by project ID, and an ID never changes. The first version used the name for meetings and Jira work. The independent review showed that this was unsafe.

**18. What is a transaction?**
A group of database changes that are saved together or not at all.

**19. One record has a wrong date. Does the collection stop?**
No. It is counted as invalid and the other records continue.

**20. The whole file is damaged. What then?**
Nothing is saved. A failed run with its reason is recorded, and the page shows the earlier figures with a warning.

**21. How does the schedule work?**
The operating system runs `collect_project_activities --scheduled` every 15 minutes. It needs no signed-in manager and no web server. It is prepared but not registered yet.

**22. Why not Celery?**
It would need another service. One short command every 15 minutes does not justify that.

### Calculating

**23. How is completion calculated?**
Done tasks divided by all tasks, times 100, with one decimal.

**24. What if there are no tasks?**
The page says "No tasks yet". 0% would be wrong, and dividing by zero is impossible.

**25. Can a commit finish a task?**
No. Only the task status decides. A commit is evidence, not completion.

**26. Why do you use Decimal?**
It is exact for decimal numbers, and I control the rounding.

**27. How is the pass rate calculated for several runs?**
All passed tests divided by all executed tests. I do not average the percentages.

**28. Why are hours in Jira not the same as timesheet hours?**
Jira hours are what was logged in the tool. Timesheet hours are what the employee confirmed.

### Security and privacy

**29. How do you stop one manager from opening another manager's project?**
`managed_project` searches only among the manager's own projects. The server checks this on every request.

**30. Why is collecting a POST request?**
It changes business data. GET must be safe, so a reload or a link cannot start it.

**31. What is a CSRF token?**
Django compares a token submitted by the form with the expected value for the browser. A missing or invalid token causes the POST to be refused.

**32. How do you know drafts are private?**
The code imports no timesheet model, and a test checks every database question of the page.

**33. Do you measure productivity?**
No. Counts describe project work. The page lists people by ID and has no ranking.

### Quality

**34. How many tests are there?**
476, and all pass. These are the 346 earlier tests, 125 for PB12 and five for the PB11 correction.

**35. What is a trigger and why do you need it?**
A rule inside the database. Bulk updates skip Django's validation, but not a trigger. Migration 0014 also refuses the command `INSERT OR REPLACE` on saved records. Two other commands, typed directly into the database file, still get around the protection. They are the known limitations R04 and R05.

**36. Did you change old migrations?**
The patch adds 0014 and leaves 0001 to 0013 untouched. The copy test verified that rolling back 0014 restored the exact 0013 trigger definitions and kept all rows.

**37. What are the limitations?**
Changing an existing task status awaits D-04. There are no individual due dates or inactivity history. The data is simulated. A long lock can prevent the failure row. Two commands typed directly into the database file get around the protection of history. Seven rules have no test of their own. Manual QA is open.

**38. Did you use AI?**
The AI use log records Claude Code assistance, the earlier review and Codex assistance with the final corrections, tests and documents.

> Explain what you checked yourself. Describe the help you received accurately.

# Exercises

Work in a copy of the project or on a practice branch. Do not change the shared database.

| No. | Exercise | You practise |
| ---: | --- | --- |
| 1 | Find the function that prevents a division by zero. Explain it aloud | Reading code |
| 2 | Calculate by hand: 7 of 9 tasks done. Then check with `percentage(7, 9)` in the shell | Calculation |
| 3 | Add one commit for E01 to a **copy** of the JSON file. Which fields are required? | JSON |
| 4 | Draw the way from a click on Collect activity to the new page | Lifecycle |
| 5 | Write a test: 2 of 8 tasks done must give 25% | Unit tests |
| 6 | Change `RECENT_LIMIT` to 3 on a practice branch. Which tests fail, and why? | Regression |
| 7 | Remove `{% csrf_token %}` on a practice branch and press the button. What happens? | Security |
| 8 | List all places that stop E03's commit from appearing on PR001 | Layers of protection |
| 9 | A meeting has the project name `Portal` and no project ID. Explain why it is not collected. Which line decides it? | Matching |
| 10 | Write in five sentences why PB02 does not need PB12 | Business workflow |

## Answers to check yourself

1. `percentage` in `portal/progress.py`. `if not whole: return None`.
2. 77.8. 7 ÷ 9 × 100 = 77.777…
3. `id`, `employee`, `time` with a time zone, and `summary`. `task` is optional.
4. POST, CSRF check, `role_required`, `managed_project`, `collect_activities`, message, redirect, GET, `progress_figures`, template.
5. `self.assertEqual(percentage(2, 8), Decimal("25.0"))`
6. The test for recent activity expects 10 rows. A changed rule must be noticed.
7. 403. Django refuses a form without the token.
8. `check_team` in the service, `clean` in the model and the trigger `pb12_activity_insert`.
9. `if not source.project_code:` in `pb02_activity`. A name can be used again by another project, so it proves nothing.
10. Your answer should say: same source tables, PB02 reads them directly, no call to PB12, the employee does not wait for the manager, a test proves it.

# Final checklist

- [ ] I can tell the 16-step workflow without notes.
- [ ] I can say the three acceptance criteria.
- [ ] I can explain why meetings are linked and not copied.
- [ ] I can draw `ProjectActivity` with its relationships.
- [ ] I can explain transaction, lock, constraint and trigger with one example each.
- [ ] I can follow one commit from the JSON file to the page.
- [ ] I can explain why some records are left out, with one example for each group.
- [ ] I can calculate 60% and 92% on paper.
- [ ] I can explain GET, POST, CSRF, 403 and 405.
- [ ] I can show the test that protects draft timesheets.
- [ ] I can name three limitations and the open decisions.
- [ ] I can run the tests, the command and the portal alone.

## Final review lab

Use a disposable database in a separate project copy. The [QA handover](../04-Testing/QA-Handover.md) explains setup. The following lines are from the implementation.

### 1. Protect the right project

PB11 compares names because older Jira rows lack IDs. A reused name once let a second manager import seven titles. `matching_jira_work` uses the original sample mapping, any conflicting project codes, prior assignments and current reporting line to limit that fallback. The same function decides when to show the rename warning. A calendar alone cannot trigger a Jira warning.

```python
own = records.filter(project_code=project.project_id)
missing_id = Q(project_code=None) | Q(project_code="")
```

PB12 requires an explicit ID even for a name match. The sample loader now checks every original field in the update itself. Matching only a key and name could attach someone’s edited activity to the wrong project.

```python
filled = model.objects.filter(pk=row.pk, project_code=row.project_code, **defaults).update(
    project_code=project_code,
)
```

**Try it.** On a copy with IDs missing, edit a Jira title, then reload the sample. That row stays untagged. Rename Portal and give its former name to another manager’s project. Load Jira tasks there. No Portal titles should appear. See `test_pb11_name_reuse.py` for the same checks after a transfer.

**Viva.** A name is useful for searching. The stable ID establishes ownership. If older records have no reliable history, confirm their origin before using them.

### 2. Protect the data even when validation is skipped

SQLite can delete an old row during a replacement and then insert a different row with the same ID. A foreign key still points to a valid ID. The 0014 migration checks for conflicts before insertion. Its helper uses this condition for linked rows.

```python
f"EXISTS (SELECT 1 FROM portal_projectactivity WHERE {link} = NEW.id)"
```

SQLite stops counting characters at NUL. Without an early check a bad summary could spoil a batch when saved. The collector rejects just that item.

```python
if "\x00" in value:  # SQLite length() stops at the first NUL.
    raise LeftOut(INVALID, f"Unreadable text in {field}")
```

The database also rejects invalid hours, year zero, excessive fractions and a source project name on a commit or test run. PB12 reuses three value triggers. SQLite needs one insert guard per linked table because the same ID could be replaced in any one of them.

**What it does not stop.** The guard runs for `INSERT`. With `UPDATE OR REPLACE` somebody can still give another meeting the ID of a linked one (R04). `INSERT OR REPLACE` on a project can reopen a completed project (R05). Both need a person who types SQL into the database file. No page of the portal does this. Sanjay decided to document them.

**Try it.** In the test copy run `python manage.py test portal.test_pb12_database.ProtectedSourceTests portal.test_pb12_review.F11DatabaseValueTests`. These tests issue direct writes in transactions. Put a JSON escape `\u0000` inside one sample summary in the copy and collect. Valid records still load.

**Viva.** Django explains a bad input early. The database is the final safeguard for code paths that skip model validation.

### 3. Check permission at the time of writing

A manager could lose access after opening the page or while waiting for SQLite. The service checks again inside the transaction.

```python
check_manager(project, started_by)
if project.is_read_only:
    raise PermissionDenied("Completed projects are read-only.")
```

**Try it.** Open a project as the other manager and as an employee. Both must be refused. `F06ServiceAccessTests` also simulates a manager deactivated during file reading.

**Viva.** A request can wait. Check permission again before saving any data. An access denial creates no activity and no failed-run record. If the project was completed while the request waited, its own manager reads that completed projects are read-only, not Access denied (R09).

### 4. Separate a failed attempt from the saved figures

The collector uses `transaction.atomic()` so a partial import rolls back. It then calls `record_failure(run, error)` outside that block. The page gives a safe warning even on unexpected errors. Logging includes scope and time. A database that stays locked cannot store its own failure. A page view can clear session messages without writing business data.

**Try it.** In a test copy, rename the sample file temporarily. Collect, check the warning and earlier figures, restore the file and collect again. A success clears the warning.

**Viva.** Saving a failure inside the failed transaction would roll it back too. A second transaction is enough for ordinary failures.

### 5. Explain why no activity is visible

A project could be created during file reading. Using the start time incorrectly excluded it from the successful run. Once SQLite holds the writer lock, another writer cannot create a project until the run commits. The history filter now uses `finished_at__gte=project.created_at`. A successful run with no visible rows displays “No activity currently matches this project.”

**Try it.** Collect on an open project without matching records. Compare the message and time with a project that has never been collected. Cancel the only visible meeting on a test copy and refresh the first page.

**Viva.** A saved collection time answers when the system last checked. The list answers which activities qualify now. Task completion is Done divided by total. The page shows **Delayed** after the end date until the project is marked Completed. A project can have all tasks Done while the manager still has work to close it. That use of the saved status is pending BA confirmation (D-12). Tasks have no deadlines.
