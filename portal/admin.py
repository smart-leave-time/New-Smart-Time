from django.contrib import admin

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
    list_display = (
        "timesheet_id", "employee", "week_start", "total_hours", "status", "updated_at",
    )
    search_fields = ("timesheet_id", "employee__employee_id", "employee__user__username")
    list_filter = ("status", "week_start", "employee__manager")
    list_select_related = ("employee",)
    readonly_fields = ("timesheet_id", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False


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
