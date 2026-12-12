# Smart Time and Leave Assistance

**Sprint 1 / PB-01 Centralized System** gives employees and managers one sign-in page for read-only timesheet access. Employees see their own records, including drafts. Managers see only **Pending review** records for their direct reports. There is no public registration, submission, approval or leave workflow.

## Local setup on Windows

Verified with Python 3.14.6, SQLite 3.50.4 and Git 2.56.1.windows.2. SQLite comes with this Python installation. [requirements.txt](requirements.txt) pins Django 6.0.11, asgiref 3.13.0, sqlparse 0.6.1 and tzdata 2026.6. Django renders HTML with CSS and plain JavaScript. No frontend build is required.

### 1. Choose the revision

Use PowerShell in a parent directory. Use a new destination for a clean installation. For an existing checkout, open the directory containing `manage.py` and skip cloning. Compare the full commit with the reviewer's build ID before recording QA results.

```powershell
$repo = Read-Host "GitHub clone URL"
git clone --branch feature/pb01-centralized-system $repo smart-time
Set-Location smart-time
git rev-parse HEAD
git status --short --branch
```

### 2. Install dependencies and prepare a fresh local database

Create the virtual environment once. Calling its Python directly avoids PowerShell activation requirements. Run the following commands on a new copy. In an existing project, review pending migrations and existing records before applying changes.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
```

`config/settings.py` uses local development settings with debug enabled, an empty host list, UTC and one `db.sqlite3` in the project root. No environment file or local key file is read. Keep this setup local. Review configuration separately before deployment. Keep private values and database files out of version control.

Migrations create Django and portal tables plus SQLite integrity triggers. The loader contains fixed values corresponding to [Sample-Data.xlsx](docs/PB01/Sample-Data.xlsx). It takes no workbook path. Editing the spreadsheet does not change the command. On an empty installation it creates five users, five profiles and four sheets. The reported count is **9** because it counts only profiles and sheets. Repeating the command with unchanged data reports **0**. Existing records retain edits. Conflicting account links or an occupied week for a missing sheet stop the transaction. Investigate conflicts instead of resetting data.

### 3. Verify the installation

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test --verbosity 2
```

These check for missing migration files, pending migrations and regressions. The test runner creates a separate database. The Stage 07 baseline is 57 tests. See the [developer report](docs/PB01/Stage-07-Review/Developer-Test-Report.md) for the tested revision and limitations.

### 4. Sign in and compare the demo

New demo accounts begin without usable passwords. Set one privately at the prompt for each ID you intend to use. Skip this step for accounts already configured. To create a local administrator, run `.\.venv\Scripts\python.exe manage.py createsuperuser` before starting the server.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword E01
.\.venv\Scripts\python.exe manage.py changepassword M01
.\.venv\Scripts\python.exe manage.py runserver
```

Open [the portal](http://127.0.0.1:8000/) or [Django admin](http://127.0.0.1:8000/admin/). Stop the server with Ctrl+C. In admin, create a user and link exactly one profile for portal access. Create managers first so each employee can select one. A staff account with suitable permissions can use admin without a portal profile. Admin edits affect stored records.

| User ID | Name | Expected visible sheets before edits | Hours |
| --- | --- | --- | ---: |
| E01 | Ravi Perera | TS01, TS04 (draft) | 8 |
| E02 | Maya Fernando | TS02 | 4 |
| E03 | Dev Costa | TS03 | 7 |
| M01 | Anu Silva | TS01, TS02 | 10 |
| M02 | Isha Dias | TS03 | 7 |

Open TS04 as E01, sign out and press Back twice. Private information should stay hidden. As M01, visit `/timesheets/TS04/` and expect HTTP 403 with **Access denied.** Use two browser profiles on the same server to compare shared data. Each clone has its own database.

## Project guide

- [Requirements and diagrams](docs/PB01/Requirements.md) and [traceability](docs/PB01/Stage-07-Review/Traceability.md)
- [Architecture](docs/PB01/Stage-07-Review/Architecture-and-Technology.md), [physical dictionary and ER diagram](docs/PB01/Stage-07-Review/Data-Dictionary.md) and [implementation notes](docs/PB01/Stage-07-Review/Implementation-Notes.md)
- [Handover and review findings](docs/PB01/Stage-07-Review/Review-and-demo.md) and [manual QA worksheet](docs/PB01/Stage-07-Review/QA-Checks.csv)
