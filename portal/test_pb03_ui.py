from unittest.mock import patch
from uuid import uuid4

from django.db import OperationalError
from django.test import Client
from django.urls import reverse

from .entries import source_version
from .models import EmployeeWorkingHours
from .test_pb03_decisions import WeekCase


class EntryPageTests(WeekCase):
    def page(self, **params):
        return self.client.get(self.week, {"date": self.monday, **params})

    def test_editor_is_read_only_until_explicit_confirmation(self):
        page = self.page(edit=self.task.pk)
        for text in ("Edit suggestion", "Save and confirm", "Cancel", 'value="3.00"',
                     'value="Portal" selected', 'value="Internal"', 'for="id_project_name"'):
            self.assertContains(page, text)
        self.assertNotContains(page, "Mobile")
        self.assertNotContains(self.page(), "Save and confirm")
        self.total("0")

    def test_manual_form_issues_distinct_ids_and_bounds(self):
        first = self.page(add=1)
        second = self.page(add=1)
        for text in ('min="2026-12-07"', 'max="2026-12-13"', 'for="id_activity_date"',
                     'for="id_hours"', 'name="save_id"', "Save entry", "Cancel"):
            self.assertContains(first, text)
        self.assertNotEqual(first.context["entry_form"]["save_id"].value(),
                            second.context["entry_form"]["save_id"].value())
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_validation_retains_values_and_correct_week_links(self):
        page = self.act(self.task, "edit_confirm", project_name="Internal", hours="-2")
        for text in ('role="alert"', 'id="id_hours_error"', 'aria-invalid="true"',
                     'value="Internal" selected', 'value="-2"', self.week + "?date=2026-12-14"):
            self.assertContains(page, text)
        self.total("0")

    def test_unknown_confirmation_feedback_and_final_states(self):
        row = self.row("JT02")
        self.assertContains(self.act(row), "Use Edit to enter")
        self.assertContains(self.act(row, "reject"), "Suggestion rejected.")
        page = self.act(self.task, "edit_confirm", hours="2.50", project_name="Internal")
        for text in ("Suggestion confirmed.", "Edited", "Internal", "Original Portal",
                     "Confirmed", "Rejected", "Excluded", "2.50 h"):
            self.assertContains(page, text)
        self.assertNotContains(self.page(edit=row.pk), "Save and confirm")

    def test_all_reviewed_keeps_manual_action_and_history(self):
        for row in self.sheet.suggestions.all():
            self.act(row, "reject")
        page = self.page()
        self.assertContains(page, "No suggestions left to review")
        self.assertContains(page, "Add work")
        self.assertContains(page, 'class="saved-line"', count=9)
        self.assertNotContains(page, 'value="reject"')

    def test_recorded_warning_and_missing_schedule(self):
        url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        page = self.client.post(url, {"hours": "9", "project_name": "Portal",
                                      "activity_date": "2026-12-10", "save_id": uuid4()}, follow=True)
        self.assertContains(page, "exceeds the schedule by 1.00 h")
        self.assertContains(page, "Over capacity by 1.00 h")
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=3).delete()
        self.assertContains(self.page(), "Schedule unavailable")
        self.total("9")

    def test_decision_csrf_checks_signed_in_and_valid_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        client.get(self.week, {"date": self.monday})
        data = {"action": "confirm", "version": source_version(self.task)}
        self.assertEqual(client.post(self.url(self.task), data).status_code, 403)
        self.total("0")
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.url(self.task), data).status_code, 302)
        self.total("3")

    def test_busy_save_can_be_retried(self):
        with patch("portal.views.sleep"), patch(
            "portal.views.save_entry", side_effect=OperationalError("database is locked"),
        ) as save:
            self.assertContains(self.act(self.task), "Could not save", status_code=503)
            self.assertEqual(save.call_count, 6)
        self.total("0")
        self.act(self.task)
        self.total("3")
