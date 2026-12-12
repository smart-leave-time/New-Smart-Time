from datetime import date, timedelta

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField


def portal_role(user):
    """Only accounts with exactly one profile have a portal role."""
    employee = hasattr(user, "employeeprofile")
    manager = hasattr(user, "managerprofile")
    if employee == manager:
        return None
    return "employee" if employee else "manager"


class WeekSelectionForm(forms.Form):
    date = forms.DateField(
        label="Choose a date",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    def clean_date(self):
        selected = self.cleaned_data["date"]
        # The last few days of year 9999 have no representable Sunday.
        if (date.max - selected).days < 6 - selected.weekday():
            raise forms.ValidationError("Choose a date in a complete Monday to Sunday week.")
        return selected


class SignInForm(AuthenticationForm):
    username = UsernameField(
        label="User ID",
        widget=forms.TextInput(attrs={
            "autocomplete": "username",
            "autocapitalize": "none",
            "spellcheck": "false",
            "placeholder": "Enter your user ID",
        }),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "current-password",
            "placeholder": "Enter your password",
        }),
    )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        self.role = portal_role(user)
        if self.role is None:
            raise self.get_invalid_login_error()
