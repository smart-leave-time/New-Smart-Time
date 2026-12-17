from collections import defaultdict

from django.core.management.base import BaseCommand, CommandError

from portal.entries import hours_breakdown
from portal.models import Project, Timesheet, project_name_key


class Command(BaseCommand):
    help = (
        "Read-only check. Lists weekly totals that differ from their entries and project "
        "names that are the same ignoring case. Nothing is changed."
    )

    def handle(self, *args, **options):
        problems = 0
        sheets = Timesheet.objects.select_related("employee").order_by("week_start", "timesheet_id")
        for sheet in sheets:
            hours = hours_breakdown(sheet)
            if hours["matches"]:
                continue
            problems += 1
            self.stdout.write(
                f"Timesheet {sheet.timesheet_id} ({sheet.employee.employee_id}, week of "
                f"{sheet.week_start}, {sheet.get_status_display()}): stored {hours['stored']} h, "
                f"entries support {hours['calculated']} h (opening {hours['opening']} + "
                f"confirmed {hours['confirmed']} + manual {hours['manual']})."
            )

        names = defaultdict(list)
        for code, name in Project.objects.order_by("project_id").values_list("project_id", "name"):
            names[project_name_key(name)].append(f"{code} {name}")
        for matching in (group for group in names.values() if len(group) > 1):
            problems += 1
            self.stdout.write(f"Projects with the same name ignoring case: {', '.join(matching)}.")

        summary = f"Checked {len(sheets)} timesheets and {sum(map(len, names.values()))} projects."
        if problems:
            items = "1 item needs" if problems == 1 else f"{problems} items need"
            raise CommandError(f"{summary} {items} review. No records were changed.")
        self.stdout.write(self.style.SUCCESS(f"{summary} No differences found. No records were changed."))
