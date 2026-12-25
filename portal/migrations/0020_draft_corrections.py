"""Let an employee reopen a decision in their own draft, and limit one day to 24 hours.

No table is rebuilt and no row is changed. One guard is replaced: 0017 allowed reopening only
on a returned week. Reopening must still keep every source value.
"""

from importlib import import_module

from django.db import migrations

pb03 = import_module("portal.migrations.0005_pb03_storage")
pb05 = import_module("portal.migrations.0017_pb05_review_cycles")
guard = pb05.guard

old_guard = next(op for op in pb05.NEW_GUARDS if op.reverse_sql == "DROP TRIGGER pb03_suggestion_update")
new_guard = guard("pb03_suggestion_update", "UPDATE", "portal_timesheetsuggestion", f"""
    NEW.id != OLD.id OR OLD.timesheet_id != NEW.timesheet_id
    OR OLD.activity_date != NEW.activity_date OR OLD.source_type != NEW.source_type
    OR OLD.source_reference_id != NEW.source_reference_id
    OR (OLD.confirmation_status != 'unconfirmed' AND NEW.confirmation_status = 'unconfirmed'
      AND NOT EXISTS (SELECT 1 FROM portal_timesheet t WHERE t.id = OLD.timesheet_id AND {pb05.EDITABLE}))
    OR ((OLD.confirmation_status != 'unconfirmed' OR NEW.confirmation_status != 'unconfirmed' OR EXISTS (
        SELECT 1 FROM portal_timesheet WHERE id = OLD.timesheet_id AND status = 'rejected'))
      AND ({pb03.SOURCE_CHANGED}))
""", "Keep the original suggestion and edit the final values")


def above_day_limit(suggestions, manual, hours):
    """Compare whole hundredths, like the other guards, so floating point sums cannot differ."""
    return f"""round({hours} * 100)
        + (SELECT coalesce(sum(round(final_hours * 100)), 0) FROM portal_timesheetsuggestion
           WHERE timesheet_id = NEW.timesheet_id AND activity_date = NEW.activity_date
             AND confirmation_status = 'confirmed' {suggestions})
        + (SELECT coalesce(sum(round(hours * 100)), 0) FROM portal_manualtimesheetentry
           WHERE timesheet_id = NEW.timesheet_id AND activity_date = NEW.activity_date {manual})
        > 2400"""


MESSAGE = "One day cannot have more than 24 recorded hours"


class Migration(migrations.Migration):

    dependencies = [("portal", "0019_sign_in_attempts")]

    operations = [
        migrations.RunSQL(old_guard.reverse_sql, old_guard.sql),
        new_guard,
        guard("day_limit_suggestion", "UPDATE", "portal_timesheetsuggestion",
              "NEW.confirmation_status = 'confirmed' AND "
              + above_day_limit("AND id != OLD.id", "", "NEW.final_hours"), MESSAGE),
        guard("day_limit_manual_insert", "INSERT", "portal_manualtimesheetentry",
              above_day_limit("", "", "NEW.hours"), MESSAGE),
        guard("day_limit_manual_update", "UPDATE", "portal_manualtimesheetentry",
              above_day_limit("", "AND id != OLD.id", "NEW.hours"), MESSAGE),
    ]
