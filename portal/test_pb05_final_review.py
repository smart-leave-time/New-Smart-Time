"""Targeted PR #18 regressions: complete cycles and ID-based latest selection."""

from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.urls import reverse

from .models import SubmissionSnapshot, Timesheet, TimesheetSubmission
from .reviews import STALE_REVIEW, decide_submission
from .submission import latest_submission, review_version, send_week, submission_review
from .test_pb05_workflow import ReviewCase


class SubmissionCycleReviewTests(ReviewCase):
    def resubmit_at(self, when):
        self.returned()
        old = self.event
        self.sheet.refresh_from_db()
        version = review_version(self.sheet, submission_review(self.sheet))
        with patch("django.utils.timezone.now", return_value=when):
            _, outcome, _ = send_week(self.employee.user, self.sheet.timesheet_id, version)
        self.assertEqual(outcome, "sent")
        self.sheet.refresh_from_db()
        self.event = self.sheet.submissions.order_by("-pk").first()
        return old, self.event

    def test_direct_returned_status_update_requires_a_new_submission(self):
        self.returned()
        before = self.snapshot()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=self.sheet.pk).update(status="pending_review")
        self.assertEqual(self.snapshot(), before)

    def test_raw_status_and_timestamp_update_cannot_leave_an_incomplete_cycle(self):
        self.returned()
        before = self.snapshot()
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(
                "UPDATE portal_timesheet SET status='pending_review', updated_at=%s WHERE id=%s",
                [connection.ops.adapt_datetimefield_value(self.moment + timedelta(seconds=1)), self.sheet.pk],
            )
        self.assertEqual(self.snapshot(), before)

    def test_returned_submission_insert_creates_pending_status_and_snapshot_together(self):
        self.returned()
        when = self.moment + timedelta(seconds=1)
        event = TimesheetSubmission(
            timesheet=self.sheet, submitted_by=self.employee.user,
            total_hours=self.sheet.total_hours, submitted_at=when,
        )
        TimesheetSubmission.objects.bulk_create([event])
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.updated_at), ("pending_review", when))
        self.assertEqual(self.sheet.submissions.count(), 2)
        self.assertEqual(event.snapshot.captured_at, when)
        self.assertEqual(event.snapshot.data["manual"][0]["hours"], "1.25")

    def test_snapshot_failure_rolls_back_resubmission_and_pending_transition(self):
        self.returned()
        before = self.snapshot()
        with connection.cursor() as cursor:
            cursor.execute("""CREATE TRIGGER pb05_test_snapshot_failure
                BEFORE INSERT ON portal_submissionsnapshot
                BEGIN SELECT RAISE(ABORT, 'simulated snapshot failure'); END""")
        try:
            version = review_version(self.sheet, submission_review(self.sheet))
            with self.assertRaises(IntegrityError):
                send_week(self.employee.user, self.sheet.timesheet_id, version)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("DROP TRIGGER pb05_test_snapshot_failure")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(SubmissionSnapshot.objects.count(), 1)

    def test_latest_submission_uses_cycle_id_when_clock_moves_backwards(self):
        old, current = self.resubmit_at(self.event.submitted_at - timedelta(minutes=1))
        self.assertGreater(current.pk, old.pk)
        self.assertLess(current.submitted_at, old.submitted_at)
        self.assertEqual(latest_submission(self.sheet).pk, current.pk)

    def test_manager_detail_and_history_agree_on_backdated_current_cycle(self):
        old, current = self.resubmit_at(self.event.submitted_at - timedelta(minutes=1))
        page = self.manager_client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertEqual(page.context["submission"].pk, current.pk)
        self.assertEqual(page.context["decision_form"]["submission_id"].value(), current.pk)
        self.assertEqual([event.pk for event in page.context["history"]], [old.pk, current.pk])

    def test_current_cycle_can_be_approved_despite_older_timestamp(self):
        old, current = self.resubmit_at(self.event.submitted_at - timedelta(minutes=1))
        with self.assertRaisesMessage(ValidationError, STALE_REVIEW):
            decide_submission(self.manager.user, self.sheet.timesheet_id, old.pk, "approved")
        review = decide_submission(self.manager.user, self.sheet.timesheet_id, current.pk, "approved")
        self.sheet.refresh_from_db()
        self.assertEqual((review.submission_id, self.sheet.status), (current.pk, "approved"))

    def test_equal_timestamps_still_allow_distinct_legitimate_cycles(self):
        old, current = self.resubmit_at(self.event.submitted_at)
        self.assertNotEqual(old.pk, current.pk)
        self.assertEqual(old.submitted_at, current.submitted_at)
        self.assertEqual(latest_submission(self.sheet).pk, current.pk)
        version = review_version(self.sheet, submission_review(self.sheet))
        _, outcome, _ = send_week(self.employee.user, self.sheet.timesheet_id, version)
        self.assertEqual(outcome, "locked")
        self.assertEqual(self.sheet.submissions.count(), 2)

    def test_invalid_sender_or_amount_cannot_create_returned_submission(self):
        self.returned()
        before = self.snapshot()
        for sender, total in ((self.other.user, self.sheet.total_hours), (self.employee.user, 99)):
            with self.subTest(sender=sender.pk, total=total):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    TimesheetSubmission.objects.bulk_create([TimesheetSubmission(
                        timesheet=self.sheet, submitted_by=sender, total_hours=total,
                        submitted_at=self.moment + timedelta(seconds=1),
                    )])
        self.assertEqual(self.snapshot(), before)

    def test_new_submission_cannot_reuse_an_older_cycle_id(self):
        self.returned()
        before = self.snapshot()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSubmission.objects.bulk_create([TimesheetSubmission(
                id=self.event.pk - 1, timesheet=self.sheet, submitted_by=self.employee.user,
                total_hours=self.sheet.total_hours, submitted_at=self.moment + timedelta(seconds=1),
            )])
        self.assertEqual(self.snapshot(), before)
