"""PB-04 · Send a draft week to the manager for review.

The employee first sees what will be sent. Sending checks the same facts again in one
transaction, changes Draft to Pending review exactly once and records who sent it.

Business rules approved for PB-04 (G05):
- A week with 0.00 recorded hours cannot be sent.
- Fewer recorded hours than scheduled: a warning, but the week can be sent.
- Daily schedule warnings are shown before sending and do not stop it. The manager
  reviews them in PB-05.
- Opening hours count like other recorded hours.
- Unconfirmed suggestions are not counted. A warning says how many remain.
A day above 24 recorded hours cannot be sent (daily limit, BA decision D2 of
2 January 2027). It is checked here too, for hours saved before the limit existed.
The stored total must also match its entries (audit D01 and G09). A difference stops
the send and is reported. It is never corrected here.
"""

from decimal import Decimal

from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, ProgrammingError, transaction
from django.utils import timezone

from .entries import hours_breakdown
from .models import DAY_HOURS, Timesheet, TimesheetStatus, TimesheetSubmission
from .permissions import visible_timesheets
from .projects import write_lock
from .suggestions import week_summary

EMPTY_WEEK = "This week has no recorded hours, so it cannot be sent. Record your work first."
TOTAL_DIFFERS = (
    "The stored total differs from the entries, so this week cannot be sent. Please ask for a review."
)
WEEK_CHANGED = (
    "Your week changed after you opened this summary. Nothing was sent. "
    "Check the updated summary, then send it again."
)
SEND_BUSY = "Nothing was sent because the database is busy. Please try again."
SEND_FAILED = "Nothing was sent. Please reload the summary and try again."
SEND_UNCERTAIN = (
    "We could not confirm the result. Reopen My Timesheet and check the status. "
    "Only send again if the week still shows Draft."
)


class SubmissionUncertain(Exception):
    """The database failed while leaving the transaction after both writes."""

    def __init__(self, week_start):
        super().__init__(SEND_UNCERTAIN)
        self.week_start = week_start


def daily_limit_problems(days):
    """One message for each day above the daily limit. `days` comes from week_summary."""
    return [
        f"{day_text(day['date'])} has {hours_text(day['recorded'])} recorded hours. "
        f"The daily limit is {DAY_HOURS} hours."
        for day in days if day["recorded"] > DAY_HOURS
    ]


def send_problems(calculated, stored, days):
    """Reasons the week cannot be sent. An empty list means it can be sent."""
    if calculated != stored:
        return [TOTAL_DIFFERS]
    if calculated == 0:
        return [EMPTY_WEEK]
    return daily_limit_problems(days)


def hours_text(value):
    return f"{value:.2f}"


def day_text(day):
    return f"{day:%A} {day.day} {day:%B}"


def unconfirmed_text(count, required):
    verb = "suggestion is" if count == 1 else "suggestions are"
    missing = f" ({required} without hours)" if required else ""
    return f"{count} {verb} still unconfirmed{missing}. They are not counted in the total you send."


def submission_review(sheet):
    """Everything the employee sees before sending. It only reads."""
    summary = week_summary(sheet)
    hours = hours_breakdown(sheet)
    days = summary["days"]
    capacities = [day["capacity"] for day in days if day["capacity"] is not None]
    scheduled = sum(capacities, Decimal("0.00")) if capacities else None
    recorded = hours["calculated"]

    warnings = []
    if scheduled is None:
        warnings.append(("schedule", "No working schedule is available, so the recorded hours "
                                     "could not be compared with scheduled hours."))
    elif recorded < scheduled:
        warnings.append(("short", f"Short week: {hours_text(recorded)} recorded hours against "
                                  f"{hours_text(scheduled)} scheduled "
                                  f"({hours_text(scheduled - recorded)} h less)."))
    if summary["unconfirmed_count"]:
        warnings.append(("unconfirmed", unconfirmed_text(
            summary["unconfirmed_count"], summary["required_count"],
        )))
    # The same daily checks as the week page: recorded and suggested hours against the
    # schedule, and work on a day without one.
    for day in days:
        name = day_text(day["date"])
        if day["capacity"] is None:
            if scheduled is not None and (day["recorded"] or day["rows"]):
                warnings.append(("daily", f"{name}: schedule unavailable. "
                                          "Daily capacity has not been set."))
            continue
        if day["recorded_excess"]:
            warnings.append(("daily", f"{name}: {hours_text(day['recorded'])} recorded hours against "
                                      f"{hours_text(day['capacity'])} scheduled "
                                      f"({hours_text(day['recorded_excess'])} h over)."))
        if day["excess"]:
            warnings.append(("daily", f"{name}: {hours_text(day['total'])} suggested hours against "
                                      f"{hours_text(day['capacity'])} scheduled "
                                      f"({hours_text(day['excess'])} h over)."))

    return {
        "hours": hours,
        "days": days,
        "scheduled_total": scheduled,
        "unconfirmed_count": summary["unconfirmed_count"],
        "required_count": summary["required_count"],
        "problems": send_problems(recorded, sheet.total_hours, days),
        "warnings": [{"kind": kind, "text": text} for kind, text in warnings],
    }


