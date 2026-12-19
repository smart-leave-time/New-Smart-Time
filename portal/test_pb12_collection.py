"""PB-12 collection: matching, duplicates, left-out records, run history and the command."""

import json
from collections import Counter
from datetime import date, datetime, time, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.db import OperationalError, connection
from django.test import SimpleTestCase
from django.test.utils import CaptureQueriesContext

from . import activities
from .activities import SRI_LANKA, SampleFileError, collect_activities, last_runs
from .models import (
    CalendarMeeting, CollectionRun, EmployeeProfile, JiraTaskActivity, Project, ProjectActivity,
    RunOutcome, RunTrigger, Timesheet, WorkEnvironment,
)
from .suggestions import source_rows
from .test_pb11_models import ProjectCase

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=SRI_LANKA)
COUNTS = ("read", "new", "duplicate", "invalid", "unmatched", "skipped")


def counts(run):
    return [getattr(run, f"{name}_count") for name in COUNTS]


def commit(source_id="c1", **values):
    return {"id": source_id, "employee": "E01", "time": "2026-12-14T10:00:00+05:30",
            "summary": "Add page", **values}


def suite_run(source_id="t1", **values):
    return {"id": source_id, "employee": "E01", "time": "2026-12-14T11:00:00+05:30",
            "summary": "Page tests", "passed": 3, "failed": 1, **values}


def group(records, project="PR001", kind="github", name="portal repository"):
    return {"project": project, "type": kind, "name": name, "activities": records}


class CollectionCase(ProjectCase):
    """The sample projects, a fixed time and an optional replacement for the sample file."""

    def collect(self, project=None, groups=None, now=NOW, **options):
        if groups is None:
            return collect_activities(project, now=now, **options)
        with patch("portal.activities.read_sample_file", return_value=groups):
            return collect_activities(project, now=now, **options)

    def reasons(self, *groups, project=None):
        """Why file records were left out. The PB-02 records are not part of this answer."""
        with patch("portal.activities.pb02_records", return_value=[]):
            return dict(self.collect(project, list(groups)).reasons)


class SampleRunTests(CollectionCase):
    """The 46 sample records: 23 in the PB-02 tables and 23 in pb12_data.json."""

    def test_walkthrough_counts(self):
        """AC01: the six steps of the sample data workbook."""
        self.assertEqual(counts(self.collect()), [46, 26, 2, 4, 9, 5])
        self.assertEqual(counts(self.collect()), [46, 0, 28, 4, 9, 5])
        # The manager adds E02 to the team and connects the test runner.
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=4)
        self.portal.environments.create(
            environment_type="tests", name="Portal test runs", url="https://ci.example.com/portal",
        )
        self.assertEqual(counts(self.collect(self.portal)), [31, 3, 18, 3, 2, 5])
        self.assertEqual(counts(self.collect(self.portal)), [31, 0, 21, 3, 2, 5])
        # E02 leaves the team. Their saved activity stays and nothing is added or removed.
        self.portal.assignments.filter(employee=self.e2).update(is_active=False)
        self.assertEqual(counts(self.collect(self.portal)), [31, 0, 21, 3, 2, 5])
        self.complete(self.mobile)
        self.assertEqual(counts(self.collect(self.mobile)), [5, 0, 4, 0, 1, 0])

    def test_every_sample_reason(self):
        reasons = self.collect().reasons
        self.assertEqual(dict(reasons), {
            ("new", "Collected"): 26,
            ("duplicate", "Already collected"): 2,
            ("invalid", "Time zone is missing"): 1,
            ("invalid", "Date or time is not valid"): 1,
            ("invalid", "Missing summary"): 1,
            ("invalid", "Test counts must be whole numbers, 0 or more"): 1,
            ("unmatched", "Unknown project"): 1,
            ("unmatched", "Unknown employee"): 1,
            ("unmatched", "Employee is not on the project team"): 2,
            ("unmatched", "Environment is not connected"): 5,
            ("skipped", "Has not happened yet"): 1,
            ("skipped", "Meeting was not accepted"): 3,
            ("skipped", "No work was recorded"): 1,
        })

    def test_each_activity_has_the_correct_project_and_employee(self):
        """AC01"""
        self.collect()
        found = Counter(ProjectActivity.objects.values_list(
            "environment__project__project_id", "employee__employee_id", "activity_type",
        ))
        self.assertEqual(found, {
            ("PR001", "E01", "commit"): 5, ("PR001", "E01", "jira"): 7, ("PR001", "E01", "meeting"): 5,
            ("PR002", "E02", "commit"): 2, ("PR002", "E02", "jira"): 2,
            ("PR003", "E03", "jira"): 1, ("PR003", "E03", "test_run"): 3,
            ("PR004", "E01", "meeting"): 1,
        })

    def test_sample_file_has_no_meetings_or_worklogs(self):
        """One source: the file must never hold a second copy of PB-02 records."""
        kinds = {item["type"] for item in activities.read_sample_file()}
        self.assertEqual(kinds, {"github", "tests"})


