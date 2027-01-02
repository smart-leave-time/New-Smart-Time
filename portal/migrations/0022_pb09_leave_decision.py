"""PB-09: one final decision for each leave request. A new table and database guards only."""

from importlib import import_module

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

guard = import_module("portal.migrations.0004_pb02_integrity").guard


class Migration(migrations.Migration):

    dependencies = [
        ("portal", "0021_pb07_leave_rules"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LeaveDecision",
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
                ("decided_at", models.DateTimeField()),
                (
                    "decision",
                    models.CharField(
                        choices=[("approved", "Approved"), ("rejected", "Rejected")],
                        max_length=8,
                    ),
                ),
                ("reason", models.TextField(blank=True, max_length=2000)),
                (
                    "days",
                    models.DecimalField(
                        decimal_places=2,
                        default=0,
                        max_digits=9,
                        verbose_name="Days deducted",
                    ),
                ),
                (
                    "balance_before",
                    models.DecimalField(
                        blank=True, decimal_places=2, max_digits=5, null=True
                    ),
                ),
                (
                    "balance_after",
                    models.DecimalField(
                        blank=True, decimal_places=2, max_digits=5, null=True
                    ),
                ),
                ("warning_level", models.CharField(max_length=8)),
                (
                    "warnings",
                    models.TextField(
                        blank=True,
                        help_text="PB-08 reasons at the decision, one per line.",
                    ),
                ),
                (
                    "decided_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="leave_decisions",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "request",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="decision",
                        to="portal.leaverequest",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("balance_after__gte", 0),
                                ("balance_before__isnull", False),
                                ("days__gt", 0),
                                ("decision", "approved"),
                                ("reason", ""),
                            ),
                            models.Q(
                                ("balance_after__isnull", True),
                                ("balance_before__isnull", True),
                                ("days", 0),
                                ("decision", "rejected"),
                                ("reason__regex", "\\S"),
                                models.Q(("reason", ""), _negated=True),
                            ),
                            _connector="OR",
                        ),
                        name="valid_leave_decision",
                    )
                ],
            },
        ),
        guard("pb09_decision_fixed", "UPDATE", "portal_leavedecision", "1", "A leave decision cannot be changed"),
        guard("pb09_decision_kept", "DELETE", "portal_leavedecision", "1", "A leave decision cannot be deleted"),
        # A request reaches Approved or Rejected only with its decision, and then keeps that status.
        guard(
            "pb09_status_needs_decision", "UPDATE OF status", "portal_leaverequest",
            """NEW.status <> OLD.status AND (
                OLD.status IN ('approved', 'rejected')
                OR (NEW.status IN ('approved', 'rejected') AND NOT EXISTS (
                    SELECT 1 FROM portal_leavedecision d WHERE d.request_id = NEW.id AND d.decision = NEW.status)))""",
            "A leave status needs the decision of the manager",
        ),
    ]
