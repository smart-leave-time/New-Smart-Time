"""PB-12: one regression test class for each finding of the independent review.

Each finding has at least one test that repeats the reviewer's steps and failed before the
correction. The others check that the correction does not go too far.
"""

import json
from datetime import date, datetime, time
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, connection, transaction

from .activities import SRI_LANKA, SampleFileError
from .models import (
    CalendarMeeting, CollectionRun, EmployeeProfile, JiraTaskActivity, ProjectActivity, RunTrigger, Timesheet,
)
from .progress import progress_figures
from .suggestions import source_rows
from .test_pb12_collection import NOW, CollectionCase, commit, group, suite_run
from .test_pb12_progress import url


class ReviewCase(CollectionCase):
    def linked_to(self, project):
        """The IDs of the meetings and Jira work that were collected for a project."""
        rows = ProjectActivity.objects.filter(environment__project=project)
        return (set(rows.exclude(meeting=None).values_list("meeting__meeting_id", flat=True))
                | set(rows.exclude(jira_work=None).values_list("jira_work__task_id", flat=True)))

    def move_e01_to_analytics(self):
        self.e1.manager = self.m2
        self.e1.save()
        self.analytics.assignments.create(employee=self.e1, role="Developer", planned_hours=1)

    def rename(self, project, name):
        project.name = name
        project.save()


class F01OriginTests(ReviewCase):
    """Work goes to a project by its ID, never because a project now has the same name."""

    def test_reused_name_does_not_move_old_work_to_another_manager(self):
        self.rename(self.portal, "Portal V2")
        self.move_e01_to_analytics()
        self.rename(self.analytics, "Portal")
        self.collect(self.analytics)
        self.assertEqual(self.linked_to(self.analytics), {"JT07"})
        self.collect()
        self.assertEqual(self.linked_to(self.analytics), {"JT07"})
        self.client.force_login(self.m2.user)
        self.assertNotContains(self.client.get(url(code="PR003")), "Build sign-in form")

    def test_renamed_project_still_receives_its_own_work(self):
        self.rename(self.portal, "Portal V2")
        self.collect(self.portal)
        self.assertEqual(len(self.linked_to(self.portal)), 5 + 6)  # JT01 was worked on twice.

    def test_record_without_a_known_origin_is_unmatched(self):
        JiraTaskActivity.objects.create(
            task_id="X1", employee=self.e1, activity_date=date(2026, 12, 14), task_title="Origin unknown",
            project_name="Portal", has_activity=True,
        )
        run = self.collect()
        self.assertNotIn("X1", self.linked_to(self.portal))
        self.assertEqual((run.new_count, run.unmatched_count), (26, 10))

    def test_name_of_another_project_makes_the_origin_unclear(self):
        JiraTaskActivity.objects.filter(task_id="JT03").update(project_name="Analytics")
        run = self.collect()  # E01 is active on PR001, so only the unclear origin can stop JT03.
        self.assertNotIn("JT03", self.linked_to(self.portal))
        self.assertEqual((run.new_count, run.unmatched_count), (25, 10))
        self.move_e01_to_analytics()
        self.collect()
        self.assertNotIn("JT03", self.linked_to(self.analytics))

    def test_loading_the_sample_again_completes_only_unedited_records(self):
        """Records from before migration 0012 have no project ID."""
        JiraTaskActivity.objects.update(project_code=None)
        JiraTaskActivity.objects.filter(task_id="JT03").update(project_name="Edited by hand")
        JiraTaskActivity.objects.filter(task_id="JT04").update(project_code="PR002")
        call_command("load_pb02_data", stdout=StringIO())
        codes = dict(JiraTaskActivity.objects.values_list("task_id", "project_code"))
        self.assertEqual((codes["JT01"], codes["JT03"], codes["JT04"], codes["JT07"]),
                         ("PR001", None, "PR002", "PR003"))

    def load_again(self):
        """The sample loader on records from before migration 0012. Returns IDs by project name."""
        for model in (CalendarMeeting, JiraTaskActivity):
            model.objects.update(project_code=None)
        out = StringIO()
        call_command("load_pb02_data", stdout=out)
        codes = {}
        for model in (CalendarMeeting, JiraTaskActivity):
            for name, code in model.objects.values_list("project_name", "project_code"):
                codes.setdefault(name, set()).add(code)
        return codes, out.getvalue()

    def test_loader_gives_no_id_when_the_project_has_another_name(self):
        """PR001 can be another project in this database. The sample file cannot know that."""
        self.rename(self.portal, "Website")
        codes, text = self.load_again()
        self.assertEqual(codes, {"Portal": {None}, "Mobile": {"PR002"}, "Analytics": {"PR003"}, "Internal": {"PR004"}})
        self.assertIn("Meetings and Jira records without a project ID: 16.", text)
        self.collect()
        self.assertEqual(self.linked_to(self.portal), set())

    def test_loader_gives_no_id_when_another_project_uses_the_name(self):
        self.rename(self.portal, "Portal V2")
        self.rename(self.analytics, "Portal")
        codes, _ = self.load_again()
        self.assertEqual((codes["Portal"], codes["Analytics"]), ({None}, {None}))
        self.collect()
        self.assertEqual(self.linked_to(self.portal) | self.linked_to(self.analytics), set())

    def test_loader_gives_new_records_no_unclear_id(self):
        self.rename(self.portal, "Website")
        CalendarMeeting.objects.all().delete()
        JiraTaskActivity.objects.all().delete()
        call_command("load_pb02_data", stdout=StringIO())
        self.assertFalse(JiraTaskActivity.objects.filter(project_name="Portal").exclude(project_code=None).exists())

    def test_loader_changes_only_the_missing_id(self):
        JiraTaskActivity.objects.filter(task_id="JT03").update(task_title="Edited", logged_hours=Decimal("4.25"))
        own = JiraTaskActivity.objects.create(
            task_id="X1", employee=self.e1, activity_date=date(2026, 12, 14), task_title="Added by hand",
            project_name="Portal", has_activity=True,
        )

        def rows():
            return [list(model.objects.order_by("pk").values()) for model in (CalendarMeeting, JiraTaskActivity)]

        def without_code(tables):
            return [[{**row, "project_code": None} for row in table] for table in tables]

        before = rows()
        self.load_again()
        once = rows()
        self.assertEqual(without_code(once), without_code(before))
        self.assertIsNone(JiraTaskActivity.objects.get(task_id="JT03").project_code)
        own.refresh_from_db()
        self.assertIsNone(own.project_code)  # Not a sample record, so its origin is unknown.
        call_command("load_pb02_data", stdout=StringIO())
        self.assertEqual(rows(), once)


