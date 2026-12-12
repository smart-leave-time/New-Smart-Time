from datetime import date
from functools import partial

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import EmployeeProfile, ManagerProfile, Timesheet, TimesheetStatus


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
            if Timesheet.objects.filter(timesheet_id=code).exists():
                continue
            if Timesheet.objects.filter(employee=employees[owner], week_start=week).exists():
                raise CommandError(
                    f"{code} conflicts with another sheet for {owner} on {week}. "
                    "No changes saved."
                )
            Timesheet.objects.create(
                timesheet_id=code,
                employee=employees[owner],
                week_start=week,
                total_hours=hours,
                status=status,
            )
            created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"PB-01 profiles and timesheets created: {created_count}."
        ))
