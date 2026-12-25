"""Users change their own password, or reset a forgotten one by email."""

import re
from datetime import timedelta
from io import StringIO
from secrets import token_urlsafe
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from .models import EmployeeProfile, ManagerProfile, SignInAttempt

LINK = re.compile(r"http://testserver(/password/reset/\S+)")


class PasswordCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.old, cls.new = token_urlsafe(), token_urlsafe()
        cls.manager = users.create_user("M01", password=cls.old, email="m01@example.com")
        cls.employee = users.create_user("E01", password=cls.old, email="e01@example.com")
        manager = ManagerProfile.objects.create(user=cls.manager, manager_id="M01")
        EmployeeProfile.objects.create(user=cls.employee, employee_id="E01", manager=manager)

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def can_sign_in(self, password, username="E01"):
        response = Client().post("/", {"username": username, "password": password})
        return response.status_code == 302


class ChangePasswordTests(PasswordCase):
    url = "/password/change/"

    def setUp(self):
        super().setUp()
        self.client.force_login(self.employee)

    def change(self, old=None, new=None, again=None):
        new = new or self.new
        return self.client.post(self.url, {
            "old_password": old or self.old, "new_password1": new, "new_password2": again or new,
        }, follow=True)

    def test_both_roles_find_the_page_from_the_header(self):
        for user, home in ((self.employee, "/employee/"), (self.manager, "/manager/")):
            self.client.force_login(user)
            self.assertContains(self.client.get(home), f'href="{self.url}"')
            self.assertContains(self.client.get(self.url), "Current password")

    def test_the_new_password_replaces_the_old_one_and_the_user_stays_signed_in(self):
        self.assertRedirects(self.change(), "/employee/")
        self.assertContains(self.client.get("/employee/"), "Welcome")
        self.assertTrue(self.can_sign_in(self.new))
        self.assertFalse(self.can_sign_in(self.old))

    def test_success_message_is_shown(self):
        self.assertContains(self.change(), "Your password was changed.")

    def test_other_browsers_are_signed_out(self):
        other = Client()
        other.force_login(self.employee)
        self.change()
        self.assertRedirects(other.get("/employee/"), "/")

    def test_wrong_current_different_or_weak_password_changes_nothing(self):
        for values, field in (
            ({"old": token_urlsafe()}, "old_password"), ({"again": token_urlsafe()}, "new_password2"),
            ({"new": "password"}, "new_password2"), ({"new": "4829105736"}, "new_password2"),
        ):
            with self.subTest(field=field):
                self.assertIn(field, self.change(**values).context["form"].errors)
        self.assertTrue(self.can_sign_in(self.old))

    def test_five_wrong_current_passwords_lock_like_the_sign_in_page(self):
        for _ in range(5):
            self.change(old=token_urlsafe())
        self.assertContains(self.change(), "Too many failed sign-in attempts")
        self.assertFalse(self.can_sign_in(self.old))

    def test_signed_out_and_staff_only_users_are_refused(self):
        self.assertRedirects(Client().get(self.url), "/")
        staff = get_user_model().objects.create_superuser("staff", password=self.old)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(self.url).status_code, 403)


class ResetPasswordTests(PasswordCase):
    url = "/password/reset/"

    def ask(self, username="E01"):
        return self.client.post(self.url, {"username": username}, follow=True)

    def link(self):
        return LINK.search(mail.outbox[-1].body).group(1)

    def set_password(self, link, password=None):
        page = self.client.get(link, follow=True)
        if not page.context.get("validlink"):
            return page
        password = password or self.new
        return self.client.post(page.request["PATH_INFO"], {
            "new_password1": password, "new_password2": password,
        }, follow=True)

    def test_sign_in_page_links_to_the_reset(self):
        self.assertContains(self.client.get("/"), f'href="{self.url}"')

    def test_the_emailed_link_sets_a_new_password(self):
        self.ask()
        self.assertEqual(mail.outbox[0].to, ["e01@example.com"])
        self.assertContains(self.set_password(self.link()), "Your password was changed.")
        self.assertTrue(self.can_sign_in(self.new))

    def test_a_local_computer_prints_the_link_on_one_line(self):
        out = StringIO()
        with patch("sys.stdout", out), override_settings(
            EMAIL_BACKEND="portal.console_email.EmailBackend",
        ):
            self.ask()
        self.assertTrue(self.client.get(LINK.search(out.getvalue()).group(1), follow=True).context["validlink"])

    def test_a_link_works_once(self):
        self.ask()
        link = self.link()
        self.set_password(link)
        self.assertContains(self.set_password(link, token_urlsafe()), "no longer valid")
        self.assertTrue(self.can_sign_in(self.new))

    def test_a_link_expires_after_one_hour(self):
        self.ask()
        asked = default_token_generator._now()
        for minutes, valid in ((59, True), (61, False)):
            with patch.object(default_token_generator, "_now", return_value=asked + timedelta(minutes=minutes)):
                page = self.client.get(self.link(), follow=True)
                self.assertEqual(page.context["validlink"], valid)

    def test_the_answer_never_shows_whether_an_id_exists(self):
        get_user_model().objects.create_user("noemail", password=self.old)
        known = self.ask()
        for username in ("unknown", "noemail"):
            page = self.ask(username)
            self.assertEqual(page.content, known.content)
        self.assertEqual(len(mail.outbox), 1)

    def test_inactive_and_staff_only_accounts_get_no_email(self):
        get_user_model().objects.create_superuser("staff", password=self.old, email="s@example.com")
        self.employee.is_active = False
        self.employee.save()
        for username in ("E01", "staff"):
            self.ask(username)
        self.assertEqual(mail.outbox, [])

    def test_repeated_requests_send_one_email(self):
        for _ in range(3):
            self.ask()
        self.assertEqual(len(mail.outbox), 1)

    def test_a_reset_ends_the_lock(self):
        for _ in range(5):
            self.can_sign_in(token_urlsafe())
        self.assertFalse(self.can_sign_in(self.old))
        self.ask()
        self.set_password(self.link())
        self.assertFalse(SignInAttempt.objects.exists())
        self.assertTrue(self.can_sign_in(self.new))

    @override_settings(PASSWORD_RESET_BY_EMAIL=False)
    def test_without_a_mail_server_the_page_names_the_administrator(self):
        page = self.client.get(self.url)
        self.assertContains(page, "administrator")
        self.assertNotContains(page, "<form")
        self.assertEqual(self.ask().status_code, 200)
        self.assertEqual(mail.outbox, [])
