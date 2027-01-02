from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.models import (
    EmployeeLeaveDetail, EmployeeProfile, JobType, JobTypeLeaveRule, PublicHoliday,
)

# The values of PB07-Sample-Data.xlsx. They are for demonstration only, not company policy.
DEMO = "Demo value, not company policy."
LEAVE_DETAILS = [
    ("E01", JobType.PERMANENT, Decimal("8")),
    ("E02", JobType.CONSULTANT, Decimal("3")),
    ("E03", JobType.PROJECT_BASED, Decimal("5")),
]
# The most working days one request can use.
LIMITS = [
    (JobType.PERMANENT, Decimal("5")),
    (JobType.CONSULTANT, Decimal("2")),
    (JobType.PROJECT_BASED, Decimal("3")),
    (JobType.OTHER, Decimal("1")),
]
HOLIDAYS = [
    (date(2026, 12, 10), "Demo holiday A"),
    (date(2026, 12, 17), "Demo holiday B"),
    (date(2027, 1, 15), "Demo holiday C"),
]


class Command(BaseCommand):
    help = "Add missing demo job types, leave balances, leave rules and holidays (PB-07)."

    @transaction.atomic
    def handle(self, *args, **options):
        # Run load_demo_data first: it creates the employees that these records belong to.
        employees = EmployeeProfile.objects.in_bulk(field_name="employee_id")
        missing = {code for code, _, _ in LEAVE_DETAILS} - employees.keys()
        if missing:
            raise CommandError(
                f"Missing employee profiles: {', '.join(sorted(missing))}. Run load_demo_data first."
            )

        # get_or_create only adds a missing record. A value that was changed stays as it is.
        details = rules = holidays = 0
        for code, job_type, balance in LEAVE_DETAILS:
            _, created = EmployeeLeaveDetail.objects.get_or_create(
                employee=employees[code], defaults={"job_type": job_type, "balance_days": balance},
            )
            details += created
        for job_type, max_days in LIMITS:
            _, created = JobTypeLeaveRule.objects.get_or_create(
                job_type=job_type, defaults={"max_days": max_days, "note": DEMO},
            )
            rules += created
        for day, name in HOLIDAYS:
            _, created = PublicHoliday.objects.get_or_create(
                date=day, defaults={"name": name, "note": DEMO},
            )
            holidays += created

        self.stdout.write(
            f"Created {details} employee leave details, {rules} leave rules, {holidays} public holidays."
        )
