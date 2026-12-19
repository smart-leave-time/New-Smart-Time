# PB12: Collect work activities and monitor project progress

Smart Time and Leave Assistance · Jira MPMT-57 · Epic E1 · Sprint 1 · Medium priority

Version 2.5 · 19 December 2026 · Branch `feature/pb12-activity-monitoring`. Earlier reports and dated evidence describe their original runs.

PB12 collects commits, Jira work, meetings and test runs from sample data. Each project manager sees one progress page with task completion, activity, test results and the latest work of each team member.

The three criteria in *Product Backlog.xlsx*, D8, passed the [developer checks](Final-Verification-Report.md). For AC03 the manager sees **Delayed** after the local project end date until the project is Completed. This reading is pending BA confirmation. Tasks have no deadlines.

## Status

| Area | State |
| --- | --- |
| Development | Local corrections awaiting review and commit |
| Automated tests | 471 passed. The previous 462 also passed before changes |
| Browser checks | Chrome workflow and Edge delayed and completed pages checked at 320 to 1366 px |
| Manual QA | **Not done.** 26 checks are ready for Nusaiba |
| BA confirmation | **Open.** D-01, D-04 and D-06 through D-12. [Decision list](01-Business-Analyst/Requirements.md) |
| Review | [Final reassessment](Final-Verification-Report.md) covers F01–F13 and N01–N03. No independent sign-off on this patch |
| Limits | Session messages (F05), sustained database lock (F07), sample inputs and unresolved business decisions. See [Implementation notes](02-Developer/Implementation-Notes.md) |
| Database | Original still at 0011. Tested 0012 through 0014 and the sample loader on copies |
| GitHub and Jira | **Not pushed, no pull request, Jira not changed** |

Details and limitations are in the [Final verification report](Final-Verification-Report.md).

## Where to start

| You are | Read first | Then |
| --- | --- | --- |
| Warun, Business Analyst | [Requirements](01-Business-Analyst/Requirements.pdf), section 22 | [Business rules](01-Business-Analyst/Business-Rules.pdf), [Activity diagram](01-Business-Analyst/Activity-Diagram.pdf) |
| Sanjay, Developer | [Technical study guide](02-Developer/Technical-Study-Guide.pdf) | [Demo and viva guide](02-Developer/Demo-and-Viva-Guide.pdf) |
| Nusaiba, QA | [QA handover](02-Developer/QA-Handover.pdf) | [Manual testing checklist](03-QA/Manual-Testing-Checklist.xlsx) |
| Miyashi, Scrum Master | [Definition of Done](04-Scrum-Master/Definition-of-Done.pdf) | [Risk and impediment register](04-Scrum-Master/Risk-and-Impediment-Register.xlsx) |
| Reviewer or lecturer | [Final verification report](Final-Verification-Report.md) | [Technical design](02-Developer/Technical-Design.pdf) |

## How PB12 fits into the system

The manager creates a project and the employees work in their tools. From there two separate paths read the same meeting and Jira records:

- **Progress:** the schedule collects activity and the manager monitors the project (PB12).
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

Only after the owner authorizes an upgrade, stop all writers and take a new backup. For this review, run these commands in an isolated copy only.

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

Sign in as the project's manager, open **Projects**, a project, then **View progress**. For testing, follow the [QA handover](02-Developer/QA-Handover.md), because two checks come before the first collection.

To collect every 15 minutes, follow the [Scheduling guide](02-Developer/Scheduling-Guide.pdf). No schedule has been registered.

## Contents

| Folder or file | Contents |
| --- | --- |
| [01-Business-Analyst](01-Business-Analyst/) | Requirements, stories, rules, access, sample data, diagrams, wireframes |
| [02-Developer](02-Developer/) | Design, database, logic, scheduling, tests, study guide, viva guide, Git history |
| [03-QA](03-QA/) | Test plan, cases, traceability, execution, checklist, defects, evidence, sign-off form |
| [04-Scrum-Master](04-Scrum-Master/) | Backlog extract, tasks, Ready, Done, risks, review, retrospective |
| [Evidence](Evidence/) | Original test output and screenshots |
| [Development progress](Development-Progress.md) | Stages 00 to 18 |
| [Documentation consistency report](Documentation-Consistency-Report.pdf) | How the documents were compared |
| [Final verification report](Final-Verification-Report.md) | Every requirement with evidence and status |
| [Independent reassessment brief](Independent-Reassessment-Brief.md) | Task for the second independent review |

Edit the `.md`, `.drawio` and `.xlsx` files. The PDFs are made from them.
