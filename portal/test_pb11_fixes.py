"""PB-11 reassessment fixes N01 to N07 (18 December 2026)."""

from datetime import date
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connection, transaction
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import EmployeeProfile, Project, ProjectAssignment, ProjectStatus, ProjectTask, WorkEnvironment
from .projects import PROJECT_BUSY
from .test_pb11_models import ProjectCase

LOCK = "UPDATE portal_project SET id = id WHERE 0"
PB11_MODELS = (Project, WorkEnvironment, ProjectAssignment, ProjectTask)


def url(name, code="PR001"):
    return reverse(f"portal:{name}", args=[code])


def project_data(**values):
    data = {"name": "Portal", "description": "", "start_date": "2026-12-01", "end_date": "", "status": "active"}
    data.update(values)
    return data


def item_posts(case):
    """One valid post per add form on PR001."""
    return {
        "project_environment": {"environment-environment_type": "other", "environment-name": "Wiki",
                                "environment-url": "https://wiki.example.com"},
        "project_member": {"member-employee": case.e2.pk, "member-role": "Tester",
                           "member-planned_hours": "2.00", "member-is_active": "on"},
        "project_task": {"task-task_key": "T9", "task-title": "Check", "task-status": "to_do", "task-assignee": ""},
    }


def snapshot():
    return [list(model.objects.order_by("pk").values()) for model in PB11_MODELS]


class BusyDatabaseTests(ProjectCase):
    """N01: two saves at once gave HTTP 500 and lost one of them."""

    def setUp(self):
        self.client.force_login(self.m1.user)

    def test_every_write_takes_the_write_lock_first(self):
        posts = [
            (reverse("portal:project_create"), project_data(name="Billing")),
            (url("project_edit"), project_data(description="Updated")),
            (url("project_load_jira"), {}),
            *[(url(name), data) for name, data in item_posts(self).items()],
        ]
        for target, data in posts:
            with self.subTest(target=target), CaptureQueriesContext(connection) as ctx:
                self.client.post(target, data)
            statements = [query["sql"] for query in ctx.captured_queries]
            with self.subTest(target=target):
                self.assertIn(LOCK, statements)
                # The lock is the first statement inside the view's transaction.
                self.assertTrue(statements[statements.index(LOCK) - 1].startswith("SAVEPOINT"))

    def test_busy_database_shows_a_message_keeps_input_and_saves_nothing(self):
        before = snapshot()
        busy = OperationalError("database is locked")
        with patch("portal.views.write_lock", side_effect=busy), self.assertLogs("portal.views", "WARNING") as logs:
            page = self.client.post(reverse("portal:project_create"), project_data(name="Billing"))
            self.assertContains(page, PROJECT_BUSY)
            self.assertContains(page, 'value="Billing"')
            page = self.client.post(url("project_edit"), project_data(description="Kept text"))
            self.assertContains(page, PROJECT_BUSY)
            self.assertContains(page, "Kept text")
            for name, data in item_posts(self).items():
                with self.subTest(name=name):
                    page = self.client.post(url(name), data)
                    self.assertEqual(page.status_code, 200)
                    self.assertContains(page, PROJECT_BUSY)
        self.assertEqual(len(logs.records), 5)
        with patch("portal.projects.write_lock", side_effect=busy), self.assertLogs("portal.views", "WARNING"):
            page = self.client.post(url("project_load_jira"), follow=True)
            self.assertContains(page, PROJECT_BUSY)
        self.assertEqual(snapshot(), before)


