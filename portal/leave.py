"""PB-06 · Review a leave request and save it once.

Nothing is saved before Send request (BR-08). The review page carries a signed copy of the
employee, the dates and a submission ID, so Send can only save what the employee reviewed.
"""

import re
from uuid import UUID, uuid4

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from .forms import portal_role
from .leave_words import HALF_NEEDS_ONE_DATE, date_problem
from .models import LEAVE_OVERLAP, SRI_LANKA, EmployeeProfile, LeavePortion, LeaveRequest
from .projects import write_lock

CHOOSE_DURATION = "Choose full day or half day. For half day, choose Morning or Afternoon."
REVIEW_AGAIN = "These details do not match the request you reviewed. Nothing was sent. Check your request again."
NOT_CONFIRMED = (
    "We could not confirm that your request was saved. Select Send request again. "
    "It will not be saved twice."
)
# LR01 to LR03 are the old sample requests of the PB-02 workbook (Q12).
FIRST_REQUEST_NUMBER = 4

signer = signing.Signer(salt="portal.leave.review")


class ReviewAgain(Exception):
    """The sent details are not the reviewed ones."""


class DatesRefused(Exception):
    """The dates cannot be used. The employee chooses other dates."""


def leave_today():
    return timezone.localdate(timezone=SRI_LANKA)


def review_token(employee, start, end, submission_id=None):
    return signer.sign_object({
        "employee": employee.pk, "id": str(submission_id or uuid4()),
        "start": start.isoformat(), "end": end.isoformat(),
    })


def reviewed_details(token, employee):
    """The submission ID and dates this employee reviewed."""
    try:
        details = signer.unsign_object(token)
        if details["employee"] != employee.pk:
            raise ReviewAgain
        return UUID(details["id"]), parse_date(details["start"]), parse_date(details["end"])
    except (signing.BadSignature, KeyError, TypeError, ValueError):
        raise ReviewAgain from None


def chosen_portion(duration, half, one_date):
    """Return the portion, or raise ValidationError when the choice is not complete."""
    if duration == "full":
        return LeavePortion.FULL
    if duration == "half" and not one_date:
        raise ValidationError(HALF_NEEDS_ONE_DATE)
    if duration == "half" and half in (LeavePortion.MORNING, LeavePortion.AFTERNOON):
        return LeavePortion(half)
    raise ValidationError(CHOOSE_DURATION)


def next_request_id():
    """Call after write_lock(), so two requests never take the same number."""
    numbers = [int(match[1]) for code in LeaveRequest.objects.values_list("request_id", flat=True)
               if (match := re.fullmatch(r"LR(\d+)", code))]
    return f"LR{max(numbers, default=FIRST_REQUEST_NUMBER - 1) + 1:02d}"


def save_request(user, token, duration, half):
    """Save the reviewed request once and return it.

    The order follows BR-09: access, reviewed details, an earlier identical submission, then
    the dates and overlaps. An identical submission returns its request even when the date has
    passed since then. One writing transaction covers all of it (BR-12).
    """
    with transaction.atomic():
        write_lock()
        employee = EmployeeProfile.objects.filter(user_id=user.pk, user__is_active=True).first()
        if employee is None or portal_role(user) != "employee":
            raise PermissionDenied
        submission_id, start, end = reviewed_details(token, employee)
        portion = chosen_portion(duration, half, start == end)
        saved = LeaveRequest.objects.filter(submission_id=submission_id).first()
        if saved:
            if (saved.employee_id, saved.start_date, saved.end_date, saved.portion) != (
                    employee.pk, start, end, portion):
                raise ReviewAgain
            return saved
        if problem := date_problem(start, end, leave_today()):
            raise DatesRefused(problem)
        leave = LeaveRequest(
            request_id=next_request_id(), employee=employee, submission_id=submission_id,
            start_date=start, end_date=end, portion=portion,
        )
        if leave.overlapping().exists():
            raise DatesRefused(LEAVE_OVERLAP)
        leave.save()
        return leave
