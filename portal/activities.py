"""PB-12 · Collect project activity from the sample work environments.

Meetings and Jira work are read from the PB-02 tables, which also feed the timesheet
suggestions. Commits and test runs are read from pb12_data.json. Nothing here reads or
changes a timesheet, a suggestion or a recorded hour.
"""

import json
import logging
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    MAX_TEST_COUNT, ActivityType, CalendarMeeting, CollectionRun, EmployeeProfile, EnvironmentType,
    JiraTaskActivity, MeetingResponse, Project, ProjectActivity, ProjectAssignment, RunOutcome,
    RunTrigger, WorkEnvironment, project_name_key,
)
from .projects import write_lock

SAMPLE_FILE = Path(__file__).resolve().parent / "pb12_data.json"
SRI_LANKA = ZoneInfo("Asia/Colombo")

# Z, +05:30, +0530 or +05 at the end. Python also accepts +05:90, which is not a real offset.
UTC_OFFSET = re.compile(r"(Z|[+-]\d\d(:?[0-5]\d)?)$")

NEW, DUPLICATE, INVALID, UNMATCHED, SKIPPED = "new", "duplicate", "invalid", "unmatched", "skipped"

logger = logging.getLogger(__name__)


class SampleFileError(Exception):
    """The sample file cannot be used at all, so the run fails and saves nothing."""


class LeftOut(Exception):
    """One record is not saved. args holds the group it is counted in and the reason."""


def read_sample_file():
    """Return the environment groups. One bad record is handled later, one bad file stops here."""
    try:
        groups = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))["environments"]
        if not isinstance(groups, list) or not groups:
            raise TypeError
        for group in groups:
            if not all(isinstance(group[key], str) for key in ("project", "type", "name")):
                raise TypeError
            if not isinstance(group["activities"], list):
                raise TypeError
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        raise SampleFileError("The sample activity file is missing or not readable.") from error
    return groups


class Lookups:
    """Everything needed to match records, read once for the whole run."""

    def __init__(self):
        self.projects = {project.project_id: project for project in Project.objects.all()}
        self.employees = dict(EmployeeProfile.objects.values_list("employee_id", "pk"))
        self.team = {
            (project, employee): active for project, employee, active in
            ProjectAssignment.objects.values_list("project_id", "employee_id", "is_active")
        }
        self.names = {}  # Which projects use a name today.
        for project in self.projects.values():
            self.names.setdefault(project_name_key(project.name), set()).add(project.pk)
        self.environments, self.first_of_type = {}, {}
        for environment in WorkEnvironment.objects.order_by("pk"):
            key = (environment.project_id, environment.environment_type)
            self.environments[(*key, environment.name)] = environment
            self.first_of_type.setdefault(key, environment)
        self.saved = set(
            ProjectActivity.objects.exclude(source_id="").values_list("environment_id", "source_id")
        )

    def check_team(self, project, employee_pk):
        """The shared rules: an open project and an employee who is active on its team (D-03)."""
        if project.is_read_only:
            raise LeftOut(SKIPPED, "Project is completed")
        if (project.pk, employee_pk) not in self.team:
            raise LeftOut(UNMATCHED, "Employee is not on the project team")
        if not self.team[(project.pk, employee_pk)]:
            raise LeftOut(SKIPPED, "Assignment is inactive")


def text(record, field):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise LeftOut(INVALID, f"Missing {field}")
    if "\x00" in value:  # SQLite length() stops at the first NUL.
        raise LeftOut(INVALID, f"Unreadable text in {field}")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # Half of a two-part character, such as \ud800, cannot be saved.
        raise LeftOut(INVALID, f"Unreadable text in {field}")
    return value.strip()


def event_time(record):
    value = text(record, "time")
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        raise LeftOut(INVALID, "Date or time is not valid")
    if timezone.is_naive(when):
        raise LeftOut(INVALID, "Time zone is missing")
    if not UTC_OFFSET.search(value):
        raise LeftOut(INVALID, "Date or time is not valid")
    try:
        return when.astimezone(UTC)
    except OverflowError:  # The first or last day Python can represent.
        raise LeftOut(INVALID, "Date or time is not valid")


def test_count(record, field):
    value = record.get(field)
    if type(value) is not int or value < 0:  # True and False are also ints in Python.
        raise LeftOut(INVALID, "Test counts must be whole numbers, 0 or more")
    if value > MAX_TEST_COUNT:
        raise LeftOut(INVALID, "Test counts are too large")
    return value