class FileRecordTests(CollectionCase):
    def test_invalid_records_are_left_out_and_the_rest_is_saved(self):
        """AC01"""
        cases = {
            "Missing id": [commit(""), commit(None), commit("   "), commit(7)],
            "Missing summary": [commit(summary="  ")],
            "Missing time": [commit(time=None)],
            "Missing employee": [commit(employee="")],
            "Time zone is missing": [commit(time="2026-12-14T10:00:00"), commit(time="2026-12-14")],
            "Date or time is not valid": [
                commit(time="yesterday"), commit(time="2026-02-30T10:00:00+05:30"),
                commit(time="0001-01-01T00:00:00+05:30"),
            ],
            "Record is not readable": ["text", None, 5],
        }
        for reason, records in cases.items():
            with self.subTest(reason=reason):
                ProjectActivity.objects.all().delete()
                result = self.reasons(group([*records, commit("good")]))
                self.assertEqual(result, {("invalid", reason): len(records), ("new", "Collected"): 1})

    def test_test_counts_must_be_whole_numbers(self):
        self.connect_tests()
        bad = [{"passed": -1}, {"passed": "3"}, {"failed": None}, {"failed": True}, {"passed": 2.5}]
        records = [suite_run(f"t{number}", **values) for number, values in enumerate(bad)]
        result = self.reasons(group(records, kind="tests", name="CI"))
        self.assertEqual(result, {("invalid", "Test counts must be whole numbers, 0 or more"): 5})

    def connect_tests(self):
        self.portal.environments.create(environment_type="tests", name="CI", url="https://ci.example.com")

    def test_values_that_do_not_fit_the_database_are_invalid(self):
        self.connect_tests()
        result = self.reasons(
            group([commit("x" * 65), commit("long", summary="x" * 201)]),
            group([suite_run(passed=10**30)], kind="tests", name="CI"),
        )
        self.assertEqual({key[0] for key in result}, {"invalid"})
        self.assertEqual(sum(result.values()), 3)
        self.assertFalse(ProjectActivity.objects.exists())

    def test_meetings_and_worklogs_in_the_file_are_refused(self):
        result = self.reasons(
            group([commit()], kind="calendar", name="Portal team calendar"),
            group([commit()], kind="jira", name="Portal board"),
        )
        self.assertEqual(result, {("invalid", "The file may only hold commits and test runs"): 2})

    def test_unknown_records_are_never_given_to_someone_else(self):
        """AC01"""
        result = self.reasons(
            group([commit()], project="PR099"),
            group([commit()], project="Portal"),       # A name is not a project ID.
            group([commit()], name="Portal Repository"),  # Not exactly the connected name.
            group([commit(employee="E99"), commit(employee="e01"), commit(employee="Ravi Perera"),
                   commit(employee="E03")]),
        )
        self.assertEqual(result, {
            ("unmatched", "Unknown project"): 2, ("unmatched", "Environment is not connected"): 1,
            ("unmatched", "Unknown employee"): 3, ("unmatched", "Employee is not on the project team"): 1,
        })

    def test_same_id_in_two_environments_is_two_activities(self):
        result = self.reasons(
            group([commit()]), group([commit(employee="E02")], project="PR002", name="mobile repository"),
        )
        self.assertEqual(result, {("new", "Collected"): 2})

    def test_first_saved_version_is_kept(self):
        """D-07"""
        self.reasons(group([commit()]))
        self.assertEqual(self.reasons(group([commit(summary="Changed later")])),
                         {("duplicate", "Already collected"): 1})
        self.assertEqual(ProjectActivity.objects.get().summary, "Add page")

    def test_activity_is_collected_only_after_it_happened(self):
        soon = commit(time="2026-12-19T12:00:01+05:30")
        self.assertEqual(self.reasons(group([soon])), {("skipped", "Has not happened yet"): 1})
        with patch("portal.activities.pb02_records", return_value=[]):
            later = self.collect(groups=[group([soon])], now=NOW + timedelta(seconds=1))
        self.assertEqual(later.new_count, 1)

    def test_time_is_stored_as_the_same_moment(self):
        self.reasons(group([commit(time="2026-12-14T23:30:00-05:00")]))
        self.assertEqual(ProjectActivity.objects.get().occurred_at.isoformat(), "2026-12-15T04:30:00+00:00")


