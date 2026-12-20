"""D02 · A generated timesheet reference that is already used never causes a server error.

Repeats audit checks I30 and I31. The same-week race is still covered by
test_pb02_week.ConcurrentDraftTests (T226).
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from io import StringIO
from threading import Barrier, Lock
from unittest.mock import patch
from uuid import UUID, uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .models import EmployeeProfile, Timesheet
from .views import DATABASE_ATTEMPTS, WEEK_REFERENCE_FAILED, load_employee_week

USED = UUID("12345678123456781234567812345678")
FRESH = UUID("87654321876543218765432187654321")


def reference(value):
    return "TS" + value.hex[:16].upper()


class ReferenceCollisionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        # Like the audit, report a server error as a 500 response instead of raising it.
        self.client = Client(raise_request_exception=False)
        self.client.force_login(self.employee.user)

    def load(self, day):
        return self.client.post(self.url, {"date": day})

    def week(self, monday):
        return Timesheet.objects.filter(employee=self.employee, week_start=monday)

    def test_i30_second_week_gets_a_fresh_reference(self):
        with patch("portal.views.uuid4", side_effect=[USED, USED, FRESH]):
            first = self.load("2027-01-04")
            before = self.week(date(2027, 1, 4)).values().get()
            second = self.load("2027-01-11")
        self.assertRedirects(first, self.url + "?date=2027-01-04", fetch_redirect_response=False)
        self.assertRedirects(second, self.url + "?date=2027-01-11", fetch_redirect_response=False)
        self.assertEqual(self.week(date(2027, 1, 4)).values().get(), before)  # Unchanged.
        self.assertEqual(before["timesheet_id"], reference(USED))
        self.assertEqual(self.week(date(2027, 1, 11)).get().timesheet_id, reference(FRESH))
        self.assertEqual(self.employee.timesheets.count(), 4)  # TS01, TS04 and the two new weeks.

    def test_reference_used_by_another_employee(self):
        other = EmployeeProfile.objects.get(employee_id="E02")
        Timesheet.objects.create(timesheet_id=reference(USED), employee=other,
                                 week_start=date(2027, 1, 4), total_hours=0)
        before = list(Timesheet.objects.order_by("pk").values())
        with patch("portal.views.uuid4", side_effect=[USED, FRESH]):
            self.assertEqual(self.load("2027-01-04").status_code, 302)
        self.assertEqual(self.week(date(2027, 1, 4)).get().timesheet_id, reference(FRESH))
        self.assertEqual(list(Timesheet.objects.exclude(employee=self.employee).order_by("pk").values()),
                         [row for row in before if row["employee_id"] != self.employee.pk])

    def test_reopening_the_same_week_reuses_the_sheet(self):
        with patch("portal.views.uuid4", return_value=USED):
            self.load("2027-01-04")
            created = self.week(date(2027, 1, 4)).get()
            for day in ("2027-01-06", "2027-01-10", "2027-01-04"):
                with self.subTest(day=day):
                    self.assertEqual(self.load(day).status_code, 302)
        self.assertEqual(self.week(date(2027, 1, 4)).get().pk, created.pk)
        self.assertEqual(self.week(date(2027, 1, 4)).count(), 1)

    def test_retry_exhaustion_shows_feedback_and_saves_nothing(self):
        with patch("portal.views.uuid4", return_value=USED):
            self.load("2027-01-04")
        before = list(Timesheet.objects.order_by("pk").values())
        with patch("portal.views.uuid4", return_value=USED) as generator:
            page = self.load("2027-01-11")
        self.assertEqual(generator.call_count, DATABASE_ATTEMPTS)  # Bounded, not endless.
        self.assertContains(page, WEEK_REFERENCE_FAILED)  # 200 with a message, not 500.
        self.assertContains(page, 'role="alert"')
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)
        # I31: an ordinary retry then creates the week.
        self.assertEqual(self.load("2027-01-11").status_code, 302)
        self.assertEqual(self.week(date(2027, 1, 11)).count(), 1)

    def test_other_validation_errors_are_not_hidden(self):
        # Only a used reference is retried. A different problem is still reported.
        with patch.object(Timesheet, "full_clean", side_effect=ValidationError("Unexpected")):
            with self.assertRaises(ValidationError):
                load_employee_week(self.employee.user, date(2027, 1, 4))
        self.assertFalse(self.week(date(2027, 1, 4)).exists())


class ConcurrentCollisionTests(TransactionTestCase):
    def test_two_requests_for_one_week_after_a_reference_collision(self):
        call_command("load_demo_data", stdout=StringIO())
        user = get_user_model().objects.get(username="E01")
        with patch("portal.views.uuid4", return_value=USED):
            existing = load_employee_week(user, date(2027, 1, 4))
        before = Timesheet.objects.filter(pk=existing.pk).values().get()

        calls, lock = [], Lock()

        def generator():
            # The first two references collide with the existing week.
            with lock:
                calls.append(1)
                return USED if len(calls) <= 2 else uuid4()

        start = Barrier(2, timeout=10)

        def load():
            try:
                start.wait()
                return load_employee_week(get_user_model().objects.get(username="E01"), date(2027, 1, 11)).pk
            finally:
                connections.close_all()

        with patch("portal.views.uuid4", side_effect=generator):
            with ThreadPoolExecutor(max_workers=2) as pool:
                ids = [request.result() for request in [pool.submit(load) for _ in range(2)]]
        sheet = Timesheet.objects.get(employee__user=user, week_start=date(2027, 1, 11))
        self.assertEqual(ids, [sheet.pk, sheet.pk])
        self.assertNotEqual(sheet.timesheet_id, reference(USED))
        self.assertEqual(Timesheet.objects.filter(pk=existing.pk).values().get(), before)
