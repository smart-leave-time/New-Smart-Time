"""PB-03 · The 168-hour weekly limit when hours are saved, sent (PB-04) and decided (PB-05).

Saving checks the limit directly. Sending and approval rely on two existing rules: the
database keeps the weekly total at 168 or less, and a total that differs from its
entries cannot be sent or decided.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.db import IntegrityError, transaction

from .models import Timesheet
from .reviews import decide_submission
from .submission import TOTAL_DIFFERS, review_version, send_week, submission_review
from .test_pb04_submission import SendCase
from .test_pb05_workflow import ReviewCase

OVER_WEEK = "This would exceed the weekly limit of 168 hours."


def total_above_the_limit(sheet):
    with transaction.atomic():
        Timesheet.objects.filter(pk=sheet.pk).update(total_hours=Decimal("168.01"))


class ImportedWeekTests(SendCase):
    """Imported weeks can carry opening hours, which have a weekly amount but no date."""

    def imported(self, hours):
        self.sheet = Timesheet.objects.create(
            timesheet_id="IMPORTED", employee=self.employee, week_start=date(2026, 12, 14),
            total_hours=Decimal(hours), status="draft",
        )

    def test_opening_hours_count_towards_168_when_saving_sending_and_approving(self):
        self.imported("144")
        self.manual("24", "2026-12-15")
        self.total("168")
        self.assertContains(self.manual("0.01", "2026-12-16"), OVER_WEEK)
        self.total("168")
        self.assertEqual(self.send().status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")
        event = self.sheet.submissions.get()
        decide_submission(self.employee.manager.user, self.sheet.timesheet_id, event.pk, "approved")
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), ("approved", Decimal("168")))

    def test_entries_above_168_hours_cannot_be_sent(self):
        self.imported("168")
        self.sheet.manual_entries.create(
            activity_date=date(2026, 12, 15), project_name="Portal",
            hours=Decimal("0.01"), save_id=uuid4(),
        )
        with self.assertRaises(IntegrityError):
            total_above_the_limit(self.sheet)
        self.sheet.refresh_from_db()
        review = submission_review(self.sheet)
        self.assertEqual(review["problems"], [TOTAL_DIFFERS])
        version = review_version(self.sheet, review)
        _, outcome, _ = send_week(self.employee.user, self.sheet.timesheet_id, version)
        self.assertEqual((outcome, self.sheet.submissions.count()), ("refused", 0))


class FullWeekTests(ReviewCase):
    """Seven days of 24 hours, saved and sent through the portal."""

    def e01_week(self):
        for day in range(7, 14):
            self.manual("24", f"2026-12-{day:02}")
        self.total("168")

    def test_exactly_168_hours_is_sent_and_approved(self):
        self.assertEqual(self.event.total_hours, Decimal("168"))
        with self.assertRaises(IntegrityError):
            total_above_the_limit(self.sheet)
        self.assertEqual(self.decision().status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), ("approved", Decimal("168")))

    def test_correcting_a_returned_week_cannot_pass_168_hours(self):
        self.returned()
        entry = self.sheet.manual_entries.get(activity_date=date(2026, 12, 7))
        self.assertContains(self.manual_correction(entry, hours="24.01"), OVER_WEEK)
        self.total("168")
        for hours, total in (("23", "167"), ("24", "168")):
            entry.refresh_from_db()
            self.assertContains(self.manual_correction(entry, hours=hours), "Manual entry corrected")
            self.total(total)
        self.submit()
        self.assertEqual(self.decision().status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "approved")
