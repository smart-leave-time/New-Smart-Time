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
