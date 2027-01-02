"""PB-07 · Check a leave request against the job type, the leave rules, the holidays and the balance.

Rules used here. They are assumptions until the BA confirms them:
- A request uses the employee's working days between its dates. Rest days and public holidays
  are free. The weekly working hours decide which days are working days. A weekday without
  recorded hours counts as working from Monday to Friday.
- Half a day uses 0.5 days.
- The job type decides how many days one request can use ("Maximum leave per request").
- Days of other requests that wait for approval are not available a second time.
- A missing job type, balance or rule is never guessed. The request stays Pending validation.

A valid request becomes Pending approval. Only PB-09 changes the balance.
"""

from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from .models import (
    MAXIMUM_LEAVE, EmployeeWorkingHours, Holiday, LeaveAccount, LeaveCheck, LeaveDuration, LeaveRule,
    LeaveStatus,
)

HALF_DAY = Decimal("0.5")


def days_text(days):
    number = f"{days:.2f}".rstrip("0").rstrip(".")
    return f"{number} day{'' if days == 1 else 's'}"


def date_text(day):
    return f"{day:%A} {day.day} {day:%B %Y}"


def weekday_hours(employee):
    """Working hours per weekday. A weekday without a record counts 8 h from Monday to Friday."""
    recorded = dict(EmployeeWorkingHours.objects.filter(employee=employee).values_list("weekday", "working_hours"))
    return {day: recorded.get(day, Decimal(8 if day < 5 else 0)) for day in range(7)}


def working_weekdays(employee):
    return {day for day, hours in weekday_hours(employee).items() if hours > 0}


def working_dates(employee, start, end):
    """The dates that use leave: the employee's working days, without public holidays."""
    working = working_weekdays(employee)
    holidays = set(Holiday.objects.filter(
        holiday_date__range=(start, end)).values_list("holiday_date", flat=True))
    dates = (start + timedelta(days=number) for number in range((end - start).days + 1))
    return [day for day in dates if day.weekday() in working and day not in holidays]


def leave_days(request):
    """Return the days this request uses and the holidays that fall on its working days."""
    working = working_weekdays(request.employee)
    length = (request.end_date - request.start_date).days + 1
    first = request.start_date.weekday()
    # Count each weekday instead of every date, so a range of many years is not slow.
    count = sum((length - 1 - offset) // 7 + 1
                for offset in range(min(length, 7)) if (first + offset) % 7 in working)
    holidays = [holiday for holiday in Holiday.objects.filter(
        holiday_date__range=(request.start_date, request.end_date),
    ).order_by("holiday_date") if holiday.holiday_date.weekday() in working]
    days = Decimal(count - len(holidays))
    return (days * HALF_DAY if request.duration == LeaveDuration.HALF else days), holidays


def waiting_days(employee, exclude=None):
    """Days of the employee's requests that passed the check and wait for the manager."""
    rows = LeaveCheck.objects.filter(
        request__employee=employee, request__status=LeaveStatus.PENDING_APPROVAL,
    )
    if exclude:
        rows = rows.exclude(request=exclude)
    return sum(rows.values_list("days", flat=True), Decimal("0"))


def account_of(employee):
    """The saved job type and balance. An employee without a record has two unknown values."""
    return LeaveAccount.objects.filter(employee=employee).first() or LeaveAccount(employee=employee)


def balance_summary(employee):
    """What the Leave page shows. None means that no balance is recorded."""
    balance = account_of(employee).leave_balance
    if balance is None:
        return None
    waiting = waiting_days(employee)
    return {
        "balance": days_text(balance), "waiting": days_text(waiting),
        "available": days_text(max(balance - waiting, Decimal("0"))),
    }


def maximum_rule(account):
    return LeaveRule.objects.filter(employee_type=account.employee_type, name=MAXIMUM_LEAVE).first()


def missing_details(account):
    """What stops the check, in words for the employee."""
    missing = []
    if not account.employee_type:
        missing.append("your job type")
    elif maximum_rule(account) is None:
        missing.append("the leave rule for your job type")
    if account.leave_balance is None:
        missing.append("your leave balance")
    return " and ".join(missing)


def no_leave_needed(request, holidays):
    """The request uses no working day at all."""
    if request.start_date == request.end_date:
        if holidays:
            return (f"{date_text(request.start_date)} is a public holiday ({holidays[0].name}), "
                    "so you do not need leave.")
        return f"{date_text(request.start_date)} is not a working day for you, so you do not need leave."
    names = ", ".join(f"{holiday.name} on {date_text(holiday.holiday_date)}" for holiday in holidays)
    return ("These dates have no working days for you, so you do not need leave."
            + (f" Public holidays: {names}." if names else ""))


def refusal_reasons(request, account, days, holidays, waiting):
    if not days:
        return [no_leave_needed(request, holidays)]
    reasons = []
    limit = maximum_rule(account).value
    if days > limit:
        reasons.append(f"This request uses {days_text(days)}. Your job type "
                       f"({account.get_employee_type_display()}) allows at most {days_text(limit)} per request.")
    available = max(account.leave_balance - waiting, Decimal("0"))
    if days > available:
        text = f"This request uses {days_text(days)}, but you have {days_text(available)} available."
        if waiting:
            text += (f" Your balance is {days_text(account.leave_balance)}, and "
                     f"{days_text(waiting)} are in requests waiting for approval.")
        reasons.append(text)
    return reasons


def check_request(request):
    """Decide one Pending validation request. Call inside a transaction that holds the write lock."""
    if request.status != LeaveStatus.PENDING_VALIDATION:
        return
    account = account_of(request.employee)
    if missing_details(account):
        return
    days, holidays = leave_days(request)
    waiting = waiting_days(request.employee, exclude=request)
    reasons = refusal_reasons(request, account, days, holidays, waiting)
    LeaveCheck.objects.create(
        request=request, days=days, balance=account.leave_balance, waiting_days=waiting,
        reasons="\n".join(reasons), checked_at=timezone.now(),
    )
    request.status = LeaveStatus.REFUSED if reasons else LeaveStatus.PENDING_APPROVAL
    request.save()


def result_details(request):
    """What the result page says about the check."""
    result = LeaveCheck.objects.filter(request=request).first()
    if result is None:
        return {"missing": missing_details(account_of(request.employee))}
    return {
        "days_used": days_text(result.days), "reasons": result.reasons.splitlines(),
        "free_holidays": [] if result.reasons else leave_days(request)[1],
    }
