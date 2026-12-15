from datetime import date, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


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
                condition=models.Q(status__in=TimesheetStatus.values), name="valid_status"
            ),
            models.CheckConstraint(
                condition=models.Q(week_start__iso_week_day=1), name="week_starts_monday"
            ),
        ]

    def save(self, **kwargs):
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
        max_length=16, choices=[("unconfirmed", "Unconfirmed")], default="unconfirmed"
    )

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
                condition=models.Q(confirmation_status="unconfirmed"), name="suggestion_unconfirmed"
            ),
            models.CheckConstraint(
                condition=models.Q(suggested_hours__range=(0, 24)), name="valid_suggested_hours"
            ),
        ]

    def clean(self):
        super().clean()
        # Check the current status even when the caller cached an old draft.
        sheet = Timesheet.objects.filter(pk=self.timesheet_id).first()
        if not sheet or not isinstance(self.activity_date, date):
            return  # Field validation reports missing or invalid values.
        if sheet.status != TimesheetStatus.DRAFT:
            raise ValidationError({"timesheet": "Suggestions require a draft timesheet."})
        if not 0 <= (self.activity_date - sheet.week_start).days < 7:
            raise ValidationError({"activity_date": "Date is outside the timesheet week."})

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
