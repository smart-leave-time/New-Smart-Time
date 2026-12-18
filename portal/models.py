import unicodedata
from datetime import date, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models
from django.db.models.functions import Lower, Round


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        other = EmployeeProfile if isinstance(self, ManagerProfile) else ManagerProfile
        if self.user_id and other.objects.filter(user_id=self.user_id).exists():
            raise ValidationError({"user": "Account already has the other portal role."})

    def save(self, **kwargs):
        self.full_clean()
        super().save(**kwargs)


class ManagerProfile(Profile):
    manager_id = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.manager_id


class EmployeeProfile(Profile):
    employee_id = models.CharField(max_length=32, unique=True)
    manager = models.ForeignKey(
        ManagerProfile, on_delete=models.PROTECT, related_name="employees"
    )

    def __str__(self):
        return self.employee_id


class TimesheetStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending_review", "Pending review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class Timesheet(models.Model):
    timesheet_id = models.CharField(max_length=32, unique=True)
    employee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, related_name="timesheets"
    )
    week_start = models.DateField(help_text="Monday of the working week")
    total_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(168)],
    )
    opening_hours = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, editable=False,
        help_text="Recorded hours that predate individual entries.",
    )
    status = models.CharField(
        max_length=16, choices=TimesheetStatus, default=TimesheetStatus.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "week_start"], name="unique_employee_week"
            ),
            models.CheckConstraint(
                condition=models.Q(total_hours__range=(0, 168)), name="valid_week_hours"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    opening_hours__range=(0, 168), opening_hours=Round("opening_hours", 2),
                ),
                name="valid_opening_hours",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=TimesheetStatus.values), name="valid_status"
            ),
            models.CheckConstraint(
                condition=models.Q(week_start__iso_week_day=1), name="week_starts_monday"
            ),
        ]

    def clean(self):
        super().clean()
        # The SQLite guards also cover writes that bypass model validation.
        if self.pk and TimesheetSubmission.objects.filter(timesheet_id=self.pk).exists():
            raise ValidationError("A submitted week is read-only.")

    def save(self, **kwargs):
        # Fresh PB-01 imports can already have hours. Never copy a later total.
        if self._state.adding:
            self.opening_hours = self.total_hours
        self.full_clean()
        super().save(**kwargs)

    def __str__(self):
        return self.timesheet_id


class ValidatedRecord(models.Model):
    class Meta:
        abstract = True

    def save(self, **kwargs):
        self.full_clean()
        super().save(**kwargs)


class MeetingResponse(models.TextChoices):
    ACCEPTED = "accepted", "Accepted"
    DECLINED = "declined", "Declined"
    CANCELLED = "cancelled", "Cancelled"
    PENDING = "pending", "Pending"


class CalendarMeeting(ValidatedRecord):
    meeting_id = models.CharField(max_length=64)
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    meeting_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    activity_name = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    response_status = models.CharField(max_length=12, choices=MeetingResponse)

    def clean(self):
        super().clean()
        # Report the problem at data entry, before the database rejects the interval.
        if isinstance(self.start_time, time) and isinstance(self.end_time, time):
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "Meeting end time must be later than start time."})

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "meeting_id", "meeting_date"], name="unique_meeting_day"
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")), name="meeting_ends_later"
            ),
            models.CheckConstraint(
                condition=models.Q(response_status__in=MeetingResponse.values),
                name="valid_meeting_response",
            ),
        ]


class JiraTaskActivity(ValidatedRecord):
    task_id = models.CharField(max_length=64)
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    activity_date = models.DateField()
    task_title = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    has_activity = models.BooleanField()
    # An unknown worklog is different from a recorded zero.
    logged_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "task_id", "activity_date"], name="unique_task_day"
            ),
            models.CheckConstraint(
                condition=models.Q(logged_hours__range=(0, 24)), name="valid_logged_hours"
            ),
        ]