class F02CorrectedSourceTests(ReviewCase):
    """A linked PB-02 record that now belongs to another project is not shown any more."""

    def test_work_corrected_to_another_project_is_hidden(self):
        self.collect()
        self.move_e01_to_analytics()
        work = JiraTaskActivity.objects.get(task_id="JT10")
        work.project_name, work.task_title = "Analytics", "Private Analytics update"
        work.logged_hours = Decimal("6.55")
        work.save()
        self.client.force_login(self.m1.user)
        for _ in range(2):  # Also after the next collection.
            self.assertNotContains(self.client.get(url()), "Private Analytics update")
            self.assertEqual(progress_figures(self.portal)["activity"]["logged_hours"], Decimal("15.50"))
            self.collect()

    def test_meeting_corrected_to_another_project_is_hidden(self):
        self.collect()
        CalendarMeeting.objects.filter(meeting_id="MT04").update(
            project_name="Analytics", activity_name="Private Analytics meeting",
        )
        figures = progress_figures(self.portal)
        self.assertEqual(figures["activity"]["meetings"], 4)
        self.assertNotIn("Private Analytics meeting", [row.title for row in figures["recent"]])


    def test_work_with_another_project_id_is_hidden(self):
        self.collect()
        JiraTaskActivity.objects.filter(task_id="JT03").update(project_code="PR003")
        JiraTaskActivity.objects.filter(task_id="JT04").update(project_code=None)
        self.assertEqual(progress_figures(self.portal)["activity"]["logged_hours"], Decimal("5.50"))

    def test_renaming_projects_hides_nothing(self):
        self.collect()
        before = progress_figures(self.portal)["activity"]
        self.rename(self.portal, "Portal V2")
        self.assertEqual(progress_figures(self.portal)["activity"], before)
        self.rename(self.analytics, "Portal")
        self.assertEqual(progress_figures(self.portal)["activity"], before)
        # A record that is corrected to the new name of its own project also stays visible.
        JiraTaskActivity.objects.filter(task_id="JT03").update(project_name="Portal V2")
        self.assertEqual(progress_figures(self.portal)["activity"], before)


