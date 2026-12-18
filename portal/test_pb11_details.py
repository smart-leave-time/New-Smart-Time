"""Manager-entered identifiers and planning data from the revised PB-11 backlog."""

from decimal import Decimal

from django.urls import reverse

from .models import Project
from .test_pb11_models import ProjectCase


class ProjectDetailsTests(ProjectCase):
    def setUp(self):
        self.client.force_login(self.m1.user)
        self.create = reverse("portal:project_create")
        self.edit = reverse("portal:project_edit", args=["PR001"])
        self.data = {
            "name": "Checkout", "start_date": "2026-12-01", "status": "active",
            "project_id": "web-01", "client": "Sample Shop", "project_type": "Web app",
            "estimated_hours": "240.75",
        }

    def test_create_custom_id_and_display_details(self):
        self.assertContains(self.client.get(self.create), 'name="project_id"')
        page = self.client.post(self.create, self.data, follow=True)
        project = Project.objects.get(project_id="WEB-01")
        self.assertEqual(project.manager, self.m1)
        self.assertEqual(project.estimated_hours, Decimal("240.75"))
        for value in ("Sample Shop", "Web app", "240.75"):
            self.assertContains(page, value)

    def test_blank_id_uses_generated_code_even_after_largest_custom_code(self):
        self.client.post(self.create, dict(self.data, project_id="PR99999999999999"))
        self.client.post(self.create, dict(self.data, name="Billing", project_id=""))
        self.assertEqual(Project.objects.get(name="Billing").project_id, "PR005")

    def test_duplicate_or_invalid_ids_do_not_fall_back_to_generated_ids(self):
        for code in ("pr001", "PR003", "A/B", "../", "A" * 17):
            with self.subTest(code=code):
                page = self.client.post(self.create, dict(self.data, project_id=code))
                self.assertIn("project_id", page.context["form"].errors)
                self.assertFalse(Project.objects.filter(name="Checkout").exists())

    def test_invalid_hours_block_save(self):
        for hours in ("-1", "1.001", "abc", "100000000"):
            page = self.client.post(self.create, dict(self.data, estimated_hours=hours))
            self.assertIn("estimated_hours", page.context["form"].errors)
            self.assertFalse(Project.objects.filter(name="Checkout").exists())

    def test_edit_keeps_id_and_preserves_values_absent_from_old_form(self):
        self.assertNotContains(self.client.get(self.edit), 'name="project_id"')
        self.client.post(self.edit, dict(self.data, estimated_hours="0"))
        self.client.post(self.edit, {"name": "Revised", "start_date": "2026-12-01", "status": "active"})
        self.portal.refresh_from_db()
        self.assertEqual(self.portal.name, "Revised")
        self.assertEqual(self.portal.project_id, "PR001")
        self.assertEqual(self.portal.estimated_hours, Decimal("0"))
        self.assertEqual(self.portal.client, "Sample Shop")
        self.assertEqual(self.portal.project_type, "Web app")

    def test_another_manager_cannot_edit_details(self):
        self.client.force_login(self.m2.user)
        self.assertEqual(self.client.post(self.edit, self.data).status_code, 403)
        self.portal.refresh_from_db()
        self.assertIsNone(self.portal.estimated_hours)
