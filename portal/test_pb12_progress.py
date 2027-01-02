"""PB-12 figures, the manager's progress page, access and timesheet privacy."""

import re
from datetime import UTC, date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from django.db import OperationalError, connection
from django.test import Client, SimpleTestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .activities import SampleFileError, collect_activities
from .models import (
    CalendarMeeting, CollectionRun, JiraTaskActivity, ManualTimesheetEntry, Project, ProjectActivity,
    ProjectStatus, ProjectTask, RunOutcome, Timesheet, TimesheetSuggestion,
)
from .progress import percentage, progress_figures
from .test_pb11_fixes import snapshot
from .test_pb12_collection import NOW, CollectionCase, commit, group, suite_run


def url(name="project_progress", code="PR001"):
    return reverse(f"portal:{name}", args=[code])


def without_token(page):
    """The page without its CSRF token, which differs on every request."""
    return re.sub(r'name="csrfmiddlewaretoken" value="\w+"', "", page.content.decode())


class PercentageTests(SimpleTestCase):
    def test_percentages(self):
        """AC02"""
        for part, whole, expected in (
            (0, 0, None), (0, 1, "0.0"), (1, 1, "100.0"), (6, 10, "60.0"), (92, 100, "92.0"),
            (1, 3, "33.3"), (2, 3, "66.7"), (1, 16, "6.3"), (199, 200, "99.5"), (0, 5, "0.0"),
        ):
            with self.subTest(part=part, whole=whole):
                self.assertEqual(percentage(part, whole), expected and Decimal(expected))


class ProgressCase(CollectionCase):
    def setUp(self):
        self.client.force_login(self.m1.user)

    def add_tasks(self, project, **by_status):
        number = project.tasks.count()
        for status, count in by_status.items():
            for _ in range(count):
                number += 1
                ProjectTask(project=project, task_key=f"T{number}", title=f"Task {number}", status=status).save()


