"""PB-11 manager and employee project pages."""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import (
    EmployeeProfile, JiraTaskActivity, Project, ProjectAssignment, ProjectTask, WorkEnvironment,
)
from .test_pb11_models import ProjectCase


def url(name, code="PR001"):
    return reverse(f"portal:{name}", args=[code])


class ManagerProjectTests(ProjectCase):
    def setUp(self):
        self.client.force_login(self.m1.user)

    def test_list_shows_own_projects_with_team_and_tasks(self):
        """AC5"""
        ProjectTask(project=self.portal, task_key="T1", title="Plan").save()
        page = self.client.get(reverse("portal:projects"))
        projects = list(page.context["projects"])
        self.assertEqual([p.project_id for p in projects], ["PR001", "PR002", "PR004"])
        self.assertEqual([(p.team_size, p.task_count) for p in projects], [(1, 1), (1, 0), (1, 0)])
        self.assertContains(page, "Active")
        self.assertContains(page, "Planned")
        self.assertNotContains(page, "Analytics")
        self.assertContains(page, "1 Dec 2026 &ndash; 31 Mar 2027")  # PR001 dates.
        self.assertContains(page, "1 Dec 2026 &ndash; Open")  # PR004 has no end date.

    def test_create_project(self):
        """AC1, AC6"""
        page = self.client.get(reverse("portal:project_create"))
        self.assertContains(page, "New project")
        response = self.client.post(reverse("portal:project_create"), {
            "name": "Payroll", "description": "Pay slips", "start_date": "2026-12-14",
            "end_date": "", "status": "active",
        }, follow=True)
        project = Project.objects.get(name="Payroll")
        self.assertEqual((project.project_id, project.manager, project.end_date), ("PR005", self.m1, None))
        self.assertRedirects(response, url("project_detail", "PR005"))
        self.assertContains(response, "Project PR005 created.")

    def test_invalid_project_keeps_input_and_saves_nothing(self):
        """AC6"""
        cases = [
            ({"name": "portal", "start_date": "2026-12-01", "status": "active"}, "name",
             "A project with this name already exists."),
            ({"name": "Payroll", "start_date": "2026-12-10", "end_date": "2026-12-01", "status": "active"},
             "end_date", "End date cannot be before the start date."),
            ({"name": "Payroll", "start_date": "", "status": "active"}, "start_date", "This field is required."),
            ({"name": "Payroll", "start_date": "2026-12-01", "status": "closed"}, "status", "Select a valid choice."),
        ]
        for data, field, message in cases:
            with self.subTest(field=field):
                response = self.client.post(reverse("portal:project_create"), data)
                self.assertEqual(response.status_code, 200)
                self.assertIn(message, response.context["form"].errors[field][0])
                self.assertContains(response, f'value="{data["name"]}"')
        self.assertEqual(Project.objects.count(), 4)

    def test_edit_project_keeps_id_and_manager(self):
        """AC6"""
        self.assertContains(self.client.get(url("project_edit")), 'value="Portal"')
        response = self.client.post(url("project_edit"), {
            "name": "Portal v2", "description": "", "start_date": "2026-12-01",
            "end_date": "2027-04-30", "status": "on_hold", "project_id": "PR777", "manager": self.m2.pk,
        }, follow=True)
        self.assertContains(response, "Project details saved.")
        project = Project.objects.get(pk=self.portal.pk)
        self.assertEqual((project.project_id, project.manager, project.name, project.status),
                         ("PR001", self.m1, "Portal v2", "on_hold"))

    def test_invalid_edit_keeps_input_and_saves_nothing(self):
        """AC6"""
        response = self.client.post(url("project_edit"), {
            "name": "Mobile", "description": "Changed", "start_date": "2026-12-01",
            "end_date": "2026-11-01", "status": "active",
        })
        self.assertEqual(response.status_code, 200)
        errors = response.context["form"].errors
        self.assertIn("A project with this name already exists.", errors["name"])
        self.assertIn("End date cannot be before the start date.", errors["end_date"])
        self.assertContains(response, 'value="Mobile"')
        self.assertContains(response, "Changed")
        project = Project.objects.get(pk=self.portal.pk)
        self.assertEqual((project.name, project.description, project.end_date),
                         ("Portal", self.portal.description, self.portal.end_date))

    def test_detail_shows_three_sections_with_forms(self):
        """AC7"""
        page = self.client.get(url("project_detail"))
        for text in ("Work environments", "Team", "Tasks", "Portal board", "https://jira.example.com/projects/PORTAL",
                     "Ravi Perera", "Developer", "30.00 h/week", "Add environment", "Assign employee",
                     "Add task", "Load Jira tasks", "Edit project"):
            self.assertContains(page, text)
        # Only the manager's direct reports can be chosen for the team.
        choices = [str(c[1]) for c in page.context["member_form"].fields["employee"].choices][1:]
        self.assertEqual(len(choices), 2)
        self.assertTrue(all(c.startswith(("E01", "E02")) for c in choices))

    def test_add_environment_and_task(self):
        """AC2, AC4, AC7"""
        response = self.client.post(url("project_environment"), {
            "environment-environment_type": "tests", "environment-name": "Portal CI",
            "environment-url": "https://ci.example.com/portal",
        }, follow=True)
        self.assertContains(response, "Work environment added.")
        self.assertTrue(self.portal.environments.filter(name="Portal CI").exists())
        response = self.client.post(url("project_task"), {
            "task-task_key": "PT-1", "task-title": "Write help page", "task-status": "in_progress",
            "task-assignee": self.e1.pk,
        }, follow=True)
        self.assertContains(response, "Task added.")
        task = self.portal.tasks.get(task_key="PT-1")
        self.assertEqual((task.assignee, task.source, task.status), (self.e1, "manual", "in_progress"))

    def test_invalid_items_show_errors_and_save_nothing(self):
        """AC2, AC4, AC7"""
        ProjectTask(project=self.portal, task_key="PT-1", title="Existing").save()
        cases = [
            ("project_environment", {"environment-environment_type": "jira", "environment-name": "Portal board",
                                     "environment-url": "https://jira.example.com/x"}, "This environment is already listed."),
            ("project_environment", {"environment-environment_type": "other", "environment-name": "Files",
                                     "environment-url": "ftp://files.example.com"}, "Enter a valid URL."),
            ("project_task", {"task-task_key": "PT-1", "task-title": "Copy", "task-status": "to_do"},
             "This task key is already used in the project."),
            ("project_task", {"task-task_key": "PT-2", "task-title": "Copy", "task-status": "to_do",
                              "task-assignee": self.e2.pk}, "Select a valid choice."),
            ("project_member", {"member-employee": self.e3.pk, "member-role": "Tester",
                                "member-planned_hours": "4"}, "Select a valid choice."),
            ("project_member", {"member-employee": self.e2.pk, "member-role": "Tester",
                                "member-planned_hours": "200"}, "less than or equal to 168"),
        ]
        before = [m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)]
        for name, data, message in cases:
            with self.subTest(name=name, message=message):
                response = self.client.post(url(name), data)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, message)
                self.assertContains(response, "Check this item before saving.")
        self.assertEqual([m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)], before)


