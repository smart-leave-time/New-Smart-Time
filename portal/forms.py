from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from .models import CalendarMeeting, JiraTaskActivity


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


class EntryForm(forms.Form):
    project_name = forms.ChoiceField(label="Project")
    hours = forms.DecimalField(
        min_value=Decimal("0.01"), max_digits=5, decimal_places=2,
        error_messages={"min_value": "Enter hours greater than zero."},
    )

    def __init__(self, sheet, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sheet = sheet
        # Demo choices come only from this employee's two activity feeds.
        projects = set()
        for source in (CalendarMeeting, JiraTaskActivity):
            names = source.objects.filter(employee_id=sheet.employee_id).values_list(
                "project_name", flat=True,
            )
            projects.update(name for name in names if name.strip())
        self.fields["project_name"].choices = [("", "Choose a project")] + [
            (name, name) for name in sorted(projects)
        ]


class ManualEntryForm(EntryForm):
    activity_date = forms.DateField(
        label="Work date", input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    save_id = forms.UUIDField(initial=uuid4, widget=forms.HiddenInput)
    field_order = ["activity_date", "project_name", "hours", "save_id"]

    def __init__(self, sheet, *args, **kwargs):
        super().__init__(sheet, *args, **kwargs)
        self.fields["activity_date"].widget.attrs.update({
            "min": sheet.week_start.isoformat(),
            "max": (sheet.week_start + timedelta(days=6)).isoformat(),
        })

    def clean_activity_date(self):
        day = self.cleaned_data["activity_date"]
        if not 0 <= (day - self.sheet.week_start).days < 7:
            raise forms.ValidationError("Choose a date inside the selected week.")
        return day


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
