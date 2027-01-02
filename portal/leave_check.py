"""PB-07 · Check one leave request against the leave rules.

The order is: missing details, count the working days, no working day, job type limit,
available balance, save the result. Every rule of the check is in this file.
"""

from decimal import Decimal

from django.db.models import Sum
from django.utils.formats import date_format

from .models import (
    EmployeeLeaveDetail, EmployeeWorkingHours, JobTypeLeaveRule, LeaveCheck, LeaveDuration,
    LeaveStatus, PublicHoliday,
)

NOTHING = Decimal("0")
FULL_DAY = Decimal("1")
HALF_DAY = Decimal("0.5")


def check_request(leave):
    """Check a Pending validation request and save the result once.

    Call it inside a transaction that already holds the write lock (BR-13), so that two
    requests cannot use the same available days. With a missing detail nothing is saved
    and the request stays Pending validation (BR-09).
    """
    rule, balance, hours, missing = find_details(leave)
    if missing:
        return

    days, holidays = count_days(leave, hours)
    waiting = waiting_days(leave.employee)
    if days == NOTHING:
        reasons = [no_working_day_reason(leave, holidays)]  # the only reason shown (BR-08)
    else:
        reasons = broken_rules(days, rule, balance, waiting)

    LeaveCheck.objects.create(
        leave_request=leave, job_type=rule.job_type, days=days, limit_days=rule.max_days,
        balance_days=balance, waiting_days=waiting, reasons=reasons,
        holiday_notes=[] if reasons else [
            f"{date_text(day)} is a public holiday ({name}) and uses no leave."
            for day, name in sorted(holidays.items())
        ],
    )
    leave.status = LeaveStatus.REFUSED if reasons else LeaveStatus.PENDING_APPROVAL
    leave.save(update_fields=["status"])  # the balance is not touched (BR-10)


def weekday_counts(leave):
    """How many times each weekday (Monday = 0) falls inside the dates, if it does.

    It counts whole weeks, so a very long request takes no longer than a short one.
    """
    total = (leave.end_date - leave.start_date).days + 1
    weeks, extra = divmod(total, 7)
    first = leave.start_date.weekday()
    # Each weekday is in every whole week. The first `extra` weekdays are there once more.
    return {(first + step) % 7: weeks + (1 if step < extra else 0) for step in range(min(total, 7))}


def find_details(leave):
    """Return the leave rule, the balance, the working hours and the names of missing details."""
    detail = EmployeeLeaveDetail.objects.filter(employee=leave.employee).first()
    job_type = detail.job_type if detail else ""
    balance = detail.balance_days if detail else None
    rule = JobTypeLeaveRule.objects.filter(job_type=job_type).first() if job_type else None
    hours = dict(EmployeeWorkingHours.objects.filter(employee=leave.employee).values_list(
        "weekday", "working_hours",
    ))

    missing = []
    if not job_type:
        missing.append("your job type")  # without it, the rule cannot be known
    elif rule is None:
        missing.append("the leave rule for your job type")
    if balance is None:
        missing.append("your leave balance")
    # Only the weekdays inside the dates are needed. No entry is not the same as 0 hours.
    if any(weekday not in hours for weekday in weekday_counts(leave)):
        missing.append("your working hours")
    return rule, balance, hours, missing


def missing_details(leave):
    return find_details(leave)[3]


def count_days(leave, hours):
    """BR-04: count working days only. Also return the public holidays inside the dates."""
    holidays = dict(PublicHoliday.objects.filter(
        date__range=(leave.start_date, leave.end_date),
    ).values_list("date", "name"))
    working = sum(count for weekday, count in weekday_counts(leave).items() if hours[weekday] > 0)
    # A holiday on a working day is not counted. On a rest day it was never counted.
    working -= sum(1 for day in holidays if hours[day.weekday()] > 0)
    one_day = HALF_DAY if leave.duration == LeaveDuration.HALF else FULL_DAY
    return working * one_day, holidays


def waiting_days(employee):
    """The days of this employee's requests that are Pending approval (BR-07)."""
    total = LeaveCheck.objects.filter(
        leave_request__employee=employee, leave_request__status=LeaveStatus.PENDING_APPROVAL,
    ).aggregate(total=Sum("days"))["total"]
    return total or NOTHING


def available_days(balance, waiting):
    # The balance can be lowered below the waiting days. Never show less than 0.
    return max(balance - waiting, NOTHING)


def balance_summary(employee):
    """Balance, waiting and available days for the Leave page. None means not recorded."""
    detail = EmployeeLeaveDetail.objects.filter(employee=employee).first()
    balance = detail.balance_days if detail else None
    waiting = waiting_days(employee)
    available = None if balance is None else available_days(balance, waiting)
    return {"balance": balance, "waiting": waiting, "available": available}


def no_working_day_reason(leave, holidays):
    """BR-05: name the holiday, or say that it is not a working day."""
    day = leave.start_date
    if day != leave.end_date:
        return "These dates have no working days for you, so you do not need leave."
    if day in holidays:
        return f"{date_text(day)} is a public holiday ({holidays[day]}), so you do not need leave."
    return f"{date_text(day)} is not a working day for you, so you do not need leave."


def broken_rules(days, rule, balance, waiting):
    """BR-06 and BR-07: every reason. Exactly the limit or the available days is allowed."""
    reasons = []
    if days > rule.max_days:
        reasons.append(
            f"This request uses {days_text(days)}. Your job type ({rule.get_job_type_display()}) "
            f"allows at most {days_text(rule.max_days)} per request."
        )
    available = available_days(balance, waiting)
    if days > available:
        reason = f"This request uses {days_text(days)}, but you have {days_text(available)} available."
        if waiting:
            verb = "is" if waiting == 1 else "are"
            reason += (
                f" Your balance is {days_text(balance)}, and {days_text(waiting)} {verb} "
                "in requests waiting for approval."
            )
        reasons.append(reason)
    return reasons


def days_text(days):
    """1 day, 0.5 days, 2 days."""
    number = f"{days.normalize():f}"  # 2.0 is written as 2
    return f"{number} day" if days == 1 else f"{number} days"


def date_text(day):
    return date_format(day, "l j F Y")  # Friday 15 January 2027


def missing_message(missing):
    """BR-09: what the employee reads when the request could not be checked."""
    first, *others = missing
    names = first
    if others:
        if first.startswith("your "):  # "your job type and leave balance", with "your" once
            others = [name.removeprefix("your ") for name in others]
        names = f"{', '.join([first, *others[:-1]])} and {others[-1]}"
    plural = others or first == "your working hours"
    verb, them = ("are", "them") if plural else ("is", "it")
    return (
        f"This leave is not approved. It could not be checked, because {names} {verb} not recorded. "
        f"Ask your manager to have {them} added, then check again."
    )
