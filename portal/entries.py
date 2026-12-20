"""Save an employee's decision and the matching weekly amount together."""

from decimal import Decimal

from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .forms import EntryForm, ManualEntryForm
from .models import WEEK_HOURS, ConfirmationStatus, TimesheetStatus
from .permissions import visible_timesheets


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


def fits_week(form):
    if form.sheet.total_hours + form.cleaned_data["hours"] > WEEK_HOURS:
        form.add_error("hours", f"This would exceed the weekly limit of {WEEK_HOURS} hours.")
        return False
    return True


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
    if not fits_week(form):
        return form
    sheet.manual_entries.create(**values)
    return "Manual entry saved."


def decide(sheet, row_id, data):
    row = sheet.suggestions.select_for_update().filter(pk=row_id).first()
    if row is None:
        raise PermissionDenied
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
        if not form.is_valid() or not fits_week(form):
            return form
        row.final_hours = form.cleaned_data["hours"]
        row.final_project_name = form.cleaned_data["project_name"]
        row.confirmation_status = ConfirmationStatus.CONFIRMED
        message = "Suggestion confirmed."
    row.save(update_fields=["confirmation_status", "final_hours", "final_project_name"])
    return message


@transaction.atomic
def save_entry(user, reference, row_id, data):
    sheet = visible_timesheets(user).select_for_update().filter(
        timesheet_id=reference, status=TimesheetStatus.DRAFT,
    ).first()
    if sheet is None:
        raise PermissionDenied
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
