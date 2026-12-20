"""Manager decisions on real PB04 submissions, with one decision per cycle."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .entries import hours_breakdown
from .forms import portal_role
from .models import TimesheetReview, TimesheetStatus
from .permissions import visible_timesheets
from .projects import write_lock
from .submission import latest_submission

LEGACY_REVIEW = "This imported pending timesheet has no submission evidence and cannot be approved or returned."
STALE_REVIEW = "This submission has already changed or been reviewed. Reload the pending list before deciding."
REVIEW_FAILED = "The decision could not be confirmed. Check the pending list before trying again."


def review_history(sheet):
    return sheet.submissions.select_related(
        "submitted_by", "review__reviewed_by", "snapshot",
    ).order_by("pk")


def review_problems(sheet, event):
    if event is None:
        return [LEGACY_REVIEW]
    if (event.total_hours != sheet.total_hours or event.submitted_at != sheet.updated_at
            or not hours_breakdown(sheet)["matches"] or sheet.total_hours <= 0):
        return ["The submission differs from the recorded work. Please ask for a review; no decision was saved."]
    if hasattr(event, "review") or not hasattr(event, "snapshot"):
        return [STALE_REVIEW]
    return []


@transaction.atomic
def decide_submission(user, reference, submission_id, decision, reason=""):
    # Acquire SQLite's write lock before the first read. Recheck the reporting
    # relationship while that lock prevents a competing reassignment or decision.
    write_lock()
    if not user.is_active or portal_role(user) != "manager":
        raise PermissionDenied
    sheet = visible_timesheets(user).select_related("employee__manager").filter(
        timesheet_id=reference,
    ).first()
    if sheet is None:
        raise PermissionDenied
    event = latest_submission(sheet)
    if event is None:
        raise ValidationError(LEGACY_REVIEW)
    if str(event.pk) != str(submission_id):
        raise ValidationError(STALE_REVIEW)
    problems = review_problems(sheet, event)
    if problems:
        raise ValidationError(problems)
    reason = reason.strip()
    if decision not in (TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
        raise ValidationError("Choose approve or return for correction.")
    if decision == TimesheetStatus.REJECTED and (not reason or len(reason) > 2000 or "\x00" in reason):
        raise ValidationError("Enter a correction reason between 1 and 2,000 characters.")
    review = TimesheetReview.objects.create(
        submission=event, reviewed_by=user, reviewed_at=timezone.now(),
        decision=decision, reason=reason if decision == TimesheetStatus.REJECTED else "",
    )
    # SQLite inserts the decision and changes the parent status in the same
    # statement. Any failed guard rolls back both, even on a direct bulk write.
    return review
