import logging
from datetime import date, timedelta
from decimal import Decimal
from functools import wraps
from random import uniform
from time import sleep
from uuid import UUID, uuid4

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, IntegrityError, OperationalError, ProgrammingError, transaction
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .activities import SampleFileError, collect_activities, failure_text
from .entries import (
    correct_manual, correction_version, returned_editable, save_entry, source_version,
)
from .forms import (
    AssignmentForm, EntryForm, EnvironmentForm, LeaveDatesForm, LeaveDecisionForm, ManualEntryForm, ProjectForm, SignInForm,
    TaskForm, ReviewDecisionForm, WeekSelectionForm, portal_role,
)
from . import leave as leave_requests
from . import leave_approval
from .leave_calendar import leave_lines, team_week
from .leave_check import balance_summary, days_text, result_details
from .leave_dates import Reading, answer, interpret
from .leave_warnings import leave_warnings
from .models import (
    READ_ONLY_PROJECT, SRI_LANKA, LeaveDecision, LeaveDuration, LeaveHalf, LeaveRequest, LeaveStatus, Project, ProjectAssignment, ProjectTask,
    RunTrigger, TaskStatus,
    Timesheet, TimesheetStatus, WorkEnvironment,
)
from .permissions import managed_project, visible_projects, visible_timesheets
from .progress import progress_figures
from .projects import (
    PROJECT_BUSY, capacity_status, capacity_warning, load_jira_tasks, next_project_id,
    renamed_activity_warning, save_assignment, write_lock,
)
from .submission import (
    SEND_BUSY, SEND_FAILED, SEND_UNCERTAIN, SubmissionUncertain,
    latest_submission, locked_message, review_version, send_problems,
    send_week, submission_review,
)
from .suggestions import refresh_suggestions, week_summary
from .reviews import REVIEW_FAILED, decide_submission, review_history, review_problems

logger = logging.getLogger(__name__)


@never_cache
@require_http_methods(["GET", "POST"])
def sign_in(request):
    if request.user.is_authenticated:
        role = portal_role(request.user)
        if role:
            return redirect(f"portal:{role}")

    data = request.POST if request.method == "POST" else None
    form = SignInForm(request, data=data, label_suffix="")
    if form.is_valid():
        login(request, form.get_user())
        return redirect(f"portal:{form.role}")
    if form.is_bound:
        # Both inputs share one error so the message never identifies a valid ID.
        for field in form.fields.values():
            field.widget.attrs.update({
                "aria-invalid": "true",
                "aria-describedby": "sign-in-error",
            })
    return render(request, "portal/sign_in.html", {"form": form})


def workspace_identity(user):
    """Show the signed-in viewer in the header, even on a direct report's sheet."""
    role = portal_role(user)
    if role == "employee":
        code = user.employeeprofile.employee_id
    elif role == "manager":
        code = user.managerprofile.manager_id
    else:
        return {}
    return {
        "role": role,
        "code": code,
        "name": user.get_full_name() or user.get_username(),
    }


def role_required(*roles):
    """Signed-out users go to sign-in. Every other role gets the PB-01 403 response."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if portal_role(request.user) not in roles:
                return HttpResponseForbidden("Access denied.", content_type="text/plain")
            return view(request, *args, **kwargs)
        return never_cache(login_required(login_url="portal:sign_in", redirect_field_name=None)(wrapped))
    return decorator


def week_denied(request):
    # A missing reference and another employee's reference get the same response.
    return render(request, "portal/access_denied.html", workspace_identity(request.user), status=403)


# SQLite lets one request write at a time. While another request writes, a save can fail with
# "database is locked". Nothing was saved then, so the page tries the whole save again.
DATABASE_ATTEMPTS = 6


def is_locked(error):
    return isinstance(error, OperationalError) and "locked" in str(error).lower()


def wait_to_retry(attempt):
    """A short random wait that grows, so two requests do not keep meeting each other."""
    sleep(uniform(0.025, 0.075) * (attempt + 1))


def problem_text(error, otherwise):
    """The portal's own rules explain themselves. Database details are never shown."""
    return " ".join(error.messages) if isinstance(error, ValidationError) else otherwise


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_safe
def dashboard(request, role):
    # Recheck on every visit, including direct links and role changes.
    if portal_role(request.user) != role:
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    # The table needs all visible rows. Reuse that one query for every summary.
    sheets = visible_timesheets(request.user).select_related("employee__user").order_by(
        "-week_start", "timesheet_id"
    )
    for sheet in sheets:
        sheet.week_end = sheet.week_start + timedelta(days=6)

    summary = {}
    if role == "employee":
        summary["pending_count"] = sum(s.status == TimesheetStatus.PENDING for s in sheets)
        summary["draft_count"] = sum(s.status == TimesheetStatus.DRAFT for s in sheets)
    else:
        summary["employee_count"] = len({s.employee_id for s in sheets})

    approved = Timesheet.objects.filter(status=TimesheetStatus.APPROVED)
    if role == "employee":
        approved = approved.filter(employee=request.user.employeeprofile)
    else:
        approved = approved.filter(employee__manager=request.user.managerprofile)

    return render(request, "portal/dashboard.html", {
        "summary": summary,
        "timesheets": sheets,
        "record_count": len(sheets),
        "total_hours": sum((sheet.total_hours for sheet in sheets), Decimal("0.00")),
        "approved_hours": sum(approved.values_list("total_hours", flat=True), Decimal("0.00")),
        "waiting_leave": leave_approval.team_leave(request.user).filter(status=LeaveStatus.PENDING_APPROVAL).count(),
        **workspace_identity(request.user),
    })


