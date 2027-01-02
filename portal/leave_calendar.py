"""PB-10 · Show approved leave on the timesheet and the team calendar.

PB-09 calls add_leave_days inside the approval, so the employee never enters leave again. Leave
hours are shown beside the recorded work and are not added to it. A day with leave and recorded
work is marked to check. Nothing is removed or changed automatically.
"""

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from .leave_check import date_text, weekday_hours, working_dates
from .leave_warnings import halves
from .models import (
    ConfirmationStatus, EmployeeProfile, Holiday, LeaveDay, LeaveDuration, LeaveHalf,
    ManualTimesheetEntry, TimesheetSuggestion,
)


def add_leave_days(leave):
    hours = weekday_hours(leave.employee)
    share = Decimal("0.5") if leave.duration == LeaveDuration.HALF else Decimal(1)
    for day in working_dates(leave.employee, leave.start_date, leave.end_date):
        LeaveDay.objects.create(request=leave, leave_date=day, hours=(
            hours[day.weekday()] * share).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def recorded_on(employee, start, end):
    """Recorded hours per date, in every timesheet status."""
    found = defaultdict(Decimal)
    period = {"timesheet__employee": employee, "activity_date__range": (start, end)}
    for day, hours in TimesheetSuggestion.objects.filter(
        confirmation_status=ConfirmationStatus.CONFIRMED, **period,
    ).values_list("activity_date", "final_hours"):
        found[day] += hours
    for day, hours in ManualTimesheetEntry.objects.filter(**period).values_list("activity_date", "hours"):
        found[day] += hours
    return found


def leave_lines(employee, start, end, leave=None):
    """The approved leave between two dates, with a note when work is recorded on the same day."""
    rows = LeaveDay.objects.filter(
        request__employee=employee, leave_date__range=(start, end),
    ).select_related("request").order_by("leave_date", "-request__half")  # Morning first.
    if leave:
        rows = rows.filter(request=leave)
    recorded = recorded_on(employee, start, end) if rows else {}
    lines = []
    for row in rows:
        work = recorded.get(row.leave_date, 0)
        lines.append({
            "date": row.leave_date, "reference": row.request.reference, "hours": row.hours,
            "length": row.request.get_half_display() if row.request.half else "Full day",
            "check": f"{date_text(row.leave_date)}: approved leave and {work:.2f} h of recorded work "
                     "on the same day. Check the hours." if work else "",
        })
    return lines


def team_week(manager, monday):
    """Who is available on each day of a week. Everyone in the team sees the same calendar."""
    days = [monday + timedelta(days=number) for number in range(7)]
    members = list(EmployeeProfile.objects.filter(
        manager=manager, user__is_active=True).select_related("user").order_by("employee_id"))
    holidays = dict(Holiday.objects.filter(holiday_date__range=(days[0], days[-1])).values_list("holiday_date", "name"))
    away = defaultdict(set)
    for row in LeaveDay.objects.filter(
        request__employee__in=members, leave_date__range=(days[0], days[-1]),
    ).select_related("request"):
        away[row.request.employee_id, row.leave_date] |= halves(row.request)

    free = {day: {half: 0 for half in LeaveHalf.values} for day in days}
    expected = dict.fromkeys(days, 0)
    rows = []
    for member in members:
        hours = weekday_hours(member)
        cells = []
        for day in days:
            leave = away[member.pk, day]
            if day in holidays and not leave:
                kind, text = "holiday", "Holiday"
            elif not hours[day.weekday()] and not leave:
                kind, text = "day-off", "Not working"
            else:
                expected[day] += 1
                for half in set(LeaveHalf.values) - leave:
                    free[day][half] += 1
                if len(leave) == 2:
                    kind, text = "on-leave", "On leave"
                elif leave:
                    kind, text = "half-leave", f"{LeaveHalf(next(iter(leave))).label} off"
                else:
                    kind, text = "available", "Available"
            cells.append({"day": day, "kind": kind, "text": text})
        rows.append({"member": member, "cells": cells})

    totals = []
    for day in days:
        morning, afternoon = free[day][LeaveHalf.MORNING], free[day][LeaveHalf.AFTERNOON]
        if not expected[day]:
            text = "Nobody works"
        elif morning == afternoon:
            text = f"{morning} of {expected[day]}"
        else:
            text = f"Morning {morning}, afternoon {afternoon} of {expected[day]}"
        totals.append({"day": day, "text": text})
    return {
        "days": [{"date": day, "holiday": holidays.get(day, "")} for day in days], "rows": rows, "totals": totals,
    }
