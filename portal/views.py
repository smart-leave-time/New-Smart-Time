from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import SignInForm, portal_role
from .models import TimesheetStatus
from .permissions import visible_timesheets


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


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_safe
def dashboard(request, role):
    # Recheck on every visit, including direct links and role changes.
    if portal_role(request.user) != role:
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    if role == "employee":
        code = request.user.employeeprofile.employee_id
    else:
        code = request.user.managerprofile.manager_id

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
        "role": role,
        "code": code,
        "name": request.user.get_full_name() or request.user.get_username(),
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
        "sheet": sheet,
        "week_end": sheet.week_start + timedelta(days=6),
    })


@never_cache
@require_POST
def sign_out(request):
    logout(request)
    return redirect("portal:sign_in")
