"""PB-10 · Approved leave on the timesheet and the team calendar (MPMT-16)."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse

from .leave_calendar import team_week
from .models import EmployeeWorkingHours, LeaveDay, ManagerProfile, Timesheet
from .test_pb07_leave_check import jan
from .test_pb09_leave_approval import ApprovalCase


class SyncCase(ApprovalCase):
    def approved(self, start, end=None, **values):
        _, leave = self.ask(start, end, **values)
        page = self.decide(leave)
        leave.refresh_from_db()
        self.assertEqual(leave.status, "approved")
        return leave, page

    def sheet(self, monday=jan(4)):
        return Timesheet.objects.create(
            timesheet_id=f"TS-{monday}", employee=self.ravi, week_start=monday, total_hours=0)

    def work(self, sheet, day, hours):
        sheet.manual_entries.create(activity_date=day, project_name="Portal", hours=hours, save_id=uuid4())
        sheet.total_hours += Decimal(hours)
        sheet.save()

    def week(self, day=jan(4)):
        return self.client.get(reverse("portal:my_timesheet"), {"date": day.isoformat()})

    def days(self):
        return list(LeaveDay.objects.order_by("leave_date", "pk").values_list("leave_date", "hours"))


class LeaveDayTests(SyncCase):
    def test_approval_adds_the_working_days_without_the_holiday(self):
        self.approved(jan(14), jan(18))  # Friday 15 is a holiday, then a weekend.
        self.assertEqual(self.days(), [(jan(14), Decimal(8)), (jan(18), Decimal(8))])

    def test_a_half_day_adds_half_the_scheduled_hours(self):
        EmployeeWorkingHours.objects.filter(employee=self.ravi, weekday=1).update(working_hours="7.50")
        self.approved(jan(5), duration="half", half="morning")
        self.assertEqual(self.days(), [(jan(5), Decimal("3.75"))])

    def test_waiting_rejected_and_repeated_decisions_add_nothing(self):
        _, leave = self.allowed(1, jan(5))
        self.assertEqual(self.days(), [])
        self.decide(leave, "rejected", "Busy")
        self.assertEqual(self.days(), [])
        again, _ = self.approved(jan(5))
        self.decide(again, version="old")
        self.assertEqual(len(self.days()), 1)

    def test_the_database_keeps_the_days_with_their_approval(self):
        _, waiting = self.allowed(1, jan(6))
        leave, _ = self.approved(jan(5))
        rows = LeaveDay.objects.all()
        for action in (
            lambda: LeaveDay.objects.create(request=waiting, leave_date=jan(6), hours=8),
            lambda: LeaveDay.objects.create(request=leave, leave_date=jan(7), hours=8),
            lambda: rows.update(hours=1), rows.delete,
        ):
            with self.assertRaises(IntegrityError), transaction.atomic():
                action()


class TimesheetTests(SyncCase):
    def test_leave_appears_in_the_week_and_does_not_change_recorded_hours(self):
        sheet = self.sheet()
        self.approved(jan(5), jan(6))
        page = self.week()
        self.assertContains(page, "Approved leave this week")
        self.assertContains(page, "Leave 8.00 h", count=2)
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, 0)
        call_command("check_records", verbosity=0)
        self.assertNotContains(self.week(jan(11)), "Approved leave")

    def test_leave_appears_before_the_week_is_loaded(self):
        self.approved(jan(5))
        page = self.week()
        self.assertContains(page, "No timesheet for this week")
        self.assertContains(page, "Approved leave this week")

    def test_existing_hours_are_flagged_for_the_manager_and_the_employee(self):
        sheet = self.sheet()
        self.work(sheet, jan(5), "4.00")
        text = "Tuesday 5 January 2027: approved leave and 4.00 h of recorded work on the same day"
        _, page = self.approved(jan(5), jan(6))
        self.assertContains(page, text)
        self.assertContains(self.week(), text, count=1)
        review = self.client.get(reverse("portal:send_week", args=[sheet.timesheet_id]))
        self.assertContains(review, text)
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, 4)  # Flagged, never changed.

    def test_a_sent_week_still_gets_the_leave_and_the_flag(self):
        sheet = self.sheet()
        self.work(sheet, jan(5), "4.00")
        send = reverse("portal:send_week", args=[sheet.timesheet_id])
        self.client.post(send, {"version": self.client.get(send).context["version"]})
        sheet.refresh_from_db()
        self.assertEqual(sheet.status, "pending_review")
        self.approved(jan(5), duration="half", half="afternoon")
        self.assertContains(self.week(), "approved leave and 4.00 h")
        detail = self.boss.get(reverse("portal:timesheet_detail", args=[sheet.timesheet_id]))
        self.assertContains(detail, "Afternoon &middot; LR04")
        self.assertContains(detail, "approved leave and 4.00 h")

    def test_leave_is_not_reported_as_a_short_week(self):
        sheet = self.sheet()
        for day in range(4, 8):
            self.work(sheet, jan(day), "8.00")
        send = reverse("portal:send_week", args=[sheet.timesheet_id])
        before = self.client.get(send)
        self.assertContains(before, "Short week")
        self.approved(jan(8))
        after = self.client.get(send)
        self.assertNotContains(after, "Short week")
        self.assertEqual(after.context["scheduled_total"], 32)
        # A summary opened before the approval cannot be sent any more.
        self.assertContains(self.client.post(send, {"version": before.context["version"]}, follow=True), "changed")


class CalendarTests(SyncCase):
    def cells(self, monday=jan(4)):
        return {row["member"].employee_id: [cell["text"] for cell in row["cells"]]
                for row in team_week(self.manager, monday)["rows"]}

    def test_full_and_half_days_holidays_and_days_off(self):
        self.approved(jan(12))
        self.approved(jan(13), duration="half", half="morning")
        self.assertEqual(self.cells(jan(11)), {
            "E01": ["Available", "On leave", "Morning off", "Available", "Holiday", "Not working", "Not working"],
            "E02": ["Available"] * 4 + ["Holiday", "Not working", "Not working"],
        })
        self.assertEqual([total["text"] for total in team_week(self.manager, jan(11))["totals"]], [
            "2 of 2", "1 of 2", "Morning 1, afternoon 2 of 2", "2 of 2"] + ["Nobody works"] * 3)

    def test_two_half_days_are_a_full_day(self):
        self.approved(jan(5), duration="half", half="morning")
        self.approved(jan(5), duration="half", half="afternoon")
        self.assertEqual(self.cells()["E01"][1], "On leave")

    def test_waiting_leave_is_not_on_the_calendar(self):
        self.allowed(1, jan(5))
        self.assertEqual(self.cells()["E01"][1], "Available")

    def test_the_team_and_its_manager_see_the_same_calendar_and_others_do_not(self):
        self.approved(jan(5))
        other = ManagerProfile.objects.create(
            manager_id="M02", user=get_user_model().objects.create_user("M02"))
        stranger = Client()
        stranger.force_login(other.user)
        url = reverse("portal:team_calendar")
        for client in (self.client, self.signed_in(self.maya), self.boss):
            self.assertContains(client.get(url, {"date": "2027-01-06"}), "On leave", count=1)
        self.assertNotContains(stranger.get(url, {"date": "2027-01-06"}), "E01")
        self.assertRedirects(Client().get(url), reverse("portal:sign_in"))

    def test_wrong_and_extreme_dates_still_show_a_calendar(self):
        url = reverse("portal:team_calendar")
        self.assertEqual(self.client.get(url).context["week_start"], date(2026, 12, 28))
        for value in ("x", "9999-12-31", "0001-01-01", "9999-12-26"):
            self.assertEqual(self.client.get(url, {"date": value}).status_code, 200)
