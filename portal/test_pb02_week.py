from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .models import EmployeeProfile, Timesheet, TimesheetStatus, TimesheetSuggestion
from .views import load_employee_week


class WeekSelectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.client.force_login(self.employee.user)

    def test_employee_navigation_and_private_page(self):
        dashboard = self.client.get(reverse("portal:employee"))
        self.assertContains(dashboard, f'href="{self.url}"')
        page = self.client.get(self.url)
        self.assertTemplateUsed(page, "portal/workspace.html")
        for text in ["My Timesheet", "Ravi Perera", "E01", "Sign out", "Load Week"]:
            self.assertContains(page, text)
        self.assertIn("no-store", page["Cache-Control"])

    def test_default_uses_colombo_monday_while_utc_is_sunday(self):
        instant = datetime(2026, 12, 6, 19, tzinfo=timezone.utc)
        with patch("django.utils.timezone.now", return_value=instant):
            page = self.client.get(self.url)
        self.assertEqual(page.context["week_start"], date(2026, 12, 7))
        self.assertEqual(page.context["week_end"], date(2026, 12, 13))
        self.assertContains(page, 'value="2026-12-07"')

    def test_week_boundaries(self):
        for selected, monday, sunday in [
            ("2026-12-07", date(2026, 12, 7), date(2026, 12, 13)),
            ("2026-12-13", date(2026, 12, 7), date(2026, 12, 13)),
            ("2026-12-02", date(2026, 11, 30), date(2026, 12, 6)),
            ("2027-01-01", date(2026, 12, 28), date(2027, 1, 3)),
            ("2028-02-29", date(2028, 2, 28), date(2028, 3, 5)),
        ]:
            with self.subTest(selected=selected):
                page = self.client.get(self.url, {"date": selected})
                self.assertEqual(page.context["week_start"], monday)
                self.assertEqual(page.context["week_end"], sunday)

    def test_navigation_only_previews_weeks(self):
        before = list(Timesheet.objects.order_by("pk").values())
        page = self.client.get(self.url, {"date": "2026-12-30"})
        self.assertContains(page, "No timesheet for this week")
        for monday in ("2026-12-21", "2027-01-04"):
            self.assertContains(page, f'href="?date={monday}"')
            preview = self.client.get(self.url + "?date=" + monday)
            self.assertEqual(preview.context["week_start"], date.fromisoformat(monday))
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)

    def test_invalid_or_missing_dates_do_not_write(self):
        for value in ("", "invalid", "2026-02-29", "9999-12-31"):
            for method in (self.client.get, self.client.post):
                page = method(self.url, {"date": value})
                self.assertEqual(page.status_code, 200)
                self.assertIn("date", page.context["form"].errors)
                self.assertContains(page, 'role="alert"')
        self.assertContains(self.client.post(self.url, {}), "This field is required")
        self.assertEqual(Timesheet.objects.count(), 4)

    def test_post_creates_own_zero_hour_draft_then_redirects(self):
        response = self.client.post(self.url, {"date": "2026-12-10", "employee_id": "E02"})
        self.assertRedirects(response, self.url + "?date=2026-12-07")
        sheet = Timesheet.objects.get(week_start=date(2026, 12, 7))
        self.assertEqual(sheet.employee, self.employee)
        self.assertEqual(sheet.total_hours, Decimal("0.00"))
        self.assertEqual(sheet.status, TimesheetStatus.DRAFT)
        self.assertTrue(sheet.timesheet_id)
        self.assertIsNotNone(sheet.created_at)
        self.assertIsNotNone(sheet.updated_at)
        page = self.client.get(response.url)
        for text in [sheet.timesheet_id, "Draft", "0.00", "Suggestions"]:
            self.assertContains(page, text)
        self.assertFalse(TimesheetSuggestion.objects.exists())

    def test_repeat_load_and_refresh_reuse_id(self):
        first = self.client.post(self.url, {"date": "2026-12-07"})
        original = self.client.get(first.url).context["sheet"]
        self.client.post(self.url, {"date": "2026-12-13"})
        self.assertEqual(self.client.get(first.url).context["sheet"].pk, original.pk)
        self.assertEqual(Timesheet.objects.count(), 5)
        other = self.client.post(self.url, {"date": "2026-12-14"}, follow=True)
        self.assertNotEqual(other.context["sheet"].timesheet_id, original.timesheet_id)

    def test_existing_draft_and_pending_sheet_unchanged(self):
        before = list(Timesheet.objects.order_by("pk").values())
        for day, ref, hours in [("2026-11-25", "TS04", "2.00"), ("2026-12-01", "TS01", "6.00")]:
            page = self.client.post(self.url, {"date": day}, follow=True)
            self.assertContains(page, ref)
            self.assertContains(page, hours)
            self.assertNotContains(page, "TS02")
            self.assertNotContains(page, "TS03")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)

    def test_all_non_draft_states_are_read_only(self):
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            row = Timesheet.objects.filter(timesheet_id="TS01")
            set_fixture_status(row, status)
            before = row.values().get()
            page = self.client.post(self.url, {"date": "2026-12-06"}, follow=True)
            self.assertContains(page, status.label)
            self.assertContains(page, "read-only")
            self.assertEqual(row.values().get(), before)
            self.assertEqual(Timesheet.objects.count(), 4)

    def test_employee_cannot_choose_another_owner(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        data = {"date": "2026-11-23", "employee_id": "E01", "timesheet_id": "TS04"}
        self.assertNotContains(self.client.get(self.url, data), "TS04")
        page = self.client.post(self.url, data, follow=True)
        self.assertEqual(page.context["sheet"].employee.employee_id, "E02")
        self.assertNotContains(page, "TS04")

    def test_manager_and_unprofiled_account_denied(self):
        self.client.force_login(self.employee.manager.user)
        self.assertNotContains(self.client.get(reverse("portal:manager")), self.url)
        for user in (self.employee.manager.user, get_user_model().objects.create_user("no_profile")):
            self.client.force_login(user)
            for method in (self.client.get, self.client.post):
                page = method(self.url, {"date": "2026-12-07"})
                self.assertEqual(page.status_code, 403)
                self.assertIn("no-store", page["Cache-Control"])
        self.assertEqual(Timesheet.objects.count(), 4)

    def test_logout_and_sign_in_preserve_draft(self):
        user = self.employee.user
        user.set_password("only-in-test-db")
        user.save()
        self.client.logout()
        self.client.force_login(user)
        loaded = self.client.post(self.url, {"date": "2026-12-08"}, follow=True)
        self.assertEqual(loaded.context["sheet"].status, TimesheetStatus.DRAFT)
        self.client.post(reverse("portal:sign_out"))
        self.assertRedirects(self.client.get(self.url), reverse("portal:sign_in"))
        self.client.post(reverse("portal:sign_in"), {
            "username": user.username, "password": "only-in-test-db",
        })
        reopened = self.client.get(self.url, {"date": "2026-12-07"})
        self.assertEqual(reopened.context["sheet"].pk, loaded.context["sheet"].pk)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        client.get(self.url)
        data = {"date": "2026-12-07"}
        self.assertEqual(client.post(self.url, data).status_code, 403)
        self.assertEqual(Timesheet.objects.count(), 4)
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.url, data).status_code, 302)
        self.assertEqual(Timesheet.objects.count(), 5)


class ConcurrentDraftTests(TransactionTestCase):
    def test_two_connections_load_one_draft(self):
        call_command("load_demo_data", stdout=StringIO())
        start = Barrier(2, timeout=10)

        def load():
            try:
                user = get_user_model().objects.get(username="E01")
                start.wait()
                return load_employee_week(user, date(2026, 12, 7)).pk
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(load) for _ in range(2)]
            ids = [request.result() for request in requests]
        sheet = Timesheet.objects.get(week_start=date(2026, 12, 7))
        self.assertEqual(ids, [sheet.pk, sheet.pk])
