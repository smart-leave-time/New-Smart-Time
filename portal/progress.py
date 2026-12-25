"""PB-12 · Calculate the figures on the manager's progress page. Read-only.

Hours shown here are logged in Jira. Timesheets, suggestions and manual entries are never
read, so a draft cannot appear on this page by accident.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Count, F, Q, Sum, Window
from django.db.models.functions import Coalesce, RowNumber, TruncDate, TruncTime
from django.utils import timezone

from .activities import last_runs
from .models import (
    ACTIVITY_TYPES, SRI_LANKA, ActivityType, MeetingResponse, ProjectActivity, TaskStatus,
    project_name_key,
)

RECENT_LIMIT = 10

COMMITS = Q(activity_type=ActivityType.COMMIT)
WORKLOGS = Q(activity_type=ActivityType.JIRA, jira_work__logged_hours__gt=0)
JIRA_WITHOUT_HOURS = Q(activity_type=ActivityType.JIRA) & ~Q(jira_work__logged_hours__gt=0)
MEETINGS = Q(activity_type=ActivityType.MEETING)
TEST_RUNS = Q(activity_type=ActivityType.TEST_RUN)

ACTIVITY_COUNTS = {
    "commits": Count("pk", filter=COMMITS),
    "worklogs": Count("pk", filter=WORKLOGS),
    "logged_hours": Sum("jira_work__logged_hours", filter=WORKLOGS, default=Decimal("0.00")),
    "without_hours": Count("pk", filter=JIRA_WITHOUT_HOURS),
    "test_runs": Count("pk", filter=TEST_RUNS),
}


def percentage(part, whole):
    """Part of whole as a percentage with one decimal, or None when there is no whole."""
    if not whole:
        return None
    return (Decimal(100) * part / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def task_progress(project):
    counts = {value: 0 for value in TaskStatus.values}
    counts.update(project.tasks.values_list("status").annotate(total=Count("pk")))
    total = sum(counts.values())
    return {
        "total": total,
        "done": counts[TaskStatus.DONE],
        "by_status": [(value, label, counts[value]) for value, label in TaskStatus.choices],
        "completion": percentage(counts[TaskStatus.DONE], total),
    }


def current_names(project):
    """The names of the project's linked PB-02 records that mean the project's name today.

    Collection compares names with project_name_key, which also folds accented capitals and
    ignores surrounding spaces. SQLite's iexact only folds ASCII letters, so the comparison is
    made here, on the few different names that are saved, and the query gets exact names.
    """
    key = project_name_key(project.name)
    saved = ProjectActivity.objects.filter(environment__project=project).values_list(
        "meeting__project_name", "jira_work__project_name",
    ).distinct()
    return {project.name} | {name for pair in saved for name in pair if name and project_name_key(name) == key}


def same_project(link, project, names):
    """The linked PB-02 record still belongs to this project.

    Its ID must fit. Its name must be the one it had when it was linked, so renaming the project
    hides nothing, or the project's name today. Any other name means the record was corrected.
    """
    name = f"{link}__project_name"
    return Q(**{f"{link}__project_code": project.project_id}) & (
        Q(**{name: F("source_project_name")}) | Q(**{f"{name}__in": names})
    )


def finished(now):
    """The meeting has ended, as in the PB-02 suggestions."""
    return Q(meeting__meeting_date__lt=now.date()) | Q(
        meeting__meeting_date=now.date(), meeting__end_time__lte=now.time(),
    )


def visible_activity(project, now):
    """Collected activity that still counts, with its local day and time.

    Meetings and Jira work show the current PB-02 record. It no longer counts if the meeting was
    cancelled or moved to a later end, if the work was removed, or if it belongs to another project.
    """
    names = current_names(project)
    return ProjectActivity.objects.filter(environment__project=project).filter(
        Q(meeting__isnull=True)
        | Q(meeting__response_status=MeetingResponse.ACCEPTED) & finished(now)
        & same_project("meeting", project, names),
        Q(jira_work__isnull=True) | same_project("jira_work", project, names),
        Q(jira_work__isnull=True) | Q(jira_work__logged_hours__gt=0) | Q(jira_work__has_activity=True),
    ).annotate(
        day=Coalesce(
            TruncDate("occurred_at", tzinfo=SRI_LANKA), "meeting__meeting_date", "jira_work__activity_date",
        ),
        # A Jira record has a date but no time.
        clock=Coalesce(TruncTime("occurred_at", tzinfo=SRI_LANKA), "meeting__start_time"),
    )


NEWEST_FIRST = (F("day").desc(), F("clock").desc(nulls_last=True), F("pk").desc())


def describe(activity):
    """The text for one line of recent activity."""
    if activity.activity_type == ActivityType.MEETING:
        meeting = activity.meeting
        activity.title = meeting.activity_name
        activity.details = f"{meeting.start_time:%H:%M} to {meeting.end_time:%H:%M}"
    elif activity.activity_type == ActivityType.JIRA:
        work = activity.jira_work
        activity.title = f"{work.task_id} {work.task_title}"
        activity.details = f"{work.logged_hours:.2f} h logged" if work.logged_hours else "No hours logged"
    elif activity.activity_type == ActivityType.TEST_RUN:
        activity.title = activity.summary
        activity.details = f"{activity.tests_passed} passed, {activity.tests_failed} failed"
    else:
        activity.title = activity.summary
        activity.details = f"{activity.source_id} for {activity.task_key}" if activity.task_key else activity.source_id
    return activity


def team_activity(project, activity):
    """One row per assigned employee, plus anyone who has activity but no assignment left."""
    counts = {
        row["employee_id"]: row for row in activity.values("employee_id").annotate(
            meetings=Count("pk", filter=MEETINGS), **ACTIVITY_COUNTS,
        ).order_by()
    }
    latest = {
        row.employee_id: describe(row) for row in activity.select_related(
            "employee__user", "meeting", "jira_work",
        ).annotate(
            position=Window(RowNumber(), partition_by="employee_id", order_by=NEWEST_FIRST),
        ).filter(position=1)
    }
    people = [
        (member.employee, member.role, member.is_active)
        for member in project.assignments.select_related("employee__user")
    ]
    assigned = {employee.pk for employee, _, _ in people}
    people += [(row.employee, "No longer on the team", False)
               for key, row in latest.items() if key not in assigned]
    return [
        {"employee": employee, "role": role, "is_active": active,
         "counts": counts.get(employee.pk), "latest": latest.get(employee.pk)}
        for employee, role, active in sorted(people, key=lambda person: person[0].employee_id)
    ]


@transaction.atomic
def progress_figures(project):
    """Every figure on the page, read from one consistent view of the database."""
    now = timezone.localtime(timezone=SRI_LANKA)
    activity = visible_activity(project, now)
    tests = activity.filter(TEST_RUNS).aggregate(
        passed=Sum("tests_passed", default=0), failed=Sum("tests_failed", default=0),
    )
    tests["executed"] = tests["passed"] + tests["failed"]
    tests["pass_rate"] = percentage(tests["passed"], tests["executed"])
    # Two people in one meeting are two activities but still one meeting.
    meetings = activity.filter(MEETINGS).values("meeting__meeting_id", "meeting__meeting_date").distinct().count()
    team = team_activity(project, activity)
    recent = [
        describe(row) for row in activity.select_related("employee__user", "meeting", "jira_work").order_by(
            *NEWEST_FIRST,
        )[:RECENT_LIMIT]
    ]
    return {
        "tasks": task_progress(project),
        "activity": {**activity.aggregate(**ACTIVITY_COUNTS), "meetings": meetings},
        "tests": tests,
        "team": team,
        "assigned_count": sum(member["is_active"] for member in team),
        "recent": recent,
        "latest": recent[0] if recent else None,
        "has_source": project.environments.filter(environment_type__in=ACTIVITY_TYPES).exists(),
        **last_runs(project),
    }
