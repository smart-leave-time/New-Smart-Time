# QA environment setup

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Isolated test environment

Use the local project virtual environment with Python 3.14.6, Django 6.0.11 and SQLite. From the project root run `.\.venv\Scripts\python.exe manage.py test portal.test_pb04_submission portal.test_pb04_protection`. Django creates and destroys its own temporary database. Do not run fixture corruption or reversal tests against the shared database.

For a fresh browser demonstration use this PowerShell block. It launches an isolated temporary SQLite file, migrates it, imports the existing samples and prompts privately for a temporary password used only in this local demonstration. The server listens on loopback. Closing the server normally releases the disposable directory. Use a separate environment approved for physical device testing.

~~~powershell
@'
from pathlib import Path
from tempfile import TemporaryDirectory
from getpass import getpass
import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
from django.conf import settings
with TemporaryDirectory(prefix='pb04-qa-') as folder:
    db = Path(folder) / 'demo.sqlite3'
    settings.DATABASES['default']['NAME'] = str(db)
    django.setup()
    from django.db import connection, connections
    from django.core.management import call_command
    from django.contrib.auth import get_user_model
    assert Path(connection.settings_dict['NAME']) == db and not db.exists()
    try:
        for task in ('migrate', 'load_demo_data', 'load_pb02_data'):
            call_command(task, interactive=False) if task == 'migrate' else call_command(task)
        pw = getpass('Temporary local demo password: ')
        if not pw:
            raise ValueError('A temporary password is required')
        for user in get_user_model().objects.all():
            user.set_password(pw)
            user.save(update_fields=['password'])
        call_command('runserver', '127.0.0.1:8010', use_reloader=False)
    finally:
        connections.close_all()
'@ | .\.venv\Scripts\python.exe -
~~~

Open `http://127.0.0.1:8010/` in separate private browser sessions. Use E01 for the happy path, E02 for another employee, M01 for the direct manager and M02 for the other team. No passwords belong in workbooks, reports or screenshots. Use Ctrl+C when finished. Restart the block for an independent fixture.

## Evidence protocol

Record build, environment, date and browser. Capture the review, pending week, manager amount and denial without personal data. With a current date after 13 December the E01 fixture has 11 suggestions before decisions and eight after them. A fixed noon clock on 12 December has nine and six. Both give the same 4.25 recorded total. Use the browser date explicitly.

If a test fails, keep the page and steps, mark Fail and create a ticket in the defect template. If a device or test environment is unavailable mark Blocked and record why.