class EmployeeWorkingHours(ValidatedRecord):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT)
    weekday = models.PositiveSmallIntegerField(help_text="Monday = 0, Sunday = 6")
    working_hours = models.DecimalField(max_digits=4, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "weekday"], name="unique_employee_weekday"
            ),
            models.CheckConstraint(condition=models.Q(weekday__lte=6), name="valid_weekday"),
            models.CheckConstraint(
                condition=models.Q(working_hours__range=(0, 24)), name="valid_working_hours"
            ),
        ]


class SourceType(models.TextChoices):
    CALENDAR = "calendar", "Calendar"
    JIRA = "jira", "Jira"


class SuggestionLabel(models.TextChoices):
    LOGGED = "logged", "Logged"
    ESTIMATED = "estimated", "Estimated"
    HOURS_REQUIRED = "hours_required", "Hours required"


class ConfirmationStatus(models.TextChoices):
    UNCONFIRMED = "unconfirmed", "Unconfirmed"
    CONFIRMED = "confirmed", "Confirmed"
    REJECTED = "rejected", "Rejected"


def validate_draft_day(timesheet_id, activity_date):
    # Read the current status even when the caller cached an old draft.
    sheet = Timesheet.objects.filter(pk=timesheet_id).first()
    if not sheet or not isinstance(activity_date, date):
        return None  # Field validation reports missing or invalid values.
    if sheet.status != TimesheetStatus.DRAFT:
        raise ValidationError({"timesheet": "Entries require a draft timesheet."})
    if not 0 <= (activity_date - sheet.week_start).days < 7:
        raise ValidationError({"activity_date": "Date is outside the timesheet week."})
    return sheet


class TimesheetSuggestion(ValidatedRecord):
    timesheet = models.ForeignKey(Timesheet, on_delete=models.CASCADE, related_name="suggestions")
    activity_date = models.DateField()
    source_type = models.CharField(max_length=10, choices=SourceType)
    source_reference_id = models.CharField(max_length=64)
    activity_name = models.CharField(max_length=200)
    project_name = models.CharField(max_length=100)
    suggested_hours = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    suggestion_label = models.CharField(max_length=16, choices=SuggestionLabel)
    warning_message = models.TextField(blank=True)
    confirmation_status = models.CharField(
        max_length=16, choices=ConfirmationStatus, default=ConfirmationStatus.UNCONFIRMED
    )
    final_hours = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    final_project_name = models.CharField(max_length=100, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["timesheet", "source_type", "source_reference_id", "activity_date"],
                name="unique_sheet_source_day",
            ),
            models.CheckConstraint(
                condition=models.Q(source_type__in=SourceType.values), name="valid_source_type"
            ),
            models.CheckConstraint(
                condition=models.Q(suggestion_label__in=SuggestionLabel.values),
                name="valid_suggestion_label",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        confirmation_status=ConfirmationStatus.CONFIRMED,
                        final_hours__isnull=False,
                        final_project_name__regex=r"\S",
                    )
                    | models.Q(
                        confirmation_status__in=[
                            ConfirmationStatus.UNCONFIRMED, ConfirmationStatus.REJECTED,
                        ],
                        final_hours__isnull=True,
                        final_project_name="",
                    )
                ),
                name="valid_suggestion_decision",
                violation_error_message="Only confirmed suggestions require final hours and a project.",
            ),
            models.CheckConstraint(
                condition=models.Q(final_hours__isnull=True) | models.Q(
                    final_hours__gte=0, final_hours__lt=1000, final_hours=Round("final_hours", 2),
                ),
                name="valid_final_hours",
            ),
            models.CheckConstraint(
                condition=models.Q(suggested_hours__range=(0, 24)), name="valid_suggested_hours"
            ),
        ]

    def clean(self):
        super().clean()
        sheet = validate_draft_day(self.timesheet_id, self.activity_date)
        if not sheet:
            return
        unconfirmed = self.confirmation_status == ConfirmationStatus.UNCONFIRMED
        if self._state.adding or self.pk is None:
            if not unconfirmed:
                raise ValidationError({"confirmation_status": "New suggestions must start unconfirmed."})
        else:
            original = TimesheetSuggestion.objects.filter(pk=self.pk).first()
            if original is None:
                raise ValidationError("This suggestion is no longer available.")
            if unconfirmed and original.confirmation_status != ConfirmationStatus.UNCONFIRMED:
                raise ValidationError("This suggestion has already been reviewed.")
            fixed = ["timesheet_id", "activity_date", "source_type", "source_reference_id"]
            # PB-02 can refresh source details only while the row is untouched.
            if not unconfirmed:
                fixed.extend([
                    "activity_name", "project_name", "suggested_hours",
                    "suggestion_label", "warning_message",
                ])
            if any(getattr(self, field) != getattr(original, field) for field in fixed):
                raise ValidationError("Keep the original suggestion and edit the final values.")

        # A reference alone cannot identify the employee or the day of a Jira log.
        if self.source_type == SourceType.CALENDAR:
            sources = CalendarMeeting.objects.filter(
                meeting_id=self.source_reference_id, meeting_date=self.activity_date
            )
        elif self.source_type == SourceType.JIRA:
            sources = JiraTaskActivity.objects.filter(
                task_id=self.source_reference_id, activity_date=self.activity_date
            )
        else:
            return
        if not sources.filter(employee_id=sheet.employee_id).exists():
            raise ValidationError({
                "source_reference_id": "No matching source for this employee and date."
            })


