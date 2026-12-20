"""Employee actions against the same sample week as PB-02."""

from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .entries import source_version
from .models import EmployeeProfile, JiraTaskActivity, Timesheet
from .test_pb02_suggestions import CUTOFF


class WeekCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.other = EmployeeProfile.objects.get(employee_id="E02")
        cls.week = reverse("portal:my_timesheet")
        cls.monday = date(2026, 12, 7)

    def setUp(self):
        self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        self.client.force_login(self.employee.user)
        self.client.post(self.week, {"date": self.monday})
        self.sheet = self.employee.timesheets.get(week_start=self.monday)
        self.task = self.row("JT01")

    def row(self, reference):
        return self.sheet.suggestions.get(source_reference_id=reference, activity_date=self.monday)

    def url(self, row):
        return reverse("portal:decision", args=[self.sheet.timesheet_id, row.pk])

    def act(self, row, action="confirm", **values):
        data = {"action": action, "version": source_version(row), **values}
        return self.client.post(self.url(row), data, follow=True)

    def total(self, hours):
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.total_hours, Decimal(hours))


class DecisionTests(WeekCase):
    def test_direct_confirmation_uses_the_stored_values_once(self):
        for _ in range(2):
            self.act(self.task, hours="22", project_name="Mobile")
        self.task.refresh_from_db()
        self.assertEqual(self.task.confirmation_status, "confirmed")
        self.assertEqual((self.task.final_hours, self.task.final_project_name), (3, "Portal"))
        self.assertEqual(self.sheet.suggestions.count(), 9)
        self.total("3")

    def test_explicit_confirmation_preserves_source_and_friday(self):
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Internal")
        self.task.refresh_from_db()
        self.assertEqual((self.task.final_project_name, self.task.final_hours),
                         ("Internal", Decimal("2.50")))
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        friday = self.sheet.suggestions.get(source_reference_id="JT01", activity_date="2026-12-11")
        self.assertEqual(friday.confirmation_status, "unconfirmed")
        self.total("2.50")

    def test_unknown_duration_requires_input(self):
        row = self.row("JT02")
        self.act(row)
        self.total("0")
        self.act(row, "edit_confirm", hours="0.25", project_name="Portal")
        self.total("0.25")

    def test_no_pending_edit_or_reopening(self):
        self.assertEqual(self.act(self.task, "edit").status_code, 403)
        self.act(self.task)
        self.act(self.task, "reject")
        self.act(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.total("3")
        self.assertEqual(self.row("JT01").confirmation_status, "confirmed")

    def test_reject_and_refresh_survive_new_session(self):
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        self.client.post(reverse("portal:sign_out"))
        self.client.force_login(self.employee.user)
        JiraTaskActivity.objects.filter(task_id="JT02").update(has_activity=False)
        for _ in range(2):
            self.client.post(self.week, {"date": self.monday})
        self.act(self.row("JT02"), "confirm")
        self.assertEqual(self.row("JT02").confirmation_status, "rejected")
        self.assertEqual(self.row("JT01").final_hours, Decimal("2.50"))
        self.total("3")

    def test_stale_tab_after_refresh_cannot_confirm_changed_hours(self):
        JiraTaskActivity.objects.filter(task_id="JT01", activity_date=self.monday).update(logged_hours=4)
        self.client.post(self.week, {"date": self.monday})
        self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")

    def test_invalid_edit_leaves_draft_alone(self):
        for value in ("", "0", "-1", "1.001", "NaN", "abc", "1000"):
            with self.subTest(hours=value):
                page = self.act(self.task, "edit_confirm", hours=value, project_name="Portal")
                self.assertIn("hours", page.context["entry_form"].errors)
        for name in ("", "Mobile", "unknown"):
            page = self.act(self.task, "edit_confirm", hours="2", project_name=name)
            self.assertIn("project_name", page.context["entry_form"].errors)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")

    def test_user_role_owner_and_method(self):
        url = self.url(self.task)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post(url).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(url), reverse("portal:sign_in"))
        for user in (self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            self.assertEqual(self.act(self.task).status_code, 403)
        self.total("0")

    def test_wrong_sheet_and_locked_sheets(self):
        for ref in ("TS04", "missing"):
            url = reverse("portal:decision", args=[ref, self.task.pk])
            self.assertEqual(self.client.post(url, {"action": "reject"}).status_code, 403)
        for status in ("pending_review", "approved", "rejected"):
            set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), status)
            self.assertEqual(self.act(self.task).status_code, 403)
        self.total("0")

    def test_existing_total_discrepancy_blocks_write(self):
        Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=7)
        self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("7")

    def test_weekly_overflow_rolls_back_confirmation(self):
        self.act(self.task, "edit_confirm", hours="168.01", project_name="Portal")
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")

    def test_failed_parent_write_undoes_decision(self):
        with patch.object(Timesheet, "save", side_effect=IntegrityError):
            self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")