class CapacityWarningTests(ProjectCase):
    def setUp(self):
        self.client.force_login(self.m1.user)

    def assign(self, employee, hours, role="Tester", active=True):
        data = {"member-employee": employee.pk, "member-role": role, "member-planned_hours": hours}
        if active:
            data["member-is_active"] = "on"
        return self.client.post(url("project_member"), data, follow=True)

    def test_over_capacity_is_saved_with_warning(self):
        """AC8"""
        response = self.assign(self.e2, "8.00")
        self.assertContains(response, "E02 added to the team.")
        self.assertContains(response, "E02 is now planned for 32.00 h per week across active projects, "
                                      "above the weekly capacity of 28.00 h.")
        self.assertContains(response, "Over capacity")
        assignment = self.portal.assignments.get(employee=self.e2)
        self.assertEqual((assignment.role, assignment.planned_hours), ("Tester", Decimal("8.00")))

    def test_within_capacity_has_no_warning(self):
        """AC8"""
        response = self.assign(self.e2, "4.00")
        self.assertContains(response, "E02 added to the team.")
        self.assertNotContains(response, "weekly capacity")
        self.assertNotContains(response, "Over capacity")

    def test_missing_schedule_warns_but_saves(self):
        """AC8"""
        user = get_user_model().objects.create_user("E09", first_name="Nia", last_name="Raj")
        newcomer = EmployeeProfile.objects.create(user=user, employee_id="E09", manager=self.m1)
        response = self.assign(newcomer, "10")
        self.assertContains(response, "E09 has no working schedule, so capacity could not be checked.")
        self.assertContains(response, "No schedule")
        self.assertTrue(self.portal.assignments.filter(employee=newcomer).exists())

    def test_assigning_again_updates_role_hours_and_status(self):
        """AC3"""
        response = self.assign(self.e1, "12.50", role="Lead developer", active=False)
        self.assertContains(response, "E01&#x27;s assignment updated.")
        assignment = self.portal.assignments.get(employee=self.e1)
        self.assertEqual((assignment.role, assignment.planned_hours, assignment.is_active),
                         ("Lead developer", Decimal("12.50"), False))
        self.assertEqual(self.portal.assignments.count(), 1)
        self.assertContains(response, "Inactive")


