from django.contrib import admin
from django.template.loader import render_to_string

from .entries import hours_breakdown
from .submission import latest_submission
from .models import (
    EmployeeProfile, ManagerProfile, Project, ProjectAssignment, ProjectTask, Timesheet,
    WorkEnvironment,
)


class ProfileAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return (self.code_field, "user") if obj else ()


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


@admin.register(Timesheet)
class TimesheetAdmin(admin.ModelAdmin):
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

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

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


class WorkEnvironmentInline(admin.TabularInline):
    model = WorkEnvironment
    extra = 0


class ProjectAssignmentInline(admin.TabularInline):
    model = ProjectAssignment
    extra = 0
    autocomplete_fields = ("employee",)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("project_id", "name", "manager", "status", "start_date", "end_date")
    search_fields = ("project_id", "name", "manager__manager_id")
    list_filter = ("status", "manager")
    list_select_related = ("manager",)
    readonly_fields = ("created_at", "updated_at")
    inlines = (WorkEnvironmentInline, ProjectAssignmentInline)

    def get_readonly_fields(self, request, obj=None):
        # The ID and manager stay fixed, as on the manager pages.
        return self.readonly_fields + (("project_id", "manager") if obj else ())


@admin.register(ProjectAssignment)
class ProjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ("project", "employee", "role", "planned_hours", "is_active")
    list_filter = ("is_active", "project")
    list_select_related = ("project", "employee")
    search_fields = ("project__project_id", "project__name", "employee__employee_id")


@admin.register(ProjectTask)
class ProjectTaskAdmin(admin.ModelAdmin):
    list_display = ("task_key", "title", "project", "assignee", "status", "source")
    list_filter = ("status", "source", "project")
    list_select_related = ("project", "assignee")
    search_fields = ("task_key", "title", "project__name")


@admin.register(WorkEnvironment)
class WorkEnvironmentAdmin(admin.ModelAdmin):
    list_display = ("name", "environment_type", "project", "url")
    list_filter = ("environment_type", "project")
    list_select_related = ("project",)
