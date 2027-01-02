import unicodedata
from datetime import date, time
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models
from django.db.models.functions import Lower, Round
from django.utils import timezone

# Times are saved in UTC. The team works in Sri Lanka, so "today" means today in Sri Lanka.
SRI_LANKA = ZoneInfo("Asia/Colombo")

# A week has 24 x 7 hours, so no weekly total or plan can be higher.
WEEK_HOURS = 168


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
    REJECTED = "rejected", "Needs correction"


class Timesheet(models.Model):
    timesheet_id = models.CharField(max_length=32, unique=True)
    employee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, related_name="timesheets"
    )
    week_start = models.DateField(help_text="Monday of the working week")
    total_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(WEEK_HOURS)],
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
                condition=models.Q(total_hours__range=(0, WEEK_HOURS)), name="valid_week_hours"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    opening_hours__range=(0, WEEK_HOURS), opening_hours=Round("opening_hours", 2),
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
        if self.pk and Timesheet.objects.filter(pk=self.pk).exclude(status="draft").exists():
            if not TimesheetSubmission.objects.filter(timesheet_id=self.pk).exists():
                raise ValidationError("An imported locked week is read-only.")
        if self.pk and TimesheetSubmission.objects.filter(timesheet_id=self.pk).exists():
            old = Timesheet.objects.get(pk=self.pk)
            if old.status != TimesheetStatus.REJECTED or self.status != old.status:
                raise ValidationError("A submitted week is read-only.")
            fixed = ("timesheet_id", "employee_id", "week_start", "opening_hours", "created_at")
            if any(getattr(self, field) != getattr(old, field) for field in fixed):
                raise ValidationError("Keep the original timesheet identity and opening hours.")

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
    # PB-12: the project ID in the source tool. A name can change or be used again, an ID cannot.
    # It stays empty for older records, and then the origin is unknown.
    project_code = models.CharField(max_length=16, null=True, blank=True, help_text="For example PR001.")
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
    project_code = models.CharField(max_length=16, null=True, blank=True, help_text="For example PR001.")  # As above.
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
    returned = (sheet.status == TimesheetStatus.REJECTED
                and TimesheetReview.objects.filter(
                    submission=sheet.submissions.order_by("-pk").first(), decision="rejected",
                ).exists())
    if sheet.status != TimesheetStatus.DRAFT and not returned:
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
            if (unconfirmed and original.confirmation_status != ConfirmationStatus.UNCONFIRMED
                    and sheet.status != TimesheetStatus.REJECTED):
                raise ValidationError("This suggestion has already been reviewed.")
            fixed = ["timesheet_id", "activity_date", "source_type", "source_reference_id"]
            # PB-02 can refresh source details only while the row is untouched.
            if not unconfirmed or sheet.status == TimesheetStatus.REJECTED:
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
        max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(WEEK_HOURS)],
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_hours__range=(0, WEEK_HOURS), total_hours=Round("total_hours", 2)),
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
        if not sheet or sheet.status not in (TimesheetStatus.PENDING, TimesheetStatus.REJECTED):
            raise ValidationError({"timesheet": "Only a pending or genuinely returned week can be submitted."})
        previous = sheet.submissions.order_by("-pk").first()
        if (LegacyPendingSheet.objects.filter(pk=sheet.pk).exists()
                or (previous and (sheet.status != TimesheetStatus.REJECTED
                    or not TimesheetReview.objects.filter(
                        submission=previous, decision=TimesheetStatus.REJECTED,
                    ).exists()))
                or (sheet.status == TimesheetStatus.REJECTED and previous is None)):
            raise ValidationError("This pending week already has a review history.")
        if self.submitted_by_id != sheet.employee.user_id:
            raise ValidationError({"submitted_by": "The sender must own the week."})
        if self.total_hours != sheet.total_hours or sheet.total_hours <= 0:
            raise ValidationError({"total_hours": "The submitted hours must match the recorded work."})
        if sheet.status == TimesheetStatus.PENDING and self.submitted_at != sheet.updated_at:
            raise ValidationError({"submitted_at": "The time must match the change to Pending review."})

    def __str__(self):
        return f"{self.timesheet} sent {self.submitted_at:%Y-%m-%d %H:%M}"


