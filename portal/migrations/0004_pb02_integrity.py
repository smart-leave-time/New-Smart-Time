"""Protect PB-02 relationships even when bulk writes skip Model.clean()."""

from django.db import migrations


# A suggestion references one of two tables by employee, external ID and day.
VALID_LINK = """
    SELECT 1 FROM portal_timesheet t
    WHERE t.id = NEW.timesheet_id
      AND NEW.activity_date BETWEEN t.week_start AND date(t.week_start, '+6 days')
      AND (
        (NEW.source_type = 'calendar' AND EXISTS (
            SELECT 1 FROM portal_calendarmeeting m
            WHERE m.employee_id = t.employee_id
              AND m.meeting_id = NEW.source_reference_id
              AND m.meeting_date = NEW.activity_date
        ))
        OR (NEW.source_type = 'jira' AND EXISTS (
            SELECT 1 FROM portal_jirataskactivity j
            WHERE j.employee_id = t.employee_id
              AND j.task_id = NEW.source_reference_id
              AND j.activity_date = NEW.activity_date
        ))
      )
"""


def check_existing_links(apps, schema_editor):
    # A sheet can have changed status since the suggestion was created.
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(f"""
            SELECT NEW.id FROM portal_timesheetsuggestion AS NEW
            WHERE NOT EXISTS ({VALID_LINK}) LIMIT 1
        """)
        invalid = cursor.fetchone()
        if invalid:
            raise RuntimeError(f"Review the source and week of suggestion {invalid[0]}.")


def guard(name, event, table, condition, message):
    return migrations.RunSQL(
        sql=f"""
            CREATE TRIGGER {name} BEFORE {event} ON {table}
            WHEN {condition}
            BEGIN
                SELECT RAISE(ABORT, '{message}');
            END;
        """,
        reverse_sql=f"DROP TRIGGER {name}",
    )


def source_guards(kind, table, reference, day):
    # Protect only the identifying fields. Titles, hours and other details can change.
    linked = f"""
        EXISTS (
            SELECT 1 FROM portal_timesheetsuggestion s
            JOIN portal_timesheet t ON t.id = s.timesheet_id
            WHERE t.employee_id = OLD.employee_id AND s.source_type = '{kind}'
              AND s.source_reference_id = OLD.{reference} AND s.activity_date = OLD.{day}
        )
    """
    changed = f"""(NEW.employee_id != OLD.employee_id
                   OR NEW.{reference} != OLD.{reference} OR NEW.{day} != OLD.{day})"""
    message = "Source is referenced by a timesheet suggestion"
    return [
        guard(f"pb02_{kind}_delete", "DELETE", table, linked, message),
        guard(f"pb02_{kind}_update", "UPDATE", table, f"{changed} AND {linked}", message),
    ]


class Migration(migrations.Migration):
    dependencies = [("portal", "0003_pb02_data")]

    operations = [
        migrations.RunPython(check_existing_links, migrations.RunPython.noop),
        *[
            guard(
                f"pb02_suggestion_{event.lower()}", event, "portal_timesheetsuggestion",
                f"NOT EXISTS ({VALID_LINK} AND t.status = 'draft')",
                "Suggestion requires a matching source and draft week",
            )
            for event in ("INSERT", "UPDATE")
        ],
        *source_guards("calendar", "portal_calendarmeeting", "meeting_id", "meeting_date"),
        *source_guards("jira", "portal_jirataskactivity", "task_id", "activity_date"),
        guard(
            "pb02_sheet_update", "UPDATE", "portal_timesheet",
            """(NEW.employee_id != OLD.employee_id OR NEW.week_start != OLD.week_start)
               AND EXISTS (SELECT 1 FROM portal_timesheetsuggestion WHERE timesheet_id = OLD.id)""",
            "Cannot change the owner or week of a sheet with suggestions",
        ),
    ]
