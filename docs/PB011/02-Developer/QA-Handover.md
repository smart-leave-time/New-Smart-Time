# QA handover

**Smart Time and Leave Assistance** · PB011 · Project setup, work environments and assignment

Review owner — Developer / Sanjay · v1.0 · 17 December 2026 · AI draft pending role review

> Ready for independent testing on a disposable copy. Release approval is pending.

Check manager-owned project setup, links, direct reports, weekly capacity, task creation and local Jira loading. Check the read-only employee view and denial paths. Keep submission, leave, live integrations and actual project hours outside this item.

## Prepare an isolated demonstration

Use a disposable checkout of main at 1fe2e22 without db.sqlite3. Create a Python 3.14 virtual environment, activate it and run python -m pip install -r requirements.txt. Confirm config/settings.py points to the new checkout. Run these commands only there.

~~~powershell
python manage.py migrate
python manage.py load_demo_data
python manage.py load_pb02_data
python manage.py changepassword M01
python manage.py changepassword E01
python manage.py runserver
~~~

Use http://127.0.0.1:8000/ and repeat changepassword privately for M02, E02 and E03 if needed. New accounts start without usable passwords. Never capture credentials. Recreate the sandbox to reset it. Repeating the loader preserves edits.

M01 Anu Silva manages E01 Ravi Perera and E02 Maya Fernando. M02 Isha Dias manages E03 Dev Costa. Use private test credentials only.

## Data and dependencies

Use a fresh disposable database with load_demo_data followed by load_pb02_data. Reset between independent cases. The existing database already has E02 on PR001 as QA for 1.00 h and all seven Portal tasks.

Use ../01-Business-Analyst/Sample-Data.xlsx for dates, people, activity and expected task keys. PB-01 profiles are required. With no PB-02 schedule expect an unknown warning. Clean PR001 starts with E01 only and zero tasks.

## Entry checks and evidence

229 Django tests passed, including 51 PB-11 tests and 178 earlier tests. Zero failures, errors or skips. Chrome produced five passing observations and three findings. All 48 independent manual cases are Not Run.

Start with Test-Plan.pdf and Test-Cases.xlsx. Use the traceability matrix to find a criterion. For each execution record the build, role, expected result, actual result, outcome and screenshot reference. Keep security-sensitive values out of the record.

| Check | Expected result |
| --- | --- |
| M01 on PR001 | Add E02 as Tester for 8.00. Save and show 32.00 against 28.00. Four extra hours would have reached equality. |
| Jira import | Seven new tasks then zero. JT05 is To do and six others are In progress. Existing manual keys are retained. |
| Completed PR004 | Preserve links. Refuse all edit, add and import requests. |
| E01 and M02 | E01 sees personal items on PR001 and PR004. M02 cannot view or change PR001. |
| Regression | Check TS01 at 6.00 h and manager draft denial. Re-run automated tests after changes. |

| Finding | Observed behaviour | Proposed priority and response |
| --- | --- | --- |
| PB011-D-01 | Case-insensitive uniqueness fails for Café and CAFÉ. Both saved as PR005 and PR006. | High · Implement consistent Unicode comparison in validation, storage and import. Check existing collisions first. |
| PB011-D-02 | Completed PR004 with no tasks invites the manager to add or load tasks although both actions are unavailable. | Medium · Give completed projects a neutral empty state. |
| PB011-D-03 | The save redirects to #team. At 1366 × 850 the warning starts 385 px above the viewport. The Team badge remains visible. | High · Place feedback near the Team target or move focus to the warning. |

Escalate contradictory external expectations to Warun. Sanjay should review the three findings, current membership rules and race handling. Nusaiba should verify and retest using independent data. Record any acceptance of risk explicitly before release.