class F03CrossProjectLinkTests(ReviewCase):
    def test_database_compares_the_project_id_and_the_saved_name(self):
        self.mobile.assignments.create(employee=self.e1, role="Developer", planned_hours=1)
        work = JiraTaskActivity.objects.get(task_id="JT10")
        for project, name in ((self.mobile, "Portal"), (self.mobile, "Mobile"), (self.portal, "Mobile"), (self.portal, None)):
            row = ProjectActivity(environment=project.environments.get(environment_type="jira"), employee=self.e1,
                                  activity_type="jira", jira_work=work, source_project_name=name)
            with self.subTest(project=project.project_id, name=name), \
                    self.assertRaisesMessage(IntegrityError, "belongs to another project"), transaction.atomic():
                ProjectActivity.objects.bulk_create([row])

    def test_model_and_database_refuse_a_source_of_another_project(self):
        self.mobile.assignments.create(employee=self.e1, role="Developer", planned_hours=1)
        self.mobile.environments.create(
            environment_type="calendar", name="Mobile calendar", url="https://c.example.com",
        )
        links = (
            {"activity_type": "jira", "jira_work": JiraTaskActivity.objects.get(task_id="JT10")},
            {"activity_type": "meeting", "meeting": CalendarMeeting.objects.get(meeting_id="MT04")},
        )
        for link in links:
            kind = "calendar" if "meeting" in link else "jira"
            values = {"environment": self.mobile.environments.get(environment_type=kind), "employee": self.e1, **link}
            with self.subTest(kind=kind, level="model"), transaction.atomic():
                with self.assertRaises(ValidationError):
                    ProjectActivity.objects.create(**values)
            with self.subTest(kind=kind, level="database"):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    ProjectActivity.objects.bulk_create([ProjectActivity(**values)])


class F04EmployeeTests(ReviewCase):
    def test_employee_id_must_match_exactly(self):
        spaced = EmployeeProfile.objects.create(
            user=type(self.e1.user).objects.create_user("spaced"), employee_id=" E01 ", manager=self.m1,
        )
        self.portal.assignments.create(employee=spaced, role="Developer", planned_hours=1)
        result = self.reasons(group([commit("a", employee=" E01 "), commit("b", employee="E01 "), commit("c")]))
        self.assertEqual(dict(ProjectActivity.objects.values_list("source_id", "employee_id")),
                         {"a": spaced.pk, "c": self.e1.pk})
        self.assertEqual(result, {("new", "Collected"): 2, ("unmatched", "Unknown employee"): 1})


class F06ServiceAccessTests(ReviewCase):
    def test_manager_losing_access_while_waiting_cannot_collect(self):
        user = self.m1.user

        def deactivate():
            type(user).objects.filter(pk=user.pk).update(is_active=False)
            return []

        with patch("portal.activities.read_sample_file", side_effect=deactivate), self.assertRaises(PermissionDenied):
            self.collect(self.portal, trigger=RunTrigger.MANAGER, started_by=user)
        self.assertFalse(ProjectActivity.objects.exists() or CollectionRun.objects.exists())

    def test_only_the_active_manager_of_the_project_can_start_it(self):
        people = {"employee": self.e3.user, "other manager": self.m2.user, "nobody": None}
        for name, user in people.items():
            with self.subTest(user=name), self.assertRaises(PermissionDenied):
                self.collect(self.portal, trigger=RunTrigger.MANAGER, started_by=user)
        with self.subTest(user="no project"), self.assertRaises(PermissionDenied):
            self.collect(trigger=RunTrigger.MANAGER, started_by=self.m1.user)
        type(self.m1.user).objects.filter(pk=self.m1.user.pk).update(is_active=False)
        with self.subTest(user="inactive manager"), self.assertRaises(PermissionDenied):
            self.collect(self.portal, trigger=RunTrigger.MANAGER, started_by=self.m1.user)
        self.assertFalse(ProjectActivity.objects.exists() or CollectionRun.objects.exists())
        type(self.m1.user).objects.filter(pk=self.m1.user.pk).update(is_active=True)
        run = self.collect(self.portal, trigger=RunTrigger.MANAGER, started_by=self.m1.user)
        self.assertEqual((run.new_count, run.started_by), (17, self.m1.user))


