# PB12 · Collect work activities and monitor project progress

Smart Time and Leave Assistance · Jira MPMT-57 · Epic E1 · Sprint 1 · Medium priority · Updated 2 January 2027

PB12 collects commits, Jira work, meetings and test runs from sample data. Each project manager sees one progress page with task completion, activity, test results and the latest work of each team member.

## Status

| Area | State |
| --- | --- |
| Backlog criteria | All three are built with sample data, see the table below. “Overdue items” means a Delayed project (D-12, BA decision of 2 January 2027) |
| GitHub | Merged into `main` with pull request 10 on 19 December 2026 |
| Last corrections | 20 December 2026: the open points R04, R05 and R10 of the last review. See [Implementation notes](03-Development/Implementation-Notes.md), section 10 |
| Manual QA | **Nusaiba (QA)** manually tested all 24 [test cases](Test-Cases/QA-Test-Cases-PB-12-Activities-and-monitoring.xlsx) for this feature. See the [Sprint 1 manual results](../README.md#manual-qa). [Browser run evidence](Evidence/README.md). |
| Automated tests and browser checks | See the [regression test report](../Sprint-1-Review/Regression-Test-Report.md) |
| BA confirmation | **Decided or accepted for the MVP on 2 January 2027.** [Decision list](01-Requirements/Requirements.md) |
| Independent review | Only the first version was reviewed independently. The later reviews were made with the AI tool that wrote most of the code |
| Known limitations | Session messages (F05) and a database that stays locked (F07). See [Implementation notes](03-Development/Implementation-Notes.md), section 7 |
| Schedule | **No automatic schedule in the MVP** (BA decision). The manager collects with the button; the command also works. No schedule is registered |

## The backlog criteria in the code

| *Product Backlog.xlsx*, PB-12 | Where it is |
| --- | --- |
| Pulls sample commits, tasks, meetings, and tests with no duplicates | `collect_activities` in `portal/activities.py`, the command `collect_project_activities` and the sample file `portal/pb12_data.json` |
| Shows tasks by status, % done, and recent activity | `progress_figures` in `portal/progress.py` and the progress page |
| Flags overdue items as "Delayed"; draft timesheets stay private | `is_delayed` in `portal/models.py`. The page reads no timesheet table |

**Delayed** appears in the project list, on the project page and on the progress page. It starts on the day after the project end date (Sri Lanka time) and stays until the project is Completed. Tasks have no deadlines.

## Where to start

| You are | Read first | Then |
| --- | --- | --- |
| Warun, Business Analyst | [Requirements](01-Requirements/Requirements.pdf), section 22 | [Business rules](01-Requirements/Business-Rules.pdf), [Activity diagram](Diagrams/Sprint-1-AD-PB-12-Activities-and-monitoring.png) |
| Sanjay, Developer | [Implementation notes](03-Development/Implementation-Notes.md) | [Developer test report](04-Testing/Developer-Test-Report.md) |
| Nusaiba, QA | [QA handover](04-Testing/QA-Handover.pdf) | [Test cases](Test-Cases/QA-Test-Cases-PB-12-Activities-and-monitoring.xlsx) |
| Miyashi, Scrum Master | [Definition of Done](01-Requirements/04-Scrum-Master/Definition-of-Done.pdf) | [Risk and impediment register](01-Requirements/04-Scrum-Master/Risk-and-Impediment-Register.xlsx) |
| Reviewer or lecturer | [Final verification report](04-Testing/Final-Verification-Report.md) | [Technical design](02-Design/Technical-Design.pdf) |

## How PB12 fits into the system

The manager creates a project and the employees work in their tools. From there two separate paths read the same meeting and Jira records:

- **Progress:** the manager or a separately configured schedule collects activity and the manager monitors the project (PB12).
- **Timesheet:** the portal offers suggestions, the employee reviews them and submits the week (PB02 to PB04).

Neither path waits for the other.

## Run it

### On a new computer

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py changepassword M01
.\.venv\Scripts\python.exe manage.py changepassword E01
.\.venv\Scripts\python.exe manage.py collect_project_activities
.\.venv\Scripts\python.exe manage.py runserver
```

The two load commands create fictional accounts, projects, meetings and Jira work. The accounts have no password until you choose one with `changepassword`. M01 is a manager, E01 an employee. Without the load commands there is no account and no project, and nothing can be collected. The first collection of this data saves 26 new records.

### On a computer with data you want to keep

Run these commands only if the owner of the data agrees. Stop the web server first and take a new backup. Since 20 December 2026 `migrate` also applies migrations 0015 and 0016 of the Sprint 1 review. They only replace or add database rules. No table and no row changes.

```powershell
New-Item -ItemType Directory -Force backups
Copy-Item -LiteralPath db.sqlite3 -Destination "backups\db-before-pb12-$(Get-Date -Format yyyyMMdd-HHmmss).sqlite3"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py check_records
.\.venv\Scripts\python.exe manage.py collect_project_activities
.\.venv\Scripts\python.exe manage.py runserver
```

`load_pb02_data` adds the missing project ID to existing sample records, if the project has the same ID and name as in the sample. It never replaces an ID and does not change records that somebody edited.

### See the page

Sign in as the project's manager, open **Projects**, a project, then **View progress**. For testing, follow the [QA handover](04-Testing/QA-Handover.md), because two checks come before the first collection.

To collect every 15 minutes, follow the [Scheduling guide](03-Development/Scheduling-Guide.pdf). No schedule has been registered.

## Contents

| Folder or file | Contents |
| --- | --- |
| [Diagrams](Diagrams/) | Use case, activity and sequence diagram |
| [Test-Cases](Test-Cases/) | The 24 test cases with their results |
| [Evidence](Evidence/README.md) | Screenshots for each test case |
| [01-Requirements](01-Requirements/) | Requirements, stories, rules, access, sample data |
| [03-Development](03-Development/) | Design, database, logic, scheduling, tests, reports, Git history |
| [04-Testing](04-Testing/) | Test plan, traceability, execution, defects, sign-off form, [task for the next independent review](04-Testing/Independent-Reassessment-Brief.md) |
| [Scrum Master](01-Requirements/04-Scrum-Master/) | Backlog extract, tasks, Ready, Done, risks, review, retrospective |
| [02-Design](02-Design/) | ER diagram, wireframes, database and technical design |
| [Developer evidence](04-Testing/Evidence/screenshots/) | Original test output and screenshots |

**These documents describe 19 December 2026 and were not changed afterwards:** the developer test report, the documentation consistency report, the AI use log, all QA reports and workbooks, and the Scrum Master documents. Where they say that R04, R05 and R10 are known limitations, that 476 tests exist or that the branch is not merged, read it as the state of that day. The final verification report, the development progress, the Git history and the review brief say this at the top.

The reports of 19 December use the test numbers of the [test cases](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Test-Cases.xlsx) and the [checklist](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Manual-Testing-Checklist.xlsx) of that day. Both are in the Git history.

Edit the `.md`, `.drawio` and `.xlsx` files. The PDFs are made from them.
