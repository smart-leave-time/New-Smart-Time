from datetime import date
from functools import partial

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import (
    EmployeeProfile, EmployeeType, EnvironmentType, Holiday, LeaveRule, LegacyPendingSheet, ManagerProfile,
    Project, ProjectStatus, Timesheet, TimesheetStatus,
    project_name_key,
)

# PB-01 sample values from PB02-Sample-Data.xlsx. The workbook marks them "Demo only - to confirm",
# so they are saved as not confirmed. They are not company policy.
EMPLOYEE_DETAILS = [
    ("E01", EmployeeType.PERMANENT, 8),
    ("E02", EmployeeType.CONSULTANT, 3),
    ("E03", EmployeeType.PROJECT_BASED, 5),
]
LEAVE_RULES = [
    ("R01", EmployeeType.PERMANENT, 5, "working days"),
    ("R02", EmployeeType.CONSULTANT, 2, "working days"),
    ("R03", EmployeeType.PROJECT_BASED, 3, "working days"),
    ("R04", EmployeeType.OTHER, 1, "working day"),
]
HOLIDAYS = [
    ("H01", date(2026, 12, 10), "Demo holiday A"),
    ("H02", date(2026, 12, 17), "Demo holiday B"),
]

# PB-11 sample projects. Names match the Calendar and Jira project_name values.
PROJECTS = [
    ("PR001", "Portal", "M01", ProjectStatus.ACTIVE, date(2026, 12, 1), date(2027, 3, 31),
     "Employee self-service portal."),
    ("PR002", "Mobile", "M01", ProjectStatus.ACTIVE, date(2026, 12, 1), date(2027, 2, 28),
     "Mobile companion app."),
    ("PR003", "Analytics", "M02", ProjectStatus.ACTIVE, date(2026, 11, 16), None,
     "Reporting datasets and dashboards."),
    ("PR004", "Internal", "M01", ProjectStatus.PLANNED, date(2026, 12, 1), None,
     "Team meetings, planning and training."),
]
ASSIGNMENTS = [
    ("PR001", "E01", "Developer", "30.00"),
    ("PR002", "E02", "Developer", "24.00"),
    ("PR003", "E03", "Data analyst", "32.00"),
    ("PR004", "E01", "Team member", "6.00"),
]
ENVIRONMENTS = [
    ("PR001", EnvironmentType.JIRA, "Portal board", "https://jira.example.com/projects/PORTAL"),
    ("PR001", EnvironmentType.GITHUB, "portal repository", "https://github.example.com/smart-time/portal"),
    ("PR001", EnvironmentType.CALENDAR, "Portal team calendar", "https://calendar.example.com/portal"),
    ("PR002", EnvironmentType.JIRA, "Mobile board", "https://jira.example.com/projects/MOBILE"),
    ("PR002", EnvironmentType.GITHUB, "mobile repository", "https://github.example.com/smart-time/mobile"),
    ("PR003", EnvironmentType.JIRA, "Analytics board", "https://jira.example.com/projects/ANALYTICS"),
    ("PR003", EnvironmentType.TESTS, "Analytics test runs", "https://ci.example.com/analytics"),
    ("PR004", EnvironmentType.CALENDAR, "Team calendar", "https://calendar.example.com/team"),
]


def new_account(code, first, last):
    users = get_user_model().objects
    if users.filter(username=code).exists():
        raise CommandError(f"Username {code} already exists without its demo profile.")
    return users.create_user(username=code, first_name=first, last_name=last)


def check_account(profile, code):
    if profile.user.username != code:
        raise CommandError(f"{code} is linked to a different account. No changes saved.")