class F08UnfinishedMeetingTests(ReviewCase):
    def test_meeting_moved_to_a_later_end_no_longer_counts(self):
        """The progress page and the timesheet suggestions leave out the same meeting."""
        self.collect()
        meeting = CalendarMeeting.objects.get(meeting_id="MT04")
        today = datetime(2026, 12, 9, 12, 0, tzinfo=SRI_LANKA)  # The meeting was 10:00 to 11:00.
        sheet = Timesheet(employee=self.e1, week_start=date(2026, 12, 7))
        for end, finished in ((time(11), True), (time(12), True), (time(12, 1), False), (time(23, 59), False)):
            CalendarMeeting.objects.filter(pk=meeting.pk).update(end_time=end)
            with self.subTest(end=end), patch("django.utils.timezone.now", return_value=today):
                shown = [row.meeting_id for row in progress_figures(self.portal)["recent"]]
                suggested = [reference for _, reference, _, _ in source_rows(sheet, today)]
                self.assertEqual(meeting.pk in shown, finished)
                self.assertEqual("MT04" in suggested, finished)


class F09SampleFileTests(ReviewCase):
    def use_file(self, content):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "sample.json"
        path.write_text(content, encoding="utf-8")
        replaced = patch("portal.activities.SAMPLE_FILE", path)
        replaced.start()
        self.addCleanup(replaced.stop)

    def test_malformed_structure_fails_the_run(self):
        for content in ('{"environments": {}}', '{"environments": ""}', '{"environments": []}',
                        '{"environments": null}', '{"environments": {"project": "PR001"}}', "[" * 200_000):
            with self.subTest(content=content[:40]):
                self.use_file(content)
                with self.assertLogs("portal.activities", "WARNING"), self.assertRaises(SampleFileError):
                    self.collect(self.portal)
        self.assertFalse(ProjectActivity.objects.exists())

    def test_one_unreadable_record_does_not_stop_the_others(self):
        """The records go through a real file, and the manager's button answers normally."""
        bad = {
            "summary": commit("b1", summary="Broken \ud800 text"), "id": commit("b2\ud800"),
            "task": commit("b3", task="JT\ud800"), "offset": commit("b4", time="2026-12-14T10:00:00+05:90"),
            "seconds": commit("b5", time="2026-12-14T10:00:00+05:30:15"),
            "false task": commit("b6", task=False), "number task": commit("b7", task=0),
            "list task": commit("b8", task=[]), "list summary": commit("b9", summary=["text"]),
            "number time": commit("b10", time=20261214), "employee": commit("b11", employee=["E01"]),
            "embedded NUL": commit("b12", summary="Page\x00hidden"),
        }
        self.client.force_login(self.m1.user)
        for name, record in bad.items():
            with self.subTest(record=name):
                ProjectActivity.objects.all().delete()
                CollectionRun.objects.all().delete()
                self.use_file(json.dumps({"environments": [group([commit("before"), record, commit("after")])]}))
                page = self.client.post(url("project_collect"), follow=True)
                self.assertEqual(page.status_code, 200)
                run = CollectionRun.objects.get()
                self.assertEqual((run.outcome, run.invalid_count), ("success", 1))
                saved = ProjectActivity.objects.filter(activity_type="commit").values_list("source_id", flat=True)
                self.assertEqual(set(saved), {"before", "after"})

    def test_unreadable_project_name_in_a_pb02_record_does_not_stop_the_others(self):
        """BR-10 also applies to meetings and Jira work, not only to the sample file."""
        names = {"embedded NUL": "Portal\x00hidden", "too long": "P" * 101, "empty": ""}
        for records in (CalendarMeeting.objects.filter(meeting_id="MT01"),
                        JiraTaskActivity.objects.filter(task_id="JT03")):
            self.assertEqual(records.count(), 1)
            for problem, name in names.items():
                with self.subTest(source=records.model.__name__, problem=problem):
                    ProjectActivity.objects.all().delete()
                    CollectionRun.objects.all().delete()
                    records.update(project_name=name)
                    self.collect()
                    run = CollectionRun.objects.get()
                    self.assertEqual((run.outcome, run.read_count), ("success", 46))
                    self.assertEqual((run.new_count, run.invalid_count), (25, 5))
            ProjectActivity.objects.all().delete()
            records.update(project_name="Portal")

    def test_unreadable_employee_and_project_text_is_unmatched(self):
        self.use_file(json.dumps({"environments": [
            group([commit("a", employee="E01\ud800"), commit("b")]), group([commit("c")], project="PR\ud800"),
            group([suite_run("d")], kind="tests", name="CI\ud800"),
        ]}))
        run = self.collect()
        self.assertEqual(run.invalid_count, 0)
        self.assertEqual(set(ProjectActivity.objects.filter(activity_type="commit").values_list("source_id", flat=True)), {"b"})

    def test_valid_offsets_are_still_accepted(self):
        times = ("10:00:00Z", "10:00:00+05:30", "10:00:00-0330", "10:00:00+14")
        result = self.reasons(group([
            commit(f"t{number}", time=f"2026-12-14T{value}") for number, value in enumerate(times)
        ]))
        self.assertEqual(result, {("new", "Collected"): len(times)})


