"""Guard writes that skip model validation, including bulk imports."""

from django.db import migrations


def check_existing_rows(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("""
            SELECT 1 FROM portal_employeeprofile e
            JOIN portal_managerprofile m ON e.user_id = m.user_id LIMIT 1
        """)
        if cursor.fetchone():
            raise RuntimeError("Resolve accounts with both portal roles before migrating.")
        cursor.execute("""
            SELECT 1 FROM portal_timesheet
            WHERE total_hours <> ROUND(total_hours, 2) LIMIT 1
        """)
        if cursor.fetchone():
            raise RuntimeError("Review hours with more than two decimals before migrating.")


def guards(table, column, condition, message):
    operations = []
    for action in ("INSERT", f"UPDATE OF {column}"):
        name = f"{table}_{column}_{action.split()[0].lower()}"
        operations.append(migrations.RunSQL(
            sql=f"""
                CREATE TRIGGER {name} BEFORE {action} ON {table}
                WHEN {condition}
                BEGIN
                    SELECT RAISE(ABORT, '{message}');
                END;
            """,
            reverse_sql=f"DROP TRIGGER {name}",
        ))
    return operations


class Migration(migrations.Migration):
    dependencies = [("portal", "0001_initial")]

    operations = [
        migrations.RunPython(check_existing_rows, migrations.RunPython.noop),
        *guards(
            "portal_employeeprofile", "user_id",
            "EXISTS (SELECT 1 FROM portal_managerprofile WHERE user_id = NEW.user_id)",
            "Manager account cannot be an employee",
        ),
        *guards(
            "portal_managerprofile", "user_id",
            "EXISTS (SELECT 1 FROM portal_employeeprofile WHERE user_id = NEW.user_id)",
            "Employee account cannot be a manager",
        ),
        *guards(
            "portal_timesheet", "total_hours",
            "NEW.total_hours <> ROUND(NEW.total_hours, 2)",
            "Hours must have at most two decimal places",
        ),
    ]