class ManualTimesheetEntry(ValidatedRecord):
    # The sheet supplies the employee. A manual row has no Calendar or Jira source.
    timesheet = models.ForeignKey(Timesheet, on_delete=models.PROTECT, related_name="manual_entries")
    activity_date = models.DateField()
    project_name = models.CharField(max_length=100)
    hours = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0)])
    save_id = models.UUIDField(help_text="Reuse this identifier when retrying the same save.")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["timesheet", "save_id"], name="unique_manual_save"),
            models.CheckConstraint(
                condition=models.Q(hours__gte=0, hours__lt=1000, hours=Round("hours", 2)),
                name="valid_manual_hours",
            ),
            models.CheckConstraint(
                condition=models.Q(project_name__regex=r"\S"),
                name="manual_project_required",
                violation_error_message="Enter a project for the manual entry.",
            ),
        ]

    def clean(self):
        super().clean()
        validate_draft_day(self.timesheet_id, self.activity_date)
        if not self._state.adding and self.pk is not None:
            original = ManualTimesheetEntry.objects.filter(pk=self.pk).first()
            if original is None:
                raise ValidationError("This manual entry is no longer available.")
            if (self.timesheet_id, self.save_id) != (original.timesheet_id, original.save_id):
                raise ValidationError("A manual entry must keep its original sheet and save identifier.")


class LegacyPendingSheet(models.Model):
    """An imported pending week without PB04 evidence. Never infer a sender or date."""

    timesheet = models.OneToOneField(Timesheet, on_delete=models.CASCADE, primary_key=True)


class TimesheetSubmission(ValidatedRecord):
    """PB-04 · Who sent a week for review, when, and the total they sent.

    Each send adds one row and rows are never changed, so a later return and resend
    (PB-05) keeps the earlier evidence. The table is separate from Timesheet so the
    weekly record and its database triggers stay exactly as they were.
    """
    timesheet = models.ForeignKey(Timesheet, on_delete=models.PROTECT, related_name="submissions")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="timesheet_submissions",
    )
    submitted_at = models.DateTimeField()
    total_hours = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(168)],
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_hours__range=(0, 168), total_hours=Round("total_hours", 2)),
                name="valid_submitted_hours",
            ),
        ]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError("A submission record cannot be changed.")
        if not self.timesheet_id:
            return  # Required field validation reports the missing key.
        sheet = Timesheet.objects.select_related("employee").filter(pk=self.timesheet_id).first()
        if not sheet or sheet.status != TimesheetStatus.PENDING:
            raise ValidationError({"timesheet": "Only a sheet that is pending review has a submission."})
        if sheet.submissions.exists() or LegacyPendingSheet.objects.filter(pk=sheet.pk).exists():
            raise ValidationError("This pending week already has a review history.")
        if self.submitted_by_id != sheet.employee.user_id:
            raise ValidationError({"submitted_by": "The sender must own the week."})
        if self.total_hours != sheet.total_hours or sheet.total_hours <= 0:
            raise ValidationError({"total_hours": "The submitted hours must match the recorded work."})
        if self.submitted_at != sheet.updated_at:
            raise ValidationError({"submitted_at": "The time must match the change to Pending review."})

    def __str__(self):
        return f"{self.timesheet} sent {self.submitted_at:%Y-%m-%d %H:%M}"


