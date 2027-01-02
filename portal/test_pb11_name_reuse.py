"""PB-11 correction: Load Jira tasks and a project name that is used a second time.

Found while PB-12 was reviewed. The name of a renamed project can be given to another
project. Its Jira records still carry the old name, but also the ID of their own project.
"""

from datetime import date

from django.urls import reverse

from .models import JiraTaskActivity, Project, ProjectActivity, ProjectStatus
from .projects import load_jira_tasks
from .test_pb11_models import ProjectCase

PORTAL_TASKS = ["JT01", "JT02", "JT03", "JT04", "JT05", "JT08", "JT10"]


class ReusedProjectNameTests(ProjectCase):
    def setUp(self):
        self.rename(self.portal, "Portal V2")  # From now on the name "Portal" is free.

    def rename(self, project, name):
        project.name = name
        project.save()

    def load_as_m02(self, project):
        self.client.force_login(self.m2.user)
        return self.client.post(reverse("portal:project_load_jira", args=[project.project_id]), follow=True)

    def task_keys(self, project):
        return sorted(project.tasks.values_list("task_key", flat=True))

    def test_renamed_project_gets_no_tasks_of_another_project(self):
        records = list(JiraTaskActivity.objects.order_by("pk").values())
        self.rename(self.analytics, "Portal")
        page = self.load_as_m02(self.analytics)
        self.assertContains(page, "No new Jira tasks found for Portal.")
        self.assertNotContains(page, "Build sign-in form")
        self.assertEqual(self.task_keys(self.analytics), [])
        self.assertEqual(list(JiraTaskActivity.objects.order_by("pk").values()), records)

    def test_new_project_gets_no_tasks_even_if_the_employee_moved_too(self):
        self.e1.manager = self.m2
        self.e1.save()
        project = Project(project_id="PR005", name="portal", manager=self.m2, start_date=date(2026, 12, 1),
                          status=ProjectStatus.ACTIVE)
        project.save()
        project.assignments.create(employee=self.e1, role="Developer", planned_hours=1)
        self.assertContains(self.load_as_m02(project), "No new Jira tasks found for portal.")
        self.assertEqual(self.task_keys(project), [])
        self.client.force_login(self.e1.user)
        self.assertNotContains(self.client.get(reverse("portal:my_projects")), "Build sign-in form")

    def test_load_warns_when_the_id_matches_but_the_name_does_not(self):
        self.client.force_login(self.m1.user)
        url = reverse("portal:project_load_jira", args=["PR001"])
        page = self.client.post(url, follow=True)
        self.assertContains(page, "7 Jira tasks not loaded: the project ID is PR001")
        self.assertEqual(self.task_keys(self.portal), [])
        self.rename(self.portal, "Portal")
        page = self.client.post(url, follow=True)
        self.assertNotContains(page, "not loaded: the project ID")
        self.assertEqual(self.task_keys(self.portal), PORTAL_TASKS)

    def test_own_records_are_loaded_but_records_without_an_id_are_not(self):
        """Sprint 1 review: a name cannot prove whose record it is, so it needs the project ID."""
        self.rename(self.portal, "Portal")
        JiraTaskActivity.objects.filter(task_id="JT03").update(project_code=None)
        JiraTaskActivity.objects.filter(task_id="JT04").update(project_code="")
        own = [key for key in PORTAL_TASKS if key not in ("JT03", "JT04")]
        self.assertEqual(load_jira_tasks(self.portal), len(own))
        self.assertEqual(self.task_keys(self.portal), own)
        # When the ID is added later, the same button loads the two missing tasks.
        JiraTaskActivity.objects.filter(task_id__in=("JT03", "JT04")).update(project_code="PR001")
        self.assertEqual(load_jira_tasks(self.portal), 2)
        self.assertEqual(self.task_keys(self.portal), PORTAL_TASKS)

    def test_before_sample_reload_a_reused_name_does_not_transfer_untagged_work(self):
        JiraTaskActivity.objects.update(project_code=None)
        self.rename(self.analytics, "PORTAL")
        self.assertEqual(load_jira_tasks(self.analytics), 0)
        self.e1.manager = self.m2
        self.e1.save()
        self.assertEqual(load_jira_tasks(self.analytics), 0)

    def test_legacy_import_excludes_other_teams_and_previously_linked_work(self):
        work = JiraTaskActivity.objects.get(task_id="JT03")
        ProjectActivity.objects.create(
            environment=self.portal.environments.get(environment_type="jira"), employee=self.e1,
            activity_type="jira", jira_work=work,
        )
        JiraTaskActivity.objects.filter(pk=work.pk).update(project_code=None, project_name="Portal V2")
        JiraTaskActivity.objects.create(
            employee=self.e3, project_name="Portal V2", task_id="PRIVATE", task_title="Other team",
            activity_date=date(2026, 12, 8), has_activity=True,
        )
        self.assertEqual(load_jira_tasks(self.portal), 0)
