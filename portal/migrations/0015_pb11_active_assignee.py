# PB-11: an inactive member receives no new tasks. Only two triggers are replaced. No table and no
# row is changed, so older tasks keep their assignee. Reversing restores the two 0006 triggers.
from importlib import import_module

from django.db import migrations

guard = import_module("portal.migrations.0004_pb02_integrity").guard
pb11 = import_module("portal.migrations.0006_pb11_projects")

# A task that keeps its project and assignee can still be edited after the member became inactive.
MAY_HAVE_TASK = {
    "INSERT": "is_active",
    "UPDATE": "(is_active OR (NEW.assignee_id = OLD.assignee_id AND NEW.project_id = OLD.project_id))",
}


def replace_assignee_guards():
    operations = []
    for event, may_have_task in MAY_HAVE_TASK.items():
        name = f"pb11_assignee_{event.lower()}"
        old = guard(name, event, "portal_projecttask", f"NOT ({pb11.ON_TEAM})",
                    "The assignee must be on the project team")
        new = guard(name, event, "portal_projecttask", f"""
            NEW.assignee_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM portal_projectassignment
                WHERE project_id = NEW.project_id AND employee_id = NEW.assignee_id AND {may_have_task})
        """, "The assignee must be active on the project team")
        operations += [migrations.RunSQL(old.reverse_sql, reverse_sql=old.sql), new]
    return operations


class Migration(migrations.Migration):
    dependencies = [("portal", "0014_pb12_protect_history")]

    operations = replace_assignee_guards()