@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_safe
def timesheet_detail(request, timesheet_id):
    # A missing reference and a forbidden reference get the same response.
    sheet = visible_timesheets(request.user).select_related("employee__user").filter(
        timesheet_id=timesheet_id
    ).first()
    if sheet is None:
        # Keep the role menu and Sign out (health check L1), but never the viewer's
        # name or code, so missing and forbidden references still look the same.
        return render(request, "portal/access_denied.html", {"role": portal_role(request.user)}, status=403)

    return timesheet_page(request, sheet)


def timesheet_page(request, sheet, decision_form=None):
    event = latest_submission(sheet)
    problems = review_problems(sheet, event) if sheet.status == TimesheetStatus.PENDING else []
    return render(request, "portal/timesheet_detail.html", {
        **workspace_identity(request.user),
        **week_summary(sheet),
        "sheet": sheet,
        "week_start": sheet.week_start,
        "week_end": sheet.week_start + timedelta(days=6),
        "submission": event,
        "history": review_history(sheet),
        "review_problems": problems,
        "review_warnings": submission_review(sheet)["warnings"],
        "decision_form": decision_form or (
            ReviewDecisionForm(initial={"submission_id": event.pk})
            if portal_role(request.user) == "manager" and event and not problems else None),
    })


@role_required("manager")
@require_POST
def review_timesheet(request, reference):
    form = ReviewDecisionForm(request.POST)
    if not form.is_valid():
        sheet = visible_timesheets(request.user).select_related("employee__user").filter(
            timesheet_id=reference,
        ).first()
        return timesheet_page(request, sheet, form) if sheet else week_denied(request)
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            review = decide_submission(
                request.user, reference, form.cleaned_data["submission_id"],
                form.cleaned_data["decision"], form.cleaned_data["reason"],
            )
        except PermissionDenied:
            return week_denied(request)
        except ProgrammingError:
            raise
        except (ValidationError, DatabaseError) as error:
            if is_locked(error) and attempt + 1 < DATABASE_ATTEMPTS:
                wait_to_retry(attempt)
                continue
            messages.error(request, problem_text(error, REVIEW_FAILED))
        else:
            messages.success(request, f"{reference}: {review.get_decision_display()}.")
        return redirect("portal:manager")


def week_link(monday):
    return reverse("portal:my_timesheet", query={"date": monday.isoformat()})


WEEK_BUSY = "The database is busy. Please try Load Week again."
WEEK_REFERENCE_FAILED = (
    "A new timesheet reference could not be created. Nothing was saved. Please try Load Week again."
)


class WeekNotLoaded(Exception):
    """The limited retries ran out. Nothing was saved and the employee can try again."""


def new_timesheet_reference():
    return "TS" + uuid4().hex[:16].upper()


def load_employee_week(user, monday):
    """Return the employee's sheet for the week, creating a draft when there is none.

    Two different problems can stop a new draft (D02). Another request may create the
    same week first: use that sheet. Or the generated reference may already belong to
    another week: try again with a fresh reference. Both are retried a limited number
    of times, then WeekNotLoaded is raised instead of a server error.
    """
    sheets = visible_timesheets(user)
    for attempt in range(DATABASE_ATTEMPTS):
        reference = new_timesheet_reference()
        try:
            try:
                # get_or_create wraps the insert in a transaction. The existing
                # employee/week constraint decides which concurrent insert wins.
                sheet, _ = sheets.get_or_create(
                    employee=user.employeeprofile,
                    week_start=monday,
                    defaults={
                        "timesheet_id": reference,
                        "total_hours": Decimal("0.00"),
                        "status": TimesheetStatus.DRAFT,
                    },
                )
            except (ValidationError, IntegrityError):
                # PB-01's full_clean can see a concurrent insert before SQLite does.
                sheet = sheets.filter(week_start=monday).first()
                if sheet is None:
                    # References are unique across all employees, so check every sheet.
                    if not Timesheet.objects.filter(timesheet_id=reference).exists():
                        raise
                    continue  # Another week owns this reference. Nothing was saved.
            if sheet.status == TimesheetStatus.DRAFT:
                refresh_suggestions(sheet)
            return sheet
        except OperationalError as error:
            if not is_locked(error):
                raise
            if attempt == DATABASE_ATTEMPTS - 1:
                raise WeekNotLoaded(WEEK_BUSY)
            wait_to_retry(attempt)
    raise WeekNotLoaded(WEEK_REFERENCE_FAILED)


