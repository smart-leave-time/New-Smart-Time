"""PB-04 · Send a week for review.

Backlog: after sending, the timesheet shows Pending review and cannot be changed, and
the manager sees it in their approval list. Business rules approved for G05: an empty
week is refused, a short week and daily warnings are shown but allowed, opening hours
count, and unconfirmed suggestions are not counted but are warned about.

The audit's PB-04 checks are here too: duplicate submit, two tabs, a competing manual
save, stale data, another employee, the wrong manager, anonymous access, a missing
token, a locked reload, prior opening hours, a missing schedule and a failed transaction.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from threading import Barrier, Lock
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, OperationalError, connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from . import submission
from .entries import hours_breakdown
from .models import (
    EmployeeWorkingHours, ManagerProfile, ManualTimesheetEntry, Timesheet, TimesheetStatus,
    TimesheetSubmission,
)
from .submission import (
    EMPTY_WEEK, SEND_BUSY, SEND_FAILED, TOTAL_DIFFERS, WEEK_CHANGED, review_version, send_week,
    submission_review,
)
from .suggestions import refresh_suggestions
from .test_pb02_suggestions import CUTOFF
from .test_pb03_decisions import WeekCase

DRAFT, PENDING = TimesheetStatus.DRAFT, TimesheetStatus.PENDING


class SendCase(WeekCase):
    def send_url(self, sheet=None):
        return reverse("portal:send_week", args=[(sheet or self.sheet).timesheet_id])

    def week_url(self, monday="2026-12-07"):
        return f"{self.week}?date={monday}"

    def review(self, sheet=None):
        return self.client.get(self.send_url(sheet))

    def send(self, sheet=None, **kwargs):
        version = self.review(sheet).context["version"]
        return self.client.post(self.send_url(sheet), {"version": version}, **kwargs)

    def current_version(self, sheet):
        # For a week the page refuses, the form is not shown. Build what a forged POST would send.
        return review_version(sheet, submission_review(sheet))

    def manual(self, hours, day="2026-12-08", client=None):
        return (client or self.client).post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {
            "activity_date": day, "project_name": "Portal", "hours": hours, "save_id": str(uuid4()),
        })

    def e01_week(self):
        """The documented E01 example: 0.50 + 2.50 + 1.25 = 4.25 recorded hours."""
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        self.manual("1.25")
        self.total("4.25")

    def warnings(self, page):
        return [warning["text"] for warning in page.context["warnings"]]

    def snapshot(self, sheet=None):
        sheet = sheet or self.sheet
        return (
            Timesheet.objects.filter(pk=sheet.pk).values().get(),
            list(sheet.suggestions.order_by("pk").values()),
            list(sheet.manual_entries.order_by("pk").values()),
            list(sheet.submissions.order_by("pk").values()),
        )

    def signed_in(self, user):
        client = Client()
        client.force_login(user)
        return client


class ReviewAndSendTests(SendCase):
    def test_review_shows_the_e01_week_and_changes_nothing(self):
        self.e01_week()
        week = self.client.get(self.week, {"date": self.monday})
        self.assertContains(week, f'href="{self.send_url()}"')
        before = self.snapshot()
        page = self.review()
        self.assertEqual(page.status_code, 200)
        hours = page.context["hours"]
        self.assertEqual((hours["opening"], hours["confirmed"], hours["manual"], hours["calculated"]),
                         (Decimal("0.00"), Decimal("3.00"), Decimal("1.25"), Decimal("4.25")))
        self.assertEqual(page.context["scheduled_total"], Decimal("40.00"))
        self.assertEqual(page.context["problems"], [])
        self.assertEqual(self.warnings(page), [
            "Short week: 4.25 recorded hours against 40.00 scheduled (35.75 h less).",
            "6 suggestions are still unconfirmed (2 without hours). They are not counted in the total you send.",
            "Wednesday 9 December: 9.00 suggested hours against 8.00 scheduled (1.00 h over).",
        ])
        self.assertContains(page, "Send 4.25 hours to your manager, Anu Silva")
        self.assertContains(page, "Manual entry &middot; Portal")
        self.assertContains(page, 'name="version"')
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.assertEqual(self.snapshot(), before)

    def test_send_moves_the_draft_to_pending_review_once(self):
        self.e01_week()
        response = self.send()
        self.assertRedirects(response, self.week_url(), fetch_redirect_response=False)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (PENDING, Decimal("4.25")))
        record = self.sheet.submissions.get()
        self.assertEqual((record.submitted_by, record.submitted_at, record.total_hours),
                         (self.employee.user, CUTOFF, Decimal("4.25")))

        page = self.client.get(self.week, {"date": self.monday})
        self.assertContains(page, f"{self.sheet.timesheet_id} was sent to your manager for review.")
        self.assertContains(page, 'class="badge pending_review">Pending review')
        self.assertContains(page, "read-only")
        self.assertContains(page, "Sent for review on 12 Dec 2026 at 12:00 (Sri Lanka time).")
        self.assertNotContains(page, 'name="action"')
        self.assertNotContains(page, "Review and send")
        # Unconfirmed suggestions stay as they were and were not counted.
        self.assertEqual(self.sheet.suggestions.filter(confirmation_status="unconfirmed").count(), 6)
        self.assertEqual(hours_breakdown(self.sheet)["calculated"], Decimal("4.25"))

    def test_second_send_and_other_tab_change_nothing(self):
        self.e01_week()
        version = self.review().context["version"]
        other_tab = self.signed_in(self.employee.user)
        self.client.post(self.send_url(), {"version": version})
        sent = self.snapshot()
        with patch("django.utils.timezone.now", return_value=CUTOFF + timedelta(minutes=5)):
            for client in (self.client, other_tab):
                response = client.post(self.send_url(), {"version": version}, follow=True)
                # Straight back to the week with a notice, not an error about a changed summary.
                self.assertEqual(response.redirect_chain, [(self.week_url(), 302)])
                self.assertContains(response, f"{self.sheet.timesheet_id} has already been sent for review.")
                self.assertNotContains(response, WEEK_CHANGED)
        self.assertEqual(self.snapshot(), sent)

    def test_sent_week_is_locked_everywhere(self):
        self.e01_week()
        self.send()
        before = self.snapshot()
        reload = self.client.post(self.week, {"date": self.monday}, follow=True)
        self.assertContains(reload, "read-only")
        for row in self.sheet.suggestions.filter(confirmation_status="unconfirmed"):
            self.assertEqual(self.act(row).status_code, 403)
        self.assertEqual(self.manual("1.00", day="2026-12-09").status_code, 403)
        refresh_suggestions(self.sheet)
        self.assertRedirects(self.review(), self.week_url(), fetch_redirect_response=False)
        # The PB-03 storage rules also hold for writes that skip the pages.
        with self.assertRaises(ValidationError):
            ManualTimesheetEntry(timesheet=self.sheet, activity_date=self.monday, project_name="Portal",
                                 hours=1, save_id=uuid4()).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.suggestions.update(confirmation_status="rejected")
        self.assertEqual(self.snapshot(), before)

    def test_manager_sees_the_sent_week_in_the_approval_list(self):
        self.e01_week()
        reviewer = self.signed_in(self.employee.manager.user)
        self.assertNotContains(reviewer.get(reverse("portal:manager")), self.sheet.timesheet_id)
        self.send()
        dashboard = reviewer.get(reverse("portal:manager"))
        self.assertContains(dashboard, self.sheet.timesheet_id)
        self.assertEqual(dashboard.context["total_hours"], Decimal("14.25"))  # TS01 6.00 + TS02 4.00 + 4.25
        detail = reviewer.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(detail, "<dt>Sent for review</dt><dd>12 Dec 2026 at 12:00 (Sri Lanka time)</dd>")
        self.assertContains(detail, "Pending review")
        self.assertContains(detail, "4.25")
        other_manager = self.signed_in(ManagerProfile.objects.get(manager_id="M02").user)
        self.assertNotContains(other_manager.get(reverse("portal:manager")), self.sheet.timesheet_id)
        detail_url = reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])
        self.assertEqual(other_manager.get(detail_url).status_code, 403)

    def test_detail_page_says_when_there_is_no_record(self):
        older = self.client.get(reverse("portal:timesheet_detail", args=["TS01"]))
        self.assertContains(older, "<dt>Sent for review</dt><dd>Not recorded</dd>")
        draft = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(draft, "<dt>Sent for review</dt><dd>Not sent yet</dd>")


class ApprovedRuleTests(SendCase):
    """The business decisions approved for PB-04 (G05)."""

    def test_empty_week_cannot_be_sent(self):
        self.client.post(self.week, {"date": "2027-01-11"})
        empty = self.employee.timesheets.get(week_start=date(2027, 1, 11))
        week = self.client.get(self.week, {"date": "2027-01-11"})
        self.assertContains(week, EMPTY_WEEK)
        self.assertNotContains(week, self.send_url(empty))
        review = self.review(empty)
        self.assertEqual(review.context["problems"], [EMPTY_WEEK])
        self.assertContains(review, "This week cannot be sent")
        self.assertNotContains(review, 'name="version"')
        response = self.client.post(self.send_url(empty), {"version": self.current_version(empty)}, follow=True)
        self.assertRedirects(response, self.send_url(empty))
        self.assertContains(response, EMPTY_WEEK)
        empty.refresh_from_db()
        self.assertEqual(empty.status, DRAFT)
        self.assertFalse(empty.submissions.exists())

    def test_unconfirmed_suggestions_alone_do_not_count(self):
        page = self.review()
        self.assertEqual(page.context["hours"]["calculated"], Decimal("0.00"))
        self.assertEqual(page.context["problems"], [EMPTY_WEEK])
        self.assertIn("9 suggestions are still unconfirmed (3 without hours). "
                      "They are not counted in the total you send.", self.warnings(page))

    def test_short_week_is_warned_but_can_be_sent(self):
        self.manual("1.25")
        page = self.review()
        self.assertIn("Short week: 1.25 recorded hours against 40.00 scheduled (38.75 h less).",
                      self.warnings(page))
        self.assertContains(page, "These warnings do not stop you sending the week.")
        self.send()
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (PENDING, Decimal("1.25")))

    def test_daily_warnings_are_shown_and_do_not_block(self):
        self.manual("24", day="2026-12-07")
        self.manual("16", day="2026-12-08")
        warnings = self.warnings(self.review())
        self.assertFalse([text for text in warnings if text.startswith("Short week")])
        self.assertIn("Monday 7 December: 24.00 recorded hours against 8.00 scheduled (16.00 h over).", warnings)
        self.assertIn("Wednesday 9 December: 9.00 suggested hours against 8.00 scheduled (1.00 h over).", warnings)
        self.send()
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (PENDING, Decimal("40.00")))

    def test_opening_hours_count_in_the_sent_total(self):
        ts04 = Timesheet.objects.get(timesheet_id="TS04")
        page = self.review(ts04)
        hours = page.context["hours"]
        self.assertEqual((hours["opening"], hours["calculated"]), (Decimal("2.00"), Decimal("2.00")))
        self.assertContains(page, "Earlier work without daily dates")
        self.assertIn("Short week: 2.00 recorded hours against 40.00 scheduled (38.00 h less).",
                      self.warnings(page))
        self.send(ts04)
        ts04.refresh_from_db()
        self.assertEqual((ts04.status, ts04.total_hours, ts04.opening_hours),
                         (PENDING, Decimal("2.00"), Decimal("2.00")))
        self.assertEqual(ts04.submissions.get().total_hours, Decimal("2.00"))
        reviewer = self.signed_in(self.employee.manager.user)
        self.assertContains(reviewer.get(reverse("portal:manager")), "TS04")

    def test_total_that_differs_from_its_entries_is_refused(self):
        self.e01_week()
        Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=Decimal("5.00"))
        week = self.client.get(self.week, {"date": self.monday})
        self.assertContains(week, TOTAL_DIFFERS)
        self.assertNotContains(week, "Review and send")
        self.assertEqual(self.review().context["problems"], [TOTAL_DIFFERS])
        version = self.current_version(Timesheet.objects.get(pk=self.sheet.pk))
        response = self.client.post(self.send_url(), {"version": version}, follow=True)
        self.assertContains(response, TOTAL_DIFFERS)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (DRAFT, Decimal("5.00")))
        self.assertFalse(self.sheet.submissions.exists())

    def test_missing_schedule_is_a_warning_not_a_block(self):
        self.e01_week()
        EmployeeWorkingHours.objects.filter(employee=self.employee).delete()
        page = self.review()
        self.assertIsNone(page.context["scheduled_total"])
        self.assertContains(page, "No schedule")
        warnings = self.warnings(page)
        self.assertEqual(warnings[0], "No working schedule is available, so the recorded hours "
                                      "could not be compared with scheduled hours.")
        self.assertFalse([text for text in warnings if "Short week" in text or "unavailable" in text])
        self.send()
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, PENDING)

    def test_a_day_without_a_schedule_is_named(self):
        self.e01_week()
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=1).delete()
        warnings = self.warnings(self.review())
        self.assertIn("Tuesday 8 December: schedule unavailable. Daily capacity has not been set.", warnings)
        self.assertIn("Short week: 4.25 recorded hours against 32.00 scheduled (27.75 h less).", warnings)


class SafetyTests(SendCase):
    def test_a_week_changed_after_review_is_not_sent(self):
        self.e01_week()
        version = self.review().context["version"]
        self.manual("0.75", client=self.signed_in(self.employee.user))  # another tab adds work
        response = self.client.post(self.send_url(), {"version": version}, follow=True)
        self.assertRedirects(response, self.send_url())
        self.assertContains(response, WEEK_CHANGED)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (DRAFT, Decimal("5.00")))
        self.assertFalse(self.sheet.submissions.exists())
        # The fresh summary includes the new work and can be sent.
        self.send()
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.submissions.get().total_hours),
                         (PENDING, Decimal("5.00")))

    def test_a_rejection_after_review_also_counts_as_a_change(self):
        self.e01_week()
        version = self.review().context["version"]
        self.act(self.sheet.suggestions.get(source_reference_id="JT03"), "reject")
        response = self.client.post(self.send_url(), {"version": version}, follow=True)
        self.assertContains(response, WEEK_CHANGED)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, DRAFT)

    def test_only_the_owner_can_open_or_send_the_week(self):
        self.e01_week()
        version = self.review().context["version"]
        url, data = self.send_url(), {"version": version}
        before = self.snapshot()
        anonymous = Client()
        self.assertRedirects(anonymous.get(url), reverse("portal:sign_in"), fetch_redirect_response=False)
        self.assertRedirects(anonymous.post(url, data), reverse("portal:sign_in"), fetch_redirect_response=False)
        other = self.signed_in(self.other.user)
        self.assertContains(other.get(url), "Access denied.", status_code=403)
        self.assertEqual(other.post(url, data).status_code, 403)
        for code in ("M01", "M02"):
            manager = self.signed_in(ManagerProfile.objects.get(manager_id=code).user)
            self.assertEqual(manager.get(url).status_code, 403)
            self.assertEqual(manager.post(url, data).status_code, 403)
        missing = reverse("portal:send_week", args=["TS-MISSING"])
        self.assertEqual(self.client.get(missing).status_code, 403)
        self.assertEqual(self.client.post(missing, data).status_code, 403)
        no_token = Client(enforce_csrf_checks=True)
        no_token.force_login(self.employee.user)
        self.assertEqual(no_token.post(url, data).status_code, 403)
        self.assertEqual(self.snapshot(), before)
        # Nothing above used up the owner's send.
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(Timesheet.objects.get(pk=self.sheet.pk).status, PENDING)

    def test_failed_transaction_leaves_the_week_unchanged(self):
        self.e01_week()
        version = self.review().context["version"]
        before = self.snapshot()
        with patch("portal.submission.record_submission", side_effect=IntegrityError("simulated")):
            with self.assertRaises(IntegrityError):
                send_week(self.employee.user, self.sheet.timesheet_id, version)
            self.assertEqual(self.snapshot(), before)
            response = self.client.post(self.send_url(), {"version": version}, follow=True)
        self.assertRedirects(response, self.send_url())
        self.assertContains(response, SEND_FAILED)
        self.assertEqual(self.snapshot(), before)

    def test_busy_database_gives_feedback_and_changes_nothing(self):
        self.e01_week()
        version = self.review().context["version"]
        before = self.snapshot()
        with patch("portal.submission.lock_week", side_effect=OperationalError("database is locked")) as lock, \
                patch("portal.views.sleep"):
            response = self.client.post(self.send_url(), {"version": version}, follow=True)
        self.assertEqual(lock.call_count, 6)
        self.assertContains(response, SEND_BUSY)
        self.assertEqual(self.snapshot(), before)

    def test_admin_shows_the_record_and_stays_view_only(self):
        self.e01_week()
        self.send()
        staff = self.signed_in(get_user_model().objects.create_superuser("pb04-admin"))
        url = reverse("admin:portal_timesheet_change", args=[self.sheet.pk])
        page = staff.get(url)
        self.assertContains(page, "Sent for review")
        # Same Sri Lanka time as the portal pages (the server clock is UTC: 06:30).
        self.assertContains(page, "12 Dec 2026 at 12:00 (Sri Lanka time) by E01 (4.25 h)")
        self.assertNotContains(page, 'name="_save"')
        self.assertEqual(staff.post(url, {"status": "draft", "total_hours": "0"}).status_code, 403)
        self.sheet.refresh_from_db()
        self.assertEqual((self.sheet.status, self.sheet.total_hours), (PENDING, Decimal("4.25")))

    def test_submission_records_are_only_added(self):
        self.e01_week()
        self.send()
        record = self.sheet.submissions.get()
        record.total_hours = Decimal("9.00")
        with self.assertRaises(ValidationError):
            record.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSubmission.objects.filter(pk=record.pk).update(total_hours=Decimal("9.00"))
        draft = Timesheet.objects.get(timesheet_id="TS04")
        with self.assertRaises(ValidationError):
            TimesheetSubmission(timesheet=draft, submitted_by=self.employee.user, submitted_at=CUTOFF,
                                total_hours=Decimal("2.00")).save()
        record.refresh_from_db()
        self.assertEqual(record.total_hours, Decimal("4.25"))
        out = StringIO()
        call_command("check_records", stdout=out)
        self.assertIn("No differences found.", out.getvalue())

    def test_original_timesheet_guards_remain_with_pb05_import_guards(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = 'portal_timesheet'")
            names = {name for (name,) in cursor.fetchall()}
        self.assertEqual(names, {
            "portal_timesheet_total_hours_insert", "portal_timesheet_total_hours_update",
            "pb02_sheet_update", "pb03_opening_insert", "pb03_opening_update", "pb03_sheet_update",
            "pb04_sheet_update", "pb04_sheet_delete", "pb04_sheet_replace",
            "pb05_legacy_state", "pb05_legacy_delete", "pb05_legacy_replace",
        })


class ConcurrentSendTests(TransactionTestCase):
    """Two SQLite connections at the same moment, as in the PB-02 and PB-03 tests."""

    def setUp(self):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        self.url = reverse("portal:send_week", args=["TS04"])

    def tearDown(self):
        # TransactionTestCase flushes rows instead of rolling back. Remove only
        # this race's fixture, restoring the exact guard in the same transaction.
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name='pb04_submission_delete'")
            guard = cursor.fetchone()[0]
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name='pb05_snapshot_delete'")
            snapshot_guard = cursor.fetchone()[0]
            cursor.execute("DROP TRIGGER pb05_snapshot_delete")
            cursor.execute("DELETE FROM portal_submissionsnapshot WHERE submission_id IN (SELECT id FROM portal_timesheetsubmission WHERE timesheet_id = %s)", [self.sheet.pk])
            cursor.execute(snapshot_guard)
            cursor.execute("DROP TRIGGER pb04_submission_delete")
            self.sheet.submissions.all().delete()
            cursor.execute(guard)
        # Only a failed race leaves a sent week with manual work. The PB-03 guards then stop
        # SQLite emptying the tables, so reopen it and the failure is reported on its own.
        set_fixture_status(Timesheet.objects.exclude(status=DRAFT), DRAFT)
        super().tearDown()

    def tab(self):
        client = Client()
        client.force_login(self.sheet.employee.user)
        return client

    def together(self, *actions):
        start = Barrier(len(actions), timeout=10)

        def run(action):
            try:
                start.wait()
                return action()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(actions)) as pool:
            return list(pool.map(run, actions))

    def test_two_tabs_send_at_the_same_moment(self):
        tabs = [self.tab(), self.tab()]
        version = tabs[0].get(self.url).context["version"]
        real_lock, changed, guard = submission.lock_week, [], Lock()

        def counted_lock(*args):
            result = real_lock(*args)
            with guard:
                changed.append(result)
            return result

        with patch("portal.submission.lock_week", side_effect=counted_lock):
            codes = self.together(*[
                lambda tab=tab: tab.post(self.url, {"version": version}).status_code for tab in tabs
            ])
        self.assertEqual(codes, [302, 302])
        self.assertEqual(changed.count(True), 1)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, PENDING)
        self.assertEqual(self.sheet.submissions.get().total_hours, Decimal("2.00"))

    def test_manual_save_racing_with_send(self):
        tabs = [self.tab(), self.tab()]
        version = tabs[0].get(self.url).context["version"]
        manual_url = reverse("portal:manual_entry", args=["TS04"])
        self.together(
            lambda: tabs[0].post(self.url, {"version": version}),
            lambda: tabs[1].post(manual_url, {
                "save_id": str(uuid4()), "activity_date": "2026-11-24", "project_name": "Portal", "hours": "1.25",
            }),
        )
        self.sheet.refresh_from_db()
        sent = self.sheet.status == PENDING
        saved = self.sheet.manual_entries.exists()
        # The summary did not include the manual entry, so both can never succeed.
        self.assertFalse(sent and saved)
        self.assertEqual(self.sheet.total_hours, Decimal("3.25") if saved else Decimal("2.00"))
        self.assertEqual(self.sheet.submissions.count(), int(sent))
        if sent:
            self.assertEqual(self.sheet.submissions.get().total_hours, Decimal("2.00"))
        self.assertTrue(hours_breakdown(self.sheet)["matches"])
