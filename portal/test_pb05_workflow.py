"""PB05 developer verification. These tests do not represent independent QA."""

from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import IntegrityError, OperationalError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client
from django.urls import reverse

from .entries import correction_version, source_version
from .models import (
    EmployeeProfile, ManagerProfile, SubmissionSnapshot, Timesheet, TimesheetReview, TimesheetStatus,
    TimesheetSubmission,
)
from .reviews import decide_submission
from .test_pb02_suggestions import CUTOFF
from .test_pb04_submission import SendCase


class ReviewCase(SendCase):
    def setUp(self):
        super().setUp()
        self.clock = self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        self.moment = CUTOFF
        self.manager = self.employee.manager
        self.manager_client = self.signed_in(self.manager.user)
        self.e01_week()
        self.submit()

    def tick(self):
        self.moment += timedelta(seconds=1)
        self.clock.return_value = self.moment

    def submit(self):
        self.tick()
        response = self.send()
        self.assertEqual(response.status_code, 302)
        self.sheet.refresh_from_db()
        self.event = self.sheet.submissions.order_by("-pk").first()

    def review_url(self):
        return reverse("portal:review_timesheet", args=[self.sheet.timesheet_id])

    def decision(self, decision="approved", reason="", **overrides):
        self.tick()
        return self.manager_client.post(self.review_url(), {
            "submission_id": self.event.pk, "decision": decision,
            "reason": reason, "confirm": "on", **overrides,
        })

    def returned(self, reason="Correct the task hours and add missing work."):
        response = self.decision("rejected", reason)
        self.assertEqual(response.status_code, 302)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "rejected")

    def token(self):
        self.sheet.refresh_from_db()
        return correction_version(self.sheet)

    def correction(self, row, action="reopen", **data):
        self.tick()
        row.refresh_from_db()
        return self.client.post(self.url(row), {
            "action": action, "version": source_version(row),
            "correction_version": self.token(), **data,
        }, follow=True)

    def manual_correction(self, entry, operation="edit", **data):
        self.tick()
        return self.client.post(reverse("portal:correct_manual", args=[self.sheet.timesheet_id, entry.pk]), {
            "operation": operation, "correction_version": self.token(), "save_id": entry.save_id,
            "activity_date": entry.activity_date, "project_name": entry.project_name,
            "hours": entry.hours, **data,
        }, follow=True)


class ApprovalTests(ReviewCase):
    def test_authorized_approval_preserves_entries_and_records_identity_time(self):
        entries = list(self.sheet.suggestions.values())
        manual = list(self.sheet.manual_entries.values())
        self.decision()
        self.sheet.refresh_from_db()
        review = self.event.review
        self.assertEqual((self.sheet.status, self.sheet.total_hours), ("approved", Decimal("4.25")))
        self.assertEqual((review.reviewed_by, review.reviewed_at), (self.manager.user, self.moment))
        self.assertEqual(self.sheet.updated_at, review.reviewed_at)
        self.assertEqual(entries, list(self.sheet.suggestions.values()))
        self.assertEqual(manual, list(self.sheet.manual_entries.values()))

    def test_unconfirmed_suggestions_excluded_and_approved_total_counted_once(self):
        self.decision()
        self.decision()
        own = self.client.get("/employee/")
        manager = self.manager_client.get("/manager/")
        self.assertEqual(own.context["approved_hours"], Decimal("4.25"))
        self.assertEqual(manager.context["approved_hours"], Decimal("4.25"))
        self.assertEqual(TimesheetReview.objects.count(), 1)
        self.assertTrue(self.sheet.suggestions.filter(confirmation_status="unconfirmed").exists())

    def test_pending_and_returned_are_not_approved(self):
        self.assertEqual(self.client.get("/employee/").context["approved_hours"], 0)
        self.returned()
        self.assertEqual(self.client.get("/employee/").context["approved_hours"], 0)

    def test_manager_loses_detail_access_after_approval(self):
        self.decision()
        self.assertEqual(self.manager_client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])).status_code, 403)
        detail = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(detail, "Approved hours: 4.25")
        self.assertContains(detail, "Anu Silva")

    def test_approved_employee_actions_are_locked(self):
        self.decision()
        self.assertEqual(self.act(self.task, "reopen").status_code, 403)
        self.assertEqual(self.manual("1").status_code, 403)
        entry = self.sheet.manual_entries.get()
        self.assertEqual(self.client.get(reverse("portal:correct_manual", args=[self.sheet.timesheet_id, entry.pk])).status_code, 403)

    def test_approval_ignores_injected_reviewer_and_total(self):
        self.decision(reviewed_by=self.other.user_id, total_hours="99")
        self.assertEqual(self.event.review.reviewed_by_id, self.manager.user_id)
        self.total("4.25")