@role_required("employee")
@require_http_methods(["GET", "POST"])
def my_timesheet(request):
    today = timezone.localdate(timezone=SRI_LANKA)
    data = request.POST if request.method == "POST" else request.GET
    if request.method == "GET" and "date" not in data:
        data = {"date": today.isoformat()}
    form = WeekSelectionForm(data)
    return week_page(request, form, load=request.method == "POST")


def form_save_id(query):
    """Keep one save ID per Add work link, so Back cannot save twice (TC-13)."""
    try:
        return UUID(query.get("add", ""))
    except ValueError:
        return uuid4()


def draft_context(sheet, query, entry_form, edit_id):
    context = week_summary(sheet)
    context["new_save_id"] = uuid4()
    selected_row = str(edit_id or query.get("edit", ""))
    if isinstance(entry_form, ManualEntryForm) or (entry_form is None and "add" in query):
        context["entry_form"] = entry_form or ManualEntryForm(sheet, initial={"save_id": form_save_id(query)})
        selected_row = ""
    for day in context["days"]:
        for row in day["reviewed"]:
            row.version = source_version(row)
        for row in day["rows"]:
            row.version = source_version(row)
            if str(row.pk) == selected_row:
                context["editing"] = row
                context["entry_form"] = entry_form or EntryForm(sheet, initial={
                    "hours": row.suggested_hours, "project_name": row.project_name,
                })
    return context


def week_page(request, form, *, load=False, entry_form=None, edit_id=None):
    user = request.user
    context = {**workspace_identity(user), "form": form}
    if form.is_valid():
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
        if load:
            try:
                load_employee_week(user, monday)
            except WeekNotLoaded as problem:
                form.add_error(None, str(problem))
            else:
                return redirect(week_link(monday))
        else:
            sheet = context["sheet"] = visible_timesheets(user).filter(week_start=monday).first()
            if sheet and (sheet.status == TimesheetStatus.DRAFT or returned_editable(sheet)):
                context["editable"] = True
                context["correction_token"] = correction_version(sheet) if sheet.status == TimesheetStatus.REJECTED else None
                context.update(draft_context(sheet, request.GET, entry_form, edit_id))
                # PB-04: offer Send only when it is possible. Otherwise say why not.
                context["send_problems"] = send_problems(context["calculated_total"], sheet.total_hours)
                if entry_form is not None:
                    context["week_path"] = reverse("portal:my_timesheet")
            elif sheet:
                context["submission"] = latest_submission(sheet)

            if sheet:
                context["history"] = review_history(sheet)

        if "leave_lines" not in context:  # PB-10: also for a locked week or a week without a timesheet.
            context["leave_lines"] = leave_lines(user.employeeprofile, monday, sunday)
        context.update(week_start=monday, week_end=sunday)
        if (monday - date.min).days >= 7:
            context["previous_week"] = monday - timedelta(days=7)
        if (date.max - sunday).days >= 7:
            context["next_week"] = monday + timedelta(days=7)
    return render(request, "portal/my_timesheet.html", context)


@role_required("employee")
@require_POST
def record_work(request, reference, row_id=None):
    """Save one decision on a suggestion, or one manual entry when there is no row ID."""
    if row_id is not None and row_id > 2**63 - 1:
        return week_denied(request)  # SQLite cannot store a number this large.
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            sheet, result = save_entry(request.user, reference, row_id, request.POST)
        except PermissionDenied:
            return week_denied(request)
        except OperationalError as error:
            if not is_locked(error):
                raise
            if attempt == DATABASE_ATTEMPTS - 1:
                return HttpResponse(
                    "Could not save. The database is busy. Go back and retry the same form.",
                    status=503, content_type="text/plain",
                )
            wait_to_retry(attempt)
            continue
        except (ValidationError, IntegrityError) as error:
            # The transaction has rolled back.
            sheet = visible_timesheets(request.user).filter(timesheet_id=reference).first()
            if not sheet:
                return week_denied(request)
            messages.error(request, problem_text(error, "Could not save. Reload the week and try again."))
        else:
            if isinstance(result, EntryForm):
                week = WeekSelectionForm({"date": sheet.week_start})
                return week_page(request, week, entry_form=result, edit_id=row_id)
            messages.success(request, result)
        break
    return redirect(week_link(sheet.week_start))


