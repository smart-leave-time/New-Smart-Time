"""Sprint 1 review: dates on the timesheet detail page are days in Sri Lanka.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from datetime import UTC, datetime

from django.urls import reverse

from .models import Timesheet
from .test_pb03_decisions import WeekCase


class DetailDateTests(WeekCase):
    def test_dates_are_days_in_sri_lanka(self):
        """PB-01: 19:00 UTC is already half past midnight on the next day in Sri Lanka."""
        moment = datetime(2026, 12, 14, 19, 0, tzinfo=UTC)
        Timesheet.objects.filter(pk=self.sheet.pk).update(created_at=moment, updated_at=moment)
        page = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(page, "<dt>Created</dt><dd>15 Dec 2026</dd>")
        self.assertContains(page, "<dt>Last updated</dt><dd>15 Dec 2026</dd>")
