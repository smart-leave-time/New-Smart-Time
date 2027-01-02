"""PB-07 · Stored leave data (AC-1): the sample values, the new tables and the loader.

The sample values are the ones in PB07-Sample-Data.xlsx. They are demo values, not company policy.
"""

from datetime import date
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import (
    EmployeeLeaveDetail, EmployeeProfile, JobType, JobTypeLeaveRule, LeaveCheck, LeaveDuration,
    LeaveRequest, ManagerProfile, PublicHoliday,
)

DEMO = "Demo value, not company policy."


def run(command):
    call_command(command, stdout=StringIO())


def load_sample():
    """The three loaders in the order a new database needs them."""
    for command in ("load_demo_data", "load_pb02_data", "load_pb07_data"):
        run(command)


def stored_values():
    return (
        list(EmployeeLeaveDetail.objects.order_by("employee__employee_id").values_list(
            "employee__employee_id", "job_type", "balance_days",
        )),
        list(JobTypeLeaveRule.objects.order_by("job_type").values_list("job_type", "max_days", "note")),
        list(PublicHoliday.objects.order_by("date").values_list("date", "name", "note")),
    )


class LoaderTests(TestCase):
    def setUp(self):
        load_sample()

    def test_the_sample_job_types_and_balances(self):
        self.assertEqual(stored_values()[0], [
            ("E01", JobType.PERMANENT, Decimal("8.0")),
            ("E02", JobType.CONSULTANT, Decimal("3.0")),
            ("E03", JobType.PROJECT_BASED, Decimal("5.0")),
        ])

    def test_the_sample_limits_are_marked_as_demo(self):
        self.assertEqual(stored_values()[1], [
            (JobType.CONSULTANT, Decimal("2.0"), DEMO),
            (JobType.OTHER, Decimal("1.0"), DEMO),
            (JobType.PERMANENT, Decimal("5.0"), DEMO),
            (JobType.PROJECT_BASED, Decimal("3.0"), DEMO),
        ])

    def test_the_sample_holidays_are_marked_as_demo(self):
        self.assertEqual(stored_values()[2], [
            (date(2026, 12, 10), "Demo holiday A", DEMO),
            (date(2026, 12, 17), "Demo holiday B", DEMO),
            (date(2027, 1, 15), "Demo holiday C", DEMO),
        ])

    def test_running_again_adds_and_changes_nothing(self):
        before = stored_values()
        run("load_pb07_data")
        self.assertEqual(stored_values(), before)

    def test_changed_values_are_never_overwritten(self):
        EmployeeLeaveDetail.objects.filter(employee__employee_id="E01").update(
            job_type=JobType.OTHER, balance_days=Decimal("2.5"),
        )
        JobTypeLeaveRule.objects.filter(job_type=JobType.PERMANENT).update(max_days=Decimal("9"))
        PublicHoliday.objects.filter(date=date(2027, 1, 15)).update(name="Renamed")
        before = stored_values()
        run("load_pb07_data")
        self.assertEqual(stored_values(), before)

    def test_a_blank_value_in_an_existing_record_stays_blank(self):
        EmployeeLeaveDetail.objects.filter(employee__employee_id="E03").update(balance_days=None)
        run("load_pb07_data")
        self.assertIsNone(EmployeeLeaveDetail.objects.get(employee__employee_id="E03").balance_days)

    def test_only_missing_records_are_added_again(self):
        before = stored_values()
        EmployeeLeaveDetail.objects.filter(employee__employee_id="E02").delete()
        JobTypeLeaveRule.objects.filter(job_type=JobType.OTHER).delete()
        PublicHoliday.objects.filter(date=date(2026, 12, 10)).delete()
        run("load_pb07_data")
        self.assertEqual(stored_values(), before)


class LoaderWithoutProfilesTests(TestCase):
    def test_it_stops_and_saves_nothing(self):
        with self.assertRaisesMessage(CommandError, "Run load_demo_data first"):
            run("load_pb07_data")
        self.assertEqual(stored_values(), ([], [], []))


class StoredDataRuleTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        manager = ManagerProfile.objects.create(manager_id="M01", user=users.create_user("M01"))
        self.employee = EmployeeProfile.objects.create(
            employee_id="E01", user=users.create_user("E01"), manager=manager,
        )

    def leave_request(self):
        return LeaveRequest.objects.create(
            reference="LR04", employee=self.employee, submission_id="00000000-0000-0000-0000-000000000001",
            start_date=date(2027, 1, 8), end_date=date(2027, 1, 8), duration=LeaveDuration.FULL,
        )

    def saved_check(self):
        return LeaveCheck.objects.create(
            leave_request=self.leave_request(), job_type=JobType.PERMANENT, days=Decimal("1"),
            limit_days=Decimal("5"), balance_days=Decimal("8"), waiting_days=Decimal("0"),
        )

    def test_job_type_and_balance_may_each_be_blank(self):
        detail = EmployeeLeaveDetail.objects.create(employee=self.employee)
        self.assertEqual((detail.job_type, detail.balance_days), ("", None))

    def test_wrong_values_are_rejected(self):
        wrong = [
            (EmployeeLeaveDetail, {"employee": self.employee, "balance_days": Decimal("-0.5")}),
            (EmployeeLeaveDetail, {"employee": self.employee, "job_type": "intern"}),
            (JobTypeLeaveRule, {"job_type": JobType.OTHER, "max_days": Decimal("0")}),
            (JobTypeLeaveRule, {"job_type": "intern", "max_days": Decimal("1")}),
        ]
        for model, values in wrong:
            with self.subTest(values=values), self.assertRaises(ValidationError):
                model.objects.create(**values)

    def test_one_record_per_employee_job_type_and_date(self):
        twice = [
            (EmployeeLeaveDetail, {"employee": self.employee}),
            (JobTypeLeaveRule, {"job_type": JobType.OTHER, "max_days": Decimal("1")}),
            (PublicHoliday, {"date": date(2027, 1, 15), "name": "Demo holiday C"}),
        ]
        for model, values in twice:
            model.objects.create(**values)
            with self.subTest(model=model.__name__), self.assertRaises(ValidationError):
                model.objects.create(**values)

    def test_a_saved_check_cannot_be_changed(self):
        check = self.saved_check()
        check.days = Decimal("2")
        with self.assertRaisesMessage(ValidationError, "cannot be changed"):
            check.save()
        # A queryset update skips the model, so the database must refuse it too.
        with self.assertRaisesMessage(IntegrityError, "cannot be changed"), transaction.atomic():
            LeaveCheck.objects.update(days=Decimal("2"))
        self.assertEqual(LeaveCheck.objects.get().days, Decimal("1.0"))

    def test_a_saved_check_cannot_be_deleted(self):
        self.saved_check()
        with self.assertRaisesMessage(IntegrityError, "cannot be changed"), transaction.atomic():
            LeaveCheck.objects.all().delete()
        self.assertEqual(LeaveCheck.objects.count(), 1)

    def test_one_request_has_at_most_one_check(self):
        check = self.saved_check()
        with self.assertRaises(ValidationError):
            LeaveCheck.objects.create(
                leave_request=check.leave_request, job_type=JobType.PERMANENT, days=Decimal("1"),
                limit_days=Decimal("5"), balance_days=Decimal("8"), waiting_days=Decimal("0"),
            )