@role_required("employee")
@require_http_methods(["GET", "POST"])
def correct_manual_entry(request, reference, entry_id):
    if entry_id > 2**63 - 1:
        return week_denied(request)
    sheet = visible_timesheets(request.user).filter(timesheet_id=reference).first()
    if sheet is None or not returned_editable(sheet):
        return week_denied(request)
    entry = sheet.manual_entries.filter(pk=entry_id).first()
    if entry is None:
        return week_denied(request)
    form = ManualEntryForm(sheet, initial={
        "activity_date": entry.activity_date, "project_name": entry.project_name,
        "hours": entry.hours, "save_id": entry.save_id,
    })
    if request.method == "POST":
        for attempt in range(DATABASE_ATTEMPTS):
            try:
                sheet, result = correct_manual(request.user, reference, entry_id, request.POST)
            except PermissionDenied:
                return week_denied(request)
            except ProgrammingError:
                raise
            except (ValidationError, DatabaseError) as error:
                if is_locked(error) and attempt + 1 < DATABASE_ATTEMPTS:
                    wait_to_retry(attempt)
                    continue
                messages.error(request, problem_text(error, "Could not save the correction. Reload the week and try again."))
                return redirect(week_link(sheet.week_start))
            if isinstance(result, ManualEntryForm):
                form = result
                break
            messages.success(request, result)
            return redirect(week_link(sheet.week_start))
    return render(request, "portal/correct_manual.html", {
        **workspace_identity(request.user), "sheet": sheet, "entry": entry, "form": form,
        "correction_token": correction_version(sheet), "week_url": week_link(sheet.week_start),
    })


# PB-11 · Project setup

PROJECT_DENIED = (
    "This project is unavailable to your account. "
    "Return to your dashboard to see the projects you can open."
)
PROJECT_NOT_SAVED = "Could not save. Reload the project and try again."


def project_denied(request):
    return render(request, "portal/access_denied.html", {
        **workspace_identity(request.user), "denied_message": PROJECT_DENIED,
    }, status=403)


def detail_redirect(project, anchor=""):
    return redirect(reverse("portal:project_detail", args=[project.project_id]) + anchor)


@role_required("manager")
@require_safe
def project_list(request):
    projects = visible_projects(request.user).annotate(
        team_size=Count("assignments", filter=Q(assignments__is_active=True), distinct=True),
        task_count=Count("tasks", distinct=True),
    ).order_by("project_id")
    return render(request, "portal/projects.html", {
        **workspace_identity(request.user), "projects": projects,
    })


@role_required("manager")
@require_http_methods(["GET", "POST"])
def project_create(request):
    project = Project(manager=request.user.managerprofile)
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        requested_id = form.cleaned_data["project_id"]
        for attempt in range(3):
            try:
                with transaction.atomic():
                    write_lock()
                    if requested_id and Project.objects.filter(project_id__iexact=requested_id).exists():
                        form.add_error("project_id", "This project ID is already in use.")
                        break
                    project.project_id = requested_id or next_project_id()
                    project.save()
            except OperationalError as error:
                # N01: the database stayed busy. The transaction rolled back.
                logger.warning("PB-11 project not created: %s", error)
                form.add_error(None, PROJECT_BUSY)
                break
            except (ValidationError, IntegrityError) as error:
                # Another request can take the same ID or name between reading and saving.
                id_taken = isinstance(error, IntegrityError) or "project_id" in getattr(
                    error, "error_dict", {},
                )
                if id_taken and not requested_id and attempt < 2:
                    continue
                form.add_error(None, problem_text(error, "Could not save. Please try again."))
                break
            messages.success(request, f"Project {project.project_id} created.")
            return detail_redirect(project)
    return render(request, "portal/project_form.html", {
        **workspace_identity(request.user), "form": form,
    })


@role_required("manager")
@require_http_methods(["GET", "POST"])
def project_edit(request, project_id):
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    if project.is_read_only:
        messages.error(request, READ_ONLY_PROJECT)
        return detail_redirect(project)
    old_name = project.name
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                write_lock()
                form.save()
        except OperationalError as error:
            # N01: keep the manager's input on the page. Nothing was saved.
            logger.warning("PB-11 project %s not saved: %s", project.project_id, error)
            form.add_error(None, PROJECT_BUSY)
        except (ValidationError, IntegrityError) as error:
            # The project can be completed or renamed by another request after the form check.
            messages.error(request, problem_text(error, PROJECT_NOT_SAVED))
            return detail_redirect(project)
        else:
            messages.success(request, "Project details saved.")
            warning = renamed_activity_warning(project, old_name)
            if warning:
                messages.warning(request, warning)
            return detail_redirect(project)
    return render(request, "portal/project_form.html", {
        **workspace_identity(request.user), "form": form, "project": project,
    })


