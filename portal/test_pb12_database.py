"""PB-12 storage: constraints, triggers, the upgrades 0010 to 0012, overlapping runs and the admin."""

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal
from io import StringIO
from threading import Barrier
from time import sleep

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, OperationalError, connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.test import TransactionTestCase
from django.urls import reverse

from .activities import collect_activities
from .models import (
    ActivityType, CalendarMeeting, CollectionRun, JiraTaskActivity, Project, ProjectActivity,
)
from .progress import progress_figures
from .test_pb12_collection import NOW, CollectionCase

LOCK_ATTEMPTS = 100
MOMENT = datetime(2026, 12, 14, 4, 30, tzinfo=UTC)
NEW_TRIGGERS = {
    "pb12_activity_insert", "pb12_activity_update", "pb12_activity_delete",
    "pb12_environment_update", "pb12_calendar_update", "pb12_jira_update",
}


def triggers():
    with connection.cursor() as cursor:
        cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
        return dict(cursor.fetchall())


class StorageCase(CollectionCase):
    def setUp(self):
        self.repository = self.portal.environments.get(environment_type="github")
        self.calendar = self.portal.environments.get(environment_type="calendar")
        self.board = self.portal.environments.get(environment_type="jira")
        self.meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        self.work = JiraTaskActivity.objects.get(task_id="JT03")

    def commit(self, **values):
        return ProjectActivity(**{
            "environment": self.repository, "employee": self.e1, "activity_type": ActivityType.COMMIT,
            "source_id": "c1", "summary": "Add page", "occurred_at": MOMENT, **values,
        })

    def refused_by_model_and_database(self, activity):
        """Django refuses it, and so does SQLite when validation is skipped."""
        with self.assertRaises(ValidationError):
            activity.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectActivity.objects.bulk_create([activity])


