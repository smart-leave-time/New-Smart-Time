"""D01 · The Django admin cannot change a weekly total, owner, week or status.

Repeats audit checks I48 and I49 with real admin requests, then checks that the
employee's own saves still calculate the total from the entries.
"""

from decimal import Decimal
from io import StringIO
from uuid import uuid4

from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, RequestFactory
from django.urls import reverse

from .entries import hours_breakdown
from .models import Timesheet
from .test_pb03_decisions import WeekCase

User = get_user_model()


class AdminCase(WeekCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.root = User.objects.create_superuser("admin-test")
        cls.staff = User.objects.create_user("staff-test", is_staff=True)
        cls.staff.user_permissions.add(Permission.objects.get(codename="change_timesheet"))

    def setUp(self):
        super().setUp()
        self.admin = Client()
        self.admin.force_login(self.root)

    def manual(self, day, hours, reference=None):
        url = reverse("portal:manual_entry", args=[reference or self.sheet.timesheet_id])
        return self.client.post(url, {
            "activity_date": day, "project_name": "Portal", "hours": hours, "save_id": str(uuid4()),
        }, follow=True)

    def build_450(self):
        """The audit sheet: 0.50 + 2.50 + 1.25 = 4.25, then MT02 0.25 on Internal = 4.50."""
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        self.manual("2026-12-08", "1.25")
        self.total("4.25")
        overlap = self.sheet.suggestions.get(source_reference_id="MT02")
        self.act(overlap, "edit_confirm", hours="0.25", project_name="Internal")
        self.total("4.50")

    def change_url(self, sheet):
        return reverse("admin:portal_timesheet_change", args=[sheet.pk])

    def admin_post(self, client, sheet, **changes):
        """Post the old admin change form, as the audit did, with one field changed."""
        client.get(self.change_url(sheet))
        token = client.cookies.get("csrftoken")
        return client.post(self.change_url(sheet), {
            "employee": sheet.employee_id, "week_start": sheet.week_start.isoformat(),
            "total_hours": str(sheet.total_hours), "status": sheet.status, "_save": "Save",
            "csrfmiddlewaretoken": token.value if token else "", **changes,
        })


class AdminTotalTests(AdminCase):
    def test_i48_draft_supported_by_450_cannot_become_500(self):
        self.build_450()
        self.assertEqual(self.admin_post(self.admin, self.sheet, total_hours="5.00").status_code, 403)
        self.total("4.50")
        self.assertTrue(hours_breakdown(self.sheet)["matches"])
        # The employee's next save is no longer blocked and is still calculated.
        self.assertContains(self.manual("2026-12-09", "1.00"), "Manual entry saved.")
        self.total("5.50")
        self.assertTrue(hours_breakdown(self.sheet)["matches"])

    def test_i49_pending_sheet_supported_by_600_cannot_become_700(self):
        pending = Timesheet.objects.get(timesheet_id="TS01")
        staff = Client(enforce_csrf_checks=True)  # Only change_timesheet, normal CSRF checks.
        staff.force_login(self.staff)
        self.assertEqual(staff.get(self.change_url(pending)).status_code, 200)  # Can still inspect.
        response = self.admin_post(staff, pending, total_hours="7.00")
        self.assertEqual(response.status_code, 403)
        self.assertNotContains(response, "CSRF", status_code=403)
        pending.refresh_from_db()
        self.assertEqual((pending.total_hours, pending.opening_hours, pending.status),
                         (Decimal("6.00"), Decimal("6.00"), "pending_review"))
        manager = Client()
        manager.force_login(self.employee.manager.user)
        self.assertContains(manager.get(reverse("portal:timesheet_detail", args=["TS01"])), "<dd>6.00</dd>")
        self.assertEqual(manager.get(reverse("portal:manager")).context["total_hours"], Decimal("10.00"))
        self.assertFalse(LogEntry.objects.exists())

    def test_owner_week_and_status_cannot_be_changed(self):
        self.build_450()
        for reference in (self.sheet.timesheet_id, "TS01", "TS04"):
            sheet = Timesheet.objects.get(timesheet_id=reference)
            before = Timesheet.objects.filter(pk=sheet.pk).values().get()
            for change in ({"employee": self.other.pk}, {"week_start": "2026-12-14"},
                           {"status": "approved"}, {"status": "rejected"},
                           {"status": "pending_review"}, {"status": "draft"}):
                with self.subTest(sheet=reference, change=change):
                    self.assertEqual(self.admin_post(self.admin, sheet, **change).status_code, 403)
            self.assertEqual(Timesheet.objects.filter(pk=sheet.pk).values().get(), before)

    def test_staff_without_timesheet_permission_is_denied(self):
        plain = Client()
        plain.force_login(User.objects.create_user("plain-staff", is_staff=True))
        pending = Timesheet.objects.get(timesheet_id="TS01")
        self.assertEqual(plain.get(self.change_url(pending)).status_code, 403)
        self.assertEqual(self.admin_post(plain, pending, total_hours="7.00").status_code, 403)
        pending.refresh_from_db()
        self.assertEqual(pending.total_hours, Decimal("6.00"))

    def test_no_add_delete_or_bulk_delete(self):
        pending = Timesheet.objects.get(timesheet_id="TS01")
        count = Timesheet.objects.count()
        delete = reverse("admin:portal_timesheet_delete", args=[pending.pk])
        self.assertEqual(self.admin.get(reverse("admin:portal_timesheet_add")).status_code, 403)
        self.assertEqual(self.admin.get(delete).status_code, 403)
        self.assertEqual(self.admin.post(delete, {"post": "yes"}).status_code, 403)
        request = RequestFactory().get("/")
        request.user = self.root
        self.assertNotIn("delete_selected", admin.site.get_model_admin(Timesheet).get_actions(request))
        self.assertEqual(Timesheet.objects.count(), count)

    def test_view_page_shows_read_only_breakdown(self):
        self.build_450()
        page = self.admin.get(self.change_url(self.sheet))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="_save"')
        self.assertNotContains(page, 'name="total_hours"')
        for text in ("Opening hours", "Confirmed suggestion hours", "3.25", "Manual entry hours", "1.25",
                     "Calculated total", "4.50", "Total matches entries"):
            self.assertContains(page, text)
        listing = self.admin.get(reverse("admin:portal_timesheet_changelist"))
        for text in (self.sheet.timesheet_id, "TS01", "Calculated total", "Total matches entries"):
            self.assertContains(listing, text)

    def test_legacy_opening_hours_stay_intact(self):
        legacy = Timesheet.objects.get(timesheet_id="TS04")
        self.assertEqual(self.admin_post(self.admin, legacy, total_hours="9.00").status_code, 403)
        legacy.refresh_from_db()
        self.assertEqual((legacy.opening_hours, legacy.total_hours), (Decimal("2.00"), Decimal("2.00")))
        # The owner can still add dated work. The undated opening hours are kept.
        self.assertContains(self.manual("2026-11-24", "1.00", reference="TS04"), "Manual entry saved.")
        legacy.refresh_from_db()
        self.assertEqual((legacy.opening_hours, legacy.total_hours), (Decimal("2.00"), Decimal("3.00")))
        self.assertTrue(hours_breakdown(legacy)["matches"])

    def test_portal_users_cannot_change_pending_sheet(self):
        url = reverse("portal:manual_entry", args=["TS01"])
        data = {"activity_date": "2026-12-01", "project_name": "Portal", "hours": "1", "save_id": str(uuid4())}
        for user in (self.employee.user, self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            with self.subTest(user=user.username):
                self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertEqual(Timesheet.objects.get(timesheet_id="TS01").total_hours, Decimal("6.00"))


class RecordCheckTests(AdminCase):
    def test_every_total_matches_its_components(self):
        self.build_450()
        for sheet in Timesheet.objects.all():
            with self.subTest(sheet=sheet.timesheet_id):
                hours = hours_breakdown(sheet)
                self.assertTrue(hours["matches"])
                self.assertEqual(hours["calculated"], hours["opening"] + hours["confirmed"] + hours["manual"])
        hours = hours_breakdown(self.sheet)
        self.assertEqual((hours["opening"], hours["confirmed"], hours["manual"]),
                         (Decimal("0.00"), Decimal("3.25"), Decimal("1.25")))
        out = StringIO()
        call_command("check_records", stdout=out)
        self.assertIn("No differences found. No records were changed.", out.getvalue())

    def test_older_difference_is_reported_but_never_overwritten(self):
        # Simulate an inconsistent historical record created before this correction.
        Timesheet.objects.filter(timesheet_id="TS04").update(total_hours=Decimal("2.50"))
        before = list(Timesheet.objects.order_by("pk").values())
        out = StringIO()
        with self.assertRaisesMessage(CommandError, "1 item needs review. No records were changed."):
            call_command("check_records", stdout=out)
        self.assertIn("TS04", out.getvalue())
        self.assertIn("stored 2.50 h, entries support 2.00 h", out.getvalue())
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)
        # The admin shows the difference and the employee path still refuses to build on it.
        listing = self.admin.get(reverse("admin:portal_timesheet_changelist"))
        self.assertContains(listing, 'alt="False"')
        page = self.manual("2026-11-24", "1.00", reference="TS04")
        self.assertContains(page, "The stored total differs from the entries.")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), before)
