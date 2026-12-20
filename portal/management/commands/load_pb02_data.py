import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from portal.models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity, Project, project_name_key,
)

SAMPLE_FILE = Path(__file__).resolve().parents[2] / "pb02_data.json"


class Command(BaseCommand):
    help = "Add missing sample activities and employee schedules from PB02-Sample-Data.xlsx."

    @transaction.atomic
    def handle(self, *args, **options):
        # The JSON snapshot keeps the workbook's column order.
        # Run load_demo_data first: it creates the employees that these records belong to.
        data = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
        employees = EmployeeProfile.objects.in_bulk(field_name="employee_id")
        missing = set(data["schedules"]) - employees.keys()
        if missing:
            raise CommandError("Missing employee profiles: " + ", ".join(sorted(missing)))

        # Only identify rows by their unique keys. Defaults preserve manual edits on reload.
        codes = self.confirmed_codes(data["project_ids"])
        meetings = tasks = schedules = completed = 0
        for ref, code, day, start, end, title, project, response in data["meetings"]:
            created, filled = self.load_record(
                CalendarMeeting, codes.get(project),
                employee=employees[code], meeting_id=ref, meeting_date=day,
                defaults={
                    "start_time": start, "end_time": end, "activity_name": title,
                    "project_name": project, "response_status": response.lower(),
                },
            )
            meetings += created
            completed += filled

        for ref, code, day, title, project, active, hours in data["tasks"]:
            created, filled = self.load_record(
                JiraTaskActivity, codes.get(project),
                employee=employees[code], task_id=ref, activity_date=day,
                defaults={
                    "task_title": title, "project_name": project,
                    "has_activity": active, "logged_hours": hours,
                },
            )
            tasks += created
            completed += filled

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
            model.objects.filter(Q(project_code=None) | Q(project_code="")).count()
            for model in (CalendarMeeting, JiraTaskActivity)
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

    def load_record(self, model, project_code, defaults, **key):
        """Only an unchanged sample with a missing ID can be completed on a reload."""
        row, created = model.objects.get_or_create(
            **key, defaults={**defaults, "project_code": project_code},
        )
        if created or row.project_code or not project_code:
            return created, 0
        # Let Django compare times and decimals using their database formats.
        filled = model.objects.filter(pk=row.pk, project_code=row.project_code, **defaults).update(
            project_code=project_code,
        )
        return False, filled