def project_page(request, project, bound=None, status=200):
    team = list(project.assignments.select_related("employee__user").order_by("employee__employee_id"))
    for member in team:
        member.load = capacity_status(member.employee)
    tasks = list(project.tasks.select_related("assignee__user").order_by("task_key"))
    context = {
        **workspace_identity(request.user),
        "project": project,
        "environments": project.environments.order_by("environment_type", "name"),
        "team": team,
        "tasks": tasks,
        "task_counts": [
            (label, sum(task.status == value for task in tasks)) for value, label in TaskStatus.choices
        ],
    }
    if not project.is_read_only:
        context.update({
            "environment_form": EnvironmentForm(instance=WorkEnvironment(project=project)),
            "member_form": AssignmentForm(project),
            "task_form": TaskForm(instance=ProjectTask(project=project)),
        })
        context.update(bound or {})
    return render(request, "portal/project_detail.html", context, status=status)


@role_required("manager")
@require_safe
def project_detail(request, project_id):
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    return project_page(request, project)


@role_required("manager")
@require_POST
def project_add(request, project_id, section):
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    if project.is_read_only:
        messages.error(request, READ_ONLY_PROJECT)
        return detail_redirect(project)

    if section == "environment":
        form = EnvironmentForm(request.POST, instance=WorkEnvironment(project=project))
    elif section == "member":
        form = AssignmentForm(project, request.POST)
    else:
        form = TaskForm(request.POST, instance=ProjectTask(project=project))
    if not form.is_valid():
        return project_page(request, project, {f"{section}_form": form, "open_form": section})

    try:
        with transaction.atomic():
            write_lock()
            if section == "member":
                assignment, created = save_assignment(project, form.cleaned_data)
            else:
                form.save()
    except OperationalError as error:
        # N01: show the same form again with the manager's input. Nothing was saved.
        logger.warning("PB-11 %s not added to %s: %s", section, project.project_id, error)
        form.add_error(None, PROJECT_BUSY)
        return project_page(request, project, {f"{section}_form": form, "open_form": section})
    except (ValidationError, IntegrityError) as error:
        # The project can be completed by another request between the check and the save.
        messages.error(request, problem_text(error, PROJECT_NOT_SAVED))
        return detail_redirect(project)

    # D05: the redirect scrolls to the section, so its feedback is shown inside that
    # section. The extra tag names the section (see portal/messages.html).
    if section == "environment":
        messages.success(request, "Work environment added.", extra_tags="environments")
        return detail_redirect(project, "#environments")
    if section == "task":
        messages.success(request, "Task added.", extra_tags="tasks")
        return detail_redirect(project, "#tasks")
    code = assignment.employee.employee_id
    messages.success(request, f"{code} added to the team." if created else f"{code}'s assignment updated.",
                     extra_tags="team")
    warning = capacity_warning(assignment.employee)
    if warning:
        # The assignment is saved. The warning only informs the manager.
        messages.warning(request, warning, extra_tags="team")
    return detail_redirect(project, "#team")


@role_required("manager")
@require_POST
def project_load_jira(request, project_id):
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    if project.is_read_only:
        messages.error(request, READ_ONLY_PROJECT)
        return detail_redirect(project)
    try:
        created = load_jira_tasks(project)
    except OperationalError as error:
        logger.warning("PB-11 Jira tasks not loaded for %s: %s", project.project_id, error)
        messages.error(request, PROJECT_BUSY, extra_tags="tasks")
    except (ValidationError, IntegrityError) as error:
        messages.error(request, problem_text(
            error, "Could not load Jira tasks. Reload the project and try again.",
        ))
    else:
        if created:
            messages.success(request, f"{created} Jira task{'s' if created != 1 else ''} loaded.",
                             extra_tags="tasks")
        else:
            messages.info(request, f"No new Jira tasks found for {project.name}.", extra_tags="tasks")
    return detail_redirect(project, "#tasks")


@role_required("employee")
@require_safe
def my_projects(request):
    me = request.user.employeeprofile
    projects = visible_projects(request.user).select_related("manager__user").prefetch_related(
        Prefetch("assignments", queryset=ProjectAssignment.objects.filter(employee=me), to_attr="mine"),
        Prefetch("environments", queryset=WorkEnvironment.objects.order_by("environment_type", "name"),
                 to_attr="links"),
        Prefetch("tasks", queryset=ProjectTask.objects.filter(assignee=me).order_by("task_key"),
                 to_attr="my_tasks"),
    ).order_by("project_id")
    return render(request, "portal/my_projects.html", {
        **workspace_identity(request.user), "projects": projects,
    })


# PB-12 · Project progress

def progress_redirect(project):
    return redirect("portal:project_progress", project_id=project.project_id)


def collection_message(run):
    """Counts only. The reasons and records of other teams are never shown on the page."""
    text = f"{run.new_count} new activit{'y' if run.new_count == 1 else 'ies'} collected."
    if not run.new_count:
        text = "No new activity found."
    if run.duplicate_count:
        text += f" {run.duplicate_count} already collected."
    left_out = [f"{count} {label}" for count, label in (
        (run.invalid_count, "invalid"), (run.unmatched_count, "unmatched"), (run.skipped_count, "skipped"),
    ) if count]
    return text + (f" Left out: {', '.join(left_out)}." if left_out else "")


