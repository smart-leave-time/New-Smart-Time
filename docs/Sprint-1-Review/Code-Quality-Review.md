# Code quality review

Sprint 1 review · 20 December 2026 · branch `fix/sprint1-corrections`

The goal was a project a second-year student can read, explain and defend. The rule was: change code only where the gain is clear, and never remove a protection or a test to make the code look shorter.

## 1. How it was checked

| Check | Tool | Result on the Sprint 1 branch |
| --- | --- | --- |
| Unused imports, unused names, syntax | `pyflakes` over `portal` and `config` | No findings |
| Unused functions, classes and variables | `vulture` at 80 % confidence | No findings |
| Unused CSS classes and ids | script over the templates and `portal.css` | Only `errorlist`, which Django writes itself |
| Long functions | script: every function over 35 lines, tests excluded | 13 functions, see section 3 |
| Repeated code, hard-coded values, messages | reading every module | See section 2 |

## 2. What was changed, and why

| Problem found | Change | Commit |
| --- | --- | --- |
| The Sri Lanka time zone was written as `ZoneInfo("Asia/Colombo")` in `models.py`, `suggestions.py` and `views.py`, and again as a constant in `activities.py`. The limit 168 was a bare number in about ten places in `models.py`, `forms.py` and `entries.py` | `SRI_LANKA` and `WEEK_HOURS` are defined once in `portal/models.py` and imported | refactor: define Sri Lanka time and the 168-hour week once |
| The `role_required` decorator sat in the middle of `views.py`, after code that needed the same idea | Moved to the top of `views.py` | refactor(views) |
| Three retry loops for "database is locked" used `LOAD_ATTEMPTS`, `SEND_ATTEMPTS` and a bare 6 | One constant `DATABASE_ATTEMPTS`, and the helpers `is_locked` and `wait_to_retry` | refactor(views) |
| Several views repeated "show the rule text, hide database details" | One helper `problem_text` (five uses) and one text constant `PROJECT_NOT_SAVED` | refactor(views) |
| `send_denied` existed only for the send pages, and a refused entry action showed Django's generic 403 page | Renamed `week_denied`; entry actions use it too, so the portal's "Access denied." page appears | refactor(views) |
| The function that finds the Jira work of a project had about 30 lines that guessed from the sample file, the manager and old teams. It read `pb02_data.json` at run time | A few lines: project ID and name must both match. `pb02_sample` and its imports are gone | fix(pb11) |
| `date_input()` sat in the middle of `forms.py`, after the forms that use it | Moved to the top of the file | refactor: define Sri Lanka time ... once |
| `TimesheetAdmin` wrote its own three `has_*_permission` methods that return False, while `ViewOnlyAdmin` (defined near the end of the file) did the same for other models | `ViewOnlyAdmin` is defined first, with a comment, and `TimesheetAdmin` uses it | refactor(admin) |
| One unused test import (`NOW`) | Removed | refactor(admin) |

No function was split just to make it shorter. No check, trigger, constraint or test was removed. Three existing test files had to change because they asserted the old, wrong Jira matching (`test_pb11_name_reuse.py`, `test_pb11_views.py`, `test_pre_pb04_projects.py`), and one constant was renamed in `test_pre_pb04_week.py`. Each change is explained in its commit message.

## 3. Long functions that were left alone

| Lines | Function | Why it stays |
| --- | --- | --- |
| 66 | `load_demo_data.handle` | A sample-data loader that reads top to bottom. It grew by 6 lines, because it now refuses a sample ID that belongs to other data |
| 56 | `load_pb02_data.handle` | Same: one loader, one flow |
| 52 | `check_records.handle` | A report that prints a line for each kind of difference |
| 50 | `views.project_add` | Three nearly equal branches (environment, member, task). Splitting would add three more functions and make the page flow harder to follow |
| 50 | `suggestions.week_summary` | One calculation with its warnings |
| 48 | `submission.submission_review` | One page of data |
| 43 | `activities.pb02_activity` | One linking step with many refusals |
| 42 | `views.load_employee_week` | The retry loop that loads a week |
| 40 | `models.clean` (one model) | A list of validation rules |
| 39 | `activities.file_activity` | One linking step |
| 37 | `submission.send_week`, `activities.collect_activities` | One transaction each |
| 36 | `load_demo_data.load_projects` | Loader |

For comparison, the same list on the merged PR #12 and PR #13 tree (`sim/pr13-into-pr12`) has 13 entries with the same top names (60, 56, 53, 52 and 50 lines).

## 4. Size

| File | Lines before | Lines now |
| --- | --- | --- |
| `models.py` | 841 | 856 (the two constants, the inactive-member rule, comments) |
| `views.py` | 696 | 697 |
| `forms.py` | 228 | 229 |
| `admin.py` | 247 | 240 |
| `projects.py` | 167 | 145 |
| `entries.py` | 122 | 122 |
| `suggestions.py` | 174 | 173 |
| `activities.py` | 340 | 338 |
| `progress.py` | 170 | 172 |

## 5. What was reviewed and found fine

- **Rules in three places.** A rule is checked in the form, in the model (`full_clean` in `save`) and in an SQLite trigger. This is repeated on purpose: the trigger protects the data when somebody writes to the file directly. It stays.
- **Triggers.** They are written with one helper, `guard(name, event, table, condition, message)` in migration 0004, and every later migration uses it. A reader needs to understand one function.
- **Naming.** Modules are named after the story that owns them (`suggestions`, `entries`, `submission`, `projects`, `activities`, `progress`). Functions have plain verbs (`decide`, `add_manual`, `send_week`, `load_jira_tasks`).
- **Frontend.** Plain HTML templates, one CSS file, and a few lines of JavaScript (clear the page when the session ends, disable a button after one click). No framework.
- **Dependencies.** None were added. `requirements.txt` has four lines.

## 6. Hard-coded values still in the code

| Value | Where | Comment |
| --- | --- | --- |
| 168 hours per week | `models.WEEK_HOURS` | One definition |
| Asia/Colombo | `models.SRI_LANKA` | One definition |
| 6 attempts | `views.DATABASE_ATTEMPTS` | One definition |
| 1,000,000 | `models.MAX_TEST_COUNT` | A BA question, see `Remaining-BA-Decisions.md` |
| Sample leave values | Sprint 2 branch only | Not confirmed by the BA |

## 7. Is it suitable for a university project?

Yes, with two places that need an explanation in a viva: the SQLite triggers (the reason is "SQLite cannot add a check to an existing table without rebuilding it, and the rebuild would lose the triggers", see the migration comments) and `recursive_triggers` (the reason is "SQLite's REPLACE skips delete triggers unless this is on"). Everything else is standard Django: models, forms, function views, one decorator, templates and tests. The automated tests are named after the rule they protect.
