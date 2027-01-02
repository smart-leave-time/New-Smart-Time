from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from .lockout import LockoutFormMixin
from .models import (
    DUPLICATE_PROJECT, WEEK_HOURS, CalendarMeeting, EmployeeProfile, JiraTaskActivity, Project,
    ProjectTask, WorkEnvironment, project_name_key, project_name_taken,
)


def date_input():
    """The browser's own date picker. It reads and sends dates as 2026-12-31."""
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


def portal_role(user):
    """Only accounts with exactly one profile have a portal role."""
    employee = hasattr(user, "employeeprofile")
    manager = hasattr(user, "managerprofile")
    if employee == manager:
        return None
    return "employee" if employee else "manager"


class LeaveDatesForm(forms.Form):
    """PB-06: the date picker. The date rules are checked in portal/leave.py."""
    start = forms.DateField(label="Start date", input_formats=["%Y-%m-%d"], widget=date_input())
    end = forms.DateField(label="End date", input_formats=["%Y-%m-%d"], widget=date_input())


class WeekSelectionForm(forms.Form):
    date = forms.DateField(
        label="Choose a date",
        input_formats=["%Y-%m-%d"],
        widget=date_input(),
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
        widget=date_input(),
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


class ReviewDecisionForm(forms.Form):
    submission_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, widget=forms.HiddenInput)
    decision = forms.ChoiceField(choices=[
        ("", "Choose a decision"), ("approved", "Approve"), ("rejected", "Return for correction"),
    ])
    reason = forms.CharField(
        label="Correction reason", required=False, max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required when returning a timesheet. Maximum 2,000 characters.",
    )
    confirm = forms.BooleanField(label="I have checked this submission and confirm my decision.")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("decision") == "rejected" and not cleaned.get("reason"):
            self.add_error("reason", "Enter a correction reason.")
        return cleaned


class LeaveDecisionForm(forms.Form):
    """PB-09: approve or reject leave. A rejection needs a reason."""
    version = forms.CharField(max_length=200, widget=forms.HiddenInput)
    decision = forms.ChoiceField(choices=[
        ("", "Choose a decision"), ("approved", "Approve"), ("rejected", "Reject"),
    ])
    reason = forms.CharField(
        label="Reason for rejecting", required=False, max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required when rejecting. The employee sees it. Maximum 2,000 characters.",
    )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("decision") == "rejected" and not cleaned.get("reason") and "reason" not in self.errors:
            self.add_error("reason", "Enter a reason.")
        return cleaned


class SignInForm(LockoutFormMixin, AuthenticationForm):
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


class AdminSignInForm(LockoutFormMixin, AdminAuthenticationForm):
    """The administration sign-in page. It keeps Django's staff check and shares the lock."""


# PB-11 · Project setup forms

class ProjectForm(forms.ModelForm):
    # The create view allocates blank IDs under the existing database write lock.
    project_id = forms.RegexField(
        regex=r"^[A-Za-z0-9][A-Za-z0-9_-]*\Z", required=False, max_length=16,
        label="Project ID", help_text="Leave blank to generate an ID. It cannot be changed later.",
        error_messages={"invalid": "Start with a letter or number. Use letters, numbers, - or _."},
    )
    field_order = ["project_id", "name", "client", "project_type", "estimated_hours"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields.pop("project_id")
            # Older edit forms omit these keys. Only an explicit blank clears a value.
            if self.is_bound:
                for key in ("client", "project_type", "estimated_hours"):
                    if self.add_prefix(key) not in self.data:
                        self.fields.pop(key)

    def clean_project_id(self):
        code = self.cleaned_data["project_id"].upper()
        if code and Project.objects.filter(project_id__iexact=code).exists():
            raise forms.ValidationError("This project ID is already in use.")
        return code

    class Meta:
        model = Project
        fields = [
            "name", "client", "project_type", "estimated_hours", "description",
            "start_date", "end_date", "status",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_date": date_input(),
            "end_date": date_input(),
        }
        help_texts = {"name": "Use the project name from Calendar and Jira."}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        # Same comparison as the model and Jira loading, so Café and CAFÉ are one name.
        unchanged = self.instance.pk and project_name_key(self.instance.name) == project_name_key(name)
        if not unchanged and project_name_taken(name, exclude_pk=self.instance.pk):
            raise forms.ValidationError(DUPLICATE_PROJECT)
        return name

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be before the start date.")
        return cleaned


class EnvironmentForm(forms.ModelForm):
    prefix = "environment"

    class Meta:
        model = WorkEnvironment
        fields = ["environment_type", "name", "url"]
        labels = {"environment_type": "Type"}

    def clean(self):
        cleaned = super().clean()
        kind, name = cleaned.get("environment_type"), cleaned.get("name")
        if kind and name and self.instance.project.environments.filter(
            environment_type=kind, name=name,
        ).exists():
            self.add_error("name", "This environment is already listed.")
        return cleaned


class AssignmentForm(forms.Form):
    """Adding an employee who is already on the team updates their role and hours."""
    prefix = "member"
    employee = forms.ModelChoiceField(queryset=EmployeeProfile.objects.none(), empty_label="Choose an employee")
    role = forms.CharField(max_length=100)
    planned_hours = forms.DecimalField(
        label="Planned hours per week", min_value=0, max_value=WEEK_HOURS, max_digits=5, decimal_places=2,
    )
    is_active = forms.BooleanField(label="Active on this project", required=False, initial=True)

    def __init__(self, project, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["employee"]
        field.queryset = project.manager.employees.select_related("user").order_by("employee_id")
        field.label_from_instance = lambda e: f"{e.employee_id} · {e.user.get_full_name() or e.user.get_username()}"

    def clean_role(self):
        role = self.cleaned_data["role"].strip()
        if not role:
            raise forms.ValidationError("Enter a role.")
        return role


class TaskForm(forms.ModelForm):
    prefix = "task"

    class Meta:
        model = ProjectTask
        fields = ["task_key", "title", "status", "assignee"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["assignee"]
        field.queryset = EmployeeProfile.objects.filter(
            project_assignments__project=self.instance.project, project_assignments__is_active=True,
        ).order_by("employee_id")
        field.empty_label = "Unassigned"

    def clean_task_key(self):
        key = self.cleaned_data["task_key"].strip()
        if self.instance.project.tasks.filter(task_key=key).exists():
            raise forms.ValidationError("This task key is already used in the project.")
        return key
