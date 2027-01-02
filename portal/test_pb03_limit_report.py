"""The read-only report of days above 24 hours, used to check existing data before deployment."""

from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext

from .test_pb03_daily_limit import LegacyHours
from .test_pb04_submission import SendCase


class DailyLimitReportTests(LegacyHours, SendCase):
    def report(self):
        output = StringIO()
        with CaptureQueriesContext(connection) as queries:
            call_command("report_daily_limit", stdout=output)
        return output.getvalue(), [query["sql"] for query in queries]

    def test_lists_only_days_above_the_limit_by_status_without_writing(self):
        self.act(self.task)  # 3.00 confirmed hours on 7 December.
        self.legacy(7, "21.01")
        self.legacy(9, "24")
        before = self.snapshot()
        text, queries = self.report()
        self.assertIn("Draft: 1\n", text)
        self.assertIn(f"  {self.sheet.timesheet_id} (E01, week of 2026-12-07): "
                      "Monday 7 December 24.01 h\n", text)
        self.assertNotIn("Wednesday", text)
        for other in ("Pending review: 0", "Approved: 0", "Needs correction: 0"):
            self.assertIn(other, text)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(all(sql.startswith(("SELECT", "PRAGMA query_only")) for sql in queries), queries)

    def test_exactly_24_is_not_listed_and_writing_works_again_afterwards(self):
        self.legacy(9, "24")
        text, _ = self.report()
        self.assertIn("0 timesheet(s) have a day above 24 hours.", text)
        self.legacy(10, "1")
        self.total("25")
