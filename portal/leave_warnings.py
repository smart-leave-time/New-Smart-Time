"""PB-08 · Warn about workload, team absences and project deadlines before leave is decided.

The result is OK, Warning or Blocked, with a reason for everything except OK. It is advice: the
employee can still send the request and the manager can still approve it. Nothing is saved here.
The figures are calculated each time, so the employee and the manager see the same, current result.

Rules used here. They are assumptions until the BA confirms them:
- Workload, Warning: in a week of the leave, the planned project hours are more than the hours left
  after this leave, other approved leave and public holidays.
- Team, Warning: a team member has approved leave at the same time. Blocked: every team member who
  normally works that day is away. The team is everyone with the same manager.
- Deadline, Blocked: a project of the employee ends during the leave. Warning: it ends within
  7 days after the leave, or its end date has passed and it is not completed.
Morning and afternoon leave on the same day do not meet.
"""

from datetime import date, timedelta
from decimal import Decimal

from .leave_check import date_text, weekday_hours, working_dates
from .models import (
    EmployeeProfile, EmployeeWorkingHours, LeaveDuration, LeaveHalf, LeaveRequest, LeaveStatus,
    ProjectAssignment, ProjectStatus, ProjectTask, TaskStatus,
)

LEVELS = ["OK", "Warning", "Blocked"]
OK, WARNING, BLOCKED = LEVELS
DEADLINE_DAYS = 7
# The review page also shows dates that the leave rules will refuse. Do not count years of days.
LONGEST_CHECK = 366
TOO_LONG = f"The leave is longer than {LONGEST_CHECK} days, so workload, team and deadlines were not checked."
NO_SCHEDULE = "No working hours are recorded for this employee, so the workload is not known."


def hours_text(hours):
    return f"{hours:.2f}".rstrip("0").rstrip(".") + " h"


def dates_text(dates):
    shown = ", ".join(date_text(day) for day in dates[:3])
    return shown + (f" and {len(dates) - 3} more" if len(dates) > 3 else "")


def person_text(employee):
    name = employee.user.get_full_name()
    return f"{name} ({employee.employee_id})" if name else employee.employee_id


def halves(leave):
    """The parts of a day that a request uses."""
    return {leave.half} if leave.duration == LeaveDuration.HALF else set(LeaveHalf.values)


def teammates(employee):
    return EmployeeProfile.objects.filter(
        manager=employee.manager_id, user__is_active=True,
    ).exclude(pk=employee.pk).select_related("user").order_by("employee_id")


def leave_between(employees, start, end, statuses):
    return LeaveRequest.objects.filter(
        employee__in=employees, status__in=statuses, start_date__lte=end, end_date__gte=start,
    ).select_related("employee__user").order_by("start_date", "employee__employee_id")


def workload(leave, dates):
    """One line for each week of the leave, and the reasons found."""
    employee = leave.employee
    if not EmployeeWorkingHours.objects.filter(employee=employee).exists():
        return [], [(WARNING, NO_SCHEDULE)]
    hours = weekday_hours(employee)

    def used(request, days):
        total = sum((hours[day.weekday()] for day in days), Decimal(0))
        return total / 2 if request.duration == LeaveDuration.HALF else total

    assignments = ProjectAssignment.objects.filter(employee=employee, is_active=True).exclude(
        project__status=ProjectStatus.COMPLETED).select_related("project")
    weeks, reasons = [], []
    for monday in sorted({day - timedelta(days=day.weekday()) for day in dates}):
        sunday = monday + timedelta(days=6)
        week_dates = working_dates(employee, monday, sunday)
        other = sum((
            used(request, [day for day in week_dates if request.start_date <= day <= request.end_date])
            for request in leave_between([employee], monday, sunday, [LeaveStatus.APPROVED]).exclude(pk=leave.pk)
        ), Decimal(0))
        this = used(leave, [day for day in dates if monday <= day <= sunday])
        # A delayed project still needs its hours after the end date.
        planned = sum((row.planned_hours for row in assignments if row.project.start_date <= sunday and (
            row.project.end_date is None or row.project.end_date >= monday or row.project.is_delayed
        )), Decimal(0))
        working = sum((hours[day.weekday()] for day in week_dates), Decimal(0))
        left = max(working - other - this, Decimal(0))
        weeks.append({
            "monday": monday, "working": hours_text(working), "other_leave": hours_text(other),
            "this_leave": hours_text(this), "left": hours_text(left), "planned": hours_text(planned),
        })
        if planned > left:
            reasons.append((WARNING, (
                f"Workload: {hours_text(planned)} are planned on projects in the week of "
                f"{monday.day} {monday:%B %Y}, but only {hours_text(left)} are left."
            )))
    return weeks, reasons