class SubmissionSnapshot(models.Model):
    """Frozen entries for one submission, created by SQLite with that event."""

    submission = models.OneToOneField(
        TimesheetSubmission, on_delete=models.PROTECT, primary_key=True, related_name="snapshot",
    )
    data = models.JSONField(editable=False)
    captured_at = models.DateTimeField(editable=False)
    captured_from_migration = models.BooleanField(default=False, editable=False)


class TimesheetReview(ValidatedRecord):
    """One immutable manager decision for exactly one submitted version."""

    submission = models.OneToOneField(
        TimesheetSubmission, on_delete=models.PROTECT, related_name="review",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="timesheet_reviews",
    )
    reviewed_at = models.DateTimeField()
    decision = models.CharField(max_length=16, choices=[
        (TimesheetStatus.APPROVED, "Approved"),
        (TimesheetStatus.REJECTED, "Needs correction"),
    ])
    reason = models.TextField(blank=True, max_length=2000)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=(models.Q(decision="approved", reason="")
                       | (models.Q(decision="rejected", reason__regex=r"\S")
                          & ~models.Q(reason=""))),
            name="valid_timesheet_review",
        )]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError("Review history cannot be changed.")
        if not self.submission_id:
            return
        event = TimesheetSubmission.objects.select_related("timesheet__employee__manager").get(
            pk=self.submission_id,
        )
        sheet = event.timesheet
        if (sheet.status != TimesheetStatus.PENDING
                or sheet.submissions.order_by("-pk").first().pk != event.pk):
            raise ValidationError("Only the current pending submission can be reviewed.")
        if self.reviewed_by_id != sheet.employee.manager.user_id:
            raise ValidationError("Only the employee's current manager can review this submission.")
        if self.reviewed_at and self.reviewed_at < event.submitted_at:
            raise ValidationError("A review cannot predate its submission.")

    def __str__(self):
        return f"{self.submission} — {self.get_decision_display()}"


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

    @property
    def is_delayed(self):
        """PB12-BR-26: the end date has passed in Sri Lanka and the project is not completed."""
        today = timezone.localdate(timezone=SRI_LANKA)
        return not self.is_read_only and self.end_date is not None and self.end_date < today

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
        # PB-12: a renamed or moved environment would no longer match its saved activity.
        saved = None if self._state.adding else WorkEnvironment.objects.filter(
            pk=self.pk, activities__isnull=False,
        ).values_list("project_id", "environment_type", "name").first()
        if saved and saved != (self.project_id, self.environment_type, self.name):
            raise ValidationError(
                "Activity was collected from this environment, so it keeps its project, type and name."
            )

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
        validators=[MinValueValidator(0), MaxValueValidator(WEEK_HOURS)],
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
                    planned_hours__range=(0, WEEK_HOURS), planned_hours=Round("planned_hours", 2),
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
        if not self.assignee_id:
            return
        member = ProjectAssignment.objects.filter(
            project_id=self.project_id, employee_id=self.assignee_id,
        ).first()
        if member is None:
            raise ValidationError({"assignee": "The assignee must be on the project team."})
        # An inactive member keeps the tasks they already have, but never receives a new one.
        already_theirs = ProjectTask.objects.filter(
            pk=self.pk, project_id=self.project_id, assignee_id=self.assignee_id,
        ).exists()
        if not member.is_active and not already_theirs:
            raise ValidationError({"assignee": "The assignee must be active on the project team."})

    def __str__(self):
        return f"{self.task_key} {self.title}"


# PB-12 · Collected project activity. Meetings and Jira work stay in the two PB-02 tables,
# which also feed the timesheet suggestions. PB-12 only links to them, so the portal never
# holds two versions of the same meeting or worklog.

class ActivityType(models.TextChoices):
    COMMIT = "commit", "Commit"
    JIRA = "jira", "Jira work"
    MEETING = "meeting", "Meeting"
    TEST_RUN = "test_run", "Test run"