class ActivityRuleTests(StorageCase):
    def test_valid_activity_of_each_type(self):
        tests = self.portal.environments.create(environment_type="tests", name="CI", url="https://ci.example.com")
        for activity in (
            self.commit(), self.commit(source_id="c2", task_key="JT01"),
            ProjectActivity(environment=tests, employee=self.e1, activity_type="test_run", source_id="c1",
                            summary="Suite", occurred_at=MOMENT, tests_passed=0, tests_failed=0),
            ProjectActivity(environment=self.calendar, employee=self.e1, activity_type="meeting", meeting=self.meeting),
            ProjectActivity(environment=self.board, employee=self.e1, activity_type="jira", jira_work=self.work),
        ):
            with self.subTest(activity=str(activity)):
                activity.save()
        self.assertEqual(ProjectActivity.objects.count(), 5)

    def test_same_activity_twice_is_refused(self):
        """AC01"""
        self.commit().save()
        self.refused_by_model_and_database(self.commit(summary="Another text"))
        link = {"environment": self.calendar, "employee": self.e1, "activity_type": "meeting", "meeting": self.meeting}
        ProjectActivity(**link).save()
        self.refused_by_model_and_database(ProjectActivity(**link))

    def test_details_must_fit_the_type(self):
        for values in (
            {"source_id": ""}, {"source_id": " "}, {"summary": " "}, {"occurred_at": None},
            {"tests_passed": 1, "tests_failed": 0}, {"meeting": self.meeting}, {"jira_work": self.work},
            {"activity_type": "meeting"}, {"activity_type": "other"},
        ):
            with self.subTest(values=values):
                self.refused_by_model_and_database(self.commit(**values))
        # A link must not carry its own copy of the title or time.
        self.refused_by_model_and_database(ProjectActivity(
            environment=self.calendar, employee=self.e1, activity_type="meeting", meeting=self.meeting,
            summary="Copied title",
        ))

    def test_relationships_must_agree(self):
        """AC01: the environment, project team and source all have to fit."""
        self.refused_by_model_and_database(self.commit(environment=self.board))
        self.refused_by_model_and_database(self.commit(employee=self.e2))  # Not on the team.
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=1)
        self.refused_by_model_and_database(ProjectActivity(  # The meeting belongs to E01.
            environment=self.calendar, employee=self.e2, activity_type="meeting", meeting=self.meeting,
        ))
        self.refused_by_model_and_database(ProjectActivity(
            environment=self.board, employee=self.e2, activity_type="jira", jira_work=self.work,
        ))
        self.portal.assignments.filter(employee=self.e1).update(is_active=False)
        self.refused_by_model_and_database(self.commit())

    def test_completed_project_keeps_its_activity(self):
        self.commit().save()
        self.complete(self.portal)
        self.refused_by_model_and_database(self.commit(source_id="late"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectActivity.objects.all().delete()
        self.assertEqual(ProjectActivity.objects.count(), 1)

    def test_saved_activity_cannot_be_changed(self):
        activity = self.commit()
        activity.save()
        activity.summary = "Edited"
        with self.assertRaisesMessage(ValidationError, "Collected activity cannot be changed."):
            activity.save()
        with self.assertRaisesMessage(IntegrityError, "Collected activity cannot be changed"), transaction.atomic():
            ProjectActivity.objects.update(employee=self.e2)


class ProtectedSourceTests(StorageCase):
    def test_replace_cannot_silently_remove_activity_or_its_linked_rows(self):
        run = self.collect()
        commit = ProjectActivity.objects.filter(activity_type="commit").first()
        for row in (commit, self.meeting, self.work, self.board, run):
            table = row._meta.db_table
            with self.subTest(table=table), self.assertRaises(IntegrityError), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(f"INSERT OR REPLACE INTO {table} SELECT * FROM {table} WHERE id = %s", [row.pk])
        # SQLite also replaces rows on a unique source ID, even without the original primary key.
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("""
                INSERT OR REPLACE INTO portal_projectactivity
                    (environment_id, employee_id, activity_type, source_id, summary, task_key, occurred_at, collected_at)
                SELECT environment_id, employee_id, activity_type, source_id, 'Changed', task_key, occurred_at, collected_at
                FROM portal_projectactivity WHERE id = %s
            """, [commit.pk])
        self.assertEqual(ProjectActivity.objects.count(), 26)

    def test_environment_with_activity_keeps_its_identity(self):
        self.commit().save()
        for field, value in (("name", "new name"), ("environment_type", "other"), ("project", self.mobile)):
            with self.subTest(field=field):
                self.repository.refresh_from_db()
                setattr(self.repository, field, value)
                with self.assertRaisesMessage(ValidationError, "keeps its project, type and name"):
                    self.repository.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    type(self.repository).objects.filter(pk=self.repository.pk).update(**{field: value})
        self.repository.refresh_from_db()
        self.repository.url = "https://github.example.com/moved"  # The link itself can be corrected.
        self.repository.save()
        # PB-11 behaviour is unchanged for an environment without activity.
        self.board.name = "Renamed board"
        self.board.save()

    def test_linked_pb02_record_keeps_its_employee_id_and_date(self):
        self.collect()
        for model, reference, day in (
            (CalendarMeeting, "meeting_id", "meeting_date"), (JiraTaskActivity, "task_id", "activity_date"),
        ):
            linked = model.objects.exclude(project_activity=None).first()
            for change in ({reference: "X"}, {day: date(2026, 12, 1)}, {"employee": self.e3}):
                with self.subTest(model=model.__name__, change=change):
                    with self.assertRaisesMessage(IntegrityError, "linked to collected project activity"), \
                            transaction.atomic():
                        model.objects.filter(pk=linked.pk).update(**change)
            with self.assertRaises(ProtectedError):
                linked.delete()
        # Details can still be corrected in PB-02, and unlinked records are not affected.
        JiraTaskActivity.objects.filter(task_id="JT03").update(logged_hours=Decimal("2.50"))
        CalendarMeeting.objects.filter(meeting_id="MT05").update(meeting_date=date(2026, 12, 11))

    def test_project_or_environment_with_activity_cannot_be_deleted(self):
        self.commit().save()
        for target in (self.repository, self.portal):
            with self.subTest(target=str(target)), self.assertRaises(ProtectedError):
                target.delete()
        self.mobile.delete()  # Without activity, deletion works as before PB-12.
        self.assertFalse(Project.objects.filter(project_id="PR002").exists())


class RunRuleTests(StorageCase):
    def test_run_rules(self):
        valid = {"started_at": MOMENT, "finished_at": MOMENT, "trigger": "command", "outcome": "success",
                 "read_count": 2, "new_count": 1, "skipped_count": 1}
        CollectionRun(**valid).save()
        for change in (
            {"read_count": 3}, {"finished_at": datetime(2026, 12, 1, tzinfo=UTC)},
            {"outcome": "failed", "message": "Broken"},                      # A failed run saved nothing.
            {"outcome": "failed", "read_count": 0, "new_count": 0, "skipped_count": 0},  # No reason.
            {"trigger": "manager"}, {"trigger": "manager", "started_by": self.m1.user},
            {"trigger": "scheduled", "started_by": self.m1.user}, {"trigger": "other"}, {"outcome": "other"},
        ):
            with self.subTest(change=change):
                run = CollectionRun(**{**valid, **change})
                with self.assertRaises(ValidationError):
                    run.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    CollectionRun.objects.bulk_create([run])


class AdminTests(StorageCase):
    def test_staff_can_only_view_activity_and_runs(self):
        self.collect()
        self.client.force_login(get_user_model().objects.create_superuser("pb12-admin"))
        before = [list(model.objects.order_by("pk").values()) for model in (ProjectActivity, CollectionRun)]
        for model in (ProjectActivity, CollectionRun):
            name, row = model._meta.model_name, model.objects.first()
            with self.subTest(model=name):
                self.assertEqual(self.client.get(reverse(f"admin:portal_{name}_changelist")).status_code, 200)
                change = reverse(f"admin:portal_{name}_change", args=[row.pk])
                self.assertNotContains(self.client.get(change), 'name="_save"')
                self.assertEqual(self.client.post(change, {}).status_code, 403)
                self.assertEqual(self.client.get(reverse(f"admin:portal_{name}_add")).status_code, 403)
                self.assertEqual(
                    self.client.post(reverse(f"admin:portal_{name}_delete", args=[row.pk]), {"post": "yes"}).status_code,
                    403,
                )
        after = [list(model.objects.order_by("pk").values()) for model in (ProjectActivity, CollectionRun)]
        self.assertEqual(after, before)

    def test_admin_shows_why_an_environment_cannot_be_renamed(self):
        self.commit().save()
        self.client.force_login(get_user_model().objects.create_superuser("pb12-admin"))
        page = self.client.post(reverse("admin:portal_workenvironment_change", args=[self.repository.pk]), {
            "project": self.portal.pk, "environment_type": "github", "name": "new name",
            "url": self.repository.url,
        })
        self.assertContains(page, "keeps its project, type and name")


class UpgradeTests(TransactionTestCase):
    def test_upgrade_keeps_every_record_and_trigger(self):
        """Stage 06: 0010 to 0011 and back, with existing PB-01 to PB-11 records."""
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        self.addCleanup(self.restore)
        MigrationExecutor(connection).migrate([("portal", "0010_pb11_project_details")])
        tables = [table for table in connection.introspection.table_names() if table.startswith("portal_")]

        def contents():
            with connection.cursor() as cursor:
                return {table: cursor.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall() for table in tables}

        old_rows, old_triggers = contents(), triggers()
        self.assertTrue(old_rows["portal_timesheet"] and old_rows["portal_projectassignment"])
        self.assertEqual(len(old_triggers), 46)
        MigrationExecutor(connection).migrate([("portal", "0011_pb12_activity")])
        self.assertEqual(contents(), old_rows)
        new_triggers = triggers()
        self.assertEqual(new_triggers.keys() - old_triggers.keys(), NEW_TRIGGERS)
        self.assertTrue(old_triggers.items() <= new_triggers.items())
        self.restore()
        # The PB-02 rows are older than 0012, so their project is unknown and nothing is guessed.
        self.assertEqual(collect_activities(now=NOW).new_count, 10)
        out = StringIO()
        call_command("load_pb02_data", stdout=out)
        self.assertIn("Added the missing project ID to 23 sample records.", out.getvalue())
        self.assertEqual(collect_activities(now=NOW).new_count, 16)

    def test_upgrade_0012_only_adds_columns_and_one_trigger(self):
        """The corrections after the review: 0011 to 0012 and back, with collected activity."""
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        collect_activities(now=NOW)
        self.addCleanup(self.restore)
        MigrationExecutor(connection).migrate([("portal", "0011_pb12_activity")])
        old_triggers = triggers()
        self.assertEqual(len(old_triggers), 52)
        added = {"project_code", "source_project_name"}
        tables = [table for table in connection.introspection.table_names() if table.startswith("portal_")]

        def contents():
            rows = {}
            with connection.cursor() as cursor:
                for table in tables:
                    names = [column.name for column in connection.introspection.get_table_description(cursor, table)]
                    names = ", ".join(f'"{name}"' for name in names if name not in added)
                    rows[table] = cursor.execute(f"SELECT {names} FROM {table} ORDER BY rowid").fetchall()
            return rows

        old_rows = contents()
        self.assertEqual(len(old_rows["portal_projectactivity"]), 26)
        MigrationExecutor(connection).migrate([("portal", "0012_pb12_project_origin")])
        self.assertEqual(contents(), old_rows)
        self.assertEqual(triggers().keys() - old_triggers.keys(), {"pb12_activity_source"})
        self.assertTrue(old_triggers.items() <= triggers().items())
        self.restore()  # The current models need the tables of the latest migration.
        # Older links have no known origin. Their records are hidden until the project ID is known again.
        portal = Project.objects.get(project_id="PR001")
        self.assertEqual(progress_figures(portal)["activity"]["worklogs"], 0)
        call_command("load_pb02_data", stdout=StringIO())
        self.assertEqual(progress_figures(portal)["activity"]["worklogs"], 5)
        self.assertEqual(collect_activities(now=NOW).new_count, 0)
        MigrationExecutor(connection).migrate([("portal", "0011_pb12_activity")])
        self.assertEqual((contents()["portal_projectactivity"], triggers()),
                         (old_rows["portal_projectactivity"], old_triggers))

    def test_upgrade_0013_only_adds_three_triggers(self):
        """The value checks: 0012 to 0013 and back. No table is rebuilt."""
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        collect_activities(now=NOW)
        self.addCleanup(self.restore)
        MigrationExecutor(connection).migrate([("portal", "0012_pb12_project_origin")])

        def contents():
            with connection.cursor() as cursor:
                cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table' AND name LIKE 'portal_%'")
                tables = dict(cursor.fetchall())
                return {
                    name: (sql, cursor.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall())
                    for name, sql in tables.items()
                }

        old, old_triggers = contents(), triggers()
        self.assertEqual((len(old["portal_projectactivity"][1]), len(old_triggers)), (26, 53))
        MigrationExecutor(connection).migrate([("portal", "0013_pb12_value_checks")])
        self.assertEqual(contents(), old)
        self.assertEqual(triggers().keys() - old_triggers.keys(),
                         {"pb12_activity_values", "pb12_run_insert", "pb12_run_update"})
        self.assertTrue(old_triggers.items() <= triggers().items())
        MigrationExecutor(connection).migrate([("portal", "0012_pb12_project_origin")])
        self.assertEqual((contents(), triggers()), (old, old_triggers))

    def restore(self):
        # Later migrations must be in place for the tests that follow.
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


class OverlappingRunTests(TransactionTestCase):
    """Two collections at the same moment, on two database connections."""

    def test_two_runs_at_once_save_each_activity_once(self):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        start = Barrier(2, timeout=10)

        def run(_):
            try:
                start.wait()
                for _ in range(LOCK_ATTEMPTS):
                    try:
                        return collect_activities(now=NOW).new_count
                    except OperationalError as error:
                        # The shared in-memory test database refuses at once instead of waiting.
                        if "locked" not in str(error):
                            raise
                        sleep(0.05)
                raise AssertionError("The database stayed locked.")
            finally:
                connections.close_all()

        logging.disable(logging.WARNING)  # Retries are expected here.
        self.addCleanup(logging.disable, logging.NOTSET)
        with ThreadPoolExecutor(2) as pool:
            new = list(pool.map(run, range(2)))
        self.assertEqual(sorted(new), [0, 26])
        self.assertEqual(ProjectActivity.objects.count(), 26)
        self.assertEqual(CollectionRun.objects.filter(outcome="success").count(), 2)
