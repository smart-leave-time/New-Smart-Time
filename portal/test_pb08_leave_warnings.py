"""PB-08 · Workload, team absence and deadline warnings (MPMT-14).

The clock is Wednesday 30 December 2026. Ravi and Maya report to M01 and work 8 hours from Monday
to Friday. Friday 15 January 2027 is a holiday.
"""

from datetime import date
from uuid import uuid4

from django.contrib.auth import get_user_model

from .leave_warnings import NO_SCHEDULE, TOO_LONG, leave_warnings
from .models import (
    EmployeeProfile, EmployeeWorkingHours, LeaveRequest, ManagerProfile, Project, ProjectAssignment, ProjectTask,
)
from .test_pb07_leave_check import CheckCase, jan


class WarningCase(CheckCase):
    def setUp(self):
        super().setUp()
        self.schedule(self.ravi)
        self.schedule(self.maya)

    def schedule(self, employee, hours=8):
        for weekday in range(7):
            EmployeeWorkingHours.objects.create(
                employee=employee, weekday=weekday, working_hours=hours if weekday < 5 else 0)

    def project(self, code, hours, start=date(2026, 12, 1), end=None, status="active", employee=None):
        project = Project.objects.create(
            project_id=code, name=f"Project {code}", manager=self.manager, start_date=start, end_date=end)
        ProjectAssignment.objects.create(
            project=project, employee=employee or self.ravi, role="Developer", planned_hours=hours)
        Project.objects.filter(pk=project.pk).update(status=status)
        return project

    def leave(self, employee, start, end=None, half="", status="approved"):
        number = LeaveRequest.objects.count() + 50
        return LeaveRequest.objects.create(
            reference=f"LR{number}", employee=employee, submission_id=uuid4(), start_date=start,
            end_date=end or start, duration="half" if half else "full", half=half, status=status)

    def member(self, code, manager=None):
        employee = EmployeeProfile.objects.create(
            employee_id=code, user=get_user_model().objects.create_user(code), manager=manager or self.manager)
        self.schedule(employee)
        return employee

    def check(self, start, end=None, half="", employee=None):
        found = leave_warnings(LeaveRequest(
            employee=employee or self.ravi, start_date=start, end_date=end or start,
            duration="half" if half else "full", half=half))
        return found["level"], " ".join(reason["text"] for reason in found["reasons"])


class WorkloadTests(WarningCase):
    def test_hours_that_still_fit_are_ok(self):
        self.project("P1", 32)
        self.assertEqual(self.check(jan(5)), ("OK", ""))

    def test_more_planned_hours_than_hours_left_is_a_warning(self):
        self.project("P1", 30)
        self.project("P2", 6)
        level, text = self.check(jan(5))
        self.assertEqual(level, "Warning")
        self.assertIn("36 h are planned on projects in the week of 4 January 2027, but only 32 h are left", text)

    def test_a_half_day_uses_half_the_hours(self):
        self.project("P1", 36)
        self.assertEqual(self.check(jan(5), half="morning")[0], "OK")

    def test_other_approved_leave_and_holidays_reduce_the_hours(self):
        self.project("P1", 30)
        self.leave(self.ravi, jan(4))
        self.assertIn("only 24 h are left", self.check(jan(5))[1])
        self.assertIn("only 24 h are left", self.check(jan(12))[1])  # The holiday on 15 January.

    def test_pending_leave_does_not_reduce_the_hours(self):
        self.project("P1", 30)
        self.leave(self.ravi, jan(4), status="pending_approval")
        self.assertEqual(self.check(jan(5))[0], "OK")

    def test_each_week_is_checked(self):
        self.project("P1", 32)
        _, text = self.check(jan(8), jan(11))
        self.assertNotIn("4 January", text)
        self.assertIn("week of 11 January 2027, but only 24 h", text)

    def test_completed_future_and_finished_projects_do_not_count(self):
        self.project("P1", 40, status="completed")
        self.project("P2", 40, start=date(2027, 2, 1))
        self.project("P3", 40, end=date(2026, 12, 31))
        self.assertEqual(self.check(jan(12))[0], "OK")

    def test_a_missing_schedule_is_not_reported_as_ok(self):
        EmployeeWorkingHours.objects.filter(employee=self.ravi).delete()
        self.assertEqual(self.check(jan(5)), ("Warning", NO_SCHEDULE))