class ReturnAndCorrectionTests(ReviewCase):
    def test_return_reason_and_needs_correction_display(self):
        self.returned("  Fix <script>alert(1)</script> hours.  ")
        page = self.client.get(self.week, {"date": self.monday})
        self.assertContains(page, "Needs correction")
        self.assertContains(page, "Fix &lt;script&gt;alert(1)&lt;/script&gt; hours.")
        self.assertContains(page, "Review and resubmit")
        self.assertContains(page, "Reopen JT01")
        self.assertNotContains(page, "Fix <script>")
        self.assertEqual(self.event.review.reason, "Fix <script>alert(1)</script> hours.")

    def test_blank_whitespace_long_and_null_reasons_are_rejected(self):
        for reason in ("", " \t\n", "\u2003", "x" * 2001, "bad\x00reason"):
            response = self.decision("rejected", reason)
            self.assertEqual(response.status_code, 200)
            self.assertFalse(TimesheetReview.objects.exists())
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")

    def test_maximum_length_reason_is_allowed(self):
        self.returned("x" * 2000)
        self.assertEqual(len(self.event.review.reason), 2000)

    def test_confirmed_hours_can_be_reopened_and_corrected(self):
        self.returned()
        original = self.event.snapshot.data
        self.assertContains(self.correction(self.task), "Suggestion reopened")
        self.total("1.75")
        self.correction(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.total("3.75")
        self.assertEqual(self.event.snapshot.data, original)
        self.assertEqual(self.event.total_hours, Decimal("4.25"))

    def test_rejected_suggestion_can_be_reopened(self):
        self.returned()
        row = self.row("JT02")
        self.correction(row)
        self.correction(row, "edit_confirm", hours="0.75", project_name="Portal")
        self.total("5")

    def test_manual_entry_can_be_edited_with_recalculation(self):
        self.returned()
        entry = self.sheet.manual_entries.get()
        page = self.manual_correction(entry, hours="2", activity_date="2026-12-09")
        self.assertContains(page, "Manual entry corrected")
        self.total("5")
        entry.refresh_from_db()
        self.assertEqual(entry.hours, Decimal("2"))
        self.assertEqual(str(entry.activity_date), "2026-12-09")

    def test_manual_entry_can_be_removed_without_losing_snapshot(self):
        self.returned()
        entry = self.sheet.manual_entries.get()
        old = self.event.snapshot.data
        self.manual_correction(entry, "delete")
        self.total("3")
        self.assertFalse(self.sheet.manual_entries.exists())
        self.event.snapshot.refresh_from_db()
        self.assertEqual(self.event.snapshot.data, old)

    def test_add_missing_manual_entry_and_retry_are_safe(self):
        self.returned()
        data = {"hours": "0.75", "project_name": "Portal", "activity_date": "2026-12-08",
                "save_id": str(uuid4()), "correction_version": self.token()}
        url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        self.client.post(url, data)
        self.client.post(url, data)
        self.total("5")
        self.assertEqual(self.sheet.manual_entries.count(), 2)

    def test_invalid_corrections_preserve_entries_and_total(self):
        self.returned()
        entry = self.sheet.manual_entries.get()
        for fields in ({"hours": "-1"}, {"hours": "169"}, {"hours": "NaN"},
                       {"activity_date": "2026-12-14"}, {"project_name": "Mobile"}, {"hours": "1.001"}):
            self.manual_correction(entry, **fields)
            self.total("4.25")
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))

    def test_manual_correction_keeps_the_daily_limit(self):
        self.returned()
        entry = self.sheet.manual_entries.get()  # 1.25 hours on 8 December.
        page = self.manual_correction(entry, hours="24.01")
        self.assertContains(page, "This would exceed the daily limit of 24 hours.")
        self.total("4.25")
        page = self.manual_correction(entry, hours="24")
        self.assertContains(page, "Manual entry corrected")
        self.total("27")

    def test_manual_save_identifier_cannot_be_changed(self):
        self.returned()
        self.manual_correction(self.sheet.manual_entries.get(), save_id=uuid4(), hours="2")
        self.total("4.25")

    def test_stale_correction_forms_cannot_overwrite_new_values(self):
        self.returned()
        stale = self.token()
        entry = self.sheet.manual_entries.get()
        self.manual_correction(entry, hours="2")
        page = self.manual_correction(entry, hours="3", correction_version=stale)
        self.assertContains(page, "outdated")
        self.total("5")

    def test_multiple_cycles_retain_every_submission_and_decision(self):
        self.returned("First correction.")
        first = self.event
        self.correction(self.task)
        self.correction(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.submit()
        self.returned("Second correction.")
        self.manual_correction(self.sheet.manual_entries.get(), hours="2")
        self.submit()
        self.decision()
        self.total("4.50")
        self.assertEqual(list(self.sheet.submissions.values_list("total_hours", flat=True)),
                         [Decimal("4.25"), Decimal("3.75"), Decimal("4.50")])
        self.assertEqual(TimesheetReview.objects.count(), 3)
        self.assertEqual(SubmissionSnapshot.objects.count(), 3)
        first.refresh_from_db()
        self.assertEqual(first.total_hours, Decimal("4.25"))
        output = StringIO()
        call_command("check_records", stdout=output)
        self.assertIn("No differences found", output.getvalue())
        page = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        for text in ("First correction.", "Second correction.", "Submission 3", "Approved"):
            self.assertContains(page, text)

    def test_resubmission_locks_corrections_and_duplicate_send_creates_no_event(self):
        self.returned()
        self.submit()
        self.client.post(self.send_url(), {"version": "old-summary"})
        self.assertEqual(self.sheet.submissions.count(), 2)
        self.assertEqual(self.act(self.task, "reopen").status_code, 403)

    def test_empty_corrected_week_cannot_be_resubmitted(self):
        self.returned()
        for row in self.sheet.suggestions.filter(confirmation_status="confirmed"):
            self.correction(row)
        self.manual_correction(self.sheet.manual_entries.get(), "delete")
        self.total("0")
        self.assertContains(self.review(), "no recorded hours")
        self.assertEqual(self.sheet.submissions.count(), 1)

    def test_correction_then_rollback_keeps_original_total(self):
        self.returned()
        with patch("portal.entries.recorded_hours", side_effect=[Decimal("4.25"), OperationalError("database failed")]):
            self.manual_correction(self.sheet.manual_entries.get(), hours="2")
        self.total("4.25")
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))


