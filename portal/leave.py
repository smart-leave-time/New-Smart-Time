"""PB-06 · Review a leave request and send it once. PB-07 · Check it while saving it.

Nothing is stored before Send. The reviewed dates travel in a signed value, so the browser
cannot change them. Send then runs in one transaction that takes SQLite's write lock first,
so two requests cannot both pass the overlap check.
"""

from uuid import uuid4

from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from .forms import portal_role
from .leave_check import check_request
from .leave_dates import END_BEFORE_START, passed_message
from .models import BLOCKING_LEAVE, SRI_LANKA, LeaveDuration, LeaveHalf, LeaveRequest, LeaveStatus
from .projects import write_lock

REVIEW_SALT = "portal.leave-review"
# LR01 to LR03 are the earlier examples of the PB-02 workbook and are not loaded (Q12).
EARLIER_REFERENCES = 3

CHOOSE_LENGTH = "Choose full day or half day. For half day, choose Morning or Afternoon."
ONE_DATE_ONLY = "Half day is only for one date. Choose full days, or request one date."
OVERLAP = "This overlaps existing pending or approved leave. Choose other dates."
ALTERED = "Nothing was saved. The details do not match the request you reviewed. Please start again."
WITHDRAWN = "Nothing was saved. That review is no longer current. Please review your request again."
REUSED = (
    "Nothing was saved. This request was already used with different details. "
    "Please review a new request."
)
BUSY = "Nothing was saved because the database is busy. Please try again."
FAILED = "The request could not be saved. Send it again: the same request is never saved twice."
CHECK_BUSY = "The request could not be checked because the database is busy. Please try again."
CHECK_FAILED = "The request could not be checked. Nothing was changed. Please try again."
ALREADY_CHECKED = "This request has already been checked."
STILL_MISSING = "The request was checked again, but a detail is still missing."


def today():
    """The team works in Sri Lanka, so "today" is the date there."""
    return timezone.localdate(timezone=SRI_LANKA)


def date_problem(start, end, on):
    if end < start:
        return END_BEFORE_START
    if start < on:
        return passed_message(start)
    return ""


def length_problem(start, end, duration, half):
    if duration == LeaveDuration.FULL and not half:
        return ""
    if duration == LeaveDuration.HALF and start != end:
        return ONE_DATE_ONLY
    if duration == LeaveDuration.HALF and half in LeaveHalf.values:
        return ""
    return CHOOSE_LENGTH


def new_review(employee, start, end, words=""):
    """A signed copy of what the employee is shown, with a new submission ID."""
    return signing.dumps({
        "employee": employee.pk, "submission": str(uuid4()),
        "start": start.isoformat(), "end": end.isoformat(), "words": words,
    }, salt=REVIEW_SALT, compress=True)


def open_review(token, employee):
    """The signed values, or None when they were changed or belong to someone else."""
    try:
        review = signing.loads(token, salt=REVIEW_SALT)
    except signing.BadSignature:
        return None
    return review if review["employee"] == employee.pk else None


def saved_request(employee, submission_id):
    return LeaveRequest.objects.filter(employee=employee, submission_id=submission_id).first()


def overlaps(employee, start, end, duration, half):
    found = LeaveRequest.objects.filter(
        employee=employee, status__in=BLOCKING_LEAVE, start_date__lte=end, end_date__gte=start,
    )
    if duration == LeaveDuration.HALF:
        # The other half of the same day is still free.
        found = found.exclude(duration=LeaveDuration.HALF, half__in=set(LeaveHalf.values) - {half})
    return found.exists()


def next_reference():
    numbers = [
        int(reference[2:]) for reference in LeaveRequest.objects.values_list("reference", flat=True)
        if reference[2:].isdigit()
    ]
    return f"LR{max([EARLIER_REFERENCES, *numbers]) + 1:02d}"


def send_leave(user, review, start, end, duration, half, withdrawn):
    """Return (outcome, saved request or message). Only "saved" writes anything."""
    if not user.is_active or portal_role(user) != "employee":
        raise PermissionDenied
    employee = user.employeeprofile
    with transaction.atomic():
        write_lock()
        # A repeated send gets its first result back, even after the date has passed (BR-09).
        saved = saved_request(employee, review["submission"])
        if saved:
            same = (saved.start_date, saved.end_date, saved.duration, saved.half) == (start, end, duration, half)
            return ("already", saved) if same else ("rejected", REUSED)
        if review["submission"] in withdrawn:
            return "rejected", WITHDRAWN
        problem = length_problem(start, end, duration, half)
        if problem:
            return "length", problem
        problem = date_problem(start, end, today())
        if not problem and overlaps(employee, start, end, duration, half):
            problem = OVERLAP
        if problem:
            return "dates", problem
        saved = LeaveRequest.objects.create(
            reference=next_reference(), employee=employee, submission_id=review["submission"],
            start_date=start, end_date=end, duration=duration, half=half,
        )
        # PB-07: the request and its result are saved together or not at all (BR-13).
        check_request(saved)
        return "saved", saved


def check_again(user, reference):
    """PB-07: check a Pending validation request once more, also after its date (Q14).

    Return the employee's request, or None when it is not theirs, and whether it was
    already checked.
    """
    if not user.is_active or portal_role(user) != "employee":
        raise PermissionDenied
    with transaction.atomic():
        write_lock()
        saved = LeaveRequest.objects.filter(employee=user.employeeprofile, reference=reference).first()
        if saved is None:
            return None, False
        if saved.status != LeaveStatus.PENDING_VALIDATION:
            return saved, True
        check_request(saved)
        return saved, False