class Pb02RecordTests(CollectionCase):
    """Meetings and Jira work come from the PB-02 tables through a link, not a copy."""

    def meeting(self, reference="M1", employee=None, project="Portal", code="PR001", **values):
        details = {"meeting_date": date(2026, 12, 14), "start_time": time(9), "end_time": time(10),
                   "activity_name": "Planning", "response_status": "accepted", **values}
        return CalendarMeeting.objects.create(
            meeting_id=reference, employee=employee or self.e1, project_name=project, project_code=code, **details,
        )

    def outcome(self, source):
        """The result for one PB-02 record."""
        with patch("portal.activities.pb02_records", return_value=[source]):
            (group_name, reason), = self.collect(groups=[]).reasons
        return reason if group_name != "new" else "new"

    def test_activity_links_to_the_pb02_record_without_copying_it(self):
        self.collect()
        self.assertEqual(ProjectActivity.objects.filter(meeting__isnull=False).count(), 6)
        self.assertEqual(ProjectActivity.objects.filter(jira_work__isnull=False).count(), 10)
        for row in ProjectActivity.objects.exclude(activity_type__in=["commit", "test_run"]):
            self.assertEqual((row.source_id, row.summary, row.occurred_at), ("", "", None))

    def test_same_eligibility_as_the_timesheet_suggestions(self):
        """The meetings and Jira work on the progress page are the ones PB-02 can suggest."""
        # Let matching succeed everywhere, so only the PB-02 eligibility rules remain.
        for project in (self.mobile, self.analytics):
            project.environments.create(environment_type="calendar", name="Cal", url="https://c.example.com")
        for moment in (NOW, datetime(2026, 12, 8, 10, 0, tzinfo=SRI_LANKA),
                       datetime(2026, 12, 8, 23, 59, tzinfo=SRI_LANKA)):
            ProjectActivity.objects.all().delete()
            self.collect(now=moment)
            linked = set(ProjectActivity.objects.filter(meeting__isnull=False).values_list(
                "meeting__employee_id", "meeting__meeting_id", "meeting__meeting_date",
            )) | set(ProjectActivity.objects.filter(jira_work__isnull=False).values_list(
                "jira_work__employee_id", "jira_work__task_id", "jira_work__activity_date",
            ))
            suggested = set()
            for employee in EmployeeProfile.objects.all():
                for monday in (date(2026, 11, 16), date(2026, 12, 7), date(2026, 12, 14)):
                    sheet = Timesheet(employee=employee, week_start=monday)
                    suggested |= {(employee.pk, reference, day)
                                  for _, reference, day, _ in source_rows(sheet, moment)}
            with self.subTest(moment=moment):
                self.assertTrue(linked)
                self.assertEqual(linked, suggested)

    def test_meeting_rules(self):
        self.assertEqual(self.outcome(self.meeting()), "new")
        for number, response in enumerate(("declined", "cancelled", "pending")):
            with self.subTest(response=response):
                row = self.meeting(f"R{number}", response_status=response)
                self.assertEqual(self.outcome(row), "Meeting was not accepted")
        running = self.meeting("NOW", meeting_date=date(2026, 12, 19), start_time=time(11), end_time=time(12, 1))
        self.assertEqual(self.outcome(running), "Has not happened yet")
        ended = self.meeting("END", meeting_date=date(2026, 12, 19), start_time=time(11), end_time=time(12))
        self.assertEqual(self.outcome(ended), "new")

    def test_shared_meeting_is_linked_once_for_each_participant(self):
        """AC01"""
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=4)
        self.assertEqual(self.outcome(self.meeting("SHARED")), "new")
        self.assertEqual(self.outcome(self.meeting("SHARED", self.e2)), "new")

    def test_only_the_exact_project_id_matches(self):
        """F01: a name, also the right one, never replaces the project ID."""
        for number, name in enumerate(("Portal", "Portal 2", "Port", "Portals", "PR001", "Billing")):
            for code in (None, ""):
                with self.subTest(name=name, code=code):
                    row = self.meeting(f"N{number}{code}", project=name, code=code)
                    self.assertEqual(self.outcome(row), "Project ID is missing")
        for number, code in enumerate(("pr001", " PR001", "PR0011", "PR01", "Portal", "PR099")):
            with self.subTest(code=code):
                self.assertEqual(self.outcome(self.meeting(f"C{number}", code=code)), "Unknown project")
        # The name only has to agree. Capitals, outer spaces and an old name do not matter.
        for number, name in enumerate((" PORTAL ", "The old portal name")):
            self.assertEqual(self.outcome(self.meeting(f"OK{number}", project=name)), "new")

    def test_two_projects_with_one_name_are_never_guessed(self):
        # SQLite folds ASCII letters only, so older data can hold such a pair.
        Project.objects.bulk_create([Project(
            project_id="PR090", name=name, manager=self.m1, start_date=date(2026, 12, 1),
        ) for name in ("Café",)])
        Project.objects.bulk_create([Project(
            project_id="PR091", name="CAFÉ", manager=self.m1, start_date=date(2026, 12, 1),
        )])
        self.assertEqual(self.outcome(self.meeting("M1", project="Café", code=None)), "Project ID is missing")
        # With an ID there is nothing to guess: both names agree, and only PR090 has a calendar.
        project = Project.objects.get(project_id="PR090")
        project.environments.create(environment_type="calendar", name="Café", url="https://c.example.com")
        project.assignments.create(employee=self.e1, role="Developer", planned_hours=1)
        self.assertEqual(self.outcome(self.meeting("M2", project="Café", code="PR090")), "new")
        self.assertEqual(ProjectActivity.objects.get().environment.project, project)
        self.assertEqual(self.outcome(self.meeting("M3", project="Café", code="PR091")), "Environment is not connected")

    def test_renaming_a_project_keeps_its_collected_activity(self):
        """Renames never move or lose history, and never collect it a second time."""
        self.collect()
        before = list(ProjectActivity.objects.order_by("pk").values())
        self.portal.name = "Employee portal"
        self.portal.save()
        # Another project takes the old name. Saved links must still not move.
        Project(project_id="PR090", name="Portal", manager=self.m1, start_date=date(2026, 12, 1)).save()
        run = self.collect()
        self.assertEqual((run.new_count, run.duplicate_count), (0, 28))
        self.assertEqual(list(ProjectActivity.objects.order_by("pk").values()), before)
        # One project run also still recognises its own records after the rename.
        self.assertEqual(self.collect(self.portal).duplicate_count, 5 + 1 + 5 + 7)

    def test_first_connected_environment_of_the_type_is_recorded(self):
        first = self.portal.environments.get(environment_type="calendar")
        self.portal.environments.create(environment_type="calendar", name="A second one", url="https://c.example.com")
        self.assertEqual(self.outcome(self.meeting()), "new")
        self.assertEqual(ProjectActivity.objects.get().environment, first)