class FigureTests(ProgressCase):
    def test_brief_example(self):
        """AC02: 10 tasks with 6 done, 5 commits, 4 worklogs, 2 meetings, 92 of 100 tests passed."""
        CalendarMeeting.objects.all().delete()
        JiraTaskActivity.objects.all().delete()
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=4)
        self.portal.environments.create(environment_type="tests", name="CI", url="https://ci.example.com")
        self.add_tasks(self.portal, done=6, in_progress=3, to_do=1)
        for number, (employee, hours) in enumerate((
            (self.e1, "3.00"), (self.e1, "2.00"), (self.e1, "4.00"), (self.e2, "2.50"),
        )):
            JiraTaskActivity.objects.create(
                task_id=f"T{number}", employee=employee, activity_date=date(2026, 12, 14), task_title="Work",
                project_name="Portal", project_code="PR001", has_activity=True, logged_hours=Decimal(hours),
            )
        for reference, people in (("M1", (self.e1, self.e2)), ("M2", (self.e1,))):
            for employee in people:
                CalendarMeeting.objects.create(
                    meeting_id=reference, employee=employee, meeting_date=date(2026, 12, 15),
                    start_time="09:00", end_time="10:00", activity_name="Review", project_name="Portal",
                    project_code="PR001", response_status="accepted",
                )
        groups = [
            group([commit(f"c{n}") for n in range(5)] + [commit("c0")]),
            group([suite_run("t1", employee="E02", passed=44, failed=4),
                   suite_run("t2", employee="E02", passed=48, failed=4)], kind="tests", name="CI"),
        ]
        for attempt in range(2):  # Collecting again must not change any figure.
            self.collect(groups=groups)
            figures = progress_figures(self.portal)
            with self.subTest(attempt=attempt):
                self.assertEqual(figures["tasks"]["completion"], Decimal("60.0"))
                self.assertEqual([row[2] for row in figures["tasks"]["by_status"]], [1, 3, 6])
                self.assertEqual(figures["activity"], {
                    "commits": 5, "worklogs": 4, "logged_hours": Decimal("11.50"), "without_hours": 0,
                    "meetings": 2, "test_runs": 2,
                })
                self.assertEqual(figures["tests"], {
                    "passed": 92, "failed": 8, "executed": 100, "pass_rate": Decimal("92.0"),
                })
                self.assertEqual(figures["assigned_count"], 2)
                # The shared meeting counts for both people but is one meeting for the project.
                meetings = {row["employee"].employee_id: row["counts"]["meetings"] for row in figures["team"]}
                self.assertEqual(meetings, {"E01": 2, "E02": 1})

    def test_sample_figures(self):
        """AC02: the figures in the sample data workbook."""
        self.collect()
        portal, analytics = progress_figures(self.portal), progress_figures(self.analytics)
        self.assertEqual(portal["activity"], {
            "commits": 5, "worklogs": 5, "logged_hours": Decimal("15.50"), "without_hours": 2,
            "meetings": 5, "test_runs": 0,
        })
        self.assertEqual(analytics["tests"], {
            "passed": 38, "failed": 2, "executed": 40, "pass_rate": Decimal("95.0"),
        })
        self.assertEqual(progress_figures(self.mobile)["activity"]["without_hours"], 1)
        self.assertEqual(progress_figures(self.internal)["activity"]["meetings"], 1)

    def test_empty_project(self):
        figures = progress_figures(self.portal)
        self.assertIsNone(figures["tasks"]["completion"])
        self.assertIsNone(figures["tests"]["pass_rate"])
        self.assertEqual((figures["recent"], figures["latest"]), ([], None))
        self.assertEqual(figures["activity"]["logged_hours"], Decimal("0.00"))

    def test_commits_meetings_and_tests_never_add_hours(self):
        """A commit for JT01 adds nothing to the hours already logged on JT01."""
        self.collect()
        self.assertTrue(ProjectActivity.objects.filter(task_key="JT01").exists())
        logged = sum(JiraTaskActivity.objects.filter(
            project_name="Portal", logged_hours__gt=0,
        ).values_list("logged_hours", flat=True))
        self.assertEqual(progress_figures(self.portal)["activity"]["logged_hours"], logged)

    def test_activity_does_not_change_task_completion(self):
        self.add_tasks(self.portal, done=1, to_do=1)
        self.collect()
        self.assertEqual(progress_figures(self.portal)["tasks"]["completion"], Decimal("50.0"))

    def test_page_follows_corrections_in_the_pb02_record(self):
        """One source: no old copy of a meeting or worklog can remain."""
        self.collect()
        JiraTaskActivity.objects.filter(task_id="JT03").update(logged_hours=Decimal("2.50"))
        JiraTaskActivity.objects.filter(task_id="JT04").update(logged_hours=None)  # No activity either.
        CalendarMeeting.objects.filter(meeting_id="MT04").update(response_status="cancelled")
        activity = progress_figures(self.portal)["activity"]
        self.assertEqual((activity["worklogs"], activity["logged_hours"], activity["meetings"]),
                         (4, Decimal("8.00"), 4))

    def test_recent_activity_is_newest_first_in_local_time(self):
        self.collect(groups=[group([
            commit("late", time="2026-12-14T20:00:00+00:00"),  # 15 December, 01:30 in Sri Lanka.
            commit("early", time="2026-12-15T01:00:00+05:30"),
        ])])
        recent = progress_figures(self.portal)["recent"]
        self.assertEqual([row.source_id for row in recent[:2]], ["late", "early"])
        self.assertEqual((recent[0].day, str(recent[0].clock)), (date(2026, 12, 15), "01:30:00"))
        self.assertEqual(len(recent), 10)
        moments = [(row.day, row.clock is not None, row.clock) for row in recent]
        self.assertEqual([m[0] for m in moments], sorted((m[0] for m in moments), reverse=True))

    def test_former_members_stay_in_the_team_table(self):
        """D-03"""
        self.collect()
        self.portal.assignments.update(is_active=False)
        figures = progress_figures(self.portal)
        self.assertEqual((figures["assigned_count"], len(figures["team"])), (0, 1))
        self.portal.assignments.all().delete()  # Possible in Django admin.
        figures = progress_figures(self.portal)
        self.assertEqual(figures["team"][0]["role"], "No longer on the team")
        self.assertEqual(figures["activity"]["commits"], 5)

    def test_number_of_queries_does_not_grow(self):
        """NFR-04"""
        self.collect(groups=[group([commit("one")])])
        with CaptureQueriesContext(connection) as small:
            self.client.get(url())
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=4)
        self.collect(groups=[group([commit(f"e1-{n}") for n in range(40)]
                                   + [commit(f"e2-{n}", employee="E02") for n in range(40)])])
        with CaptureQueriesContext(connection) as large:
            self.client.get(url())
        self.assertEqual(len(large), len(small))
        self.assertLessEqual(len(large), 20)