class DeleteGuardTests(ProjectCase):
    """N02: the admin could delete a completed project and everything in it."""

    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser("pb11-admin")
        self.client.force_login(self.admin_user)
        ProjectTask(project=self.mobile, task_key="M1", title="Ship", assignee=self.e2).save()
        self.complete(self.mobile)

    def test_database_refuses_deleting_a_completed_project_or_its_items(self):
        before = snapshot()
        for model in PB11_MODELS:
            rows = model.objects.filter(pk=self.mobile.pk) if model is Project else model.objects.filter(
                project=self.mobile,
            )
            with self.subTest(model=model.__name__):
                self.assertTrue(rows.exists())
                with self.assertRaisesMessage(IntegrityError, "Completed projects are read-only"), \
                        transaction.atomic():
                    rows.delete()
        self.assertEqual(snapshot(), before)

    def test_admin_shows_completed_projects_view_only(self):
        items = {
            "project": self.mobile,
            "workenvironment": self.mobile.environments.first(),
            "projectassignment": self.mobile.assignments.first(),
            "projecttask": self.mobile.tasks.first(),
        }
        before = snapshot()
        for name, obj in items.items():
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(f"admin:portal_{name}_change", args=[obj.pk])).status_code, 200)
                self.assertEqual(self.client.post(reverse(f"admin:portal_{name}_change", args=[obj.pk]), {}).status_code, 403)
                self.assertEqual(self.client.get(reverse(f"admin:portal_{name}_delete", args=[obj.pk])).status_code, 403)
                self.assertEqual(self.client.post(reverse(f"admin:portal_{name}_delete", args=[obj.pk]),
                                                  {"post": "yes"}).status_code, 403)
        self.assertEqual(snapshot(), before)

    def test_no_bulk_delete_for_project_records(self):
        request = RequestFactory().get("/admin/")
        request.user = self.admin_user
        for model in PB11_MODELS:
            with self.subTest(model=model.__name__):
                self.assertNotIn("delete_selected", admin.site.get_model_admin(model).get_actions(request))

    def test_items_of_open_projects_can_still_be_deleted(self):
        environment = self.portal.environments.first()
        page = self.client.post(reverse("admin:portal_workenvironment_delete", args=[environment.pk]), {"post": "yes"})
        self.assertEqual(page.status_code, 302)
        self.assertFalse(WorkEnvironment.objects.filter(pk=environment.pk).exists())

    def test_an_open_project_with_team_and_tasks_can_still_be_deleted(self):
        ProjectTask(project=self.portal, task_key="P1", title="Plan", assignee=self.e1).save()
        page = self.client.post(reverse("admin:portal_project_delete", args=[self.portal.pk]), {"post": "yes"})
        self.assertEqual(page.status_code, 302)
        for model in PB11_MODELS[1:]:
            self.assertFalse(model.objects.filter(project_id=self.portal.pk).exists())


class EmployeeMoveTests(ProjectCase):
    """N03: a moved employee stayed active on the old team's projects and could not be removed."""

    def setUp(self):
        self.closed = Project(project_id="PR005", name="Closed", manager=self.m1, start_date=date(2026, 12, 1))
        self.closed.save()
        ProjectAssignment(project=self.closed, employee=self.e1, role="Developer", planned_hours=1).save()
        self.complete(self.closed)

    def active_projects(self, employee):
        return sorted(ProjectAssignment.objects.filter(employee=employee, is_active=True).values_list(
            "project__project_id", flat=True,
        ))

    def test_moving_an_employee_ends_assignments_on_the_old_teams_open_projects(self):
        self.assertEqual(self.active_projects(self.e1), ["PR001", "PR004", "PR005"])
        self.e1.manager = self.m2
        self.e1.save()
        # The completed project is history and stays unchanged.
        self.assertEqual(self.active_projects(self.e1), ["PR005"])
        self.assertEqual(ProjectAssignment.objects.filter(employee=self.e1).count(), 3)
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:my_projects"))
        self.assertNotContains(page, "PR001")
        self.assertNotContains(page, "PR004")
        self.client.force_login(self.m1.user)
        self.assertContains(self.client.get(url("project_detail")), "Inactive")

    def test_a_direct_update_is_handled_by_the_database(self):
        EmployeeProfile.objects.filter(pk=self.e1.pk).update(manager=self.m2)
        self.assertEqual(self.active_projects(self.e1), ["PR005"])
        self.assertEqual(self.active_projects(self.e2), ["PR002"])

    def test_admin_says_which_assignments_ended(self):
        self.client.force_login(get_user_model().objects.create_superuser("pb11-admin"))
        page = self.client.post(reverse("admin:portal_employeeprofile_change", args=[self.e1.pk]),
                                {"manager": self.m2.pk}, follow=True)
        self.assertContains(page, "E01 now reports to M02, so their assignments on PR001, PR004 were marked inactive.")

    def test_a_former_report_cannot_be_made_active_again(self):
        self.e1.manager = self.m2
        self.e1.save()
        assignment = ProjectAssignment.objects.get(project=self.portal, employee=self.e1)
        assignment.role = "Former developer"
        assignment.save()  # An inactive row of a former report can still be corrected.
        assignment.is_active = True
        with self.assertRaises(ValidationError):
            assignment.save()
        with self.assertRaisesMessage(IntegrityError, "Assign only the project manager team"), transaction.atomic():
            ProjectAssignment.objects.filter(pk=assignment.pk).update(is_active=True)
        with self.assertRaisesMessage(IntegrityError, "Assign only the project manager team"), transaction.atomic():
            ProjectAssignment.objects.filter(pk=assignment.pk).update(is_active=False, employee=self.e3)

    def test_older_stuck_rows_can_be_marked_inactive(self):
        # Data saved before this fix could hold an active former report.
        with connection.cursor() as cursor:
            cursor.execute("DROP TRIGGER pb11_member_moved")  # Rolled back with the test.
        self.e1.manager = self.m2
        self.e1.save()
        assignment = ProjectAssignment.objects.get(project=self.portal, employee=self.e1)
        self.assertTrue(assignment.is_active)
        assignment.is_active = False
        assignment.save()
        self.assertFalse(ProjectAssignment.objects.get(pk=assignment.pk).is_active)

    def test_moving_back_keeps_the_assignments_inactive_until_the_manager_reactivates_them(self):
        self.e1.manager = self.m2
        self.e1.save()
        self.e1.manager = self.m1
        self.e1.save()
        self.assertEqual(self.active_projects(self.e1), ["PR005"])
        self.client.force_login(self.m1.user)
        self.client.post(url("project_member"), {"member-employee": self.e1.pk, "member-role": "Developer",
                                                 "member-planned_hours": "30.00", "member-is_active": "on"})
        self.assertEqual(self.active_projects(self.e1), ["PR001", "PR005"])


