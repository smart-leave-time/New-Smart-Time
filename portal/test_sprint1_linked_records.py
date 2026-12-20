"""Sprint 1 review (PB-12): REPLACE cannot skip the delete triggers, and linked record IDs never change.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from datetime import date
from decimal import Decimal
from io import StringIO
from threading import Thread
from uuid import uuid4

from django.core.management import call_command
from django.db import IntegrityError, connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from .activities import collect_activities
from .models import (
    CalendarMeeting, CollectionRun, JiraTaskActivity, ManualTimesheetEntry, Project,
    ProjectActivity, ProjectAssignment, ProjectTask, Timesheet, TimesheetStatus, WorkEnvironment,
)
from .suggestions import refresh_suggestions
from .test_pb04_submission import SendCase
from .test_pb12_collection import NOW
from .test_pb12_database import StorageCase, triggers


class ReplaceTests(StorageCase):
    """PB-12 findings R04 and R05, and the same gap in PB-03, PB-04 and PB-11.

    SQLite's REPLACE deletes the old row first. Without the switch in settings.py it skips the
    delete rules, so it could remove a row that a normal DELETE or UPDATE may not touch.
    """

    def refuse(self, sql, protected):
        before = type(protected).objects.filter(pk=protected.pk).values().get()
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(sql)
        self.assertEqual(type(protected).objects.filter(pk=protected.pk).values().get(), before)

    def take_the_id(self, protected, free):
        """Another row of the same table claims the ID of the protected row."""
        table = protected._meta.db_table
        self.refuse(f"UPDATE OR REPLACE {table} SET id = {protected.pk} WHERE id = {free.pk}", protected)

    def test_linked_meeting_jira_record_and_environment_keep_their_id(self):
        """R04"""
        self.collect()
        self.assertTrue(ProjectActivity.objects.filter(meeting=self.meeting).exists())
        meeting = CalendarMeeting.objects.create(
            meeting_id="FREE", employee=self.e1, meeting_date=date(2026, 12, 2), start_time="09:00",
            end_time="10:00", activity_name="Free", project_name="Portal", response_status="pending",
        )
        work = JiraTaskActivity.objects.create(
            task_id="FREE", employee=self.e1, activity_date=date(2026, 12, 2), task_title="Free",
            project_name="Portal", has_activity=False,
        )
        wiki = self.internal.environments.create(
            environment_type="other", name="Wiki", url="https://wiki.example.com",
        )
        for protected, free in ((self.meeting, meeting), (self.work, work), (self.board, wiki)):
            with self.subTest(table=protected._meta.db_table):
                self.take_the_id(protected, free)

    def test_completed_project_cannot_be_reopened_or_replaced(self):
        """R05, also for a completed project that has no team, task or environment."""
        self.collect()
        empty = Project.objects.create(
            project_id="DONE", name="Empty", manager=self.m1, start_date=date(2026, 12, 1), status="completed",
        )
        self.complete(self.portal)
        columns = [field.column for field in Project._meta.fields if field.column != "id"]
        active = ", ".join("'active'" if name == "status" else name for name in columns)
        for project in (self.portal, empty):
            with self.subTest(project=project.project_id):
                self.refuse(f"INSERT OR REPLACE INTO portal_project (id, {', '.join(columns)}) "
                            f"SELECT id, {active} FROM portal_project WHERE id = {project.pk}", project)
        self.refuse(f"UPDATE OR REPLACE portal_project SET project_id = 'DONE' WHERE id = {self.mobile.pk}", empty)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectActivity.objects.filter(environment__project=self.portal).delete()

    def test_items_of_a_completed_project_keep_their_id(self):
        task = ProjectTask.objects.create(project=self.portal, task_key="P-1", title="Protected", assignee=self.e1)
        free_task = ProjectTask.objects.create(project=self.mobile, task_key="F-1", title="Free")
        self.complete(self.portal)
        for protected, free in (
            (task, free_task),
            (self.portal.assignments.get(), self.mobile.assignments.get()),
            (self.repository, self.mobile.environments.first()),
        ):
            with self.subTest(table=protected._meta.db_table):
                self.take_the_id(protected, free)
        self.assertEqual((ProjectAssignment.objects.count(), WorkEnvironment.objects.count()), (4, 8))


class ReplaceSentWeekTests(SendCase):
    def test_entries_of_a_sent_week_keep_their_id(self):
        """PB-04: hours that were sent must stay as they were sent."""
        self.e01_week()
        self.send()
        draft = Timesheet.objects.create(
            timesheet_id="FREE", employee=self.employee, week_start=date(2026, 11, 16), total_hours=0,
        )
        refresh_suggestions(draft)
        free_entry = ManualTimesheetEntry.objects.create(
            timesheet=draft, activity_date=date(2026, 11, 16), project_name="Portal", hours=1, save_id=uuid4(),
        )
        confirmed = self.sheet.suggestions.filter(confirmation_status="confirmed").first()
        for protected, free in (
            (confirmed, draft.suggestions.first()), (self.sheet.manual_entries.get(), free_entry),
        ):
            table = protected._meta.db_table
            with self.subTest(table=table), self.assertRaises(IntegrityError), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(f"UPDATE OR REPLACE {table} SET id = %s WHERE id = %s", [protected.pk, free.pk])
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (TimesheetStatus.PENDING, Decimal("4.25")))
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))


class MissingCoverageTests(StorageCase):
    """PB-12 finding R10: these rules worked, but no test failed when one of them was removed."""

    def test_collect_on_another_managers_completed_project_is_denied(self):
        """Without the ownership check the answer would be the read-only message, not "Access denied."."""
        self.complete(self.analytics)
        self.client.force_login(self.m1.user)
        page = self.client.post(reverse("portal:project_collect", args=["PR003"]))
        self.assertContains(page, "Access denied.", status_code=403)

    def test_activity_cannot_be_replaced_through_its_meeting_or_jira_link(self):
        self.collect()
        for link, record in (("meeting_id", self.meeting), ("jira_work_id", self.work)):
            activity = ProjectActivity.objects.get(**{link: record.pk})
            with self.subTest(link=link):
                with self.assertRaisesMessage(IntegrityError, "replacement of collected activity"), transaction.atomic():
                    with connection.cursor() as cursor:  # A new ID, but the same linked record.
                        cursor.execute(f"""
                            INSERT OR REPLACE INTO portal_projectactivity
                                (environment_id, employee_id, activity_type, {link}, source_project_name,
                                 source_id, summary, task_key, collected_at)
                            SELECT environment_id, employee_id, activity_type, {link}, source_project_name,
                                   '', '', '', collected_at
                            FROM portal_projectactivity WHERE id = %s
                        """, [activity.pk])
                self.assertTrue(ProjectActivity.objects.filter(pk=activity.pk).exists())

    def test_a_collection_run_keeps_its_id(self):
        first, second = self.collect(), self.collect()
        with self.assertRaisesMessage(IntegrityError, "changed run ID"), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("UPDATE OR REPLACE portal_collectionrun SET id = %s WHERE id = %s",
                               [first.pk, second.pk])
        self.assertEqual(CollectionRun.objects.get(pk=first.pk).new_count, 26)


class UpgradeTests(TransactionTestCase):
    """Migrations 0015 and 0016 on a database that already holds PB-01 to PB-12 records."""

    def rows(self):
        found = {}
        with connection.cursor() as cursor:
            for table in self.tables:
                names = [column.name for column in connection.introspection.get_table_description(cursor, table)]
                names = ", ".join(names)
                found[table] = cursor.execute(f"SELECT {names} FROM {table} ORDER BY rowid").fetchall()
        return found

    def migrate(self, name=None):
        executor = MigrationExecutor(connection)
        executor.migrate([("portal", name)] if name else executor.loader.graph.leaf_nodes())

    def test_upgrade_keeps_every_row_and_trigger_and_can_be_reversed(self):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        collect_activities(now=NOW)
        portal = Project.objects.get(project_id="PR001")
        member = portal.assignments.get()
        ProjectTask.objects.create(project=portal, task_key="OLD-1", title="Earlier work", assignee=member.employee)
        ProjectAssignment.objects.filter(pk=member.pk).update(is_active=False)
        self.addCleanup(self.migrate)
        self.migrate("0014_pb12_protect_history")
        with connection.cursor() as cursor:
            self.tables = [name for name in connection.introspection.table_names(cursor) if name.startswith("portal_")]
        old_rows, old_triggers = self.rows(), triggers()
        self.assertEqual((len(old_triggers), len(old_rows["portal_projectactivity"])), (59, 26))

        # This assertion belongs to 0015/0016. Future PB05 guards have their own
        # migration tests; the cleanup above still restores the latest schema.
        self.migrate("0016_pb12_linked_ids")
        new_triggers = triggers()
        self.assertEqual(self.rows(), old_rows)  # Also the task of the inactive member.
        self.assertEqual(new_triggers.keys() - old_triggers.keys(), {
            "pb12_calendarmeeting_id",
            "pb12_jirataskactivity_id", "pb12_workenvironment_id",
        })
        self.assertEqual({name for name, sql in old_triggers.items() if new_triggers.get(name) != sql},
                         {"pb11_assignee_insert", "pb11_assignee_update"})

        self.migrate("0014_pb12_protect_history")
        self.assertEqual((self.rows(), triggers()), (old_rows, old_triggers))


class ConnectionSettingTests(TestCase):
    """PB-12: every database connection the application opens has recursive triggers on.

    Without it SQLite's REPLACE removes a row without running the delete rules. The setting is made by
    `init_command` in config/settings.py for each new connection. Tools outside Django do not use it.
    """

    @staticmethod
    def recursive_triggers(wrapper):
        with wrapper.cursor() as cursor:
            cursor.execute("PRAGMA recursive_triggers")
            return cursor.fetchone()[0]

    def test_the_connection_of_the_application_has_it_on(self):
        self.assertEqual(self.recursive_triggers(connection), 1)

    def test_a_new_connection_of_the_application_has_it_on(self):
        wrapper = connections.create_connection("default")
        try:
            self.assertEqual(self.recursive_triggers(wrapper), 1)
        finally:
            wrapper.close()

    def test_the_connection_of_another_thread_has_it_on(self):
        found = []

        def read():
            try:
                found.append(self.recursive_triggers(connections["default"]))
            finally:
                connections.close_all()

        thread = Thread(target=read)
        thread.start()
        thread.join()
        self.assertEqual(found, [1])
