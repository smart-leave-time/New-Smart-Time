"""PB-11 project rules shared by views, sample data and later monitoring."""

import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Sum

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


def matching_jira_work(project, name):
    """The Jira work of this project. Its project ID and its project name must both match.

    A name alone proves nothing: a project can be renamed, and another project can use the
    old name later. Work without a project ID therefore stays unmatched.
    """
    own = JiraTaskActivity.objects.filter(project_code=project.project_id)
    key = project_name_key(name)
    names = [value for value in own.values_list("project_name", flat=True).distinct()
             if project_name_key(value) == key]
    return own.filter(project_name__in=names)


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


def mismatched_jira_warning(project):
    """Warn when Jira work has this project ID but another project name, so it was not loaded."""
    own = JiraTaskActivity.objects.filter(project_code=project.project_id)
    matched = matching_jira_work(project, project.name)
    left_out = set(own.exclude(pk__in=matched.values("pk")).values_list("task_id", flat=True))
    left_out -= set(matched.values_list("task_id", flat=True))
    left_out -= set(project.tasks.values_list("task_key", flat=True))
    if not left_out:
        return ""
    count = len(left_out)
    return (
        f"{count} Jira task{'s' if count != 1 else ''} not loaded: the project ID is "
        f"{project.project_id}, but the project name in Jira is different. Check the project name."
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
    """Create one task per new Jira task ID of this project. Returns the count.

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
