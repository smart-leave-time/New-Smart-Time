"""PB-11 project storage, database guards and sample data."""

from datetime import date
from decimal import Decimal
from io import StringIO

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import (
    EmployeeProfile, ManagerProfile, Project, ProjectAssignment, ProjectStatus, ProjectTask,
    WorkEnvironment,
)
from .projects import capacity_status, capacity_warning, next_project_id


class ProjectCase(TestCase):
    """PB-01 accounts, PB-02 activity and the PB-11 sample projects."""

    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.m1, cls.m2 = (ManagerProfile.objects.get(manager_id=c) for c in ("M01", "M02"))
        cls.e1, cls.e2, cls.e3 = (EmployeeProfile.objects.get(employee_id=c) for c in ("E01", "E02", "E03"))
        cls.portal, cls.mobile, cls.analytics, cls.internal = (
            Project.objects.get(project_id=c) for c in ("PR001", "PR002", "PR003", "PR004")
        )

    def complete(self, project):
        project.status = ProjectStatus.COMPLETED
        project.save()


class SampleProjectTests(ProjectCase):
    def test_demo_projects_assignments_and_environments(self):
        """AC13"""
        rows = Project.objects.order_by("project_id").values_list("project_id", "name", "manager__manager_id")
        self.assertEqual(list(rows), [
            ("PR001", "Portal", "M01"), ("PR002", "Mobile", "M01"),
            ("PR003", "Analytics", "M02"), ("PR004", "Internal", "M01"),
        ])
        team = ProjectAssignment.objects.order_by("project__project_id").values_list(
            "project__project_id", "employee__employee_id", "role", "planned_hours",
        )
        self.assertEqual(list(team), [
            ("PR001", "E01", "Developer", Decimal("30.00")),
            ("PR002", "E02", "Developer", Decimal("24.00")),
            ("PR003", "E03", "Data analyst", Decimal("32.00")),
            ("PR004", "E01", "Team member", Decimal("6.00")),
        ])
        self.assertEqual(
            [p.environments.count() for p in (self.portal, self.mobile, self.analytics, self.internal)],
            [3, 2, 2, 1],
        )
        self.assertFalse(ProjectTask.objects.exists())

    def test_demo_data_twice_creates_nothing(self):
        """AC13"""
        counts = [m.objects.count() for m in (Project, ProjectAssignment, WorkEnvironment)]
        out = StringIO()
        call_command("load_demo_data", stdout=out)
        self.assertIn("PB-01 profiles and timesheets created: 0.", out.getvalue())
        self.assertIn("PB-11 projects, assignments and environments created: 0.", out.getvalue())
        self.assertEqual([m.objects.count() for m in (Project, ProjectAssignment, WorkEnvironment)], counts)

    def test_demo_data_keeps_manager_edits(self):
        """AC13"""
        assignment = self.portal.assignments.get(employee=self.e1)
        assignment.planned_hours = Decimal("12.50")
        assignment.save()
        call_command("load_demo_data", stdout=StringIO())
        assignment.refresh_from_db()
        self.assertEqual(assignment.planned_hours, Decimal("12.50"))

    def test_admin_registration(self):
        for model in (Project, WorkEnvironment, ProjectAssignment, ProjectTask):
            config = admin.site.get_model_admin(model)
            self.assertTrue(config.list_display)
        config = admin.site.get_model_admin(Project)
        self.assertIn("project_id", config.get_readonly_fields(None, self.portal))
        self.assertIn("manager", config.get_readonly_fields(None, self.portal))