# Each kind of activity can only come from one kind of work environment.
ACTIVITY_TYPES = {
    EnvironmentType.GITHUB: ActivityType.COMMIT,
    EnvironmentType.JIRA: ActivityType.JIRA,
    EnvironmentType.CALENDAR: ActivityType.MEETING,
    EnvironmentType.TESTS: ActivityType.TEST_RUN,
}


# One run never has more tests than this. SQLite could not add up unlimited numbers.
MAX_TEST_COUNT = 1_000_000


class ProjectActivity(ValidatedRecord):
    """One activity collected for a project. Saved once and never changed."""
    environment = models.ForeignKey(WorkEnvironment, on_delete=models.PROTECT, related_name="activities")
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT, related_name="project_activities")
    activity_type = models.CharField(max_length=8, choices=ActivityType)
    # Links to the PB-02 records. One record can belong to only one project.
    meeting = models.OneToOneField(
        CalendarMeeting, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
    )
    jira_work = models.OneToOneField(
        JiraTaskActivity, on_delete=models.PROTECT, null=True, blank=True, related_name="project_activity",
    )
    # The project name in that record when it was linked. A later difference means the record was
    # corrected, so progress.py can hide it. Empty for commits and test runs.
    source_project_name = models.CharField(max_length=100, null=True, blank=True)
    # Commits and test runs have no PB-02 table, so their details are stored here.
    source_id = models.CharField(max_length=64, blank=True, help_text="Commit or test run ID in the source.")
    summary = models.CharField(max_length=200, blank=True)
    occurred_at = models.DateTimeField(null=True, blank=True)
    task_key = models.CharField(max_length=64, blank=True, help_text="Jira task named in the commit.")
    tests_passed = models.PositiveIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(MAX_TEST_COUNT)],
    )
    tests_failed = models.PositiveIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(MAX_TEST_COUNT)],
    )
    collected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "project activities"
        constraints = [
            # Meetings and Jira work are already unique through their one-to-one links.
            models.UniqueConstraint(
                fields=["environment", "source_id"], condition=~models.Q(source_id=""),
                name="unique_source_activity",
                violation_error_message="This activity has already been collected.",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        activity_type=ActivityType.MEETING, meeting__isnull=False, jira_work__isnull=True,
                        source_id="", summary="", occurred_at__isnull=True, task_key="",
                        tests_passed__isnull=True, tests_failed__isnull=True,
                    )
                    | models.Q(
                        activity_type=ActivityType.JIRA, meeting__isnull=True, jira_work__isnull=False,
                        source_id="", summary="", occurred_at__isnull=True, task_key="",
                        tests_passed__isnull=True, tests_failed__isnull=True,
                    )
                    | models.Q(
                        activity_type=ActivityType.COMMIT, meeting__isnull=True, jira_work__isnull=True,
                        source_id__regex=r"\S", summary__regex=r"\S", occurred_at__isnull=False,
                        tests_passed__isnull=True, tests_failed__isnull=True,
                    )
                    | models.Q(
                        activity_type=ActivityType.TEST_RUN, meeting__isnull=True, jira_work__isnull=True,
                        source_id__regex=r"\S", summary__regex=r"\S", occurred_at__isnull=False, task_key="",
                        tests_passed__isnull=False, tests_failed__isnull=False,
                    )
                ),
                name="activity_fields_match_type",
                violation_error_message="The details do not fit this type of activity.",
            ),
        ]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError("Collected activity cannot be changed.")
        environment = WorkEnvironment.objects.select_related("project").filter(pk=self.environment_id).first()
        if environment is None or not self.employee_id:
            return  # Field validation reports missing values.
        validate_open_project(environment.project_id)
        if ACTIVITY_TYPES.get(environment.environment_type) != self.activity_type:
            raise ValidationError({"activity_type": "This activity does not fit the work environment."})
        if not ProjectAssignment.objects.filter(
            project_id=environment.project_id, employee_id=self.employee_id, is_active=True,
        ).exists():
            raise ValidationError({"employee": "The employee must be active on the project team."})
        source = self.meeting or self.jira_work
        if source and source.employee_id != self.employee_id:
            raise ValidationError({"employee": "The source record belongs to another employee."})
        if source and source.project_code != environment.project.project_id:
            raise ValidationError({"environment": "The source record belongs to another project."})
        self.source_project_name = source.project_name if source else None

    def __str__(self):
        return f"{self.get_activity_type_display()} {self.source_id or self.meeting_id or self.jira_work_id}"


