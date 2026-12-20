"""Real competing SQLite connections, using isolated test fixtures."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import connection, connections, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .test_pb05_fixtures import set_fixture_status
from .entries import correction_version, hours_breakdown
from .models import EmployeeProfile, JiraTaskActivity, ManagerProfile, Timesheet, TimesheetReview
from .reviews import decide_submission


class ConcurrentReviewTests(TransactionTestCase):
    def setUp(self):
        users = get_user_model().objects
        self.manager = ManagerProfile.objects.create(manager_id="RACE-M", user=users.create_user("race-m"))
        self.employee = EmployeeProfile.objects.create(
            employee_id="RACE-E", user=users.create_user("race-e"), manager=self.manager,
        )
        self.sheet = Timesheet.objects.create(
            timesheet_id="RACE-SHEET", employee=self.employee,
            week_start=date(2026, 12, 7), total_hours=2,
        )
        employee = Client()
        employee.force_login(self.employee.user)
        url = reverse("portal:send_week", args=[self.sheet.timesheet_id])
        employee.post(url, {"version": employee.get(url).context["version"]})
        self.event = self.sheet.submissions.get()
        self.clients = [Client(), Client()]
        for client in self.clients:
            client.force_login(self.manager.user)

    def tearDown(self):
        # Flush is test-only cleanup. Restore every delete guard immediately, and
        # never expose this bypass as application or database-update functionality.
        names = ("pb05_review_delete", "pb05_snapshot_delete", "pb04_submission_delete")
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger'")
            guards = dict(cursor.fetchall())
            for name in names:
                cursor.execute(f"DROP TRIGGER {name}")
            for table in ("portal_timesheetreview", "portal_submissionsnapshot", "portal_timesheetsubmission"):
                cursor.execute(f"DELETE FROM {table}")
            for name in names:
                cursor.execute(guards[name])
        set_fixture_status(Timesheet.objects.all(), "draft")
        super().tearDown()

    def race(self, decisions):
        barrier = Barrier(2, timeout=15)
        url = reverse("portal:review_timesheet", args=[self.sheet.timesheet_id])
        def post(pair):
            client, decision = pair
            try:
                barrier.wait()
                return client.post(url, {
                    "submission_id": self.event.pk, "decision": decision, "confirm": "on",
                    "reason": "Correct the hours." if decision == "rejected" else "",
                }).status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(post, zip(self.clients, decisions)))
        self.assertTrue(all(code in (302, 403) for code in results), results)
        self.assertEqual(TimesheetReview.objects.count(), 1)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, TimesheetReview.objects.get().decision)

    def test_simultaneous_approvals_create_one_decision(self):
        self.race(("approved", "approved"))

    def test_approval_racing_return_has_one_atomic_outcome(self):
        self.race(("approved", "rejected"))

    def test_simultaneous_returns_create_one_reason(self):
        self.race(("rejected", "rejected"))

    def returned_clients(self):
        decide_submission(self.manager.user, self.sheet.timesheet_id, self.event.pk, "rejected", "Add missing work.")
        self.sheet.refresh_from_db()
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(self.employee.user)
        return clients

    def together(self, actions):
        barrier = Barrier(2, timeout=15)
        def run(action):
            try:
                barrier.wait()
                return action()
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(run, actions))

    def test_simultaneous_resubmissions_create_one_new_cycle(self):
        clients = self.returned_clients()
        url = reverse("portal:send_week", args=[self.sheet.timesheet_id])
        version = clients[0].get(url).context["version"]
        codes = self.together([lambda c=c: c.post(url, {"version": version}).status_code for c in clients])
        self.assertEqual(codes, [302, 302])
        self.assertEqual(self.sheet.submissions.count(), 2)
        self.assertEqual(TimesheetReview.objects.count(), 1)
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.status, "pending_review")

    def test_correction_racing_resubmission_preserves_one_consistent_version(self):
        from uuid import uuid4
        clients = self.returned_clients()
        JiraTaskActivity.objects.create(
            task_id="RACE-TASK", employee=self.employee, activity_date=self.sheet.week_start,
            task_title="Example", project_name="Portal", has_activity=True, logged_hours=1,
        )
        send_url = reverse("portal:send_week", args=[self.sheet.timesheet_id])
        manual_url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        version = clients[0].get(send_url).context["version"]
        token = correction_version(self.sheet)
        codes = self.together([
            lambda: clients[0].post(send_url, {"version": version}).status_code,
            lambda: clients[1].post(manual_url, {
                "correction_version": token, "activity_date": self.sheet.week_start,
                "hours": "0.50", "project_name": "Portal", "save_id": str(uuid4()),
            }).status_code,
        ])
        self.assertTrue(all(code in (302, 403) for code in codes), codes)
        self.sheet.refresh_from_db()
        self.assertTrue(hours_breakdown(self.sheet)["matches"])
        if self.sheet.status == "pending_review":
            self.assertEqual(self.sheet.total_hours, 2)
            self.assertEqual(self.sheet.submissions.count(), 2)
        else:
            self.assertEqual(self.sheet.status, "rejected")
            self.assertEqual(str(self.sheet.total_hours), "2.50")
            self.assertEqual(self.sheet.submissions.count(), 1)