class ProjectRecordTests(ProjectCase):
    def test_generated_ids_continue_the_sequence(self):
        """AC1"""
        self.assertEqual(next_project_id(), "PR005")

    def test_name_is_unique_ignoring_case(self):
        """AC1"""
        copy = Project(project_id="PR090", name="portal", manager=self.m2, start_date=date(2026, 12, 1))
        with self.assertRaises(ValidationError):
            copy.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Project.objects.bulk_create([copy])

    def test_dates_status_and_name_rules(self):
        """AC1"""
        cases = [
            {"end_date": date(2026, 11, 30)},
            {"status": "cancelled"},
            {"name": "   "},
        ]
        for change in cases:
            with self.subTest(change=change):
                values = {"project_id": "PR091", "name": "New", "manager": self.m1,
                          "start_date": date(2026, 12, 1), **change}
                with self.assertRaises(ValidationError):
                    Project(**values).save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Project.objects.bulk_create([Project(**values)])
        open_ended = Project(project_id="PR092", name="Open", manager=self.m1, start_date=date(2026, 12, 1))
        open_ended.save()
        self.assertEqual(open_ended.status, ProjectStatus.PLANNED)

    def test_project_keeps_id_and_manager(self):
        """AC6"""
        for field, value in (("project_id", "PR099"), ("manager", self.m2)):
            project = Project.objects.get(pk=self.portal.pk)
            setattr(project, field, value)
            with self.subTest(field=field), self.assertRaises(ValidationError):
                project.save()

    def test_environment_type_link_and_duplicate(self):
        """AC2"""
        base = {"project": self.portal, "environment_type": "github", "name": "docs"}
        for change in ({"url": "ftp://files.example.com"}, {"url": "not a link"},
                       {"environment_type": "svn", "url": "https://svn.example.com"},
                       {"name": "Portal board", "environment_type": "jira",
                        "url": "https://jira.example.com/other"}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                WorkEnvironment(**{**base, **change}).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            WorkEnvironment.objects.bulk_create([WorkEnvironment(**base, url="ftp://files.example.com")])
        WorkEnvironment(**base, url="http://docs.example.com").save()

    def test_assignment_unique_hours_and_team(self):
        """AC3"""
        cases = [
            {"employee": self.e1, "planned_hours": Decimal("1.00")},  # Already on the team.
            {"employee": self.e2, "planned_hours": Decimal("168.01")},
            {"employee": self.e2, "planned_hours": Decimal("-1")},
            {"employee": self.e2, "planned_hours": Decimal("1.234")},
            {"employee": self.e3, "planned_hours": Decimal("1.00")},  # Reports to M02.
        ]
        for values in cases:
            with self.subTest(values=values), self.assertRaises(ValidationError):
                ProjectAssignment(project=self.portal, role="Tester", **values).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectAssignment.objects.bulk_create([
                ProjectAssignment(project=self.portal, employee=self.e3, role="Tester", planned_hours=1)
            ])
        edge = ProjectAssignment(project=self.portal, employee=self.e2, role="Tester", planned_hours=168)
        edge.save()
        self.assertTrue(edge.is_active)

    def test_task_key_and_assignee_must_be_on_team(self):
        """AC4"""
        ProjectTask(project=self.portal, task_key="T1", title="Write tests", assignee=self.e1).save()
        with self.assertRaises(ValidationError):
            ProjectTask(project=self.portal, task_key="T1", title="Again").save()
        with self.assertRaises(ValidationError):
            ProjectTask(project=self.portal, task_key="T2", title="Other", assignee=self.e2).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectTask.objects.bulk_create([
                ProjectTask(project=self.portal, task_key="T3", title="Other", assignee=self.e2)
            ])
        task = ProjectTask(project=self.portal, task_key="T4", title="Unassigned")
        task.save()
        self.assertEqual((task.status, task.source), ("to_do", "manual"))


class CompletedProjectTests(ProjectCase):
    def test_completed_project_rejects_model_writes(self):
        """AC9"""
        self.complete(self.internal)
        self.internal.name = "Renamed"
        with self.assertRaisesMessage(ValidationError, "Completed projects are read-only."):
            self.internal.save()
        writes = [
            WorkEnvironment(project=self.internal, environment_type="other", name="Wiki",
                            url="https://wiki.example.com"),
            ProjectAssignment(project=self.internal, employee=self.e2, role="Tester", planned_hours=1),
            ProjectTask(project=self.internal, task_key="T1", title="Late"),
        ]
        for record in writes:
            with self.subTest(model=type(record).__name__), self.assertRaises(ValidationError):
                record.save()

    def test_completed_project_rejects_database_writes(self):
        """AC9"""
        self.complete(self.internal)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Project.objects.filter(pk=self.internal.pk).update(name="Renamed")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.internal.assignments.update(planned_hours=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WorkEnvironment.objects.bulk_create([WorkEnvironment(
                project=self.internal, environment_type="other", name="Wiki", url="https://wiki.example.com",
            )])
        self.internal.refresh_from_db()
        self.assertEqual(self.internal.name, "Internal")


class CapacityTests(ProjectCase):
    def test_capacity_uses_active_assignments_and_schedule(self):
        """AC8"""
        self.assertEqual(capacity_status(self.e1), {
            "planned": Decimal("36.00"), "capacity": Decimal("40.00"), "over": False,
        })
        self.assertEqual(capacity_warning(self.e1), "")
        ProjectAssignment(project=self.mobile, employee=self.e1, role="Reviewer", planned_hours=5).save()
        status = capacity_status(self.e1)
        self.assertTrue(status["over"])
        self.assertIn("41.00 h", capacity_warning(self.e1, status))

    def test_inactive_and_completed_assignments_do_not_count(self):
        """AC8"""
        self.internal.assignments.update(is_active=False)
        self.assertEqual(capacity_status(self.e1)["planned"], Decimal("30.00"))
        self.internal.assignments.update(is_active=True)
        self.complete(self.internal)
        self.assertEqual(capacity_status(self.e1)["planned"], Decimal("30.00"))

    def test_missing_schedule_is_unknown_capacity(self):
        """AC8"""
        self.e2.employeeworkinghours_set.all().delete()
        status = capacity_status(self.e2)
        self.assertIsNone(status["capacity"])
        self.assertFalse(status["over"])
        self.assertIn("could not be checked", capacity_warning(self.e2))
