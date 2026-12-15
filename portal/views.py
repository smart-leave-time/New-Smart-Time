from datetime import date, timedelta
from decimal import Decimal
from random import uniform
from time import sleep
from uuid import uuid4
from zoneinfo import ZoneInfo

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, OperationalError
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .entries import save_entry, source_version
from .forms import EntryForm, ManualEntryForm, SignInForm, WeekSelectionForm, portal_role
from .models import TimesheetStatus
from .permissions import visible_timesheets
from .suggestions import refresh_suggestions, week_summary


@never_cache
@require_http_methods(["GET", "POST"])
def sign_in(request):
    if request.user.is_authenticated:
        role = portal_role(request.user)
        if role:
            return redirect(f"portal:{role}")

    data = request.POST if request.method == "POST" else None
    form = SignInForm(request, data=data, label_suffix="")
    if form.is_valid():
        login(request, form.get_user())
        return redirect(f"portal:{form.role}")
    if form.is_bound:
        # Both inputs share one error so the message never identifies a valid ID.
        for field in form.fields.values():
            field.widget.attrs.update({
                "aria-invalid": "true",
                "aria-describedby": "sign-in-error",
            })
    return render(request, "portal/sign_in.html", {"form": form})


def workspace_identity(user):
    """Show the signed-in viewer in the header, even on a direct report's sheet."""
    role = portal_role(user)
    if role == "employee":
        code = user.employeeprofile.employee_id
    elif role == "manager":
        code = user.managerprofile.manager_id
    else:
        return {}
    return {
        "role": role,
        "code": code,
        "name": user.get_full_name() or user.get_username(),
    }


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_safe
def dashboard(request, role):
    # Recheck on every visit, including direct links and role changes.
    if portal_role(request.user) != role:
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    # The table needs all visible rows. Reuse that one query for every summary.
    sheets = visible_timesheets(request.user).select_related("employee__user").order_by(
        "-week_start", "timesheet_id"
    )
    for sheet in sheets:
        sheet.week_end = sheet.week_start + timedelta(days=6)

    summary = {}
    if role == "employee":
        summary["pending_count"] = sum(s.status == TimesheetStatus.PENDING for s in sheets)
        summary["draft_count"] = sum(s.status == TimesheetStatus.DRAFT for s in sheets)
    else:
        summary["employee_count"] = len({s.employee_id for s in sheets})

    return render(request, "portal/dashboard.html", {
        "summary": summary,
        "timesheets": sheets,
        "record_count": len(sheets),
        "total_hours": sum((sheet.total_hours for sheet in sheets), Decimal("0.00")),
        **workspace_identity(request.user),
    })


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_safe
def timesheet_detail(request, timesheet_id):
    # A missing reference and a forbidden reference get the same response.
    sheet = visible_timesheets(request.user).select_related("employee__user").filter(
        timesheet_id=timesheet_id
    ).first()
    if sheet is None:
        return render(request, "portal/access_denied.html", status=403)

    return render(request, "portal/timesheet_detail.html", {
        **workspace_identity(request.user),
        "sheet": sheet,
        "week_end": sheet.week_start + timedelta(days=6),
    })


