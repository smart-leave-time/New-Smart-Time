"""PB-07 · Q9: the portal administrator edits job types and balances. The rest is view only."""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import (
    EmployeeLeaveDetail, EmployeeProfile, JobType, JobTypeLeaveRule, LeaveCheck, LeaveDuration,
    LeaveRequest, PublicHoliday,
)
from .test_pb07_data import load_sample


def page(model, name, *args):
    return reverse(f"admin:portal_{model._meta.model_name}_{name}", args=args)


class LeaveAdminTests(TestCase):
    def setUp(self):
        load_sample()
        self.client.force_login(get_user_model().objects.create_superuser("admin-test"))
        self.ravi = EmployeeLeaveDetail.objects.get(employee__employee_id="E01")

    def change(self, detail, **values):
        return self.client.post(page(EmployeeLeaveDetail, "change", detail.pk), values)

    def test_the_administrator_can_change_the_job_type_and_balance(self):
        response = self.change(self.ravi, job_type=JobType.CONSULTANT, balance_days="6.5")
        self.assertRedirects(response, page(EmployeeLeaveDetail, "changelist"))
        self.ravi.refresh_from_db()
        self.assertEqual((self.ravi.job_type, self.ravi.balance_days), (JobType.CONSULTANT, Decimal("6.5")))

    def test_the_administrator_can_record_them_for_an_employee(self):
        self.ravi.delete()
        response = self.client.post(page(EmployeeLeaveDetail, "add"), {
            "employee": self.ravi.employee.pk, "job_type": JobType.PERMANENT, "balance_days": "8",
        })
        self.assertRedirects(response, page(EmployeeLeaveDetail, "changelist"))
        self.assertEqual(
            EmployeeLeaveDetail.objects.get(employee__employee_id="E01").balance_days, Decimal("8.0"),
        )

    def test_a_record_cannot_be_moved_to_another_employee(self):
        other = EmployeeProfile.objects.get(employee_id="E02")
        self.change(self.ravi, employee=other.pk, job_type=JobType.PERMANENT, balance_days="8")
        self.ravi.refresh_from_db()
        self.assertEqual(self.ravi.employee.employee_id, "E01")

    def test_rules_holidays_requests_and_checks_are_view_only(self):
        request = LeaveRequest.objects.create(
            reference="LR04", employee=self.ravi.employee, duration=LeaveDuration.FULL,
            submission_id="00000000-0000-0000-0000-000000000001",
            start_date=date(2027, 1, 8), end_date=date(2027, 1, 8),
        )
        check = LeaveCheck.objects.create(
            leave_request=request, job_type=JobType.PERMANENT, days=Decimal("1"),
            limit_days=Decimal("5"), balance_days=Decimal("8"), waiting_days=Decimal("0"),
        )
        records = [JobTypeLeaveRule.objects.first(), PublicHoliday.objects.first(), request, check]
        for record in records:
            model = type(record)
            with self.subTest(model=model.__name__):
                count = model.objects.count()
                self.assertEqual(self.client.get(page(model, "changelist")).status_code, 200)
                self.assertEqual(self.client.get(page(model, "change", record.pk)).status_code, 200)
                self.assertEqual(self.client.get(page(model, "add")).status_code, 403)
                self.assertEqual(self.client.post(page(model, "change", record.pk), {}).status_code, 403)
                self.assertEqual(
                    self.client.post(page(model, "delete", record.pk), {"post": "yes"}).status_code, 403,
                )
                self.assertEqual(model.objects.count(), count)
