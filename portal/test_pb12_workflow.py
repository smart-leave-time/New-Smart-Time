"""PB-12 inside the whole workflow: PB-11 setup, collection, progress, PB-02 to PB-04 timesheet."""

import json
from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from .entries import source_version
from .models import (
    CalendarMeeting, CollectionRun, JiraTaskActivity, Project, ProjectActivity, Timesheet,
    TimesheetSuggestion,
)
from .test_pb11_models import ProjectCase
from .test_pb12_collection import commit, group, suite_run

MONDAY = "2026-12-07"


class WholeWorkflowTests(ProjectCase):
    def setUp(self):
        self.manager, self.employee = Client(), Client()
        self.manager.force_login(self.m1.user)
        self.employee.force_login(self.e1.user)

    # Each step below uses the same pages and command as a person or the schedule would.

    def create_project(self):
        self.manager.post(reverse("portal:project_create"), {
            "project_id": "PR500", "client": "Example Ltd", "project_type": "Web application",
            "estimated_hours": "80", "name": "Payments", "description": "", "start_date": "2026-12-01",
            "end_date": "", "status": "active",
        })
        for kind, name in (("github", "payments repository"), ("jira", "Payments board"),
                           ("calendar", "Payments calendar"), ("tests", "Payments test runs")):
            self.add("environment", {"environment_type": kind, "name": name, "url": f"https://{kind}.example.com/pay"})
        for employee, role in ((self.e1, "Developer"), (self.e2, "QA")):
            self.add("member", {"employee": employee.pk, "role": role, "planned_hours": "5", "is_active": "on"})
        for number, status in enumerate(["done"] * 6 + ["in_progress"] * 3 + ["to_do"]):
            self.add("task", {"task_key": f"PAY-{number}", "title": f"Step {number}", "status": status,
                              "assignee": self.e1.pk})
        return Project.objects.get(project_id="PR500")

    def add(self, section, values):
        response = self.manager.post(
            reverse(f"portal:project_{section}", args=["PR500"]),
            {f"{section}-{field}": value for field, value in values.items()},
        )
        self.assertEqual(response.status_code, 302, response.context and response.context.get(f"{section}_form"))

    def simulate_work(self):
        """What the connected tools hold after the employees worked: one day, 9 December."""
        day = date(2026, 12, 9)
        JiraTaskActivity.objects.create(
            task_id="PAY-1", employee=self.e1, activity_date=day, task_title="Build payment form",
            project_name="Payments", project_code="PR500", has_activity=True, logged_hours=Decimal("3.50"),
        )
        for reference, start, end in (("PM1", "14:00", "15:30"), ("PM2", "16:00", "17:00"), ("PM3", "16:30", "17:30")):
            CalendarMeeting.objects.create(
                meeting_id=reference, employee=self.e1, meeting_date=day, start_time=start, end_time=end,
                activity_name=f"Meeting {reference}", project_name="Payments", project_code="PR500",
                response_status="accepted",
            )
        return [
            group([commit("pay1", time="2026-12-09T12:00:00+05:30", task="PAY-1"),
                   commit("pay2", time="2026-12-09T13:00:00+05:30", task="PAY-1")],
                  project="PR500", name="payments repository"),
            group([suite_run("run1", employee="E02", passed=92, failed=8)],
                  project="PR500", kind="tests", name="Payments test runs"),
        ]

    def scheduled_collection(self, groups):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.json"
            path.write_text(json.dumps({"environments": groups}), encoding="utf-8")
            with patch("portal.activities.SAMPLE_FILE", path):
                call_command("collect_project_activities", "--scheduled", stdout=StringIO())

    def load_week(self):
        self.employee.post(reverse("portal:my_timesheet"), {"date": MONDAY})
        return Timesheet.objects.get(employee=self.e1, week_start=MONDAY)

    def test_complete_scenario(self):
        project = self.create_project()
        groups = self.simulate_work()
        self.assertContains(self.employee.get(reverse("portal:my_projects")), "Payments")
        self.scheduled_collection(groups)

        # The manager sees real progress, without any timesheet being involved.
        progress = reverse("portal:project_progress", args=["PR500"])
        page = self.manager.get(progress)
        self.assertEqual(page.context["tasks"]["completion"], Decimal("60.0"))
        self.assertEqual(page.context["activity"], {
            "commits": 2, "worklogs": 1, "logged_hours": Decimal("3.50"), "without_hours": 0,
            "meetings": 3, "test_runs": 1,
        })
        self.assertEqual(page.context["tests"]["pass_rate"], Decimal("92.0"))
        self.assertEqual(page.context["last_success"].trigger, "scheduled")

        # The same meeting and Jira records become PB-02 suggestions. Commits and tests do not.
        sheet = self.load_week()
        rows = {row.source_reference_id: row for row in sheet.suggestions.filter(project_name="Payments")}
        self.assertEqual(
            {key: (row.source_type, row.suggested_hours, row.warning_message) for key, row in rows.items()}, {
                "PAY-1": ("jira", Decimal("3.50"), ""), "PM1": ("calendar", Decimal("1.50"), ""),
                "PM2": ("calendar", None, "Overlap"), "PM3": ("calendar", None, "Overlap"),
            })
        linked = ProjectActivity.objects.filter(environment__project=project, employee=self.e1)
        self.assertEqual(
            set(linked.exclude(meeting=None).values_list("meeting__meeting_id", flat=True))
            | set(linked.exclude(jira_work=None).values_list("jira_work__task_id", flat=True)), set(rows),
        )
        self.assertEqual(sheet.total_hours, Decimal("0.00"))  # Nothing is confirmed automatically.

        # The employee confirms two rows and rejects the rest of the week.
        for row in sheet.suggestions.all():
            action = "confirm" if row.source_reference_id in ("PAY-1", "PM1") else "reject"
            self.employee.post(reverse("portal:decision", args=[sheet.timesheet_id, row.pk]), {
                "action": action, "version": source_version(row),
            })
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, Decimal("5.00"))

        # The draft stays private. The progress page has not changed.
        detail = reverse("portal:timesheet_detail", args=[sheet.timesheet_id])
        self.assertEqual(self.manager.get(detail).status_code, 403)
        self.assertNotContains(self.manager.get(reverse("portal:manager")), sheet.timesheet_id)
        draft_page = self.manager.get(progress)
        self.assertNotContains(draft_page, sheet.timesheet_id)
        for name in ("tasks", "activity", "tests"):
            self.assertEqual(draft_page.context[name], page.context[name])

        # Collecting again changes neither the figures nor the confirmed hours.
        self.scheduled_collection(groups)
        self.assert_unchanged(sheet, "5.00", page, progress)

        # PB-04: the employee sends the week and the manager can open it.
        send = reverse("portal:send_week", args=[sheet.timesheet_id])
        self.employee.post(send, {"version": self.employee.get(send).context["version"]})
        self.assertContains(self.manager.get(detail), "5.00")
        self.assertContains(self.manager.get(reverse("portal:manager")), sheet.timesheet_id)

        # A submitted week is not touched by later collections or by the manager's button.
        before = list(Timesheet.objects.filter(pk=sheet.pk).values())
        rows_before = list(TimesheetSuggestion.objects.order_by("pk").values())
        self.scheduled_collection(groups)
        self.manager.post(reverse("portal:project_collect", args=["PR500"]))
        self.assertEqual(list(Timesheet.objects.filter(pk=sheet.pk).values()), before)
        self.assertEqual(list(TimesheetSuggestion.objects.order_by("pk").values()), rows_before)
        self.assert_unchanged(sheet, "5.00", page, progress)
        out = StringIO()
        call_command("check_records", stdout=out)
        self.assertIn("No differences found.", out.getvalue())

    def assert_unchanged(self, sheet, hours, page, progress):
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, Decimal(hours))
        self.assertEqual(self.manager.get(progress).context["activity"], page.context["activity"])

    def test_timesheet_never_waits_for_collection_or_the_manager(self):
        """Suggestions are the same before and after collection, and with no collection at all."""
        self.create_project()
        groups = self.simulate_work()

        def rows():
            return list(self.load_week().suggestions.order_by("pk").values())

        before = rows()
        self.assertTrue(before)
        self.assertFalse(CollectionRun.objects.exists())
        self.scheduled_collection(groups)
        self.assertEqual(rows(), before)

    def test_load_jira_tasks_still_works_and_keeps_manager_decisions(self):
        """PB-11: collection creates no tasks and changes no task status."""
        project = self.create_project()
        self.scheduled_collection(self.simulate_work())
        self.assertEqual(project.tasks.count(), 10)
        self.manager.post(reverse("portal:project_load_jira", args=["PR500"]))
        self.assertEqual(project.tasks.count(), 10)  # PAY-1 exists already and stays Done.
        self.assertEqual(project.tasks.get(task_key="PAY-1").status, "done")

    def test_rename_message_speaks_only_about_load_jira_tasks(self):
        """PB-12 finds work by the project ID, so a rename stops only Load Jira tasks."""
        page = self.manager.post(reverse("portal:project_edit", args=["PR001"]), {
            "name": "Portal V2", "description": "", "start_date": "2026-12-01", "end_date": "", "status": "active",
        }, follow=True)
        self.assertContains(page, "Load Jira tasks finds tasks by project name.")
        self.assertContains(page, "The progress page uses the project ID instead.")
        self.assertNotContains(page, "Calendar and Jira activity is matched by project name")