def team_reasons(leave, dates):
    team = list(teammates(leave.employee))
    if not team:
        return []
    working = {member.pk: {day for day, hours in weekday_hours(member).items() if hours > 0} for member in team}
    away = {}  # Date -> employee -> the halves of the day they are away.
    absent = {}  # Employee -> the dates of this leave on which they are away too.
    for other in leave_between(team, leave.start_date, leave.end_date, [LeaveStatus.APPROVED]):
        for day in dates:
            shared = halves(other) & halves(leave)
            if (other.start_date <= day <= other.end_date and shared
                    and day.weekday() in working[other.employee_id]):
                away.setdefault(day, {}).setdefault(other.employee_id, set()).update(shared)
                absent.setdefault(other.employee, [])
                if day not in absent[other.employee]:
                    absent[other.employee].append(day)
    nobody = []
    for day, members in away.items():
        expected = [pk for pk, weekdays in working.items() if day.weekday() in weekdays]
        if any(all(half in members.get(pk, ()) for pk in expected) for half in halves(leave)):
            nobody.append(day)
    reasons = []
    if nobody:
        reasons.append((BLOCKED, f"Team: nobody else in the team is available on {dates_text(sorted(nobody))}."))
    for member, days in absent.items():
        reasons.append((WARNING, f"Team: {person_text(member)} has approved leave on {dates_text(sorted(days))}."))
    return reasons


def deadline_reasons(leave):
    reasons = []
    for row in ProjectAssignment.objects.filter(
        employee=leave.employee, is_active=True, project__end_date__isnull=False,
    ).exclude(project__status=ProjectStatus.COMPLETED).select_related("project").order_by("project__end_date", "pk"):
        project, end = row.project, row.project.end_date
        after = (end - leave.end_date).days
        if leave.start_date <= end <= leave.end_date:
            level, text = BLOCKED, f"ends on {date_text(end)}, during this leave"
        elif 0 < after <= DEADLINE_DAYS:
            level, text = WARNING, (f"ends on {date_text(end)}, {after} day{'' if after == 1 else 's'} after this leave")
        elif project.is_delayed:
            level, text = WARNING, f"passed its end date, {date_text(end)}, and is not completed"
        else:
            continue
        tasks = ProjectTask.objects.filter(
            project=project, assignee=leave.employee).exclude(status=TaskStatus.DONE).count()
        tasks_text = f" Open tasks of this employee there: {tasks}." if tasks else ""
        reasons.append((level, f"Deadline: {project.name} ({project.project_id}) {text}.{tasks_text}"))
    return reasons


def leave_warnings(leave):
    """Check a saved request, or an unsaved one that only has an employee, dates and a length."""
    weeks = []
    if (leave.end_date - leave.start_date).days >= LONGEST_CHECK or leave.end_date > date.max - timedelta(days=7):
        reasons = [(WARNING, TOO_LONG)]
    else:
        dates = working_dates(leave.employee, leave.start_date, leave.end_date)
        reasons = []
        # Dates without a working day need no leave, so nobody misses the employee.
        if dates:
            weeks, reasons = workload(leave, dates)
            reasons = reasons + team_reasons(leave, dates) + deadline_reasons(leave)
    reasons.sort(key=lambda reason: -LEVELS.index(reason[0]))
    return {
        "level": reasons[0][0] if reasons else OK,
        "reasons": [{"level": level, "text": text} for level, text in reasons],
        "weeks": weeks,
    }