# PB-11 · Projects. A project name is the same text Calendar and Jira use.

class ProjectStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    ACTIVE = "active", "Active"
    ON_HOLD = "on_hold", "On hold"
    COMPLETED = "completed", "Completed"


READ_ONLY_PROJECT = "Completed projects are read-only."
DUPLICATE_PROJECT = "A project with this name already exists."


def project_name_key(name):
    """The form of a project name used to compare names, ignoring case (AC1, AC10).

    casefold() also folds accented capitals, so Café and CAFÉ give the same key.
    Unicode normalisation treats the two ways of typing é as one letter. Accents
    still count: Cafe and Café are different names.
    """
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", name.strip()).casefold())


def project_name_taken(name, exclude_pk=None):
    # SQLite only folds ASCII letters, so compare in Python. Projects are few.
    key = project_name_key(name)
    others = Project.objects.exclude(pk=exclude_pk) if exclude_pk else Project.objects.all()
    return any(project_name_key(other) == key for other in others.values_list("name", flat=True))


def validate_open_project(project_id):
    # Read the saved status so a cached copy cannot write to a completed project.
    if Project.objects.filter(pk=project_id, status=ProjectStatus.COMPLETED).exists():
        raise ValidationError(READ_ONLY_PROJECT)


class Project(ValidatedRecord):
    project_id = models.CharField(max_length=16, unique=True)
    client = models.CharField(max_length=120, blank=True, null=True)
    project_type = models.CharField(max_length=80, blank=True, null=True)
    estimated_hours = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        validators=[MinValueValidator(0)],
        help_text="Total planned hours for the project, across all weeks.",
    )
    name = models.CharField(max_length=100, help_text="Matches project_name in Calendar and Jira.")
    description = models.TextField(blank=True)
    manager = models.ForeignKey(ManagerProfile, on_delete=models.PROTECT, related_name="projects")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=ProjectStatus, default=ProjectStatus.PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            # SQLite's lower() is ASCII only. clean() also compares accented letters.
            models.UniqueConstraint(
                Lower("name"), name="unique_project_name",
                violation_error_message="A project with this name already exists.",
            ),
            models.CheckConstraint(condition=models.Q(name__regex=r"\S"), name="project_name_required"),
            models.CheckConstraint(
                condition=models.Q(end_date__isnull=True)
                | models.Q(end_date__gte=models.F("start_date")),
                name="project_dates_in_order",
                violation_error_message="End date cannot be before the start date.",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ProjectStatus.values), name="valid_project_status"
            ),
        ]

    def clean(self):
        super().clean()
        original = None
        if not (self._state.adding or self.pk is None):
            original = Project.objects.filter(pk=self.pk).first()
        if original is not None:
            if original.status == ProjectStatus.COMPLETED:
                raise ValidationError(READ_ONLY_PROJECT)
            if (original.project_id, original.manager_id) != (self.project_id, self.manager_id):
                raise ValidationError("A project keeps its ID and manager.")
        # Check only new or renamed projects, so an older matching pair stays editable.
        renamed = original is None or project_name_key(original.name) != project_name_key(self.name)
        if self.name and renamed and project_name_taken(self.name, exclude_pk=self.pk):
            raise ValidationError({"name": DUPLICATE_PROJECT})

    @property
    def is_read_only(self):
        return self.status == ProjectStatus.COMPLETED

    def __str__(self):
        return f"{self.project_id} {self.name}"


class EnvironmentType(models.TextChoices):
    JIRA = "jira", "Jira"
    GITHUB = "github", "GitHub"
    CALENDAR = "calendar", "Calendar"
    TESTS = "tests", "Test runner"
    OTHER = "other", "Other"


