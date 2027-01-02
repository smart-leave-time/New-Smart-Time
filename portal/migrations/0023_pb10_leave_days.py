"""PB-10: the working days of approved leave. A new table and database guards only."""

from importlib import import_module

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

guard = import_module("portal.migrations.0004_pb02_integrity").guard


class Migration(migrations.Migration):

    dependencies = [
        ("portal", "0022_pb09_leave_decision"),
    ]

    operations = [
        migrations.CreateModel(
            name="LeaveDay",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("leave_date", models.DateField(verbose_name="Date")),
                (
                    "hours",
                    models.DecimalField(
                        decimal_places=2,
                        help_text="Scheduled hours of that day, or half of them for a half day.",
                        max_digits=4,
                        validators=[
                            django.core.validators.MinValueValidator(0),
                            django.core.validators.MaxValueValidator(24),
                        ],
                    ),
                ),
                (
                    "request",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="leave_days",
                        to="portal.leaverequest",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("request", "leave_date"), name="unique_leave_day"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("hours__range", (0, 24))),
                        name="valid_leave_hours",
                    ),
                ],
            },
        ),
        guard("pb10_day_needs_approval", "INSERT", "portal_leaveday",
              "NOT EXISTS (SELECT 1 FROM portal_leaverequest r WHERE r.id = NEW.request_id AND r.status = 'approved' "
              "AND NEW.leave_date BETWEEN r.start_date AND r.end_date)",
              "A leave day needs approved leave"),
        guard("pb10_day_fixed", "UPDATE", "portal_leaveday", "1", "A leave day cannot be changed"),
        guard("pb10_day_kept", "DELETE", "portal_leaveday", "1", "A leave day cannot be deleted"),
    ]
