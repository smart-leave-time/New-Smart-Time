# Prepare a disposable test environment

Use a new private directory containing the tested source and workbooks. Keep it separate from the developer checkout. The ZIP packages are documentation only. Start without a database. If a database already exists, leave it intact and choose a different fresh directory. For any planned migration of populated data, first make and verify a private SQLite backup outside Git.

## Windows PowerShell

From the fresh project folder containing manage.py, use the same Python version where possible. Developer checks used Python 3.14.6, Django 6.0.11 and SQLite 3.50.4.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate --plan
python manage.py migrate
python manage.py showmigrations portal
python manage.py load_demo_data
python manage.py load_pb02_data
python manage.py changepassword E01
python manage.py changepassword E02
python manage.py changepassword M01
python manage.py runserver
```

Check that portal migrations through 0005 are applied. The loaders preserve earlier edits. They do not return used weeks to a blank state. Use the same private interactive setup for E03 or M02 if needed. Open `http://127.0.0.1:8000/`. Use a separate clean test instance when another scenario requires an untouched draft. Stop the server with Ctrl+C.

## Clock and fixtures

E01 uses 7–13 December 2026. At noon on 12 December in Colombo the test suite expects nine suggestions, 16.00 known hours and three blanks. After Sunday expect eleven, 17.00 and four blanks, including MT07 and JT10. The 4.25 result is the same. Record the real clock. Do not change the shared clock. If an exact timed fixture is unavailable, record the applicable later result separately and mark a required controlled variant Blocked.

The controlled developer example can be reproduced in the Django test database with `python manage.py test portal.test_pb03_manual.ManualTests.test_worked_example_and_dashboard`. It does not seed the website. Approved, rejected, changed-source and missing-schedule scenarios require separately supplied isolated fixtures. Never edit real employee records for a test.
