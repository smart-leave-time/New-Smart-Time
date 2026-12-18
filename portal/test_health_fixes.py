"""Health check L1 (18 December 2026): the timesheet "Access denied" page keeps the menu and Sign out.

PB-01 still applies: the page shows no record details and not the viewer's name or code, and a
missing reference looks the same as a forbidden one. L2 (long references at 320 px) is a CSS-only
change, checked in Chrome at 320-1366 px rather than here.
"""
import re
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from .models import EmployeeProfile, ManagerProfile

TOKEN = re.compile(rb'name="csrfmiddlewaretoken" value="[^"]+"')


def detail(code):
    return reverse("portal:timesheet_detail", args=[code])


class DeniedTimesheetPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.ravi = EmployeeProfile.objects.get(employee_id="E01").user
        cls.anu = ManagerProfile.objects.get(manager_id="M01").user

    def denied(self, user, code):
        self.client.force_login(user)
        response = self.client.get(detail(code))
        self.assertContains(response, "Access denied.", status_code=403)
        self.assertTemplateUsed(response, "portal/workspace.html")
        return response

    def test_employee_keeps_menu_and_sign_out_without_identity(self):
        page = self.denied(self.ravi, "TS02")  # Maya's week
        for text in ['action="/sign-out/"', "Sign out", 'href="/employee/my-timesheet/"',
                     'href="/employee/projects/"', 'class="back" href="/"']:
            self.assertContains(page, text, status_code=403)
        for text in ["Ravi Perera", "E01", "Maya Fernando", "E02", "TS02", "Pending review", 'class="identity"']:
            self.assertNotContains(page, text, status_code=403)

    def test_manager_keeps_menu_and_sign_out_without_identity(self):
        page = self.denied(self.anu, "TS04")  # Ravi's draft is not for review
        for text in ['action="/sign-out/"', "Sign out", 'href="/manager/projects/"']:
            self.assertContains(page, text, status_code=403)
        for text in ["Anu Silva", "M01", "Ravi Perera", "TS04", "Draft", 'class="identity"',
                     'href="/employee/my-timesheet/"']:
            self.assertNotContains(page, text, status_code=403)

    def test_missing_and_forbidden_look_the_same_for_each_role(self):
        for user, forbidden in [(self.ravi, "TS03"), (self.anu, "TS04")]:
            with self.subTest(user=user.username):
                one, two = self.denied(user, forbidden).content, self.denied(user, "TS99").content
                self.assertEqual(TOKEN.sub(b"", one), TOKEN.sub(b"", two))

    def test_sign_out_works_from_the_denied_page(self):
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.ravi)
        page = browser.get(detail("TS03"))
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.content.decode()).group(1)
        self.assertRedirects(browser.post(reverse("portal:sign_out"), {"csrfmiddlewaretoken": token}),
                             reverse("portal:sign_in"), fetch_redirect_response=False)
        self.assertRedirects(browser.get(detail("TS01")), reverse("portal:sign_in"), fetch_redirect_response=False)

    def test_account_without_a_portal_role_is_unchanged(self):
        staff = get_user_model().objects.create_user("audit_staff", is_staff=True)
        page = self.denied(staff, "TS01")
        for text in ["Sign out", 'action="/sign-out/"', "My Timesheet", "Projects"]:
            self.assertNotContains(page, text, status_code=403)

    def test_allowed_detail_still_shows_the_viewer(self):
        self.client.force_login(self.ravi)
        page = self.client.get(detail("TS01"))
        self.assertContains(page, 'class="identity"')
        self.assertContains(page, "Employee &middot; E01")
