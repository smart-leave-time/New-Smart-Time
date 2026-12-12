from django.contrib import admin

from .models import EmployeeProfile, ManagerProfile, Timesheet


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
