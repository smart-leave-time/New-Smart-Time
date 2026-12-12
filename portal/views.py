from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .forms import SignInForm, portal_role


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
    return render(request, "portal/sign_in.html", {"form": form})


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
def dashboard(request, role):
    # Recheck on every visit, including direct links and role changes.
    if portal_role(request.user) != role:
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    if role == "employee":
        code = request.user.employeeprofile.employee_id
    else:
        code = request.user.managerprofile.manager_id
    return render(request, "portal/dashboard.html", {
        "role": role,
        "code": code,
        "name": request.user.get_full_name() or request.user.get_username(),
    })


@never_cache
@require_POST
def sign_out(request):
    logout(request)
    return redirect("portal:sign_in")
