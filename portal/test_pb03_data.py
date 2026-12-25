"""PB-03 storage tests. No employee actions or automatic total updates here."""

from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase

from .test_pb05_fixtures import set_fixture_status
from .models import (
    ConfirmationStatus, EmployeeProfile, JiraTaskActivity, ManualTimesheetEntry,
    Timesheet, TimesheetStatus, TimesheetSuggestion,
)
from .suggestions import refresh_suggestions, week_summary
from .test_pb02_suggestions import CUTOFF


class EntryStorageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        call_command("load_pb02_data", stdout=StringIO())
        cls.monday = date(2026, 12, 7)
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.sheet = Timesheet.objects.create(
            timesheet_id="WEEK", employee=cls.employee, week_start=cls.monday, total_hours=0,
        )
        cls.other = Timesheet.objects.create(
            timesheet_id="OTHER", employee=EmployeeProfile.objects.get(employee_id="E02"),
            week_start=cls.monday, total_hours=0,
        )
        with patch("django.utils.timezone.now", return_value=CUTOFF):
            refresh_suggestions(cls.sheet)
        cls.task = cls.sheet.suggestions.get(source_reference_id="JT01", activity_date=cls.monday)

    def manual(self, **changes):
        values = dict(
            timesheet=self.sheet, activity_date=date(2026, 12, 8), project_name="Portal",
            hours=Decimal("1.25"), save_id=uuid4(),
        )
        values.update(changes)
        return ManualTimesheetEntry(**values)

    def test_new_suggestions_start_unconfirmed_even_with_final_values(self):
        row = TimesheetSuggestion(
            timesheet=self.other, activity_date=self.monday, source_type="jira",
            source_reference_id="JT09", activity_name="Review styles", project_name="Mobile",
            suggestion_label="hours_required", confirmation_status="confirmed",
            final_hours=1, final_project_name="Mobile",
        )
        with self.assertRaises(ValidationError):
            row.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.bulk_create([row])

    def test_stale_unconfirmed_copy_cannot_erase_a_decision(self):
        saved = self.sheet.suggestions.filter(pk=self.task.pk)
        saved.update(confirmation_status="rejected")
        with self.assertRaises(ValidationError):
            self.task.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            # Reopening a draft is allowed since 0020, but never together with other source values.
            saved.update(confirmation_status="unconfirmed", suggested_hours=9)
        self.assertEqual(saved.get().confirmation_status, "rejected")

    def test_corrected_values_keep_the_source_and_only_count_one_row(self):
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_hours = Decimal("2.50")
        self.task.final_project_name = "Test project"
        self.task.save()
        self.task.save()
        self.task.refresh_from_db()
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual((self.task.final_project_name, self.task.final_hours), ("Test project", Decimal("2.50")))
        self.assertEqual(self.sheet.suggestions.filter(confirmation_status="confirmed").count(), 1)
        friday = self.sheet.suggestions.get(source_reference_id="JT01", activity_date=date(2026, 12, 11))
        self.assertEqual(friday.confirmation_status, "unconfirmed")
        self.assertEqual(friday.suggested_hours, Decimal("1.50"))

    def test_rejection_and_confirmation_survive_source_changes_and_refresh(self):
        self.task.confirmation_status = ConfirmationStatus.CONFIRMED
        self.task.final_project_name = self.task.project_name
        self.task.final_hours = self.task.suggested_hours
        self.task.save()
        missing = self.sheet.suggestions.get(source_reference_id="JT02")
        missing.confirmation_status = ConfirmationStatus.REJECTED
        missing.save()
        JiraTaskActivity.objects.filter(task_id="JT02").update(has_activity=False)
        JiraTaskActivity.objects.filter(task_id="JT01").update(project_name="Changed", logged_hours=1)
        with patch("django.utils.timezone.now", return_value=CUTOFF):
            refresh_suggestions(self.sheet)
            refresh_suggestions(self.sheet)
        self.task.refresh_from_db()
        missing.refresh_from_db()
        self.assertEqual((self.task.confirmation_status, self.task.final_hours), ("confirmed", 3))
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        self.assertEqual(missing.confirmation_status, "rejected")
        self.assertIsNone(missing.final_hours)
        self.assertEqual(self.sheet.suggestions.count(), 9)
        self.assertEqual(week_summary(self.sheet)["unconfirmed_count"], 7)

    def test_invalid_decisions_fail_validation_and_database_checks(self):
        for state, hours, project in [
            ("confirmed", None, "Portal"), ("confirmed", 1, ""), ("confirmed", 1, "  "),
            ("confirmed", -1, "Portal"), ("confirmed", Decimal("1.234"), "Portal"),
            ("rejected", 2, "Portal"), ("unconfirmed", 1, ""), ("unknown", None, ""),
        ]:
            with self.subTest(state=state, hours=hours, project=project):
                self.task.confirmation_status = state
                self.task.final_hours = hours
                self.task.final_project_name = project
                with self.assertRaises(ValidationError):
                    self.task.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.sheet.suggestions.filter(pk=self.task.pk).update(
                        confirmation_status=state, final_hours=hours, final_project_name=project,
                    )

    def test_source_cannot_be_overwritten_during_or_after_review(self):
        row = self.sheet.suggestions.filter(pk=self.task.pk)
        self.task.confirmation_status = ConfirmationStatus.REJECTED
        self.task.suggested_hours = None
        with self.assertRaises(ValidationError):
            self.task.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            row.update(confirmation_status="rejected", suggested_hours=None)
        row.update(confirmation_status="rejected")
        for changes in ({"project_name": "Changed"}, {"warning_message": "Changed"}, {"activity_name": "X"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                row.update(**changes)
        with self.assertRaises(IntegrityError), transaction.atomic():
            row.delete()

    def test_manual_work_uses_the_sheet_owner_and_no_suggestion(self):
        entry = self.manual()
        entry.save()
        stored = self.sheet.manual_entries.get()
        self.assertEqual(stored.timesheet.employee, self.employee)
        self.assertEqual(stored.activity_date, date(2026, 12, 8))
        self.assertEqual((stored.project_name, stored.hours), ("Portal", Decimal("1.25")))
        self.assertFalse(self.other.manual_entries.exists())
        self.assertEqual(self.sheet.suggestions.count(), 9)
        with self.assertRaises(ProtectedError):
            self.sheet.delete()

    def test_missing_manual_fields_and_invalid_hours(self):
        for changes in [
            {"timesheet": None}, {"activity_date": None}, {"project_name": ""},
            {"project_name": "  "}, {"save_id": None}, {"hours": None}, {"hours": -1},
            {"hours": Decimal("0.001")}, {"hours": Decimal("1000.00")},
        ]:
            with self.subTest(changes=changes):
                with self.assertRaises(ValidationError):
                    self.manual(**changes).save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    ManualTimesheetEntry.objects.bulk_create([self.manual(**changes)])
        for hours in ("abc", "NaN", "Infinity"):
            with self.assertRaises(ValidationError):
                self.manual(hours=hours).save()

    def test_storage_accepts_zero_and_a_full_day(self):
        # The forms ask for more than zero. The storage limit is 24 hours for the whole day.
        for hours in (Decimal("0.00"), Decimal("12.00")):
            entry = self.manual(hours=hours)
            entry.save()
            entry.refresh_from_db()
            self.assertEqual(entry.hours, hours)
            self.task.confirmation_status = ConfirmationStatus.CONFIRMED
            self.task.final_project_name = "Portal"
            self.task.final_hours = hours
            self.task.save()
            self.task.refresh_from_db()
            self.assertEqual(self.task.final_hours, hours)

    def test_repeated_manual_identifier_is_unique_per_sheet(self):
        key = uuid4()
        self.manual(save_id=key).save()
        with self.assertRaises(ValidationError):
            self.manual(save_id=key).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ManualTimesheetEntry.objects.bulk_create([self.manual(save_id=key, hours=2)])
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))
        self.manual(save_id=key, timesheet=self.other).save()
        self.assertEqual(self.other.manual_entries.count(), 1)

    def test_manual_date_must_be_within_its_week(self):
        for day in (6, 14):
            entry = self.manual(activity_date=date(2026, 12, day))
            with self.assertRaises(ValidationError):
                entry.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                ManualTimesheetEntry.objects.bulk_create([entry])
        for day in (7, 13):
            self.manual(activity_date=date(2026, 12, day)).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.manual_entries.update(activity_date=date(2026, 12, 14))

    def test_entries_cannot_move_even_if_the_other_employee_has_the_same_source(self):
        JiraTaskActivity.objects.create(
            employee=self.other.employee, task_id="JT01", activity_date=self.monday,
            task_title="Other", project_name="Mobile", has_activity=True,
        )
        entry = self.manual()
        entry.save()
        for record in (entry, self.task):
            record.timesheet = self.other
            with self.assertRaises(ValidationError):
                record.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                type(record).objects.filter(pk=record.pk).update(timesheet=self.other)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.manual_entries.update(save_id=uuid4())

    def test_manual_only_sheet_keeps_its_owner_and_week(self):
        self.manual(timesheet=self.other).save()
        self.assertFalse(self.other.suggestions.exists())
        third = EmployeeProfile.objects.get(employee_id="E03")
        for change in [{"week_start": date(2026, 12, 14)}, {"employee": third}]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Timesheet.objects.filter(pk=self.other.pk).update(**change)

    def test_locked_sheets_reject_writes_even_with_cached_drafts(self):
        entry = self.manual()
        entry.save()
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), status)
            for record in (entry, self.manual(), self.task):
                with self.assertRaises(ValidationError):
                    record.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                ManualTimesheetEntry.objects.bulk_create([self.manual()])
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.manual_entries.update(hours=3)
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.manual_entries.all().delete()
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.suggestions.update(confirmation_status="rejected")
            with self.assertRaises(IntegrityError), transaction.atomic():
                self.sheet.suggestions.all().delete()

    def test_opening_amount_is_copied_once_on_fresh_import(self):
        self.assertEqual(self.sheet.opening_hours, 0)
        old = Timesheet.objects.get(timesheet_id="TS04")
        self.assertEqual((old.opening_hours, old.total_hours), (2, 2))
        old.total_hours = Decimal("3.25")
        old.save()
        call_command("load_demo_data", stdout=StringIO())
        old.refresh_from_db()
        self.assertEqual((old.opening_hours, old.total_hours), (2, Decimal("3.25")))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=old.pk).update(opening_hours=0)

    def test_worked_example_can_be_summed_without_changing_the_cached_total(self):
        self.sheet.suggestions.filter(source_reference_id="MT01").update(
            confirmation_status="confirmed", final_hours=Decimal("0.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(pk=self.task.pk).update(
            confirmation_status="confirmed", final_hours=Decimal("2.50"), final_project_name="Portal",
        )
        self.sheet.suggestions.filter(source_reference_id="JT02").update(confirmation_status="rejected")
        self.manual().save()
        confirmed = self.sheet.suggestions.filter(confirmation_status="confirmed")
        manual = self.sheet.manual_entries.all()
        self.sheet.refresh_from_db()
        total = self.sheet.opening_hours + sum(r.final_hours for r in confirmed) + sum(r.hours for r in manual)
        self.assertEqual(total, Decimal("4.25"))
        self.assertEqual(self.sheet.total_hours, 0)  # Recalculation belongs to a later stage.


class StorageMigrationTests(TransactionTestCase):
    def test_upgrade_preserves_existing_sheet_suggestion_and_triggers(self):
        previous = ("portal", "0004_pb02_integrity")
        current = ("portal", "0005_pb03_storage")
        executor = MigrationExecutor(connection)
        executor.migrate([previous])
        old = executor.loader.project_state([previous]).apps
        try:
            user = old.get_model("auth", "User").objects.create
            manager = old.get_model("portal", "ManagerProfile").objects.create(
                user=user(username="manager"), manager_id="M",
            )
            employee = old.get_model("portal", "EmployeeProfile").objects.create(
                user=user(username="employee"), employee_id="E", manager=manager,
            )
            monday = date(2026, 12, 7)
            sheet = old.get_model("portal", "Timesheet").objects.create(
                employee=employee, week_start=monday, total_hours=Decimal("2.75"), timesheet_id="OLD",
            )
            old.get_model("portal", "JiraTaskActivity").objects.create(
                employee=employee, activity_date=monday, task_id="TASK",
                task_title="Example", project_name="Portal", has_activity=True,
            )
            row = old.get_model("portal", "TimesheetSuggestion").objects.create(
                timesheet=sheet, activity_date=monday, source_type="jira", source_reference_id="TASK",
                activity_name="Example", project_name="Portal", suggestion_label="hours_required",
            )
            with connection.cursor() as cursor:
                cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
                triggers = dict(cursor.fetchall())
        finally:
            MigrationExecutor(connection).migrate([current])
            # Release the referenced task before Django flushes this test database.
            self.addCleanup(TimesheetSuggestion.objects.all().delete)
            # Later migrations (PB-11 onwards) must be restored for the tests that follow.
            self.addCleanup(lambda: MigrationExecutor(connection).migrate(
                MigrationExecutor(connection).loader.graph.leaf_nodes()
            ))

        stored = Timesheet.objects.get(pk=sheet.pk)
        self.assertEqual(stored.opening_hours, Decimal("2.75"))
        self.assertEqual(stored.total_hours, sheet.total_hours)
        self.assertEqual(stored.updated_at, sheet.updated_at)
        suggestion = stored.suggestions.get(pk=row.pk)
        self.assertEqual(suggestion.confirmation_status, "unconfirmed")
        self.assertIsNone(suggestion.final_hours)
        self.assertEqual(suggestion.final_project_name, "")
        self.assertFalse(stored.manual_entries.exists())
        with connection.cursor() as cursor:
            cursor.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")
            self.assertTrue(triggers.items() <= dict(cursor.fetchall()).items())