def file_activity(lookups, group, record, now):
    """Turn one commit or test run from the file into an unsaved activity, or raise LeftOut."""
    project = lookups.projects.get(group["project"])
    if project is None:
        raise LeftOut(UNMATCHED, "Unknown project")
    environment = lookups.environments.get((project.pk, group["type"], group["name"]))
    if environment is None:
        raise LeftOut(UNMATCHED, "Environment is not connected")
    if not isinstance(record, dict):
        raise LeftOut(INVALID, "Record is not readable")
    source_id = text(record, "id")
    if (environment.pk, source_id) in lookups.saved:
        raise LeftOut(DUPLICATE, "Already collected")

    activity = ProjectActivity(
        environment=environment, source_id=source_id, summary=text(record, "summary"),
        occurred_at=event_time(record),
    )
    if group["type"] == EnvironmentType.GITHUB:
        activity.activity_type = ActivityType.COMMIT
        # A commit without a task is fine. False, 0 or a list is a wrong value.
        activity.task_key = "" if record.get("task") in (None, "") else text(record, "task")
    elif group["type"] == EnvironmentType.TESTS:
        activity.activity_type = ActivityType.TEST_RUN
        activity.tests_passed = test_count(record, "passed")
        activity.tests_failed = test_count(record, "failed")
    else:
        # A second copy of a meeting or worklog could disagree with the PB-02 record.
        raise LeftOut(INVALID, "The file may only hold commits and test runs")
    employee = record.get("employee")
    if not isinstance(employee, str) or not employee:
        raise LeftOut(INVALID, "Missing employee")
    activity.employee_id = lookups.employees.get(employee)  # Exactly, also with its spaces.
    if activity.employee_id is None:
        raise LeftOut(UNMATCHED, "Unknown employee")
    lookups.check_team(project, activity.employee_id)
    if activity.occurred_at > now:
        raise LeftOut(SKIPPED, "Has not happened yet")
    return activity


def pb02_activity(lookups, source, now):
    """Link one PB-02 meeting or Jira record to its project, or raise LeftOut.

    Only the project ID decides. A name can be changed and then used by another project, so
    matching by name could show old work to the wrong manager. When the ID is unknown, or the
    name belongs to a different project today, the origin is unclear and nothing is linked.
    """
    if hasattr(source, "project_activity"):
        raise LeftOut(DUPLICATE, "Already collected")
    if not source.project_code:
        raise LeftOut(UNMATCHED, "Project ID is missing")
    project = lookups.projects.get(source.project_code)
    if project is None:
        raise LeftOut(UNMATCHED, "Unknown project")
    # The link keeps a copy of this name, so the database must be able to store it (BR-10).
    text({"project name": source.project_name}, "project name")
    if project.pk not in lookups.names.get(project_name_key(source.project_name), {project.pk}):
        raise LeftOut(UNMATCHED, "Project ID and name do not agree")
    meeting = isinstance(source, CalendarMeeting)
    kind = EnvironmentType.CALENDAR if meeting else EnvironmentType.JIRA
    # PB-02 does not say which board or calendar was used. The first connected one is recorded.
    environment = lookups.first_of_type.get((project.pk, kind))
    if environment is None:
        raise LeftOut(UNMATCHED, "Environment is not connected")
    lookups.check_team(project, source.employee_id)

    # The same eligibility as the PB-02 suggestions. A test compares both.
    local = now.astimezone(SRI_LANKA)
    if meeting:
        if source.response_status != MeetingResponse.ACCEPTED:
            raise LeftOut(SKIPPED, "Meeting was not accepted")
        if datetime.combine(source.meeting_date, source.end_time, SRI_LANKA) > local:
            raise LeftOut(SKIPPED, "Has not happened yet")
        return ProjectActivity(environment=environment, employee_id=source.employee_id,
                               activity_type=ActivityType.MEETING, meeting=source,
                               source_project_name=source.project_name)
    if not source.logged_hours and not source.has_activity:
        raise LeftOut(SKIPPED, "No work was recorded")
    if source.activity_date > local.date():
        raise LeftOut(SKIPPED, "Has not happened yet")
    return ProjectActivity(environment=environment, employee_id=source.employee_id,
                           activity_type=ActivityType.JIRA, jira_work=source,
                           source_project_name=source.project_name)


