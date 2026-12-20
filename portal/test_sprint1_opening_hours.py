"""Sprint 1 review: opening hours are explained, kept and counted once.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.urls import reverse

from .models import Timesheet
from .test_pb03_decisions import WeekCase


class OpeningHoursTests(WeekCase):
    """PB-03: weekly total = opening hours + confirmed hours + manual hours, each counted once."""

    def add_manual(self, sheet, day, save_id):
        return self.client.post(reverse("portal:manual_entry", args=[sheet.timesheet_id]), {
            "activity_date": day, "project_name": "Portal", "hours": "1.50", "save_id": save_id,
        }, follow=True)

    def test_a_new_week_never_starts_with_opening_hours(self):
        for monday in (date(2026, 12, 14), date(2027, 1, 4)):
            self.client.post(self.week, {"date": monday})
            sheet = self.employee.timesheets.get(week_start=monday)
            self.assertEqual((sheet.opening_hours, sheet.total_hours), (0, 0))
        page = self.client.get(self.week, {"date": self.monday})
        self.assertNotContains(page, "earlier work without daily dates")

    def test_opening_hours_are_kept_counted_once_and_explained(self):
        old = Timesheet.objects.get(timesheet_id="TS04")
        self.assertEqual((old.opening_hours, old.total_hours), (2, 2))
        save_id = uuid4()
        for _ in range(2):  # The second time is a repeated click on the same form.
            self.add_manual(old, "2026-11-23", save_id)
        old.refresh_from_db()
        self.assertEqual((old.opening_hours, old.total_hours), (2, Decimal("3.50")))
        page = self.client.get(self.week, {"date": old.week_start})
        self.assertContains(page, "2.00 h of earlier work without daily dates")
        self.assertContains(page, "Do not add or confirm that work again.")
