"""Regression tests for the five PB04 review findings. All data is isolated."""
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, OperationalError, ProgrammingError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.urls import reverse

from .models import (
    EmployeeProfile, EmployeeWorkingHours, LegacyPendingSheet, ManagerProfile, Timesheet,
    TimesheetStatus, TimesheetSubmission,
)
from .submission import SEND_FAILED, SEND_UNCERTAIN, WEEK_CHANGED
from .test_pb04_submission import SendCase


class RecordGuards(SendCase):
    def setUp(self):
        super().setUp()
        self.old = Timesheet.objects.get(timesheet_id="TS04")
        self.send(self.old)
        self.old.refresh_from_db()
        self.event = self.old.submissions.get()
        self.rows = Timesheet.objects.filter(pk=self.old.pk)

    def test_save_cannot_change_submitted_total_and_manager_amount(self):
        self.old.total_hours = Decimal("3.00")
        with self.assertRaises(ValidationError):
            self.old.save()
        detail = self.signed_in(self.employee.manager.user).get(
            reverse("portal:timesheet_detail", args=["TS04"])
        )
        self.assertContains(detail, "2.00")
        self.assertEqual(self.rows.get().total_hours, self.event.total_hours)

    def test_update_cannot_replace_owner_week_status_time_or_amount(self):
        changes = {
            "employee": self.other, "week_start": date(2026, 11, 16), "timesheet_id": "OTHER",
            "status": "draft", "updated_at": self.old.updated_at + timedelta(seconds=1),
            "created_at": self.old.created_at + timedelta(seconds=1), "total_hours": 3,
        }
        for field, value in changes.items():
            with self.subTest(field=field), self.assertRaises(IntegrityError), transaction.atomic():
                self.rows.update(**{field: value})
        self.assertEqual(self.rows.get().status, TimesheetStatus.PENDING)

    def test_bulk_update_and_direct_delete(self):
        self.old.total_hours = Decimal("3.00")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.bulk_update([self.old], ["total_hours"])
        with self.assertRaises(ProtectedError):
            self.rows.delete()
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("DELETE FROM portal_timesheet WHERE id = %s", [self.old.pk])
        self.assertEqual(self.rows.get().total_hours, Decimal("2"))

    def test_replacement_insert_cannot_overwrite_sent_week(self):
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("INSERT OR REPLACE INTO portal_timesheet SELECT * "
                           "FROM portal_timesheet WHERE id = %s", [self.old.pk])

    def test_sender_cannot_be_detached_or_cascaded(self):
        with self.assertRaises(ProtectedError):
            self.employee.user.delete()
        from django.contrib.auth import get_user_model
        replacement = get_user_model().objects.create_user("replacement")
        with self.assertRaises(IntegrityError), transaction.atomic():
            EmployeeProfile.objects.filter(pk=self.employee.pk).update(user=replacement)

    def test_draft_work_still_saves_and_submits(self):
        self.manual("1.25")
        self.send()
        self.assertEqual(self.sheet.submissions.get().total_hours, Decimal("1.25"))
        self.assertEqual(self.old.submissions.count(), 1)

    def test_history_delete_instance_and_queryset(self):
        for action in (self.event.delete, self.old.submissions.all().delete):
            with self.assertRaises(IntegrityError), transaction.atomic():
                action()
        self.assertEqual(self.old.submissions.get().pk, self.event.pk)

    def test_history_bulk_update_and_replacement(self):
        self.event.submitted_at += timedelta(seconds=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSubmission.objects.bulk_update([self.event], ["submitted_at"])
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("INSERT OR REPLACE INTO portal_timesheetsubmission "
                           "SELECT * FROM portal_timesheetsubmission WHERE id = %s", [self.event.pk])

    def test_duplicate_and_conflicting_event_denied(self):
        for user, hours in [(self.employee.user, "2.00"), (self.other.user, "8.00")]:
            event = TimesheetSubmission(
                timesheet=self.old, submitted_by=user, total_hours=hours, submitted_at=self.old.updated_at,
            )
            with self.assertRaises(ValidationError):
                event.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                TimesheetSubmission.objects.bulk_create([event])

    def test_draft_cannot_receive_bulk_history(self):
        event = TimesheetSubmission(timesheet=self.sheet, submitted_by=self.employee.user,
                                    total_hours=1, submitted_at=self.sheet.updated_at)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSubmission.objects.bulk_create([event])

    def test_insert_validates_first_event_identity_time_and_total(self):
        self.manual("1.25")
        Timesheet.objects.filter(pk=self.sheet.pk).update(status="pending_review")
        self.sheet.refresh_from_db()
        data = dict(timesheet=self.sheet, submitted_by=self.employee.user,
                    total_hours=Decimal("1.25"), submitted_at=self.sheet.updated_at)
        for change in (dict(submitted_by=self.other.user), dict(total_hours=2),
                       dict(submitted_at=self.sheet.updated_at - timedelta(minutes=1))):
            event = TimesheetSubmission(**(data | change))
            with self.subTest(change=change):
                with self.assertRaises(ValidationError):
                    event.save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    TimesheetSubmission.objects.bulk_create([event])

    def test_inconsistent_work_cannot_back_an_event(self):
        Timesheet.objects.filter(pk=self.sheet.pk).update(status="pending_review", total_hours=1)
        self.sheet.refresh_from_db()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSubmission.objects.bulk_create([TimesheetSubmission(
                timesheet=self.sheet, submitted_by=self.employee.user,
                total_hours=1, submitted_at=self.sheet.updated_at,
            )])

    def test_seed_marks_only_legacy_weeks_and_never_makes_fake_events(self):
        call_command("load_demo_data", stdout=StringIO())
        self.assertEqual(set(LegacyPendingSheet.objects.values_list("timesheet__timesheet_id", flat=True)),
                         {"TS01", "TS02", "TS03"})
        self.assertEqual(TimesheetSubmission.objects.count(), 1)
        call_command("check_records", stdout=StringIO())


class HistoryDiagnostics(SendCase):
    def report(self, *messages):
        out = StringIO()
        with self.assertRaises(CommandError):
            call_command("check_records", stdout=out)
        for message in messages:
            self.assertIn(message, out.getvalue())

    def test_missing_event_while_legacy_records_stay_readable(self):
        Timesheet.objects.filter(pk=self.sheet.pk).update(status="pending_review")
        self.report("missing submission evidence")
        self.assertFalse(self.sheet.submissions.exists())

    def test_damaged_history_diagnostics_do_not_repair(self):
        # Simulate a damaged import only in this TestCase's rolled-back transaction.
        self.e01_week()
        self.send()
        with connection.cursor() as cursor:
            cursor.execute("DROP TRIGGER pb04_submission_insert")
            cursor.execute("DROP TRIGGER pb04_submission_update")
            # Simulate a corrupt external import without auto-capturing a valid
            # snapshot. The PB05 trigger would correctly reject this corruption.
            cursor.execute("DROP TRIGGER pb05_capture_submission")
            cursor.execute("INSERT INTO portal_timesheetsubmission "
                           "(timesheet_id, submitted_by_id, total_hours, submitted_at) "
                           "VALUES (%s, %s, 5, 'invalid')", [self.sheet.pk, self.other.user_id])
        self.report("duplicate submission", "incorrect submission employee",
                    "incorrect submission amount", "invalid submission timestamp")
        self.assertEqual(self.sheet.submissions.count(), 2)

    def test_wrong_event_state(self):
        self.e01_week()
        self.send()
        with connection.cursor() as cursor:
            cursor.execute("DROP TRIGGER pb04_sheet_update")
        Timesheet.objects.filter(pk=self.sheet.pk).update(status="draft")
        self.report("invalid week state")

    def test_missing_evidence_after_damaged_import(self):
        self.e01_week()
        self.send()
        with connection.cursor() as cursor:
            cursor.execute("DROP TRIGGER pb04_submission_delete")
            cursor.execute("DROP TRIGGER pb05_snapshot_delete")
            cursor.execute("DELETE FROM portal_submissionsnapshot WHERE submission_id IN (SELECT id FROM portal_timesheetsubmission WHERE timesheet_id = %s)", [self.sheet.pk])
        self.sheet.submissions.all().delete()
        self.report("missing submission evidence")


class StaleReviewTests(SendCase):
    def setUp(self):
        super().setUp()
        self.old = Timesheet.objects.get(timesheet_id="TS04")
        self.data = {"version": self.review(self.old).context["version"]}

    def stale(self):
        page = self.client.post(self.send_url(self.old), self.data, follow=True)
        self.assertContains(page, WEEK_CHANGED)
        self.old.refresh_from_db()
        self.assertEqual(self.old.status, "draft")
        self.assertFalse(self.old.submissions.exists())
        return page

    def test_changed_manager_requires_fresh_confirmation(self):
        manager = ManagerProfile.objects.get(manager_id="M02")
        EmployeeProfile.objects.filter(pk=self.employee.pk).update(manager=manager)
        page = self.stale()
        self.assertEqual(page.context["manager"], manager)
        self.send(self.old)
        self.assertEqual(self.old.submissions.count(), 1)
        self.assertContains(self.signed_in(manager.user).get("/manager/"), "TS04")

    def test_changed_opening_only_week(self):
        monday = date(2026, 11, 16)
        Timesheet.objects.filter(pk=self.old.pk).update(week_start=monday)
        page = self.stale()
        self.assertEqual(page.context["week_start"], monday)

    def test_changed_schedule(self):
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=0).update(working_hours=6)
        self.stale()

    def test_changed_owner_loses_access(self):
        Timesheet.objects.filter(pk=self.old.pk).update(employee=self.other)
        self.assertEqual(self.client.post(self.send_url(self.old), self.data).status_code, 403)
        self.assertFalse(self.old.submissions.exists())

    def test_missing_or_invalid_version_and_method(self):
        for invalid in ({}, {"version": "outdated"}):
            self.data = invalid
            self.stale()
        self.assertEqual(self.client.put(self.send_url(self.old)).status_code, 405)

    def test_unchanged_summary_sends_once(self):
        for _ in range(2):
            self.assertEqual(self.client.post(self.send_url(self.old), self.data).status_code, 302)
        self.assertEqual(self.old.submissions.count(), 1)