class RunTrigger(models.TextChoices):
    SCHEDULED = "scheduled", "Schedule"
    MANAGER = "manager", "Manager"
    COMMAND = "command", "Command"


class RunOutcome(models.TextChoices):
    SUCCESS = "success", "Successful"
    FAILED = "failed", "Failed"


class CollectionRun(ValidatedRecord):
    """What one collection did, also when it found nothing new or failed."""
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField()
    trigger = models.CharField(max_length=10, choices=RunTrigger)
    started_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
    )
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, null=True, blank=True, related_name="collection_runs",
        help_text="Empty when every project was collected.",
    )
    outcome = models.CharField(max_length=8, choices=RunOutcome)
    read_count = models.PositiveIntegerField(default=0)
    new_count = models.PositiveIntegerField(default=0)
    duplicate_count = models.PositiveIntegerField("already collected", default=0)
    invalid_count = models.PositiveIntegerField(default=0)
    unmatched_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)
    message = models.CharField(max_length=200, blank=True)

    class Meta:
        indexes = [models.Index(fields=["-finished_at"], name="collection_run_finished")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(finished_at__gte=models.F("started_at")), name="run_times_in_order",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    read_count=models.F("new_count") + models.F("duplicate_count") + models.F("invalid_count")
                    + models.F("unmatched_count") + models.F("skipped_count"),
                ),
                name="run_counts_add_up",
            ),
            models.CheckConstraint(
                condition=models.Q(outcome=RunOutcome.SUCCESS)
                | models.Q(outcome=RunOutcome.FAILED, read_count=0, message__regex=r"\S"),
                name="failed_run_has_reason",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(trigger=RunTrigger.MANAGER, started_by__isnull=False, project__isnull=False)
                    | models.Q(
                        trigger__in=[RunTrigger.SCHEDULED, RunTrigger.COMMAND], started_by__isnull=True,
                    )
                ),
                name="valid_run_trigger",
            ),
        ]

    def __str__(self):
        return f"{self.get_outcome_display()} collection {self.finished_at:%Y-%m-%d %H:%M}"


class SignInAttempt(models.Model):
    """Wrong-password tries for one user ID.

    A row exists for any ID that was tried, real or not, so a lock never shows whether an ID
    exists. The row is removed after a successful sign-in, when the lock ends, or after 15
    minutes without a try.
    """

    user_key = models.CharField(max_length=150, unique=True)
    tries = models.PositiveSmallIntegerField()
    last_try_at = models.DateTimeField()
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tries__gte=1, tries__lte=5), name="sign_in_tries_1_to_5",
            ),
            models.CheckConstraint(
                condition=models.Q(tries=5, locked_until__isnull=False)
                | models.Q(tries__lt=5, locked_until__isnull=True),
                name="sign_in_lock_only_at_five_tries",
            ),
        ]

    def __str__(self):
        return f"{self.user_key}: {self.tries}"


# PB-06 · Leave requests. PB-06 only creates Pending validation. The later statuses are listed
# now because the overlap rule (BR-12) has to know which of them block new requests.

class LeaveDuration(models.TextChoices):
    FULL = "full", "Full day"
    HALF = "half", "Half day"


class LeaveHalf(models.TextChoices):
    MORNING = "morning", "Morning"
    AFTERNOON = "afternoon", "Afternoon"


class LeaveStatus(models.TextChoices):
    PENDING_VALIDATION = "pending_validation", "Pending validation"
    PENDING_APPROVAL = "pending_approval", "Pending approval"
    APPROVED = "approved", "Approved"
    REFUSED = "refused", "Refused"
    REJECTED = "rejected", "Rejected"
    CANCELLED = "cancelled", "Cancelled"