class CompletedProjectPageTests(ProjectCase):
    def setUp(self):
        self.client.force_login(self.m1.user)
        self.complete(self.internal)

    def test_completed_project_has_no_forms(self):
        """AC9"""
        page = self.client.get(url("project_detail", "PR004"))
        self.assertContains(page, "This project is completed.")
        for text in ("Edit project", "Load Jira tasks", "Add environment", "Assign employee", "Add task"):
            self.assertNotContains(page, text)
        self.assertContains(page, "Team calendar")  # Saved items stay visible.

    def test_completed_project_refuses_every_write(self):
        """AC9"""
        before = [m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)]
        requests = [
            ("project_edit", {"name": "Reopened", "start_date": "2026-12-01", "status": "active"}),
            ("project_environment", {"environment-environment_type": "other", "environment-name": "Wiki",
                                     "environment-url": "https://wiki.example.com"}),
            ("project_member", {"member-employee": self.e2.pk, "member-role": "Tester",
                                "member-planned_hours": "1", "member-is_active": "on"}),
            ("project_task", {"task-task_key": "T1", "task-title": "Late", "task-status": "to_do"}),
            ("project_load_jira", {}),
        ]
        for name, data in requests:
            with self.subTest(name=name):
                response = self.client.post(url(name, "PR004"), data, follow=True)
                self.assertRedirects(response, url("project_detail", "PR004"))
                self.assertContains(response, "Completed projects are read-only.")
        self.assertRedirects(self.client.get(url("project_edit", "PR004")), url("project_detail", "PR004"))
        self.internal.refresh_from_db()
        self.assertEqual((self.internal.name, self.internal.status), ("Internal", "completed"))
        self.assertEqual([m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)], before)