class F10TestCountTests(ReviewCase):
    LIMIT = 1_000_000

    def collect_runs(self, *records):
        tools = self.analytics.environments.get(environment_type="tests")
        return self.collect(self.analytics, [
            group([suite_run(employee="E03", **record) for record in records], "PR003", "tests", tools.name),
        ])

    def test_extreme_test_counts_do_not_stop_the_page(self):
        run = self.collect_runs(
            {"source_id": "a", "passed": 2**62}, {"source_id": "b", "passed": 2**62},
            {"source_id": "c", "failed": self.LIMIT + 1}, {"source_id": "d", "passed": 10**30},
            {"source_id": "e", "passed": self.LIMIT, "failed": self.LIMIT},
            {"source_id": "f", "passed": self.LIMIT, "failed": 0},
        )
        self.assertEqual((run.outcome, run.invalid_count), ("success", 4))
        self.assertEqual(run.reasons["invalid", "Test counts are too large"], 4)
        for name in ("tests_passed", "tests_failed"):
            with self.assertRaises(ValidationError):
                ProjectActivity._meta.get_field(name).clean(self.LIMIT + 1, None)
        tests = progress_figures(self.analytics)["tests"]
        self.assertEqual((tests["passed"], tests["failed"]), (2 * self.LIMIT, self.LIMIT))
        self.client.force_login(self.m2.user)
        self.assertEqual(self.client.get(url(code="PR003")).status_code, 200)


