from django.contrib import admin, messages
from django.template.loader import render_to_string

from .entries import hours_breakdown
from .forms import AdminSignInForm
from .models import (
    CollectionRun, EmployeeProfile, Holiday, LeaveAccount, LeaveCheck, LeaveDay, LeaveDecision, LeaveRequest,
    LeaveRule, ManagerProfile, Project, ProjectActivity, ProjectAssignment, ProjectStatus, ProjectTask, SubmissionSnapshot, Timesheet,
    TimesheetReview, TimesheetSubmission, WorkEnvironment,
)
from .submission import latest_submission

# /admin/login/ must lock after five wrong passwords too, and keep the staff check.
admin.site.login_form = AdminSignInForm


class ViewOnlyAdmin(admin.ModelAdmin):
    """Staff can read these records here, but not add, change or delete them."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ProfileAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return (self.code_field, "user") if obj else ()


@admin.register(TimesheetSubmission, SubmissionSnapshot, TimesheetReview)
class TimesheetHistoryAdmin(ViewOnlyAdmin):
    """History is inspected here; decisions belong to the authorized portal workflow."""

    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in self.model._meta.fields)


@admin.register(ManagerProfile)
class ManagerAdmin(ProfileAdmin):
    code_field = "manager_id"
    list_display = ("manager_id", "user")
    search_fields = ("manager_id", "user__username", "user__first_name", "user__last_name")
    list_filter = ("user__is_active",)
    list_select_related = ("user",)


@admin.register(EmployeeProfile)
class EmployeeAdmin(ProfileAdmin):
    code_field = "employee_id"
    list_display = ("employee_id", "user", "manager")
    search_fields = ("employee_id", "user__username", "user__first_name", "user__last_name")
    list_filter = ("manager", "user__is_active")
    list_select_related = ("user", "manager")

    def save_model(self, request, obj, form, change):
        # PB-11 N03: the database marks the old team's open assignments inactive.
        before = []
        if change and "manager" in form.changed_data:
            before = list(ProjectAssignment.objects.filter(employee=obj, is_active=True).exclude(
                project__status=ProjectStatus.COMPLETED,
            ).exclude(project__manager=obj.manager).values_list("pk", flat=True))
        super().save_model(request, obj, form, change)
        # Report only what the database really changed (0009 must be applied).
        ended = list(ProjectAssignment.objects.filter(pk__in=before, is_active=False).order_by(
            "project__project_id",
        ).values_list("project__project_id", flat=True))
        if ended:
            self.message_user(request, (
                f"{obj.employee_id} now reports to {obj.manager}, so their assignments on "
                f"{', '.join(ended)} were marked inactive."
            ), messages.WARNING)


# PB-07 leave rules and holidays. An HR screen to edit them is not part of the MVP (Product Backlog).

@admin.register(LeaveAccount)
class LeaveAccountAdmin(admin.ModelAdmin):
    """Staff add the job type and the balance here. The employee of a record stays the same."""
    list_display = ("employee", "employee_type", "leave_balance")
    list_filter = ("employee_type",)
    list_select_related = ("employee",)
    search_fields = ("employee__employee_id", "employee__user__username")
    autocomplete_fields = ("employee",)

    def get_readonly_fields(self, request, obj=None):
        return ("employee",) if obj else ()


class SampleValueAdmin(ViewOnlyAdmin):
    @admin.display(description="Status", ordering="is_confirmed")
    def policy_status(self, obj):
        return "Confirmed" if obj.is_confirmed else "Sample value, to confirm"


@admin.register(LeaveRule)
class LeaveRuleAdmin(SampleValueAdmin):
    list_display = ("rule_id", "employee_type", "name", "value", "unit", "policy_status")
    list_filter = ("employee_type", "is_confirmed")


@admin.register(Holiday)
class HolidayAdmin(SampleValueAdmin):
    list_display = ("holiday_id", "holiday_date", "name", "policy_status")
    list_filter = ("is_confirmed",)


@admin.register(Timesheet)
class TimesheetAdmin(ViewOnlyAdmin):
    """Staff can find and inspect timesheets here, but not change them (D01).

    The total is calculated from the employee's entries, the owner and week identify
    the record, and the status belongs to the submit and review workflow. Editing any
    of them here would bypass those rules, so every field is read-only and nothing
    can be added or deleted. The total check only reports a difference. It never
    corrects a record.
    """
    list_display = (
        "timesheet_id", "employee", "week_start", "status", "total_hours",
        "calculated_total", "total_matches", "updated_at",
    )
    search_fields = ("timesheet_id", "employee__employee_id", "employee__user__username")
    list_filter = ("status", "week_start", "employee__manager")
    list_select_related = ("employee",)
    fields = (
        "timesheet_id", "employee", "week_start", "status", "sent_for_review", "total_hours",
        "opening_hours", "confirmed_hours", "manual_hours", "calculated_total", "total_matches",
        "created_at", "updated_at",
    )
    readonly_fields = fields

    def breakdown(self, obj):
        # One calculation per row, shared by the columns below.
        if not hasattr(obj, "_hours_breakdown"):
            obj._hours_breakdown = hours_breakdown(obj)
        return obj._hours_breakdown

    @admin.display(description="Confirmed suggestion hours")
    def confirmed_hours(self, obj):
        return self.breakdown(obj)["confirmed"]

    @admin.display(description="Manual entry hours")
    def manual_hours(self, obj):
        return self.breakdown(obj)["manual"]

    @admin.display(description="Calculated total")
    def calculated_total(self, obj):
        return self.breakdown(obj)["calculated"]

    @admin.display(description="Total matches entries", boolean=True)
    def total_matches(self, obj):
        return self.breakdown(obj)["matches"]

    @admin.display(description="Sent for review")
    def sent_for_review(self, obj):
        # PB-04 record. Sheets that were pending before PB-04 have none.
        sent = latest_submission(obj)
        if sent is None:
            return "Not recorded"
        # Same wording as the portal pages, so staff and employees read the same time.
        when = render_to_string("portal/sent_time.html", {"submission": sent})
        return f"{when} by {sent.submitted_by} ({sent.total_hours} h)"


# PB-11 reassessment N02: a completed project and its items are view-only here too, and
# there is no bulk delete, which would skip the per-project check below.

def completed(project):
    return project is not None and project.is_read_only


class OpenProjectInline(admin.TabularInline):
    extra = 0

    def has_add_permission(self, request, obj=None):
        return not completed(obj) and super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return not completed(obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not completed(obj) and super().has_delete_permission(request, obj)


class WorkEnvironmentInline(OpenProjectInline):
    model = WorkEnvironment


class ProjectAssignmentInline(OpenProjectInline):
    model = ProjectAssignment
    autocomplete_fields = ("employee",)


class OpenProjectAdmin(admin.ModelAdmin):
    def project_of(self, obj):
        return obj.project

    def has_change_permission(self, request, obj=None):
        return not (obj and completed(self.project_of(obj))) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not (obj and completed(self.project_of(obj))) and super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions


@admin.register(Project)
class ProjectAdmin(OpenProjectAdmin):
    list_display = ("project_id", "name", "manager", "status", "start_date", "end_date")
    search_fields = ("project_id", "name", "manager__manager_id")
    list_filter = ("status", "manager")
    list_select_related = ("manager",)
    readonly_fields = ("created_at", "updated_at")
    inlines = (WorkEnvironmentInline, ProjectAssignmentInline)

    def project_of(self, obj):
        return obj

    def get_readonly_fields(self, request, obj=None):
        # The ID and manager stay fixed, as on the manager pages.
        return self.readonly_fields + (("project_id", "manager") if obj else ())


@admin.register(ProjectAssignment)
class ProjectAssignmentAdmin(OpenProjectAdmin):
    list_display = ("project", "employee", "role", "planned_hours", "is_active")
    list_filter = ("is_active", "project")
    list_select_related = ("project", "employee")
    search_fields = ("project__project_id", "project__name", "employee__employee_id")

    def get_deleted_objects(self, objs, request):
        # N04: deleting an assignment unassigns that employee's tasks. Say so before it happens.
        deleted, counts, perms_needed, protected = super().get_deleted_objects(objs, request)
        for assignment in objs:
            keys = list(ProjectTask.objects.filter(
                project_id=assignment.project_id, assignee_id=assignment.employee_id,
            ).order_by("task_key").values_list("task_key", flat=True))
            if keys:
                deleted.append(f"Tasks kept but no longer assigned to {assignment.employee}: {', '.join(keys)}")
        return deleted, counts, perms_needed, protected


@admin.register(ProjectTask)
class ProjectTaskAdmin(OpenProjectAdmin):
    list_display = ("task_key", "title", "project", "assignee", "status", "source")
    list_filter = ("status", "source", "project")
    list_select_related = ("project", "assignee")
    search_fields = ("task_key", "title", "project__name")


@admin.register(WorkEnvironment)
class WorkEnvironmentAdmin(OpenProjectAdmin):
    list_display = ("name", "environment_type", "project", "url")
    list_filter = ("environment_type", "project")
    list_select_related = ("project",)


# PB-12: collected activity and the run history are evidence, so staff can only read them.

@admin.register(ProjectActivity)
class ProjectActivityAdmin(ViewOnlyAdmin):
    list_display = ("__str__", "project", "environment", "employee", "activity_type", "collected_at")
    list_filter = ("activity_type", "environment__project")
    list_select_related = ("environment__project", "employee")
    search_fields = ("source_id", "summary", "environment__project__project_id", "employee__employee_id")

    @admin.display(description="Project", ordering="environment__project__project_id")
    def project(self, obj):
        return obj.environment.project


@admin.register(CollectionRun)
class CollectionRunAdmin(ViewOnlyAdmin):
    list_display = (
        "finished_at", "outcome", "trigger", "project", "read_count", "new_count", "duplicate_count",
        "invalid_count", "unmatched_count", "skipped_count", "message",
    )
    list_filter = ("outcome", "trigger", "project")
    list_select_related = ("project",)


# PB-06 and PB-07: requests and check results are evidence, so staff can only read them.

@admin.register(LeaveRequest)
class LeaveRequestAdmin(ViewOnlyAdmin):
    list_display = ("reference", "employee", "start_date", "end_date", "length", "status", "created_at")
    list_filter = ("status", "employee__manager")
    list_select_related = ("employee",)
    search_fields = ("reference", "employee__employee_id", "employee__user__username")


@admin.register(LeaveCheck)
class LeaveCheckAdmin(ViewOnlyAdmin):
    list_display = ("request", "days", "balance", "waiting_days", "reasons", "checked_at")
    list_select_related = ("request",)
    search_fields = ("request__reference", "request__employee__employee_id")


@admin.register(LeaveDecision)
class LeaveDecisionAdmin(ViewOnlyAdmin):
    list_display = ("request", "decision", "days", "balance_before", "balance_after", "decided_by", "decided_at")
    list_filter = ("decision",)
    list_select_related = ("request", "decided_by")
    search_fields = ("request__reference", "request__employee__employee_id")


@admin.register(LeaveDay)
class LeaveDayAdmin(ViewOnlyAdmin):
    list_display = ("request", "leave_date", "hours")
    date_hierarchy = "leave_date"
    list_select_related = ("request",)
    search_fields = ("request__reference", "request__employee__employee_id")
