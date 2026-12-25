"""Employees correct their own draft: manual entries and reviewed suggestions."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.db import IntegrityError, connection, transaction
from django.urls import reverse

from .entries import correction_version, source_version
from .models import JiraTaskActivity, TimesheetSuggestion
from .test_pb03_decisions import WeekCase
from .test_pb05_fixtures import set_fixture_status


class DraftCase(WeekCase):
    def setUp(self):
        super().setUp()
        self.entry = self.add("2026-12-08", "1.25")

    def add(self, day, hours):
        save_id = uuid4()
        self.client.post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {
            "activity_date": day, "hours": hours, "project_name": "Portal", "save_id": save_id,
        })
        return self.sheet.manual_entries.filter(save_id=save_id).first()

    def token(self):
        self.sheet.refresh_from_db()
        return correction_version(self.sheet)

    def entry_url(self, entry=None):
        return reverse("portal:correct_manual", args=[self.sheet.timesheet_id, (entry or self.entry).pk])

    def change(self, operation="edit", entry=None, client=None, **values):
        entry = entry or self.entry
        return (client or self.client).post(self.entry_url(entry), {
            "operation": operation, "correction_version": self.token(), "save_id": entry.save_id,
            "activity_date": entry.activity_date, "project_name": entry.project_name,
            "hours": entry.hours, **values,
        }, follow=True)

    def reopen(self, row, **values):
        return self.act(row, "reopen", **{"correction_version": self.token(), **values})


class DraftManualEntryTests(DraftCase):
    def test_week_page_links_to_the_entry_and_the_form_opens(self):
        page = self.client.get(self.week, {"date": self.monday})
        self.assertContains(page, self.entry_url())
        form = self.client.get(self.entry_url())
        self.assertContains(form, "Save changes")
        self.assertNotContains(form, "Needs correction")

    def test_edit_changes_the_entry_and_the_total_once(self):
        self.change(activity_date="2026-12-09", project_name="Internal", hours="2.50")
        self.entry.refresh_from_db()
        self.assertEqual((self.entry.activity_date, self.entry.project_name, self.entry.hours),
                         (date(2026, 12, 9), "Internal", Decimal("2.50")))
        self.total("2.50")

    def test_delete_removes_the_entry_and_its_hours(self):
        self.change("delete")
        self.assertFalse(self.sheet.manual_entries.exists())
        self.total("0")

    def test_invalid_edit_saves_nothing_and_shows_the_error(self):
        page = self.change(hours="0")
        self.assertIn("hours", page.context["form"].errors)
        self.total("1.25")

    def test_outdated_form_cannot_change_a_newer_entry(self):
        stale = self.token()
        self.change(hours="2")
        page = self.change(hours="3", correction_version=stale)
        self.assertContains(page, "outdated")
        self.total("2")

    def test_other_users_cannot_open_or_change_the_entry(self):
        for user in (self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.entry_url()).status_code, 403)
            self.assertEqual(self.change("delete").status_code, 403)
        self.total("1.25")

    def test_a_sent_or_approved_week_stays_locked(self):
        for status in ("pending_review", "approved", "rejected"):
            with self.subTest(status=status):
                set_fixture_status(type(self.sheet).objects.filter(pk=self.sheet.pk), status)
                self.assertEqual(self.client.get(self.entry_url()).status_code, 403)
                self.assertEqual(self.change("delete").status_code, 403)
        self.total("1.25")


class DraftSuggestionTests(DraftCase):
    def test_confirmed_suggestion_can_be_reopened_and_confirmed_with_other_hours(self):
        self.act(self.task)
        page = self.client.get(self.week, {"date": self.monday})
        self.assertContains(page, 'value="reopen"')
        self.assertNotContains(page, "are final")
        self.assertContains(self.reopen(self.task), "Suggestion reopened")
        self.total("1.25")
        self.act(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.total("3.25")

    def test_rejected_suggestion_can_be_reopened(self):
        self.act(self.task, "reject")
        self.reopen(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")

    def test_outdated_page_cannot_reopen_a_newer_decision(self):
        self.act(self.task)
        stale = self.token()
        self.reopen(self.task)
        self.act(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.assertContains(self.reopen(self.task, correction_version=stale), "outdated")
        self.total("3.25")

    def test_reopened_suggestion_follows_its_source_again(self):
        self.act(self.task)
        JiraTaskActivity.objects.filter(task_id="JT01", activity_date=self.monday).update(logged_hours=4)
        self.reopen(self.task)
        self.client.post(self.week, {"date": self.monday})
        self.assertEqual(self.row("JT01").suggested_hours, 4)

    def test_database_keeps_the_source_values_while_reopening(self):
        self.act(self.task)
        rows = TimesheetSuggestion.objects.filter(pk=self.task.pk)
        with self.assertRaises(IntegrityError), transaction.atomic():
            rows.update(confirmation_status="unconfirmed", final_hours=None, final_project_name="",
                        suggested_hours=9)

    def test_database_refuses_to_reopen_on_a_locked_week(self):
        self.act(self.task)
        set_fixture_status(type(self.sheet).objects.filter(pk=self.sheet.pk), "approved")
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.filter(pk=self.task.pk).update(
                confirmation_status="unconfirmed", final_hours=None, final_project_name="")


class DailyLimitTests(DraftCase):
    """One day holds at most 24 recorded hours. The entry of 1.25 h is on Tuesday 8 December."""

    def add_page(self, day, hours):
        return self.client.post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {
            "activity_date": day, "hours": hours, "project_name": "Portal", "save_id": uuid4(),
        }, follow=True)

    def test_a_day_can_be_filled_to_exactly_24_hours(self):
        self.add("2026-12-08", "22.75")
        self.total("24")

    def test_an_entry_above_the_daily_limit_is_refused_beside_the_hours(self):
        page = self.add_page("2026-12-08", "22.76")
        self.assertIn("24 hours", str(page.context["entry_form"].errors["hours"]))
        self.total("1.25")

    def test_other_days_have_their_own_limit(self):
        self.add("2026-12-09", "24")
        self.total("25.25")

    def test_confirmed_suggestions_and_manual_entries_share_the_day(self):
        self.add("2026-12-07", "21.50")
        page = self.act(self.task)
        self.assertIn("hours", page.context["entry_form"].errors)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.total("25.25")

    def test_editing_counts_the_entry_once(self):
        self.change(hours="24")
        self.total("24")
        page = self.change(hours="24.01")
        self.assertIn("hours", page.context["form"].errors)
        self.total("24")

    def test_moving_an_entry_checks_the_new_day(self):
        self.add("2026-12-09", "23")
        page = self.change(activity_date="2026-12-09")
        self.assertIn("hours", page.context["form"].errors)

    def test_a_day_saved_above_the_limit_before_this_rule_must_be_corrected_first(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT sql FROM sqlite_master WHERE name = 'day_limit_manual_update'")
            guard = cursor.fetchone()[0]
            cursor.execute("DROP TRIGGER day_limit_manual_update")
            self.sheet.manual_entries.update(hours=30)
            cursor.execute(guard)
        type(self.sheet).objects.filter(pk=self.sheet.pk).update(total_hours=30)
        problem = "Tuesday 8 December has 30.00 recorded hours."
        send_url = reverse("portal:send_week", args=[self.sheet.timesheet_id])
        self.assertContains(self.client.get(send_url), problem)
        version = self.client.get(send_url).context["version"]
        self.assertContains(self.client.post(send_url, {"version": version}, follow=True), problem)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "draft")
        self.change(hours="8")
        self.assertNotContains(self.client.get(send_url), "This week cannot be sent")

    def test_database_refuses_more_than_24_hours_on_a_day(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.manual_entries.filter(pk=self.entry.pk).update(hours="24.01")
        self.act(self.task)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.filter(pk=self.task.pk).update(final_hours="24.01")
