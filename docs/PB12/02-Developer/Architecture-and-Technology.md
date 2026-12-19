# Architecture and technology

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

## 1. Technology

| Part | Used | Why |
| --- | --- | --- |
| Language | Python 3.14.6 | Already used by the project |
| Framework | Django 6.0.11 | Already used. Supplies models, forms, sign-in, templates and tests |
| Database | SQLite 3.50.4 | One file, no server. Its triggers protect the data |
| Pages | Django templates, HTML and one CSS file | PB12 adds no JavaScript |
| Sample data | One JSON file | Easy to read and to change. No real tool is contacted |
| Schedule | Windows Task Scheduler or cron | Already part of the operating system |

PB12 adds no package. `requirements.txt` is unchanged.

## 2. Layers

| Layer | File | Job |
| --- | --- | --- |
| Address | `portal/urls.py` | Decides which view answers a web address |
| View | `portal/views.py` | Checks the user, calls a service, returns a page |
| Permission | `portal/permissions.py` | Finds the project only among the manager's own projects |
| Service | `portal/activities.py` | Collects activity. The only PB12 code that writes |
| Service | `portal/progress.py` | Calculates the figures. Only reads |
| Model | `portal/models.py` | Describes the tables and their rules, also when a project is Delayed |
| Database | `portal/migrations/0011_pb12_activity.py`, `0012_pb12_project_origin.py`, `0013_pb12_value_checks.py`, `0014_pb12_protect_history.py` | Create tables, columns, constraints and triggers |
| Page | `portal/templates/portal/project_progress.html` | Shows the figures |

The view stays short because the rules live in the services. The command and the button can then use exactly the same rules.

## 3. How the parts connect

```text
Schedule ──> collect_project_activities ──┐
Operator ──> collect_project_activities ──┼──> activities.py ──> ProjectActivity
Manager  ──> Collect activity (POST) ─────┘        │             CollectionRun
                                                   │ reads
                                  pb12_data.json ──┤
                  CalendarMeeting, JiraTaskActivity┘
                              │ reads (as before)
                              └──> suggestions.py ──> employee's timesheet

Manager ──> View progress (GET) ──> progress.py ──> page      (reads only)
```

## 4. Main design decisions

| Decision | Benefit | Cost |
| --- | --- | --- |
| Link to PB02 records instead of copying them | Progress and unconfirmed suggestions start from the same record. Confirmed hours stay as the employee confirmed them | A page query needs two joins |
| Match by project ID, never by name | A renamed project keeps its work, and a reused name gets none of it | The source must send the ID |
| One table for all activity types | One duplicate rule and one recent list | Some columns are empty, so a check constraint says which ones |
| Save each run | The page can say when data was last collected | One short row every 15 minutes |
| Write lock at the start of a run | Two runs cannot save the same activity | The second run waits for the first |
| Triggers as well as model validation | SQLite guards cover bulk writes, values and `INSERT OR REPLACE` on collected records | The rule exists in two places, and tests check both. Two direct SQL commands are not covered (R04, R05) |
| Operating system schedule | No extra service to install | It must be registered once on each computer |

## 5. What PB12 reuses

| Story | Reused |
| --- | --- |
| PB01 | Sign-in, roles, reporting lines, Access denied page |
| PB02 | `CalendarMeeting`, `JiraTaskActivity`, the rules for accepted meetings and recorded work |
| PB04 | Total tiles, Sri Lanka time, the privacy rule for drafts |
| PB11 | Projects, environments, team, tasks, `managed_project`, `write_lock`, `project_name_key` |

## 6. Moving to real tools later

Only the reading step would change. `file_activity` already receives one record as a dictionary, so a GitHub or test runner client could supply the same dictionaries. Matching, duplicate checks, storage and the page would stay the same. Real connections would also need sign-in tokens, paging and rate limits, which are outside this story.