class JiraTaskTests(ProjectCase):
    def setUp(self):
        self.client.force_login(self.m1.user)

    def load(self, code="PR001"):
        return self.client.post(url("project_load_jira", code), follow=True)

    def test_load_creates_one_task_per_jira_id(self):
        """AC10"""
        response = self.load()
        self.assertContains(response, "7 Jira tasks loaded.")
        tasks = {t.task_key: t for t in self.portal.tasks.all()}
        self.assertEqual(sorted(tasks), ["JT01", "JT02", "JT03", "JT04", "JT05", "JT08", "JT10"])
        self.assertEqual(tasks["JT05"].status, "to_do")
        self.assertTrue(all(t.status == "in_progress" for k, t in tasks.items() if k != "JT05"))
        self.assertTrue(all(t.assignee == self.e1 and t.source == "jira" for t in tasks.values()))
        self.assertEqual(tasks["JT01"].title, "Build sign-in form")
        self.assertFalse(self.mobile.tasks.exists())

    def test_second_load_creates_no_duplicates_and_keeps_edits(self):
        """AC10"""
        self.load()
        ProjectTask.objects.filter(project=self.portal, task_key="JT02").update(title="Renamed", status="done")
        response = self.load()
        self.assertContains(response, "No new Jira tasks found for Portal.")
        self.assertEqual(self.portal.tasks.count(), 7)
        self.assertEqual(self.portal.tasks.get(task_key="JT02").title, "Renamed")

    def test_title_comes_from_latest_activity(self):
        """AC10"""
        JiraTaskActivity.objects.filter(task_id="JT01", activity_date=date(2026, 12, 11)).update(
            task_title="Finish sign-in form",
        )
        self.load()
        self.assertEqual(self.portal.tasks.get(task_key="JT01").title, "Finish sign-in form")

    def test_match_ignores_case_and_skips_unassigned_employee(self):
        """AC10"""
        JiraTaskActivity.objects.create(
            task_id="JT99", employee=self.e2, activity_date=date(2026, 12, 8),
            task_title="Review copy", project_name="portal", project_code="PR001", has_activity=True,
        )
        self.load()
        task = self.portal.tasks.get(task_key="JT99")
        self.assertIsNone(task.assignee)  # E02 is not on the Portal team.

    def test_manual_task_with_same_key_is_kept(self):
        """AC10"""
        ProjectTask(project=self.portal, task_key="JT01", title="Manual sign-in work").save()
        self.assertContains(self.load(), "6 Jira tasks loaded.")
        self.assertEqual(self.portal.tasks.get(task_key="JT01").source, "manual")

    def test_project_without_jira_activity(self):
        """AC10"""
        self.assertContains(self.load("PR004"), "No new Jira tasks found for Internal.")
        self.assertFalse(self.internal.tasks.exists())

    def test_task_counts_by_status(self):
        """AC7, AC10"""
        self.load()
        page = self.client.get(url("project_detail"))
        self.assertEqual(page.context["task_counts"], [("To do", 1), ("In progress", 6), ("Done", 0)])


class EmployeeProjectTests(ProjectCase):
    def test_employee_sees_role_hours_links_and_own_tasks(self):
        """AC11"""
        ProjectAssignment(project=self.portal, employee=self.e2, role="Tester", planned_hours=2).save()
        ProjectTask(project=self.portal, task_key="T1", title="Ravi task", assignee=self.e1).save()
        ProjectTask(project=self.portal, task_key="T2", title="Maya task", assignee=self.e2).save()
        ProjectTask(project=self.portal, task_key="T3", title="Nobody task").save()
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:my_projects"))
        self.assertEqual([p.project_id for p in page.context["projects"]], ["PR001", "PR004"])
        for text in ("PR001 &middot; Portal", "Developer", "30.00 h per week", "Team member", "6.00 h per week",
                     "https://github.example.com/smart-time/portal", "Team calendar", "Ravi task"):
            self.assertContains(page, text)
        for text in ("Maya task", "Nobody task", "Mobile", "Analytics"):
            self.assertNotContains(page, text)

    def test_inactive_assignment_is_hidden(self):
        """AC11"""
        ProjectAssignment.objects.filter(project=self.internal).update(is_active=False)
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:my_projects"))
        self.assertNotContains(page, "Internal")

    def test_employee_without_projects(self):
        """AC11"""
        ProjectAssignment.objects.filter(employee=self.e3).update(is_active=False)
        self.client.force_login(self.e3.user)
        self.assertContains(self.client.get(reverse("portal:my_projects")),
                            "You are not assigned to any active project.")