@role_required("manager")
@require_safe
def project_progress(request, project_id):
    """Viewing only reads. Collection runs on the schedule or through project_collect."""
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    return render(request, "portal/project_progress.html", {
        **workspace_identity(request.user), "project": project, **progress_figures(project),
    })


@role_required("manager")
@require_POST
def project_collect(request, project_id):
    project = managed_project(request.user, project_id)
    if project is None:
        return project_denied(request)
    if project.is_read_only:
        messages.error(request, READ_ONLY_PROJECT)
        return progress_redirect(project)
    try:
        run = collect_activities(project, RunTrigger.MANAGER, request.user)
    except PermissionDenied:
        # While this request waited, the project was completed or is no longer the manager's own.
        project = managed_project(request.user, project_id)
        if project is None or not project.is_read_only:
            return project_denied(request)
        messages.error(request, READ_ONLY_PROJECT)
    except (SampleFileError, DatabaseError, ValidationError) as error:
        # A persistent lock can prevent even the separate failure record.
        messages.error(request, f"Activity was not collected. {failure_text(error)}")
    except Exception:
        logger.exception("Unexpected collection failure for %s", project.project_id)
        messages.error(request, "Activity was not collected. Please try again or contact the administrator.")
    else:
        messages.add_message(request, messages.SUCCESS if run.new_count else messages.INFO,
                             collection_message(run))
    return progress_redirect(project)


# PB-04 · Send a week for review

@role_required("employee")
@require_http_methods(["GET", "POST"])
def send_for_review(request, reference):
    """GET shows what will be sent and any warnings. POST sends it, once."""
    review_path = reverse("portal:send_week", args=[reference])
    if request.method == "POST":
        for attempt in range(DATABASE_ATTEMPTS):
            try:
                sheet, outcome, message = send_week(request.user, reference, request.POST.get("version", ""))
            except PermissionDenied:
                return week_denied(request)
            except ProgrammingError:
                raise
            except SubmissionUncertain as error:
                logger.warning("PB04 commit outcome unknown. Check the saved week before retrying.")
                messages.warning(request, SEND_UNCERTAIN)
                return redirect(week_link(error.week_start))
            except (ValidationError, DatabaseError) as error:
                locked = is_locked(error)
                if locked and attempt + 1 < DATABASE_ATTEMPTS:
                    wait_to_retry(attempt)
                    continue
                # Log the stage and exception type only. The error text can contain private data.
                logger.warning("PB04 rolled back after %d attempt(s) (%s)", attempt + 1, type(error).__name__)
                messages.error(request, SEND_BUSY if locked else SEND_FAILED)
                return redirect(review_path)
            break
        if outcome in ("refused", "changed"):
            messages.error(request, message)
            return redirect(review_path)
        if outcome == "sent":
            messages.success(request, message)
        else:
            messages.info(request, message)
        return redirect(week_link(sheet.week_start))

    return review_page(request, reference)


@transaction.atomic
def review_page(request, reference):
    # The displayed values and the signed version must use the same SQLite snapshot.
    sheet = visible_timesheets(request.user).select_related("employee__manager__user").filter(
        timesheet_id=reference,
    ).first()
    if sheet is None:
        return week_denied(request)
    if sheet.status != TimesheetStatus.DRAFT and not returned_editable(sheet):
        messages.info(request, locked_message(sheet))
        return redirect(week_link(sheet.week_start))
    review = submission_review(sheet)
    return render(request, "portal/send_week.html", {
        **workspace_identity(request.user),
        **review,
        "sheet": sheet,
        "week_start": sheet.week_start,
        "week_end": sheet.week_start + timedelta(days=6),
        "week_url": week_link(sheet.week_start),
        "manager": sheet.employee.manager,
        "version": review_version(sheet, review),
    })


# PB-06 · Request leave

QUESTION_SALT = "portal.leave-question"
START_AGAIN = "That question has expired. Please start again."
PICK_DATES = "Choose a real start date and end date."


def leave_page(request, error="", start="", end="", words=""):
    """The start page: everyday words on one side, the date picker on the other."""
    return render(request, "portal/leave.html", {
        **workspace_identity(request.user), "error": error, "words": words,
        "balance": balance_summary(request.user.employeeprofile),
        "leave_requests": LeaveRequest.objects.filter(
            employee=request.user.employeeprofile).order_by("-created_at", "-pk"),
        "dates_form": LeaveDatesForm(initial={"start": start, "end": end}, label_suffix=""),
    })


