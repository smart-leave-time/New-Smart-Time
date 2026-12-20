"""Integration checks for the employee's weekly timesheet interface."""

from decimal import Decimal
from html import unescape
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.html import strip_tags

from .test_pb05_fixtures import set_fixture_status
from .models import EmployeeProfile, EmployeeWorkingHours, Timesheet, TimesheetStatus
from .test_pb02_suggestions import CUTOFF


def page_text(response):
    return " ".join(unescape(strip_tags(response.content.decode())).split())


class TimesheetUITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.client.force_login(self.employee.user)
        self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))

    def load(self, day="2026-12-10"):
        return self.client.post(self.url, {"date": day}, follow=True)

    def test_employee_header_and_week_navigation(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        page = self.client.get(self.url)
        self.assertTemplateUsed(page, "portal/workspace.html")
        self.assertTemplateUsed(page, "portal/brand.html")
        for text in ("Maya Fernando", "Employee &middot; E02", "Dashboard", "My Timesheet",
                     'href="/"', f'href="{self.url}" aria-current="page"', 'action="/sign-out/"',
                     'for="id_date"', 'type="date"', "Load Week", 'role="status"',
                     "Previous Week", "Next Week", "7 Dec 2026 &ndash; 13 Dec 2026",
                     'href="?date=2026-11-30"', 'href="?date=2026-12-14"'):
            self.assertContains(page, text)
        self.assertRedirects(self.client.get(reverse("portal:sign_in")), reverse("portal:employee"))
        previous = self.client.get(self.url, {"date": "2026-11-30"})
        self.assertContains(previous, "TS02")
        self.assertNotContains(previous, "TS01")

    def test_summary_separates_suggestions_from_saved_hours(self):
        sheet = self.load().context["sheet"]
        sheet.total_hours = Decimal("4.25")
        sheet.save()
        page = self.load()
        self.assertTemplateUsed(page, "portal/metric.html", count=4)
        self.assertContains(page, sheet.timesheet_id)
        text = page_text(page)
        for metric in ("Unconfirmed suggestions 9", "Suggested hours 16.00 hours",
                       "Hours required 3 entries", "Recorded hours 4.25 hours"):
            self.assertIn(metric, text)
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, Decimal("4.25"))

    def test_grouped_table_and_unknown_durations(self):
        page = self.load()
        self.assertTemplateUsed(page, "portal/suggestions.html")
        self.assertContains(page, 'scope="rowgroup"', count=4)
        self.assertContains(page, 'scope="row"', count=9)
        self.assertContains(page, 'class="badge unconfirmed">Unconfirmed', count=9)
        self.assertContains(page, "Jira / JT01", count=2)
        self.assertContains(page, "Calendar / MT01")
        self.assertContains(page, ">Logged</span>", count=4)
        self.assertContains(page, ">Estimated</span>", count=2)
        self.assertContains(page, ">Hours required</span>", count=3)
        self.assertContains(page, """
            <td class="duration">
                <span aria-hidden="true">&mdash;</span><span class="visually-hidden">Hours unknown</span>
            </td>
        """, html=True, count=3)
        text = page_text(page)
        self.assertIn("Monday, 7 December 2026 3.50 known hours", text)
        self.assertIn("Tuesday, 8 December 2026 2.00 known hours", text)
        self.assertNotIn("Thursday, 10 December", text)
        for source, warning in [("Jira / JT02", "No worklog"),
                                ("Calendar / MT02", "Overlapping meetings"),
                                ("Calendar / MT03", "Overlapping meetings")]:
            self.assertIn(source, text)
            row = text.split(source, 1)[1].split("Unconfirmed", 1)[0]
            self.assertIn("—Hours unknown Hours required " + warning, row)
            self.assertNotIn("0.00", row)

    def test_daily_capacity_and_missing_schedule(self):
        page = self.load()
        self.assertIn("Wednesday, 9 December 2026 9.00 suggested hours Daily capacity 8.00 h "
                      "Over capacity by 1.00 h", page_text(page))
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=2).delete()
        page = self.client.get(self.url)
        self.assertIn("Wednesday, 9 December 2026 Schedule unavailable", page_text(page))
        self.assertNotContains(page, "Over capacity")
        self.assertContains(page, "9.00 known hours")

    def test_other_employee_totals_and_single_missing_duration(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        page = self.load()
        text = page_text(page)
        self.assertIn("Unconfirmed suggestions 3", text)
        self.assertIn("Suggested hours 5.00 hours", text)
        self.assertIn("Hours required 1 entry", text)
        self.assertIn("Friday, 11 December 2026 5.00 suggested hours Daily capacity 4.00 h", text)
        self.assertNotContains(page, "MT01")

    def test_week_preview_empty_draft_and_invalid_date(self):
        preview = self.client.get(self.url)
        self.assertContains(preview, "No timesheet for this week")
        self.assertNotContains(preview, "Recorded hours")
        page = self.load("2027-01-11")
        self.assertContains(page, "No suggestions for this week")
        self.assertContains(page, "This draft has no recorded time")
        self.assertIn("Recorded hours 0.00 hours", page_text(page))
        self.assertNotContains(page, "<table")
        saved = self.load("2026-11-23")
        self.assertNotContains(saved, "This draft has no recorded time")
        self.assertIn("Recorded hours 2.00 hours", page_text(saved))
        invalid = self.load("2026-02-29")
        for text in ('role="alert"', 'aria-invalid="true"', 'aria-describedby="id_date_error"',
                     'id="id_date_error"', "Enter a valid date"):
            self.assertContains(invalid, text)
        self.assertNotContains(invalid, "No timesheet")

    def test_non_draft_states_link_to_saved_sheet_without_row_actions(self):
        for status, message in [(TimesheetStatus.PENDING, "is waiting for manager review"),
                                (TimesheetStatus.APPROVED, "has been approved"),
                                (TimesheetStatus.REJECTED, "needs correction")]:
            with self.subTest(status=status):
                set_fixture_status(Timesheet.objects.filter(timesheet_id="TS01"), status)
                page = self.load("2026-12-01")
                self.assertContains(page, f"TS01 {message}")
                self.assertContains(page, "read-only")
                self.assertContains(page, "6.00 recorded hours")
                self.assertContains(page, 'href="/timesheets/TS01/"')
                self.assertContains(page, "<button", count=2)  # Sign out and Load Week.
                self.assertNotContains(page, "<table")
                self.assertNotContains(page, "Unconfirmed suggestions")

    def test_saved_sheet_keeps_employee_navigation_and_sign_out(self):
        url = reverse("portal:timesheet_detail", args=["TS04"])
        page = self.client.get(url)
        self.assertContains(page, 'href="/"')
        self.assertContains(page, f'href="{self.url}"')
        self.assertContains(page, "<strong>Ravi Perera</strong>")
        self.assertContains(page, "Employee &middot; E01")
        self.assertContains(page, 'action="/sign-out/"')
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.client.post(reverse("portal:sign_out"))
        self.assertRedirects(self.client.get(url), reverse("portal:sign_in"))

    def test_manager_viewing_saved_sheet_has_own_identity_and_navigation(self):
        self.client.force_login(self.employee.manager.user)
        page = self.client.get(reverse("portal:timesheet_detail", args=["TS01"]))
        self.assertContains(page, "<strong>Anu Silva</strong>")
        self.assertContains(page, "Manager &middot; M01")
        self.assertContains(page, "<dt>Employee name</dt><dd>Ravi Perera</dd>")
        self.assertContains(page, 'action="/sign-out/"')
        self.assertNotContains(page, self.url)

    def test_manager_has_no_employee_navigation_or_access(self):
        self.client.force_login(self.employee.manager.user)
        self.assertNotContains(self.client.get(reverse("portal:manager")), "My Timesheet")
        for url in (reverse("portal:employee"), self.url):
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"date": "2026-12-10"}).status_code, 403)
