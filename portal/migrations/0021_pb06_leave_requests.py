"""PB-06 leave requests: one new table. No existing table, row or guard changes.

The guards repeat two rules for writes that bypass the portal: open requests of one employee
never overlap, and a sent request keeps its dates.
"""

from importlib import import_module

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

guard = import_module("portal.migrations.0004_pb02_integrity").guard

OPEN = "('pending_validation', 'pending_approval', 'approved')"
OVERLAP = f"""
    NEW.status IN {OPEN} AND EXISTS (
        SELECT 1 FROM portal_leaverequest r
        WHERE r.employee_id = NEW.employee_id AND r.id IS NOT NEW.id AND r.status IN {OPEN}
          AND r.start_date <= NEW.end_date AND r.end_date >= NEW.start_date
          AND (r.portion = 'full' OR NEW.portion = 'full' OR r.portion = NEW.portion))
"""
OVERLAP_MESSAGE = "This overlaps existing pending or approved leave"


class Migration(migrations.Migration):

    dependencies = [
        ("portal", "0020_draft_corrections"),
    ]

    operations = [
        migrations.CreateModel(
            name="LeaveRequest",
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
                ("request_id", models.CharField(max_length=16, unique=True)),
                (
                    "submission_id",
                    models.UUIDField(
                        help_text="Sending the same review again returns this request.",
                        unique=True,
                    ),
                ),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                (
                    "portion",
                    models.CharField(
                        choices=[
                            ("full", "Full day"),
                            ("morning", "Half day, morning"),
                            ("afternoon", "Half day, afternoon"),
                        ],
                        max_length=10,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending_validation", "Pending validation"),
                            ("pending_approval", "Pending approval"),
                            ("approved", "Approved"),
                            ("refused", "Refused"),
                            ("rejected", "Rejected"),
                            ("cancelled", "Cancelled"),
                        ],
                        default="pending_validation",
                        max_length=20,
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        default=django.utils.timezone.now, editable=False
                    ),
                ),
                (
                    "employee",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="leave_requests",
                        to="portal.employeeprofile",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("end_date__gte", models.F("start_date"))),
                        name="leave_ends_later",
                        violation_error_message="The end date is before the start date.",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("portion", "full"),
                            models.Q(
                                ("portion__in", ("morning", "afternoon")),
                                ("start_date", models.F("end_date")),
                            ),
                            _connector="OR",
                        ),
                        name="half_leave_one_date",
                        violation_error_message="A half day is for one date.",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            (
                                "status__in",
                                [
                                    "pending_validation",
                                    "pending_approval",
                                    "approved",
                                    "refused",
                                    "rejected",
                                    "cancelled",
                                ],
                            )
                        ),
                        name="valid_leave_status",
                    ),
                ],
            },
        ),
        guard("pb06_leave_overlap_insert", "INSERT", "portal_leaverequest", OVERLAP, OVERLAP_MESSAGE),
        guard("pb06_leave_overlap_update", "UPDATE", "portal_leaverequest", OVERLAP, OVERLAP_MESSAGE),
        guard("pb06_leave_fixed", "UPDATE", "portal_leaverequest", """
            NEW.id != OLD.id OR NEW.request_id != OLD.request_id OR NEW.employee_id != OLD.employee_id
            OR NEW.submission_id != OLD.submission_id OR NEW.start_date != OLD.start_date
            OR NEW.end_date != OLD.end_date OR NEW.portion != OLD.portion
            OR NEW.created_at != OLD.created_at
        """, "A sent leave request keeps its dates"),
    ]