class SendRecoveryTests(SendCase):
    def setUp(self):
        super().setUp()
        self.e01_week()
        self.data = {"version": self.review().context["version"]}

    def post(self):
        return self.client.post(self.send_url(), self.data, follow=True)

    def test_non_lock_error_rolls_back_without_retry_or_disclosure(self):
        before = self.snapshot()
        with patch("portal.submission.record_submission", side_effect=OperationalError("private-data")) as op, \
                self.assertLogs("portal.views") as logs:
            answer = self.post()
        self.assertEqual(op.call_count, 1)
        self.assertEqual(before, self.snapshot())
        self.assertContains(answer, SEND_FAILED)
        self.assertNotContains(answer, "private-data")
        self.assertNotIn("private-data", str(logs.output))

    def test_success_has_no_refresh_failure_window(self):
        with patch.object(Timesheet, "refresh_from_db", side_effect=OperationalError("read failure")) as read:
            page = self.post()
        read.assert_not_called()
        self.assertContains(page, "was sent to your manager")
        self.assertEqual(self.sheet.submissions.count(), 1)

    def test_uncertain_commit_gives_neutral_feedback_without_retry(self):
        @contextmanager
        def lost_acknowledgement():
            with transaction.atomic():
                yield
            raise OperationalError("connection lost")

        with patch("portal.submission.transaction") as db, self.assertLogs("portal.views"):
            db.atomic.side_effect = lost_acknowledgement
            page = self.post()
        self.assertEqual(db.atomic.call_count, 1)
        self.assertContains(page, SEND_UNCERTAIN)
        self.assertContains(page, "Pending review")
        self.assertNotContains(page, SEND_FAILED)
        self.post()
        self.assertEqual(self.sheet.submissions.count(), 1)

    def test_single_transient_lock_then_success(self):
        from .submission import record_submission
        calls = 0

        def retry(*args):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise OperationalError("database is locked")
            return record_submission(*args)

        with patch("portal.submission.record_submission", side_effect=retry), patch("portal.views.sleep"):
            self.assertContains(self.post(), "Pending review")
        self.assertEqual(calls, 2)
        self.assertEqual(self.sheet.submissions.count(), 1)

    def test_programming_error_is_not_hidden(self):
        with patch("portal.submission.lock_week", side_effect=ProgrammingError("programming bug")):
            with self.assertRaises(ProgrammingError):
                self.post()
        self.assertFalse(self.sheet.submissions.exists())
