# PB12: Collect work activities and monitor project progress

Smart Time and Leave Assistance · Jira MPMT-57 · Epic E1 · Sprint 1 · Medium priority

Version 2.0 · 19 December 2026 · Branch `feature/pb12-activity-monitoring`

PB12 collects commits, Jira work, meetings and test runs from sample data. Each project manager sees one progress page with task completion, activity, test results and the latest work of each team member.

## Status

| Area | State |
| --- | --- |
| Development | Finished. Local commits only |
| Automated tests | 429 of 429 passed, including all 346 existing tests |
| Browser checks in Chrome | 40 of 40 passed |
| Manual QA | **Not done.** 26 checks are ready for Nusaiba |
| BA confirmation | **Open.** D-04 and seven smaller decisions |
| Independent review | **Open** |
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

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py collect_project_activities
.\.venv\Scripts\python.exe manage.py runserver
```

Back up `db.sqlite3` before `migrate` on a computer with data you want to keep. Sign in as the project's manager, open **Projects**, a project, then **View progress**.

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

Edit the `.md`, `.drawio` and `.xlsx` files. The PDFs are made from them.
