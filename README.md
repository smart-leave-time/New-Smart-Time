# Smart Time and Leave Assistance

Employees review suggested hours, add manual entries and submit a weekly timesheet. Managers see submitted weeks from their team and track project activity. Meetings, Jira tasks, commits and test runs use sample data.

[Feature documents](docs/README.md) · [Sprint 1 diagrams](docs/Overall-Diagrams/README.md) · [Study plan](docs/Planning/Study-Plan.md)

## Sprint 1

| Story | Portal workflow | Development scope |
| --- | --- | --- |
| [PB01](docs/PB01/) | Sign in and see permitted timesheets | Implemented |
| [PB02](docs/PB02/) | Suggest weekly hours from sample meetings and Jira | Implemented |
| [PB03](docs/PB03/) | Review suggestions and add hours | Implemented |
| [PB04](docs/PB04/) | Submit a week for review | Implemented |
| [PB05](docs/PB05/) | Approve or return a timesheet | Planned only |
| [PB11](docs/PB11/) | Create projects and assign people and tasks | Implemented |
| [PB12](docs/PB12/) | Collect sample activity and monitor progress | Implemented |

Manager approval and return are planned under PB05. Leave requests and rules are planned for Sprint 2. Implementation status does not certify QA or business acceptance.

## Start a new local demo

Use PowerShell with Python 3.12 or later. Django uses SQLite and serves the HTML, CSS and JavaScript directly. Use a fresh directory. If you already have a database, back it up outside the repository before any migration. Run the sample loaders only in a demo environment.

```powershell
git clone https://github.com/smart-leave-time/New-Smart-Time.git
Set-Location New-Smart-Time
py -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python manage.py migrate
& $python manage.py load_demo_data
& $python manage.py load_pb02_data
& $python manage.py changepassword E01
& $python manage.py changepassword M01
& $python manage.py runserver
```

Choose private demo passwords when prompted. Open [the portal](http://127.0.0.1:8000/). Sign in as E01, open **My Timesheet**, and select the week starting 7 December 2026. Review suggestions and record hours before submitting. Sign out and use M01 to check the pending week. Under **Projects**, open PR001 and select **Progress** then **Collect activity**. Use **Load Jira tasks** separately to populate tasks.

## Verify changes

Stop the server with Ctrl+C. In the same terminal, run the following checks.

```powershell
& $python manage.py check
& $python manage.py makemigrations --check --dry-run
& $python manage.py migrate --check
& $python manage.py check_records
& $python manage.py test
```

Tests use a separate database. Keep the PB02 sample workbook in the repository because the suggestion tests read it. Counts in historical reports apply to the revision tested.

Use the development settings locally only. Keep databases, backups, credentials and virtual environments out of Git.