def pb02_records(project):
    """All PB-02 records, or only those that came from the project or are linked to it."""
    for model in (CalendarMeeting, JiraTaskActivity):
        rows = model.objects.select_related("project_activity").order_by("pk")
        if project:
            rows = rows.filter(
                Q(project_code=project.project_id) | Q(project_activity__environment__project=project)
            )
        yield from rows


def save_new_activity(project, groups, now):
    """Check every record and save the new ones. Returns a count for each (group, reason)."""
    lookups = Lookups()
    records = [
        (file_activity, (group, record)) for group in groups
        if project is None or group["project"] == project.project_id
        for record in group["activities"]
    ] + [(pb02_activity, (source,)) for source in pb02_records(project)]

    results = Counter()
    for build, arguments in records:
        try:
            activity = build(lookups, *arguments, now)
            activity.save()
        except LeftOut as record:
            results[record.args] += 1
        except ValidationError as error:  # For example an ID that is longer than the field.
            results[(INVALID, " ".join(error.messages))] += 1
        else:
            if activity.source_id:
                lookups.saved.add((activity.environment_id, activity.source_id))
            results[(NEW, "Collected")] += 1
    return results


def failure_text(error):
    if isinstance(error, SampleFileError):
        return str(error)
    if isinstance(error, DatabaseError) and "locked" in str(error).lower():
        return "The database was busy. Nothing was saved."
    return f"Unexpected error ({type(error).__name__}). Nothing was saved."


def collect_activities(project=None, trigger=RunTrigger.COMMAND, started_by=None, now=None):
    """Collect one project, or every project. Saves and returns a CollectionRun.

    All new activity and the run are saved together or not at all. The write lock comes
    first, so a second run waits, then finds everything already collected. A failed run
    is recorded separately, after the rollback, and the error is raised again.
    """
    if trigger == RunTrigger.MANAGER:
        check_manager(project, started_by)
    run = CollectionRun(
        started_at=timezone.now(), trigger=trigger, started_by=started_by, project=project,
    )
    try:
        groups = read_sample_file()
        with transaction.atomic():
            write_lock()
            if project:
                project = Project.objects.get(pk=project.pk)  # Recheck the saved name and status.
            if trigger == RunTrigger.MANAGER:
                # Access can change while the sample is read or the writer waits.
                check_manager(project, started_by)
                if project.is_read_only:
                    raise PermissionDenied("Completed projects are read-only.")
            results = save_new_activity(project, groups, now or run.started_at)
            for (group, _), count in results.items():
                setattr(run, f"{group}_count", getattr(run, f"{group}_count") + count)
            run.read_count = results.total()
            run.outcome = RunOutcome.SUCCESS
            run.finished_at = timezone.now()
            run.save()
    except PermissionDenied:
        raise
    except Exception as error:
        record_failure(run, error)
        raise
    run.reasons = results
    return run


def check_manager(project, user):
    """The pages check this too. The service must not depend on its caller for it."""
    if project is None or user is None or not Project.objects.filter(
        pk=project.pk, manager__user=user, manager__user__is_active=True,
    ).exists():
        raise PermissionDenied("Only the active manager of the project can start this collection.")


def record_failure(run, error):
    failed = CollectionRun(
        started_at=run.started_at, finished_at=timezone.now(), trigger=run.trigger,
        started_by=run.started_by, project=run.project, outcome=RunOutcome.FAILED,
        message=failure_text(error),
    )
    logger.warning("PB-12 collection failed (%s, %s, %s): %s", run.trigger,
                   run.project.project_id if run.project_id else "all projects",
                   run.started_at.isoformat(), failed.message)
    try:
        with transaction.atomic():
            failed.save()
    except (DatabaseError, ValidationError):
        # A busy database can also refuse this row. The log line above still remains.
        logger.warning("PB-12 could not record the failed collection started at %s.", run.started_at.isoformat())


def last_runs(project):
    """The last successful run that covered the project, and a later failed run if there is one."""
    # A project may be created while the file is read. A successful run holds
    # SQLite's write lock from before it reads projects until after finished_at.
    runs = CollectionRun.objects.filter(
        Q(project=project) | Q(project=None), finished_at__gte=project.created_at,
    ).order_by("-finished_at", "-pk")
    if project.is_read_only:
        # Runs after completion skip the project, so they are not its last collection.
        runs = runs.filter(finished_at__lte=project.updated_at)
    success = runs.filter(outcome=RunOutcome.SUCCESS).first()
    latest = runs.first()
    failed = latest if latest and latest.outcome == RunOutcome.FAILED else None
    return {"last_success": success, "last_failure": failed}
