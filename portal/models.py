from datetime import date, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Round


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