def leave_review_page(request, token, review, duration="", half="", error=""):
    start, end = date.fromisoformat(review["start"]), date.fromisoformat(review["end"])
    # PB-08: the warnings before sending. This request is never saved. Until the employee chooses
    # a half day, it is checked as full days.
    is_half = duration == LeaveDuration.HALF and half in LeaveHalf.values and start == end
    asked = LeaveRequest(
        employee=request.user.employeeprofile, start_date=start, end_date=end,
        duration=LeaveDuration.HALF if is_half else LeaveDuration.FULL, half=half if is_half else "",
    )
    return render(request, "portal/leave_review.html", {
        "warnings": leave_warnings(asked), "half_checked": is_half,
        **workspace_identity(request.user), "token": token, "words": review["words"],
        "start": start, "end": end, "start_value": review["start"], "end_value": review["end"],
        "duration": duration, "half": half, "error": error,
    })


def show_reading(request, reading, words):
    """What the words mean decides the next page. Nothing is saved on any of them."""
    if reading.kind == "question":
        return render(request, "portal/leave_question.html", {
            **workspace_identity(request.user), "words": words, "reading": reading,
            "context": signing.dumps(reading.context, salt=QUESTION_SALT),
        })
    if reading.kind == "invalid":
        return leave_page(request, reading.message, words=words)
    token = leave_requests.new_review(request.user.employeeprofile, reading.start, reading.end, words)
    review = leave_requests.open_review(token, request.user.employeeprofile)
    return leave_review_page(request, token, review, reading.duration, reading.half)


@role_required("employee")
@require_http_methods(["GET", "POST"])
def leave(request):
    if request.method == "GET":
        return leave_page(request)
    action = request.POST.get("action")
    if action == "words":
        text = request.POST.get("text", "")[:200]
        return show_reading(request, interpret(text, leave_requests.today()), text)
    if action == "answer":
        try:
            context = signing.loads(request.POST.get("context", ""), salt=QUESTION_SALT)
        except signing.BadSignature:
            return leave_page(request, START_AGAIN)
        reply = request.POST.get("answer", "")[:200]
        return show_reading(request, answer(reply, leave_requests.today(), context), context["text"])
    form = LeaveDatesForm(request.POST)
    if not form.is_valid():
        return leave_page(request, PICK_DATES)
    start, end = form.cleaned_data["start"], form.cleaned_data["end"]
    problem = leave_requests.date_problem(start, end, leave_requests.today())
    if problem:
        return leave_page(request, problem, start, end)
    return show_reading(request, Reading("dates", start=start, end=end), "")


@role_required("employee")
@require_POST
def leave_send(request):
    """Send, Change dates and Cancel on the review page."""
    employee = request.user.employeeprofile
    action = request.POST.get("action")
    token = request.POST.get("token", "")
    review = leave_requests.open_review(token, employee)
    if review is None or (review["start"], review["end"]) != (
        request.POST.get("start"), request.POST.get("end"),
    ):
        messages.error(request, leave_requests.ALTERED)
        return redirect("portal:leave")

    withdrawn = request.session.get("leave_withdrawn", [])
    if action in ("cancel", "change"):
        saved = leave_requests.saved_request(employee, review["submission"])
        if saved:
            messages.info(request, "This request was already saved.")
            return redirect("portal:leave_result", saved.reference)
        # An old copy of this review, for example after Back, must not be sent later.
        request.session["leave_withdrawn"] = [*withdrawn, review["submission"]][-50:]
        if action == "change":
            return leave_page(request, start=review["start"], end=review["end"])
        messages.info(request, "Request cancelled. Nothing was saved.")
        return redirect("portal:leave")

    start, end = date.fromisoformat(review["start"]), date.fromisoformat(review["end"])
    duration = request.POST.get("duration", "")
    # The browser keeps a Morning or Afternoon choice after the employee switches to Full day.
    half = "" if duration == "full" else request.POST.get("half", "")
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            outcome, result = leave_requests.send_leave(
                request.user, review, start, end, duration, half, withdrawn,
            )
        except ProgrammingError:
            raise
        except (ValidationError, DatabaseError) as error:
            locked = is_locked(error)
            if locked and attempt + 1 < DATABASE_ATTEMPTS:
                wait_to_retry(attempt)
                continue
            logger.warning("PB06 rolled back after %d attempt(s) (%s)", attempt + 1, type(error).__name__)
            return leave_review_page(
                request, token, review, duration, half,
                leave_requests.BUSY if locked else leave_requests.FAILED,
            )
        break

    if outcome == "length":
        return leave_review_page(request, token, review, duration, half, result)
    if outcome == "dates":
        return leave_page(request, result, start, end)
    if outcome == "rejected":
        messages.error(request, result)
        return redirect("portal:leave")
    if outcome == "saved":
        if result.status == LeaveStatus.REFUSED:
            messages.error(request, "Your leave request is not allowed. The reason is below.")
        else:
            messages.success(request, "Your leave request was saved.")
    else:
        messages.info(request, "This request was already saved. It was not saved again.")
    return redirect("portal:leave_result", result.reference)


def decision_details(saved):
    decision = LeaveDecision.objects.select_related("decided_by").filter(request=saved).first()
    if decision is None:
        return {}
    approved = decision.decision == LeaveStatus.APPROVED
    return {
        "decision": decision, "deducted": days_text(decision.days) if approved else "",
        "new_balance": days_text(decision.balance_after) if approved else "",
    }


