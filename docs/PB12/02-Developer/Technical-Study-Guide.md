# Technical study guide

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Written for Sanjay, Developer · v2.0 · 19 December 2026

This guide teaches the PB12 code from the beginning. You only need basic Python, HTML and CSS. Every code excerpt is copied from the real files. The line numbers are correct for the PB12 code of 19 December 2026.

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
| AC01 | Collect four kinds of activity, link them correctly and never twice |
| AC02 | Show the manager tasks, completion, activity, tests and recent work |
| AC03 | Show project activity only. Drafts stay private |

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
| `portal/pb12_data.json` | Sample commits and test runs | 7 |
| `portal/activities.py` | Collects activity | 8 to 10 |
| `portal/progress.py` | Calculates figures | 11 to 13 |
| `portal/views.py` | Answers the browser | 14 |
| `portal/urls.py` | Connects addresses to views | 15 |
| `portal/templates/portal/project_progress.html` | The page | 16 |
| `portal/static/portal/portal.css` | The look | 17 |
| `portal/permissions.py` | Who may see what | 18 |
| `portal/management/commands/collect_project_activities.py` | The command | 8 |
| `portal/test_pb12_*.py` | 83 tests | 22 |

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

**File:** [portal/models.py](../../../portal/models.py#L657) · **lines 657 to 669**

```text
657  class ActivityType(models.TextChoices):
658      COMMIT = "commit", "Commit"
659      JIRA = "jira", "Jira work"
660      MEETING = "meeting", "Meeting"
661      TEST_RUN = "test_run", "Test run"
662
663
664  # Each kind of activity can only come from one kind of work environment.
665  ACTIVITY_TYPES = {
666      EnvironmentType.GITHUB: ActivityType.COMMIT,
667      EnvironmentType.JIRA: ActivityType.JIRA,
668      EnvironmentType.CALENDAR: ActivityType.MEETING,
669      EnvironmentType.TESTS: ActivityType.TEST_RUN,
```

| Lines | Explanation |
| --- | --- |
| 657 | Defines a list of allowed values. `TextChoices` is a Django class for this |
| 658 | The database stores `commit`. People see `Commit` |
| 659 | Stored as `jira`, shown as `Jira work` |
| 665 | Starts a dictionary. The key is the kind of tool, the value is the kind of activity |
| 666 | A GitHub environment can only give commits |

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

**File:** [portal/models.py](../../../portal/models.py#L673) · **lines 673 to 692**

```text
673  class ProjectActivity(ValidatedRecord):
674      """One activity collected for a project. Saved once and never changed."""
675      environment = models.ForeignKey(WorkEnvironment, on_delete=models.PROTECT, related_name="activities")
676      employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT, related_name="project_activities")
677      activity_type = models.CharField(max_length=8, choices=ActivityType)
678      # Links to the PB-02 records. One record can belong to only one project.
679      meeting = models.OneToOneField(
680          CalendarMeeting, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
681      )
682      jira_work = models.OneToOneField(
683          JiraTaskActivity, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
684      )
685      # Commits and test runs have no PB-02 table, so their details are stored here.
686      source_id = models.CharField(max_length=64, blank=True, help_text="Commit or test run ID in the source.")
687      summary = models.CharField(max_length=200, blank=True)
688      occurred_at = models.DateTimeField(null=True, blank=True)
689      task_key = models.CharField(max_length=64, blank=True, help_text="Jira task named in the commit.")
690      tests_passed = models.PositiveIntegerField(null=True, blank=True)
691      tests_failed = models.PositiveIntegerField(null=True, blank=True)
692      collected_at = models.DateTimeField(auto_now_add=True)
```

| Lines | Explanation |
| --- | --- |
| 673 | Creates the table `portal_projectactivity`. `ValidatedRecord` checks every row before saving |
| 675 | Which tool it came from. The tool belongs to one project, so the project is known too |
| 676 | Who did the work. `related_name` lets you write `employee.project_activities` |
| 677 | One of the four values above |
| 679 to 680 | A link to a PB02 meeting. `null=True` allows it to be empty for commits |
| 682 | A link to a PB02 Jira record |
| 686 | The commit or test run ID in the source |
| 688 | When it happened. Empty for meetings and Jira work, because PB02 has the date |
| 690 to 691 | Only for test runs. `PositiveIntegerField` refuses -1 |
| 692 | `auto_now_add` writes the current time when the row is created |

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

**File:** [portal/models.py](../../../portal/models.py#L731) · **lines 731 to 747**

```text
731  def clean(self):
732      super().clean()
733      if not self._state.adding:
734          raise ValidationError("Collected activity cannot be changed.")
735      environment = WorkEnvironment.objects.filter(pk=self.environment_id).first()
736      if environment is None or not self.employee_id:
737          return  # Field validation reports missing values.
738      validate_open_project(environment.project_id)
739      if ACTIVITY_TYPES.get(environment.environment_type) != self.activity_type:
740          raise ValidationError({"activity_type": "This activity does not fit the work environment."})
741      if not ProjectAssignment.objects.filter(
742          project_id=environment.project_id, employee_id=self.employee_id, is_active=True,
743      ).exists():
744          raise ValidationError({"employee": "The employee must be active on the project team."})
745      source = self.meeting or self.jira_work
746      if source and source.employee_id != self.employee_id:
747          raise ValidationError({"employee": "The source record belongs to another employee."})
```

| Lines | Explanation |
| --- | --- |
| 731 | Django calls `clean` before saving, because `ValidatedRecord.save` calls `full_clean` |
| 732 | Runs the parent's checks first |
| 733 | `adding` is True only for a new row. An old row may not be changed |
| 735 | Reads the tool from the database. `.first()` gives `None` if it does not exist |
| 738 | Refuses completed projects. PB11 already had this function |
| 739 | A commit must come from GitHub, a meeting from a calendar |
| 741 | The employee must be active on this project |
| 745 | Takes whichever link is filled |
| 746 | The linked record must belong to the same employee |

| About this block | |
| --- | --- |
| Purpose | Gives a clear error before the database refuses the row |
| Keywords | `raise`, `ValidationError`, `super()`, `exists()` |
| Input | The activity object that is being saved |
| Processing | Five checks, one after the other |
| Output | Nothing if everything is correct. An error if not |
| Connections | `ProjectAssignment` from PB11. The trigger in chapter 6 repeats the rules |
| Business rule | BR-07, BR-19, BR-21 |
| Example | Saving a commit of E03 on PR001 raises "The employee must be active on the project team." |
| If removed | The database would still refuse the row, but with a technical message |
| Common mistakes | Forgetting that `bulk_create` and `update` do not call `clean`. That is why triggers exist |

### 5.4 The run table

`CollectionRun` stores what one collection did. Its best rule is that the counts must add up.

**File:** [portal/models.py](../../../portal/models.py#L791) · **lines 791 to 797**

```text
791  models.CheckConstraint(
792      condition=models.Q(
793          read_count=models.F("new_count") + models.F("duplicate_count") + models.F("invalid_count")
794          + models.F("unmatched_count") + models.F("skipped_count"),
795      ),
796      name="run_counts_add_up",
797  ),
```

| Lines | Explanation |
| --- | --- |
| 791 | A rule that the database checks for every row |
| 793 to 794 | `F("new_count")` means the value of that column in the same row |
| 796 | The name appears in the error, so you know which rule failed |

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

**Golden rule.** Never edit a migration that is already applied. Other computers would not notice the change. PB12 therefore adds file 0011 and leaves 0001 to 0010 alone.

### 6.1 Three levels of protection

| Level | Example | Stops |
| --- | --- | --- |
| Model `clean` | "must be active on the project team" | Normal saving |
| Constraint | `unique_source_activity` | Duplicates, also from bulk writes |
| Trigger | `pb12_activity_insert` | Rules that need other tables |

A constraint can only look at one row. A **trigger** can look at other tables. It is a small program inside the database.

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

**File:** [portal/activities.py](../../../portal/activities.py#L43) · **lines 43 to 54**

```text
43  def read_sample_file():
44      """Return the environment groups. One bad record is handled later, one bad file stops here."""
45      try:
46          groups = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))["environments"]
47          for group in groups:
48              if not all(isinstance(group[key], str) for key in ("project", "type", "name")):
49                  raise TypeError
50              if not isinstance(group["activities"], list):
51                  raise TypeError
52      except (OSError, ValueError, KeyError, TypeError) as error:
53          raise SampleFileError("The sample activity file is missing or not readable.") from error
54      return groups
```

| Lines | Explanation |
| --- | --- |
| 46 | Reads the text, turns it into Python data with `json.loads`, and takes the key `environments` |
| 47 | Visits each group |
| 48 | `all` is True only if every value is text |
| 50 | The records must be a list |
| 52 | Four kinds of problem: file missing, bad JSON, key missing, wrong type |
| 53 | Turns them into one clear error. `from error` keeps the original for developers |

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

**File:** [portal/activities.py](../../../portal/activities.py#L239) · **lines 239 to 266**

```text
239  def collect_activities(project=None, trigger=RunTrigger.COMMAND, started_by=None, now=None):
240      """Collect one project, or every project. Saves and returns a CollectionRun.
241
242      All new activity and the run are saved together or not at all. The write lock comes
243      first, so a second run waits, then finds everything already collected. A failed run
244      is recorded separately, after the rollback, and the error is raised again.
245      """
246      run = CollectionRun(
247          started_at=timezone.now(), trigger=trigger, started_by=started_by, project=project,
248      )
249      try:
250          groups = read_sample_file()
251          with transaction.atomic():
252              write_lock()
253              if project:
254                  project = Project.objects.get(pk=project.pk)  # Recheck the saved name and status.
255              results = save_new_activity(project, groups, now or run.started_at)
256              for (group, _), count in results.items():
257                  setattr(run, f"{group}_count", getattr(run, f"{group}_count") + count)
258              run.read_count = results.total()
259              run.outcome = RunOutcome.SUCCESS
260              run.finished_at = timezone.now()
261              run.save()
262      except Exception as error:
263          record_failure(run, error)
264          raise
265      run.reasons = results
266      return run
```

| Lines | Explanation |
| --- | --- |
| 239 | Four optional inputs. `project=None` means every project |
| 246 to 247 | Makes a run object in memory. It is not saved yet |
| 250 | Reads the JSON file first. No database is needed for that |
| 251 | Everything inside is saved together, or not at all |
| 252 | Takes the right to write. A second run waits here |
| 254 | Reads the project again. It may have been completed while we waited |
| 255 | Checks and saves all records. `results` counts them |
| 256 | Each key is a pair (group, reason). `_` means "I do not need this value" |
| 257 | Adds the count to `new_count`, `duplicate_count` and so on |
| 258 | All records together |
| 259 to 261 | Marks the run as successful and saves it in the same transaction |
| 262 | Runs after the rollback |
| 263 | Saves a failed run in a new transaction |
| 264 | Passes the error on, so the page or the command can report it |
| 265 | Adds the reasons for the command. They are not stored |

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

**File:** [portal/activities.py](../../../portal/activities.py#L215) · **lines 215 to 228**

```text
215  results = Counter()
216  for build, arguments in records:
217      try:
218          activity = build(lookups, *arguments, now)
219          activity.save()
220      except LeftOut as record:
221          results[record.args] += 1
222      except ValidationError as error:  # For example an ID that is longer than the field.
223          results[(INVALID, " ".join(error.messages))] += 1
224      else:
225          if activity.source_id:
226              lookups.saved.add((activity.environment_id, activity.source_id))
227          results[(NEW, "Collected")] += 1
228  return results
```

| Lines | Explanation |
| --- | --- |
| 215 | A dictionary that counts. A missing key starts at 0 |
| 216 | `build` is a function: `file_activity` or `pb02_activity` |
| 218 | `*arguments` unpacks the tuple into separate inputs |
| 219 | `full_clean` and the INSERT happen here |
| 220 | The record was refused. `record.args` is (group, reason) |
| 222 | A value does not fit, for example an ID of 65 characters |
| 224 | Runs only if there was no error |
| 226 | Remembers the ID, so a second copy in the same file is a duplicate |
| 227 | Counts it as new |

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

**File:** [portal/management/commands/collect_project_activities.py](../../../portal/management/commands/collect_project_activities.py#L20) · **lines 20 to 32**

```text
20  def handle(self, *args, **options):
21      project = None
22      if options["project"]:
23          project = Project.objects.filter(project_id=options["project"]).first()
24          if project is None:
25              raise CommandError(f"There is no project {options['project']}.")
26      try:
27          run = collect_activities(
28              project, RunTrigger.SCHEDULED if options["scheduled"] else RunTrigger.COMMAND,
29          )
30      except Exception as error:
31          # The failed run is already recorded. A non-zero exit code tells the scheduler.
32          raise CommandError(failure_text(error)) from error
```

| Lines | Explanation |
| --- | --- |
| 20 | Django calls this method when you run the command |
| 22 | Only if `--project PR001` was typed |
| 25 | A clear message and exit code 1 |
| 28 | The short form of if and else |
| 32 | The schedule sees exit code 1 and knows that the run failed |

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

**File:** [portal/models.py](../../../portal/models.py#L698) · **lines 698 to 702**

```text
698  models.UniqueConstraint(
699      fields=["environment", "source_id"], condition=~models.Q(source_id=""),
700      name="unique_source_activity",
701      violation_error_message="This activity has already been collected.",
702  ),
```

| Lines | Explanation |
| --- | --- |
| 698 | No two rows may have the same values |
| 699 | The pair must be unique. The same ID in another tool is allowed |
| 699 | `~` means not. Rows without an ID are ignored, because meetings use the link instead |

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

**Shared meetings.** PB02 stores one row for each participant. PB12 links each row once. For the project, the page counts different meeting IDs, so a meeting with three people is one meeting.

## Chapter 10. Matching projects and employees

### 10.1 A commit or test run

**File:** [portal/activities.py](../../../portal/activities.py#L116) · **lines 116 to 150**

```text
116  def file_activity(lookups, group, record, now):
117      """Turn one commit or test run from the file into an unsaved activity, or raise LeftOut."""
118      project = lookups.projects.get(group["project"])
119      if project is None:
120          raise LeftOut(UNMATCHED, "Unknown project")
121      environment = lookups.environments.get((project.pk, group["type"], group["name"]))
122      if environment is None:
123          raise LeftOut(UNMATCHED, "Environment is not connected")
124      if not isinstance(record, dict):
125          raise LeftOut(INVALID, "Record is not readable")
126      source_id = text(record, "id")
127      if (environment.pk, source_id) in lookups.saved:
128          raise LeftOut(DUPLICATE, "Already collected")
129
130      activity = ProjectActivity(
131          environment=environment, source_id=source_id, summary=text(record, "summary"),
132          occurred_at=event_time(record),
133      )
134      if group["type"] == EnvironmentType.GITHUB:
135          activity.activity_type = ActivityType.COMMIT
136          activity.task_key = text(record, "task") if record.get("task") else ""
137      elif group["type"] == EnvironmentType.TESTS:
138          activity.activity_type = ActivityType.TEST_RUN
139          activity.tests_passed = whole_number(record, "passed")
140          activity.tests_failed = whole_number(record, "failed")
141      else:
142          # A second copy of a meeting or worklog could disagree with the PB-02 record.
143          raise LeftOut(INVALID, "The file may only hold commits and test runs")
144      activity.employee_id = lookups.employees.get(text(record, "employee"))
145      if activity.employee_id is None:
146          raise LeftOut(UNMATCHED, "Unknown employee")
147      lookups.check_team(project, activity.employee_id)
148      if activity.occurred_at > now:
149          raise LeftOut(SKIPPED, "Has not happened yet")
150      return activity
```

| Lines | Explanation |
| --- | --- |
| 118 | Looks for the project ID in a dictionary. `.get` gives `None` instead of an error |
| 120 | Stops here. The loop counts the reason |
| 121 | Project, type and name must all be equal |
| 126 | `text` refuses a missing or blank value |
| 127 | Already collected |
| 130 to 131 | Builds the object, but does not save it |
| 134 | Only commits have a task key |
| 137 | Only test runs have counts |
| 143 | Meetings belong in PB02, not in this file |
| 144 | Finds the employee by ID such as `E01` |
| 147 | Open project? On the team? Still active? |
| 148 | Work from the future is not finished |
| 150 | Everything is fine |

| About this block | |
| --- | --- |
| Purpose | Turns one dictionary into one checked activity |
| Keywords | `dict.get`, `raise`, `if / elif / else`, early exit |
| Input | Lookups, the group, the record, the time |
| Processing | Ten checks in a fixed order |
| Output | An unsaved `ProjectActivity`, or `LeftOut` |
| Connections | `save_new_activity` calls it |
| Business rule | BR-07, BR-08, BR-10, BR-21 |
| Example | Commit `a64e9b0` is by E99. Result: unmatched, "Unknown employee" |
| If removed | Commits and test runs cannot be collected |
| Common mistakes | Giving an unknown record to the project manager "for now". BR-08 forbids guessing |

### 10.2 A meeting or Jira record

**File:** [portal/activities.py](../../../portal/activities.py#L153) · **lines 153 to 188**

```text
153  def pb02_activity(lookups, source, now):
154      """Link one PB-02 meeting or Jira record to its project, or raise LeftOut.
155
156      The PB-02 tables hold a project name, not a project ID. The name is compared with
157      the same rule as Load Jira tasks, and only until the record is linked. After that
158      the saved link decides, so renaming the project does not matter.
159      """
160      if hasattr(source, "project_activity"):
161          raise LeftOut(DUPLICATE, "Already collected")
162      matches = lookups.by_name.get(project_name_key(source.project_name), [])
163      if len(matches) != 1:
164          raise LeftOut(UNMATCHED, "No single project has this name")
165      project = matches[0]
166      meeting = isinstance(source, CalendarMeeting)
167      kind = EnvironmentType.CALENDAR if meeting else EnvironmentType.JIRA
168      # PB-02 does not say which board or calendar was used. The first connected one is recorded.
169      environment = lookups.first_of_type.get((project.pk, kind))
170      if environment is None:
171          raise LeftOut(UNMATCHED, "Environment is not connected")
172      lookups.check_team(project, source.employee_id)
173
174      # The same eligibility as the PB-02 suggestions. A test compares both.
175      local = now.astimezone(SRI_LANKA)
176      if meeting:
177          if source.response_status != MeetingResponse.ACCEPTED:
178              raise LeftOut(SKIPPED, "Meeting was not accepted")
179          if datetime.combine(source.meeting_date, source.end_time, SRI_LANKA) > local:
180              raise LeftOut(SKIPPED, "Has not happened yet")
181          return ProjectActivity(environment=environment, employee_id=source.employee_id,
182                                 activity_type=ActivityType.MEETING, meeting=source)
183      if not source.logged_hours and not source.has_activity:
184          raise LeftOut(SKIPPED, "No work was recorded")
185      if source.activity_date > local.date():
186          raise LeftOut(SKIPPED, "Has not happened yet")
187      return ProjectActivity(environment=environment, employee_id=source.employee_id,
188                             activity_type=ActivityType.JIRA, jira_work=source)
```

| Lines | Explanation |
| --- | --- |
| 160 | `project_activity` exists only if a link is already saved |
| 162 | PB02 stores a project name, so the name is compared |
| 163 | Zero or two projects: never guess |
| 166 | True for a meeting, False for Jira work |
| 169 | PB02 does not say which calendar. The first one is recorded (D-09) |
| 175 | PB02 dates are Sri Lanka dates |
| 177 | Only accepted meetings |
| 179 | The meeting must have ended |
| 181 | Saves only the link. No title, no time, no hours |
| 183 | Hours or activity is needed. `None` and 0 both count as no hours |

| About this block | |
| --- | --- |
| Purpose | Links a PB02 record to its project |
| Keywords | `hasattr`, `isinstance`, `len`, time zone |
| Input | One `CalendarMeeting` or `JiraTaskActivity` |
| Processing | Match by name, check the team, check the PB02 rules |
| Output | A link, or `LeftOut` |
| Connections | PB02 tables. `suggestions.py` uses the same eligibility |
| Business rule | BR-03, BR-04, BR-08, BR-25 |
| Example | JT05 has 0 hours and no activity. Result: skipped, "No work was recorded" |
| If removed | The progress page would show no meetings and no worklogs |
| Common mistakes | Using `"Portal" in name`. Then "Portal 2" would match too |

**What happens after a rename?** The link is already saved, so the old activity stays with the project. Only the first match uses the name.

### 10.3 The shared team rule

**File:** [portal/activities.py](../../../portal/activities.py#L79) · **lines 79 to 86**

```text
79  def check_team(self, project, employee_pk):
80      """The shared rules: an open project and an employee who is active on its team (D-03)."""
81      if project.is_read_only:
82          raise LeftOut(SKIPPED, "Project is completed")
83      if (project.pk, employee_pk) not in self.team:
84          raise LeftOut(UNMATCHED, "Employee is not on the project team")
85      if not self.team[(project.pk, employee_pk)]:
86          raise LeftOut(SKIPPED, "Assignment is inactive")
```

| Lines | Explanation |
| --- | --- |
| 81 | Completed projects get nothing new |
| 83 | `self.team` is a dictionary with pairs as keys |
| 85 | The value is True for active and False for inactive |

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

**File:** [portal/progress.py](../../../portal/progress.py#L33) · **lines 33 to 37**

```text
33  def percentage(part, whole):
34      """Part of whole as a percentage with one decimal, or None when there is no whole."""
35      if not whole:
36          return None
37      return (Decimal(100) * part / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
```

| Lines | Explanation |
| --- | --- |
| 33 | Two inputs, for example 6 and 10 |
| 35 | 0 is False in Python. This prevents a division by zero |
| 36 | "There is no answer". The page then shows a sentence |
| 37 | Multiplies first, divides, then rounds to one decimal |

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

**File:** [portal/progress.py](../../../portal/progress.py#L40) · **lines 40 to 49**

```text
40  def task_progress(project):
41      counts = {value: 0 for value in TaskStatus.values}
42      counts.update(project.tasks.values_list("status").annotate(total=Count("pk")))
43      total = sum(counts.values())
44      return {
45          "total": total,
46          "done": counts[TaskStatus.DONE],
47          "by_status": [(value, label, counts[value]) for value, label in TaskStatus.choices],
48          "completion": percentage(counts[TaskStatus.DONE], total),
49      }
```

| Lines | Explanation |
| --- | --- |
| 41 | Starts every status with 0, so a missing status is shown as 0 |
| 42 | The database groups the tasks by status and counts them |
| 43 | All tasks |
| 47 | A list of (value, label, count) for the page |
| 48 | Done ÷ all |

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

**File:** [portal/progress.py](../../../portal/progress.py#L58) · **lines 58 to 67**

```text
58  return ProjectActivity.objects.filter(environment__project=project).filter(
59      Q(meeting__isnull=True) | Q(meeting__response_status=MeetingResponse.ACCEPTED),
60      Q(jira_work__isnull=True) | Q(jira_work__logged_hours__gt=0) | Q(jira_work__has_activity=True),
61  ).annotate(
62      day=Coalesce(
63          TruncDate("occurred_at", tzinfo=SRI_LANKA), "meeting__meeting_date", "jira_work__activity_date",
64      ),
65      # A Jira record has a date but no time.
66      clock=Coalesce(TruncTime("occurred_at", tzinfo=SRI_LANKA), "meeting__start_time"),
67  )
```

| Lines | Explanation |
| --- | --- |
| 58 | Activity → environment → project |
| 59 | Either it is not a meeting, or the meeting is still accepted. The sign `\|` means or |
| 60 | Either it is not Jira work, or it still has hours or activity |
| 62 | Takes the first value that is not empty: commit date, meeting date or Jira date |
| 66 | The same for the time. Jira work has none |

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

**File:** [portal/progress.py](../../../portal/progress.py#L18) · **lines 18 to 30**

```text
18  COMMITS = Q(activity_type=ActivityType.COMMIT)
19  WORKLOGS = Q(activity_type=ActivityType.JIRA, jira_work__logged_hours__gt=0)
20  JIRA_WITHOUT_HOURS = Q(activity_type=ActivityType.JIRA) & ~Q(jira_work__logged_hours__gt=0)
21  MEETINGS = Q(activity_type=ActivityType.MEETING)
22  TEST_RUNS = Q(activity_type=ActivityType.TEST_RUN)
23
24  ACTIVITY_COUNTS = {
25      "commits": Count("pk", filter=COMMITS),
26      "worklogs": Count("pk", filter=WORKLOGS),
27      "logged_hours": Sum("jira_work__logged_hours", filter=WORKLOGS, default=Decimal("0.00")),
28      "without_hours": Count("pk", filter=JIRA_WITHOUT_HOURS),
29      "test_runs": Count("pk", filter=TEST_RUNS),
30  }
```

| Lines | Explanation |
| --- | --- |
| 18 | A condition with a name |
| 19 | Jira work with hours above 0. `gt` means greater than |
| 20 | Jira work that has activity but no hours |
| 25 | Counts only rows that match the condition |
| 27 | Adds the hours in the PB02 table. `default` is used when there are no rows |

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

**File:** [portal/progress.py](../../../portal/progress.py#L120) · **lines 120 to 147**

```text
120  @transaction.atomic
121  def progress_figures(project):
122      """Every figure on the page, read from one consistent view of the database."""
123      activity = visible_activity(project)
124      tests = activity.filter(TEST_RUNS).aggregate(
125          passed=Sum("tests_passed", default=0), failed=Sum("tests_failed", default=0),
126      )
127      tests["executed"] = tests["passed"] + tests["failed"]
128      tests["pass_rate"] = percentage(tests["passed"], tests["executed"])
129      # Two people in one meeting are two activities but still one meeting.
130      meetings = activity.filter(MEETINGS).values("meeting__meeting_id", "meeting__meeting_date").distinct().count()
131      team = team_activity(project, activity)
132      recent = [
133          describe(row) for row in activity.select_related("employee__user", "meeting", "jira_work").order_by(
134              *NEWEST_FIRST,
135          )[:RECENT_LIMIT]
136      ]
137      return {
138          "tasks": task_progress(project),
139          "activity": {**activity.aggregate(**ACTIVITY_COUNTS), "meetings": meetings},
140          "tests": tests,
141          "team": team,
142          "assigned_count": sum(member["is_active"] for member in team),
143          "recent": recent,
144          "latest": recent[0] if recent else None,
145          "has_source": project.environments.filter(environment_type__in=ACTIVITY_TYPES).exists(),
146          **last_runs(project),
147      }
```

| Lines | Explanation |
| --- | --- |
| 120 | A decorator. All queries see the same moment, even if a collection finishes between them |
| 123 | The base question |
| 124 | Adds passed and failed over all runs |
| 128 | Uses the same function as the tasks |
| 130 | Counts different pairs of meeting ID and date |
| 132 to 135 | Sorts, takes 10 rows and prepares their text |
| 139 | `**` copies the entries of one dictionary into another |
| 146 | Adds `last_success` and `last_failure` |

| About this block | |
| --- | --- |
| Purpose | Gives the page everything it needs in one dictionary |
| Keywords | Decorator, `aggregate`, `distinct`, slicing `[:10]`, `**` |
| Input | A project |
| Processing | A fixed number of queries |
| Output | A dictionary with nine keys |
| Connections | The view passes it to the template |
| Business rule | BR-11 to BR-15, BR-24 |
| Example | `figures["tests"]["pass_rate"]` is `Decimal("92.0")` |
| If removed | The page has no figures |
| Common mistakes | Averaging the pass rates of runs. Add the tests first, then divide once |

**Why not average?** Run A: 1 of 1 passed, 100%. Run B: 0 of 99 passed, 0%. The average says 50%. The truth is 1 of 100, which is 1%.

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
| Business rule | BR-16 and BR-20: viewing only reads |
| Example | M01 opens PR003, which belongs to M02: 403 |
| If removed | The button leads to an error |
| Common mistakes | Using `Project.objects.get(project_id=…)`. Every manager could then open every project |

### 14.2 Collecting with the button

**File:** [portal/views.py](../../../portal/views.py#L584) · **lines 584 to 601**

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
595      except (SampleFileError, DatabaseError, ValidationError) as error:
596          # The service has rolled back, recorded the failed run and logged the reason.
597          messages.error(request, f"Activity was not collected. {failure_text(error)}")
598      else:
599          messages.add_message(request, messages.SUCCESS if run.new_count else messages.INFO,
600                               collection_message(run))
601      return progress_redirect(project)
```

| Lines | Explanation |
| --- | --- |
| 585 | A link or a page reload can never start a collection |
| 587 | The same ownership check as before |
| 590 | A completed project is refused, even if someone sends the request by hand |
| 594 | Calls the shared service and records who pressed the button |
| 595 | Known problems become a message |
| 599 | Stores one message for the next page. Green for new records, blue for none |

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

**File:** [portal/templates/portal/project_progress.html](../../../portal/templates/portal/project_progress.html#L46) · **lines 46 to 59**

```text
46  <h2 id="progress-title">Task progress</h2>
47  {% if tasks.total %}
48      <div class="completion">
49          <p><strong>{{ tasks.completion|floatformat }}%</strong> complete. {{ tasks.done }} of {{ tasks.total }} task{{ tasks.total|pluralize }} done.</p>
50          <progress max="100" value="{{ tasks.completion }}" aria-label="Tasks done">{{ tasks.completion|floatformat }}%</progress>
51      </div>
52      <dl class="day-totals task-totals">
53          {% for value, label, count in tasks.by_status %}
54              <div><dt>{{ label }}</dt><dd>{{ count }}</dd></div>
55          {% endfor %}
56      </dl>
57  {% else %}
58      <p class="section-empty">No tasks yet. Completion is calculated once the project has tasks.</p>
59  {% endif %}
```

| Lines | Explanation |
| --- | --- |
| 47 | 0 is False, so this part is shown only if tasks exist |
| 49 | `floatformat` removes a useless `.0`, so 60.0 becomes 60 |
| 50 | A standard HTML element for a bar. `aria-label` names it for screen readers |
| 53 | Repeats the box for each status |
| 57 | The sentence for a project without tasks |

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

### 16.2 The button

**File:** [portal/templates/portal/project_progress.html](../../../portal/templates/portal/project_progress.html#L12) · **lines 12 to 17**

```text
12  {% if not project.is_read_only %}
13      <form method="post" class="work-save" action="{% url 'portal:project_collect' project.project_id %}">
14          {% csrf_token %}
15          <button type="submit" class="back">Collect activity</button>
16      </form>
17  {% endif %}
```

| Lines | Explanation |
| --- | --- |
| 12 | Completed projects show no button |
| 13 | A form, because collecting changes data |
| 14 | A secret value that proves the form came from this site |

**What is CSRF?** Another website could contain a hidden form that sends a request to the portal with your cookies. It cannot know the secret token, so Django refuses it.

**Automatic escaping.** If a commit message contains `<script>`, Django prints it as harmless text. Never turn this off with the filter `safe` for text from outside.

## Chapter 17. CSS and responsive design

PB12 reuses the PB11 sections and the PB04 number boxes. Only a few new rules were needed.

**File:** [portal/static/portal/portal.css](../../../portal/static/portal/portal.css#L633) · **lines 633 to 636**

```text
633  @media (max-width: 680px) {
634      .completion { padding-inline: 16px; }
635      .activity-totals { margin-inline: 16px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
636  }
```

| Lines | Explanation |
| --- | --- |
| 633 | These rules apply only to narrow screens |
| 634 | Less space at the left and right |
| 635 | Two equal columns. `minmax(0, 1fr)` lets a box become smaller than its text |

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
| Meetings that match no project | They may be personal |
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
| 403 | Forbidden | Other project, employee, or missing CSRF token |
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

**One small PB11 change.** An environment with collected activity keeps its project, type and name. Otherwise the saved commits would no longer match and would be collected again.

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
34  def test_percentages(self):
35      """AC02"""
36      for part, whole, expected in (
37          (0, 0, None), (0, 1, "0.0"), (1, 1, "100.0"), (6, 10, "60.0"), (92, 100, "92.0"),
38          (1, 3, "33.3"), (2, 3, "66.7"), (1, 16, "6.3"), (199, 200, "99.5"), (0, 5, "0.0"),
39      ):
40          with self.subTest(part=part, whole=whole):
41              self.assertEqual(percentage(part, whole), expected and Decimal(expected))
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

**File:** [portal/test_pb12_progress.py](../../../portal/test_pb12_progress.py#L349) · **lines 349 to 355**

```text
349  def test_page_reads_no_timesheet_table(self):
350      self.collect()
351      private = [model._meta.db_table for model in (Timesheet, TimesheetSuggestion, ManualTimesheetEntry)]
352      with CaptureQueriesContext(connection) as queries:
353          self.client.get(url())
354      for query in queries.captured_queries:
355          self.assertFalse([table for table in private if table in query["sql"]], query["sql"])
```

| Lines | Explanation |
| --- | --- |
| 351 | The names of the private tables |
| 352 | Records every SQL question |
| 353 | A test browser opens the page |
| 355 | No question may contain a private table name |

| About this block | |
| --- | --- |
| Purpose | Proves AC03 |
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
.\.venv\Scripts\python.exe manage.py test                            # all 429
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

**How good are the tests?** 14 faults were put into copies of the code on purpose, for example "no duplicate check". The tests found all 14.

## Chapter 23. Manual testing

Automated tests do not see whether a page is clear or pleasant. QA therefore also tests by hand with the [manual checklist](../03-QA/Manual-Testing-Checklist.xlsx).

A good manual test has an ID, a precondition, steps, an expected result, an actual result, evidence and a status. Write the actual result before you decide whether it passed. If it failed, add a defect with the steps to repeat it.

## Chapter 24. Debugging

Read the **last line** of a Python error first. It names the problem. The lines above show the way to it.

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `no such table: portal_projectactivity` | Migration 0011 is not applied | Run `manage.py migrate` |
| `NoReverseMatch` | A wrong name in `{% url %}` | Compare it with `urls.py` |
| `TemplateDoesNotExist` | Wrong file name or folder | Check `portal/templates/portal/` |
| 403 after Collect activity | Wrong manager, or the CSRF token is missing | Check the account and `{% csrf_token %}` |
| 405 | GET was used instead of POST | Use the button, not the address bar |
| `IntegrityError … pb12_activity_insert` | Code skipped validation and the trigger refused it | Check project, tool and team |
| A commit is missing | It was left out | Run the command and read the reasons |
| "Environment is not connected" | The name is different by one letter or a capital | Compare it with `pb12_data.json` |
| Completion does not change | Tasks are not Done | Remember: commits never change completion |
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
| Never commit `db.sqlite3` | It holds local data and password hashes |
| One topic for each commit | It is easier to review and to undo |

PB12 is only on this computer. Nothing is pushed until Sanjay approves it.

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
The second waits for the write lock. Then it finds everything already collected. Both runs are recorded.

**15. How do you match an employee?**
By employee ID, such as E01. The employee must also be on the project team.

**16. What happens with an unknown employee?**
The record is counted as unmatched and not saved. It is never given to someone else.

**17. What happens if a project is renamed?**
Saved activity stays, because it is linked. New commits still match by project ID. New PB02 records must use the current name.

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
It changes data. GET must be safe, so a reload or a link cannot start it.

**31. What is a CSRF token?**
A secret value in the form. It proves that the request came from our own page.

**32. How do you know drafts are private?**
The code imports no timesheet model, and a test checks every database question of the page.

**33. Do you measure productivity?**
No. Counts describe project work. The page lists people by ID and has no ranking.

### Quality

**34. How many tests are there?**
429. 346 existed before and all still pass. 83 are new.

**35. What is a trigger and why do you need it?**
A rule inside the database. Bulk updates skip Django's validation, but not a trigger.

**36. Did you change old migrations?**
No. I added 0011. A test upgrades from 0010 and checks that every old row and trigger is unchanged.

**37. What are the limitations?**
A manager cannot change the status of an existing task yet. The portal does not know when an assignment became inactive. The data is sample data. Manual QA is still open.

**38. Did you use AI?**
Yes, Claude Code helped with analysis, code, tests and documents. The AI use log says what was done. I reviewed the code and can explain it.

> Say the last sentence only if it is true on that day. Read the code first.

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
| 9 | Explain why `Portal 2` does not match `Portal`. Which line decides it? | Matching |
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
9. `lookups.by_name.get(project_name_key(source.project_name), [])` in `pb02_activity`. The complete name must be equal.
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
