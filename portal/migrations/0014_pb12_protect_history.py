"""Keep the 0013 checks and close the SQLite replacement and value gaps."""

from importlib import import_module

from django.db import migrations

previous = import_module("portal.migrations.0013_pb12_value_checks")
guard = previous.guard


def valid_time(column):
    # 0013 checks the calendar date. SQLite also accepts year zero, 24:00
    # and a bare decimal point, none of which Django writes.
    return f"""(instr(NEW.{column}, char(0)) = 0
        AND substr(NEW.{column}, 1, 4) != '0000'
        AND substr(NEW.{column}, 12, 2) < '24'
        AND (length(NEW.{column}) = 19 OR length(NEW.{column}) BETWEEN 21 AND 26))"""


ACTIVITY_VALUES = f"""
    ({previous.ACTIVITY_VALUES})
    AND instr(NEW.source_id || NEW.summary || NEW.task_key || coalesce(NEW.source_project_name, ''), char(0)) = 0
    AND (NEW.activity_type IN ('meeting', 'jira') OR NEW.source_project_name IS NULL)
    AND (NEW.occurred_at IS NULL OR {valid_time('occurred_at')})
    AND {valid_time('collected_at')}
"""
RUN_VALUES = f"""
    ({previous.RUN_VALUES}) AND instr(NEW.message, char(0)) = 0
    AND {valid_time('started_at')} AND {valid_time('finished_at')}
"""

# REPLACE can silently delete a row on *any* unique key before inserting.
# Check for conflicts before SQLite can remove the existing activity.
REPLACES_ACTIVITY = """
    EXISTS (SELECT 1 FROM portal_projectactivity
            WHERE id = NEW.id OR meeting_id = NEW.meeting_id OR jira_work_id = NEW.jira_work_id
               OR (NEW.source_id != '' AND environment_id = NEW.environment_id AND source_id = NEW.source_id))
"""


def linked_record(table, link):
    # Foreign keys alone allow replacing a parent with another row of the same ID.
    return guard(
        f"pb12_{table}_replace", "INSERT", f"portal_{table}",
        f"EXISTS (SELECT 1 FROM portal_projectactivity WHERE {link} = NEW.id)",
        "Cannot replace a record linked to collected activity",
    )


class Migration(migrations.Migration):
    dependencies = [("portal", "0013_pb12_value_checks")]

    operations = [
        # Reuse the three value triggers. Reverse restores their exact 0013 definitions.
        *[migrations.RunSQL(op.reverse_sql, reverse_sql=op.sql)
          for op in previous.Migration.operations if isinstance(op, migrations.RunSQL)],
        guard("pb12_activity_values", "INSERT", "portal_projectactivity",
              f"NOT ({ACTIVITY_VALUES}) OR {REPLACES_ACTIVITY}",
              "Invalid activity value or replacement of collected activity"),
        guard("pb12_run_insert", "INSERT", "portal_collectionrun",
              f"NOT ({RUN_VALUES}) OR EXISTS (SELECT 1 FROM portal_collectionrun WHERE id = NEW.id)",
              "Invalid collection value or replacement of a saved run"),
        guard("pb12_run_update", "UPDATE", "portal_collectionrun",
              f"NOT ({RUN_VALUES}) OR NEW.id != OLD.id", "Invalid collection value or changed run ID"),
        linked_record("calendarmeeting", "meeting_id"),
        linked_record("jirataskactivity", "jira_work_id"),
        linked_record("workenvironment", "environment_id"),
    ]
