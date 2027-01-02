"""Migration verification in temporary files, without touching any developer database."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap

from django.conf import settings
from django.test import SimpleTestCase


class PB05MigrationTests(SimpleTestCase):
    def run_isolated(self, body):
        with tempfile.TemporaryDirectory(prefix="pb05-migration-") as directory:
            script = """
import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
from django.conf import settings
settings.DATABASES['default']['NAME'] = os.environ['PB05_MIGRATION_DB']
import django
django.setup()
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.exceptions import IrreversibleError
from io import StringIO
from portal.models import Timesheet, TimesheetReview
from portal.reviews import decide_submission
from portal.submission import send_week, review_version, submission_review
# These databases stop at migration 0017 or 0018, before the PB-10 leave table exists.
import portal.suggestions
portal.suggestions.leave_lines = lambda *args: []
call_command('migrate', 'auth', verbosity=0, stdout=StringIO())
def migrate(target):
    call_command('migrate', 'portal', target, verbosity=0, stdout=StringIO())
def rows():
    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'portal_%' ORDER BY name")
        tables = [row[0] for row in cursor.fetchall()]
        return {table: list(cursor.execute('SELECT * FROM '+table+' ORDER BY 1')) for table in tables}
def triggers():
    with connection.cursor() as cursor:
        cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger'")
        return dict(cursor.fetchall())
""" + textwrap.dedent(body)
            result = subprocess.run(
                [sys.executable, "-c", script], cwd=settings.BASE_DIR,
                env={**os.environ, "PB05_MIGRATION_DB": str(Path(directory) / "isolated.sqlite3")},
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fresh_install_and_populated_upgrade_preserve_old_rows_and_safe_reversal(self):
        self.run_isolated('''
            migrate('0016_pb12_linked_ids')
            call_command('load_demo_data', stdout=StringIO())
            call_command('load_pb02_data', stdout=StringIO())
            sheet = Timesheet.objects.get(timesheet_id='TS04')
            # PB04 event before PB05, created with historical models/raw SQL: no
            # PB05 snapshot or manager decision is invented before migration.
            from django.utils import timezone
            when = timezone.now()
            Timesheet.objects.filter(pk=sheet.pk).update(status='pending_review', updated_at=when)
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO portal_timesheetsubmission (timesheet_id,submitted_by_id,total_hours,submitted_at) VALUES (%s,%s,2,%s)", [sheet.pk,sheet.employee.user_id,connection.ops.adapt_datetimefield_value(when)])
            before, guards = rows(), triggers()
            migrate('0017_pb05_review_cycles')
            after = rows()
            assert all(after[table] == records for table, records in before.items())
            assert {name:sql for name,sql in guards.items() if name.startswith(('pb11_', 'pb12_'))}.items() <= triggers().items()
            from portal.models import SubmissionSnapshot
            snapshot = SubmissionSnapshot.objects.get()
            assert snapshot.captured_from_migration and snapshot.data['opening_hours'] == '2.00'
            call_command('check_records', stdout=StringIO())
            migrate('0016_pb12_linked_ids')
            assert rows() == before
            assert triggers() == guards
            migrate('0017_pb05_review_cycles')
            with connection.cursor() as cursor:
                assert cursor.execute('PRAGMA integrity_check').fetchone() == ('ok',)
                assert cursor.execute('PRAGMA foreign_key_check').fetchall() == []
        ''')

    def test_reversal_refuses_to_destroy_new_pb05_history(self):
        self.run_isolated('''
            migrate('0017_pb05_review_cycles')
            call_command('load_demo_data', stdout=StringIO())
            sheet = Timesheet.objects.get(timesheet_id='TS04')
            send_week(sheet.employee.user, sheet.timesheet_id, review_version(sheet, submission_review(sheet)))
            sheet.refresh_from_db()
            event = sheet.submissions.get()
            decide_submission(sheet.employee.manager.user, sheet.timesheet_id, event.pk, 'rejected', 'Correct hours.')
            before = rows()
            try:
                migrate('0016_pb12_linked_ids')
            except IrreversibleError:
                pass
            else:
                raise AssertionError('Unsafe history loss was allowed')
            assert rows() == before
            assert TimesheetReview.objects.count() == 1
            assert Timesheet.objects.get(pk=sheet.pk).status == 'rejected'
        ''')

    def test_complete_resubmission_upgrade_preserves_history_and_reverses_guards(self):
        self.run_isolated('''
            migrate('0017_pb05_review_cycles')
            call_command('load_demo_data', stdout=StringIO())
            sheet = Timesheet.objects.get(timesheet_id='TS04')
            send_week(sheet.employee.user, sheet.timesheet_id, review_version(sheet, submission_review(sheet)))
            event = sheet.submissions.get()
            decide_submission(sheet.employee.manager.user, sheet.timesheet_id, event.pk, 'rejected', 'Correct hours.')
            before, guards = rows(), triggers()
            migrate('0018_pb05_complete_resubmission')
            assert rows() == before
            changed = {name for name, sql in guards.items() if triggers().get(name) != sql}
            assert changed == {'pb04_sheet_update', 'pb04_submission_insert', 'pb05_capture_submission'}
            assert len(triggers()) == len(guards)
            migrate('0017_pb05_review_cycles')
            assert rows() == before and triggers() == guards
            migrate('0018_pb05_complete_resubmission')
            sheet.refresh_from_db()
            send_week(sheet.employee.user, sheet.timesheet_id, review_version(sheet, submission_review(sheet)))
            sheet.refresh_from_db()
            assert sheet.status == 'pending_review' and sheet.submissions.count() == 2
            from portal.models import SubmissionSnapshot
            assert SubmissionSnapshot.objects.count() == 2
            call_command('check_records', stdout=StringIO())
        ''')

    def test_complete_resubmission_upgrade_refuses_existing_incomplete_cycle(self):
        self.run_isolated('''
            migrate('0017_pb05_review_cycles')
            call_command('load_demo_data', stdout=StringIO())
            sheet = Timesheet.objects.get(timesheet_id='TS04')
            send_week(sheet.employee.user, sheet.timesheet_id, review_version(sheet, submission_review(sheet)))
            event = sheet.submissions.get()
            decide_submission(sheet.employee.manager.user, sheet.timesheet_id, event.pk, 'rejected', 'Correct hours.')
            # Reproduce the actual 0017 gap before applying its corrective migration.
            Timesheet.objects.filter(pk=sheet.pk).update(status='pending_review')
            before, guards = rows(), triggers()
            try:
                migrate('0018_pb05_complete_resubmission')
            except RuntimeError as error:
                assert 'no new unreviewed submission' in str(error)
            else:
                raise AssertionError('An incomplete old cycle was silently accepted')
            assert rows() == before and triggers() == guards
            assert sheet.submissions.count() == 1
            from django.db.migrations.recorder import MigrationRecorder
            assert not MigrationRecorder(connection).migration_qs.filter(
                app='portal', name='0018_pb05_complete_resubmission').exists()
        ''')
