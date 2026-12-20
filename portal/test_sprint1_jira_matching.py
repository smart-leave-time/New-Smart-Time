"""Sprint 1 review (PB-11): Jira work is matched by project ID and name, never by name alone.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from datetime import date

from django.urls import reverse

from .models import JiraTaskActivity, Project
from .projects import load_jira_tasks
from .test_pb11_models import ProjectCase


class UnidentifiedJiraWorkTests(ProjectCase):
    """PB-11: a project name can be used again, so a name alone never transfers Jira work."""

    def old_alpha(self, employee):
        """M01's project Alpha, its Jira record without a project ID, and then a new name."""
        project = Project.objects.create(
            project_id="AL1", name="Alpha", manager=self.m1, start_date=date(2026, 12, 1), status="active",
        )
        JiraTaskActivity.objects.create(
            task_id="A-1", employee=employee, activity_date=date(2026, 12, 8), task_title="Private work",
            project_name="Alpha", has_activity=True,
        )
        project.name = "Alpha archive"
        project.save()

    def new_alpha(self, manager):
        return Project.objects.create(
            project_id="AL2", name="Alpha", manager=manager, start_date=date(2026, 12, 1), status="active",
        )

    def test_same_manager_reuses_the_name(self):
        self.old_alpha(self.e1)
        self.assertEqual(load_jira_tasks(self.new_alpha(self.m1)), 0)

    def test_employee_moved_and_the_new_manager_reuses_the_name(self):
        self.old_alpha(self.e2)
        self.e2.project_assignments.all().delete()
        self.e2.manager = self.m2
        self.e2.save()
        self.assertEqual(load_jira_tasks(self.new_alpha(self.m2)), 0)
        self.client.force_login(self.m2.user)
        self.assertNotContains(self.client.get(reverse("portal:project_detail", args=["AL2"])), "Private work")


class JiraWorkOfAnotherProjectTests(ProjectCase):
    """PB-11: Jira work is shared only with the project whose ID it carries."""

    def beta(self, project_id, manager):
        return Project.objects.create(
            project_id=project_id, name="Beta", manager=manager, start_date=date(2026, 12, 1), status="active",
        )

    def jira(self, task_id, employee, code):
        return JiraTaskActivity.objects.create(
            task_id=task_id, employee=employee, activity_date=date(2026, 12, 8), task_title=task_id,
            project_name="Beta", project_code=code, has_activity=True,
        )

    def test_a_name_used_again_after_a_rename_gets_only_work_with_its_own_ID(self):
        old = self.beta("BE1", self.m1)
        self.jira("J-1", self.e1, "BE1")
        old.name = "Beta archive"
        old.save()
        new = self.beta("BE2", self.m2)
        self.jira("J-2", self.e2, "BE2")
        self.assertEqual(load_jira_tasks(new), 1)
        self.assertEqual(set(new.tasks.values_list("task_key", flat=True)), {"J-2"})
        # The old project keeps its work, but needs its Jira name to match again (BA question P11-4).
        self.assertEqual(load_jira_tasks(old), 0)

    def test_work_with_the_ID_of_another_project_is_never_loaded(self):
        project = self.beta("BE1", self.m1)
        self.jira("J-3", self.e1, "ZZ9")
        self.assertEqual(load_jira_tasks(project), 0)
        self.assertFalse(project.tasks.exists())
