from datetime import date

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import MAXIMUM_LEAVE, EmployeeProfile, EmployeeType, Holiday, LeaveAccount, LeaveRule

# Sample values from PB02-Sample-Data.xlsx. The workbook marks them "Demo only - to confirm",
# so rules and holidays are saved as not confirmed. They are not company policy.
ACCOUNTS = [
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
    # Not in the workbook. Its two dates have passed, so a new request could never meet a holiday.
    ("H03", date(2027, 1, 15), "Demo holiday C"),
]


class Command(BaseCommand):
    help = "Add missing sample job types, leave balances, leave rules and holidays. Saved values stay."

    @transaction.atomic
    def handle(self, *args, **options):
        added = 0
        for code, employee_type, balance in ACCOUNTS:
            employee = EmployeeProfile.objects.filter(employee_id=code).first()
            if employee is None:
                raise CommandError(f"Missing employee {code}. Run load_demo_data first. No changes saved.")
            account, _ = LeaveAccount.objects.get_or_create(employee=employee)
            for field, value in (("employee_type", employee_type), ("leave_balance", balance)):
                if getattr(account, field) is None:
                    setattr(account, field, value)
                    added += 1
            account.save()
        try:
            for code, employee_type, days, unit in LEAVE_RULES:
                added += LeaveRule.objects.get_or_create(rule_id=code, defaults={
                    "employee_type": employee_type, "name": MAXIMUM_LEAVE, "value": days, "unit": unit,
                })[1]
            for code, day, name in HOLIDAYS:
                added += Holiday.objects.get_or_create(
                    holiday_id=code, defaults={"holiday_date": day, "name": name},
                )[1]
        except ValidationError as error:
            raise CommandError(f"Sample leave data conflicts with saved data: {' '.join(error.messages)} "
                               "No changes saved.") from error
        self.stdout.write(self.style.SUCCESS(f"PB-07 sample values added: {added}."))
