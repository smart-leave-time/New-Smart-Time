"""Five wrong passwords lock sign-in for 15 minutes, at both sign-in pages."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone as utc
from secrets import token_urlsafe
from threading import Barrier, Lock
from unittest.mock import patch

from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import SESSION_KEY, authenticate as django_authenticate, get_user_model
from django.db import IntegrityError, OperationalError, connection, connections, transaction
from django.test import Client, TestCase, TransactionTestCase

from .forms import AdminSignInForm
from .models import EmployeeProfile, ManagerProfile, SignInAttempt

LOCKED = "Too many failed sign-in attempts. Try again in 15 minutes."
INVALID = "Invalid user ID or password."
BUSY = "Sign-in is busy. Try again in a moment."
START = datetime(2026, 12, 23, 9, 0, tzinfo=utc.utc)


def make_accounts(password):
    users = get_user_model().objects
    manager = users.create_user("M01", password=password, first_name="Anu")
    employee = users.create_user("E01", password=password, first_name="Ravi")
    profile = ManagerProfile.objects.create(user=manager, manager_id="M01")
    EmployeeProfile.objects.create(user=employee, employee_id="E01", manager=profile)
    users.create_superuser("staff", password=password)


class LockoutCase:
    """Shared helpers. The clock is a patched list so a test can move time forward."""

    def start_clock(self):
        self.now = START
        patcher = patch("portal.lockout.now", side_effect=lambda: self.now)
        patcher.start()
        self.addCleanup(patcher.stop)

    def later(self, **delta):
        self.now += timedelta(**delta)

    def wrong(self, username="E01", client=None):
        return (client or self.client).post("/", {"username": username, "password": token_urlsafe()})

    def correct(self, username="E01", client=None):
        return (client or self.client).post("/", {"username": username, "password": self.password})

    def assert_wrong(self, response):
        self.assertContains(response, INVALID, count=1)
        self.assertNotContains(response, LOCKED)

    def assert_locked(self, response):
        self.assertContains(response, LOCKED, count=1)
        self.assertNotContains(response, INVALID)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def lock(self, username="E01"):
        for _ in range(5):
            self.assert_wrong(self.wrong(username))
        self.assert_locked(self.correct(username))


class SignInLockoutTests(LockoutCase, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = token_urlsafe()
        make_accounts(cls.password)

    def setUp(self):
        self.start_clock()

    def test_fifth_wrong_password_locks_even_the_correct_password(self):
        self.lock()

    def test_four_wrong_passwords_do_not_lock_and_success_clears_the_count(self):
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.assertRedirects(self.correct(), "/employee/")
        self.assertFalse(SignInAttempt.objects.exists())
        self.client.post("/sign-out/")
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.assertRedirects(self.correct(), "/employee/")

    def test_locked_page_is_identical_for_a_real_and_an_unknown_id(self):
        def page(response):
            return re.sub(r'value="[^"]*"', 'value=""', response.content.decode())
        pages = {}
        for username in ("E01", "nobody-here"):
            self.client = Client()
            self.lock(username)
            pages[username] = (page(self.correct(username)), self.correct(username).status_code)
        self.assertEqual(pages["E01"], pages["nobody-here"])
        self.assertEqual(SignInAttempt.objects.count(), 2)

    def test_wrong_password_page_is_identical_for_a_real_and_an_unknown_id(self):
        def page(response):
            return re.sub(r'value="[^"]*"', 'value=""', response.content.decode())
        self.assertEqual(page(self.wrong("E01")), page(self.wrong("nobody-here")))

    def test_lock_ends_after_exactly_15_minutes(self):
        self.lock()
        self.later(minutes=14, seconds=59)
        self.assert_locked(self.correct())
        self.later(seconds=1)
        self.assertRedirects(self.correct(), "/employee/")

    def test_tries_during_a_lock_do_not_extend_it(self):
        self.lock()
        self.later(minutes=10)
        for _ in range(3):
            self.assert_locked(self.wrong())
        self.assert_locked(self.correct())
        self.later(minutes=5)
        self.assertRedirects(self.correct(), "/employee/")

    def test_count_restarts_after_a_lock_ends(self):
        self.lock()
        self.later(minutes=15)
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.assertRedirects(self.correct(), "/employee/")

    def test_count_restarts_after_15_minutes_without_failures(self):
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.later(minutes=15)
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.assertRedirects(self.correct(), "/employee/")

    def test_count_is_kept_before_15_minutes_pass(self):
        for _ in range(4):
            self.assert_wrong(self.wrong())
        self.later(minutes=14, seconds=59)
        self.assert_wrong(self.wrong())
        self.assert_locked(self.correct())

    def test_blank_fields_are_not_counted(self):
        for data in [{}, {"username": "", "password": "x"}, {"username": "E01", "password": ""},
                     {"username": "   ", "password": "x"}]:
            for _ in range(6):
                self.client.post("/", data)
        self.assertFalse(SignInAttempt.objects.exists())
        self.assertRedirects(self.correct(), "/employee/")

    def test_case_and_space_variants_share_one_count(self):
        for username in ("E01", "e01", " E01 ", "E01", "e01"):
            self.assert_wrong(self.wrong(username))
        self.assertEqual(SignInAttempt.objects.count(), 1)
        self.assert_locked(self.correct("E01"))

    def test_every_recorded_try_deletes_all_expired_rows(self):
        old = START - timedelta(minutes=30)
        SignInAttempt.objects.create(user_key="expired-lock", tries=5, last_try_at=old,
                                     locked_until=START - timedelta(seconds=1))
        SignInAttempt.objects.create(user_key="expired-idle", tries=2, last_try_at=START - timedelta(minutes=15))
        SignInAttempt.objects.create(user_key="live-lock", tries=5, last_try_at=START,
                                     locked_until=START + timedelta(minutes=1))
        SignInAttempt.objects.create(user_key="live-idle", tries=1, last_try_at=START - timedelta(minutes=14))
        self.wrong("somebody-else")
        keys = set(SignInAttempt.objects.values_list("user_key", flat=True))
        self.assertEqual(keys, {"live-lock", "live-idle", "somebody-else"})

    def test_a_refused_try_during_a_lock_also_deletes_expired_rows(self):
        self.lock()
        SignInAttempt.objects.create(user_key="expired-idle", tries=1, last_try_at=START - timedelta(minutes=20))
        self.assert_locked(self.correct())
        self.assertFalse(SignInAttempt.objects.filter(user_key="expired-idle").exists())

    def test_busy_database_refuses_without_checking_the_password(self):
        busy = OperationalError("database is locked")
        with patch("portal.lockout._reserve_once", side_effect=busy) as reserve, \
                patch("portal.lockout.sleep"), \
                patch("django.contrib.auth.forms.authenticate") as check:
            response = self.correct()
        self.assertContains(response, BUSY, count=1)
        self.assertNotContains(response, INVALID)
        self.assertEqual(reserve.call_count, 6)
        check.assert_not_called()
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_other_database_errors_are_not_hidden(self):
        with patch("portal.lockout._reserve_once", side_effect=OperationalError("disk I/O error")):
            with self.assertRaises(OperationalError):
                self.correct()

    def test_row_rules_in_the_database(self):
        SignInAttempt.objects.create(user_key="a", tries=1, last_try_at=START)
        for values in [{"user_key": "a", "tries": 1}, {"user_key": "b", "tries": 0}, {"user_key": "c", "tries": 6}]:
            with self.subTest(values=values), self.assertRaises(IntegrityError), transaction.atomic():
                SignInAttempt.objects.create(last_try_at=START, **values)


class AdminSignInLockoutTests(LockoutCase, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = token_urlsafe()
        make_accounts(cls.password)

    def setUp(self):
        self.start_clock()

    def admin_post(self, username, password):
        return self.client.post("/admin/login/", {
            "username": username, "password": password, "next": "/admin/",
        })

    def test_the_admin_form_keeps_the_staff_check(self):
        self.assertTrue(issubclass(AdminSignInForm, AdminAuthenticationForm))
        self.assertIs(admin.site.login_form, AdminSignInForm)

    def test_non_staff_user_with_the_correct_password_is_still_refused(self):
        response = self.admin_post("E01", self.password)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "for a staff account")
        self.assertNotContains(response, LOCKED)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_staff_can_still_sign_in_before_the_lock(self):
        for _ in range(4):
            self.admin_post("staff", token_urlsafe())
        self.assertRedirects(self.admin_post("staff", self.password), "/admin/", fetch_redirect_response=False)
        self.assertIn(SESSION_KEY, self.client.session)

    def test_admin_page_locks_after_five_wrong_passwords(self):
        for _ in range(5):
            self.assertContains(self.admin_post("staff", token_urlsafe()), "for a staff account")
        response = self.admin_post("staff", self.password)
        self.assertContains(response, LOCKED, count=1)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.later(minutes=15)
        self.assertRedirects(self.admin_post("staff", self.password), "/admin/", fetch_redirect_response=False)

    def test_admin_page_locks_an_unknown_id_the_same_way(self):
        for _ in range(5):
            self.admin_post("nobody-here", token_urlsafe())
        self.assertContains(self.admin_post("nobody-here", token_urlsafe()), LOCKED, count=1)

    def test_both_sign_in_pages_share_one_count(self):
        for _ in range(3):
            self.assert_wrong(self.wrong("staff"))
        for _ in range(2):
            self.admin_post("staff", token_urlsafe())
        self.assertEqual(SignInAttempt.objects.get().tries, 5)
        self.assert_locked(self.correct("staff"))
        self.assertContains(self.admin_post("staff", self.password), LOCKED, count=1)

    def test_a_non_staff_attempt_at_the_admin_page_counts_as_a_try(self):
        for _ in range(5):
            self.admin_post("E01", self.password)
        self.assert_locked(self.correct("E01"))


class SimultaneousSignInTests(LockoutCase, TransactionTestCase):
    """Real competing connections. These tests commit, so they need TransactionTestCase."""

    def setUp(self):
        self.password = token_urlsafe()
        make_accounts(self.password)

    def run_together(self, count, post):
        barrier = Barrier(count, timeout=30)

        def work(client):
            try:
                barrier.wait()
                return post(client)
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=count) as pool:
            return list(pool.map(work, [Client() for _ in range(count)]))

    def test_many_requests_at_once_get_at_most_five_password_checks(self):
        checks, guard = [], Lock()

        def counted(*args, **kwargs):
            with guard:
                checks.append(1)
            return django_authenticate(*args, **kwargs)
        with patch("django.contrib.auth.forms.authenticate", counted):
            pages = self.run_together(20, lambda client: self.wrong(client=client).content.decode())
        self.assertEqual(len(checks), 5)
        self.assertEqual(sum(INVALID in page for page in pages), 5)
        self.assertEqual(sum(LOCKED in page for page in pages), 15)
        self.assertEqual(SignInAttempt.objects.get().tries, 5)
        self.assert_locked(self.correct())

    def test_the_password_is_checked_without_an_open_transaction(self):
        states = []

        def watched(*args, **kwargs):
            states.append(connection.in_atomic_block)
            return django_authenticate(*args, **kwargs)
        with patch("django.contrib.auth.forms.authenticate", watched):
            self.wrong()
            self.correct()
        self.assertEqual(states, [False, False])

    def test_success_clears_the_count_in_its_own_short_transaction(self):
        self.wrong()
        self.wrong()
        self.assertEqual(SignInAttempt.objects.get().tries, 2)
        self.assertRedirects(self.correct(), "/employee/")
        self.assertFalse(SignInAttempt.objects.exists())
