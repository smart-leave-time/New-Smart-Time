"""Save an employee's decision and the matching weekly amount together."""

from decimal import Decimal

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .forms import EntryForm, ManualEntryForm
from .models import DAY_HOURS, WEEK_HOURS, ConfirmationStatus, TimesheetStatus
from .permissions import visible_timesheets
from .projects import write_lock


def source_version(row):
    # A PB-02 refresh can change an untouched suggestion between display and POST.
    fields = (row.pk, row.timesheet_id, row.activity_date, row.source_type,
              row.source_reference_id, row.activity_name, row.project_name,
              row.suggested_hours, row.suggestion_label, row.warning_message)
    return signing.Signer(salt="portal.suggestion").signature(repr(fields))


def hours_breakdown(sheet):
    """Compare the stored weekly total with the records that support it. Read-only."""
    confirmed = sheet.suggestions.filter(confirmation_status=ConfirmationStatus.CONFIRMED)
    # Sum separately to avoid multiplying contributions in a join.
    confirmed_hours = sum(confirmed.values_list("final_hours", flat=True), Decimal("0.00"))
    manual_hours = sum(sheet.manual_entries.values_list("hours", flat=True), Decimal("0.00"))
    calculated = sheet.opening_hours + confirmed_hours + manual_hours
    return {
        "opening": sheet.opening_hours,
        "confirmed": confirmed_hours,
        "manual": manual_hours,
        "calculated": calculated,
        "stored": sheet.total_hours,
        "difference": sheet.total_hours - calculated,
        "matches": sheet.total_hours == calculated,
    }


def recorded_hours(sheet):
    # Opening hours + confirmed final hours + manual hours. The only source of the total.
    return hours_breakdown(sheet)["calculated"]


def fits_limits(form, day, replaced=None):
    """Allow at most 24 recorded hours in a day and 168 in a week.

    `replaced` is the manual entry that is being corrected, so its old hours do not count.
    Opening hours have no date. They count for the week only.
    """
    sheet, hours = form.sheet, form.cleaned_data["hours"]
    confirmed = sheet.suggestions.filter(activity_date=day, confirmation_status=ConfirmationStatus.CONFIRMED)
    manual = sheet.manual_entries.filter(activity_date=day)
    week_total = sheet.total_hours + hours
    if replaced is not None:
        manual = manual.exclude(pk=replaced.pk)
        week_total -= replaced.hours
    day_total = (hours + sum(confirmed.values_list("final_hours", flat=True))
                 + sum(manual.values_list("hours", flat=True)))
    if week_total > WEEK_HOURS:
        form.add_error("hours", f"This would exceed the weekly limit of {WEEK_HOURS} hours.")
    elif day_total > DAY_HOURS:
        form.add_error("hours", f"This would exceed the daily limit of {DAY_HOURS} hours.")
    return form.is_valid()


def returned_editable(sheet):
    event = sheet.submissions.order_by("-pk").first()
    return (sheet.status == TimesheetStatus.REJECTED and event is not None
            and hasattr(event, "snapshot") and hasattr(event, "review")
            and event.review.decision == TimesheetStatus.REJECTED)


def correction_version(sheet):
    """Bind a correction form to the returned cycle and current saved entries."""
    facts = (sheet.pk, sheet.submissions.order_by("-pk").values_list("pk", flat=True).first(),
             sheet.updated_at, sheet.total_hours,
             tuple(sheet.suggestions.order_by("pk").values_list(
                 "pk", "confirmation_status", "final_hours", "final_project_name")),
             tuple(sheet.manual_entries.order_by("pk").values_list(
                 "pk", "activity_date", "project_name", "hours")))
    return signing.Signer(salt="portal.correction").signature(repr(facts))


def validate_correction(sheet, data):
    if not returned_editable(sheet):
        raise PermissionDenied
    if data.get("correction_version") != correction_version(sheet):
        raise ValidationError("This correction form is outdated. Reload the week before saving.")


def add_manual(sheet, data):
    form = ManualEntryForm(sheet, data)
    if not form.is_valid():
        return form
    values = form.cleaned_data
    existing = sheet.manual_entries.filter(save_id=values["save_id"]).first()
    if existing:
        if any(getattr(existing, key) != value for key, value in values.items()):
            form.add_error(None, "This form was already saved. Choose Add work for a new entry.")
            return form
        return "This manual entry was already saved."
    if not fits_limits(form, values["activity_date"]):
        return form
    sheet.manual_entries.create(**values)
    return "Manual entry saved."


