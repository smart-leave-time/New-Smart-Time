"""PB-11 access rules: own projects only, correct role only."""

import re

from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from .models import Project, ProjectAssignment, ProjectTask, WorkEnvironment
from .permissions import managed_project, visible_projects
from .test_pb11_models import ProjectCase


def codes(projects):
    return sorted(projects.values_list("project_id", flat=True))


class VisibleProjectTests(ProjectCase):
    def test_manager_sees_only_managed_projects(self):
        """AC5, AC12"""
        self.assertEqual(codes(visible_projects(self.m1.user)), ["PR001", "PR002", "PR004"])
        self.assertEqual(codes(visible_projects(self.m2.user)), ["PR003"])

    def test_employee_sees_only_active_assignments(self):
        """AC11"""
        self.assertEqual(codes(visible_projects(self.e1.user)), ["PR001", "PR004"])
        self.assertEqual(codes(visible_projects(self.e2.user)), ["PR002"])
        ProjectAssignment.objects.filter(project=self.internal, employee=self.e1).update(is_active=False)
        self.assertEqual(codes(visible_projects(self.e1.user)), ["PR001"])

    def test_no_projects_without_a_valid_role(self):
        """AC12"""
        users = get_user_model().objects
        self.assertFalse(visible_projects(users.create_user("admin-only")).exists())
        self.e1.user.is_active = False
        self.e1.user.save()
        self.assertFalse(visible_projects(self.e1.user).exists())
        from django.contrib.auth.models import AnonymousUser
        self.assertFalse(visible_projects(AnonymousUser()).exists())

    def test_managed_project_only_for_its_manager(self):
        """AC12"""
        self.assertEqual(managed_project(self.m1.user, "PR001"), self.portal)
        self.assertIsNone(managed_project(self.m1.user, "PR003"))
        self.assertIsNone(managed_project(self.m1.user, "PR999"))
        self.assertIsNone(managed_project(self.e1.user, "PR001"))  # Assigned, but not the manager.


class ProjectPageAccessTests(ProjectCase):
    def manager_urls(self, code="PR001"):
        return [reverse("portal:projects"), reverse("portal:project_create"),
                reverse("portal:project_detail", args=[code]), reverse("portal:project_edit", args=[code])]

    def post_urls(self, code="PR001"):
        return [reverse(f"portal:{name}", args=[code]) for name in (
            "project_environment", "project_member", "project_task", "project_load_jira",
        )]

    def assert_denied_text(self, response):
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.content, b"Access denied.")

    def test_employee_cannot_open_manager_pages(self):
        """AC12"""
        self.client.force_login(self.e1.user)
        for url in self.manager_urls():
            with self.subTest(url=url):
                self.assert_denied_text(self.client.get(url))
        for url in self.post_urls():
            with self.subTest(url=url):
                self.assert_denied_text(self.client.post(url, {}))
        self.assertFalse(ProjectTask.objects.exists())

    def test_manager_cannot_open_employee_page(self):
        """AC12"""
        self.client.force_login(self.m1.user)
        self.assert_denied_text(self.client.get(reverse("portal:my_projects")))

    def test_other_managers_project_is_denied_and_unchanged(self):
        """AC12"""
        self.client.force_login(self.m2.user)
        before = [m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)]
        for url in self.manager_urls()[2:]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)
                self.assertContains(response, "Access denied.", status_code=403)
                self.assertNotContains(response, "Portal", status_code=403)
        payloads = [
            {"environment-environment_type": "other", "environment-name": "x", "environment-url": "https://x.example.com"},
            {"member-employee": self.e3.pk, "member-role": "x", "member-planned_hours": "1", "member-is_active": "on"},
            {"task-task_key": "X1", "task-title": "x", "task-status": "to_do"},
            {},
        ]
        for url, data in zip(self.post_urls(), payloads):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, data).status_code, 403)
        response = self.client.post(reverse("portal:project_edit", args=["PR001"]), {
            "name": "Taken", "start_date": "2026-12-01", "status": "active",
        })
        self.assertEqual(response.status_code, 403)
        self.assertEqual([m.objects.count() for m in (WorkEnvironment, ProjectAssignment, ProjectTask)], before)
        self.assertEqual(Project.objects.get(project_id="PR001").name, "Portal")

    def test_unknown_and_forbidden_projects_look_the_same(self):
        """AC12"""
        self.client.force_login(self.m2.user)
        unknown = self.client.get(reverse("portal:project_detail", args=["PR999"]))
        forbidden = self.client.get(reverse("portal:project_detail", args=["PR001"]))
        self.assertEqual(unknown.status_code, forbidden.status_code)
        # Each response masks the sign-out CSRF token differently. Compare everything else.
        token = re.compile(rb'name="csrfmiddlewaretoken" value="[^"]+"')
        self.assertEqual(token.sub(b"", unknown.content), token.sub(b"", forbidden.content))

    def test_signed_out_users_go_to_sign_in(self):
        """AC12"""
        for url in self.manager_urls() + [reverse("portal:my_projects")]:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), reverse("portal:sign_in"),
                                     fetch_redirect_response=False)

    def test_writes_need_post_and_csrf(self):
        """AC12"""
        self.client.force_login(self.m1.user)
        for url in self.post_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.m1.user)
        self.assertEqual(strict.post(self.post_urls()[3]).status_code, 403)
        self.assertFalse(ProjectTask.objects.exists())

    def test_navigation_links_by_role(self):
        """AC5, AC11"""
        self.client.force_login(self.m1.user)
        self.assertContains(self.client.get(reverse("portal:manager")), reverse("portal:projects"))
        self.client.force_login(self.e1.user)
        page = self.client.get(reverse("portal:employee"))
        self.assertContains(page, reverse("portal:my_projects"))
        self.assertNotContains(page, reverse("portal:projects"))
