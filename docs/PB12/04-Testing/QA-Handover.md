# QA handover

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

From Sanjay, Developer, to Nusaiba, QA · v2.7 · 20 December 2026

> **Manual QA has not started.** Use a new copy and follow the order below after the team authorizes the run. Results here are automated developer checks.

## 1. What to test

The progress page for managers, the collection of activity, access rules, privacy of drafts, and that PB01 to PB04 and PB11 still work.

| Start with | File |
| --- | --- |
| Steps and expected results | [Test cases](../Test-Cases/QA-Test-Cases-PB-12-Activities-and-monitoring.xlsx), 24 cases. Check numbers such as M03 in this document belong to the [checklist of 19 December](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB12/04-Testing/Manual-Testing-Checklist.xlsx) |
| What each requirement means | [User stories and acceptance criteria](../01-Requirements/User-Stories-and-Acceptance-Criteria.md) |
| Expected figures | [Sample data](../01-Requirements/Sample-Data.xlsx) |
| Where to write defects | [Defect register](Defect-Register.xlsx) |

## 2. Prepare a separate test copy

Test in a new folder with its own database. This gives the exact figures of the workbook and protects the shared data.

PB12 is part of `main`. Get it into a new folder. Do not copy an old project folder, because it can contain a used database. Then check that the folder contains `portal/migrations/0016_pb12_linked_ids.py`. If it is missing, the corrections of 20 December 2026 are not merged yet. Ask Sanjay which branch to use.

```powershell
git clone https://github.com/smart-leave-time/New-Smart-Time.git pb12-test
Set-Location pb12-test
git log -1 --oneline
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
.\.venv\Scripts\python.exe manage.py load_pb02_data
.\.venv\Scripts\python.exe manage.py changepassword M01
.\.venv\Scripts\python.exe manage.py changepassword M02
.\.venv\Scripts\python.exe manage.py changepassword E01
.\.venv\Scripts\python.exe manage.py changepassword E02
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Write the commit shown by `git log` into the sign-off form. Check `manage.py migrate --check` and `manage.py check_records` in this test copy. The latest portal migration is 0016. Choose the passwords yourself. Do not write them in a document. `createsuperuser` asks for a user name, for example `qa-admin`. The email can stay empty. You need this account only for M26. An account with staff status alone gets a 403 page there, because it has no permission to view the lists.

## 3. First checks, in this order

M03 and M25 need a database where nothing was collected. **Do them before you run the first collection.**

1. **M03:** open the progress of PR001. Nothing is collected by viewing it.
2. **M25:** as E01, load the timesheet suggestions. They do not need a collection.
3. **M04:** now run the first collection in a second PowerShell window:

```powershell
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Expected: **Read 46 records for all projects: 26 new, 2 already collected, 4 invalid, 9 unmatched, 5 skipped.** If you see other numbers, first check that nothing was collected before. If the first collection was too early, start again: use another empty test folder and repeat the steps from `migrate`.

The numbers are valid until 15 January 2030. One sample commit is dated then, to test a record in the future. After that date the result is 27 new and 4 skipped.

**M02, AC03.** Use a separate test project starting before yesterday. Set the end date to yesterday, today, tomorrow and blank in turn. Use the Sri Lanka date. Only yesterday should show **Delayed** alongside Planned, Active or On hold. Check that the saved status remains the same, and that the project list, the project page and the progress page show the same labels. Mark the overdue project Completed last and verify the label disappears. Check that the manager still cannot read an employee’s draft. D-12 awaits BA confirmation.

**M09, tasks.** Collecting activity does not add tasks. On PR001 follow the link on the progress page and select **Load Jira tasks** twice. Expected: 7 tasks, then no new ones.

## 4. What is not a defect

| You may notice | Why |
| --- | --- |
| The status of an existing task cannot be changed on the page | Decision D-04 waits for the BA |
| After Collect activity the page still says "No tasks yet" | Tasks are not collected. Add one, or use Load Jira tasks on the project page |
| Delayed is shown for a whole project, never for one task | Tasks have no due date. Decision D-12 waits for the BA |
| Nothing is collected automatically on your computer | The schedule is not registered. See the [Scheduling guide](../03-Development/Scheduling-Guide.md) |
| Some records are "invalid", "unmatched" or "skipped" | The sample data contains wrong records on purpose |
| No approved hours, chart or month filter | Left out by decision D-05 |
| After M07 the time of the last collection looks the same | The page shows hours and minutes. Wait one minute before you collect again |
| A cancelled or corrected meeting disappears from the page | The page follows the PB02 record |
| Session cleanup or a persistent write lock | F05 affects only Django session data. If SQLite refuses both writes, F07 leaves the warning and log without a history row |
| After a rename, Load Jira tasks finds no work under the old name | PB11 needs the same project ID and the same name. PB12 needs only the project ID. See [Implementation notes](../03-Development/Implementation-Notes.md), section 8 |
| `/favicon.ico` gives 404 | It existed before PB12 and has no effect |

## 5. Automated results

| Check | Result |
| --- | --- |
| Automated tests | All passed on 20 December 2026. Numbers and times are in the [regression test report](../../Sprint-1-Review/Regression-Test-Report.md) |
| Browser | Chrome: project list, project page and progress page, 320 to 1366 px. The complete workflow in Chrome and the Edge checks are from the version before, `fcc0d4e`. All of 19 December 2026. Newer checks are in the regression test report |
| Deliberate faults in copies of the code | First set: 42 of 42 noticed. Second set: 45 of 52. The seven gaps were closed on 20 December 2026, see [Implementation notes](../03-Development/Implementation-Notes.md), section 10 |
| Independent review | **None for this version.** The last review was made by the tool that wrote most of the code |
| Firefox, Safari, real phones, screen readers | **Not tested** |

Please repeat the important checks yourself. The sign-off in [QA-Sign-Off-Template.pdf](QA-Sign-Off-Template.pdf) is yours alone.
