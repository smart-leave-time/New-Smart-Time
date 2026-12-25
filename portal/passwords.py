"""Change your own password, or reset a forgotten one through a link sent by email."""

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, UsernameField
from django.contrib.auth.views import PasswordChangeView, PasswordResetConfirmView, PasswordResetView
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from .forms import portal_role
from .lockout import BUSY_MESSAGE, LOCKED_MESSAGE, SignInBusy, clear_tries, reserve_try, user_key
from .views import workspace_identity

PASSWORD_CHANGED = "Your password was changed."
RESET_WAIT = 300  # seconds before the same account can be sent another link


class ChangePasswordForm(PasswordChangeForm):
    """Django's form. A wrong current password counts as a failed sign-in for this user ID."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Current password"

    def clean_old_password(self):
        key = user_key(self.user.get_username())
        try:
            if not reserve_try(key):
                raise ValidationError(LOCKED_MESSAGE, code="locked")
        except SignInBusy:
            raise ValidationError(BUSY_MESSAGE, code="busy")
        password = super().clean_old_password()
        clear_tries(key)
        return password


@method_decorator(never_cache, name="dispatch")
class ChangePassword(PasswordChangeView):
    form_class = ChangePasswordForm
    template_name = "portal/password_change.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("portal:sign_in")
        # Administrators without a portal role change their password in the admin site.
        if portal_role(request.user) is None:
            return HttpResponseForbidden("Access denied.", content_type="text/plain")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        return super().get_context_data(**kwargs, **workspace_identity(self.request.user))

    def get_success_url(self):
        return reverse(f"portal:{portal_role(self.request.user)}")

    def form_valid(self, form):
        # Saves, keeps this browser signed in and ends the user's other sessions.
        response = super().form_valid(form)
        messages.success(self.request, PASSWORD_CHANGED)
        return response


class ForgottenPasswordForm(PasswordResetForm):
    """Ask for the user ID, because that is what people sign in with. The link goes to its email."""

    email = None
    username = UsernameField(label="User ID", max_length=150, widget=forms.TextInput(attrs={
        "autocomplete": "username", "autocapitalize": "none", "spellcheck": "false",
        "placeholder": "Enter your user ID",
    }))

    def clean(self):
        cleaned = super().clean()
        cleaned["email"] = cleaned.get("username", "")  # Django passes this value to get_users.
        return cleaned

    def get_users(self, username):
        user = get_user_model().objects.filter(username=username, is_active=True).first()
        if user is None or not user.email or not user.has_usable_password() or portal_role(user) is None:
            return []
        # One link per account in five minutes, so nobody can flood a colleague's inbox.
        return [user] if cache.add(f"password-reset-{user.pk}", True, RESET_WAIT) else []


@method_decorator(never_cache, name="dispatch")
class ForgottenPassword(PasswordResetView):
    form_class = ForgottenPasswordForm
    template_name = "portal/password_reset.html"
    email_template_name = "portal/password_reset_email.txt"
    subject_template_name = "portal/password_reset_subject.txt"
    success_url = reverse_lazy("portal:password_reset_sent")

    def dispatch(self, request, *args, **kwargs):
        if not settings.PASSWORD_RESET_BY_EMAIL:
            return render(request, self.template_name, {"state": "unavailable"})
        return super().dispatch(request, *args, **kwargs)


class SetForgottenPassword(PasswordResetConfirmView):
    template_name = "portal/password_reset_confirm.html"
    success_url = reverse_lazy("portal:password_reset_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        clear_tries(user_key(self.user.get_username()))  # The email proved who this is.
        return response


def reset_page(request, state):
    return render(request, "portal/password_reset.html", {"state": state})
