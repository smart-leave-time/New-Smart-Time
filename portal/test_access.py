import re
from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .models import EmployeeProfile, ManagerProfile, Timesheet, TimesheetStatus
from .permissions import visible_timesheets

User = get_user_model()


def detail_url(code):
    return reverse("portal:timesheet_detail", args=[code])


class TimesheetAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Django loads these fictional workbook accounts into the test database.
        call_command("load_demo_data", stdout=StringIO())
        cls.ravi = EmployeeProfile.objects.get(employee_id="E01")
        cls.manager = cls.ravi.manager

    def assert_dashboard(self, role, expected, hours):
        response = self.client.get(reverse(f"portal:{role}"))
        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(
            [sheet.timesheet_id for sheet in response.context["timesheets"]], expected
        )
        self.assertEqual(response.context["record_count"], len(expected))
        self.assertEqual(response.context["total_hours"], Decimal(hours))
        self.assertContains(response, f"{hours} hours")
        for code in expected:
            self.assertContains(response, detail_url(code), count=1)
        for code in Timesheet.objects.exclude(timesheet_id__in=expected).values_list(
            "timesheet_id", flat=True
        ):
            self.assertNotContains(response, code)
        return response

    def assert_denied(self, code):
        response = self.client.get(detail_url(code))
        self.assertContains(response, "Access denied.", status_code=403)
        self.assertContains(response, "Return to dashboard", status_code=403)
        self.assertIn("no-store", response.headers["Cache-Control"])
        for private in [code, "E01", "E02", "E03", "Ravi", "Maya", "Dev", "2026"]:
            self.assertNotContains(response, private, status_code=403)
        return response

    def add_final_statuses(self):
        for code, day, status in [
            ("TS05", 16, TimesheetStatus.APPROVED),
            ("TS06", 9, TimesheetStatus.REJECTED),
        ]:
            Timesheet.objects.create(
                timesheet_id=code, employee=self.ravi, week_start=date(2026, 11, day),
                total_hours=Decimal("7.25"), status=status,
            )

    def test_employee_sees_own_pending_and_draft(self):
        self.client.force_login(self.ravi.user)
        page = self.assert_dashboard("employee", ["TS01", "TS04"], "8.00")
        self.assertContains(page, "Pending review")
        self.assertContains(page, "Draft")
        self.assertNotContains(page, "E02")
        self.assertContains(self.client.get(detail_url("TS04")), "Draft")

    def test_employee_sees_own_approved_and_rejected(self):
        self.add_final_statuses()
        self.client.force_login(self.ravi.user)
        page = self.assert_dashboard("employee", ["TS01", "TS04", "TS05", "TS06"], "22.50")
        for code, label in [("TS05", "Approved"), ("TS06", "Needs correction")]:
            self.assertContains(page, label)
            self.assertContains(self.client.get(detail_url(code)), label)

    def test_employee_cannot_open_colleague_or_other_team(self):
        self.client.force_login(self.ravi.user)
        self.assert_denied("TS02")
        self.assert_denied("TS03")

    def test_other_employees_have_separate_totals(self):
        for username, code, hours in [("E02", "TS02", "4.00"), ("E03", "TS03", "7.00")]:
            self.client.force_login(User.objects.get(username=username))
            self.assert_dashboard("employee", [code], hours)
            self.assert_denied("TS04")

    def test_manager_pending_only(self):
        self.add_final_statuses()
        self.client.force_login(self.manager.user)
        page = self.assert_dashboard("manager", ["TS01", "TS02"], "10.00")
        self.assertContains(page, "E02")
        # PB05 adds an authorized aggregate, but final-status sheet identities
        # and links must remain private under the existing pending-only rule.
        self.assertContains(page, "Approved hours: 7.25")
        for label in ["Draft", "Needs correction", "E03", "TS05", "TS06"]:
            self.assertNotContains(page, label)

    def test_manager_cannot_open_draft(self):
        self.client.force_login(self.manager.user)
        self.assert_denied("TS04")

    def test_manager_cannot_open_approved_or_rejected(self):
        self.add_final_statuses()
        self.client.force_login(self.manager.user)
        self.assert_denied("TS05")
        self.assert_denied("TS06")

    def test_manager_cannot_open_other_team(self):
        self.client.force_login(self.manager.user)
        self.assert_denied("TS03")
        self.client.force_login(User.objects.get(username="M02"))
        self.assert_dashboard("manager", ["TS03"], "7.00")
        self.assert_denied("TS01")
        self.assertContains(self.client.get(detail_url("TS03")), "Dev Costa")

    def test_permitted_detail_fields_and_cache(self):
        for user in [self.ravi.user, self.manager.user]:
            self.client.force_login(user)
            page = self.client.get(detail_url("TS01"))
            for value in [
                "TS01", "E01", "Ravi Perera", "30 Nov 2026", "6 Dec 2026",
                "6.00", "Pending review", "Return to dashboard",
            ]:
                self.assertContains(page, value)
            self.assertNotContains(page, "TS02")
            self.assertNotContains(page, "Maya")
            # The shared header can end the session. The saved sheet remains read-only.
            header, details = page.content.decode().split("</header>", 1)
            self.assertEqual(header.count("<form"), 1)
            self.assertIn(f'<form method="post" action="{reverse("portal:sign_out")}">', header)
            self.assertIn('name="csrfmiddlewaretoken"', header)
            self.assertNotIn("<form", details)
            self.assertIn("private", page.headers["Cache-Control"])
            self.assertIn("no-store", page.headers["Cache-Control"])

    def test_record_rechecked_after_reassignment_and_status_change(self):
        self.client.force_login(self.manager.user)
        url = detail_url("TS01")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.ravi.manager = ManagerProfile.objects.get(manager_id="M02")
        self.ravi.save()
        self.assert_denied("TS01")
        self.assert_dashboard("manager", ["TS02"], "4.00")
        set_fixture_status(Timesheet.objects.filter(timesheet_id="TS02"), TimesheetStatus.APPROVED)
        self.assert_denied("TS02")
        self.assert_dashboard("manager", [], "0.00")

    def test_empty_employee_and_manager(self):
        manager = ManagerProfile.objects.create(
            manager_id="M99", user=User.objects.create_user("new_manager")
        )
        employee = EmployeeProfile.objects.create(
            employee_id="E99", user=User.objects.create_user("new_employee"), manager=manager
        )
        self.client.force_login(employee.user)
        self.assertContains(self.assert_dashboard("employee", [], "0.00"), "no timesheets yet")
        self.client.force_login(manager.user)
        self.assertContains(self.assert_dashboard("manager", [], "0.00"), "No timesheets")

    def test_anonymous_and_signed_out_detail(self):
        url = detail_url("TS01")
        self.assertRedirects(self.client.get(url), "/")
        self.client.force_login(self.ravi.user)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(reverse("portal:sign_out"))
        self.assertRedirects(self.client.get(url), "/")

    def test_unknown_and_forbidden_are_indistinguishable(self):
        self.client.force_login(self.ravi.user)
        # The page now has a Sign out form (health check L1). Each response masks its CSRF
        # token differently, so compare everything else, as the PB-11 access tests do.
        token = re.compile(rb'name="csrfmiddlewaretoken" value="[^"]+"')
        forbidden, unknown = self.assert_denied("TS03").content, self.assert_denied("TS99").content
        self.assertEqual(token.sub(b"", forbidden), token.sub(b"", unknown))

    def test_invalid_profiles_get_no_data(self):
        user = User.objects.create_user("no_profile")
        self.client.force_login(user)
        self.assertFalse(visible_timesheets(user).exists())
        self.assert_denied("TS01")
        self.client.force_login(self.ravi.user)
        with patch.object(User, "managerprofile", object()):
            self.assertFalse(visible_timesheets(self.ravi.user).exists())
            self.assert_denied("TS01")
            self.assertEqual(self.client.get("/employee/").status_code, 403)

    def test_detail_is_read_only(self):
        self.client.force_login(self.ravi.user)
        response = self.client.post(detail_url("TS01"), {"total_hours": 1})
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Timesheet.objects.get(timesheet_id="TS01").total_hours, 6)
