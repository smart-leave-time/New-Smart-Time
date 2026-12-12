from io import StringIO
from secrets import token_urlsafe

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Timesheet


class PortalAcceptanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.password = token_urlsafe()
        for user in get_user_model().objects.all():
            user.set_password(cls.password)
            user.save(update_fields=["password"])

    def sign_in(self, username, role):
        response = self.client.post("/", {"username": username, "password": self.password})
        dashboard = reverse(f"portal:{role}")
        self.assertRedirects(response, dashboard, fetch_redirect_response=False)
        return self.client.get(dashboard)

    def test_shared_error_for_both_inputs(self):
        initial = self.client.get("/")
        self.assertNotContains(initial, "aria-invalid")
        self.assertNotContains(initial, "sign-in-error")
        for username, password in [("", ""), ("E01", ""), ("", self.password),
                                   ("E01", token_urlsafe()), ("unknown", self.password)]:
            with self.subTest(username=username, blank_password=not password):
                response = self.client.post("/", {"username": username, "password": password})
                self.assertContains(response, 'id="sign-in-error"', count=1)
                self.assertContains(response, 'aria-describedby="sign-in-error"', count=2)
                self.assertContains(response, 'aria-invalid="true"', count=2)
                self.assertNotContains(response, "id_username_error")
                self.assertNotContains(response, "id_password_error")

    def test_workbook_access_matrix(self):
        # Expected dashboard rows and hours from the PB-01 workbook.
        cases = [
            ("E01", "employee", {"TS01", "TS04"}, 8),
            ("E02", "employee", {"TS02"}, 4),
            ("E03", "employee", {"TS03"}, 7),
            ("M01", "manager", {"TS01", "TS02"}, 10),
            ("M02", "manager", {"TS03"}, 7),
        ]
        for username, role, visible, hours in cases:
            with self.subTest(username=username):
                page = self.sign_in(username, role)
                self.assertEqual(page.status_code, 200)
                self.assertEqual(page.context["record_count"], len(visible))
                self.assertEqual(page.context["total_hours"], hours)
                self.assertEqual({s.timesheet_id for s in page.context["timesheets"]}, visible)
                for code in ("TS01", "TS02", "TS03", "TS04"):
                    detail = self.client.get(f"/timesheets/{code}/")
                    self.assertEqual(detail.status_code, 200 if code in visible else 403, code)
                self.client.post("/sign-out/")

    def test_saved_link_after_account_switch(self):
        before = list(Timesheet.objects.order_by("pk").values())
        draft = "/timesheets/TS04/"
        for username, role, status in [
            ("E01", "employee", 200),
            ("M01", "manager", 403),
            ("E01", "employee", 200),
        ]:
            self.sign_in(username, role)
            self.assertEqual(self.client.get(draft).status_code, status)
            self.assertRedirects(self.client.post("/sign-out/"), "/")
            self.assertRedirects(self.client.get(draft), "/")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)

    def test_admin_account_creation_and_no_public_signup(self):
        users = get_user_model().objects
        for path in ("/signup/", "/register/", "/accounts/signup/"):
            self.assertEqual(self.client.get(path).status_code, 404)
        add_user = reverse("admin:auth_user_add")
        self.assertRedirects(self.client.get(add_user), f"{reverse('admin:login')}?next={add_user}")
        admin = users.create_superuser(username="testadmin", password=self.password)
        self.client.force_login(admin)
        response = self.client.post(add_user, {
            "username": "staffcreated",
            "usable_password": "true",
            "password1": self.password,
            "password2": self.password,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(users.get(username="staffcreated").has_usable_password())