def decide(sheet, row_id, data):
    row = sheet.suggestions.select_for_update().filter(pk=row_id).first()
    if row is None:
        raise PermissionDenied
    if data.get("action") == "reopen" and sheet.status == TimesheetStatus.REJECTED:
        if (row.confirmation_status == ConfirmationStatus.UNCONFIRMED
                or data.get("version") != source_version(row)):
            raise ValidationError("The suggestion changed. Reload the week before reopening it.")
        row.confirmation_status = ConfirmationStatus.UNCONFIRMED
        row.final_hours = None
        row.final_project_name = ""
        row.save(update_fields=["confirmation_status", "final_hours", "final_project_name"])
        return "Suggestion reopened. Review it and confirm or reject it again."
    if row.confirmation_status != ConfirmationStatus.UNCONFIRMED:
        raise ValidationError("This suggestion has already been reviewed.")
    if data.get("version") != source_version(row):
        raise ValidationError("The suggestion changed. Review the updated values before saving.")
    action = data.get("action")
    if action == "reject":
        row.confirmation_status = ConfirmationStatus.REJECTED
        message = "Suggestion rejected."
    else:
        if action == "confirm":
            if row.suggested_hours is None:
                raise ValidationError("Hours required. Use Edit to enter the missing hours.")
            values = {"hours": row.suggested_hours, "project_name": row.project_name}
        elif action == "edit_confirm":
            values = data
        else:
            raise PermissionDenied
        form = EntryForm(sheet, values)
        if not form.is_valid() or not fits_limits(form, row.activity_date):
            return form
        row.final_hours = form.cleaned_data["hours"]
        row.final_project_name = form.cleaned_data["project_name"]
        row.confirmation_status = ConfirmationStatus.CONFIRMED
        message = "Suggestion confirmed."
    row.save(update_fields=["confirmation_status", "final_hours", "final_project_name"])
    return message


@transaction.atomic
def save_entry(user, reference, row_id, data):
    write_lock()
    sheet = visible_timesheets(user).select_for_update().filter(
        timesheet_id=reference, employee__user=user,
        status__in=[TimesheetStatus.DRAFT, TimesheetStatus.REJECTED],
    ).first()
    if sheet is None:
        raise PermissionDenied
    if sheet.status == TimesheetStatus.REJECTED:
        validate_correction(sheet, data)
    if recorded_hours(sheet) != sheet.total_hours:
        raise ValidationError("The stored total differs from the entries. Please ask for a review.")

    if row_id is None:
        result = add_manual(sheet, data)
    else:
        result = decide(sheet, row_id, data)
    if isinstance(result, EntryForm):
        return sheet, result

    total = recorded_hours(sheet)
    if sheet.total_hours != total:
        sheet.total_hours = total
        sheet.save(update_fields=["total_hours", "updated_at"])
    return sheet, result


@transaction.atomic
def correct_manual(user, reference, entry_id, data):
    write_lock()
    sheet = visible_timesheets(user).filter(timesheet_id=reference, employee__user=user).first()
    if sheet is None:
        raise PermissionDenied
    validate_correction(sheet, data)
    if recorded_hours(sheet) != sheet.total_hours:
        raise ValidationError("The stored total differs from the entries. Please ask for a review.")
    entry = sheet.manual_entries.filter(pk=entry_id).first()
    if entry is None:
        raise PermissionDenied
    if data.get("operation") == "delete":
        entry.delete()
        message = "Manual entry removed."
    elif data.get("operation") == "edit":
        form = ManualEntryForm(sheet, data)
        if not form.is_valid():
            return sheet, form
        if form.cleaned_data["save_id"] != entry.save_id:
            raise ValidationError("Keep the original entry save identifier.")
        if not fits_limits(form, form.cleaned_data["activity_date"], replaced=entry):
            return sheet, form
        for field in ("activity_date", "project_name", "hours"):
            setattr(entry, field, form.cleaned_data[field])
        entry.save(update_fields=["activity_date", "project_name", "hours"])
        message = "Manual entry corrected."
    else:
        raise PermissionDenied
    sheet.total_hours = recorded_hours(sheet)
    sheet.save(update_fields=["total_hours", "updated_at"])
    return sheet, message