class Command(BaseCommand):
    help = "Load missing PB-01 workbook records with unusable initial passwords."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        managers = {}
        for code, first, last in [("M01", "Anu", "Silva"), ("M02", "Isha", "Dias")]:
            managers[code], created = ManagerProfile.objects.get_or_create(
                manager_id=code,
                defaults={"user": partial(new_account, code, first, last)},
            )
            check_account(managers[code], code)
            created_count += created

        employees = {}
        for code, first, last, manager in [
            ("E01", "Ravi", "Perera", "M01"),
            ("E02", "Maya", "Fernando", "M01"),
            ("E03", "Dev", "Costa", "M02"),
        ]:
            employees[code], created = EmployeeProfile.objects.get_or_create(
                employee_id=code,
                defaults={
                    "user": partial(new_account, code, first, last),
                    "manager": managers[manager],
                },
            )
            check_account(employees[code], code)
            created_count += created

        # Sample-Data.xlsx records hours only on Monday.
        for code, owner, day, hours, status in [
            ("TS01", "E01", 30, 6, TimesheetStatus.PENDING),
            ("TS02", "E02", 30, 4, TimesheetStatus.PENDING),
            ("TS03", "E03", 30, 7, TimesheetStatus.PENDING),
            ("TS04", "E01", 23, 2, TimesheetStatus.DRAFT),
        ]:
            week = date(2026, 11, day)
            existing = Timesheet.objects.filter(timesheet_id=code).first()
            if existing is not None:
                if existing.employee_id != employees[owner].pk or existing.week_start != week:
                    raise CommandError(
                        f"{code} conflicts with another sheet for {owner} on {week}. "
                        "No changes saved."
                    )
                continue
            if Timesheet.objects.filter(employee=employees[owner], week_start=week).exists():
                raise CommandError(
                    f"{code} conflicts with another sheet for {owner} on {week}. "
                    "No changes saved."
                )
            sheet = Timesheet.objects.create(
                timesheet_id=code,
                employee=employees[owner],
                week_start=week,
                total_hours=hours,
                status=status,
            )
            if status == TimesheetStatus.PENDING:
                LegacyPendingSheet.objects.create(timesheet=sheet)
            created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"PB-01 profiles and timesheets created: {created_count}."
        ))
        leave_count = self.load_leave_data(employees)
        self.stdout.write(self.style.SUCCESS(
            f"PB-01 job types, leave balances, leave rules and holidays added: {leave_count}."
        ))
        project_count = self.load_projects(managers, employees)
        self.stdout.write(self.style.SUCCESS(
            f"PB-11 projects, assignments and environments created: {project_count}."
        ))

    def load_leave_data(self, employees):
        """Fill in only what is missing. A value that somebody already saved is never changed."""
        added = 0
        for code, employee_type, balance in EMPLOYEE_DETAILS:
            employee = employees[code]
            for field, value in (("employee_type", employee_type), ("leave_balance", balance)):
                if getattr(employee, field) is None:
                    setattr(employee, field, value)
                    employee.save()
                    added += 1
        try:
            for code, employee_type, days, unit in LEAVE_RULES:
                _, created = LeaveRule.objects.get_or_create(rule_id=code, defaults={
                    "employee_type": employee_type, "name": "Maximum leave per request",
                    "value": days, "unit": unit,
                })
                added += created
            for code, day, name in HOLIDAYS:
                _, created = Holiday.objects.get_or_create(
                    holiday_id=code, defaults={"holiday_date": day, "name": name},
                )
                added += created
        except ValidationError as error:
            raise CommandError(f"Sample leave data conflicts with saved data: {' '.join(error.messages)} "
                               "No changes saved.")
        return added

    def load_projects(self, managers, employees):
        created_count = 0
        projects = {}
        try:
            for code, name, manager, status, start, end, description in PROJECTS:
                projects[code], created = Project.objects.get_or_create(
                    project_id=code,
                    defaults={
                        "name": name, "manager": managers[manager], "status": status,
                        "start_date": start, "end_date": end, "description": description,
                    },
                )
                if not created and (
                    project_name_key(projects[code].name) != project_name_key(name)
                    or projects[code].manager_id != managers[manager].pk
                ):
                    raise CommandError(
                        f"Sample projects conflict with saved data: {code} belongs to a different "
                        "project. No changes saved."
                    )
                created_count += created
            for code, employee, role, hours in ASSIGNMENTS:
                _, created = projects[code].assignments.get_or_create(
                    employee=employees[employee], defaults={"role": role, "planned_hours": hours},
                )
                created_count += created
            for code, kind, name, url in ENVIRONMENTS:
                _, created = projects[code].environments.get_or_create(
                    environment_type=kind, name=name, defaults={"url": url},
                )
                created_count += created
        except ValidationError as error:
            # A renamed or completed project must be fixed by hand, not overwritten.
            raise CommandError(f"Sample projects conflict with saved data: {' '.join(error.messages)} "
                               "No changes saved.")
        return created_count
