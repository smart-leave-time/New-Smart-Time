"""Generate draft suggestions and summarise saved rows without changing recorded time."""

from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from .leave_calendar import leave_lines
from .models import (
    SRI_LANKA, CalendarMeeting, ConfirmationStatus, EmployeeWorkingHours, JiraTaskActivity,
    MeetingResponse, SourceType, SuggestionLabel, Timesheet, TimesheetStatus,
)


def eligible_meetings(sheet, now):
    week_end = sheet.week_start + timedelta(days=6)
    return CalendarMeeting.objects.filter(
        employee_id=sheet.employee_id,
        meeting_date__range=(sheet.week_start, week_end),
        response_status=MeetingResponse.ACCEPTED,
        end_time__gt=F("start_time"),
    ).filter(
        Q(meeting_date__lt=now.date())
        | Q(meeting_date=now.date(), end_time__lte=now.time())
    )


def overlapping_ids(meetings):
    by_date = defaultdict(list)
    for meeting in meetings:
        by_date[meeting.meeting_date].append(meeting)

    conflicts = set()
    for daily_meetings in by_date.values():
        for first, second in combinations(daily_meetings, 2):
            # Strict comparisons allow one meeting to start when another ends.
            if first.start_time < second.end_time and second.start_time < first.end_time:
                conflicts.update((first.pk, second.pk))
    return conflicts


def meeting_hours(meeting):
    start = datetime.combine(meeting.meeting_date, meeting.start_time)
    end = datetime.combine(meeting.meeting_date, meeting.end_time)
    seconds = Decimal(str((end - start).total_seconds()))
    return (seconds / 3600).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def eligible_tasks(sheet, today):
    last_day = min(today, sheet.week_start + timedelta(days=6))
    return JiraTaskActivity.objects.filter(
        employee_id=sheet.employee_id,
        activity_date__range=(sheet.week_start, last_day),
    ).filter(Q(logged_hours__gt=0) | Q(has_activity=True))


def suggestion_details(name, project, hours, label, warning=""):
    return {
        "activity_name": name,
        "project_name": project,
        "suggested_hours": hours,
        "suggestion_label": SuggestionLabel.HOURS_REQUIRED if hours is None else label,
        "warning_message": warning,
    }


def source_rows(sheet, now):
    meetings = list(eligible_meetings(sheet, now))
    conflicts = overlapping_ids(meetings)
    for meeting in meetings:
        conflict = meeting.pk in conflicts
        yield SourceType.CALENDAR, meeting.meeting_id, meeting.meeting_date, suggestion_details(
            meeting.activity_name, meeting.project_name,
            None if conflict else meeting_hours(meeting),
            SuggestionLabel.ESTIMATED, "Overlap" if conflict else "",
        )

    for task in eligible_tasks(sheet, now.date()):
        # A zero log on an active day means the duration is still unknown.
        hours = task.logged_hours or None
        yield SourceType.JIRA, task.task_id, task.activity_date, suggestion_details(
            task.task_title, task.project_name, hours,
            SuggestionLabel.LOGGED, "No worklog" if hours is None else "",
        )


@transaction.atomic
def refresh_suggestions(sheet):
    # Recheck the saved status in case a caller holds an older draft.
    draft = Timesheet.objects.select_for_update().filter(
        pk=sheet.pk, employee_id=sheet.employee_id, status=TimesheetStatus.DRAFT,
    ).first()
    if not draft:
        return

    now = timezone.localtime(timezone=SRI_LANKA)
    active_ids = []
    for source, reference, day, details in source_rows(draft, now):
        row, created = draft.suggestions.get_or_create(
            source_type=source, source_reference_id=reference, activity_date=day,
            defaults=details,
        )
        active_ids.append(row.pk)
        if created or row.confirmation_status != "unconfirmed":
            continue
        changed = []
        for field, value in details.items():
            if getattr(row, field) != value:
                setattr(row, field, value)
                changed.append(field)
        if changed:
            row.save(update_fields=changed)

    # Remove only obsolete draft suggestions, never their source records.
    obsolete = draft.suggestions.filter(confirmation_status="unconfirmed").exclude(pk__in=active_ids)
    # Avoid taking a SQLite write lock on unchanged weeks.
    if obsolete.exists():
        obsolete.delete()


def week_summary(sheet):
    schedule = dict(EmployeeWorkingHours.objects.filter(
        employee_id=sheet.employee_id,
    ).values_list("weekday", "working_hours"))
    days = {}
    for weekday in range(7):
        day = sheet.week_start + timedelta(days=weekday)
        days[day] = {
            "date": day, "rows": [], "total": Decimal("0.00"),
            "capacity": schedule.get(weekday), "excess": None,
            "reviewed": [], "manual": [], "recorded": Decimal("0.00"), "leave": Decimal("0.00"),
        }

    rows = sheet.suggestions.order_by(
        "activity_date", "source_type", "source_reference_id",
    )
    required = unconfirmed = 0
    for row in rows:
        day = days[row.activity_date]
        if row.confirmation_status != ConfirmationStatus.UNCONFIRMED:
            day["reviewed"].append(row)
            if row.confirmation_status == ConfirmationStatus.CONFIRMED:
                day["recorded"] += row.final_hours
            continue
        unconfirmed += 1
        day["rows"].append(row)
        if row.suggested_hours is None:
            required += 1
        else:
            day["total"] += row.suggested_hours

    for entry in sheet.manual_entries.order_by("activity_date", "pk"):
        day = days[entry.activity_date]
        day["manual"].append(entry)
        day["recorded"] += entry.hours

    for day in days.values():
        # A missing schedule is different from a scheduled day off.
        if day["capacity"] is not None:
            day["excess"] = max(Decimal("0.00"), day["total"] - day["capacity"])
            day["recorded_excess"] = max(Decimal("0.00"), day["recorded"] - day["capacity"])

    # PB-10: approved leave is shown beside the work and never counted as recorded hours.
    leave = leave_lines(sheet.employee, sheet.week_start, sheet.week_start + timedelta(days=6))
    for line in leave:
        days[line["date"]]["leave"] += line["hours"]

    return {
        "leave_lines": leave,
        "days": list(days.values()),
        "suggested_total": sum(day["total"] for day in days.values()),
        "unconfirmed_count": unconfirmed,
        "has_entries": any(day["reviewed"] or day["manual"] for day in days.values()),
        "calculated_total": sheet.opening_hours + sum(day["recorded"] for day in days.values()),
        "required_count": required,
    }
