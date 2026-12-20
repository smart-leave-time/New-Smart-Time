"""D03, D04 and D05 · Project names, completed-project wording and section feedback."""

from datetime import date
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse

from .models import (
    EmployeeProfile, JiraTaskActivity, Project, ProjectAssignment, ProjectStatus, ProjectTask,
    project_name_key,
)
from .test_pb11_models import ProjectCase


def url(name, code="PR001"):
    return reverse(f"portal:{name}", args=[code])


def section(html, section_id):
    """The HTML of one project section, from its opening tag to the next section."""
    start = html.index(f'id="{section_id}"')
    end = html.find("<section", start)
    return html[start:] if end == -1 else html[start:end]


def page_top(html):
    """Everything above the first project section."""
    return html[:html.index('id="environments"')]


class ProjectNameTests(ProjectCase):
    """D03 · AC1 names are unique ignoring case, and AC10 matches Jira names the same way."""

    def setUp(self):
        self.client.force_login(self.m1.user)

    def create(self, name):
        return self.client.post(reverse("portal:project_create"), {
            "name": name, "start_date": "2026-12-14", "status": "active",
        })

    def test_name_key_ignores_case_including_accented_letters(self):
        for first, second in (("Café", "CAFÉ"), ("Café", "café"), ("Portal", "PORTAL"),
                              ("Café", "Café"), ("  Portal ", "portal")):
            with self.subTest(first=first, second=second):
                self.assertEqual(project_name_key(first), project_name_key(second))
        # Accents still count. Treating Cafe as Café would be a new rule (BA decision).
        self.assertNotEqual(project_name_key("Café"), project_name_key("Cafe"))

    def test_b10_accented_case_variant_is_refused(self):
        self.assertEqual(self.create("Café").status_code, 302)
        for variant in ("CAFÉ", "café", "Café"):
            with self.subTest(variant=variant):
                response = self.create(variant)
                self.assertEqual(response.status_code, 200)
                self.assertIn("A project with this name already exists.", response.context["form"].errors["name"])
                self.assertContains(response, f'value="{variant}"')
        self.assertEqual(list(Project.objects.filter(project_id__gte="PR005").values_list("name", flat=True)),
                         ["Café"])

    def test_accent_difference_stays_a_different_name(self):
        self.create("Café")
        self.assertEqual(self.create("Cafe").status_code, 302)
        self.assertEqual(Project.objects.filter(name__in=["Café", "Cafe"]).count(), 2)

    def test_model_admin_and_import_paths_use_the_same_rule(self):
        Project(project_id="PR050", name="Café", manager=self.m1, start_date=date(2026, 12, 1)).save()
        copy = Project(project_id="PR051", name="CAFÉ", manager=self.m2, start_date=date(2026, 12, 1))
        with self.assertRaisesMessage(ValidationError, "A project with this name already exists."):
            copy.save()
        self.assertFalse(Project.objects.filter(project_id="PR051").exists())

    def test_rename_rules(self):
        edit = {"description": "", "start_date": "2026-12-01", "status": "active"}
        # A case-only change to the project's own name is allowed.
        response = self.client.post(url("project_edit"), {**edit, "name": "PORTAL"}, follow=True)
        self.assertContains(response, "Project details saved.")
        self.portal.refresh_from_db()
        self.assertEqual(self.portal.name, "PORTAL")
        # Taking another project's name, in any case, is refused.
        response = self.client.post(url("project_edit", "PR002"), {**edit, "name": "portal"})
        self.assertIn("A project with this name already exists.", response.context["form"].errors["name"])
        self.assertEqual(Project.objects.get(project_id="PR002").name, "Mobile")

    def test_older_matching_pair_is_kept_editable_and_reported(self):
        # bulk_create skips validation, as an older record could have. SQLite's lower() is ASCII only.
        Project.objects.bulk_create([
            Project(project_id="PR060", name="Café", manager=self.m1, start_date=date(2026, 12, 1)),
            Project(project_id="PR061", name="CAFÉ", manager=self.m1, start_date=date(2026, 12, 1)),
        ])
        response = self.client.post(url("project_edit", "PR060"), {
            "name": "Café", "description": "Still editable", "start_date": "2026-12-01", "status": "on_hold",
        }, follow=True)
        self.assertContains(response, "Project details saved.")
        out = StringIO()
        with self.assertRaisesMessage(CommandError, "No records were changed."):
            call_command("check_records", stdout=out)
        self.assertIn("PR060 Café, PR061 CAFÉ", out.getvalue())
        # Nothing was merged, renamed or deleted.
        self.assertEqual(list(Project.objects.filter(project_id__in=["PR060", "PR061"]).order_by("project_id")
                              .values_list("name", "status")), [("Café", "on_hold"), ("CAFÉ", "planned")])

    def test_jira_import_matches_accented_case_variants_only(self):
        project = Project(project_id="PR070", name="CAFÉ", manager=self.m1, start_date=date(2026, 12, 1),
                          status=ProjectStatus.ACTIVE)
        project.save()
        ProjectAssignment(project=project, employee=self.e1, role="Developer", planned_hours=1).save()
        for key, name in (("CF-1", "Café"), ("CF-2", "café"), ("CF-3", "Cafe")):
            JiraTaskActivity.objects.create(task_id=key, employee=self.e1, activity_date=date(2026, 12, 8),
                                            task_title=f"Task {key}", project_name=name, project_code="PR070",
                                            has_activity=True)
        response = self.client.post(url("project_load_jira", "PR070"), follow=True)
        self.assertContains(response, "2 Jira tasks loaded.")
        self.assertEqual(sorted(project.tasks.values_list("task_key", "assignee__employee_id")),
                         [("CF-1", "E01"), ("CF-2", "E01")])

    def test_sample_portal_import_is_unchanged(self):
        response = self.client.post(url("project_load_jira"), follow=True)
        self.assertContains(response, "7 Jira tasks loaded.")
        self.assertEqual(sorted(self.portal.tasks.values_list("task_key", flat=True)),
                         ["JT01", "JT02", "JT03", "JT04", "JT05", "JT08", "JT10"])


