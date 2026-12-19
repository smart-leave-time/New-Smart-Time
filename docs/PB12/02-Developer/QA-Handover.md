# QA handover

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

From Sanjay, Developer, to Nusaiba, QA · v2.3 · 19 December 2026

> **Wait for Sanjay's start. No manual test has been done yet.** An independent review said on 19 December 2026 that the first version was not ready. Ten of its 13 findings are corrected. A second independent review is prepared. All results below come from automated checks by the developer's side.

## 1. What to test

The progress page for managers, the collection of activity, access rules, privacy of drafts, and that PB01 to PB04 and PB11 still work.

| Start with | File |
| --- | --- |
| Steps and expected results | [Manual testing checklist](../03-QA/Manual-Testing-Checklist.xlsx) |
| What each requirement means | [User stories and acceptance criteria](../01-Business-Analyst/User-Stories-and-Acceptance-Criteria.md) |
| Expected figures | [Sample data](../01-Business-Analyst/Sample-Data.xlsx) |
| Where to write defects | [Defect register](../03-QA/Defect-Register.xlsx) |

## 2. Prepare a separate test copy

Test in a new folder with its own database. This gives the exact figures of the workbook and protects the shared data.

PB12 is not on GitHub yet. Copy the project folder without `.venv` and `db.sqlite3`, or wait until the branch is pushed. Then, in the new folder:

```powershell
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

Choose the passwords yourself. Do not write them in a document. `createsuperuser` asks for a user name, for example `qa-admin`. The email can stay empty. You need this account only for M26. An account with staff status alone gets a 403 page there, because it has no permission to view the lists.

## 3. First checks, in this order

M03 and M25 need a database where nothing was collected. **Do them before you run the first collection.**

1. **M03:** open the progress of PR001. Nothing is collected by viewing it.
2. **M25:** as E01, load the timesheet suggestions. They do not need a collection.
3. **M04:** now run the first collection in a second PowerShell window:

```powershell
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Expected: **Read 46 records for all projects: 26 new, 2 already collected, 4 invalid, 9 unmatched, 5 skipped.** If you see other numbers, first check that nothing was collected before. If the first collection was too early, start again: stop the server, delete `db.sqlite3` **in the test copy only**, and repeat the steps from `migrate`.

The numbers are valid until 15 January 2030. One sample commit is dated then, to test a record in the future. After that date the result is 27 new and 4 skipped.

## 4. What is not a defect

| You may notice | Why |
| --- | --- |
| The status of an existing task cannot be changed on the page | Decision D-04 waits for the BA |
| Nothing is collected automatically on your computer | The schedule is not registered. See the [Scheduling guide](Scheduling-Guide.md) |
| Some records are "invalid", "unmatched" or "skipped" | The sample data contains wrong records on purpose |
| No approved hours, chart or month filter | Left out by decision D-05 |
| After M07 the time of the last collection looks the same | The page shows hours and minutes. Wait one minute before you collect again |
| A cancelled or corrected meeting disappears from the page | The page follows the PB02 record |
| The limits F05, F07, F12, N01 and N02 | Known. See the [Implementation notes](Implementation-Notes.md), section 7 |
| After a project is renamed, Load Jira tasks finds no new tasks and a message says so | This is PB11. It finds tasks by project name and leaves out records with the ID of another project. See the [Implementation notes](Implementation-Notes.md), section 8 |
| `/favicon.ico` gives 404 | It existed before PB12 and has no effect |

## 5. Automated results

| Check | Result on 19 December 2026 |
| --- | --- |
| Automated tests | 462 passed, 0 failed (346 existing, 113 new for PB12, 3 for a correction in PB11) |
| Browser checks in Chrome | 40 passed, 0 failed, at six screen widths. Done before the last two small corrections (N03 and PB11) |
| Deliberate faults in copies of the code | 42 of 42 noticed by the tests |
| Independent review | 13 findings in the first version. 10 fixed, 3 known limitations. The corrections were not reviewed again |
| Firefox, Safari, real phones, screen readers | **Not tested** |

Please repeat the important checks yourself. The sign-off in [QA-Sign-Off-Template.pdf](../03-QA/QA-Sign-Off-Template.pdf) is yours alone.
