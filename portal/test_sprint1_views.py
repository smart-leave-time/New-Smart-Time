"""Sprint 1 review: a refused entry shows the portal's own Access denied page.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from django.urls import reverse

from .test_pb03_decisions import WeekCase


class DeniedEntryTests(WeekCase):
    """PB-01 AC-04 and PB-03: every refused timesheet action shows the portal's "Access denied." page."""

    def test_foreign_and_unknown_weeks_get_the_same_access_denied_page(self):
        self.client.force_login(self.other.user)
        pages = []
        for reference, row in ((self.sheet.timesheet_id, self.task.pk), ("NOPE", 1), (self.sheet.timesheet_id, 2**64)):
            page = self.client.post(reverse("portal:decision", args=[reference, row]), {"action": "reject"})
            self.assertContains(page, "Access denied.", status_code=403)
            self.assertContains(page, "Sign out", status_code=403)  # The menu stays available.
            self.assertNotContains(page, self.sheet.timesheet_id, status_code=403)
            pages.append(page.content)
        manual = self.client.post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {})
        self.assertContains(manual, "Access denied.", status_code=403)
        self.task.refresh_from_db()
        self.assertEqual(self.task.confirmation_status, "unconfirmed")

    def test_manager_gets_the_same_text_as_on_other_employee_pages(self):
        self.client.force_login(self.employee.manager.user)
        self.assertEqual(self.client.post(self.url(self.task)).content, b"Access denied.")
