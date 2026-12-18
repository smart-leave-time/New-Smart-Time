"""PB-11 project rules shared by views, sample data and later monitoring."""

import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from .models import (
    READ_ONLY_PROJECT, EmployeeWorkingHours, JiraTaskActivity, Project, ProjectAssignment,
    ProjectStatus, ProjectTask, TaskSource, TaskStatus, project_name_key,
)


def next_project_id():
    numbers = [
        int(match.group(1))
        for code in Project.objects.values_list("project_id", flat=True)
        if (match := re.fullmatch(r"PR(\d+)", code))
    ]
    return f"PR{max(numbers, default=0) + 1:03d}"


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
    """Create one task per new Jira task ID with this project's name. Returns the count."""
    project = Project.objects.get(pk=project.pk)  # Recheck the saved status.
    if project.is_read_only:
        raise ValidationError(READ_ONLY_PROJECT)

    team = set(project.assignments.values_list("employee_id", flat=True))
    existing = set(project.tasks.values_list("task_key", flat=True))
    # Match names the same way as project uniqueness. SQLite iexact folds ASCII only.
    key = project_name_key(project.name)
    names = [
        name for name in JiraTaskActivity.objects.values_list("project_name", flat=True).distinct()
        if project_name_key(name) == key
    ]
    grouped = {}
    for activity in JiraTaskActivity.objects.filter(project_name__in=names).order_by(
        "activity_date", "pk",
    ):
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
