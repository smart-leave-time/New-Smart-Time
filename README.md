# Smart Time and Leave Assistance

Sprint 1, PB-01 is a read-only timesheet portal for employees and managers.
It uses Python 3.14, Django 6.0 and SQLite. Use this guide for local development.

## Start a new local copy in Windows PowerShell

Copy your repository's clone URL from GitHub. The clone contains only committed
and pushed changes. If you already have the project, start in the folder
containing manage.py and skip the clone commands.

~~~powershell
$repo = Read-Host "GitHub clone URL"
git clone --branch feature/pb01-centralized-system $repo smart-time
Set-Location smart-time
~~~

Create a virtual environment once. The commands below use its Python directly.

~~~powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py load_demo_data
~~~

Migrations create the tables and SQLite rules that keep roles separate.
The loader adds missing records from docs/PB01/Sample-Data.xlsx. Running it
again on unchanged data adds zero records. It preserves edits and stops if
account links conflict. Investigate conflicts before retrying.

## Sign in

New demo accounts start without usable passwords. On a fresh demo database,
set a private password for each account you want to try. Type it at the prompt.
Keep passwords out of Git. Skip password changes for existing accounts you use.

~~~powershell
.\.venv\Scripts\python.exe manage.py changepassword E01
.\.venv\Scripts\python.exe manage.py changepassword M01
.\.venv\Scripts\python.exe manage.py runserver
~~~

Open http://127.0.0.1:8000/ and use the ID and password you just set.
Press Ctrl+C in PowerShell to stop the server.

| ID | Name | Dashboard rows before any edits | Hours |
| --- | --- | --- | --- |
| E01 | Ravi Perera | TS01, TS04 (draft) | 8 |
| E02 | Maya Fernando | TS02 | 4 |
| E03 | Dev Costa | TS03 | 7 |
| M01 | Anu Silva | TS01, TS02 | 10 |
| M02 | Isha Dias | TS03 | 7 |

Employees see their own records. Managers see pending records for their team.
Try opening TS04 as E01. Sign out and press Back twice. Private information
should stay hidden. Sign in as M01 and visit /timesheets/TS04/ to check
that the portal displays Access denied.

## Administration and verification

To administer a new installation, run
`.\.venv\Scripts\python.exe manage.py createsuperuser`, then start the server
and visit /admin/. Create a user and link exactly one profile. Create manager
profiles first so each new employee can select one manager. A staff account
without a profile can use the admin site with suitable permissions.
There is no public registration. Admin edits change saved records.

~~~powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test
~~~

These check configuration, model changes and unapplied migrations, then run
the tests in a separate test database. Leave management and timesheet
submission or approval workflows are outside PB-01.
