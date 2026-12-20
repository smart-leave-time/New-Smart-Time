# PB-12 finding R04: UPDATE OR REPLACE could give another record the ID of a meeting, Jira record or
# environment that collected activity points to. SQLite then removed the linked record without a
# message. The ID of a saved record never changes in the portal, so the database now refuses it.
# settings.py closes the same gap for every table that already has a delete rule (R05).
from importlib import import_module

from django.db import migrations

guard = import_module("portal.migrations.0004_pb02_integrity").guard


class Migration(migrations.Migration):
    dependencies = [("portal", "0015_pb11_active_assignee")]

    operations = [
        guard(f"pb12_{table}_id", "UPDATE", f"portal_{table}", "NEW.id != OLD.id",
              "The ID of a saved record cannot change")
        for table in ("calendarmeeting", "jirataskactivity", "workenvironment")
    ]