def load_employee_week(user, monday):
    sheets = visible_timesheets(user)
    max_attempts = 6
    for attempt in range(max_attempts):
        try:
            try:
                # get_or_create wraps the insert in a transaction. The existing
                # employee/week constraint decides which concurrent insert wins.
                sheet, _ = sheets.get_or_create(
                    employee=user.employeeprofile,
                    week_start=monday,
                    defaults={
                        "timesheet_id": "TS" + uuid4().hex[:16].upper(),
                        "total_hours": Decimal("0.00"),
                        "status": TimesheetStatus.DRAFT,
                    },
                )
            except ValidationError:
                # PB-01's full_clean can see a concurrent insert before SQLite does.
                sheet = sheets.filter(week_start=monday).first()
                if sheet is None:
                    raise
            if sheet.status == TimesheetStatus.DRAFT:
                refresh_suggestions(sheet)
            return sheet
        except OperationalError as error:
            # SQLite can briefly lock the table when two requests read then write.
            if "locked" not in str(error).lower():
                raise
            if attempt == max_attempts - 1:
                return None
            # Stagger retries so concurrent requests do not repeatedly collide.
            sleep(uniform(0.025, 0.075) * (attempt + 1))


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_http_methods(["GET", "POST"])
def my_timesheet(request):
    user = request.user
    if portal_role(user) != "employee":
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    today = timezone.localdate(timezone=ZoneInfo("Asia/Colombo"))
    data = request.POST if request.method == "POST" else request.GET
    if request.method == "GET" and "date" not in data:
        data = {"date": today.isoformat()}
    form = WeekSelectionForm(data)
    return week_page(request, form, load=request.method == "POST")


def draft_context(sheet, query, entry_form, edit_id):
    context = week_summary(sheet)
    selected_row = str(edit_id or query.get("edit", ""))
    if isinstance(entry_form, ManualEntryForm) or (entry_form is None and "add" in query):
        context["entry_form"] = entry_form or ManualEntryForm(sheet)
        selected_row = ""
    for day in context["days"]:
        for row in day["rows"]:
            row.version = source_version(row)
            if str(row.pk) == selected_row:
                context["editing"] = row
                context["entry_form"] = entry_form or EntryForm(sheet, initial={
                    "hours": row.suggested_hours, "project_name": row.project_name,
                })
    return context


def week_page(request, form, *, load=False, entry_form=None, edit_id=None):
    user = request.user
    context = {**workspace_identity(user), "form": form}
    if form.is_valid():
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
        if load:
            if load_employee_week(user, monday) is not None:
                return redirect(reverse("portal:my_timesheet", query={"date": monday.isoformat()}))
            form.add_error(None, "The database is busy. Please try Load Week again.")
        else:
            context["sheet"] = visible_timesheets(user).filter(week_start=monday).first()
            if context["sheet"] and context["sheet"].status == TimesheetStatus.DRAFT:
                context.update(draft_context(context["sheet"], request.GET, entry_form, edit_id))
                if entry_form is not None:
                    context["week_path"] = reverse("portal:my_timesheet")

        context.update(week_start=monday, week_end=sunday)
        if (monday - date.min).days >= 7:
            context["previous_week"] = monday - timedelta(days=7)
        if (date.max - sunday).days >= 7:
            context["next_week"] = monday + timedelta(days=7)
    return render(request, "portal/my_timesheet.html", context)


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_POST
def record_work(request, reference, row_id=None):
    user = request.user
    if portal_role(user) != "employee" or (row_id is not None and row_id > 2**63 - 1):
        raise PermissionDenied
    # SQLite has no row locks. Retry the entire transaction with fresh reads.
    for attempt in range(6):
        try:
            sheet, result = save_entry(user, reference, row_id, request.POST)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            if attempt == 5:
                return HttpResponse(
                    "Could not save. The database is busy. Go back and retry the same form.",
                    status=503, content_type="text/plain",
                )
            sleep(uniform(0.025, 0.075) * (attempt + 1))
            continue
        except (ValidationError, IntegrityError) as error:
            # The transaction has rolled back. Never expose database details.
            sheet = visible_timesheets(user).filter(timesheet_id=reference).first()
            if not sheet:
                raise PermissionDenied
            message = "Could not save. Reload the week and try again."
            if isinstance(error, ValidationError):
                message = " ".join(error.messages)
            messages.error(request, message)
        else:
            if isinstance(result, EntryForm):
                week = WeekSelectionForm({"date": sheet.week_start})
                return week_page(request, week, entry_form=result, edit_id=row_id)
            messages.success(request, result)
        break
    return redirect(reverse("portal:my_timesheet", query={"date": sheet.week_start.isoformat()}))


@never_cache
@require_POST
def sign_out(request):
    logout(request)
    return redirect("portal:sign_in")