class AssignmentDeleteTests(ProjectCase):
    """N04: deleting an assignment left tasks assigned to someone off the team."""

    def setUp(self):
        ProjectAssignment(project=self.portal, employee=self.e2, role="Tester", planned_hours=1).save()
        for key, project, assignee in (("A1", self.portal, self.e1), ("A2", self.portal, self.e2),
                                       ("B1", self.internal, self.e1)):
            ProjectTask(project=project, task_key=key, title=key, assignee=assignee).save()

    def assignees(self):
        return dict(ProjectTask.objects.values_list("task_key", "assignee__employee_id"))

    def test_deleting_an_assignment_unassigns_only_that_employees_tasks_on_that_project(self):
        ProjectAssignment.objects.get(project=self.portal, employee=self.e1).delete()
        self.assertEqual(self.assignees(), {"A1": None, "A2": "E02", "B1": "E01"})
        task = ProjectTask.objects.get(task_key="A1")
        task.title = "Still editable"
        task.save()

    def test_admin_delete_page_names_the_tasks_that_become_unassigned(self):
        self.client.force_login(get_user_model().objects.create_superuser("pb11-admin"))
        assignment = ProjectAssignment.objects.get(project=self.portal, employee=self.e1)
        page = self.client.get(reverse("admin:portal_projectassignment_delete", args=[assignment.pk]))
        self.assertContains(page, "Tasks kept but no longer assigned to E01: A1")


class LinkSchemeTests(ProjectCase):
    """N05: an upper-case HTTPS:// link was refused with a database constraint message."""

    def test_upper_case_scheme_is_saved_in_lower_case(self):
        self.client.force_login(self.m1.user)
        page = self.client.post(url("project_environment"), {
            "environment-environment_type": "other", "environment-name": "Wiki",
            "environment-url": "HTTPS://Wiki.Example.com/Start",
        }, follow=True)
        self.assertContains(page, "Work environment added.")
        self.assertEqual(WorkEnvironment.objects.get(name="Wiki").url, "https://Wiki.Example.com/Start")
        link = WorkEnvironment(project=self.portal, environment_type="tests", name="CI", url="Http://ci.example.com")
        link.save()
        self.assertEqual(link.url, "http://ci.example.com")

    def test_other_schemes_are_still_refused(self):
        for value in ("FTP://files.example.com", "JavaScript:alert(1)"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                WorkEnvironment(project=self.portal, environment_type="other", name=value, url=value).save()


class CapacityCellTests(ProjectCase):
    """N06: on 320 px cards the over-capacity hours broke into one character per line."""

    def test_hours_and_badge_share_one_wrapping_group(self):
        ProjectAssignment(project=self.portal, employee=self.e2, role="Tester", planned_hours=8).save()
        self.client.force_login(self.m1.user)
        page = self.client.get(url("project_detail"))
        self.assertContains(page, '<span class="load-line"><span>32.00 h of 28.00 h</span>', html=False)
        self.assertContains(page, '<span class="badge over">Over capacity</span></span>', html=False)


class RenameWarningTests(ProjectCase):
    """N07: a rename silently stopped Calendar and Jira activity matching the project."""

    def setUp(self):
        self.client.force_login(self.m1.user)

    def test_rename_away_from_matched_activity_warns(self):
        page = self.client.post(url("project_edit"), project_data(name="Portal App"), follow=True)
        self.assertContains(page, "Project details saved.")
        self.assertContains(page, "Activity recorded for \u201cPortal\u201d no longer matches \u201cPortal App\u201d")

    def test_no_warning_for_case_changes_or_names_without_activity(self):
        page = self.client.post(url("project_edit"), project_data(name="PORTAL"), follow=True)
        self.assertNotContains(page, "no longer matches")
        Project(project_id="PR005", name="Docs", manager=self.m1, start_date=date(2026, 12, 1),
                status=ProjectStatus.PLANNED).save()
        page = self.client.post(url("project_edit", "PR005"), project_data(name="Handbook", status="planned"),
                                follow=True)
        self.assertContains(page, "Project details saved.")
        self.assertNotContains(page, "no longer matches")
