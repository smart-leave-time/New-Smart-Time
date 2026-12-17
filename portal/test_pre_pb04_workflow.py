"""Stage 08 regression · The documented E01 week ends at exactly 4.25 recorded hours.

0.00 start, MT01 confirmed 0.50, JT01 changed to 2.50 and confirmed, JT02 rejected,
1.25 manual Portal hours. Then refresh, sign out and in, repeat saves and try other users.
"""

from decimal import Decimal
from io import StringIO
from uuid import uuid4

from django.core.management import call_command
from django.urls import reverse

from .entries import hours_breakdown
from .models import Timesheet
from .test_pb03_decisions import WeekCase


class E01WorkedExampleTests(WeekCase):
    def manual(self, save_id):
        return self.client.post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {
            "activity_date": "2026-12-08", "project_name": "Portal", "hours": "1.25", "save_id": save_id,
        }, follow=True)

    def test_recorded_total_reaches_and_keeps_425(self):
        steps = [self.sheet.total_hours]
        self.act(self.row("MT01"))
        self.sheet.refresh_from_db()
        steps.append(self.sheet.total_hours)
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.sheet.refresh_from_db()
        steps.append(self.sheet.total_hours)
        self.act(self.row("JT02"), "reject")
        self.sheet.refresh_from_db()
        steps.append(self.sheet.total_hours)
        save_id = str(uuid4())
        self.manual(save_id)
        self.sheet.refresh_from_db()
        steps.append(self.sheet.total_hours)
        self.assertEqual(steps, [Decimal(v) for v in ("0.00", "0.50", "3.00", "3.00", "4.25")])

        # Refresh and Load Week again.
        self.assertEqual(self.client.get(self.week, {"date": self.monday}).context["sheet"].total_hours,
                         Decimal("4.25"))
        self.client.post(self.week, {"date": self.monday})
        self.total("4.25")

        # Duplicate saves do not add hours.
        self.manual(save_id)
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        self.total("4.25")
        self.assertEqual(self.sheet.manual_entries.count(), 1)

        # Sign out, sign in with a password and reopen the week.
        user = self.employee.user
        user.set_password("only-in-test-db")
        user.save()
        self.client.post(reverse("portal:sign_out"))
        self.client.post(reverse("portal:sign_in"), {"username": user.username, "password": "only-in-test-db"})
        page = self.client.get(self.week, {"date": self.monday})
        self.assertEqual(page.context["sheet"].total_hours, Decimal("4.25"))
        self.assertContains(page, "4.25")

        # Another employee cannot change it. The manager cannot see the draft.
        self.client.force_login(self.other.user)
        self.assertEqual(self.act(self.sheet.suggestions.get(source_reference_id="JT03"), "reject").status_code, 403)
        self.assertEqual(self.client.post(reverse("portal:manual_entry", args=[self.sheet.timesheet_id]), {
            "activity_date": "2026-12-08", "project_name": "Mobile", "hours": "1", "save_id": str(uuid4()),
        }).status_code, 403)
        self.client.force_login(self.employee.manager.user)
        dashboard = self.client.get(reverse("portal:manager"))
        self.assertNotContains(dashboard, self.sheet.timesheet_id)
        self.assertEqual(dashboard.context["total_hours"], Decimal("10.00"))
        detail = reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id])
        self.assertEqual(self.client.get(detail).status_code, 403)

        # The pending sheet stays protected and every total still matches its entries.
        self.client.force_login(self.employee.user)
        self.assertEqual(self.client.post(reverse("portal:manual_entry", args=["TS01"]), {
            "activity_date": "2026-12-01", "project_name": "Portal", "hours": "1", "save_id": str(uuid4()),
        }).status_code, 403)
        self.total("4.25")
        hours = hours_breakdown(self.sheet)
        self.assertEqual((hours["opening"], hours["confirmed"], hours["manual"], hours["calculated"]),
                         (Decimal("0.00"), Decimal("3.00"), Decimal("1.25"), Decimal("4.25")))
        self.assertEqual(Timesheet.objects.get(timesheet_id="TS01").total_hours, Decimal("6.00"))
        out = StringIO()
        call_command("check_records", stdout=out)
        self.assertIn("No differences found.", out.getvalue())
