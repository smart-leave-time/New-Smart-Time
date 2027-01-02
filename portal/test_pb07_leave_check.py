"""PB-07 · Check requests against job type, rules, holidays and balance (MPMT-13).

The clock is Wednesday 30 December 2026, as in the PB-06 tests. Ravi is Permanent: 8 days, at
most 5 per request. Friday 15 January 2027 is a holiday.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, OperationalError, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .models import (
    EmployeeProfile, EmployeeWorkingHours, Holiday, LeaveAccount, LeaveCheck, LeaveRequest, LeaveRule,
    ManagerProfile,
)
from .test_pb06_leave import LeaveCase


def jan(day):
    return date(2027, 1, day)


def add_rules():
    for number, (kind, days) in enumerate((("permanent", 5), ("consultant", 2)), 1):
        LeaveRule.objects.create(rule_id=f"R{number}", employee_type=kind, name="Maximum leave per request",
                                 value=days, unit="working days")


class CheckCase(LeaveCase):
    def setUp(self):
        super().setUp()
        add_rules()
        Holiday.objects.create(holiday_id="H1", holiday_date=jan(15), name="Demo holiday")
        self.details(self.ravi, "permanent", 8)
        self.details(self.maya, "consultant", 3)

    def details(self, employee, kind, balance):
        LeaveAccount.objects.update_or_create(
            employee=employee, defaults={"employee_type": kind, "leave_balance": balance},
        )

    def signed_in(self, employee):
        client = Client()
        client.force_login(employee.user)
        return client

    def ask(self, start, end=None, **values):
        """Send a request and return the page and the saved request."""
        page = self.request_leave(start, end, **values)
        return page, LeaveRequest.objects.order_by("-pk").first()

    def allowed(self, days, start, end=None, **values):
        page, leave = self.ask(start, end, **values)
        self.assertEqual((leave.status, leave.check_result.days), ("pending_approval", Decimal(days)))
        self.assertContains(page, "waits for approval")
        return page, leave

    def refused(self, text, start, end=None, **values):
        page, leave = self.ask(start, end, **values)
        self.assertEqual(leave.status, "refused")
        self.assertContains(page, text)
        self.assertContains(page, "This request is not allowed.")
        return page, leave


class RuleTests(CheckCase):
    def test_a_valid_request_waits_and_the_balance_does_not_change(self):
        page, leave = self.allowed(3, jan(4), jan(6))
        self.assertContains(page, "Pending approval")
        self.assertContains(page, "3 days")
        self.assertEqual(LeaveAccount.objects.get(employee=self.ravi).leave_balance, 8)
        self.assertEqual((leave.check_result.balance, leave.check_result.reasons), (8, ""))

    def test_weekends_and_holidays_inside_a_range_use_no_leave(self):
        self.allowed(2, jan(8), jan(11))  # Friday to Monday.
        page, _ = self.allowed(4, jan(12), jan(18))  # The holiday and a weekend are inside.
        self.assertContains(page, "Friday 15 January 2027 is a public holiday (Demo holiday) and uses no leave.")

    def test_a_half_day_uses_half_a_day(self):
        page, _ = self.allowed("0.5", jan(4), duration="half", half="morning")
        self.assertContains(page, "0.5 days")

    def test_a_holiday_is_refused_with_its_name(self):
        for values in ({}, {"duration": "half", "half": "afternoon"}):
            self.refused("Friday 15 January 2027 is a public holiday (Demo holiday)", jan(15), **values)

    def test_dates_without_a_working_day_are_refused(self):
        self.refused("Saturday 9 January 2027 is not a working day for you", jan(9))
        self.refused("These dates have no working days for you", jan(9), jan(10))
        self.refused("Public holidays: Demo holiday on Friday 15 January 2027.", jan(15), jan(17))

    def test_the_job_type_limits_one_request(self):
        self.allowed(5, jan(4), jan(8))
        self.refused("uses 3 days. Your job type (Consultant) allows at most 2 days per request.",
                     jan(4), jan(6), client=self.signed_in(self.maya))

    def test_low_balance_is_explained(self):
        self.details(self.ravi, "permanent", 2)
        self.refused("This request uses 3 days, but you have 2 days available.", jan(4), jan(6))
        self.allowed(2, jan(4), jan(5))  # Exactly the balance.
        self.details(self.maya, "consultant", 0)
        self.refused("but you have 0 days available", jan(4), duration="half", half="morning",
                     client=self.signed_in(self.maya))

    def test_every_reason_is_shown(self):
        self.details(self.ravi, "permanent", 1)
        page, leave = self.refused("allows at most 5 days", jan(4), jan(11))
        self.assertContains(page, "but you have 1 day available")
        self.assertEqual(len(leave.check_result.reasons.splitlines()), 2)

    def test_waiting_requests_are_not_available_twice(self):
        self.allowed(5, jan(4), jan(8))
        self.refused("Your balance is 8 days, and 5 days are in requests waiting for approval.", jan(18), jan(21))
        self.allowed(3, jan(18), jan(20))
        LeaveRequest.objects.filter(status="pending_approval").update(status="cancelled")
        self.allowed(5, jan(25), jan(29))

    def test_refused_leave_does_not_block_or_use_days(self):
        self.refused("allows at most 5 days", jan(4), jan(11))
        self.allowed(5, jan(4), jan(8))

    def test_the_working_week_of_the_employee_counts(self):
        for weekday, hours in enumerate((6, 6, 6, 6, 0, 4, 0)):
            EmployeeWorkingHours.objects.create(employee=self.ravi, weekday=weekday, working_hours=hours)
        self.allowed(2, jan(7), jan(9))  # Thursday and Saturday. Friday is free.
        self.refused("Friday 22 January 2027 is not a working day for you", jan(22))

    def test_a_very_long_range_is_counted_quickly_and_refused(self):
        _, leave = self.refused("allows at most 5 days", jan(4), date(9999, 12, 31))
        self.assertGreater(leave.check_result.days, 2_000_000)


class MissingDetailsTests(CheckCase):
    def test_unknown_details_are_never_guessed(self):
        for kind, balance, text in ((None, 8, "your job type"), ("permanent", None, "your leave balance"),
                                    (None, None, "your job type and your leave balance"),
                                    ("other", 8, "the leave rule for your job type")):
            with self.subTest(kind=kind, balance=balance):
                self.details(self.ravi, kind, balance)
                page, leave = self.ask(jan(4))
                self.assertEqual(leave.status, "pending_validation")
                self.assertContains(page, f"because {text} is not recorded")
                LeaveRequest.objects.update(status="cancelled")

    def test_an_employee_without_a_leave_account(self):
        LeaveAccount.objects.all().delete()
        page, leave = self.ask(jan(4))
        self.assertEqual(leave.status, "pending_validation")
        self.assertContains(page, "your job type and your leave balance is not recorded")

    def test_check_again_after_the_details_are_added(self):
        self.details(self.ravi, None, None)
        _, leave = self.ask(jan(4))
        url = reverse("portal:leave_check_again", args=[leave.reference])
        self.assertContains(self.client.post(url, follow=True), "is not recorded")
        self.details(self.ravi, "permanent", 8)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.signed_in(self.maya).post(url).status_code, 403)
        for _ in range(2):  # The second click changes nothing.
            self.assertContains(self.client.post(url, follow=True), "Pending approval")
        self.assertEqual(LeaveCheck.objects.count(), 1)

    def test_check_again_while_the_database_is_busy(self):
        self.details(self.ravi, None, None)
        _, leave = self.ask(jan(4))
        with patch("portal.leave.check_request", side_effect=OperationalError("database is locked")), \
                patch("portal.views.sleep"):
            page = self.client.post(reverse("portal:leave_check_again", args=[leave.reference]), follow=True)
        self.assertContains(page, "The database is busy")


class PageTests(CheckCase):
    def test_leave_page_shows_the_balance_and_own_requests(self):
        self.allowed(3, jan(4), jan(6))
        self.refused("public holiday", jan(15))
        page = self.client.get(reverse("portal:leave"))
        self.assertEqual(page.context["balance"],
                         {"balance": "8 days", "waiting": "3 days", "available": "5 days"})
        for text in ("LR04", "LR05", "Pending approval", "Refused"):
            self.assertContains(page, text)
        other = self.signed_in(self.maya).get(reverse("portal:leave"))
        self.assertNotContains(other, "LR04")
        self.assertContains(other, "3 days")

    def test_unknown_balance_is_not_shown_as_zero(self):
        self.details(self.ravi, "permanent", None)
        self.assertContains(self.client.get(reverse("portal:leave")), "Your leave balance is not recorded yet.")

    def test_sending_twice_checks_once(self):
        reviewed = self.review(jan(4))
        self.send(reviewed)
        self.send(reviewed)
        self.assertEqual((LeaveRequest.objects.count(), LeaveCheck.objects.count()), (1, 1))


class StorageTests(CheckCase):
    def test_a_failed_check_saves_nothing(self):
        reviewed = self.review(jan(4))
        with patch("portal.leave.check_request", side_effect=DatabaseError("broken")), \
                self.assertLogs("portal.views", "WARNING"):
            self.send(reviewed)
        self.assertEqual(LeaveRequest.objects.count(), 0)

    def test_a_result_is_never_changed(self):
        _, leave = self.allowed(1, jan(4))
        result = leave.check_result
        result.days = 0
        with self.assertRaises(ValidationError):
            result.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            LeaveCheck.objects.update(days=0)

    def test_staff_can_read_but_not_change_requests_and_results(self):
        _, leave = self.allowed(1, jan(4))
        staff = Client()
        staff.force_login(get_user_model().objects.create_superuser("hr"))
        for row in (leave, leave.check_result):
            name = row._meta.model_name
            self.assertContains(staff.get(reverse(f"admin:portal_{name}_changelist")), "LR04")
            url = reverse(f"admin:portal_{name}_change", args=[row.pk])
            self.assertEqual((staff.get(url).status_code, staff.post(url, {}).status_code), (200, 403))


class ConcurrentCheckTests(TransactionTestCase):
    def test_two_requests_cannot_use_the_same_days(self):
        add_rules()
        users = get_user_model().objects
        manager = ManagerProfile.objects.create(manager_id="M01", user=users.create_user("M01"))
        employee = EmployeeProfile.objects.create(
            employee_id="E01", user=users.create_user("E01"), manager=manager,
        )
        LeaveAccount.objects.create(employee=employee, employee_type="permanent", leave_balance=5)
        forms = []
        for first, last in ((date(2099, 1, 5), date(2099, 1, 8)), (date(2099, 1, 12), date(2099, 1, 15))):
            client = Client()
            client.force_login(employee.user)
            page = client.post(reverse("portal:leave"), {"action": "dates", "start": first, "end": last})
            forms.append((client, {"action": "send", "duration": "full", "token": page.context["token"],
                                   "start": page.context["start_value"], "end": page.context["end_value"]}))
        barrier = Barrier(2, timeout=15)

        def post(form):
            try:
                barrier.wait()
                return form[0].post(reverse("portal:leave_send"), form[1]).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(post, forms)), [302, 302])
        self.assertCountEqual(LeaveRequest.objects.values_list("status", flat=True), ["pending_approval", "refused"])