@patch("django.utils.timezone.now", return_value=NOW)
class CorrectedNameTests(ProgressCase):
    """C1: the page compares project names the way collection and PB-11 do (BR-08, AC-02).

    A correction that only changes capitals, also of accented letters, still belongs to the
    project. A correction to another name or another project ID does not.
    """

    def projects(self):
        return Project.objects.get(pk=self.portal.pk)

    def named(self, name):
        """Rename PR001 and every PB-02 record of it, collect, and return what the page shows."""
        Project.objects.filter(pk=self.portal.pk).update(name=name)
        CalendarMeeting.objects.filter(project_code="PR001").update(project_name=name)
        JiraTaskActivity.objects.filter(project_code="PR001").update(project_name=name)
        self.collect(self.projects())
        return self.shown()

    def shown(self):
        figures = progress_figures(self.projects())
        activity = figures["activity"]
        return (activity["worklogs"], activity["logged_hours"], activity["meetings"], len(figures["recent"]))

    def correct(self, name, code="PR001"):
        CalendarMeeting.objects.filter(project_code="PR001").update(project_name=name, project_code=code)
        JiraTaskActivity.objects.filter(project_code="PR001").update(project_name=name, project_code=code)

    def test_a_correction_of_capitals_keeps_worklogs_and_meetings(self, _now):
        for old, new in (
            ("Portal", "PORTAL"), ("Café", "CAFÉ"), ("CAFÉ", "café"), ("Straße", "STRASSE"),
            ("Portal", " portal "),
        ):
            with self.subTest(old=old, new=new):
                before = self.named(old)
                self.assertGreater(before[0], 0)
                self.assertGreater(before[2], 0)
                self.correct(new)
                self.assertEqual(self.shown(), before)

    def test_a_correction_to_another_name_hides_worklogs_and_meetings(self, _now):
        for old, new in (
            ("Portal", "Mobile"), ("Portal", "Portals"), ("Café", "Cafe"), ("Café", "Café Two"),
        ):
            with self.subTest(old=old, new=new):
                self.assertGreater(self.named(old)[0], 0)
                self.correct(new)
                self.assertEqual(self.shown()[:3], (0, Decimal("0.00"), 0))

    def check_other_project_id(self, name):
        self.assertGreater(self.named(name)[0], 0)
        self.correct(name.upper(), code="PR002")  # Same wording, other project.
        self.assertEqual(self.shown()[:3], (0, Decimal("0.00"), 0))

    def test_a_correction_to_another_project_id_hides_worklogs_and_meetings(self, _now):
        self.check_other_project_id("Portal")

    def test_a_correction_to_another_project_id_hides_accented_names_too(self, _now):
        self.check_other_project_id("Café")

    def test_a_moved_record_does_not_appear_in_the_other_project(self, _now):
        self.collect()
        other_before = progress_figures(self.mobile)
        self.named("Café")
        self.correct("Mobile", code="PR002")
        self.assertEqual(self.shown()[:3], (0, Decimal("0.00"), 0))
        other_after = progress_figures(self.mobile)
        for key in ("activity", "tests", "tasks"):
            self.assertEqual(other_after[key], other_before[key])

    def test_other_figures_do_not_change(self, _now):
        self.add_tasks(self.portal, done=2, to_do=1)
        self.portal.environments.create(
            environment_type="tests", name="Portal test runs", url="https://ci.example.com/portal",
        )
        self.collect(groups=[
            group([commit("c1")]),
            group([suite_run("t1", passed=9, failed=1)], kind="tests", name="Portal test runs"),
        ])
        self.named("Café")
        before = progress_figures(self.projects())
        self.correct("CAFÉ")
        after = progress_figures(self.projects())
        for key in ("tasks", "tests", "assigned_count"):
            self.assertEqual(after[key], before[key])
        self.assertEqual(after["activity"], before["activity"])
        self.assertEqual([row.pk for row in after["recent"]], [row.pk for row in before["recent"]])

    def test_the_page_follows_the_same_rule(self, _now):
        self.named("Café")
        self.correct("CAFÉ")
        page = self.client.get(url())
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["activity"]["worklogs"], 5)

    def test_extra_queries_do_not_grow_with_the_records(self, _now):
        self.named("Café")
        with CaptureQueriesContext(connection) as small:
            progress_figures(self.projects())
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=4)
        self.collect(groups=[group([commit(f"e1-{n}") for n in range(40)])])
        with CaptureQueriesContext(connection) as large:
            progress_figures(self.projects())
        self.assertEqual(len(large), len(small))


