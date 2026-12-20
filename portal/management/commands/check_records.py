from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from portal.entries import hours_breakdown
from portal.models import (
    LegacyPendingSheet, Project, SubmissionSnapshot, Timesheet, TimesheetReview, TimesheetStatus,
    project_name_key,
)


def submission_problems(sheet, legacy, events):
    if not events:
        if sheet.status == TimesheetStatus.PENDING and not legacy:
            yield "missing submission evidence"
        if legacy and sheet.status != TimesheetStatus.PENDING:
            yield "legacy pending marker on a non-pending week"
        return
    reviews = {r.submission_id: r for r in TimesheetReview.objects.filter(submission__timesheet=sheet)}
    snapshots = {s.submission_id: s for s in SubmissionSnapshot.objects.filter(submission__timesheet=sheet)}
    if legacy or sheet.status == TimesheetStatus.DRAFT:
        yield "submission has an invalid week state"
    if len(events) > 1 and any(
        key not in reviews or reviews[key].decision != TimesheetStatus.REJECTED
        for _, _, _, key in events[:-1]
    ):
        yield "duplicate submission events"
    for index, (sender, total, when, key) in enumerate(events):
        review = reviews.get(key)
        latest = index == len(events) - 1
        if sender != sheet.employee.user_id:
            yield "incorrect submission employee"
        if total <= 0 or total > 168 or (latest and review is None and total != sheet.total_hours):
            yield "incorrect submission amount"
        if not when or when > timezone.now() or (latest and review is None and when != sheet.updated_at):
            yield "invalid submission timestamp"
        if latest:
            expected = review.decision if review else TimesheetStatus.PENDING
            if sheet.status != expected:
                yield "submission has an invalid week state"
            if review and (when is None or review.reviewed_at < when or sheet.updated_at < review.reviewed_at):
                yield "invalid review timestamp"
            if review and review.decision == TimesheetStatus.APPROVED and (
                total != sheet.total_hours or sheet.updated_at != review.reviewed_at
            ):
                yield "approved submission differs from the locked week"
        snapshot = snapshots.get(key)
        if snapshot is None:
            yield "missing submission snapshot"
        else:
            try:
                data = snapshot.data
                saved_total = (Decimal(data["opening_hours"])
                    + sum((Decimal(r["final_hours"]) for r in data["suggestions"]
                           if r["status"] == "confirmed"), Decimal("0"))
                    + sum((Decimal(r["hours"]) for r in data["manual"]), Decimal("0")))
                if saved_total != total:
                    yield "incorrect historical snapshot total"
            except (KeyError, TypeError, ValueError, ArithmeticError):
                yield "invalid submission snapshot"


class Command(BaseCommand):
    help = "Read-only check of weekly totals, submission history and duplicate project names."

    @transaction.atomic
    def handle(self, *args, **options):
        problems = 0
        legacy = set(LegacyPendingSheet.objects.values_list("pk", flat=True))
        events = defaultdict(list)
        # Read time as text so a malformed SQLite date can be diagnosed
        # instead of failing in Django's datetime field converter.
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT timesheet_id, submitted_by_id, total_hours, CAST(submitted_at AS TEXT), id
                FROM portal_timesheetsubmission ORDER BY id
            """)
            for key, sender, total, stamp, event_id in cursor:
                try:
                    when = datetime.fromisoformat(stamp)
                    if timezone.is_naive(when):
                        when = when.replace(tzinfo=UTC)
                except (ValueError, TypeError):
                    when = None
                events[key].append((sender, Decimal(str(total)), when, event_id))
        sheets = Timesheet.objects.select_related("employee").order_by("week_start", "timesheet_id")
        for sheet in sheets:
            for issue in submission_problems(sheet, sheet.pk in legacy, events.pop(sheet.pk, [])):
                problems += 1
                self.stdout.write(f"Timesheet {sheet.timesheet_id}: {issue}.")
            legacy.discard(sheet.pk)
            hours = hours_breakdown(sheet)
            if hours["matches"]:
                continue
            problems += 1
            self.stdout.write(
                f"Timesheet {sheet.timesheet_id} ({sheet.employee.employee_id}, week of "
                f"{sheet.week_start}, {sheet.get_status_display()}): stored {hours['stored']} h, "
                f"entries support {hours['calculated']} h (opening {hours['opening']} + "
                f"confirmed {hours['confirmed']} + manual {hours['manual']})."
            )

        for key in set(events) | legacy:
            problems += 1
            self.stdout.write(f"Orphaned submission or legacy marker for week key {key}.")

        names = defaultdict(list)
        for code, name in Project.objects.order_by("project_id").values_list("project_id", "name"):
            names[project_name_key(name)].append(f"{code} {name}")
        for matching in (group for group in names.values() if len(group) > 1):
            problems += 1
            self.stdout.write(f"Projects with the same name ignoring case: {', '.join(matching)}.")

        summary = f"Checked {len(sheets)} timesheets and {sum(map(len, names.values()))} projects."
        if problems:
            items = "1 item needs" if problems == 1 else f"{problems} items need"
            raise CommandError(f"{summary} {items} review. No records were changed.")
        self.stdout.write(self.style.SUCCESS(f"{summary} No differences found. No records were changed."))
