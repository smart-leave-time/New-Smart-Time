"""PB-07 · C13 and BR-13: two checks at the same moment cannot use the same available days."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone as dt_timezone
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.db import connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .models import EmployeeLeaveDetail, EmployeeProfile, LeaveCheck, LeaveRequest, LeaveStatus
from .test_pb07_data import load_sample

NOW = datetime(2026, 12, 30, 4, 30, tzinfo=dt_timezone.utc)
# Two different pairs of working days. E02 has 3 days, so only one request of 2 days fits.
FIRST = ("2027-01-18", "2027-01-19")
SECOND = ("2027-01-20", "2027-01-21")


class ConcurrentLeaveCheckTests(TransactionTestCase):
    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)
        load_sample()
        self.maya = EmployeeProfile.objects.get(employee_id="E02")
        self.clients = [Client(), Client()]
        for client in self.clients:
            client.force_login(self.maya.user)

    def tearDown(self):
        # Flush is test-only cleanup. Remove the saved checks and restore the delete guard at once.
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name='pb07_leave_check_no_delete'")
            guard = cursor.fetchone()[0]
            cursor.execute("DROP TRIGGER pb07_leave_check_no_delete")
            cursor.execute("DELETE FROM portal_leavecheck")
            cursor.execute(guard)
        super().tearDown()

    def reviewed(self, client, start, end):
        response = client.post(reverse("portal:leave"), {"action": "dates", "start": start, "end": end})
        return reverse("portal:leave_send"), {
            "action": "send", "token": response.context["token"], "start": response.context["start_value"],
            "end": response.context["end_value"], "duration": "full", "half": "",
        }

    def together(self, posts):
        """Send both forms at the same moment, each on its own database connection."""
        barrier = Barrier(2, timeout=15)

        def post(pair):
            client, (url, data) = pair
            try:
                barrier.wait()
                return client.post(url, data).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(post, zip(self.clients, posts))), [302, 302])

    def assert_one_allowed_and_one_refused(self):
        self.assertEqual(
            sorted(LeaveRequest.objects.values_list("status", flat=True)),
            [LeaveStatus.PENDING_APPROVAL, LeaveStatus.REFUSED],
        )
        refused = LeaveCheck.objects.get(leave_request__status=LeaveStatus.REFUSED)
        self.assertEqual(refused.waiting_days, Decimal("2"))
        self.assertIn("you have 1 day available", refused.reasons[0])

    def test_C13_two_requests_sent_at_once(self):
        posts = [self.reviewed(client, *days) for client, days in zip(self.clients, (FIRST, SECOND))]
        self.together(posts)
        self.assert_one_allowed_and_one_refused()

    def test_two_requests_checked_again_at_once(self):
        EmployeeLeaveDetail.objects.filter(employee=self.maya).update(balance_days=None)
        for days in (FIRST, SECOND):
            url, data = self.reviewed(self.clients[0], *days)
            self.clients[0].post(url, data)
        EmployeeLeaveDetail.objects.filter(employee=self.maya).update(balance_days=Decimal("3"))
        references = LeaveRequest.objects.order_by("pk").values_list("reference", flat=True)
        self.together([(reverse("portal:leave_check_again", args=[code]), {}) for code in references])
        self.assert_one_allowed_and_one_refused()

    def test_one_request_checked_again_twice_at_once_is_saved_once(self):
        EmployeeLeaveDetail.objects.filter(employee=self.maya).update(balance_days=None)
        url, data = self.reviewed(self.clients[0], *FIRST)
        self.clients[0].post(url, data)
        EmployeeLeaveDetail.objects.filter(employee=self.maya).update(balance_days=Decimal("3"))
        again = reverse("portal:leave_check_again", args=[LeaveRequest.objects.get().reference])
        self.together([(again, {}), (again, {})])
        self.assertEqual(LeaveCheck.objects.count(), 1)
        self.assertEqual(LeaveRequest.objects.get().status, LeaveStatus.PENDING_APPROVAL)
