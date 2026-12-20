from datetime import date, time
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .test_pb05_fixtures import set_fixture_status
from .models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity,
    Timesheet, TimesheetStatus, TimesheetSuggestion,
)


def load_samples():
    output = StringIO()
    call_command("load_pb02_data", stdout=output)
    return output.getvalue()


class SampleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        cls.before = list(Timesheet.objects.order_by("pk").values())
        load_samples()

    def test_meetings(self):
        self.assertEqual(CalendarMeeting.objects.count(), 12)
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        self.assertEqual(meeting.employee.employee_id, "E01")
        self.assertEqual(meeting.meeting_date, date(2026, 12, 7))
        self.assertEqual((meeting.start_time, meeting.end_time), (time(9), time(9, 30)))
        self.assertEqual(meeting.activity_name, "Daily stand-up")
        self.assertEqual(meeting.project_name, "Portal")
        self.assertEqual(meeting.response_status, "accepted")
        self.assertEqual(CalendarMeeting.objects.get(meeting_id="MT05").response_status, "cancelled")

    def test_jira_logs(self):
        self.assertEqual(JiraTaskActivity.objects.count(), 11)
        self.assertIsNone(JiraTaskActivity.objects.get(task_id="JT02").logged_hours)
        self.assertEqual(JiraTaskActivity.objects.get(task_id="JT05").logged_hours, 0)
        task = JiraTaskActivity.objects.get(task_id="JT04")
        self.assertFalse(task.has_activity)
        self.assertEqual(task.logged_hours, 8)

    def test_same_task_on_two_dates(self):
        logs = JiraTaskActivity.objects.filter(task_id="JT01")
        self.assertCountEqual(logs.values_list("activity_date", "logged_hours"), [
            (date(2026, 12, 7), 3), (date(2026, 12, 11), 1.5),
        ])

    def test_schedules(self):
        self.assertEqual(EmployeeWorkingHours.objects.count(), 21)
        for code, week in {
            "E01": [8, 8, 8, 8, 8, 0, 0],
            "E02": [6, 6, 6, 6, 4, 0, 0],
            "E03": [7, 7, 7, 7, 7, 0, 0],
        }.items():
            rows = EmployeeWorkingHours.objects.filter(employee__employee_id=code)
            self.assertCountEqual(rows.values_list("weekday", "working_hours"), enumerate(week))

    def test_reload_preserves_edits_and_timesheets(self):
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        meeting.activity_name = "Edited"
        meeting.save()
        self.assertIn("0 meetings, 0 Jira activities, 0 schedules", load_samples())
        meeting.refresh_from_db()
        self.assertEqual(meeting.activity_name, "Edited")
        self.assertEqual(list(Timesheet.objects.order_by("pk").values()), self.before)
        self.assertFalse(TimesheetSuggestion.objects.exists())

    def test_missing_profile(self):
        EmployeeProfile.objects.filter(employee_id="E03").update(employee_id="E99")
        with self.assertRaisesMessage(CommandError, "E03"):
            load_samples()
        self.assertEqual(EmployeeProfile.objects.count(), 3)

    def test_invalid_meeting_interval(self):
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        for end in (time(9), time(8)):
            meeting.end_time = end
            with self.assertRaises(ValidationError):
                meeting.save()

    def test_daily_limits(self):
        task = JiraTaskActivity.objects.first()
        schedule = EmployeeWorkingHours.objects.first()
        for row, field in [(task, "logged_hours"), (schedule, "working_hours")]:
            for hours in (-1, 25):
                setattr(row, field, hours)
                with self.assertRaises(ValidationError):
                    row.save()
            setattr(row, field, 24)
            row.save()
        for day in (-1, 7):
            schedule.weekday = day
            with self.assertRaises(ValidationError):
                schedule.save()

    def test_database_rejects_duplicate_sources_and_schedules(self):
        for model in (CalendarMeeting, JiraTaskActivity, EmployeeWorkingHours):
            row = model.objects.first()
            row.pk = None
            with self.assertRaises(IntegrityError), transaction.atomic():
                model.objects.bulk_create([row])


class SuggestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_demo_data", stdout=StringIO())
        load_samples()
        cls.sheet = Timesheet.objects.create(
            timesheet_id="TEST", employee=EmployeeProfile.objects.get(employee_id="E01"),
            week_start=date(2026, 12, 7), total_hours=2,
        )

    def suggestion(self, **changes):
        fields = dict(
            timesheet=self.sheet, activity_date=date(2026, 12, 7),
            source_type="jira", source_reference_id="JT02", activity_name="Style dashboard",
            project_name="Portal", suggestion_label="hours_required",
        )
        fields.update(changes)
        return TimesheetSuggestion(**fields)

    def test_unknown_hours_and_default_status(self):
        row = self.suggestion()
        row.save()
        row.refresh_from_db()
        self.assertIsNone(row.suggested_hours)
        self.assertEqual(row.confirmation_status, "unconfirmed")

    def test_recorded_hours_and_duplicate_suggestion(self):
        row = self.suggestion(
            source_type="calendar", source_reference_id="MT01", activity_name="Daily stand-up",
            suggested_hours="0.50", suggestion_label="estimated",
        )
        row.save()
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.total_hours, 2)
        row.pk = None
        with self.assertRaises(ValidationError):
            row.save()

    def test_other_employee_sources(self):
        for kind, ref in [("calendar", "MT10"), ("jira", "JT07")]:
            with self.assertRaisesMessage(ValidationError, "No matching source"):
                self.suggestion(source_type=kind, source_reference_id=ref).save()

    def test_outside_week(self):
        for day in (6, 14):
            with self.assertRaisesMessage(ValidationError, "outside"):
                self.suggestion(activity_date=date(2026, 12, day)).save()

    def test_non_draft_even_if_cached(self):
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), status)
            with self.assertRaisesMessage(ValidationError, "draft"):
                self.suggestion().save()

    def test_cannot_start_confirmed(self):
        with self.assertRaises(ValidationError):
            self.suggestion(confirmation_status="confirmed").save()

    def test_bulk_insert_checks_source_week_and_status(self):
        for row in [
            self.suggestion(source_reference_id="JT07"),
            self.suggestion(source_type="calendar", source_reference_id="MT10"),
            self.suggestion(source_reference_id="missing"),
            self.suggestion(activity_date=date(2026, 12, 8)),
            self.suggestion(source_reference_id="JT08", activity_date=date(2026, 11, 20)),
        ]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                TimesheetSuggestion.objects.bulk_create([row])
        self.sheet.status = TimesheetStatus.APPROVED
        set_fixture_status(Timesheet.objects.filter(pk=self.sheet.pk), TimesheetStatus.APPROVED)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.bulk_create([self.suggestion()])

    def test_bulk_update_and_duplicate_on_sunday(self):
        row = self.suggestion(source_reference_id="JT10", activity_date=date(2026, 12, 13))
        TimesheetSuggestion.objects.bulk_create([row])
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.filter(pk=row.pk).update(source_reference_id="JT02")
        row.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimesheetSuggestion.objects.bulk_create([row])

    def test_referenced_sources_protected_until_suggestion_removed(self):
        other = EmployeeProfile.objects.get(employee_id="E02")
        for kind, ref, source in [
            ("jira", "JT02", JiraTaskActivity.objects.get(task_id="JT02")),
            ("calendar", "MT01", CalendarMeeting.objects.get(meeting_id="MT01")),
        ]:
            row = self.suggestion(source_type=kind, source_reference_id=ref)
            row.save()
            source.project_name = "Updated"
            source.save()
            with self.assertRaises(IntegrityError), transaction.atomic():
                source.employee = other
                source.save()
            source.refresh_from_db()
            with self.assertRaises(IntegrityError), transaction.atomic():
                source.delete()
            row.delete()
            source.delete()

    def test_sheet_owner_and_week_protected_but_status_can_change(self):
        self.suggestion().save()
        sheets = Timesheet.objects.filter(pk=self.sheet.pk)
        with self.assertRaises(IntegrityError), transaction.atomic():
            sheets.update(employee=EmployeeProfile.objects.get(employee_id="E02"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            sheets.update(week_start=date(2026, 12, 14))
        set_fixture_status(sheets, TimesheetStatus.PENDING)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.sheet.suggestions.update(warning_message="Edited")
