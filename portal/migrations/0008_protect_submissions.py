# Keep 0007 and all six original timesheet triggers intact. SQLite is the
# supported database for this project. Only the small legacy marker is new.
from importlib import import_module

import django.db.models.deletion
from django.db import migrations, models
from django.db.migrations.recorder import MigrationRecorder

guard = import_module("portal.migrations.0004_pb02_integrity").guard

# Compare integer hundredths to avoid comparing floating point SUMs directly.
# Windows SQLite's clock can lag Python's by a timer tick. Allow one second
# of clock skew, but always require exact agreement with the transition.
MATCHING_WEEK = """
    SELECT 1 FROM portal_timesheet t
    JOIN portal_employeeprofile e ON e.id = t.employee_id
    WHERE t.id = NEW.timesheet_id AND t.status = 'pending_review'
      AND e.user_id = NEW.submitted_by_id
      AND t.total_hours = NEW.total_hours AND t.total_hours > 0
      AND t.updated_at = NEW.submitted_at
      AND julianday(NEW.submitted_at) IS NOT NULL
      AND julianday(NEW.submitted_at) <= julianday('now', '+1 second')
      AND round(t.total_hours * 100) = round(t.opening_hours * 100)
        + (SELECT coalesce(sum(round(s.final_hours * 100)), 0)
           FROM portal_timesheetsuggestion s
           WHERE s.timesheet_id = t.id AND s.confirmation_status = 'confirmed')
        + (SELECT coalesce(sum(round(m.hours * 100)), 0)
           FROM portal_manualtimesheetentry m WHERE m.timesheet_id = t.id)
"""


def verify_and_mark_legacy(apps, schema_editor):
    alias = schema_editor.connection.alias
    Sheet = apps.get_model("portal", "Timesheet")
    Legacy = apps.get_model("portal", "LegacyPendingSheet")
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"""
            SELECT NEW.id FROM portal_timesheetsubmission AS NEW
            WHERE NOT EXISTS ({MATCHING_WEEK})
               OR EXISTS (SELECT 1 FROM portal_timesheetsubmission other
                          WHERE other.timesheet_id = NEW.timesheet_id AND other.id != NEW.id)
            LIMIT 1
        """)
        bad = cursor.fetchone()
        if bad:
            raise RuntimeError(f"Review submission {bad[0]} before migrating. No data was repaired.")

    # Old records have no submission time. Only accept pre-0007 pending
    # records or the three known imported fixtures. Never invent evidence.
    applied = MigrationRecorder(schema_editor.connection).migration_qs.get(
        app="portal", name="0007_pb04_submission",
    ).applied
    pending = Sheet.objects.using(alias).filter(status="pending_review", submissions__isnull=True)
    samples = {"TS01": ("E01", 6), "TS02": ("E02", 4), "TS03": ("E03", 7)}
    for sheet in pending.select_related("employee"):
        sample = (str(sheet.week_start) == "2026-11-30"
                  and samples.get(sheet.timesheet_id) == (sheet.employee.employee_id, sheet.total_hours)
                  and sheet.opening_hours == sheet.total_hours)
        if sheet.updated_at >= applied and not sample:
            raise RuntimeError(f"Missing submission for {sheet.timesheet_id}. Review before migrating.")
        Legacy.objects.using(alias).create(timesheet_id=sheet.pk)


HAS_EVENT = "EXISTS (SELECT 1 FROM portal_timesheetsubmission WHERE timesheet_id = OLD.id)"


class Migration(migrations.Migration):
    dependencies = [("portal", "0007_pb04_submission")]

    operations = [
        migrations.CreateModel(
            name="LegacyPendingSheet",
            fields=[
                ("timesheet", models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE, primary_key=True,
                    serialize=False, to="portal.timesheet",
                )),
            ],
        ),
        migrations.RunPython(verify_and_mark_legacy, migrations.RunPython.noop),
        guard("pb04_sheet_update", "UPDATE", "portal_timesheet", HAS_EVENT,
              "A submitted week is read-only"),
        guard("pb04_sheet_delete", "DELETE", "portal_timesheet", HAS_EVENT,
              "A submitted week cannot be removed"),
        # SQLite REPLACE can delete a conflicting row without firing DELETE triggers.
        guard("pb04_sheet_replace", "INSERT", "portal_timesheet", """
            EXISTS (SELECT 1 FROM portal_timesheet t JOIN portal_timesheetsubmission s
                    ON s.timesheet_id = t.id
                    WHERE t.id = NEW.id OR t.timesheet_id = NEW.timesheet_id OR
                          (t.employee_id = NEW.employee_id AND t.week_start = NEW.week_start))
        """, "Cannot replace a submitted week"),
        guard("pb04_sender_account", "UPDATE", "portal_employeeprofile", """
            NEW.user_id != OLD.user_id AND EXISTS (
                SELECT 1 FROM portal_timesheet t JOIN portal_timesheetsubmission s
                ON s.timesheet_id = t.id WHERE t.employee_id = OLD.id)
        """, "Cannot replace the account that submitted work"),
        guard("pb04_submission_delete", "DELETE", "portal_timesheetsubmission",
              "1", "Submission history cannot be removed"),
        # PB04 has only one pending cycle. A future return/resend migration
        # can scope this guard to the current cycle without dropping history.
        guard("pb04_submission_insert", "INSERT", "portal_timesheetsubmission", f"""
            NOT EXISTS ({MATCHING_WEEK})
            OR EXISTS (SELECT 1 FROM portal_legacypendingsheet WHERE timesheet_id = NEW.timesheet_id)
            OR EXISTS (SELECT 1 FROM portal_timesheetsubmission
                       WHERE timesheet_id = NEW.timesheet_id OR id = NEW.id)
        """, "Submission must match one new pending week"),
    ]
