import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity, Project, project_name_key,
)


class Command(BaseCommand):
    help = "Add missing sample activities and employee schedules from PB02-Sample-Data.xlsx."

    @transaction.atomic
    def handle(self, *args, **options):
        # The JSON snapshot keeps workbook column order and omits leave balances.
        path = Path(__file__).resolve().parents[2] / "pb02_data.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        employees = EmployeeProfile.objects.in_bulk(field_name="employee_id")
        missing = set(data["schedules"]) - employees.keys()
        if missing:
            raise CommandError("Missing employee profiles: " + ", ".join(sorted(missing)))

        # Only identify rows by their unique keys. Defaults preserve manual edits on reload.
        codes = self.confirmed_codes(data["project_ids"])
        meetings = tasks = schedules = completed = 0
        for ref, code, day, start, end, title, project, response in data["meetings"]:
            row, created = CalendarMeeting.objects.get_or_create(
                employee=employees[code], meeting_id=ref, meeting_date=day,
                defaults={
                    "start_time": start, "end_time": end, "activity_name": title,
                    "project_name": project, "project_code": codes.get(project),
                    "response_status": response.lower(),
                },
            )
            meetings += created
            completed += self.add_project_code(row, project, codes.get(project))

        for ref, code, day, title, project, active, hours in data["tasks"]:
            row, created = JiraTaskActivity.objects.get_or_create(
                employee=employees[code], task_id=ref, activity_date=day,
                defaults={
                    "task_title": title, "project_name": project, "project_code": codes.get(project),
                    "has_activity": active, "logged_hours": hours,
                },
            )
            tasks += created
            completed += self.add_project_code(row, project, codes.get(project))

        for code, week in data["schedules"].items():
            for weekday, hours in enumerate(week):
                _, created = EmployeeWorkingHours.objects.get_or_create(
                    employee=employees[code], weekday=weekday, defaults={"working_hours": hours}
                )
                schedules += created

        self.stdout.write(
            f"Created {meetings} meetings, {tasks} Jira activities, {schedules} schedules."
        )
        if completed:
            self.stdout.write(f"Added the missing project ID to {completed} sample records.")
        unknown = sum(
            model.objects.filter(project_code__isnull=True).count() for model in (CalendarMeeting, JiraTaskActivity)
        )
        if unknown:
            self.stdout.write(
                f"Meetings and Jira records without a project ID: {unknown}. Their project is not certain, "
                "so PB-12 does not collect them."
            )

    def confirmed_codes(self, sample_ids):
        """PB-12: the sample says that Portal is PR001. Use that only if it is also true in this database.

        PR001 can be another project here, or Portal can have been renamed. Then nothing is guessed.
        """
        names = dict(Project.objects.values_list("project_id", "name"))
        return {
            name: code for name, code in sample_ids.items()
            if code in names and project_name_key(names[code]) == project_name_key(name)
        }

    def add_project_code(self, row, sample_name, code):
        """PB-12: complete a sample row from before migration 0012. Edited rows stay as they are."""
        if not code or row.project_code or row.project_name != sample_name:
            return 0
        return type(row).objects.filter(pk=row.pk).update(project_code=code)