class EligibilityTests(CollectionCase):
    """D-03: history stays, nothing new for an inactive assignment or a completed project."""

    def test_inactive_assignment(self):
        self.reasons(group([commit("before")]))
        self.portal.assignments.update(is_active=False)
        self.assertEqual(self.reasons(group([commit("before"), commit("after")])), {
            ("duplicate", "Already collected"): 1, ("skipped", "Assignment is inactive"): 1,
        })
        self.assertEqual(ProjectActivity.objects.get().source_id, "before")

    def test_employee_who_moves_to_another_manager(self):
        self.collect()
        before = list(ProjectActivity.objects.order_by("pk").values())
        self.e1.manager = self.m2
        self.e1.save()  # PB-11 marks the old assignments inactive.
        result = self.reasons(group([commit("after move")]))
        self.assertEqual(result, {("skipped", "Assignment is inactive"): 1})
        self.assertEqual(list(ProjectActivity.objects.order_by("pk").values()), before)

    def test_completed_project(self):
        self.collect()
        before = list(ProjectActivity.objects.order_by("pk").values())
        self.complete(self.mobile)
        extra = group([commit("late", employee="E02")], project="PR002", name="mobile repository")
        self.assertEqual(self.reasons(extra), {("skipped", "Project is completed"): 1})
        self.assertEqual(list(ProjectActivity.objects.order_by("pk").values()), before)

    def test_planned_and_on_hold_projects_are_collected(self):
        for status in ("planned", "on_hold"):
            with self.subTest(status=status):
                self.portal.status = status
                self.portal.save()
                self.assertEqual(self.reasons(group([commit(status)])), {("new", "Collected"): 1})