class TeamTests(WarningCase):
    def test_one_of_two_colleagues_away_is_a_warning(self):
        self.member("E09")
        self.leave(self.maya, jan(5), jan(6))
        level, text = self.check(jan(6), jan(7))
        self.assertEqual(level, "Warning")
        self.assertIn("E02 has approved leave on Wednesday 6 January 2027.", text)

    def test_the_whole_team_away_is_blocked(self):
        self.leave(self.maya, jan(5))
        level, text = self.check(jan(5))
        self.assertEqual(level, "Blocked")
        self.assertIn("nobody else in the team is available on Tuesday 5 January 2027", text)

    def test_morning_and_afternoon_do_not_meet(self):
        self.leave(self.maya, jan(5), half="morning")
        self.assertEqual(self.check(jan(5), half="afternoon")[0], "OK")
        self.assertEqual(self.check(jan(5), half="morning")[0], "Blocked")
        self.assertEqual(self.check(jan(5))[0], "Blocked")

    def test_pending_leave_and_other_teams_do_not_count(self):
        other = ManagerProfile.objects.create(
            manager_id="M02", user=get_user_model().objects.create_user("M02"))
        self.leave(self.maya, jan(5), status="pending_approval")
        self.leave(self.member("E09", other), jan(5))
        self.assertEqual(self.check(jan(5))[0], "OK")

    def test_a_colleague_who_never_works_that_day_cannot_cover(self):
        third = self.member("E09")
        EmployeeWorkingHours.objects.filter(employee=third, weekday=1).update(working_hours=0)
        self.leave(self.maya, jan(5))
        self.assertEqual(self.check(jan(5))[0], "Blocked")


class DeadlineTests(WarningCase):
    def test_a_deadline_during_the_leave_is_blocked(self):
        project = self.project("P1", 8, end=jan(6))
        ProjectTask.objects.create(project=project, task_key="T1", title="Release", assignee=self.ravi)
        level, text = self.check(jan(5), jan(6))
        self.assertEqual(level, "Blocked")
        self.assertIn("Project P1 (P1) ends on Wednesday 6 January 2027, during this leave. "
                      "Open tasks of this employee there: 1.", text)

    def test_the_week_after_the_leave_is_a_warning(self):
        self.project("P1", 8, end=jan(12))
        self.assertIn("7 days after this leave", self.check(jan(5))[1])
        self.assertEqual(self.check(jan(4))[0], "OK")  # 8 days
        self.assertEqual(self.check(jan(13))[0], "OK")  # The project is over by then.

    def test_a_delayed_project_is_a_warning(self):
        self.project("P1", 8, end=date(2026, 12, 20))
        level, text = self.check(jan(5))
        self.assertEqual(level, "Warning")
        self.assertIn("passed its end date", text)

    def test_projects_of_others_and_inactive_assignments_do_not_count(self):
        self.project("P1", 8, end=jan(5), employee=self.maya)
        ProjectAssignment.objects.filter(
            project=self.project("P2", 8, end=jan(5))).update(is_active=False)
        self.assertEqual(self.check(jan(5))[0], "OK")


class PageTests(WarningCase):
    def test_the_employee_sees_the_result_before_and_after_sending(self):
        self.project("P1", 8, end=jan(5))
        page = self.dates(jan(5))
        self.assertContains(page, "level-blocked")
        self.assertContains(page, "during this leave")
        self.assertContains(page, "You can still send the request")
        page, leave = self.allowed(1, jan(5))  # Blocked is advice, so the request is still saved.
        self.assertContains(page, "during this leave")

    def test_ok_is_shown_too(self):
        self.assertContains(self.dates(jan(5)), "No problems found")

    def test_a_refused_request_shows_no_warnings(self):
        page, _ = self.refused("allows at most 5 days", jan(4), jan(12))
        self.assertNotContains(page, "leave-warnings")

    def test_a_non_working_day_has_nothing_to_warn_about(self):
        self.project("P1", 40, end=jan(9))
        self.assertEqual(self.check(jan(9))[0], "OK")  # Saturday

    def test_very_long_dates_are_not_counted_day_by_day(self):
        self.assertEqual(self.check(jan(5), date(9999, 12, 31)), ("Warning", TOO_LONG))
        self.assertContains(self.dates(jan(5), date(9999, 12, 31)), "were not checked")
