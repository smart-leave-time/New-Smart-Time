# Smart Time and Leave Assistance

A web portal for weekly timesheets and projects. Employees prepare and submit recorded work. Managers approve submitted weeks or return them with a reason; employees correct and resubmit returned weeks while earlier versions remain traceable. Managers also follow their projects.

This is a university project, built with Django. **The meetings, Jira work, commits and test runs displayed in the demo portal are sample data.** The portal is not connected to a real tool. Without environment variables the settings are for a local computer only.

## Sprint 1 manual testing

**Nusaiba (QA)** manually ran all **158 test cases** across seven features. The team reported **157 passes and 1 failure**.

[View the manual QA summary and feature test sheets](docs/README.md#manual-qa). The browser screenshots document a separate automated run.

## What works today

| Story | What it does | State |
| --- | --- | --- |
| [PB01 Sign-in and accounts](docs/PB01/README.md) | One sign-in page. Employees see only their own records, managers only their team's sent weeks | In `main`. Sprint 1 fix, added December 2026: five wrong passwords lock a user ID for 15 minutes. It needs `migrate` |
| [PB02 Timesheet suggestions](docs/PB02/README.md) | Suggests work for a week from calendar meetings and Jira | In `main` |
| [PB03 Edit and add hours](docs/PB03/README.md) | Confirm, edit or reject a suggestion, and add missing work | In `main` |
| [PB04 Submit timesheet](docs/PB04/README.md) | Check the week and send it. It shows Pending review and is locked | In `main` |
| [PB11 Project setup and assignments](docs/PB11/README.md) | Projects, tool links, team, tasks and a weekly capacity warning | In `main` |
| [PB12 Project progress](docs/PB12/README.md) | Collects project activity and shows tasks, completion, recent work and Delayed | In `main` |
| [PB05 Approve or return](docs/PB05/README.md) | Manager review, return reasons, owner correction/resubmission, immutable history and approved totals | In `main` (pull request 18); manual testing complete, sign-off pending |
| [PB06 Request leave](docs/PB06/README.md) | Ask for leave in everyday words or by choosing dates, check it, and send it once. It shows Pending validation | **Provisional, not BA-approved.** Built on the draft v0.3 rules. It needs `migrate` |
| [PB07 Leave rule check](docs/PB07/README.md) | Checks a request against the job type, balance, leave rules and holidays, and explains a refusal. Valid requests show Pending approval | **Provisional, not BA-approved.** It needs `migrate` and `load_pb07_data` |
| [PB08 Leave warnings](docs/PB08/README.md) | Shows OK, Warning or Blocked for workload, team absences and project deadlines. It is advice only | **Provisional, not BA-approved** |
| [PB09 Leave approval](docs/PB09/README.md) | The manager approves or rejects a request. Approval deducts the days once, and rejection needs a reason | **Provisional, not BA-approved.** It needs `migrate` |
| [PB10 Calendar and timesheet sync](docs/PB10/README.md) | Approved leave appears on the timesheet and the team calendar, and existing hours on that day are flagged | **Provisional, not BA-approved.** It needs `migrate` |

[Diagrams, test cases and evidence of each feature](docs/README.md#the-features) · [Test results](docs/README.md#test-results) · [Sprint 1 diagrams](docs/Overall-Diagrams/README.md) · [Sprint 1 review](docs/Sprint-1-Review/Overall-Development-Review.md)

`main` includes the Sprint 1 corrections and PB05. Job type, leave balance, leave rules and holidays come with PB07, which replaces draft pull request 16. Formal BA acceptance and QA sign-off remain open. New migrations must not be applied to a preserved original database without a backup and separate approval.

An online copy for QA can be hosted on PythonAnywhere. See the [PythonAnywhere QA environment guide](docs/Deployment/PythonAnywhere-QA-Environment.md).

## Set up a new copy on Windows

You need Python 3.14 and Git. Tested with Python 3.14.6, SQLite 3.50.4 and the versions in [requirements.txt](requirements.txt). Open PowerShell in the folder that should contain the project.

```powershell
git clone https://github.com/smart-leave-time/New-Smart-Time.git smart-time
Set-Location smart-time
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py load_pb07_data
```

Run the three load commands in this order. The first creates the accounts, timesheets and projects. The second adds the meetings, the Jira work and the working hours per weekday. The third adds job types, leave balances, leave rules and holidays. All can run again safely: they add only what is missing and keep your changes.

The sample accounts have no password. Choose one for each account you want to use, then start the portal:

```powershell
.\.venv\Scripts\python.exe manage.py changepassword E01
.\.venv\Scripts\python.exe manage.py changepassword M01
.\.venv\Scripts\python.exe manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) and stop the server with Ctrl+C. For the [admin pages](http://127.0.0.1:8000/admin/) create an administrator with `manage.py createsuperuser` first.

## Update a copy that already has data

For PB05, first follow the [safe database procedure](docs/PB05/03-Development/Database-Changes.md). Test an isolated copy and obtain separate approval before updating the preserved original database. Reversal is refused once new PB05 history exists.

New code can need new migrations (new columns, tables or database rules). If a page stops with “no such column”, `migrate` has not run. Stop the server, make a backup, then update:

```powershell
New-Item -ItemType Directory -Force backups
Copy-Item -LiteralPath db.sqlite3 -Destination "backups\db-before-update-$(Get-Date -Format yyyyMMdd-HHmmss).sqlite3"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py load_pb07_data
.\.venv\Scripts\python.exe manage.py check_records
```

`check_records` compares saved totals with the entries and changes nothing. Never commit `db.sqlite3` or a backup. They contain password hashes.

## Try it

| Sign in as | Role | What you see in a new copy |
| --- | --- | --- |
| E01 Ravi Perera | Employee of M01 | TS01 (Pending review, 6.00 h) and TS04 (Draft, 2.00 h). Total 8.00 h |
| E02 Maya Fernando | Employee of M01 | TS02 (Pending review, 4.00 h) |
| E03 Dev Costa | Employee of M02 | TS03 (Pending review, 7.00 h) |
| M01 Anu Silva | Manager | TS01 and TS02, 10.00 h. Projects PR001, PR002 and PR004 |
| M02 Isha Dias | Manager | TS03, 7.00 h. Project PR003 |

1. As E01 open **My Timesheet**, choose 7 December 2026 and select **Load Week**. You see 11 suggestions with 17.00 known hours and 0.00 recorded hours, because a suggestion is not recorded time.
2. Confirm one suggestion, edit one, reject one and add one entry with **+ Add work**. Only the confirmed and added hours count.
3. Select **Review and send**, read the warnings and send the week. It shows **Pending review** and can no longer be changed.
4. As M01 open the **Dashboard**. The week is in the list. Drafts are not.
5. Open that newly submitted week, choose Return for correction, enter a reason and confirm. As E01, correct returned work and resubmit. M01 can then approve the latest submission; E01 sees Approved, approved hours and the preserved history. See the [complete demonstration](docs/PB05/04-Testing/Test-Environment-Setup.md).
6. As M01 open **Projects**, then PR001. Select **Load Jira tasks**, then **View progress** and **Collect activity**. Select it again: nothing is added twice.

Sample TS01–TS03 have no real submission events. They remain visible but cannot receive review decisions. Use a newly submitted week for the PB05 demonstration. Manager detail access remains pending-only after a return or approval.

To see that records are private, open `/timesheets/TS04/` as M01. The portal answers **Access denied.**

## Commands

| Command (after `.\.venv\Scripts\python.exe manage.py`) | What it does |
| --- | --- |
| `test` | Runs all automated tests in a separate test database |
| `check`, `makemigrations --check --dry-run`, `migrate --check` | Find wrong settings, missing migration files and migrations that are not applied |
| `load_demo_data`, `load_pb02_data`, `load_pb07_data` | Add missing sample data |
| `check_records` | Compares totals and project records. Reads only |
| `collect_project_activities` | Collects project activity once. Add `--project PR001` for one project |

See the [PB05 developer test report](docs/PB05/04-Testing/Developer-Test-Report.md) for current branch results and the [Sprint 1 report](docs/Sprint-1-Review/Regression-Test-Report.md) for the baseline. Keep the PB02 sample workbook (`docs/PB02/01-Requirements/PB02-Sample-Data.xlsx`) where it is: the suggestion tests read it.

## How the code is organised

| File or folder | Job |
| --- | --- |
| `config/settings.py` | Settings of the project |
| `portal/models.py` | Tables and their rules |
| `portal/migrations/` | Every change of the database, in order. Old files are never edited |
| `portal/permissions.py` | Who may see what |
| `portal/views.py`, `portal/urls.py`, `portal/forms.py` | Pages, addresses and forms |
| `portal/suggestions.py` | PB02: which meetings and Jira work become suggestions |
| `portal/entries.py` | PB03: decisions, manual entries and totals |
| `portal/submission.py` | PB04: checks and sends a week |
| `portal/projects.py` | PB11: project IDs, team, capacity and Jira tasks |
| `portal/leave_dates.py`, `portal/leave.py` | PB06: reading everyday dates, and checking and sending a leave request |
| `portal/leave_check.py` | PB07: checking a leave request against rules, holidays and balance |
| `portal/leave_warnings.py` | PB08: workload, team and deadline warnings |
| `portal/leave_approval.py` | PB09: approving or rejecting leave and deducting the balance |
| `portal/leave_calendar.py` | PB10: leave on the timesheet and the team calendar |
| `portal/activities.py`, `portal/progress.py` | PB12: collecting activity and calculating the figures |
| `portal/templates/`, `portal/static/` | HTML, CSS and a little JavaScript |
| `portal/test*.py` | Automated tests |

Important rules are checked three times: in the form, in the model and in the database. The database rules are small SQLite triggers in the migrations, so they also work when somebody writes to the file directly.

## Documents

The [documentation overview](docs/README.md) lists all documents by story and role. Start with the [Sprint 1 review](docs/Sprint-1-Review/Overall-Development-Review.md) for the current state, the known limits and the open decisions.
