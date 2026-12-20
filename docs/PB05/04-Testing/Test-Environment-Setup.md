# PB05 test setup and demonstration

Use a clean checkout of `feature/pb05-timesheet-approval`. The preserved original working folder is not the development version. The current isolated checkout is `C:\Users\kugan\AppData\Local\Temp\Smart-Time-PB05-Development`.

Python 3.14.6, Django 6.0.11, SQLite and the existing requirements were used. The executable available in this session is `C:\Users\kugan\OneDrive\Desktop\New Smart Time\.venv\Scripts\python.exe`; use it in place of `python` below if Python is not on PATH. Reusing that executable does not reuse its original project's database: Django settings resolve the database under the clean checkout.

```powershell
cd C:\Users\kugan\AppData\Local\Temp\Smart-Time-PB05-Development
python manage.py migrate
python manage.py load_demo_data
python manage.py load_pb02_data
python manage.py changepassword E01
python manage.py changepassword M01
python manage.py changepassword M02
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py check_records
python manage.py test
python manage.py runserver
```

Set your own local passwords interactively; none are provided in the repository. Demo loaders create unusable initial passwords. Do not copy a private database or real credentials into the repository. Tests use their own database.

## Demonstration

1. Sign in as E01. Open My Timesheet and load 7 December 2026.
2. Confirm Monday MT01 (0.50), edit Monday JT01 to 2.50 and confirm, reject Monday JT02, add 1.25 manual Portal hours on 8 December. Recorded total: 4.25.
3. Choose Review and send, inspect warnings and manager, then send. The sheet is Pending review and locked.
4. Sign in as M02 and try that detail URL: denied. As M01, open it from Pending timesheets and inspect entries/warnings/history.
5. Try returning with a blank reason: refused. Enter a reason, select Return for correction, check confirmation and save.
6. As E01, see Needs correction and the reason. Reopen JT01, confirm it at 2.00 (total 3.75), edit the manual row to 1.50 (total 4.00). Adding/removing an extra 0.50 demonstrates missing/incorrect manual work.
7. Resubmit. M01 sees earlier 4.25 evidence plus the new 4.00 submission. Return again with a second reason.
8. E01 reopens JT02 and confirms missing work at 0.25. Resubmit 4.25. M01 approves this third cycle.
9. E01 sees Approved and 4.25 approved hours once, all three historical submissions and both reasons. Editing is unavailable. M01's pending list no longer includes the sheet, but its current-team approved aggregate includes 4.25.

Sample pending TS01–TS03 predate submission evidence; they intentionally have no decision form. Demonstrate using the newly submitted week, not those legacy samples.

Browser scripts use fresh temporary databases/profiles, random in-memory passwords and the installed Chrome/Edge executables. `websocket-client` is a separate tooling dependency. Run `scripts/browser_workflow.py --browser chrome --evidence <folder>` (or edge) with that tool available. The copy verifier requires explicit distinct source/new-copy paths and refuses to overwrite its destination.

If Git reports ownership of this agent-created checkout, use command-scoped trust, for example `git -c safe.directory=C:/Users/kugan/AppData/Local/Temp/Smart-Time-PB05-Development status`. Alternatively clone the published branch into a new folder owned by your normal account. No global Git settings need to change.
