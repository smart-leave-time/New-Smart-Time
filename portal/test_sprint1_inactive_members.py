"""Sprint 1 review (PB-11): an inactive team member never receives a new task.

The table of which tests failed before the corrections is in docs/Sprint-1-Review/Regression-Test-Report.md.
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse

from .models import ProjectTask
from .projects import capacity_status, load_jira_tasks
from .test_pb11_models import ProjectCase


class InactiveMemberTests(ProjectCase):
    """PB-11: an inactive member keeps their old tasks but receives no new work."""

    def setUp(self):
        self.client.force_login(self.m1.user)
        self.old_task = ProjectTask.objects.create(
            project=self.portal, task_key="OLD-1", title="Earlier work", assignee=self.e1,
        )
        self.member = self.portal.assignments.get(employee=self.e1)
        self.set_active(False)

    def set_active(self, active):
        self.member.is_active = active
        self.member.save()

    def add_task(self, key, assignee):
        return self.client.post(reverse("portal:project_task", args=["PR001"]), {
            "task-task_key": key, "task-title": "New work", "task-status": "to_do", "task-assignee": assignee,
        }, follow=True)

    def test_form_offers_only_active_members(self):
        self.portal.assignments.create(employee=self.e2, role="QA", planned_hours=1)
        page = self.client.get(reverse("portal:project_detail", args=["PR001"]))
        self.assertEqual(list(page.context["task_form"].fields["assignee"].queryset), [self.e2])
        self.assertContains(self.add_task("NEW-1", self.e1.pk), "Select a valid choice.")
        self.assertFalse(self.portal.tasks.filter(task_key="NEW-1").exists())
        self.add_task("NEW-2", self.e2.pk)
        self.assertEqual(self.portal.tasks.get(task_key="NEW-2").assignee, self.e2)

    def test_load_jira_tasks_leaves_the_assignee_empty(self):
        self.assertEqual(load_jira_tasks(self.portal), 7)
        self.assertFalse(self.portal.tasks.filter(source="jira").exclude(assignee=None).exists())

    def test_model_and_database_refuse_new_work(self):
        new = ProjectTask(project=self.portal, task_key="NEW-1", title="New work", assignee=self.e1)
        with self.assertRaisesMessage(ValidationError, "must be active on the project team"):
            new.save()
        with self.assertRaisesMessage(IntegrityError, "must be active on the project team"), transaction.atomic():
            ProjectTask.objects.bulk_create([new])
        # Giving an existing task to an inactive member is new work too.
        free = ProjectTask.objects.create(project=self.portal, task_key="FREE-1", title="Open work")
        free.assignee = self.e1
        with self.assertRaisesMessage(ValidationError, "must be active on the project team"):
            free.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectTask.objects.filter(pk=free.pk).update(assignee=self.e1)

    def test_earlier_tasks_stay_and_can_still_be_updated(self):
        self.old_task.status = "done"
        self.old_task.save()
        ProjectTask.objects.filter(pk=self.old_task.pk).update(title="Earlier work, checked")
        self.old_task.refresh_from_db()
        self.assertEqual((self.old_task.assignee, self.old_task.status, self.old_task.title),
                         (self.e1, "done", "Earlier work, checked"))
        page = self.client.get(reverse("portal:project_detail", args=["PR001"]))
        self.assertContains(page, "Earlier work, checked")

    def test_member_who_is_active_again_receives_tasks_again(self):
        self.set_active(True)
        self.add_task("NEW-1", self.e1.pk)
        self.assertEqual(self.portal.tasks.get(task_key="NEW-1").assignee, self.e1)

    def test_inactive_assignment_uses_no_capacity(self):
        self.assertEqual(capacity_status(self.e1)["planned"], 6)  # Only PR004. PR001 planned 30 h.

    def test_employee_moved_to_another_manager_keeps_old_tasks_only(self):
        self.set_active(True)
        self.e1.manager = self.m2
        self.e1.save()  # The database marks the old team's assignments inactive.
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_active)
        self.assertEqual(load_jira_tasks(self.portal), 7)
        self.assertEqual(list(self.portal.tasks.filter(assignee=self.e1)), [self.old_task])

    def test_inactive_member_cannot_open_the_project_on_any_page(self):
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:my_projects"))
        self.assertNotContains(page, "PR001")
        self.assertNotContains(page, "Earlier work")
        for name in ("project_detail", "project_edit", "project_progress"):
            self.assertEqual(self.client.get(reverse(f"portal:{name}", args=["PR001"])).status_code, 403, name)
        for name in ("project_task", "project_member", "project_environment", "project_load_jira", "project_collect"):
            self.assertEqual(self.client.post(reverse(f"portal:{name}", args=["PR001"])).status_code, 403, name)
