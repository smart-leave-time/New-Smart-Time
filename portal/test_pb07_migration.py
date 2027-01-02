"""PB-07 · Migration 0021 goes forwards and backwards and leaves the PB-06 records alone."""

from datetime import date

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

BEFORE = [("portal", "0020_pb06_leave_request")]
AFTER = [("portal", "0021_pb07_leave_check")]
NEW_TABLES = {
    "portal_employeeleavedetail", "portal_jobtypeleaverule", "portal_publicholiday",
    "portal_leavecheck",
}


def migrate(target):
    MigrationExecutor(connection).migrate(target)


def apps_at(target):
    return MigrationExecutor(connection).loader.project_state(target).apps


def tables():
    return set(connection.introspection.table_names())


def triggers():
    with connection.cursor() as cursor:
        cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
        return dict(cursor.fetchall())


class LeaveCheckMigrationTests(TransactionTestCase):
    def restore(self):
        migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_backwards_and_forwards(self):
        self.addCleanup(self.restore)

        migrate(BEFORE)
        self.assertFalse(NEW_TABLES & tables())
        old_triggers = triggers()
        self.assertFalse([name for name in old_triggers if name.startswith("pb07_")])

        old = apps_at(BEFORE)
        user = old.get_model("auth", "User").objects.create
        manager = old.get_model("portal", "ManagerProfile").objects.create(
            user=user(username="manager"), manager_id="M",
        )
        employee = old.get_model("portal", "EmployeeProfile").objects.create(
            user=user(username="employee"), employee_id="E", manager=manager,
        )
        old.get_model("portal", "LeaveRequest").objects.create(
            reference="LR04", employee=employee, duration="full",
            submission_id="00000000-0000-0000-0000-000000000001",
            start_date=date(2027, 1, 8), end_date=date(2027, 1, 8),
        )
        request = old.get_model("portal", "LeaveRequest").objects.values().get()

        migrate(AFTER)
        self.assertTrue(NEW_TABLES <= tables())
        new_triggers = triggers()
        self.assertTrue(old_triggers.items() <= new_triggers.items())
        self.assertEqual(
            sorted(set(new_triggers) - set(old_triggers)),
            ["pb07_leave_check_no_delete", "pb07_leave_check_no_update"],
        )
        self.assertEqual(apps_at(AFTER).get_model("portal", "LeaveRequest").objects.values().get(), request)

        migrate(BEFORE)
        self.assertFalse(NEW_TABLES & tables())
        self.assertEqual(triggers(), old_triggers)
        self.assertEqual(old.get_model("portal", "LeaveRequest").objects.values().get(), request)
