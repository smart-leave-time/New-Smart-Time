"""PB-09 · The manager approves or rejects a leave request, once.

An approval saves the decision, the new status, the new balance and the leave days in one transaction that holds
SQLite's write lock. A rejection needs a reason and leaves the balance as it is. Before deciding,
the manager sees the days, the balance, the hours, the PB-08 warnings and the team's absences.

The leave rules are checked again on approval, because the balance, the holidays or the job type
can change after the request was sent. PB-08 warnings never stop an approval.
"""

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .forms import portal_role
from .leave_calendar import add_leave_days
from .leave_check import account_of, days_text, leave_days, missing_details, refusal_reasons
from .leave_warnings import leave_between, leave_warnings, teammates
from .models import BLOCKING_LEAVE, LeaveDecision, LeaveRequest, LeaveStatus
from .projects import write_lock

ALREADY_DECIDED = "This request no longer waits for approval. Nothing was changed."
CHANGED = "The details of this request changed after you opened it. Nothing was saved. Check them, then decide again."
DECISION_FAILED = "The decision could not be saved. Check the request before trying again."


def team_leave(user):
    """The requests of the manager's current team."""
    if not user.is_active or portal_role(user) != "manager":
        return LeaveRequest.objects.none()
    return LeaveRequest.objects.filter(
        employee__manager=user.managerprofile).select_related("employee__user", "employee__manager")


def for_manager(text):
    """The leave check writes to the employee. Say the same about the employee."""
    for old, new in (("Your job type", "The job type"), ("you have", "the employee has"), ("for you", "for the employee"),
                     ("you do not need", "the employee does not need")):
        text = text.replace(old, new)
    return text


def approval_details(leave):
    """Everything the manager needs to decide. It only reads."""
    account = account_of(leave.employee)
    days, holidays = leave_days(leave)
    missing = missing_details(account)
    # Other waiting requests do not count here: only approved leave has left the balance.
    problems = ([f"This request cannot be approved, because {missing.replace('your', 'the')} is not recorded."]
                if missing else [for_manager(text) for text in refusal_reasons(leave, account, days, holidays, 0)])
    after = None if problems else account.leave_balance - days
    warnings = leave_warnings(leave)
    return {
        "account": account, "days": days, "after": after, "problems": problems, "warnings": warnings,
        "days_used": days_text(days),
        "balance_text": None if account.leave_balance is None else days_text(account.leave_balance),
        "after_text": None if after is None else days_text(after),
        "absences": leave_between(teammates(leave.employee), leave.start_date, leave.end_date, BLOCKING_LEAVE),
    }


def approval_version(leave, details):
    """Sign what the page shows, so a manager never approves different figures."""
    facts = (leave.pk, leave.status, f"{details['days']:.2f}", details["balance_text"], details["problems"],
             [reason["text"] for reason in details["warnings"]["reasons"]])
    return signing.Signer(salt="portal.leave-approval").signature(repr(facts))


@transaction.atomic
def decide_leave(user, reference, decision, reason, version):
    write_lock()
    leave = team_leave(user).filter(reference=reference).first()
    if leave is None:
        raise PermissionDenied
    if leave.status != LeaveStatus.PENDING_APPROVAL:
        raise ValidationError(ALREADY_DECIDED)
    details = approval_details(leave)
    approved = decision == LeaveStatus.APPROVED
    values = {"reason": reason.strip()}
    if approved:
        if details["problems"]:
            raise ValidationError(details["problems"])
        if version != approval_version(leave, details):
            raise ValidationError(CHANGED)
        account = details["account"]
        values = {"days": details["days"], "balance_before": account.leave_balance, "balance_after": details["after"]}
    saved = LeaveDecision.objects.create(
        request=leave, decided_by=user, decided_at=timezone.now(), decision=decision,
        warning_level=details["warnings"]["level"],
        warnings="\n".join(reason["text"] for reason in details["warnings"]["reasons"]), **values,
    )
    leave.status = decision
    leave.save(update_fields=["status"])
    if approved:
        account.leave_balance = details["after"]
        account.save(update_fields=["leave_balance"])
        add_leave_days(leave)  # PB-10: the timesheet and the calendar show it from now on.
    return saved
