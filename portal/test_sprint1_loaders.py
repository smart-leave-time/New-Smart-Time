"""Sprint 1 review: the sample-data loaders refuse a sample ID that now belongs to other data.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from datetime import date
from io import StringIO

from django.core.management import CommandError
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TransactionTestCase

from .models import EmployeeProfile, ManagerProfile, Project, Timesheet, TimesheetStatus


class DemoProjectIdentityTests(TransactionTestCase):
    """A reused sample ID must never attach demo people or links to a different project."""

    def test_loader_refuses_a_sample_id_that_now_names_another_project(self):
        call_command("load_demo_data", stdout=StringIO())
        project = Project.objects.get(project_id="PR001")
        project.name = "Client Portal"
        project.save()
        project.assignments.all().delete()
        project.environments.all().delete()

        with self.assertRaisesMessage(CommandError, "Sample projects conflict with saved data"):
            call_command("load_demo_data", stdout=StringIO())

        self.assertFalse(project.assignments.exists())
        self.assertFalse(project.environments.exists())

    def test_loader_refuses_a_timesheet_id_for_a_different_week(self):
        users = get_user_model().objects
        manager = ManagerProfile.objects.create(user=users.create_user("M01"), manager_id="M01")
        employee = EmployeeProfile.objects.create(
            user=users.create_user("E01"), employee_id="E01", manager=manager,
        )
        wrong = Timesheet.objects.create(
            timesheet_id="TS01", employee=employee, week_start=date(2026, 11, 16),
            total_hours=3, status=TimesheetStatus.DRAFT,
        )

        with self.assertRaisesMessage(CommandError, "TS01 conflicts with another sheet"):
            call_command("load_demo_data", stdout=StringIO())

        wrong.refresh_from_db()
        self.assertEqual(wrong.week_start, date(2026, 11, 16))
        self.assertEqual(Timesheet.objects.count(), 1)