class RunHistoryTests(CollectionCase):
    def test_a_run_without_new_records_is_stored(self):
        self.collect()
        run = self.collect(trigger=RunTrigger.SCHEDULED)
        self.assertEqual(CollectionRun.objects.count(), 2)
        self.assertEqual((run.new_count, run.outcome, run.trigger), (0, "success", "scheduled"))
        self.assertGreaterEqual(run.finished_at, run.started_at)

    def test_unusable_file_fails_the_run_and_keeps_earlier_data(self):
        self.collect()
        before = list(ProjectActivity.objects.order_by("pk").values())
        success = last_runs(self.portal)["last_success"]
        bad_files = [None, "not json", "[]", "{}", '{"environments": 5}', '{"environments": [5]}',
                     '{"environments": [{"project": "PR001", "type": "github", "name": "x"}]}',
                     '{"environments": [{"project": 1, "type": "github", "name": "x", "activities": []}]}']
        with TemporaryDirectory() as folder:
            for content in bad_files:
                path = Path(folder) / "sample.json"
                path.unlink(missing_ok=True)
                if content is not None:
                    path.write_text(content, encoding="utf-8")
                with self.subTest(content=content), patch("portal.activities.SAMPLE_FILE", path), \
                        self.assertLogs("portal.activities", "WARNING"), self.assertRaises(SampleFileError):
                    self.collect()
        self.assertEqual(list(ProjectActivity.objects.order_by("pk").values()), before)
        runs = last_runs(self.portal)
        self.assertEqual(runs["last_success"], success)
        self.assertEqual(runs["last_failure"].message, "The sample activity file is missing or not readable.")
        self.assertEqual(CollectionRun.objects.filter(outcome=RunOutcome.FAILED).count(), len(bad_files))

    def test_an_error_part_way_saves_nothing(self):
        real_save = ProjectActivity.save

        def fail_on_tenth(activity, **options):
            if ProjectActivity.objects.count() == 9:
                raise OperationalError("disk I/O error")
            real_save(activity, **options)

        with patch.object(ProjectActivity, "save", fail_on_tenth), \
                self.assertLogs("portal.activities", "WARNING"), self.assertRaises(OperationalError):
            self.collect()
        self.assertFalse(ProjectActivity.objects.exists())
        run = CollectionRun.objects.get()
        self.assertEqual((run.outcome, run.read_count), ("failed", 0))
        # The database text is not repeated to the manager.
        self.assertEqual(run.message, "Unexpected error (OperationalError). Nothing was saved.")

    def test_busy_database_is_reported(self):
        with patch("portal.activities.write_lock", side_effect=OperationalError("database is locked")), \
                self.assertLogs("portal.activities", "WARNING"), self.assertRaises(OperationalError):
            self.collect()
        self.assertEqual(CollectionRun.objects.get().message, "The database was busy. Nothing was saved.")

    def test_write_lock_comes_first(self):
        with CaptureQueriesContext(connection) as queries:
            self.collect()
        statements = [query["sql"] for query in queries.captured_queries]
        self.assertEqual(statements[1], "UPDATE portal_project SET id = id WHERE 0")

    def test_last_success_is_the_run_time_not_the_activity_time(self):
        self.assertEqual(last_runs(self.portal), {"last_success": None, "last_failure": None})
        run = self.collect()
        self.assertEqual(last_runs(self.portal)["last_success"], run)
        newest = ProjectActivity.objects.exclude(occurred_at=None).order_by("-occurred_at").first()
        self.assertNotEqual(run.finished_at, newest.occurred_at)

    def test_only_runs_that_covered_the_project_count(self):
        own = self.collect(self.portal)
        self.collect(self.mobile)
        self.assertEqual(last_runs(self.portal)["last_success"], own)
        self.assertIsNone(last_runs(self.analytics)["last_success"])
        everything = self.collect()
        self.assertEqual(last_runs(self.portal)["last_success"], everything)
        # A later project was not part of that run.
        late = Project(project_id="PR090", name="Later", manager=self.m1, start_date=date(2026, 12, 1))
        late.save()
        self.assertIsNone(last_runs(late)["last_success"])

    def test_runs_after_completion_do_not_count_for_the_project(self):
        before = self.collect()
        self.complete(self.portal)
        self.collect()
        self.assertEqual(last_runs(self.portal)["last_success"], before)

    def test_a_later_success_clears_the_failure(self):
        with patch("portal.activities.SAMPLE_FILE", Path("missing.json")), \
                self.assertLogs("portal.activities", "WARNING"), self.assertRaises(SampleFileError):
            self.collect()
        self.assertIsNotNone(last_runs(self.portal)["last_failure"])
        self.collect()
        self.assertIsNone(last_runs(self.portal)["last_failure"])


