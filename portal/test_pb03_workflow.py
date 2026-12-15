"""Integration boundaries, including two SQLite connections."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from threading import Barrier
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .models import Timesheet
from .test_pb03_decisions import WeekCase


class WorkflowTests(WeekCase):
    def test_second_employee_never_sees_first_employees_choices(self):
        self.client.force_login(self.other.user)
        self.client.post(self.week, {"date": self.monday})
        page = self.client.get(self.week, {"date": self.monday, "add": 1})
        self.assertContains(page, 'value="Mobile"')
        self.assertNotContains(page, 'value="Internal"')
        self.assertNotContains(page, 'value="Portal"')
        self.assertEqual(self.act(self.task, "reject").status_code, 403)

    def test_no_role_and_lost_access(self):
        self.client.force_login(get_user_model().objects.create_user(username="no-role"))
        self.assertEqual(self.act(self.task).status_code, 403)
        self.client.force_login(self.employee.user)
        self.employee.user.is_active = False
        self.employee.user.save()
        self.assertRedirects(self.client.post(self.url(self.task)), reverse("portal:sign_in"))
        self.total("0")

    def test_overlap_and_no_worklog_have_separate_choices(self):
        overlap = self.sheet.suggestions.get(source_reference_id="MT02")
        self.act(overlap, "edit_confirm", project_name="Internal", hours="0.50")
        self.act(self.row("JT02"), "reject")
        overlap.refresh_from_db()
        self.assertEqual(overlap.warning_message, "Overlap")
        self.assertIsNone(overlap.suggested_hours)
        self.total("0.50")

    def test_edited_entry_does_not_change_other_weeks_or_manager(self):
        self.act(self.task, "edit_confirm", project_name="Internal", hours="2.50")
        self.client.post(self.week, {"date": "2026-11-23"})
        page = self.client.post(self.week, {"date": self.monday}, follow=True)
        self.assertContains(page, "Edited")
        self.assertEqual(page.context["sheet"].total_hours, Decimal("2.50"))
        self.client.force_login(self.employee.manager.user)
        dashboard = self.client.get(reverse("portal:manager"))
        self.assertEqual(dashboard.context["total_hours"], 10)
        self.assertNotContains(dashboard, self.sheet.timesheet_id)


class ConcurrentManualTests(TransactionTestCase):
    def setUp(self):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        self.url = reverse("portal:manual_entry", args=["TS04"])

    def submit_pair(self, keys):
        start = Barrier(2, timeout=10)
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(self.sheet.employee.user)

        def submit(client, key):
            try:
                start.wait()
                return client.post(self.url, {
                    "save_id": key, "activity_date": "2026-11-24",
                    "project_name": "Portal", "hours": "1.25",
                }).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(submit, clients, keys)), [302, 302])
        self.sheet.refresh_from_db()

    def test_one_save_from_two_tabs(self):
        self.submit_pair([uuid4()] * 2)
        self.assertEqual(self.sheet.manual_entries.count(), 1)
        self.assertEqual(self.sheet.total_hours, Decimal("3.25"))

    def test_two_different_saves(self):
        self.submit_pair([uuid4(), uuid4()])
        self.assertEqual(self.sheet.manual_entries.count(), 2)
        self.assertEqual(self.sheet.total_hours, Decimal("4.50"))
