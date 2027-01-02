"""PB-09 · The manager approves or rejects leave (MPMT-15). Ravi has 8 days, Maya 3."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    EmployeeProfile, EmployeeWorkingHours, Holiday, LeaveAccount, LeaveDecision, LeaveRequest, ManagerProfile,
)
from .test_pb07_leave_check import add_rules, jan
from .test_pb08_leave_warnings import WarningCase


class ApprovalCase(WarningCase):
    def setUp(self):
        super().setUp()
        self.boss = Client()
        self.boss.force_login(self.manager.user)

    def page(self, leave, client=None):
        return (client or self.boss).get(reverse("portal:team_leave_request", args=[leave.reference]))

    def decide(self, leave, decision="approved", reason="", client=None, version=None):
        if version is None:
            version = self.page(leave).context["form"].initial["version"]
        return (client or self.boss).post(
            reverse("portal:team_leave_request", args=[leave.reference]),
            {"version": version, "decision": decision, "reason": reason}, follow=True)

    def balance(self, employee=None):
        return LeaveAccount.objects.get(employee=employee or self.ravi).leave_balance

    def status(self, leave):
        return LeaveRequest.objects.get(pk=leave.pk).status


class DecisionTests(ApprovalCase):
    def test_approval_deducts_the_days_once(self):
        _, leave = self.allowed(3, jan(4), jan(6))
        version = self.page(leave).context["form"].initial["version"]
        page = self.decide(leave, version=version)
        self.assertContains(page, "LR04 is approved. 3 days deducted.")
        self.assertEqual((self.status(leave), self.balance()), ("approved", Decimal(5)))
        again = self.decide(leave, version=version)
        self.assertContains(again, "no longer waits for approval")
        self.assertEqual((self.balance(), LeaveDecision.objects.count()), (Decimal(5), 1))

    def test_a_half_day_and_a_holiday_deduct_the_right_days(self):
        self.decide(self.allowed("0.5", jan(5), duration="half", half="morning")[1])
        self.decide(self.allowed(1, jan(14), jan(15))[1])
        self.assertEqual(self.balance(), Decimal("6.5"))

    def test_rejection_needs_a_reason_and_changes_no_balance(self):
        _, leave = self.allowed(1, jan(5))
        for empty in ("", "   "):
            self.assertContains(self.decide(leave, "rejected", empty), "Enter a reason.")
            self.assertEqual(self.status(leave), "pending_approval")
        self.decide(leave, "rejected", "Release week <b>")
        self.assertEqual((self.status(leave), self.balance()), ("rejected", Decimal(8)))
        page = self.client.get(reverse("portal:leave_result", args=[leave.reference]))
        self.assertContains(page, "Reason: Release week &lt;b&gt;")
        self.assertContains(page, "has not changed")
        self.allowed(1, jan(5))  # The dates are free again.

    def test_a_decision_must_be_chosen(self):
        _, leave = self.allowed(1, jan(5))
        for choice in ("", "cancelled"):
            self.decide(leave, choice)
            self.assertEqual(self.status(leave), "pending_approval")

    def test_the_employee_sees_the_approval_and_the_new_balance(self):
        _, leave = self.allowed(2, jan(4), jan(5))
        self.decide(leave)
        self.assertContains(self.client.get(reverse("portal:leave_result", args=[leave.reference])),
                            "2 days deducted. The balance was then 6 days.")
        self.assertEqual(self.client.get(reverse("portal:leave")).context["balance"],
                         {"balance": "6 days", "waiting": "0 days", "available": "6 days"})


class InformationTests(ApprovalCase):
    def test_the_manager_sees_hours_warnings_and_absences(self):
        self.project("P1", 36, end=jan(5))
        self.leave(self.maya, jan(5))
        _, leave = self.allowed(1, jan(5))
        page = self.page(leave)
        for text in ("36 h", "32 h", "during this leave", "nobody else in the team", "E02 (E02)", "8 days", "7 days",
                     "You can still approve"):
            self.assertContains(page, text)
        self.decide(leave)  # Blocked is advice only.
        decision = LeaveDecision.objects.get()
        self.assertEqual((self.status(leave), decision.warning_level), ("approved", "Blocked"))
        self.assertContains(self.page(leave), "during this leave")  # The saved warnings stay.

    def test_waiting_requests_of_the_team_are_listed_as_absences(self):
        self.request_leave(jan(5), client=self.signed_in(self.maya))
        _, leave = self.allowed(1, jan(5))
        self.assertContains(self.page(leave), "Pending approval", count=2)

    def test_the_list_and_the_dashboard_show_waiting_requests(self):
        _, leave = self.allowed(1, jan(5))
        self.assertContains(self.boss.get(reverse("portal:manager")), "1 leave request waiting")
        listed = self.boss.get(reverse("portal:team_leave"))
        self.assertContains(listed, leave.reference)
        self.assertContains(listed, "level-ok")
        self.decide(leave)
        listed = self.boss.get(reverse("portal:team_leave"))
        self.assertContains(listed, "No leave requests wait")
        self.assertContains(listed, "Latest decisions")


class AccessTests(ApprovalCase):
    def test_only_the_current_manager_can_open_and_decide(self):
        _, leave = self.allowed(1, jan(5))
        version = self.page(leave).context["form"].initial["version"]
        other = ManagerProfile.objects.create(
            manager_id="M02", user=get_user_model().objects.create_user("M02"))
        stranger = Client()
        stranger.force_login(other.user)
        for client in (stranger, self.client):
            self.assertEqual(self.page(leave, client).status_code, 403)
            self.assertEqual(self.decide(leave, client=client, version=version).status_code, 403)
        self.assertEqual(self.client.get(reverse("portal:team_leave")).status_code, 403)
        self.assertNotContains(stranger.get(reverse("portal:team_leave")), leave.reference)
        self.assertEqual(self.boss.get(reverse("portal:team_leave_request", args=["LR99"])).status_code, 403)
        self.assertEqual(self.status(leave), "pending_approval")
        EmployeeProfile.objects.filter(pk=self.ravi.pk).update(manager=other)
        self.assertEqual(self.decide(leave, version=version).status_code, 403)
        self.assertEqual(self.page(leave, stranger).status_code, 200)

    def test_signed_out_visitors_go_to_sign_in(self):
        self.assertRedirects(Client().get(reverse("portal:team_leave")), reverse("portal:sign_in"))


class ChangedTests(ApprovalCase):
    def test_changed_figures_must_be_seen_before_approval(self):
        _, leave = self.allowed(2, jan(4), jan(5))
        version = self.page(leave).context["form"].initial["version"]
        Holiday.objects.create(holiday_id="H9", holiday_date=jan(4), name="New holiday")
        self.assertContains(self.decide(leave, version=version), "changed after you opened it")
        self.assertEqual(self.balance(), Decimal(8))
        self.decide(leave)
        self.assertEqual(self.balance(), Decimal(7))

    def test_a_balance_that_is_too_low_now_stops_approval_but_not_rejection(self):
        _, leave = self.allowed(3, jan(4), jan(6))
        self.details(self.ravi, "permanent", 2)
        self.assertContains(self.page(leave), "but the employee has 2 days available")
        self.decide(leave)
        self.assertEqual((self.status(leave), self.balance()), ("pending_approval", Decimal(2)))
        self.decide(leave, "rejected", "No days left")
        self.assertEqual(self.status(leave), "rejected")

    def test_missing_details_stop_approval(self):
        _, leave = self.allowed(1, jan(5))
        self.details(self.ravi, "permanent", None)
        self.assertContains(self.page(leave), "the leave balance is not recorded")
        self.decide(leave)
        self.assertEqual(self.status(leave), "pending_approval")

    def test_an_unchecked_request_cannot_be_decided(self):
        self.details(self.ravi, None, None)
        _, leave = self.ask(jan(5))
        self.assertContains(self.page(leave), "has not passed the leave check")
        self.decide(leave, version="x")
        self.assertEqual(self.status(leave), "pending_validation")

    def test_a_failure_halfway_saves_nothing(self):
        _, leave = self.allowed(1, jan(5))
        with patch.object(LeaveAccount, "save", side_effect=OperationalError("disk")):
            self.assertContains(self.decide(leave), "could not be saved")
        self.assertEqual((self.status(leave), self.balance(), LeaveDecision.objects.count()),
                         ("pending_approval", Decimal(8), 0))


class DatabaseTests(ApprovalCase):
    def refused_by_database(self, action):
        with self.assertRaises(IntegrityError), transaction.atomic():
            action()

    def test_a_decision_and_its_status_are_final(self):
        _, leave = self.allowed(1, jan(5))
        requests = LeaveRequest.objects.filter(pk=leave.pk)
        self.refused_by_database(lambda: requests.update(status="approved"))  # No decision yet.
        self.decide(leave)
        decisions = LeaveDecision.objects.all()
        self.refused_by_database(lambda: decisions.update(days=5))
        self.refused_by_database(decisions.delete)
        self.refused_by_database(lambda: requests.update(status="pending_approval"))

    def test_the_model_checks_the_decider_and_the_sum(self):
        _, leave = self.allowed(1, jan(5))
        good = {"request": leave, "decided_by": self.manager.user, "decided_at": timezone.now(), "decision": "approved",
                "days": 1, "balance_before": 8, "balance_after": 7, "warning_level": "OK"}
        for change in ({"decided_by": self.ravi.user}, {"balance_after": 6}, {"reason": "x"}, {"decision": "rejected"}):
            with self.assertRaises(ValidationError):
                LeaveDecision.objects.create(**{**good, **change})


class ConcurrentApprovalTests(TransactionTestCase):
    """Two browser tabs of the manager save at the same moment, each on its own connection."""

    def setUp(self):
        users = get_user_model().objects
        manager = ManagerProfile.objects.create(manager_id="RACE-M", user=users.create_user("race-m"))
        self.employee = EmployeeProfile.objects.create(
            employee_id="RACE-E", user=users.create_user("race-e"), manager=manager)
        for weekday in range(7):
            EmployeeWorkingHours.objects.create(employee=self.employee, weekday=weekday, working_hours=8)
        add_rules()
        LeaveAccount.objects.create(employee=self.employee, employee_type="permanent", leave_balance=8)
        self.tabs = [Client(), Client()]
        for tab in self.tabs:
            tab.force_login(manager.user)

    def tearDown(self):
        # Test-only cleanup: decisions and leave days cannot be deleted while their guards exist.
        with transaction.atomic(), connection.cursor() as cursor:
            for name, table in (("pb10_day_kept", "portal_leaveday"), ("pb09_decision_kept", "portal_leavedecision")):
                cursor.execute("SELECT sql FROM sqlite_master WHERE name = %s", [name])
                guard = cursor.fetchone()[0]
                cursor.execute(f"DROP TRIGGER {name}")
                cursor.execute(f"DELETE FROM {table}")
                cursor.execute(guard)
        super().tearDown()

    def together(self, decisions):
        day = timezone.localdate() + timezone.timedelta(days=30)
        leave = LeaveRequest.objects.create(
            reference="LR04", employee=self.employee, submission_id="0" * 32, start_date=day, end_date=day,
            duration="full", status="pending_approval")
        url = reverse("portal:team_leave_request", args=["LR04"])
        version = self.tabs[0].get(url).context["form"].initial["version"]
        barrier = Barrier(2, timeout=15)

        def post(pair):
            tab, decision = pair
            try:
                barrier.wait()
                return tab.post(url, {"version": version, "decision": decision, "reason": "Busy"}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(post, zip(self.tabs, decisions))), [302, 302])
        leave.refresh_from_db()
        return leave.status, LeaveAccount.objects.get().leave_balance, LeaveDecision.objects.count()

    def test_two_approvals_deduct_once(self):
        self.assertEqual(self.together(["approved", "approved"]), ("approved", Decimal(7), 1))

    def test_approve_and_reject_keep_one_decision(self):
        status, balance, count = self.together(["approved", "rejected"])
        self.assertEqual(count, 1)
        self.assertEqual(balance, Decimal(7) if status == "approved" else Decimal(8))
