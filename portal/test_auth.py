from secrets import token_urlsafe
from unittest.mock import patch

from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import EmployeeProfile, ManagerProfile


class SignInTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.password = token_urlsafe()
        cls.manager = users.create_user("M01", password=cls.password, first_name="Anu")
        cls.employee = users.create_user("E01", password=cls.password, first_name="Ravi")
        manager = ManagerProfile.objects.create(user=cls.manager, manager_id="M01")
        EmployeeProfile.objects.create(user=cls.employee, employee_id="E01", manager=manager)

    def sign_in(self, username, password):
        return self.client.post("/", {"username": username, "password": password})

    def assert_rejected(self, response):
        self.assertContains(response, "Invalid user ID or password.", count=1)
        self.assertNotContains(response, self.password)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_form(self):
        response = self.client.get("/")
        self.assertContains(response, "novalidate")
        self.assertContains(response, 'for="id_username"')
        self.assertContains(response, 'for="id_password"')
        self.assertContains(response, 'type="password"')
        self.assertNotContains(response, "Invalid user ID or password.")

    def test_role_redirects_and_dashboard_details(self):
        for user, path, name in [
            (self.employee, "/employee/", "Ravi"),
            (self.manager, "/manager/", "Anu"),
        ]:
            with self.subTest(path=path):
                response = self.sign_in(user.username, self.password)
                self.assertRedirects(response, path)
                self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))
                self.assertRedirects(self.client.get("/"), path)
                page = self.client.get(path)
                self.assertContains(page, name)
                self.assertContains(page, user.username)
                self.client.post("/sign-out/")

    def test_invalid_credentials_and_blank_fields(self):
        for username, password in [
            ("M01", token_urlsafe()), ("unknown", self.password),
            ("", self.password), ("E01", ""), ("", ""), ("   ", self.password),
        ]:
            with self.subTest(username=username):
                self.assert_rejected(self.sign_in(username, password))
        self.assert_rejected(self.client.post("/", {}))

    def test_inactive_user(self):
        self.employee.is_active = False
        self.employee.save()
        self.assert_rejected(self.sign_in("E01", self.password))

    def test_admin_without_profile_can_only_use_admin(self):
        admin = get_user_model().objects.create_superuser(
            username="staff", password=self.password
        )
        self.assert_rejected(self.sign_in(admin.username, self.password))
        response = self.client.post(reverse("admin:login"), {
            "username": admin.username, "password": self.password,
            "next": reverse("admin:index"),
        })
        self.assertRedirects(response, reverse("admin:index"))
        self.assertEqual(self.client.get("/employee/").status_code, 403)

    def test_conflicting_profiles(self):
        # Stage 02 prevents real conflicts, so simulate a second reverse relationship.
        with patch.object(get_user_model(), "managerprofile", object()):
            self.assert_rejected(self.sign_in("E01", self.password))

    def test_anonymous_access(self):
        for path in ["/manager/", "/employee/"]:
            self.assertRedirects(self.client.get(path), "/")

    def test_wrong_role_and_cache_headers(self):
        for user, allowed, denied in [
            (self.employee, "/employee/", "/manager/"),
            (self.manager, "/manager/", "/employee/"),
        ]:
            self.client.force_login(user)
            forbidden = self.client.get(denied)
            self.assertEqual(forbidden.status_code, 403)
            self.assertEqual(forbidden.content, b"Access denied.")
            for response in [self.client.get(allowed), forbidden]:
                for directive in ["private", "no-store", "no-cache", "must-revalidate"]:
                    self.assertIn(directive, response.headers["Cache-Control"])

    def test_profile_rechecked_after_sign_in(self):
        self.sign_in("E01", self.password)
        self.employee.employeeprofile.delete()
        self.assertEqual(self.client.get("/employee/").status_code, 403)

    def test_logout_invalidates_session_and_disallows_get(self):
        self.sign_in("M01", self.password)
        self.assertEqual(self.client.get("/sign-out/").status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)
        self.assertRedirects(self.client.post("/sign-out/"), "/")
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertRedirects(self.client.get("/manager/"), "/")

    def test_csrf_required_for_sign_in_and_sign_out(self):
        browser = Client(enforce_csrf_checks=True)
        data = {"username": "E01", "password": self.password}
        self.assertEqual(browser.post("/", data).status_code, 403)
        page = browser.get("/")
        data["csrfmiddlewaretoken"] = page.context["csrf_token"]
        self.assertRedirects(browser.post("/", data), "/employee/")
        self.assertEqual(browser.post("/sign-out/").status_code, 403)
        page = browser.get("/employee/")
        token = page.context["csrf_token"]
        self.assertRedirects(browser.post("/sign-out/", {"csrfmiddlewaretoken": token}), "/")
