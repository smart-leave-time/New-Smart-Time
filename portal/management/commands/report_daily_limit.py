from collections import defaultdict
from decimal import Decimal
from itertools import chain

from django.core.management.base import BaseCommand
from django.db import connection

from portal.models import (
    DAY_HOURS, ConfirmationStatus, ManualTimesheetEntry, Timesheet, TimesheetStatus,
    TimesheetSuggestion,
)
from portal.submission import day_text, hours_text


def days_over_limit():
    """{timesheet pk: [(date, hours), ...]} for days above the limit. It only reads."""
    manual = ManualTimesheetEntry.objects.values_list("timesheet_id", "activity_date", "hours")
    confirmed = TimesheetSuggestion.objects.filter(
        confirmation_status=ConfirmationStatus.CONFIRMED,
    ).values_list("timesheet_id", "activity_date", "final_hours")
    totals = defaultdict(Decimal)
    for sheet, day, hours in chain(manual, confirmed):
        totals[sheet, day] += hours
    over = defaultdict(list)
    for (sheet, day), hours in sorted(totals.items()):
        if hours > DAY_HOURS:
            over[sheet].append((day, hours))
    return over


class Command(BaseCommand):
    help = f"Read-only list of timesheets with a day above {DAY_HOURS} recorded hours, by status."

    def handle(self, *args, **options):
        # SQLite then refuses every write on this connection while the report runs.
        self.set_query_only(True)
        try:
            self.report()
        finally:
            self.set_query_only(False)

    def set_query_only(self, on):
        if connection.vendor == "sqlite":
            with connection.cursor() as cursor:
                cursor.execute(f"PRAGMA query_only = {'ON' if on else 'OFF'}")

    def report(self):
        over = days_over_limit()
        sheets = list(Timesheet.objects.filter(pk__in=over).values_list(
            "pk", "status", "timesheet_id", "employee__employee_id", "week_start",
        ).order_by("week_start", "timesheet_id"))
        self.stdout.write(f"Timesheets with a day above {DAY_HOURS} recorded hours, by status:")
        for status in TimesheetStatus:
            found = [sheet for sheet in sheets if sheet[1] == status]
            self.stdout.write(f"{status.label}: {len(found)}")
            for key, _, reference, employee, week_start in found:
                days = ", ".join(f"{day_text(day)} {hours_text(hours)} h" for day, hours in over[key])
                self.stdout.write(f"  {reference} ({employee}, week of {week_start}): {days}")
        self.stdout.write(
            f"{len(sheets)} timesheet(s) have a day above {DAY_HOURS} hours. No records were changed."
        )
