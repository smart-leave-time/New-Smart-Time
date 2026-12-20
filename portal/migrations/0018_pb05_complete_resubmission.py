"""A returned sheet becomes pending only with its new submission and snapshot."""

from importlib import import_module

from django.db import migrations

pb05 = import_module("portal.migrations.0017_pb05_review_cycles")
guard = pb05.guard


def check_pending_cycles(apps, schema_editor):
    # 0017 allowed a direct returned->pending UPDATE without a new event. Refuse
    # such pre-existing damage instead of inventing history or silently fixing it.
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("""
            SELECT t.timesheet_id FROM portal_timesheet t
            JOIN portal_timesheetreview r ON r.submission_id = (
                SELECT max(id) FROM portal_timesheetsubmission WHERE timesheet_id = t.id)
            WHERE t.status = 'pending_review' LIMIT 1
        """)
        invalid = cursor.fetchone()
        if invalid:
            raise RuntimeError(
                f"Pending week {invalid[0]} has no new unreviewed submission. "
                "Review this incomplete cycle before migrating; no records were changed."
            )


OLD_GUARDS = {op.reverse_sql.split()[-1]: op for op in pb05.NEW_GUARDS
              if isinstance(op, migrations.RunSQL)}

NEW_PENDING_EVENT = """
    SELECT 1 FROM portal_timesheetsubmission e
    JOIN portal_employeeprofile employee ON employee.id = OLD.employee_id
    WHERE e.timesheet_id = OLD.id
      AND e.id = (SELECT max(id) FROM portal_timesheetsubmission WHERE timesheet_id = OLD.id)
      AND e.submitted_by_id = employee.user_id
      AND e.total_hours = NEW.total_hours AND e.total_hours > 0
      AND e.submitted_at = NEW.updated_at
      AND NOT EXISTS (SELECT 1 FROM portal_timesheetreview WHERE submission_id = e.id)
      AND EXISTS (SELECT 1 FROM portal_timesheetreview r WHERE r.decision = 'rejected'
          AND r.submission_id = (SELECT max(id) FROM portal_timesheetsubmission
              WHERE timesheet_id = OLD.id AND id < e.id))
"""

RETURNED_MATCH = (pb05.pb04.MATCHING_WEEK
    .replace("t.status = 'pending_review'", "t.status = 'rejected'")
    .replace("AND t.updated_at = NEW.submitted_at", "")
    + f" AND ({pb05.RETURNED})")

NEW_GUARDS = [
    guard("pb04_sheet_update", "UPDATE", "portal_timesheet", f"""
        {pb05.pb04.HAS_EVENT} AND (
          NEW.id != OLD.id OR NEW.timesheet_id != OLD.timesheet_id
          OR NEW.employee_id != OLD.employee_id OR NEW.week_start != OLD.week_start
          OR NEW.opening_hours != OLD.opening_hours OR NEW.created_at != OLD.created_at
          OR NOT (
            (OLD.status = 'rejected' AND NEW.status = 'rejected' AND EXISTS (
                SELECT 1 FROM portal_timesheet t WHERE t.id = OLD.id AND ({pb05.RETURNED}))
              AND EXISTS (SELECT 1 FROM portal_timesheet t WHERE t.id = OLD.id
                AND {pb05.TOTAL_MATCH.replace('t.total_hours', 'NEW.total_hours')}))
            OR (OLD.status = 'rejected' AND NEW.status = 'pending_review'
              AND NEW.total_hours = OLD.total_hours AND EXISTS ({NEW_PENDING_EVENT}))
            OR (OLD.status = 'pending_review' AND NEW.status IN ('approved', 'rejected')
              AND NEW.total_hours = OLD.total_hours AND EXISTS (
                SELECT 1 FROM portal_timesheetreview r
                WHERE r.submission_id = (SELECT max(id) FROM portal_timesheetsubmission WHERE timesheet_id = OLD.id)
                  AND r.decision = NEW.status AND r.reviewed_at = NEW.updated_at))
          ))
    """, "A returned week becomes pending only with its new submission"),
    guard("pb04_submission_insert", "INSERT", "portal_timesheetsubmission", f"""
        NOT (EXISTS ({pb05.pb04.MATCHING_WEEK}) OR EXISTS ({RETURNED_MATCH}))
        OR EXISTS (SELECT 1 FROM portal_legacypendingsheet WHERE timesheet_id = NEW.timesheet_id)
        OR EXISTS (SELECT 1 FROM portal_timesheetsubmission WHERE id = NEW.id)
        OR EXISTS (SELECT 1 FROM portal_timesheetsubmission e
          WHERE e.timesheet_id = NEW.timesheet_id AND NOT EXISTS (
            SELECT 1 FROM portal_timesheetreview r WHERE r.submission_id = e.id AND r.decision = 'rejected'))
    """, "Submission must begin one new pending cycle"),
    # Keep the existing snapshot guard: this trigger first advances a returned
    # parent using its just-inserted event, then captures the matching pending work.
    # A failure anywhere aborts all three changes within the INSERT statement.
    migrations.RunSQL(
        OLD_GUARDS["pb05_capture_submission"].sql.replace(
            "BEGIN INSERT INTO portal_submissionsnapshot",
            """BEGIN
              UPDATE portal_timesheet SET status = 'pending_review', updated_at = NEW.submitted_at
                WHERE id = NEW.timesheet_id AND status = 'rejected';
              INSERT INTO portal_submissionsnapshot""",
        ),
        "DROP TRIGGER pb05_capture_submission",
    ),
]


class Migration(migrations.Migration):
    dependencies = [("portal", "0017_pb05_review_cycles")]
    operations = [
        migrations.RunPython(check_pending_cycles, migrations.RunPython.noop),
        *[migrations.RunSQL(OLD_GUARDS[name].reverse_sql, OLD_GUARDS[name].sql)
          for name in ("pb04_sheet_update", "pb04_submission_insert", "pb05_capture_submission")],
        *NEW_GUARDS,
    ]