def review_version(sheet, review):
    """Sign everything the summary shows, so a week that changed later is not sent."""
    employee = sheet.employee
    manager = employee.manager
    facts = (
        sheet.pk, sheet.timesheet_id, sheet.week_start, sheet.status,
        employee.pk, employee.employee_id, employee.user_id,
        manager.pk, manager.manager_id, manager.user_id, manager.user.get_full_name(),
        sheet.total_hours, sheet.opening_hours,
        sheet.submissions.order_by("-pk").values_list("pk", flat=True).first(),
        tuple(sheet.suggestions.order_by("pk").values_list(
            "pk", "activity_date", "source_type", "source_reference_id", "activity_name",
            "project_name", "confirmation_status", "suggested_hours", "final_hours",
            "final_project_name", "warning_message",
        )),
        tuple(sheet.manual_entries.order_by("pk").values_list(
            "pk", "activity_date", "project_name", "hours",
        )),
        tuple(day["capacity"] for day in review["days"]),
        tuple(review["problems"]),
        tuple(warning["text"] for warning in review["warnings"]),
    )
    return signing.Signer(salt="portal.submission").signature(repr(facts))


def locked_message(sheet):
    if sheet.status == TimesheetStatus.PENDING:
        return f"{sheet.timesheet_id} has already been sent for review."
    return f"{sheet.timesheet_id} is {sheet.get_status_display().lower()} and cannot be sent."


def latest_submission(sheet):
    # The primary key identifies the cycle even if the clock repeats or goes back.
    return sheet.submissions.select_related("submitted_by").order_by("-pk").first()


def lock_week(sheet, total, when):
    """Draft to Pending review, but only if the row is still the draft that was checked."""
    return Timesheet.objects.filter(
        pk=sheet.pk, status=TimesheetStatus.DRAFT, total_hours=total,
    ).update(status=TimesheetStatus.PENDING, updated_at=when) == 1


def record_submission(sheet, user, total, when):
    return TimesheetSubmission.objects.create(
        timesheet=sheet, submitted_by=user, submitted_at=when, total_hours=total,
    )


def send_week(user, reference, version):
    """Send the user's own draft once. Returns (sheet, outcome, message).

    The outcome is sent, locked (already sent or reviewed), refused (a rule stops it)
    or changed (the week differs from the summary the employee saw). Only sent changes
    anything, and the status change and its record are saved together or not at all.
    """
    committing = False
    try:
        with transaction.atomic():
            write_lock()
            sheet = (visible_timesheets(user).select_for_update()
                     .select_related("employee__manager__user").filter(timesheet_id=reference).first())
            if sheet is None or sheet.employee.user_id != user.pk:
                raise PermissionDenied
            from .entries import returned_editable
            if sheet.status != TimesheetStatus.DRAFT and not returned_editable(sheet):
                return sheet, "locked", locked_message(sheet)
            review = submission_review(sheet)
            if review["problems"]:
                return sheet, "refused", " ".join(review["problems"])
            if version != review_version(sheet, review):
                return sheet, "changed", WEEK_CHANGED
            now = timezone.now()
            total = review["hours"]["calculated"]
            if sheet.status == TimesheetStatus.DRAFT and not lock_week(sheet, total, now):
                return sheet, "changed", WEEK_CHANGED
            # For a returned sheet, INSERT creates its new cycle, Pending status
            # and snapshot together. A status-only UPDATE cannot resubmit it.
            record_submission(sheet, user, total, now)
            committing = True
    except ProgrammingError:
        raise
    except DatabaseError as error:
        if committing:
            raise SubmissionUncertain(sheet.week_start) from error
        raise
    # Both writes succeeded. A further read could fail after a successful commit.
    sheet.status = TimesheetStatus.PENDING
    sheet.updated_at = now
    return sheet, "sent", f"{sheet.timesheet_id} was sent to your manager for review."
