from .forms import portal_role
from .models import LeaveRequest, Project, Timesheet, TimesheetStatus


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


def visible_leave(user):
    """Only the employee's own requests. PB-06 has no manager view (BR-10)."""
    if user.is_authenticated and user.is_active and portal_role(user) == "employee":
        return LeaveRequest.objects.filter(employee=user.employeeprofile)
    return LeaveRequest.objects.none()


def visible_projects(user):
    """Managers see the projects they manage. Employees see active assignments only."""
    if not user.is_authenticated or not user.is_active:
        return Project.objects.none()

    role = portal_role(user)
    if role == "manager":
        return Project.objects.filter(manager=user.managerprofile)
    if role == "employee":
        return Project.objects.filter(
            assignments__employee=user.employeeprofile, assignments__is_active=True,
        ).distinct()
    return Project.objects.none()


def managed_project(user, project_id):
    """Return the project only to its own manager. Missing and forbidden look the same."""
    if portal_role(user) != "manager":
        return None
    return visible_projects(user).filter(project_id=project_id).first()
