"""PB-02 checks that cross the sample import, week view and PB-01 dashboard."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse

from .models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity,
    Timesheet, TimesheetStatus,
)
from .test_pb02_suggestions import CUTOFF, excel_date, workbook_rows


def excel_time(fraction):
    """Excel stores a time of day as a fraction of 24 hours."""
    return (datetime.min + timedelta(days=float(fraction))).time()


class TimesheetRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.clock = self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        self.client.force_login(self.employee.user)

    def load(self, day="2026-12-07"):
        response = self.client.post(self.url, {"date": day}, follow=True)
        self.assertEqual(response.status_code, 200)
        return response

    def test_import_matches_workbook_including_excluded_sources(self):
        meetings = CalendarMeeting.objects.values_list(
            "meeting_id", "employee__employee_id", "meeting_date", "start_time", "end_time",
            "activity_name", "project_name", "response_status",
        )
        self.assertCountEqual(meetings, [
            (ref, code, excel_date(day), excel_time(start), excel_time(end), name, project,
             status.lower())
            for ref, code, day, start, end, name, project, status in workbook_rows(2)
        ])
        tasks = JiraTaskActivity.objects.values_list(
            "task_id", "employee__employee_id", "activity_date", "task_title", "project_name",
            "has_activity", "logged_hours",
        )
        self.assertCountEqual(tasks, [
            (ref, code, excel_date(day), name, project, active == "Yes",
             Decimal(hours) if hours else None)
            for ref, code, day, name, project, active, hours in workbook_rows(3)
        ])
        schedules = EmployeeWorkingHours.objects.values_list(
            "employee__employee_id", "weekday", "working_hours",
        )
        self.assertCountEqual(schedules, [
            (row[0], weekday, Decimal(hours))
            for row in workbook_rows(9) if row[0].startswith("E")
            for weekday, hours in enumerate(row[1:8])
        ])

    def test_reimport_after_generation_keeps_rows_and_draft(self):
        sheet = self.load().context["sheet"]
        before = list(sheet.suggestions.order_by("pk").values())
        self.assertEqual(len(before), 9)
        call_command("load_pb02_data", stdout=StringIO())
        for selected in ("2026-12-10", "2026-12-13"):
            self.assertEqual(self.load(selected).context["sheet"].pk, sheet.pk)
            self.assertEqual(list(sheet.suggestions.order_by("pk").values()), before)
        self.assertCountEqual(
            sheet.suggestions.filter(source_reference_id="JT01").values_list("activity_date", flat=True),
            [date(2026, 12, 7), date(2026, 12, 11)],
        )

    def test_switch_weeks_and_return_preserves_dashboard_hours(self):
        dashboard = reverse("portal:employee")
        self.assertEqual(self.client.get(dashboard).context["total_hours"], 8)
        december = self.load().context["sheet"]
        earlier = self.load("2026-11-20")
        self.assertContains(earlier, "MT12")
        self.assertContains(earlier, "JT08")
        self.assertNotContains(earlier, "MT01")
        returned = self.load("2026-12-09")
        self.assertEqual(returned.context["sheet"].pk, december.pk)
        self.assertNotContains(returned, "MT12")
        self.assertNotContains(returned, "JT08")
        self.assertEqual(december.suggestions.filter(confirmation_status="unconfirmed").count(), 9)
        self.assertEqual(returned.context["sheet"].total_hours, 0)
        home = self.client.get(dashboard)
        self.assertEqual(home.context["record_count"], 4)
        self.assertEqual(home.context["total_hours"], 8)

    def test_same_id_on_the_same_day_in_calendar_and_jira(self):
        JiraTaskActivity.objects.create(
            employee=self.employee, task_id="MT01", activity_date=date(2026, 12, 7),
            task_title="Separate Jira activity", project_name="Portal", has_activity=True,
            logged_hours=2,
        )
        for _ in range(2):
            page = self.load()
            self.assertContains(page, "Calendar / MT01", count=1)
            self.assertContains(page, "Jira / MT01", count=1)
            rows = page.context["sheet"].suggestions.filter(source_reference_id="MT01")
            self.assertCountEqual(rows.values_list("source_type", "suggested_hours"), [
                ("calendar", Decimal("0.50")), ("jira", Decimal("2.00")),
            ])

    def test_later_refresh_adds_weekend_activity_without_recording_it(self):
        first = self.load()
        self.assertEqual(first.context["unconfirmed_count"], 9)
        self.clock.return_value = CUTOFF.replace(day=15)
        later = self.load()
        self.assertEqual(later.context["sheet"].pk, first.context["sheet"].pk)
        self.assertEqual(later.context["unconfirmed_count"], 11)
        self.assertEqual(later.context["suggested_total"], 17)
        self.assertEqual(later.context["required_count"], 4)
        self.assertEqual(later.context["sheet"].total_hours, 0)
        saturday, sunday = later.context["days"][5:]
        self.assertEqual(saturday["rows"][0].source_reference_id, "MT07")
        self.assertEqual((saturday["total"], saturday["capacity"], saturday["excess"]), (1, 0, 1))
        self.assertEqual(sunday["rows"][0].source_reference_id, "JT10")
        self.assertIsNone(sunday["rows"][0].suggested_hours)
        self.assertEqual((sunday["total"], sunday["excess"]), (0, 0))
        self.assertContains(later, "Over capacity by 1.00 h", count=2)

    def test_empty_week_reuses_one_draft_for_the_second_employee(self):
        employee = EmployeeProfile.objects.get(employee_id="E02")
        self.client.force_login(employee.user)
        for day in ("2026-11-23", "2026-11-29"):
            page = self.load(day)
            self.assertContains(page, "No suggestions for this week")
            self.assertNotContains(page, "TS04")
        sheet = Timesheet.objects.get(employee=employee, week_start=date(2026, 11, 23))
        self.assertEqual((sheet.status, sheet.total_hours), (TimesheetStatus.DRAFT, 0))
        self.assertFalse(sheet.suggestions.exists())
        self.assertEqual(Timesheet.objects.get(timesheet_id="TS04").total_hours, 2)

    def test_populated_week_is_private_after_logout_and_account_switch(self):
        sheet = self.load().context["sheet"]
        detail = reverse("portal:timesheet_detail", args=[sheet.timesheet_id])
        self.client.post(reverse("portal:sign_out"))
        data = {"date": "2026-12-07", "timesheet_id": sheet.timesheet_id, "employee_id": "E01"}
        self.assertRedirects(self.client.post(self.url, data), reverse("portal:sign_in"))
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        self.assertEqual(self.client.get(detail).status_code, 403)
        other = self.client.post(self.url, data, follow=True)
        self.assertContains(other, "MT09")
        self.assertNotContains(other, "MT01")
        self.assertNotContains(other, sheet.timesheet_id)
        self.client.force_login(self.employee.manager.user)
        self.assertEqual(self.client.get(detail).status_code, 403)
        self.assertEqual(self.client.post(self.url, data).status_code, 403)
        self.assertEqual(sheet.suggestions.count(), 9)

    def test_busy_database_shows_retry_message_then_reuses_the_draft(self):
        # Simulate a lock during refresh without holding a real SQLite lock.
        with patch("portal.views.sleep"), patch(
            "portal.views.refresh_suggestions", side_effect=OperationalError("database is locked"),
        ) as refresh:
            page = self.load()
        self.assertGreater(refresh.call_count, 1)
        self.assertContains(page, "The database is busy. Please try Load Week again.")
        self.assertContains(page, 'role="alert"')
        self.assertNotContains(page, "No suggestions for this week")
        sheet = Timesheet.objects.get(employee=self.employee, week_start=date(2026, 12, 7))
        self.assertFalse(sheet.suggestions.exists())
        retry = self.load()
        self.assertEqual(retry.context["sheet"].pk, sheet.pk)
        self.assertEqual(retry.context["unconfirmed_count"], 9)
        self.assertEqual(retry.context["sheet"].total_hours, 0)
