from datetime import date
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from .models import SRI_LANKA, EmployeeProfile, ManagerProfile, Timesheet, TimesheetStatus


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.manager = cls.employee.manager

    def dashboard(self, user, role):
        self.client.force_login(user)
        response = self.client.get(reverse(f"portal:{role}"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "portal/workspace.html")
        self.assertContains(response, 'aria-current="page"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'action="/sign-out/"')
        return response

    def test_employee_identity_and_summary(self):
        page = self.dashboard(self.employee.user, "employee")
        for text in [
            "Welcome, Ravi Perera", "Employee &middot; E01", "My timesheets",
            "Total recorded hours", "Total timesheets", "Pending review", "Drafts",
            "8.00 hours", "All displayed weeks",
        ]:
            self.assertContains(page, text)
        self.assertEqual(page.context["summary"], {"pending_count": 1, "draft_count": 1})
        self.assertEqual(page.context["record_count"], 2)
        self.assertContains(page, '<div class="metric">', count=4)
        self.assertNotContains(page, "Maya Fernando")

    def test_manager_identity_and_summary(self):
        page = self.dashboard(self.manager.user, "manager")
        for text in [
            "Welcome, Anu Silva", "Manager &middot; M01", "Pending timesheets",
            "Hours awaiting review", "Employees awaiting review", "10.00 hours",
            "Ravi Perera", "Maya Fernando", "E01", "E02",
        ]:
            self.assertContains(page, text)
        self.assertContains(page, '<div class="metric">', count=3)
        self.assertEqual(page.context["summary"], {"employee_count": 2})
        self.assertNotContains(page, "Dev Costa")

    def test_multiple_weeks_count_one_employee_once(self):
        Timesheet.objects.create(
            employee=self.employee, timesheet_id="EXTRA", week_start=date(2026, 12, 7),
            status=TimesheetStatus.PENDING, total_hours=Decimal("1.75"),
        )
        page = self.dashboard(self.manager.user, "manager")
        self.assertEqual(page.context["record_count"], 3)
        self.assertEqual(page.context["summary"]["employee_count"], 2)
        self.assertEqual(page.context["total_hours"], Decimal("11.75"))
        self.assertContains(page, "11.75 hours")

    def test_all_status_badges_and_manager_filter(self):
        for day, status in [(16, TimesheetStatus.APPROVED), (9, TimesheetStatus.REJECTED)]:
            Timesheet.objects.create(
                employee=self.employee, timesheet_id=f"EXTRA{day}",
                week_start=date(2026, 11, day), status=status, total_hours=Decimal("2.25"),
            )
        page = self.dashboard(self.employee.user, "employee")
        for status in TimesheetStatus:
            self.assertContains(page, f'class="badge {status.value}">{status.label}</span>')
        self.assertContains(page, "12.50 hours")
        self.assertEqual(page.context["summary"], {"pending_count": 1, "draft_count": 1})
        manager_page = self.dashboard(self.manager.user, "manager")
        self.assertContains(manager_page, "10.00 hours")
        self.assertNotContains(manager_page, "EXTRA")
        self.assertEqual(manager_page.context["record_count"], 2)

    def test_empty_employee(self):
        user = get_user_model().objects.create_user("empty_employee")
        EmployeeProfile.objects.create(user=user, employee_id="E99", manager=self.manager)
        page = self.dashboard(user, "employee")
        self.assertContains(page, "You have no timesheets yet.")
        self.assertContains(page, "0.00 hours")
        self.assertEqual(page.context["summary"], {"pending_count": 0, "draft_count": 0})
        self.assertNotContains(page, "<table")

    def test_empty_manager(self):
        user = get_user_model().objects.create_user("empty_manager")
        ManagerProfile.objects.create(user=user, manager_id="M99")
        page = self.dashboard(user, "manager")
        self.assertContains(page, "No timesheets are currently awaiting review.")
        self.assertContains(page, "0.00 hours")
        self.assertEqual(page.context["summary"], {"employee_count": 0})
        self.assertNotContains(page, "<table")

    def test_detail_links_dates_and_return_navigation(self):
        sheet = Timesheet.objects.get(timesheet_id="TS01")
        url = reverse("portal:timesheet_detail", args=[sheet.timesheet_id])
        for user, role in [(self.employee.user, "employee"), (self.manager.user, "manager")]:
            page = self.dashboard(user, role)
            self.assertContains(page, f'href="{url}"')
            self.assertContains(page, "30 Nov 2026 &ndash; 6 Dec 2026")
            detail = self.client.get(url)
            self.assertContains(detail, "Ravi Perera")
            self.assertContains(detail, 'class="badge pending_review"')
            for label, timestamp in [("Created", sheet.created_at), ("Last updated", sheet.updated_at)]:
                value = date_format(timezone.localtime(timestamp, SRI_LANKA), "j M Y")
                self.assertContains(detail, f"<dt>{label}</dt><dd>{value}</dd>")
            self.assertContains(detail, 'class="back" href="/"')
            self.assertRedirects(self.client.get("/"), reverse(f"portal:{role}"))

    def test_denial_has_navigation_without_private_identity(self):
        self.client.force_login(self.manager.user)
        denied = self.client.get(reverse("portal:timesheet_detail", args=["TS04"]))
        self.assertTemplateUsed(denied, "portal/workspace.html")
        self.assertContains(denied, "Access denied.", status_code=403)
        self.assertContains(denied, 'class="back" href="/"', status_code=403)
        for text in ["TS04", "Ravi Perera", "Anu Silva", "M01", "Draft"]:
            self.assertNotContains(denied, text, status_code=403)
        self.assertRedirects(self.client.get("/"), reverse("portal:manager"))

    def test_missing_name_fallback(self):
        user = self.employee.user
        user.first_name = user.last_name = ""
        user.save()
        self.assertContains(self.dashboard(user, "employee"), "Welcome, E01")
        page = self.dashboard(self.manager.user, "manager")
        self.assertContains(page, "Name unavailable")
        self.assertNotContains(page, "None")
