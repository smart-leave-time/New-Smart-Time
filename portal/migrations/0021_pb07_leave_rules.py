"""PB-07: job types and leave balances, leave rules, holidays and the result of each leave check.

Only new tables. No existing table, row or trigger changes.
"""

from importlib import import_module

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

guard = import_module("portal.migrations.0004_pb02_integrity").guard


class Migration(migrations.Migration):

    dependencies = [
        ("portal", "0020_pb06_leave_request"),
    ]

    operations = [
        migrations.CreateModel(
            name="Holiday",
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
                (
                    "holiday_id",
                    models.CharField(
                        max_length=16, unique=True, verbose_name="Holiday ID"
                    ),
                ),
                ("holiday_date", models.DateField(unique=True, verbose_name="Date")),
                ("name", models.CharField(max_length=100)),
                (
                    "is_confirmed",
                    models.BooleanField(
                        default=False, verbose_name="Confirmed for the real calendar"
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
        ),
        migrations.CreateModel(
            name="LeaveRule",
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
                (
                    "rule_id",
                    models.CharField(
                        max_length=16, unique=True, verbose_name="Rule ID"
                    ),
                ),
                (
                    "employee_type",
                    models.CharField(
                        choices=[
                            ("permanent", "Permanent"),
                            ("consultant", "Consultant"),
                            ("project_based", "Project-based"),
                            ("other", "Other"),
                        ],
                        max_length=16,
                        verbose_name="Job type",
                    ),
                ),
                ("name", models.CharField(max_length=100, verbose_name="Rule")),
                (
                    "value",
                    models.DecimalField(
                        decimal_places=2,
                        max_digits=5,
                        validators=[django.core.validators.MinValueValidator(0)],
                    ),
                ),
                ("unit", models.CharField(max_length=32)),
                (
                    "is_confirmed",
                    models.BooleanField(
                        default=False, verbose_name="Confirmed as policy"
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("employee_type", "name"), name="unique_leave_rule"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            (
                                "employee_type__in",
                                ["permanent", "consultant", "project_based", "other"],
                            )
                        ),
                        name="valid_leave_rule_type",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("value__gte", 0)),
                        name="valid_leave_rule_value",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="LeaveAccount",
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
                (
                    "employee_type",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("permanent", "Permanent"),
                            ("consultant", "Consultant"),
                            ("project_based", "Project-based"),
                            ("other", "Other"),
                        ],
                        max_length=16,
                        null=True,
                        verbose_name="Job type",
                    ),
                ),
                (
                    "leave_balance",
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        help_text="Leave days the employee still has.",
                        max_digits=5,
                        null=True,
                        validators=[django.core.validators.MinValueValidator(0)],
                        verbose_name="Leave balance (days)",
                    ),
                ),
                (
                    "employee",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="leave_account",
                        to="portal.employeeprofile",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            ("employee_type__isnull", True),
                            (
                                "employee_type__in",
                                ["permanent", "consultant", "project_based", "other"],
                            ),
                            _connector="OR",
                        ),
                        name="valid_job_type",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("leave_balance__isnull", True),
                            ("leave_balance__gte", 0),
                            _connector="OR",
                        ),
                        name="valid_leave_balance",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="LeaveCheck",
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
                (
                    "days",
                    models.DecimalField(
                        decimal_places=2,
                        help_text="Working days without holidays. Half a day is 0.5.",
                        max_digits=9,
                    ),
                ),
                ("balance", models.DecimalField(decimal_places=2, max_digits=5)),
                (
                    "waiting_days",
                    models.DecimalField(
                        decimal_places=2,
                        help_text="Days of other requests waiting for approval.",
                        max_digits=9,
                    ),
                ),
                (
                    "reasons",
                    models.TextField(
                        blank=True,
                        help_text="Why the request was refused, one reason per line.",
                    ),
                ),
                ("checked_at", models.DateTimeField()),
                (
                    "request",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="check_result",
                        to="portal.leaverequest",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            ("balance__gte", 0),
                            ("days__gte", 0),
                            ("waiting_days__gte", 0),
                        ),
                        name="valid_leave_check_days",
                    )
                ],
            },
        ),
        guard("pb07_check_fixed", "UPDATE", "portal_leavecheck", "1", "A leave check result cannot be changed"),
    ]