class ProgressPageTests(ProgressCase):
    def test_delayed_starts_after_the_local_end_date(self):
        """AC03: the whole end date is available, including its last second."""
        midnight = NOW.replace(hour=0)
        self.portal.end_date = midnight.date() - timedelta(days=1)
        self.portal.save()
        instant = midnight.astimezone(UTC)
        with patch("django.utils.timezone.now", return_value=instant - timedelta(seconds=1)):
            self.assertNotContains(self.client.get(url()), "Delayed")
        with patch("django.utils.timezone.now", return_value=instant):
            self.assertContains(self.client.get(url()), "Delayed", count=1)
            for end_date in (None, midnight.date(), midnight.date() + timedelta(days=1)):
                with self.subTest(end_date=end_date):
                    self.portal.end_date = end_date
                    self.portal.save()
                    self.assertNotContains(self.client.get(url()), "Delayed")

    @patch("django.utils.timezone.now", return_value=NOW)
    def test_delayed_uses_project_status_and_preserves_it(self, _now):
        """AC03: finishing tasks does not automatically complete the project."""
        self.add_tasks(self.portal, done=1)
        self.portal.end_date = NOW.date() - timedelta(days=1)
        for status in ProjectStatus:
            with self.subTest(status=status):
                self.portal.status = status
                self.portal.save()
                page = self.client.get(url())
                self.assertContains(page, f'<span class="badge {status}">{status.label}</span>', html=True)
                self.assertContains(page, "100%")
                if status == ProjectStatus.COMPLETED:
                    self.assertNotContains(page, "Delayed")
                else:
                    self.assertContains(page, "Delayed", count=1)
                self.portal.refresh_from_db()
                self.assertEqual(self.portal.status, status)

    @patch("django.utils.timezone.now", return_value=NOW)
    def test_delayed_is_also_shown_in_the_project_list_and_on_the_project_page(self, _now):
        """AC03: a manager finds late projects without opening the progress of each one."""
        pages = (reverse("portal:projects"), reverse("portal:project_detail", args=["PR001"]))
        for days, status, count in ((1, "active", 1), (1, "on_hold", 1), (0, "active", 0), (1, "completed", 0)):
            self.portal.end_date, self.portal.status = NOW.date() - timedelta(days=days), status
            self.portal.save()
            for page in pages:
                with self.subTest(page=page, days=days, status=status):
                    self.assertContains(self.client.get(page), "Delayed", count=count)

    @patch("django.utils.timezone.now", return_value=NOW)
    def test_delayed_is_not_shown_to_employees(self, _now):
        """BR-17: the employee pages stay as they were."""
        self.portal.end_date = NOW.date() - timedelta(days=1)
        self.portal.save()
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:my_projects"))
        self.assertContains(page, "Portal")
        self.assertNotContains(page, "Delayed")

    def test_success_with_no_visible_activity_is_not_an_uncollected_project(self):
        self.collect(self.internal)
        CalendarMeeting.objects.filter(project_code="PR004").update(response_status="cancelled")
        page = self.client.get(url(code="PR004"))
        self.assertContains(page, "Last successful collection:")
        self.assertContains(page, "No activity currently matches this project.")
        self.assertNotContains(page, "No activity has been collected yet.")

    def test_page_shows_every_section(self):
        """AC02"""
        self.add_tasks(self.portal, done=2, in_progress=1)
        self.portal.client, self.portal.project_type = "Example Ltd", "Web application"
        self.portal.estimated_hours = Decimal("120.50")
        self.portal.save()
        self.collect()
        page = self.client.get(url())
        for text in (
            "PR001", "Portal", "Example Ltd", "Web application", "120.50", "1 Dec 2026", "31 Mar 2027", "Active",
            "<strong>66.7%</strong> complete. 2 of 3 tasks done.", "To do", "In progress", "Done",
            "Commits", "Jira worklogs", "15.50 h", "Meetings", "Test runs", "No test runs yet.",
            "Ravi Perera", "E01", "Developer", "5 (15.50 h)", "Add navigation tests", "15 Dec 2026, 11:30",
            "d5e60b4 for JT03", "Last successful collection:", "started by the command", "Collect activity",
            "Back to project", "They are not timesheet hours", "2 more Jira records without logged hours.",
        ):
            with self.subTest(text=text):
                self.assertContains(page, text)

    def test_page_without_tasks_says_where_tasks_come_from(self):
        """AC01: tasks come from Load Jira tasks on the project page, not from a collection."""
        self.collect()
        page = self.client.get(url())
        self.assertContains(page, "No tasks yet.")
        self.assertContains(page, "Collecting activity does not add tasks.")
        self.assertContains(page, f'{reverse("portal:project_detail", args=["PR001"])}#tasks')
        self.client.post(reverse("portal:project_load_jira", args=["PR001"]))
        page = self.client.get(url())
        self.assertContains(page, "0 of 7 tasks done.")
        self.assertNotContains(page, "Load Jira tasks")
        # A completed project has no task controls, so the page does not suggest any.
        self.complete(self.mobile)
        page = self.client.get(url(code="PR002"))
        self.assertContains(page, "No tasks yet.")
        self.assertNotContains(page, "Load Jira tasks")

    def test_page_is_reached_from_the_project_page(self):
        page = self.client.get(url("project_detail"))
        self.assertContains(page, f'href="{url()}"')
        self.assertContains(page, "View progress")
        self.assertContains(self.client.get(url()), f'href="{url("project_detail")}"')
        self.assertContains(self.client.get(url()), 'aria-current="page"', count=1)

    def test_empty_states(self):
        page = self.client.get(url())
        for text in ("No tasks yet.", "No test runs yet.", "No activity has been collected yet.",
                     "Activity has not been collected for this project yet.", "None yet"):
            self.assertContains(page, text)
        self.internal.environments.all().delete()
        self.internal.assignments.all().delete()
        page = self.client.get(url(code="PR004"))
        self.assertContains(page, "so there is nothing to collect")
        self.assertContains(page, "No team members yet.")

    def test_viewing_never_changes_data(self):
        """D-02: opening the page is not a collection."""
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get(url()).status_code, 200)
        for query in queries.captured_queries:
            self.assertRegex(query["sql"], r"^(SELECT|SAVEPOINT|RELEASE)")
        self.assertFalse(CollectionRun.objects.exists() or ProjectActivity.objects.exists())

    def test_source_text_is_escaped(self):
        """NFR-01"""
        self.collect(groups=[group([commit(summary="<script>alert(1)</script>", task="<b>x</b>")])])
        page = self.client.get(url())
        self.assertNotContains(page, "<script>alert(1)")
        self.assertNotContains(page, "<b>x</b>")
        self.assertContains(page, "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_completed_project_is_read_only_but_visible(self):
        self.collect()
        with patch("portal.activities.SAMPLE_FILE", Path("missing.json")), \
                self.assertLogs("portal.activities", "WARNING"), self.assertRaises(SampleFileError):
            collect_activities()
        self.assertContains(self.client.get(url()), "The latest collection failed on")
        self.complete(self.portal)
        page = self.client.get(url())
        self.assertContains(page, "Completed projects are read-only, so nothing new is collected.")
        self.assertContains(page, "15.50 h")
        self.assertNotContains(page, "Collect activity")
        self.assertNotContains(page, "The latest collection failed on")  # Nothing can be collected again.


class CollectButtonTests(ProgressCase):
    def test_unexpected_error_rolls_back_and_shows_a_safe_warning(self):
        with patch("portal.activities.save_new_activity", side_effect=RuntimeError("private detail")), \
                self.assertLogs("portal", "WARNING"):
            page = self.post()
        self.assertContains(page, "Activity was not collected.")
        self.assertNotContains(page, "private detail")
        self.assertNotContains(page, "figures below are from earlier collections")
        self.assertEqual(CollectionRun.objects.get().outcome, RunOutcome.FAILED)

    def post(self, code="PR001"):
        with patch("portal.activities.timezone.now", return_value=NOW + timedelta(minutes=5)):
            return self.client.post(url("project_collect", code), follow=True)

    def setUp(self):
        super().setUp()
        # The projects must exist before the fixed run time used in these tests.
        type(self.portal).objects.update(created_at=NOW - timedelta(days=20))

    def test_button_collects_only_this_project(self):
        page = self.post()
        self.assertRedirects(page, url())
        self.assertContains(page, "17 new activities collected. 1 already collected. "
                                  "Left out: 3 invalid, 5 unmatched, 5 skipped.")
        self.assertContains(page, "19 Dec 2026 at 12:05")
        self.assertContains(page, "started by you")
        self.assertEqual(set(ProjectActivity.objects.values_list("environment__project__project_id", flat=True)), {"PR001"})
        run = CollectionRun.objects.get()
        self.assertEqual((run.trigger, run.started_by, run.project), ("manager", self.m1.user, self.portal))
        self.assertContains(self.post(), "No new activity found. 18 already collected.")
        self.assertEqual(ProjectActivity.objects.count(), 17)

    def test_completed_project_is_refused(self):
        self.complete(self.portal)
        self.assertContains(self.post(), "Completed projects are read-only.")
        self.assertFalse(CollectionRun.objects.exists())

    def test_project_changed_while_the_collection_waits(self):
        """Completed: the read-only message. Other manager or inactive account: access denied."""
        projects, users = type(self.mobile).objects, type(self.m1.user).objects

        def post_while(code, change):
            def read():
                change()
                return []
            with patch("portal.activities.read_sample_file", side_effect=read):
                return self.post(code)

        page = post_while("PR001", lambda: self.complete(self.portal))
        self.assertRedirects(page, url())
        self.assertContains(page, "Completed projects are read-only.")
        page = post_while("PR002", lambda: projects.filter(pk=self.mobile.pk).update(manager=self.m2))
        self.assertContains(page, "Access denied", status_code=403)
        page = post_while("PR004", lambda: users.filter(pk=self.m1.user.pk).update(is_active=False))
        self.assertContains(page, "Access denied", status_code=403)
        self.assertFalse(CollectionRun.objects.exists() or ProjectActivity.objects.exists())

    def test_failure_is_shown_without_details(self):
        self.post()
        before = list(ProjectActivity.objects.values())
        cases = (
            (patch("portal.activities.SAMPLE_FILE", Path("C:/private/missing.json")),
             "The sample activity file is missing or not readable."),
            (patch("portal.activities.write_lock", side_effect=OperationalError("database is locked")),
             "The database was busy. Nothing was saved."),
        )
        for problem, message in cases:
            with self.subTest(message=message), problem, self.assertLogs("portal.activities", "WARNING"):
                page = self.post()
                self.assertContains(page, f"Activity was not collected. {message}")
                self.assertContains(page, "The latest collection failed on")
                self.assertContains(page, "Last successful collection:")
                self.assertNotContains(page, "missing.json")
        self.assertEqual(list(ProjectActivity.objects.values()), before)
        self.assertEqual(CollectionRun.objects.filter(outcome=RunOutcome.FAILED).count(), 2)


class AccessTests(ProgressCase):
    """The ten access checks in the development brief."""

    def test_managers_open_only_their_own_projects(self):
        """AC02: M01 own project, M01 to M02, M02 to M01, and an unknown project."""
        self.collect()
        self.assertEqual(self.client.get(url()).status_code, 200)
        other, unknown = self.client.get(url(code="PR003")), self.client.get(url(code="PR999"))
        self.assertEqual((other.status_code, unknown.status_code), (403, 403))
        # Both answers are the same page, so an ID cannot be tested for existence.
        self.assertEqual(without_token(other), without_token(unknown))
        self.assertNotContains(other, "Analytics", status_code=403)
        self.client.force_login(self.m2.user)
        self.assertEqual(self.client.get(url()).status_code, 403)
        self.assertEqual(self.client.get(url(code="PR003")).status_code, 200)

    def test_employee_and_signed_out_users(self):
        for target in (url(), url("project_collect")):
            for method in ("get", "post"):
                with self.subTest(target=target, method=method):
                    self.client.force_login(self.e1.user)
                    self.assertEqual(getattr(self.client, method)(target).status_code, 403)
                    self.client.logout()
                    self.assertRedirects(getattr(self.client, method)(target), reverse("portal:sign_in"))
        self.assertFalse(CollectionRun.objects.exists())

    def test_unauthorised_collection_saves_nothing(self):
        for code in ("PR003", "PR999"):
            self.assertEqual(self.client.post(url("project_collect", code)).status_code, 403)
        self.assertFalse(CollectionRun.objects.exists() or ProjectActivity.objects.exists())

    def test_methods_and_csrf(self):
        """NFR-01"""
        self.assertEqual(self.client.post(url()).status_code, 405)
        self.assertEqual(self.client.get(url("project_collect")).status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.m1.user)
        self.assertEqual(strict.post(url("project_collect")).status_code, 403)
        self.assertFalse(CollectionRun.objects.exists())
        self.assertIn("no-store", self.client.get(url())["Cache-Control"])

    def test_employee_pages_have_no_link_to_progress(self):
        self.client.force_login(self.e1.user)
        for name in ("employee", "my_projects", "my_timesheet"):
            self.assertNotContains(self.client.get(reverse(f"portal:{name}")), "progress/")


class PrivacyTests(ProgressCase):
    """AC03: a manager never sees a draft through this page."""

    def test_page_reads_no_timesheet_table(self):
        self.collect()
        private = [model._meta.db_table for model in (Timesheet, TimesheetSuggestion, ManualTimesheetEntry)]
        with CaptureQueriesContext(connection) as queries:
            self.client.get(url())
        for query in queries.captured_queries:
            self.assertFalse([table for table in private if table in query["sql"]], query["sql"])

    def test_draft_changes_do_not_change_the_page(self):
        self.collect()
        before = without_token(self.client.get(url()))
        employee = Client()
        employee.force_login(self.e1.user)
        employee.post(reverse("portal:my_timesheet"), {"date": "2026-12-07"})
        sheet = Timesheet.objects.get(employee=self.e1, week_start=date(2026, 12, 7))
        ManualTimesheetEntry(timesheet=sheet, activity_date=date(2026, 12, 8), project_name="Secret draft work",
                             hours=Decimal("7.77"), save_id="0" * 32).save()
        after = without_token(self.client.get(url()))
        self.assertEqual(after, before)
        self.assertNotIn("Secret draft work", after)
        self.assertEqual(self.client.get(reverse("portal:timesheet_detail", args=[sheet.timesheet_id])).status_code, 403)

    def test_collection_leaves_projects_and_pb11_records_alone(self):
        before = snapshot()
        self.collect()
        self.assertEqual(snapshot(), before)
