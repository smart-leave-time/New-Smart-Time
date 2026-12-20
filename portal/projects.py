"""PB-11 project rules shared by views, sample data and later monitoring."""

import json
import re
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Q, Sum

from .models import (
    READ_ONLY_PROJECT, EmployeeWorkingHours, JiraTaskActivity, Project,
    ProjectAssignment, ProjectStatus, ProjectTask, TaskSource, TaskStatus, project_name_key,
)

PROJECT_BUSY = "Nothing was saved because the database is busy. Please try again."


def write_lock():
    """Make this transaction SQLite's writer before it reads anything (reassessment N01).

    A SQLite transaction that reads first and writes later cannot wait for another
    writer: it fails at once with "database is locked". A write as the first statement
    waits for the busy timeout instead. The UPDATE matches no rows and changes nothing.
    Call it first inside transaction.atomic().
    """
    if connection.vendor == "sqlite" and connection.in_atomic_block:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE portal_project SET id = id WHERE 0")


def pb02_sample():
    return json.loads(Path(__file__).with_name("pb02_data.json").read_text(encoding="utf-8"))


def matching_jira_work(project, name):
    """PB11 still matches names, but a reused name must not transfer Jira tasks."""
    key = project_name_key(name)
    names = [value for value in JiraTaskActivity.objects.values_list("project_name", flat=True).distinct()
             if project_name_key(value) == key]
    records = JiraTaskActivity.objects.filter(project_name__in=names)
    own = records.filter(project_code=project.project_id)
    missing_id = Q(project_code=None) | Q(project_code="")
    if not records.filter(missing_id).exists():
        return own

    # Before the loader runs, a demo row may have no ID. A name used by another
    # project in the sample or in saved work is unsafe even after a staff transfer.
    try:
        sample_ids = pb02_sample()["project_ids"]
        if any(project_name_key(n) == key and code != project.project_id for n, code in sample_ids.items()):
            return own
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return own
    if records.exclude(missing_id | Q(project_code=project.project_id)).exists():
        return own
    # With no source ID, a collected link or a previous team under another
    # manager makes a name-only match unsafe. Require an explicit correction.
    other_teams = ProjectAssignment.objects.exclude(project__manager_id=project.manager_id)
    legacy = records.filter(
        missing_id, employee__manager_id=project.manager_id, project_activity=None,
    ).exclude(employee_id__in=other_teams.values("employee_id"))
    return own | legacy


def renamed_activity_warning(project, old_name):
    """Warn when a rename stops Load Jira tasks from finding the recorded activity (N07)."""
    if project_name_key(old_name) == project_name_key(project.name):
        return ""
    if not matching_jira_work(project, old_name).exists():
        return ""
    return (
        f"Load Jira tasks finds tasks by project name. Activity recorded for "
        f"\u201c{old_name}\u201d no longer matches \u201c{project.name}\u201d, so Load Jira tasks "
        f"will not find it. The progress page uses the project ID instead."
    )


def next_project_id():
    numbers = [
        int(match.group(1))
        for code in Project.objects.values_list("project_id", flat=True)
        if (match := re.fullmatch(r"PR(\d+)", code))
    ]
    number = max(numbers, default=0) + 1
    if number >= 10**14:  # A custom PR + 14 digits can exhaust the 16-character format.
        used = set(numbers)
        number = next(i for i in range(1, len(used) + 2) if i not in used)
    return f"PR{number:03d}"


def capacity_status(employee):
    """Planned hours on active assignments of open projects against the weekly schedule."""
    planned = ProjectAssignment.objects.filter(employee=employee, is_active=True).exclude(
        project__status=ProjectStatus.COMPLETED,
    ).aggregate(total=Sum("planned_hours"))["total"] or Decimal("0.00")
    hours = list(EmployeeWorkingHours.objects.filter(employee=employee).values_list(
        "working_hours", flat=True,
    ))
    # A missing schedule is unknown capacity, not zero capacity.
    capacity = sum(hours, Decimal("0.00")) if hours else None
    return {
        "planned": planned,
        "capacity": capacity,
        "over": capacity is not None and planned > capacity,
    }


def capacity_warning(employee, status=None):
    status = status or capacity_status(employee)
    code = employee.employee_id
    if status["capacity"] is None:
        return f"{code} has no working schedule, so capacity could not be checked."
    if status["over"]:
        return (
            f"{code} is now planned for {status['planned']:.2f} h per week across active projects, "
            f"above the weekly capacity of {status['capacity']:.2f} h. "
            f"That is {status['planned'] - status['capacity']:.2f} h over capacity."
        )
    return ""


def save_assignment(project, values):
    """Add a team member or update the existing assignment. Returns (assignment, created)."""
    assignment = project.assignments.filter(employee=values["employee"]).first()
    created = assignment is None
    if created:
        assignment = ProjectAssignment(project=project, employee=values["employee"])
    assignment.role = values["role"]
    assignment.planned_hours = values["planned_hours"]
    assignment.is_active = values["is_active"]
    assignment.save()
    return assignment, created


@transaction.atomic
def load_jira_tasks(project):
    """Create one task per new Jira task ID with this project's name. Returns the count.

    The task goes to the employee of its latest activity if they are active on the team.
    Otherwise it is saved without an assignee, so the manager can see it.
    """
    write_lock()
    project = Project.objects.get(pk=project.pk)  # Recheck the saved status.
    if project.is_read_only:
        raise ValidationError(READ_ONLY_PROJECT)

    team = set(project.assignments.filter(is_active=True).values_list("employee_id", flat=True))
    existing = set(project.tasks.values_list("task_key", flat=True))
    grouped = {}
    for activity in matching_jira_work(project, project.name).order_by("activity_date", "pk"):
        grouped.setdefault(activity.task_id, []).append(activity)

    created = 0
    for key, activities in sorted(grouped.items()):
        if key in existing:
            continue  # Never duplicate or overwrite a task the manager already has.
        latest = activities[-1]
        worked = any(a.has_activity or (a.logged_hours or 0) > 0 for a in activities)
        ProjectTask.objects.create(
            project=project, task_key=key, title=latest.task_title,
            status=TaskStatus.IN_PROGRESS if worked else TaskStatus.TO_DO,
            source=TaskSource.JIRA,
            assignee_id=latest.employee_id if latest.employee_id in team else None,
        )
        created += 1
    return created
