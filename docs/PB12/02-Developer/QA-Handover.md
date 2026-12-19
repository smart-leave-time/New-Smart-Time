# QA handover

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

From Sanjay, Developer, to Nusaiba, QA · v2.0 · 19 December 2026

> **Ready for manual testing. No manual test has been done yet.** All results below come from automated checks by the developer's side.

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
.\.venv\Scripts\python.exe manage.py runserver
```

Choose the passwords yourself. Do not write them in a document.

## 3. First check

In a second PowerShell window, run:

```powershell
.\.venv\Scripts\python.exe manage.py collect_project_activities
```

Expected: **Read 46 records for all projects: 26 new, 2 already collected, 4 invalid, 9 unmatched, 5 skipped.** If you see other numbers, the database is not fresh.

## 4. What is not a defect

| You may notice | Why |
| --- | --- |
| The status of an existing task cannot be changed on the page | Decision D-04 waits for the BA |
| Nothing is collected automatically on your computer | The schedule is not registered. See the [Scheduling guide](Scheduling-Guide.md) |
| 2 commits or more are "unmatched" | The sample data contains wrong records on purpose |
| No approved hours, chart or month filter | Left out by decision D-05 |
| `/favicon.ico` gives 404 | It existed before PB12 and has no effect |

## 5. Automated results

| Check | Result on 19 December 2026 |
| --- | --- |
| Automated tests | 429 passed, 0 failed (346 existing and 83 new) |
| Browser checks in Chrome | 40 passed, 0 failed, at six screen widths |
| Deliberate faults in copies of the code | 14 of 14 noticed by the tests |
| Firefox, Safari, real phones, screen readers | **Not tested** |

Please repeat the important checks yourself. The sign-off in [QA-Sign-Off-Template.pdf](../03-QA/QA-Sign-Off-Template.pdf) is yours alone.
