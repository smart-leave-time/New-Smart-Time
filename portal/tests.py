from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from .models import EmployeeProfile, ManagerProfile, Timesheet, TimesheetStatus
from .test_pb05_fixtures import set_fixture_status

User = get_user_model()


class EnvironmentTest(TestCase):
    def test_user_creation(self):
        user = User.objects.create_user(username="test_employee")
        self.assertEqual(user.username, "test_employee")

    def test_account_conflict_rolls_back_import(self):
        User.objects.create_user(username="E03")
        with self.assertRaises(CommandError):
            call_command("load_demo_data")
        self.assertEqual(User.objects.count(), 1)
        self.assertFalse(ManagerProfile.objects.exists())


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.sheet = Timesheet.objects.get(timesheet_id="TS01")

    def test_workbook(self):
        self.assertFalse(any(u.has_usable_password() for u in User.objects.all()))
        self.assertCountEqual(
            Timesheet.objects.values_list(
                "timesheet_id", "employee__employee_id", "employee__manager__manager_id",
                "week_start", "total_hours", "status",
            ),
            [
                ("TS01", "E01", "M01", date(2026, 11, 30), 6, "pending_review"),
                ("TS02", "E02", "M01", date(2026, 11, 30), 4, "pending_review"),
                ("TS03", "E03", "M02", date(2026, 11, 30), 7, "pending_review"),
                ("TS04", "E01", "M01", date(2026, 11, 23), 2, "draft"),
            ],
        )

    def test_reload_preserves_edits(self):
        self.sheet.total_hours = 8
        self.sheet.status = TimesheetStatus.APPROVED
        # An intentionally imported legacy record tests loader preservation;
        # PB05 correctly forbids turning this legacy pending row into approval.
        set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), TimesheetStatus.APPROVED,
                           total_hours=8)
        self.employee.manager = ManagerProfile.objects.get(manager_id="M02")
        self.employee.save()
        user = self.employee.user
        user.first_name = "Edited"
        user.save()
        call_command("load_demo_data", stdout=StringIO())
        models = (User, ManagerProfile, EmployeeProfile, Timesheet)
        self.assertEqual([m.objects.count() for m in models], [5, 2, 3, 4])
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.total_hours, 8)
        self.assertEqual(self.sheet.status, "approved")
        self.assertEqual(self.sheet.employee.manager.manager_id, "M02")
        self.assertEqual(self.sheet.employee.user.first_name, "Edited")

    def test_exclusive_roles(self):
        with self.assertRaises(ValidationError):
            ManagerProfile.objects.create(manager_id="M03", user=self.employee.user)
        with self.assertRaises(ValidationError):
            EmployeeProfile.objects.create(
                employee_id="E04", user=self.employee.manager.user, manager=self.employee.manager
            )

    def test_required_manager_and_protection(self):
        with self.assertRaises(ProtectedError):
            self.employee.manager.delete()
        with self.assertRaises(ProtectedError):
            self.employee.delete()
        self.employee.manager = None
        with self.assertRaises(ValidationError):
            self.employee.save()

    def test_valid_statuses_and_timestamps(self):
        self.assertEqual(Timesheet().status, "draft")
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        created = self.sheet.created_at
        for index, status in enumerate(("draft", "pending_review", "approved", "rejected")):
            # Validate historical status values on an unsaved import. Actual
            # transitions now belong to PB04/PB05, and timestamp edits use a draft.
            Timesheet(employee=self.employee, timesheet_id=f"VALID-{index}",
                      week_start=date(2026, 1, 5) + timedelta(weeks=index),
                      total_hours=0, status=status).full_clean()
            later = self.sheet.updated_at + timedelta(seconds=1)
            with patch("django.utils.timezone.now", return_value=later):
                self.sheet.save()
            self.sheet.refresh_from_db()
            self.assertEqual(self.sheet.created_at, created)
            self.assertEqual(self.sheet.updated_at, later)

    def test_database_constraints(self):
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        for change in [
            {"total_hours": -1}, {"total_hours": 169}, {"status": "unknown"},
            {"week_start": date(2026, 12, 1)}, {"week_start": date(2026, 11, 30)},
            {"timesheet_id": "TS02"},
        ]:
            with self.subTest(change=change), self.assertRaises(IntegrityError), transaction.atomic():
                Timesheet.objects.filter(pk=self.sheet.pk).update(**change)

    def test_workbook_accounts_and_repeated_imports(self):
        for _ in range(2):
            output = StringIO()
            call_command("load_demo_data", stdout=output)
            self.assertIn("created: 0", output.getvalue())
        self.assertEqual(
            {u.username: u.get_full_name() for u in User.objects.all()},
            {
                "E01": "Ravi Perera", "E02": "Maya Fernando", "E03": "Dev Costa",
                "M01": "Anu Silva", "M02": "Isha Dias",
            },
        )

    def test_reporting_and_ownership(self):
        manager = self.employee.manager
        self.assertCountEqual(
            manager.employees.values_list("employee_id", flat=True), ["E01", "E02"]
        )
        self.assertCountEqual(
            self.employee.timesheets.values_list("timesheet_id", flat=True),
            ["TS01", "TS04"],
        )
        with self.assertRaises(ProtectedError):
            manager.user.delete()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=self.sheet.pk).update(employee=None)

    def test_duplicate_codes_and_accounts(self):
        for profile, other, field in [
            (self.employee, EmployeeProfile.objects.get(employee_id="E02"), "employee_id"),
            (self.employee.manager, ManagerProfile.objects.get(manager_id="M02"), "manager_id"),
        ]:
            for key in (field, "user"):
                with self.subTest(key=key, profile=profile):
                    with self.assertRaises(IntegrityError), transaction.atomic():
                        type(profile).objects.filter(pk=profile.pk).update(
                            **{key: getattr(other, key)}
                        )

    def test_role_conflicts_on_bulk_insert(self):
        manager = self.employee.manager
        for profile in [
            ManagerProfile(user=self.employee.user, manager_id="M03"),
            EmployeeProfile(user=manager.user, employee_id="E04", manager=manager),
        ]:
            with self.subTest(profile=profile):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    type(profile).objects.bulk_create([profile])

    def test_role_conflicts_on_update(self):
        manager = self.employee.manager
        for profile, user in [(manager, self.employee.user), (self.employee, manager.user)]:
            with self.subTest(profile=profile):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    type(profile).objects.filter(pk=profile.pk).update(user=user)

    def test_hours_boundaries_and_round_trip(self):
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        for hours in map(Decimal, ["0", "7.55", "168"]):
            self.sheet.total_hours = hours
            self.sheet.save()
            self.sheet.refresh_from_db()
            self.assertEqual(self.sheet.total_hours, hours)

    def test_hours_precision(self):
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        self.sheet.total_hours = Decimal("7.555")
        with self.assertRaises(ValidationError):
            self.sheet.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=Decimal("7.555"))
        self.sheet.pk = None
        self.sheet.timesheet_id = "TS05"
        self.sheet.week_start = date(2026, 12, 7)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.bulk_create([self.sheet])

    def test_renamed_sheet_conflict_preserves_data(self):
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        self.sheet.timesheet_id = "TS90"
        self.sheet.save()
        with self.assertRaisesMessage(CommandError, "TS04 conflicts"):
            call_command("load_demo_data")
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.timesheet_id, "TS90")
        self.assertEqual(Timesheet.objects.count(), 4)

    def test_account_mismatch_preserves_edits(self):
        other = User.objects.create_user(username="another")
        self.employee.user = other
        self.employee.save()
        with self.assertRaisesMessage(CommandError, "E01 is linked"):
            call_command("load_demo_data")
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.user, other)

    def test_admin_configuration(self):
        for obj, field in [
            (self.employee, "employee_id"),
            (self.employee.manager, "manager_id"),
            (self.sheet, "timesheet_id"),
        ]:
            config = admin.site.get_model_admin(type(obj))
            self.assertTrue(config.search_fields)
            self.assertTrue(config.list_filter)
            self.assertIn(field, config.list_display)
            self.assertIn(field, config.get_readonly_fields(None, obj))
            if isinstance(obj, Timesheet):
                self.assertFalse(config.has_add_permission(None))
            else:
                self.assertIn("user", config.get_readonly_fields(None, obj))
                self.assertEqual(config.get_readonly_fields(None), ())