class CompletedProjectWordingTests(ProjectCase):
    """D04 · A completed project describes empty sections without suggesting actions."""

    def setUp(self):
        self.client.force_login(self.m1.user)

    def test_b09_completed_empty_task_list(self):
        self.complete(self.internal)
        html = self.client.get(url("project_detail", "PR004")).content.decode()
        tasks = section(html, "tasks")
        self.assertIn("No tasks were recorded for this project.", tasks)
        for text in ("Add one or load tasks from Jira", "Load Jira tasks", "Add task", "<form"):
            self.assertNotIn(text, tasks)
        self.assertIn("This project is completed.", html)
        # The server still refuses the write that the old wording suggested.
        response = self.client.post(url("project_task", "PR004"), {
            "task-task_key": "T1", "task-title": "Late", "task-status": "to_do",
        }, follow=True)
        self.assertContains(response, "Completed projects are read-only.")
        self.assertFalse(self.internal.tasks.exists())

    def test_completed_project_with_no_items(self):
        archive = Project(project_id="PR080", name="Archive", manager=self.m1, start_date=date(2026, 12, 1))
        archive.save()
        self.complete(archive)
        html = self.client.get(url("project_detail", "PR080")).content.decode()
        for text in ("No work environments were added to this project.",
                     "No team members were assigned to this project.",
                     "No tasks were recorded for this project."):
            self.assertIn(text, html)
        self.assertNotIn(" yet.", html)
        self.assertNotIn("<form method=\"post\" class=\"work-save\"", html)

    def test_open_project_keeps_task_instructions(self):
        html = self.client.get(url("project_detail", "PR004")).content.decode()
        tasks = section(html, "tasks")
        for text in ("No tasks yet. Add one or load tasks from Jira.", "Load Jira tasks", "Add task"):
            self.assertIn(text, tasks)


class SectionFeedbackTests(ProjectCase):
    """D05 · Feedback appears in the section the page scrolls to after saving."""

    def setUp(self):
        self.client.force_login(self.m1.user)

    def assign(self, employee, hours, project="PR001"):
        return self.client.post(url("project_member", project), {
            "member-employee": employee.pk, "member-role": "Tester",
            "member-planned_hours": hours, "member-is_active": "on",
        }, follow=True)

    def test_b07_pr001_e02_overload_warning_is_in_the_team_section(self):
        self.client.post(url("project_load_jira"))  # A longer page, as in the audit.
        response = self.assign(self.e2, "8.00")
        self.assertEqual(response.redirect_chain[-1], (url("project_detail") + "#team", 302))
        html = response.content.decode()
        team = section(html, "team")
        warning = ("E02 is now planned for 32.00 h per week across active projects, above the weekly "
                   "capacity of 28.00 h. That is 4.00 h over capacity.")
        self.assertIn(f'<p class="feedback warning" role="alert">{warning}</p>', team)
        self.assertIn("E02 added to the team.", team)
        self.assertIn("Over capacity", team)
        self.assertNotIn("feedback", page_top(html))
        self.assertLess(team.index(warning), team.index("<table"))  # Above the table, under the heading.
        assignment = self.portal.assignments.get(employee=self.e2)
        self.assertEqual((assignment.planned_hours, assignment.is_active), (Decimal("8.00"), True))

    def test_missing_schedule_warning_is_in_the_team_section(self):
        user = get_user_model().objects.create_user("E09", first_name="Nia", last_name="Raj")
        newcomer = EmployeeProfile.objects.create(user=user, employee_id="E09", manager=self.m1)
        team = section(self.assign(newcomer, "10").content.decode(), "team")
        self.assertIn("E09 has no working schedule, so capacity could not be checked.", team)
        self.assertIn('role="alert"', team)

    def test_environment_and_task_feedback_follow_their_sections(self):
        html = self.client.post(url("project_environment"), {
            "environment-environment_type": "tests", "environment-name": "Portal CI",
            "environment-url": "https://ci.example.com/portal",
        }, follow=True).content.decode()
        self.assertIn("Work environment added.", section(html, "environments"))
        html = self.client.post(url("project_task"), {
            "task-task_key": "PT-1", "task-title": "Help page", "task-status": "to_do",
        }, follow=True).content.decode()
        self.assertIn("Task added.", section(html, "tasks"))
        html = self.client.post(url("project_load_jira"), follow=True).content.decode()
        self.assertIn("7 Jira tasks loaded.", section(html, "tasks"))
        self.assertNotIn("feedback", page_top(html))

    def test_page_level_messages_stay_at_the_top(self):
        self.complete(self.internal)
        html = self.client.post(url("project_task", "PR004"), {"task-task_key": "T1"},
                                follow=True).content.decode()
        self.assertIn("Completed projects are read-only.", page_top(html))
        html = self.client.post(reverse("portal:project_create"), {
            "name": "Payroll", "start_date": "2026-12-14", "status": "active",
        }, follow=True).content.decode()
        self.assertIn("Project PR005 created.", page_top(html))

    def test_within_capacity_save_has_no_warning(self):
        team = section(self.assign(self.e2, "4.00").content.decode(), "team")
        self.assertIn("E02 added to the team.", team)
        self.assertNotIn("feedback warning", team)
        self.assertFalse(ProjectTask.objects.exists())