class CommandTests(CollectionCase):
    def run_command(self, *arguments):
        out = StringIO()
        call_command("collect_project_activities", *arguments, stdout=out)
        return out.getvalue()

    def test_command_reports_counts_and_reasons(self):
        text = self.run_command()
        self.assertIn("Read 46 records for all projects: 26 new, 2 already collected, 4 invalid, "
                      "9 unmatched, 5 skipped.", text)
        self.assertIn("unmatched: Unknown employee (1)", text)
        self.assertIn("0 new, 28 already collected", self.run_command())

    def test_command_records_how_it_was_started(self):
        """The schedule needs no manager: there is no account on the run."""
        self.run_command("--scheduled")
        self.run_command("--project", "PR002")
        runs = CollectionRun.objects.order_by("pk").values_list("trigger", "project__project_id", "started_by")
        self.assertEqual(list(runs), [("scheduled", None, None), ("command", "PR002", None)])

    def test_unknown_project_and_failed_run_end_with_an_error(self):
        with self.assertRaisesMessage(CommandError, "There is no project PR099."):
            self.run_command("--project", "PR099")
        with patch("portal.activities.SAMPLE_FILE", Path("missing.json")), \
                self.assertLogs("portal.activities", "WARNING"), \
                self.assertRaisesMessage(CommandError, "The sample activity file is missing or not readable."):
            self.run_command()

    def test_command_never_touches_pb02_or_timesheet_records(self):
        tables = (CalendarMeeting, JiraTaskActivity, Timesheet, WorkEnvironment, Project)
        before = [list(model.objects.order_by("pk").values()) for model in tables]
        self.run_command()
        self.assertEqual([list(model.objects.order_by("pk").values()) for model in tables], before)


class SampleFileTests(SimpleTestCase):
    def test_file_is_plain_json_with_fictional_data(self):
        text = activities.SAMPLE_FILE.read_text(encoding="utf-8")
        self.assertEqual(sum(len(item["activities"]) for item in json.loads(text)["environments"]), 23)
        self.assertNotIn("@", text)
        self.assertNotIn("hours", text)  # Only Jira worklogs in PB-02 hold hours.