@role_required("employee")
@require_safe
def leave_result(request, reference):
    saved = LeaveRequest.objects.filter(
        employee=request.user.employeeprofile, reference=reference,
    ).first()
    if saved is None:
        return week_denied(request)
    return render(request, "portal/leave_result.html", {
        **workspace_identity(request.user), "leave": saved, **result_details(saved), **decision_details(saved),
        "warnings": leave_warnings(saved) if saved.status == LeaveStatus.PENDING_APPROVAL else None,
    })


@role_required("employee")
@require_POST
def leave_check_again(request, reference):
    """PB-07: a request that could not be checked before."""
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            leave_requests.check_again(request.user, reference)
        except PermissionDenied:
            return week_denied(request)
        except OperationalError as error:
            if not is_locked(error):
                raise
            if attempt + 1 < DATABASE_ATTEMPTS:
                wait_to_retry(attempt)
                continue
            messages.error(request, leave_requests.CHECK_BUSY)
        break
    return redirect("portal:leave_result", reference)


# PB-09 · Approve or reject leave

@role_required("manager")
@require_safe
def team_leave(request):
    requests = leave_approval.team_leave(request.user)
    waiting = list(requests.filter(
        status__in=[LeaveStatus.PENDING_APPROVAL, LeaveStatus.PENDING_VALIDATION],
    ).order_by("start_date", "pk"))
    for saved in waiting:
        saved.warning_level = leave_warnings(saved)["level"]
    return render(request, "portal/team_leave.html", {
        **workspace_identity(request.user), "waiting": waiting,
        "decided": requests.filter(decision__isnull=False).select_related(
            "decision").order_by("-decision__decided_at", "-pk")[:20],
    })


@role_required("manager")
@require_http_methods(["GET", "POST"])
def team_leave_request(request, reference):
    form = LeaveDecisionForm(request.POST) if request.method == "POST" else None
    if form is None or not form.is_valid():
        return team_leave_page(request, reference, form)
    for attempt in range(DATABASE_ATTEMPTS):
        try:
            decision = leave_approval.decide_leave(
                request.user, reference, form.cleaned_data["decision"], form.cleaned_data["reason"],
                form.cleaned_data["version"],
            )
        except PermissionDenied:
            return week_denied(request)
        except ProgrammingError:
            raise
        except (ValidationError, DatabaseError) as error:
            if is_locked(error) and attempt + 1 < DATABASE_ATTEMPTS:
                wait_to_retry(attempt)
                continue
            messages.error(request, problem_text(error, leave_approval.DECISION_FAILED))
        else:
            if decision.decision == LeaveStatus.APPROVED:
                messages.success(request, f"{reference} is approved. {days_text(decision.days)} deducted.")
                saved = decision.request
                for line in leave_lines(saved.employee, saved.start_date, saved.end_date, saved):
                    if line["check"]:
                        messages.warning(request, line["check"])
            else:
                messages.success(request, f"{reference} is rejected. The balance has not changed.")
        break
    return redirect("portal:team_leave_request", reference)


@transaction.atomic
def team_leave_page(request, reference, form):
    # The figures and the signed version must come from the same SQLite snapshot.
    saved = leave_approval.team_leave(request.user).filter(reference=reference).first()
    if saved is None:
        return week_denied(request)
    context = {**workspace_identity(request.user), "leave": saved, **decision_details(saved)}
    if saved.status == LeaveStatus.PENDING_APPROVAL:
        details = leave_approval.approval_details(saved)
        version = leave_approval.approval_version(saved, details)
        if form is None:
            form = LeaveDecisionForm(initial={"version": version}, label_suffix="")
        context.update(details, form=form)
    return render(request, "portal/team_leave_request.html", context)


# PB-10 · Team calendar

@role_required("employee", "manager")
@require_safe
def team_calendar(request):
    """One week of the team. Employees see the team of their own manager."""
    form = WeekSelectionForm(request.GET if "date" in request.GET else None)
    today = timezone.localdate(timezone=SRI_LANKA)
    selected = form.cleaned_data["date"] if form.is_valid() else today
    monday = selected - timedelta(days=selected.weekday())
    sunday = monday + timedelta(days=6)
    role = portal_role(request.user)
    manager = request.user.managerprofile if role == "manager" else request.user.employeeprofile.manager
    return render(request, "portal/team_calendar.html", {
        **workspace_identity(request.user), **team_week(manager, monday), "form": form, "today": today,
        "week_start": monday, "week_end": sunday,
        "previous_week": monday - timedelta(days=7) if (monday - date.min).days >= 7 else None,
        "next_week": monday + timedelta(days=7) if (date.max - sunday).days >= 7 else None,
    })


@never_cache
@require_POST
def sign_out(request):
    logout(request)
    return redirect("portal:sign_in")
