"""PB-03 · The 24-hour daily limit when a week is sent (PB-04) and decided (PB-05).

The limit while hours are saved is tested in test_pb03_manual and test_pb05_workflow.
Hours saved before that limit existed can still be above it. These tests write such
hours directly, because the portal no longer accepts them.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client
from django.urls import reverse

from .models import ManagerProfile, SubmissionSnapshot, Timesheet, TimesheetReview
from .reviews import decide_submission
from .submission import TOTAL_DIFFERS, review_version, send_week, submission_review
from .test_pb04_submission import SendCase
from .test_pb05_workflow import ReviewCase

MONDAY = "Monday 7 December has 24.01 recorded hours. The daily limit is 24 hours."
WEDNESDAY = "Wednesday 9 December has 30.00 recorded hours. The daily limit is 24 hours."
BLOCKED = "This week cannot be approved. Return it for correction."


class LegacyHours:
    def legacy(self, day, hours):
        """Add a December entry as saved before the limit, and keep the weekly total right."""
        self.sheet.manual_entries.create(
            activity_date=date(2026, 12, day), project_name="Portal",
            hours=Decimal(hours), save_id=uuid4(),
        )
        self.sheet.refresh_from_db()
        Timesheet.objects.filter(pk=self.sheet.pk).update(
            total_hours=self.sheet.total_hours + Decimal(hours),
        )

    def state(self):
        self.sheet.refresh_from_db()
        return self.sheet.status, self.sheet.submissions.count()


class SubmissionLimitTests(LegacyHours, SendCase):
    def forged_post(self):
        """Post a correctly signed form for a week whose page offers no Send button."""
        sheet = Timesheet.objects.get(pk=self.sheet.pk)
        return self.client.post(self.send_url(), {"version": self.current_version(sheet)}, follow=True)

    def test_pages_forged_post_and_service_refuse_a_day_above_24_hours(self):
        self.legacy(9, "30")
        review = self.review()
        self.assertEqual(review.context["problems"], [WEDNESDAY])
        self.assertNotContains(review, 'name="version"')
        week = self.client.get(self.week, {"date": self.monday})
        self.assertContains(week, WEDNESDAY)
        self.assertNotContains(week, "Review and send")
        self.assertContains(self.forged_post(), WEDNESDAY)
        sheet = Timesheet.objects.get(pk=self.sheet.pk)
        version = review_version(sheet, submission_review(sheet))
        _, outcome, message = send_week(self.employee.user, sheet.timesheet_id, version)
        self.assertEqual((outcome, message), ("refused", WEDNESDAY))
        self.assertEqual(self.state(), ("draft", 0))

    def test_confirmed_and_manual_hours_together_allow_24_and_no_more(self):
        self.act(self.task)  # 3.00 confirmed hours on 7 December.
        self.legacy(7, "21")
        self.assertEqual(self.review().context["problems"], [])
        self.legacy(7, "0.01")
        self.assertEqual(self.review().context["problems"], [MONDAY])
        self.sheet.manual_entries.filter(hours=Decimal("0.01")).delete()
        Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=Decimal("24"))
        self.send()
        self.assertEqual(self.state(), ("pending_review", 1))

    def test_each_day_above_the_limit_has_its_own_message(self):
        self.act(self.task)
        self.legacy(7, "21.01")
        self.legacy(9, "30")
        self.legacy(10, "24")
        self.assertEqual(self.review().context["problems"], [MONDAY, WEDNESDAY])
        page = self.forged_post()
        self.assertContains(page, MONDAY)
        self.assertContains(page, WEDNESDAY)
        self.assertEqual(self.state(), ("draft", 0))

    def test_total_mismatch_is_reported_before_the_daily_limit(self):
        self.legacy(9, "30")
        Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=Decimal("31"))
        self.assertEqual(self.review().context["problems"], [TOTAL_DIFFERS])


class PendingWeek(LegacyHours, ReviewCase):
    """A week with 4.25 hours, plus `added` hours, that is already waiting for the manager."""

    added = ()

    def setUp(self):
        # The week was sent before the limit existed, so sending did not check it.
        with patch("portal.submission.daily_limit_problems", return_value=[]):
            super().setUp()

    def e01_week(self):
        super().e01_week()
        for day, hours in self.added:
            self.legacy(day, hours)

    def facts(self):
        """Everything a refused approval must leave alone."""
        self.sheet.refresh_from_db()
        return (self.sheet.status, self.sheet.total_hours, self.sheet.updated_at,
                TimesheetReview.objects.count(), SubmissionSnapshot.objects.count(),
                list(self.sheet.manual_entries.order_by("pk").values_list("pk", "hours")))

    def detail(self, client=None):
        url = reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])
        return (client or self.manager_client).get(url)


class ApprovalLimitTests(PendingWeek):
    added = ((9, "30"),)

    def test_forged_and_direct_approvals_change_nothing(self):
        before = self.facts()
        response = self.decision(reviewed_by=self.manager.user.pk, total_hours="4")
        page = self.manager_client.get(response.url)
        self.assertContains(page, f"{WEDNESDAY} {BLOCKED}")
        with self.assertRaises(ValidationError) as caught:
            decide_submission(self.manager.user, self.sheet.timesheet_id, self.event.pk, "approved")
        self.assertEqual(caught.exception.messages, [WEDNESDAY, BLOCKED])
        self.assertEqual(self.facts(), before)
        self.assertEqual(before[0], "pending_review")

    def test_review_page_names_the_day_and_still_offers_return(self):
        page = self.detail()
        self.assertContains(page, WEDNESDAY)
        self.assertContains(page, BLOCKED)
        self.assertContains(page, "Save decision")
        self.assertContains(page, "Return for correction")

    def test_return_correct_resubmit_and_approve_keeps_both_cycles(self):
        self.returned("Wednesday has too many hours.")
        week = self.client.get(self.week, {"date": self.monday})
        self.assertContains(week, "Needs correction")
        self.assertContains(week, WEDNESDAY)
        self.assertNotContains(week, "Review and resubmit")
        entry = self.sheet.manual_entries.get(activity_date=date(2026, 12, 9))
        self.assertContains(self.manual_correction(entry, hours="24"), "Manual entry corrected")
        self.submit()
        self.assertEqual(self.decision().status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), ("approved", Decimal("28.25")))
        self.assertEqual(
            list(self.sheet.submissions.order_by("pk").values_list("total_hours", "review__decision")),
            [(Decimal("34.25"), "rejected"), (Decimal("28.25"), "approved")],
        )

    def test_permissions_are_checked_before_the_daily_limit(self):
        before = self.facts()
        data = {"submission_id": self.event.pk, "decision": "approved", "confirm": "on"}
        wrong = ManagerProfile.objects.get(manager_id="M02").user
        self.assertEqual(Client().post(self.review_url(), data).status_code, 302)
        self.assertEqual(self.client.post(self.review_url(), data).status_code, 403)
        self.assertEqual(self.signed_in(wrong).post(self.review_url(), data).status_code, 403)
        for user in (wrong, self.employee.user):
            with self.assertRaises(PermissionDenied):
                decide_submission(user, self.sheet.timesheet_id, self.event.pk, "approved")
        self.assertEqual(self.facts(), before)

    def test_stale_submission_keeps_its_own_message(self):
        with self.assertRaises(ValidationError) as caught:
            decide_submission(self.manager.user, self.sheet.timesheet_id, self.event.pk + 99, "approved")
        self.assertNotIn(BLOCKED, caught.exception.messages)
        self.assertNotIn(WEDNESDAY, caught.exception.messages)


class ApprovalOfTwoDaysTests(PendingWeek):
    added = ((7, "21.01"), (9, "30"))  # 7 December already has 3.00 confirmed hours.

    def test_each_day_above_the_limit_is_named(self):
        page = self.detail()
        for message in (MONDAY, WEDNESDAY, BLOCKED):
            self.assertContains(page, message)
        before = self.facts()
        response = self.decision()
        self.assertContains(self.manager_client.get(response.url), f"{MONDAY} {WEDNESDAY} {BLOCKED}")
        self.assertEqual(self.facts(), before)


class ApprovalAtTheLimitTests(PendingWeek):
    added = ((7, "21"),)  # Exactly 24.00 hours on 7 December.

    def test_exactly_24_hours_is_approved_with_only_the_schedule_warning(self):
        page = self.detail()
        self.assertNotContains(page, BLOCKED)
        self.assertContains(page, "24.00 recorded hours against 8.00 scheduled (16.00 h over).")
        self.assertEqual(self.decision().status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.event.review.decision), ("approved", "approved"))
        self.assertNotContains(self.detail(self.client), BLOCKED)