class WorkEnvironment(ValidatedRecord):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="environments")
    environment_type = models.CharField(max_length=12, choices=EnvironmentType)
    name = models.CharField(max_length=100)
    url = models.URLField(
        "Link", max_length=300, validators=[URLValidator(schemes=["http", "https"])]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "environment_type", "name"], name="unique_project_environment",
                violation_error_message="This environment is already listed.",
            ),
            models.CheckConstraint(
                condition=models.Q(environment_type__in=EnvironmentType.values),
                name="valid_environment_type",
            ),
            models.CheckConstraint(condition=models.Q(name__regex=r"\S"), name="environment_name_required"),
            models.CheckConstraint(condition=models.Q(url__regex=r"^https?://"), name="environment_web_link"),
        ]

    def clean(self):
        # N05: "HTTPS://" is a valid web link. Store the scheme in lower case, as the
        # database rule expects, instead of refusing it with a database message.
        scheme, separator, rest = (self.url or "").partition("://")
        if separator and scheme.lower() in ("http", "https"):
            self.url = f"{scheme.lower()}{separator}{rest}"
        super().clean()
        validate_open_project(self.project_id)

    def __str__(self):
        return self.name


class ProjectAssignment(ValidatedRecord):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, related_name="project_assignments"
    )
    role = models.CharField(max_length=100)
    planned_hours = models.DecimalField(
        "Planned hours per week", max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(168)],
    )
    is_active = models.BooleanField(default=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "employee"], name="unique_project_member",
                violation_error_message="This employee is already on the team.",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    planned_hours__range=(0, 168), planned_hours=Round("planned_hours", 2),
                ),
                name="valid_planned_hours",
            ),
            models.CheckConstraint(condition=models.Q(role__regex=r"\S"), name="assignment_role_required"),
        ]

    def clean(self):
        super().clean()
        validate_open_project(self.project_id)
        if self.project_id and self.employee_id:
            # N03: an employee who moved to another manager can still be marked inactive
            # on the old team's project, but never added or kept active there.
            saved = None if self._state.adding else ProjectAssignment.objects.filter(pk=self.pk).values(
                "project_id", "employee_id",
            ).first()
            same_row = saved == {"project_id": self.project_id, "employee_id": self.employee_id}
            same_team = EmployeeProfile.objects.filter(
                pk=self.employee_id, manager__projects__pk=self.project_id,
            ).exists()
            if not same_team and (self.is_active or not same_row):
                raise ValidationError({"employee": "Assign only the project manager's direct reports."})


class TaskStatus(models.TextChoices):
    TO_DO = "to_do", "To do"
    IN_PROGRESS = "in_progress", "In progress"
    DONE = "done", "Done"


class TaskSource(models.TextChoices):
    MANUAL = "manual", "Manual"
    JIRA = "jira", "Jira"


class ProjectTask(ValidatedRecord):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks")
    task_key = models.CharField("Task key", max_length=64)
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=12, choices=TaskStatus, default=TaskStatus.TO_DO)
    source = models.CharField(max_length=8, choices=TaskSource, default=TaskSource.MANUAL)
    assignee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, null=True, blank=True,
        related_name="project_tasks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "task_key"], name="unique_project_task",
                violation_error_message="This task key is already used in the project.",
            ),
            models.CheckConstraint(condition=models.Q(status__in=TaskStatus.values), name="valid_task_status"),
            models.CheckConstraint(condition=models.Q(source__in=TaskSource.values), name="valid_task_source"),
            models.CheckConstraint(condition=models.Q(task_key__regex=r"\S"), name="task_key_required"),
            models.CheckConstraint(condition=models.Q(title__regex=r"\S"), name="task_title_required"),
        ]

    def clean(self):
        super().clean()
        validate_open_project(self.project_id)
        if self.assignee_id and not ProjectAssignment.objects.filter(
            project_id=self.project_id, employee_id=self.assignee_id,
        ).exists():
            raise ValidationError({"assignee": "The assignee must be on the project team."})

    def __str__(self):
        return f"{self.task_key} {self.title}"
