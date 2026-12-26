"""PB-06 · F18: two requests at the same moment, each on its own database connection."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import EmployeeProfile, LeaveRequest, ManagerProfile


class ConcurrentLeaveTests(TransactionTestCase):
    def setUp(self):
        users = get_user_model().objects
        manager = ManagerProfile.objects.create(manager_id="RACE-M", user=users.create_user("race-m"))
        self.employee = EmployeeProfile.objects.create(
            employee_id="RACE-E", user=users.create_user("race-e"), manager=manager,
        )
        self.clients = [Client(), Client()]
        for client in self.clients:
            client.force_login(self.employee.user)
        self.day = timezone.localdate() + timedelta(days=30)

    def reviewed(self, client, start, end):
        response = client.post(reverse("portal:leave"), {"action": "dates", "start": start, "end": end})
        return {
            "action": "send", "token": response.context["token"], "start": response.context["start_value"],
            "end": response.context["end_value"], "duration": "full", "half": "",
        }

    def together(self, payloads):
        barrier = Barrier(2, timeout=15)

        def post(pair):
            client, data = pair
            try:
                barrier.wait()
                return client.post(reverse("portal:leave_send"), data).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(post, zip(self.clients, payloads)))

    def test_F18_two_overlapping_requests_keep_one(self):
        payloads = [
            self.reviewed(self.clients[0], self.day, self.day + timedelta(days=2)),
            self.reviewed(self.clients[1], self.day + timedelta(days=2), self.day + timedelta(days=4)),
        ]
        codes = self.together(payloads)
        self.assertEqual(LeaveRequest.objects.count(), 1)
        self.assertEqual(sorted(codes), [200, 302])  # one saved, one shown the overlap message

    def test_one_submission_sent_twice_at_once_is_saved_once(self):
        payload = self.reviewed(self.clients[0], self.day, self.day)
        self.assertEqual(self.together([payload, payload]), [302, 302])
        self.assertEqual(LeaveRequest.objects.count(), 1)

    def test_two_different_dates_at_once_are_both_saved(self):
        later = self.day + timedelta(days=7)
        payloads = [
            self.reviewed(self.clients[0], self.day, self.day),
            self.reviewed(self.clients[1], later, later),
        ]
        self.assertEqual(self.together(payloads), [302, 302])
        self.assertEqual(
            sorted(LeaveRequest.objects.values_list("reference", flat=True)), ["LR04", "LR05"],
        )