BLOCKING_LEAVE = [LeaveStatus.PENDING_VALIDATION, LeaveStatus.PENDING_APPROVAL, LeaveStatus.APPROVED]


class LeaveRequest(ValidatedRecord):
    """One continuous period of leave. SQLite triggers (migration 0020) also refuse overlaps."""
    reference = models.CharField(max_length=16, unique=True)
    employee = models.ForeignKey(
        EmployeeProfile, on_delete=models.PROTECT, related_name="leave_requests"
    )
    # Made when the request is reviewed, so sending the same review twice saves it once.
    submission_id = models.UUIDField(editable=False)
    start_date = models.DateField()
    end_date = models.DateField()
    duration = models.CharField(max_length=4, choices=LeaveDuration)
    half = models.CharField(max_length=9, choices=LeaveHalf, blank=True)
    status = models.CharField(
        max_length=20, choices=LeaveStatus, default=LeaveStatus.PENDING_VALIDATION
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "submission_id"], name="unique_leave_submission"
            ),
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F("start_date")), name="leave_ends_after_start"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(duration=LeaveDuration.FULL, half="")
                    | models.Q(duration=LeaveDuration.HALF, half__in=LeaveHalf.values,
                               end_date=models.F("start_date"))
                ),
                name="valid_leave_length",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=LeaveStatus.values), name="valid_leave_status"
            ),
        ]

    @property
    def length(self):
        if self.duration == LeaveDuration.HALF:
            return f"Half day, {self.get_half_display().lower()}"
        return "Full day" if self.start_date == self.end_date else "Full days"

    def __str__(self):
        return self.reference


class EmployeeType(models.TextChoices):
    """The job types in the PB-02 sample workbook."""
    PERMANENT = "permanent", "Permanent"
    CONSULTANT = "consultant", "Consultant"
    PROJECT_BASED = "project_based", "Project-based"
    OTHER = "other", "Other"


# PB-07 · Leave rules and holidays. A sample value is not company policy, so each record says
# whether the stakeholder has confirmed it.

MAXIMUM_LEAVE = "Maximum leave per request"


class LeaveAccount(ValidatedRecord):
    """PB-07 · One employee's job type and leave balance. An empty value means "not known yet"."""
    employee = models.OneToOneField(EmployeeProfile, on_delete=models.CASCADE, related_name="leave_account")
    employee_type = models.CharField(
        "Job type", max_length=16, choices=EmployeeType, null=True, blank=True,
    )
    leave_balance = models.DecimalField(
        "Leave balance (days)", max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0)], help_text="Leave days the employee still has.",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(employee_type__isnull=True) | models.Q(employee_type__in=EmployeeType.values),
                name="valid_job_type",
            ),
            models.CheckConstraint(
                condition=models.Q(leave_balance__isnull=True) | models.Q(leave_balance__gte=0),
                name="valid_leave_balance",
            ),
        ]

    def __str__(self):
        return str(self.employee)


class LeaveRule(ValidatedRecord):
    """One leave rule for one job type, such as "Maximum leave per request: 5 working days"."""
    rule_id = models.CharField("Rule ID", max_length=16, unique=True)
    employee_type = models.CharField("Job type", max_length=16, choices=EmployeeType)
    name = models.CharField("Rule", max_length=100)
    value = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=32)
    is_confirmed = models.BooleanField("Confirmed as policy", default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee_type", "name"], name="unique_leave_rule"),
            models.CheckConstraint(
                condition=models.Q(employee_type__in=EmployeeType.values), name="valid_leave_rule_type",
            ),
            models.CheckConstraint(condition=models.Q(value__gte=0), name="valid_leave_rule_value"),
        ]

    def __str__(self):
        return f"{self.rule_id} {self.get_employee_type_display()}: {self.name}"


class Holiday(ValidatedRecord):
    holiday_id = models.CharField("Holiday ID", max_length=16, unique=True)
    holiday_date = models.DateField("Date", unique=True)
    name = models.CharField(max_length=100)
    is_confirmed = models.BooleanField("Confirmed for the real calendar", default=False)

    def __str__(self):
        return f"{self.holiday_date:%Y-%m-%d} {self.name}"