class ReviewPermissionTests(ReviewCase):
    def test_anonymous_employee_wrong_manager_and_get_have_no_effect(self):
        data = {"submission_id": self.event.pk, "decision": "approved", "confirm": "on"}
        self.assertEqual(Client().post(self.review_url(), data).status_code, 302)
        self.assertEqual(self.client.post(self.review_url(), data).status_code, 403)
        wrong = self.signed_in(ManagerProfile.objects.get(manager_id="M02").user)
        self.assertEqual(wrong.post(self.review_url(), data).status_code, 403)
        self.assertEqual(self.manager_client.get(self.review_url()).status_code, 405)
        self.assertFalse(TimesheetReview.objects.exists())

    def test_review_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.manager.user)
        self.assertEqual(client.post(self.review_url(), {"decision": "approved"}).status_code, 403)
        self.assertFalse(TimesheetReview.objects.exists())

    def test_review_requires_explicit_confirmation_and_valid_cycle(self):
        for changes in ({"confirm": ""}, {"submission_id": ""}, {"submission_id": str(2**80)}, {"decision": "draft"}):
            self.assertEqual(self.decision(**changes).status_code, 200)
        self.assertFalse(TimesheetReview.objects.exists())

    def test_stale_review_cannot_approve_resubmitted_version(self):
        first = self.event.pk
        self.returned()
        self.submit()
        self.decision(submission_id=first)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")
        self.assertEqual(TimesheetReview.objects.count(), 1)

    def test_previous_manager_loses_access_and_new_manager_can_decide(self):
        other_manager = ManagerProfile.objects.get(manager_id="M02")
        EmployeeProfile.objects.filter(pk=self.employee.pk).update(manager=other_manager)
        self.assertEqual(self.decision().status_code, 403)
        self.manager_client = self.signed_in(other_manager.user)
        self.assertEqual(self.decision().status_code, 302)
        self.assertEqual(self.event.review.reviewed_by_id, other_manager.user_id)

    def test_reassignment_preserves_previous_reviewer_in_next_cycle(self):
        self.returned("Original manager's reason.")
        first = self.event
        other_manager = ManagerProfile.objects.get(manager_id="M02")
        EmployeeProfile.objects.filter(pk=self.employee.pk).update(manager=other_manager)
        self.submit()
        new_client = self.signed_in(other_manager.user)
        page = new_client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(page, "Anu Silva")
        self.assertContains(page, "Original manager&#x27;s reason.")
        self.assertEqual(first.review.reviewed_by_id, self.manager.user_id)
        self.assertEqual(self.manager_client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])).status_code, 403)

    def test_returned_sheet_not_visible_to_manager(self):
        self.returned()
        self.assertEqual(self.manager_client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])).status_code, 403)

    def test_other_employee_cannot_correct_or_read_history(self):
        self.returned()
        other = self.signed_in(self.other.user)
        entry = self.sheet.manual_entries.get()
        self.assertEqual(other.post(reverse("portal:correct_manual", args=[self.sheet.timesheet_id, entry.pk]), {
            "operation": "delete", "correction_version": self.token(),
        }).status_code, 403)
        self.assertEqual(other.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])).status_code, 403)
        self.total("4.25")

    def test_correction_csrf_and_pending_manual_access(self):
        entry = self.sheet.manual_entries.get()
        url = reverse("portal:correct_manual", args=[self.sheet.timesheet_id, entry.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.returned()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        self.assertEqual(client.post(url, {"operation": "delete"}).status_code, 403)
        before = self.snapshot()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(before, self.snapshot())

    def test_foreign_entry_id_and_oversized_id_are_denied(self):
        self.returned()
        for key in (999999, 2**80):
            self.assertEqual(self.client.get(reverse("portal:correct_manual", args=[self.sheet.timesheet_id, key])).status_code, 403)

    def test_legacy_pending_is_visible_but_cannot_be_decided(self):
        page = self.manager_client.get(reverse("portal:timesheet_detail", args=["TS01"]))
        self.assertContains(page, "no submission evidence")
        self.assertNotContains(page, "Save decision")
        self.manager_client.post(reverse("portal:review_timesheet", args=["TS01"]), {
            "submission_id": self.event.pk, "decision": "approved", "confirm": "on",
        })
        self.assertEqual(Timesheet.objects.get(timesheet_id="TS01").status, "pending_review")
        self.assertFalse(TimesheetReview.objects.exists())

    def test_approved_totals_follow_current_team(self):
        self.decision()
        other_manager = ManagerProfile.objects.get(manager_id="M02")
        EmployeeProfile.objects.filter(pk=self.employee.pk).update(manager=other_manager)
        self.assertEqual(self.manager_client.get("/manager/").context["approved_hours"], 0)
        self.assertEqual(self.signed_in(other_manager.user).get("/manager/").context["approved_hours"], Decimal("4.25"))


class ReviewErrorTests(ReviewCase):
    def test_database_busy_retries_then_succeeds_once(self):
        real = decide_submission
        calls = []
        def busy_once(*args, **kwargs):
            calls.append(1)
            if len(calls) == 1:
                raise OperationalError("database is locked")
            return real(*args, **kwargs)
        with patch("portal.views.sleep"), patch("portal.views.decide_submission", side_effect=busy_once):
            self.decision()
        self.assertEqual(len(calls), 2)
        self.assertEqual(TimesheetReview.objects.count(), 1)

    def test_database_busy_exhaustion_is_safe_and_private(self):
        with patch("portal.views.sleep"), patch("portal.views.decide_submission", side_effect=OperationalError("database is locked private-db")) as decide:
            response = self.decision()
        page = self.manager_client.get(response.url)
        self.assertContains(page, "could not be confirmed")
        self.assertNotContains(page, "private-db")
        self.assertEqual(decide.call_count, 6)
        self.assertFalse(TimesheetReview.objects.exists())

    def test_failed_parent_transition_rolls_back_inserted_review(self):
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("CREATE TRIGGER fail_pb05_test BEFORE UPDATE ON portal_timesheet BEGIN SELECT RAISE(ABORT, 'simulated failure'); END")
            self.decision()
            cursor.execute("DROP TRIGGER fail_pb05_test")
        self.assertFalse(TimesheetReview.objects.exists())
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")

    def test_outer_transaction_rollback_removes_review_and_status_change(self):
        try:
            with transaction.atomic():
                decide_submission(self.manager.user, self.sheet.timesheet_id, self.event.pk, "approved")
                raise RuntimeError("abort")
        except RuntimeError:
            pass
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")
        self.assertFalse(TimesheetReview.objects.exists())


class ReviewDatabaseTests(ReviewCase):
    def refused(self, function):
        with self.assertRaises(IntegrityError), transaction.atomic():
            function()

    def test_direct_status_changes_cannot_bypass_review(self):
        for status in ("draft", "approved", "rejected"):
            self.refused(lambda status=status: Timesheet.objects.filter(pk=self.sheet.pk).update(status=status))

    def test_history_and_snapshots_cannot_be_updated_deleted_or_replaced(self):
        self.returned()
        review = self.event.review
        self.refused(lambda: TimesheetReview.objects.filter(pk=review.pk).update(reason="rewritten"))
        self.refused(lambda: TimesheetReview.objects.filter(pk=review.pk).delete())
        self.refused(lambda: SubmissionSnapshot.objects.filter(pk=self.event.pk).update(data={}))
        self.refused(lambda: SubmissionSnapshot.objects.filter(pk=self.event.pk).delete())
        for table, key, pk in (("portal_timesheetreview", "id", review.pk),
                               ("portal_submissionsnapshot", "submission_id", self.event.pk),
                               ("portal_timesheetsubmission", "id", self.event.pk)):
            def replace():
                with connection.cursor() as cursor:
                    cursor.execute(f"INSERT OR REPLACE INTO {table} SELECT * FROM {table} WHERE {key} = %s", [pk])
            self.refused(replace)

    def test_duplicate_bulk_decision_and_wrong_manager_are_rejected(self):
        wrong = ManagerProfile.objects.get(manager_id="M02").user
        self.refused(lambda: TimesheetReview.objects.bulk_create([TimesheetReview(
            submission=self.event, reviewed_by=wrong, reviewed_at=self.moment,
            decision="approved", reason="",
        )]))
        self.decision()
        self.refused(lambda: TimesheetReview.objects.bulk_create([TimesheetReview(
            submission=self.event, reviewed_by=self.manager.user, reviewed_at=self.moment,
            decision="approved", reason="",
        )]))

    def test_bulk_return_rejects_invalid_reasons(self):
        for reason in (" \t\n", "x" * 2001, "bad\x00reason"):
            self.refused(lambda reason=reason: TimesheetReview.objects.bulk_create([TimesheetReview(
                submission=self.event, reviewed_by=self.manager.user, reviewed_at=self.moment,
                decision="rejected", reason=reason,
            )]))

    def test_bulk_review_cannot_predate_submission_or_be_in_future(self):
        for when in (self.moment - timedelta(seconds=1), self.moment + timedelta(days=100)):
            self.refused(lambda when=when: TimesheetReview.objects.bulk_create([TimesheetReview(
                submission=self.event, reviewed_by=self.manager.user, reviewed_at=when,
                decision="approved", reason="",
            )]))

    def test_returned_identity_opening_hours_and_source_evidence_stay_fixed(self):
        self.returned()
        for values in ({"timesheet_id": "changed"}, {"employee": self.other},
                       {"opening_hours": 1}, {"id": self.sheet.pk + 999},
                       {"week_start": self.monday - timedelta(days=7)}):
            self.refused(lambda values=values: Timesheet.objects.filter(pk=self.sheet.pk).update(**values))
        self.refused(lambda: self.sheet.suggestions.filter(pk=self.task.pk).update(activity_name="changed"))
        self.refused(lambda: self.sheet.suggestions.filter(pk=self.task.pk).delete())

    def test_approved_parent_and_entries_cannot_be_modified_directly(self):
        self.decision()
        self.refused(lambda: Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=3))
        self.refused(lambda: self.sheet.manual_entries.update(hours=2))
        self.refused(lambda: self.sheet.manual_entries.all().delete())
        self.refused(lambda: self.sheet.suggestions.update(final_hours=2))

    def test_reviewer_user_deletion_and_account_replacement_are_protected(self):
        self.returned()
        with self.assertRaises(ProtectedError):
            self.manager.user.delete()
        self.refused(lambda: ManagerProfile.objects.filter(pk=self.manager.pk).update(user=self.other.user))

    def test_connection_integrity_settings_remain_on(self):
        with connection.cursor() as cursor:
            for setting in ("foreign_keys", "recursive_triggers"):
                cursor.execute(f"PRAGMA {setting}")
                self.assertEqual(cursor.fetchone()[0], 1)
            cursor.execute("PRAGMA foreign_key_check")
            self.assertEqual(cursor.fetchall(), [])

    def test_snapshot_is_created_with_event_and_contains_original_values(self):
        data = self.event.snapshot.data
        self.assertEqual(data["opening_hours"], "0.00")
        self.assertEqual(data["manual"][0]["hours"], "1.25")
        row = next(row for row in data["suggestions"] if row["id"] == self.task.pk)
        self.assertEqual((row["suggested_hours"], row["final_hours"]), ("3.00", "2.50"))
        self.assertFalse(self.event.snapshot.captured_from_migration)


class ImportedStateTests(SendCase):
    def test_draft_cannot_be_promoted_directly_to_approved_or_returned(self):
        for status in ("approved", "rejected"):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Timesheet.objects.filter(pk=self.sheet.pk).update(status=status)

    def test_legacy_pending_update_and_replace_are_blocked(self):
        legacy = Timesheet.objects.get(timesheet_id="TS01")
        for fields in ({"status": "approved"}, {"total_hours": 8}, {"employee": self.other}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Timesheet.objects.filter(pk=legacy.pk).update(**fields)
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("INSERT OR REPLACE INTO portal_timesheet SELECT * FROM portal_timesheet WHERE id=%s", [legacy.pk])

    def test_imported_approved_sheet_is_locked_without_inventing_history(self):
        from datetime import date
        sheet = Timesheet.objects.create(
            timesheet_id="OLD-APPROVED", employee=self.employee,
            week_start=date(2026, 11, 16), total_hours=2, status="approved",
        )
        self.assertFalse(sheet.submissions.exists())
        sheet.total_hours = 3
        with self.assertRaises(ValidationError):
            sheet.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Timesheet.objects.filter(pk=sheet.pk).update(total_hours=3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            sheet.delete()
