from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.db import IntegrityError
from django.test import Client
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .models import Timesheet
from .test_pb03_decisions import WeekCase


class ManualTests(WeekCase):
    def setUp(self):
        super().setUp()
        self.manual_url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        self.data = {
            "activity_date": "2026-12-08", "hours": "1.25",
            "project_name": "Portal", "save_id": str(uuid4()),
        }

    def add(self, **changes):
        return self.client.post(self.manual_url, {**self.data, **changes}, follow=True)

    def test_worked_example_and_dashboard(self):
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        page = self.add()
        self.total("4.25")
        days = page.context["days"]
        self.assertEqual([d["recorded"] for d in days], [3, Decimal("1.25"), 0, 0, 0, 0, 0])
        self.assertEqual(page.context["calculated_total"], Decimal("4.25"))
        self.assertEqual(page.context["suggested_total"], Decimal("12.50"))
        self.assertEqual(page.context["unconfirmed_count"], 6)
        dashboard = self.client.get(reverse("portal:employee"))
        self.assertEqual(dashboard.context["total_hours"], Decimal("12.25"))
        detail = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(detail, "4.25")

    def test_retry_and_changed_payload(self):
        self.add()
        self.add()
        conflict = self.add(hours="6")
        self.assertTrue(conflict.context["entry_form"].non_field_errors())
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))
        self.total("1.25")

    def test_back_to_same_add_work_address_does_not_save_twice(self):
        page = self.client.get(self.week, {"date": self.monday})
        add_url = reverse("portal:my_timesheet", query={
            "date": self.monday.isoformat(), "add": page.context["new_save_id"],
        })
        self.assertContains(page, f'href="{add_url.replace("&", "&amp;")}#entry-editor"')
        for _ in range(2):
            form_page = self.client.get(add_url)
            page = self.add(save_id=form_page.context["entry_form"]["save_id"].value())
        self.assertEqual(self.sheet.manual_entries.count(), 1)
        self.total("1.25")
        self.assertContains(page, "This manual entry was already saved.")

    def test_two_intended_entries_and_multiple_suggestions(self):
        self.act(self.row("MT01"))
        self.act(self.task)
        for _ in range(2):
            self.add(hours="0.01", save_id=uuid4())
        self.assertEqual(self.sheet.manual_entries.count(), 2)
        self.total("3.52")

    def test_every_field_required(self):
        for key in self.data:
            with self.subTest(key=key):
                page = self.add(**{key: ""})
                self.assertIn(key, page.context["entry_form"].errors)
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_invalid_dates_project_identifier_and_hours(self):
        bad = {
            "activity_date": ("not-a-day", "2026-02-29", "2026-12-06", "2026-12-14"),
            "project_name": ("Mobile", "Unknown", " "),
            "save_id": ("broken",),
            "hours": ("0", "-2", "0.001", "Infinity", "NaN", "abc", "168.01", "1000"),
        }
        for field, values in bad.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    page = self.add(**{field: value})
                    self.assertIn(field, page.context["entry_form"].errors)
        self.total("0")
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_week_edges_capacity_and_daily_limit(self):
        self.add(activity_date="2026-12-07", hours="24")
        page = self.add(activity_date="2026-12-07", hours="0.01", save_id=uuid4())
        self.assertIn("This would exceed the daily limit of 24 hours.",
                      page.context["entry_form"].errors["hours"])
        page = self.add(activity_date="2026-12-13", hours="0.50", save_id=uuid4())
        self.total("24.50")
        self.assertEqual(page.context["days"][0]["recorded_excess"], 16)
        self.assertEqual(page.context["days"][6]["recorded_excess"], Decimal("0.50"))

    def test_daily_limit_counts_confirmed_and_manual_hours_together(self):
        self.act(self.task)  # JT01: 3.00 hours on 7 December.
        page = self.add(activity_date="2026-12-07", hours="21.01")
        self.assertIn("This would exceed the daily limit of 24 hours.",
                      page.context["entry_form"].errors["hours"])
        self.total("3")
        self.add(activity_date="2026-12-07", hours="21")
        self.total("24")
        meeting = self.row("MT01")
        page = self.act(meeting)
        self.assertContains(page, "This would exceed the daily limit of 24 hours.")
        meeting.refresh_from_db()
        self.assertEqual(meeting.confirmation_status, "unconfirmed")
        self.total("24")

    def test_weekly_limit_includes_prior_work_and_allows_exact_retry(self):
        self.act(self.task)  # 3.00 hours on Monday, so Monday has room for 21 more.
        for offset, hours in enumerate(("21",) + ("24",) * 6):
            last = {"activity_date": f"2026-12-{7 + offset:02d}", "hours": hours, "save_id": uuid4()}
            self.add(**last)
        self.total("168")
        self.assertContains(self.add(**last), "This manual entry was already saved.")
        page = self.add(hours="0.01", save_id=uuid4())
        self.assertIn("This would exceed the weekly limit of 168 hours.",
                      page.context["entry_form"].errors["hours"])
        self.total("168")
        self.assertEqual(self.sheet.manual_entries.count(), 7)

    def test_old_draft_with_no_suggestions(self):
        url = reverse("portal:manual_entry", args=["TS04"])
        for _ in range(2):
            page = self.client.post(url, {**self.data, "activity_date": "2026-11-24"}, follow=True)
        sheet = page.context["sheet"]
        self.assertEqual(sheet.opening_hours, 2)
        self.assertEqual(sheet.total_hours, Decimal("3.25"))
        self.assertEqual(page.context["calculated_total"], sheet.total_hours)
        self.assertFalse(sheet.suggestions.exists())

    def test_no_access_without_correct_role_owner_or_csrf(self):
        self.assertEqual(self.client.get(self.manual_url).status_code, 405)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        self.assertEqual(client.post(self.manual_url, self.data).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(self.manual_url, self.data), reverse("portal:sign_in"))
        for user in (self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            self.assertEqual(self.add().status_code, 403)
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_locked_status_rechecked(self):
        for status in ("pending_review", "approved", "rejected"):
            set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), status)
            self.assertEqual(self.add().status_code, 403)
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_manual_rollback_if_week_cannot_save(self):
        with patch.object(Timesheet, "save", side_effect=IntegrityError):
            self.add()
        self.assertFalse(self.sheet.manual_entries.exists())
        self.total("0")