class LeaveCheck(ValidatedRecord):
    """PB-07 · The result of checking one request against the leave rules, with the figures used.

    It is written once, together with the new status of the request. A request without a result
    is still Pending validation. The balance itself never changes here: PB-09 deducts it.
    """
    request = models.OneToOneField(LeaveRequest, on_delete=models.PROTECT, related_name="check_result")
    days = models.DecimalField(
        max_digits=9, decimal_places=2, help_text="Working days without holidays. Half a day is 0.5.",
    )
    balance = models.DecimalField(max_digits=5, decimal_places=2)
    waiting_days = models.DecimalField(
        max_digits=9, decimal_places=2, help_text="Days of other requests waiting for approval.",
    )
    reasons = models.TextField(blank=True, help_text="Why the request was refused, one reason per line.")
    checked_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(days__gte=0, balance__gte=0, waiting_days__gte=0),
                name="valid_leave_check_days",
            ),
        ]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError("A leave check result cannot be changed.")

    def __str__(self):
        return f"{self.request}: {'refused' if self.reasons else 'allowed'}"


# PB-09 · The manager's decision.

class LeaveDecision(ValidatedRecord):
    """One final decision for one request, with the figures and warnings the manager saw.

    It is written together with the new status and, for an approval, the new balance. One request
    can have only one decision, so leave is deducted once.
    """
    request = models.OneToOneField(LeaveRequest, on_delete=models.PROTECT, related_name="decision")
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="leave_decisions",
    )
    decided_at = models.DateTimeField()
    decision = models.CharField(max_length=8, choices=[
        (LeaveStatus.APPROVED, "Approved"), (LeaveStatus.REJECTED, "Rejected"),
    ])
    reason = models.TextField(blank=True, max_length=2000)
    days = models.DecimalField("Days deducted", max_digits=9, decimal_places=2, default=0)
    balance_before = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    balance_after = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    warning_level = models.CharField(max_length=8)
    warnings = models.TextField(blank=True, help_text="PB-08 reasons at the decision, one per line.")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(decision=LeaveStatus.APPROVED, reason="", days__gt=0,
                             balance_before__isnull=False, balance_after__gte=0)
                    | (models.Q(decision=LeaveStatus.REJECTED, reason__regex=r"\S", days=0,
                                balance_before__isnull=True, balance_after__isnull=True)
                       & ~models.Q(reason=""))
                ),
                name="valid_leave_decision",
            ),
        ]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError("A leave decision cannot be changed.")
        if not self.request_id:
            return
        saved = LeaveRequest.objects.select_related("employee__manager").get(pk=self.request_id)
        if saved.status != LeaveStatus.PENDING_APPROVAL:
            raise ValidationError("Only a request that waits for approval can be decided.")
        if self.decided_by_id != saved.employee.manager.user_id:
            raise ValidationError("Only the employee's current manager can decide this request.")
        if self.decision == LeaveStatus.APPROVED and None not in (self.balance_before, self.balance_after):
            if self.balance_before - self.days != self.balance_after:
                raise ValidationError("The new balance must be the old balance without the deducted days.")

    def __str__(self):
        return f"{self.request}: {self.get_decision_display()}"


# PB-10 · Approved leave on the timesheet and the team calendar.

class LeaveDay(ValidatedRecord):
    """One working day of an approved request. Both the timesheet and the calendar read it.

    The days are saved with the approval and never change, so they always match the deducted days.
    They are kept apart from the timesheet entries: leave is not worked time.
    """
    request = models.ForeignKey(LeaveRequest, on_delete=models.PROTECT, related_name="leave_days")
    leave_date = models.DateField("Date")
    hours = models.DecimalField(
        max_digits=4, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(24)],
        help_text="Scheduled hours of that day, or half of them for a half day.",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["request", "leave_date"], name="unique_leave_day"),
            models.CheckConstraint(condition=models.Q(hours__range=(0, 24)), name="valid_leave_hours"),
        ]

    def __str__(self):
        return f"{self.request} {self.leave_date:%Y-%m-%d}"
