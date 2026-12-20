from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity,
    Timesheet, TimesheetStatus, TimesheetSuggestion,
)
from .suggestions import refresh_suggestions

CUTOFF = datetime(2026, 12, 12, 12, tzinfo=ZoneInfo("Asia/Colombo"))


def workbook_rows(number):
    """Read inline text and cached numeric results in the supplied XLSX file."""
    with ZipFile(settings.BASE_DIR / "docs/PB02/01-Requirements/PB02-Sample-Data.xlsx") as book:
        sheet = ElementTree.fromstring(book.read(f"xl/worksheets/sheet{number}.xml"))
    for row in sheet.findall(".//{*}row"):
        if int(row.get("r")) >= 5:
            yield [cell.findtext("{*}v") or cell.findtext("{*}is/{*}t") or "" for cell in row]


def excel_date(serial):
    return date(1899, 12, 30) + timedelta(days=int(serial))


class SuggestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.client.force_login(self.employee.user)
        self.clock = self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))

    def load(self, day="2026-12-07"):
        return self.client.post(self.url, {"date": day, "employee_id": "E03"}, follow=True)

    def test_workbook_expected_excluded_and_daily_checks(self):
        days = {}
        for code, selected in [
            ("E01", "2026-11-20"), ("E01", "2026-12-07"),
            ("E02", "2026-12-07"), ("E03", "2026-12-07"),
        ]:
            self.client.force_login(EmployeeProfile.objects.get(employee_id=code).user)
            page = self.load(selected)
            self.assertEqual(page.context["sheet"].employee.employee_id, code)
            for day in page.context["days"]:
                days[code, day["date"]] = day
            if code == "E03":
                self.assertNotContains(page, "Over capacity")
                self.assertNotContains(page, "JT04")
            elif selected == "2026-12-07":
                self.assertContains(page, "Over capacity by 1.00 h", count=1)

        actual = [
            (row.timesheet.employee.employee_id, row.activity_date, row.get_source_type_display(),
             row.source_reference_id, row.activity_name, row.project_name, row.suggested_hours,
             row.get_suggestion_label_display(), row.warning_message,
             row.get_confirmation_status_display())
            for row in TimesheetSuggestion.objects.select_related("timesheet__employee")
        ]
        expected = [
            (code, excel_date(day), source, ref, name, project, Decimal(hours) if hours else None,
             label, warning, status)
            for code, day, source, ref, name, project, hours, label, warning, status in workbook_rows(4)
        ]
        self.assertEqual(len(expected), 17)
        self.assertCountEqual(actual, expected)
        for ref, code, day, reason, result in workbook_rows(5):
            self.assertFalse(TimesheetSuggestion.objects.filter(
                timesheet__employee__employee_id=code, activity_date=excel_date(day),
                source_reference_id=ref,
            ).exists(), reason)
        for code, serial, count, blanks, total, capacity, excess, warning in workbook_rows(6):
            day = days[code, excel_date(serial)]
            self.assertEqual(len(day["rows"]), int(count))
            self.assertEqual(sum(r.suggested_hours is None for r in day["rows"]), int(blanks))
            self.assertEqual(day["total"], Decimal(total))
            self.assertEqual(day["capacity"], Decimal(capacity))
            self.assertEqual(day["excess"], Decimal(excess))
            self.assertEqual(bool(day["excess"]), warning == "Over capacity")

    def test_week_totals_display_and_repeat_load(self):
        page = self.load()
        self.assertEqual(page.context["unconfirmed_count"], 9)
        self.assertEqual(page.context["required_count"], 3)
        self.assertEqual(page.context["suggested_total"], Decimal("16.00"))
        self.assertEqual(page.context["sheet"].total_hours, 0)
        for text in ("Daily stand-up", "Portal", "Calendar / MT01", "0.50", "Estimated",
                     "Jira / JT04", "Logged", "Overlap", "No worklog", "Unconfirmed"):
            self.assertContains(page, text)
        self.assertNotContains(page, "MT09")
        before = list(TimesheetSuggestion.objects.order_by("pk").values())
        self.load("2026-12-13")
        self.assertEqual(before, list(TimesheetSuggestion.objects.order_by("pk").values()))

    def test_get_never_refreshes_changed_sources(self):
        sheet = self.load().context["sheet"]
        CalendarMeeting.objects.update(response_status="cancelled")
        before = list(sheet.suggestions.order_by("pk").values())
        page = self.client.get(self.url, {"date": "2026-12-08"})
        self.assertContains(page, "MT01")
        self.assertEqual(before, list(sheet.suggestions.order_by("pk").values()))

    def test_refresh_resolves_overlap_and_removes_inactive_sources(self):
        sheet = self.load().context["sheet"]
        sheet.total_hours = Decimal("4.25")
        sheet.save()
        task = sheet.suggestions.get(source_reference_id="JT02")
        JiraTaskActivity.objects.filter(task_id="JT02").update(
            logged_hours=Decimal("2.75"), task_title="Changed", project_name="New",
        )
        JiraTaskActivity.objects.filter(task_id="JT04").update(logged_hours=0)
        CalendarMeeting.objects.filter(meeting_id="MT02").update(response_status="cancelled")
        self.load()
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, Decimal("4.25"))
        task.refresh_from_db()
        self.assertEqual((task.activity_name, task.project_name, task.suggested_hours,
                          task.suggestion_label, task.warning_message),
                         ("Changed", "New", Decimal("2.75"), "logged", ""))
        self.assertFalse(sheet.suggestions.filter(source_reference_id__in=["MT02", "JT04"]).exists())
        other = sheet.suggestions.get(source_reference_id="MT03")
        self.assertEqual((other.suggested_hours, other.warning_message), (Decimal("1.50"), ""))

    def test_invalid_interval_identifies_end_time(self):
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        for end in (time(9), time(8)):
            meeting.end_time = end
            with self.assertRaises(ValidationError) as error:
                meeting.save()
            self.assertIn("later than start time", error.exception.message_dict["end_time"][0])
        meeting.refresh_from_db()
        self.assertEqual(meeting.end_time, time(9, 30))

    def test_inactive_task_without_worklog(self):
        JiraTaskActivity.objects.filter(task_id="JT05").update(logged_hours=None)
        self.assertNotContains(self.load(), "JT05")

    def test_same_reference_and_date_for_two_employees(self):
        other = EmployeeProfile.objects.get(employee_id="E02")
        JiraTaskActivity.objects.create(
            employee=other, task_id="JT01", activity_date=date(2026, 12, 7),
            task_title="Mobile test", project_name="Mobile", has_activity=False, logged_hours=2,
        )
        first = self.load()
        self.assertNotContains(first, "Mobile test")
        self.client.force_login(other.user)
        second = self.load()
        self.assertContains(second, "Mobile test")
        self.assertNotContains(second, "Build sign-in form")
        for page, hours in [(first, 3), (second, 2)]:
            row = page.context["sheet"].suggestions.get(
                source_reference_id="JT01", activity_date=date(2026, 12, 7),
            )
            self.assertEqual(row.suggested_hours, hours)

    def test_identical_and_contained_meetings(self):
        extra = CalendarMeeting.objects.create(
            employee=self.employee, meeting_date=date(2026, 12, 7), meeting_id="Extra",
            start_time=time(9), end_time=time(9, 30), response_status="accepted",
            activity_name="Extra meeting", project_name="Portal",
        )
        for start, end in [(time(9), time(9, 30)), (time(9, 5), time(9, 20))]:
            extra.start_time, extra.end_time = start, end
            extra.save()
            rows = self.load().context["sheet"].suggestions.filter(
                activity_date=extra.meeting_date, source_type="calendar",
                suggested_hours=None, warning_message="Overlap", suggestion_label="hours_required",
            )
            self.assertCountEqual(rows.values_list("source_reference_id", flat=True), ["MT01", "Extra"])

    def test_chain_of_overlaps(self):
        CalendarMeeting.objects.create(
            employee=self.employee, meeting_date=date(2026, 12, 8), meeting_id="Extra",
            start_time=time(10, 30), end_time=time(11, 30), response_status="accepted",
            activity_name="Third", project_name="Portal",
        )
        rows = self.load().context["sheet"].suggestions
        self.assertEqual(rows.filter(warning_message="Overlap", suggested_hours=None,
                                     suggestion_label="hours_required").count(), 3)

    def test_end_boundary_rounding_and_weekend(self):
        CalendarMeeting.objects.filter(meeting_id="MT07").update(
            start_time=time(11, 40), end_time=time(12, 1),
        )
        self.assertNotContains(self.load(), "MT07")
        self.clock.return_value = datetime(2026, 12, 12, 6, 31, tzinfo=timezone.utc)
        saturday = self.load().context["days"][5]
        self.assertEqual(saturday["total"], Decimal("0.35"))
        self.assertEqual(saturday["excess"], Decimal("0.35"))
        self.assertEqual(saturday["rows"][0].source_reference_id, "MT07")

    def test_sunday_starts_in_colombo_before_utc(self):
        JiraTaskActivity.objects.filter(task_id="JT10").update(logged_hours=2)
        self.clock.return_value = datetime(2026, 12, 12, 18, 29, tzinfo=timezone.utc)
        self.assertNotContains(self.load(), "JT10")
        self.clock.return_value += timedelta(minutes=1)
        self.assertContains(self.load(), "JT10")

    def test_missing_schedule(self):
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=2).delete()
        page = self.load()
        self.assertContains(page, "Schedule unavailable")
        self.assertIsNone(page.context["days"][2]["excess"])
        self.assertEqual(page.context["days"][2]["total"], 9)

    def test_non_drafts_ignore_refresh_even_with_cached_draft(self):
        sheet = self.load().context["sheet"]
        before = list(sheet.suggestions.order_by("pk").values())
        JiraTaskActivity.objects.update(logged_hours=1)
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            set_fixture_status(Timesheet.objects.filter(pk=sheet.pk), status)
            refresh_suggestions(sheet)
            self.assertNotContains(self.load(), "JT01")
            self.assertEqual(before, list(sheet.suggestions.order_by("pk").values()))

    def test_empty_week(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        page = self.load("2026-11-23")
        self.assertContains(page, "No suggestions for this week")
        self.assertEqual(page.context["suggested_total"], 0)
        self.assertEqual(page.context["unconfirmed_count"], 0)

    def test_refresh_rolls_back_partial_writes(self):
        sheet = self.load().context["sheet"]
        CalendarMeeting.objects.update(project_name="Changed")
        JiraTaskActivity.objects.update(task_title="Updated")
        with patch.object(JiraTaskActivity.objects, "filter", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                refresh_suggestions(sheet)
        self.assertFalse(sheet.suggestions.filter(project_name="Changed").exists())


class ConcurrentSuggestionTests(TransactionTestCase):
    def tearDown(self):
        # Release source references before SQLite flushes the isolated test tables.
        TimesheetSuggestion.objects.all().delete()
        super().tearDown()

    def test_two_requests_generate_one_populated_week(self):
        self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        employee = EmployeeProfile.objects.get(employee_id="E01")
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(employee.user)
        start = Barrier(2, timeout=10)
        url = reverse("portal:my_timesheet")

        def load(client):
            try:
                start.wait()
                return client.post(url, {"date": "2026-12-07"}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(load, clients)), [302, 302])

        sheet = Timesheet.objects.get(employee=employee, week_start=date(2026, 12, 7))
        hours = list(sheet.suggestions.values_list("suggested_hours", flat=True))
        self.assertEqual(len(hours), 9)
        self.assertEqual(hours.count(None), 3)
        self.assertEqual(sum(h for h in hours if h is not None), Decimal("16.00"))
        self.assertEqual(sheet.total_hours, 0)