class F11DatabaseValueTests(ReviewCase):
    """Writes that skip Django completely. Each bad value alone must be refused."""
    WHEN = "2026-12-14 05:30:00"

    def write(self, sql, values):
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(sql, list(values))

    def insert(self, table, **values):
        self.write(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({', '.join(['%s'] * len(values))})", values.values())

    def activity(self, **values):
        tools = self.analytics.environments.get(environment_type="tests")
        self.insert("portal_projectactivity", **{
            "environment_id": tools.pk, "employee_id": self.e3.pk, "activity_type": "test_run", "source_id": f"raw {sorted(values)}"[:64],
            "summary": "Raw", "occurred_at": self.WHEN, "task_key": "", "tests_passed": 3, "tests_failed": 1,
            "collected_at": self.WHEN, **values,
        })

    def run_row(self, **values):
        self.insert("portal_collectionrun", **{
            "started_at": self.WHEN, "finished_at": self.WHEN, "trigger": "command", "outcome": "failed",
            "read_count": 0, "new_count": 0, "duplicate_count": 0, "invalid_count": 0, "unmatched_count": 0,
            "skipped_count": 0, "message": "Reason", **values,
        })

    def test_activity_values(self):
        for bad in (
            {"source_id": "x" * 65}, {"summary": "x" * 201}, {"tests_passed": 1.5}, {"tests_failed": "many"},
            {"tests_passed": 1_000_001}, {"tests_failed": 2**62}, {"tests_passed": -1}, {"occurred_at": "yesterday"},
            {"occurred_at": "2026-02-30 10:00:00"}, {"occurred_at": 5}, {"occurred_at": self.WHEN + "5"},
            {"collected_at": "10:00"},
            {"occurred_at": "2026-12-14 24:00:00"}, {"collected_at": "0000-01-01 00:00:00"},
            {"occurred_at": self.WHEN + "."}, {"occurred_at": self.WHEN + ".1234567"},
            {"summary": "x\x00" + "y" * 205}, {"source_project_name": "Portal"},
        ):
            with self.subTest(bad=str(bad)[:50]), self.assertRaises(IntegrityError):
                self.activity(**bad)
        self.assertFalse(ProjectActivity.objects.exists())
        self.activity(source_id="x" * 64, summary="é" * 200, tests_passed=1_000_000, tests_failed=0,
                      occurred_at="2026-12-14 05:30:59.999999")
        self.assertEqual(ProjectActivity.objects.get().tests_passed, 1_000_000)

    def test_commit_task_key_and_source_name(self):
        commit_row = {
            "environment_id": self.portal.environments.get(environment_type="github").pk, "employee_id": self.e1.pk,
            "activity_type": "commit", "tests_passed": None, "tests_failed": None,
        }
        for bad in ({"task_key": "x" * 65}, {"source_project_name": "x" * 101}, {"source_project_name": "Portal"}):
            with self.subTest(bad=str(bad)[:30]), self.assertRaises(IntegrityError):
                self.activity(**commit_row, **bad)
        self.activity(**commit_row, task_key="x" * 64)
        self.assertEqual(ProjectActivity.objects.count(), 1)

    def test_run_values(self):
        for bad in (
            {"message": "x" * 201}, {"finished_at": "later"}, {"started_at": "2026-02-30 10:00:00"},
            {"outcome": "success", "read_count": 1.5, "new_count": 1.5},
        ):
            with self.subTest(bad=str(bad)[:50]), self.assertRaises(IntegrityError):
                self.run_row(**bad)
        self.run_row(message="x" * 200)
        for column, value in (("message", "x" * 201), ("finished_at", "later"),
                              ("message", "x\x00" + "y" * 201), ("finished_at", "2026-12-14 24:00:00")):
            with self.subTest(update=column), self.assertRaises(IntegrityError):
                self.write(f"UPDATE portal_collectionrun SET {column} = %s", [value])
        self.assertEqual(CollectionRun.objects.get().message, "x" * 200)


class F12HistoryTests(ReviewCase):
    def test_success_includes_a_project_created_before_the_write_lock(self):
        def create_during_file_read():
            self.late = type(self.portal).objects.create(
                project_id="PR777", name="New project", manager=self.m1, start_date=date(2026, 12, 1),
            )
            return []

        with patch("portal.activities.read_sample_file", side_effect=create_during_file_read):
            run = self.collect()
        self.assertEqual(progress_figures(self.late)["last_success"], run)


class F13EmptyProjectTests(ReviewCase):
    def test_empty_project_argument_is_an_error(self):
        for value in ("", "  "):
            with self.subTest(value=value), self.assertRaises(CommandError):
                call_command("collect_project_activities", f"--project={value}")
        self.assertFalse(ProjectActivity.objects.exists() or CollectionRun.objects.exists())
