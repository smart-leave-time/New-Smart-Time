"""PB-01: "Stores job type, leave balance, daily hours, leave rules, and holidays" (Product Backlog).

PB-01 only stores these values. Leave requests and the screens that use them belong to Sprint 2.
"""

from datetime import date
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import EmployeeProfile, EmployeeWorkingHours, Holiday, LeaveRule, ManagerProfile

MAXIMUM = "Maximum leave per request"


def load():
    out = StringIO()
    call_command("load_demo_data", stdout=out)
    return out.getvalue()


class LeaveDataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.first_run = load()
        call_command("load_pb02_data", stdout=StringIO())
        cls.e1 = EmployeeProfile.objects.get(employee_id="E01")

    def details(self):
        return list(EmployeeProfile.objects.order_by("employee_id").values_list(
            "employee_id", "employee_type", "leave_balance",
        ))

    def test_sample_values_are_stored(self):
        """The values of PB02-Sample-Data.xlsx, which agree with the job types in PB01/Sample-Data.xlsx."""
        self.assertEqual(self.details(), [
            ("E01", "permanent", 8), ("E02", "consultant", 3), ("E03", "project_based", 5),
        ])
        self.assertEqual(
            list(LeaveRule.objects.order_by("rule_id").values_list("rule_id", "employee_type", "name", "value", "unit")),
            [("R01", "permanent", MAXIMUM, 5, "working days"), ("R02", "consultant", MAXIMUM, 2, "working days"),
             ("R03", "project_based", MAXIMUM, 3, "working days"), ("R04", "other", MAXIMUM, 1, "working day")],
        )
        self.assertEqual(list(Holiday.objects.order_by("holiday_date").values_list("holiday_id", "holiday_date", "name")), [
            ("H01", date(2026, 12, 10), "Demo holiday A"), ("H02", date(2026, 12, 17), "Demo holiday B"),
        ])
        daily = EmployeeWorkingHours.objects.filter(employee__employee_id="E02").order_by("weekday")
        self.assertEqual(list(daily.values_list("working_hours", flat=True)), [6, 6, 6, 6, 4, 0, 0])

    def test_sample_values_are_never_presented_as_policy(self):
        self.assertFalse(LeaveRule.objects.filter(is_confirmed=True).exists())
        self.assertFalse(Holiday.objects.filter(is_confirmed=True).exists())

    def test_loading_again_adds_nothing_and_keeps_saved_values(self):
        self.assertIn("leave rules and holidays added: 12.", self.first_run)
        self.e1.employee_type, self.e1.leave_balance = "other", Decimal("2.50")
        self.e1.save()
        LeaveRule.objects.filter(rule_id="R01").update(value=9, is_confirmed=True)
        Holiday.objects.filter(holiday_id="H01").update(name="Real holiday")
        self.assertIn("leave rules and holidays added: 0.", load())
        self.assertEqual(self.details()[0], ("E01", "other", Decimal("2.50")))
        self.assertEqual(LeaveRule.objects.get(rule_id="R01").value, 9)
        self.assertEqual(Holiday.objects.get(holiday_id="H01").name, "Real holiday")

    def test_accounts_from_before_this_change_are_completed(self):
        EmployeeProfile.objects.update(employee_type=None, leave_balance=None)
        EmployeeProfile.objects.filter(employee_id="E01").update(leave_balance=0)  # Zero is a real balance.
        self.assertIn("leave rules and holidays added: 5.", load())
        self.assertEqual(self.details()[0], ("E01", "permanent", 0))

    def test_a_conflicting_holiday_is_reported_and_nothing_is_saved(self):
        Holiday.objects.all().delete()
        LeaveRule.objects.all().delete()
        Holiday.objects.create(holiday_id="X1", holiday_date=date(2026, 12, 10), name="Already saved")
        with self.assertRaisesMessage(CommandError, "Sample leave data conflicts with saved data"):
            load()
        self.assertEqual((LeaveRule.objects.count(), Holiday.objects.count()), (0, 1))

    def test_a_new_account_may_have_unknown_values(self):
        user = get_user_model().objects.create_user("E77")
        employee = EmployeeProfile.objects.create(
            user=user, employee_id="E77", manager=ManagerProfile.objects.get(manager_id="M01"),
        )
        employee.refresh_from_db()
        self.assertEqual((employee.employee_type, employee.leave_balance), (None, None))

    def test_invalid_details_are_refused_by_django_and_by_the_database(self):
        manager = ManagerProfile.objects.get(manager_id="M01")
        for number, (field, value) in enumerate((("employee_type", "robot"), ("leave_balance", Decimal("-0.50")))):
            with self.subTest(field=field):
                self.e1.refresh_from_db()
                setattr(self.e1, field, value)
                with self.assertRaises(ValidationError):
                    self.e1.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    EmployeeProfile.objects.filter(pk=self.e1.pk).update(**{field: value})
                user = get_user_model().objects.create_user(f"NEW{number}")
                with self.assertRaises(IntegrityError), transaction.atomic():
                    EmployeeProfile.objects.bulk_create([EmployeeProfile(
                        user=user, employee_id=f"NEW{number}", manager=manager, **{field: value},
                    )])

    def test_invalid_rules_and_holidays_are_refused_by_django_and_by_the_database(self):
        rule = {"rule_id": "R09", "employee_type": "other", "name": "Notice", "value": 1, "unit": "days"}
        holiday = {"holiday_id": "H09", "holiday_date": date(2026, 12, 25), "name": "Demo holiday C"}
        for model, values in (
            (LeaveRule, {**rule, "rule_id": "R01"}), (LeaveRule, {**rule, "employee_type": "robot"}),
            (LeaveRule, {**rule, "value": -1}), (LeaveRule, {**rule, "name": MAXIMUM}),
            (Holiday, {**holiday, "holiday_id": "H01"}), (Holiday, {**holiday, "holiday_date": date(2026, 12, 10)}),
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValidationError):
                    model(**values).save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.bulk_create([model(**values)])
        LeaveRule(**rule).save()
        Holiday(**holiday).save()

    def test_admin_edits_account_details_but_only_shows_rules_and_holidays(self):
        """The backlog leaves the HR screens for leave rules and holidays out of the MVP."""
        self.client.force_login(get_user_model().objects.create_superuser("hr-admin"))
        page = reverse("admin:portal_employeeprofile_change", args=[self.e1.pk])
        self.assertContains(self.client.get(page), "Job type")
        self.client.post(page, {"manager": self.e1.manager_id, "employee_type": "consultant", "leave_balance": "6.5"})
        self.e1.refresh_from_db()
        self.assertEqual((self.e1.employee_type, self.e1.leave_balance), ("consultant", Decimal("6.50")))
        for row in (LeaveRule.objects.first(), Holiday.objects.first()):
            name = row._meta.model_name
            with self.subTest(model=name):
                self.assertContains(self.client.get(reverse(f"admin:portal_{name}_changelist")), "to confirm")
                change = reverse(f"admin:portal_{name}_change", args=[row.pk])
                self.assertEqual(self.client.get(change).status_code, 200)
                self.assertEqual(self.client.post(change, {"name": "Changed"}).status_code, 403)
                self.assertEqual(self.client.get(reverse(f"admin:portal_{name}_add")).status_code, 403)
                delete = reverse(f"admin:portal_{name}_delete", args=[row.pk])
                self.assertEqual(self.client.post(delete, {"post": "yes"}).status_code, 403)
