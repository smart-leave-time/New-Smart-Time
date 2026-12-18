# PB-11 reassessment fixes. New SQLite triggers only: no table changes and no data
# changes when applied. Reversing removes them and restores the 0006 member rule.
from importlib import import_module

from django.db import migrations

guard = import_module("portal.migrations.0004_pb02_integrity").guard
pb11 = import_module("portal.migrations.0006_pb11_projects")

READ_ONLY = "Completed projects are read-only"
TEAM_RULE = "Assign only the project manager team"
COMPLETED_OLD = "EXISTS (SELECT 1 FROM portal_project WHERE id = OLD.project_id AND status = 'completed')"

# N03: a former direct report may be marked inactive, but not kept or made active,
# and the row may not move to another employee or project.
OLD_MEMBER_UPDATE = guard(
    "pb11_member_update", "UPDATE", "portal_projectassignment", f"NOT {pb11.SAME_TEAM}", TEAM_RULE,
)
NEW_MEMBER_UPDATE = guard(
    "pb11_member_update", "UPDATE", "portal_projectassignment",
    f"NOT {pb11.SAME_TEAM} AND (NEW.is_active OR NEW.employee_id IS NOT OLD.employee_id"
    " OR NEW.project_id IS NOT OLD.project_id)",
    TEAM_RULE,
)


def delete_guards():
    # N02: a completed project and everything in it stays, also for the admin and scripts.
    operations = [guard("pb11_project_delete", "DELETE", "portal_project", "OLD.status = 'completed'", READ_ONLY)]
    for name in ("workenvironment", "projectassignment", "projecttask"):
        operations.append(guard(f"pb11_{name}_delete", "DELETE", f"portal_{name}", COMPLETED_OLD, READ_ONLY))
    return operations


class Migration(migrations.Migration):
    dependencies = [
        ("portal", "0008_protect_submissions"),
    ]

    operations = [
        *delete_guards(),
        # Single strings, like 0006, so Django normalises the SQL the same way and
        # reversing restores the original trigger text exactly.
        migrations.RunSQL(sql="DROP TRIGGER pb11_member_update", reverse_sql=OLD_MEMBER_UPDATE.sql),
        migrations.RunSQL(sql=NEW_MEMBER_UPDATE.sql, reverse_sql="DROP TRIGGER pb11_member_update"),
        # N03: an employee who moves to another manager leaves the old team's open projects.
        # The rows stay, marked inactive, so the old manager still sees who worked there.
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER pb11_member_moved AFTER UPDATE OF manager_id ON portal_employeeprofile
                WHEN OLD.manager_id IS NOT NEW.manager_id
                BEGIN
                    UPDATE portal_projectassignment SET is_active = 0
                    WHERE employee_id = NEW.id AND is_active
                      AND project_id IN (
                          SELECT id FROM portal_project
                          WHERE status != 'completed' AND manager_id IS NOT NEW.manager_id);
                END;
            """,
            reverse_sql="DROP TRIGGER pb11_member_moved",
        ),
        # N04: a task's assignee must be on the team. When an assignment is deleted, that
        # employee's tasks on the project become unassigned instead of pointing outside it.
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER pb11_member_removed AFTER DELETE ON portal_projectassignment
                BEGIN
                    UPDATE portal_projecttask SET assignee_id = NULL
                    WHERE project_id = OLD.project_id AND assignee_id = OLD.employee_id;
                END;
            """,
            reverse_sql="DROP TRIGGER pb11_member_removed",
        ),
    ]
