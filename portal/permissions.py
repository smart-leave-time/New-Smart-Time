from .forms import portal_role
from .models import Timesheet, TimesheetStatus


def visible_timesheets(user):
    """Start every portal timesheet query with the current user's access rules."""
    if not user.is_authenticated or not user.is_active:
        return Timesheet.objects.none()

    role = portal_role(user)
    if role == "employee":
        return Timesheet.objects.filter(employee=user.employeeprofile)
    if role == "manager":
        return Timesheet.objects.filter(
            employee__manager=user.managerprofile,
            status=TimesheetStatus.PENDING,
        )
    return Timesheet.objects.none()
