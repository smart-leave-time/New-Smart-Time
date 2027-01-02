"""PB-07 · The leave rule check. LR numbers are the example requests of PB07-Sample-Data.xlsx
and C numbers are its other checks. C18 needs PB-09 and C19 needs PB-08, so they are not here.

The clock is fixed at the workbook's Wednesday 30 December 2026, 10:00 in Sri Lanka.
"""

from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from time import perf_counter
from unittest.mock import patch

from django.db import connection
from django.test import Client
from django.urls import reverse

from . import leave_check
from .models import (
    EmployeeLeaveDetail, EmployeeProfile, EmployeeWorkingHours, JobTypeLeaveRule, LeaveCheck,
    LeaveDuration, LeaveRequest, LeaveStatus, PublicHoliday,
)
from .test_pb06_leave import LeaveCase
from .test_pb07_data import load_sample

ALLOWED = LeaveStatus.PENDING_APPROVAL
REFUSED = LeaveStatus.REFUSED
WAITING_FOR_DETAIL = LeaveStatus.PENDING_VALIDATION
FRIDAY = 4
FEB_26 = date(2027, 2, 26)  # a Friday

# request, employee, start, end, length, days used, status, reasons
EXAMPLES = [
    ("LR04", "E01", date(2027, 1, 8), date(2027, 1, 8), "full", "1", ALLOWED, []),
    ("LR05", "E01", date(2026, 12, 31), date(2026, 12, 31), "morning", "0.5", ALLOWED, []),
    ("LR06", "E02", date(2027, 1, 11), date(2027, 1, 13), "full", "3", REFUSED, [
        "This request uses 3 days. Your job type (Consultant) allows at most 2 days per request.",
    ]),
    ("LR07", "E03", date(2027, 1, 4), date(2027, 1, 4), "afternoon", "0.5", ALLOWED, []),
    ("LR08", "E01", date(2027, 1, 18), date(2027, 1, 25), "full", "6", REFUSED, [
        "This request uses 6 days. Your job type (Permanent) allows at most 5 days per request.",
    ]),
    ("LR09", "E01", date(2027, 1, 14), date(2027, 1, 18), "full", "2", ALLOWED, []),
    ("LR10", "E02", date(2027, 1, 15), date(2027, 1, 15), "full", "0", REFUSED, [
        "Friday 15 January 2027 is a public holiday (Demo holiday C), so you do not need leave.",
    ]),
    ("LR11", "E03", date(2027, 1, 9), date(2027, 1, 9), "full", "0", REFUSED, [
        "Saturday 9 January 2027 is not a working day for you, so you do not need leave.",
    ]),
    ("LR12", "E02", date(2027, 1, 18), date(2027, 1, 19), "full", "2", ALLOWED, []),
    ("LR13", "E02", date(2027, 1, 20), date(2027, 1, 21), "full", "2", REFUSED, [
        "This request uses 2 days, but you have 1 day available. Your balance is 3 days, "
        "and 2 days are in requests waiting for approval.",
    ]),
    ("LR14", "E02", date(2027, 1, 25), date(2027, 1, 27), "full", "3", REFUSED, [
        "This request uses 3 days. Your job type (Consultant) allows at most 2 days per request.",
        "This request uses 3 days, but you have 1 day available. Your balance is 3 days, "
        "and 2 days are in requests waiting for approval.",
    ]),
]
# balance, waiting, available
AFTER_EXAMPLES = {"E01": ("8", "3.5", "4.5"), "E02": ("3", "2", "1"), "E03": ("5", "0.5", "4.5")}


class SampleCase(LeaveCase):
    """The three sample employees, loaded by the real loaders."""

    def setUp(self):
        self.clock = patch("django.utils.timezone.now", return_value=NOW)
        self.now = self.clock.start()
        self.addCleanup(self.clock.stop)
        load_sample()
        self.people = EmployeeProfile.objects.in_bulk(field_name="employee_id")

    def sign_in(self, code):
        self.client.force_login(self.people[code].user)

    def ask(self, code, start, end=None, length="full"):
        """Send a request through the real pages. Return the saved request."""
        self.sign_in(code)
        before = LeaveRequest.objects.count()
        duration, half = ("full", "") if length == "full" else ("half", length)
        self.request_leave(start, end, duration, half)
        self.assertEqual(LeaveRequest.objects.count(), before + 1, "the request was not saved")
        return LeaveRequest.objects.order_by("pk").last()

    def send_examples(self):
        return [self.ask(code, start, end, length) for _, code, start, end, length, *_ in EXAMPLES]

    def check_again(self, code, saved, client=None):
        self.sign_in(code)
        return (client or self.client).post(
            reverse("portal:leave_check_again", args=[saved.reference]), follow=True,
        )

    def summary(self, code):
        found = leave_check.balance_summary(self.people[code])
        return found["balance"], found["waiting"], found["available"]

    def days_and_reasons(self, saved):
        saved.refresh_from_db()
        return saved.status, saved.rule_check.days, saved.rule_check.reasons

    def set_detail(self, code, **values):
        EmployeeLeaveDetail.objects.filter(employee=self.people[code]).update(**values)

    def remove_hours(self, code, *weekdays):
        found = EmployeeWorkingHours.objects.filter(employee=self.people[code])
        (found.filter(weekday__in=weekdays) if weekdays else found).delete()

    def assert_missing(self, saved, *names):
        """Pending validation, nothing saved, and the exact words for what is missing."""
        saved.refresh_from_db()
        self.assertEqual(saved.status, WAITING_FOR_DETAIL)
        self.assertFalse(LeaveCheck.objects.filter(leave_request=saved).exists())
        self.assertEqual(leave_check.missing_details(saved), list(names))


NOW = datetime(2026, 12, 30, 4, 30, tzinfo=dt_timezone.utc)
JAN_11_NOW = datetime(2027, 1, 11, 4, 30, tzinfo=dt_timezone.utc)


class ExampleRequestTests(SampleCase):
    def test_each_example_gets_the_expected_days_status_and_reasons(self):
        for row, saved in zip(EXAMPLES, self.send_examples()):
            reference, code, start, end, length, days, status, reasons = row
            with self.subTest(reference):
                self.assertEqual((saved.reference, saved.employee.employee_id), (reference, code))
                self.assertEqual(
                    self.days_and_reasons(saved), (status, Decimal(days), reasons),
                )

    def test_balances_after_the_examples(self):
        self.send_examples()
        for code, expected in AFTER_EXAMPLES.items():
            with self.subTest(code):
                self.assertEqual(self.summary(code), tuple(map(Decimal, expected)))

    def test_a_free_holiday_inside_an_allowed_request_is_noted(self):  # LR09, BR-04
        saved = self.ask("E01", date(2027, 1, 14), date(2027, 1, 18))
        self.assertEqual(saved.rule_check.holiday_notes, [
            "Friday 15 January 2027 is a public holiday (Demo holiday C) and uses no leave.",
        ])


class MissingDetailTests(SampleCase):
    def test_C01_no_leave_balance(self):
        self.set_detail("E03", balance_days=None)
        saved = self.ask("E03", FEB_26)
        self.assert_missing(saved, "your leave balance")
        self.assertEqual(
            leave_check.missing_message(leave_check.missing_details(saved)),
            "This leave is not approved. It could not be checked, because your leave balance is "
            "not recorded. Ask your manager to have it added, then check again.",
        )

    def test_C02_no_job_type_says_nothing_about_the_rule(self):
        self.set_detail("E03", job_type="")
        self.assert_missing(self.ask("E03", FEB_26), "your job type")

    def test_C03_no_leave_rule_for_the_job_type(self):
        JobTypeLeaveRule.objects.filter(job_type="project_based").delete()
        self.assert_missing(self.ask("E03", FEB_26), "the leave rule for your job type")

    def test_C20_no_working_hours_at_all(self):
        self.remove_hours("E03")
        saved = self.ask("E03", FEB_26)
        self.assert_missing(saved, "your working hours")
        self.assertIn(
            "because your working hours are not recorded. Ask your manager to have them added",
            leave_check.missing_message(leave_check.missing_details(saved)),
        )

    def test_C21_a_missing_Friday_is_not_a_rest_day(self):
        self.remove_hours("E03", FRIDAY)
        self.assert_missing(self.ask("E03", FEB_26), "your working hours")

    def test_only_the_days_inside_the_dates_need_hours(self):  # Q13
        self.remove_hours("E03", 0, 1, 2, 3, 5, 6)
        saved = self.ask("E03", FEB_26)
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))

    def test_a_weekend_day_in_the_dates_needs_hours_too(self):  # Q13
        self.remove_hours("E01", 5)
        self.assert_missing(self.ask("E01", date(2027, 1, 9)), "your working hours")

    def test_a_holiday_without_hours_is_still_a_missing_detail(self):  # Q13
        self.remove_hours("E03", FRIDAY)
        self.assert_missing(self.ask("E03", date(2027, 1, 15)), "your working hours")

    def test_two_missing_details_are_both_named(self):
        self.set_detail("E03", job_type="", balance_days=None)
        saved = self.ask("E03", FEB_26)
        self.assert_missing(saved, "your job type", "your leave balance")
        self.assertEqual(
            leave_check.missing_message(leave_check.missing_details(saved)),
            "This leave is not approved. It could not be checked, because your job type and leave "
            "balance are not recorded. Ask your manager to have them added, then check again.",
        )

    def test_three_missing_details_are_listed_in_one_sentence(self):
        EmployeeLeaveDetail.objects.filter(employee=self.people["E03"]).delete()
        self.remove_hours("E03")
        saved = self.ask("E03", FEB_26)
        self.assertIn(
            "because your job type, leave balance and working hours are not recorded.",
            leave_check.missing_message(leave_check.missing_details(saved)),
        )

    def test_a_missing_rule_and_balance_keep_both_words_your(self):
        self.assertIn(
            "because the leave rule for your job type and your leave balance are not recorded.",
            leave_check.missing_message(["the leave rule for your job type", "your leave balance"]),
        )

    def test_the_balance_is_not_shown_as_0_when_it_is_not_recorded(self):
        self.set_detail("E03", balance_days=None)
        self.assertEqual(self.summary("E03"), (None, Decimal("0"), None))


class CheckAgainTests(SampleCase):
    def pending(self, on=FEB_26):
        """E03's request that could not be checked, because the balance was not recorded."""
        self.set_detail("E03", balance_days=None)
        return self.ask("E03", on)

    def test_C04_after_the_balance_is_added(self):
        saved = self.pending()
        self.set_detail("E03", balance_days=Decimal("5"))
        self.check_again("E03", saved)
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))

    def test_C22_it_still_works_after_the_leave_date_has_passed(self):  # Q14
        saved = self.pending(date(2027, 1, 8))
        self.now.return_value = JAN_11_NOW
        self.set_detail("E03", balance_days=Decimal("5"))
        self.check_again("E03", saved)
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))

    def test_it_can_end_in_a_refusal(self):
        saved = self.pending()
        self.set_detail("E03", balance_days=Decimal("0.5"))
        self.check_again("E03", saved)
        self.assertEqual(self.days_and_reasons(saved), (
            REFUSED, Decimal("1"), ["This request uses 1 day, but you have 0.5 days available."],
        ))

    def test_still_missing_saves_nothing(self):
        saved = self.pending()
        self.check_again("E03", saved)
        self.assert_missing(saved, "your leave balance")

    def test_a_checked_request_is_not_checked_again(self):
        saved = self.ask("E01", date(2027, 1, 8))
        self.set_detail("E01", balance_days=Decimal("0"))
        response = self.check_again("E01", saved)
        self.assertIn("already been checked", self.messages_of(response))
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))
        self.assertEqual(LeaveCheck.objects.count(), 1)

    def test_only_the_owner_can_check_again(self):
        saved = self.pending()
        self.set_detail("E03", balance_days=Decimal("5"))
        url = reverse("portal:leave_check_again", args=[saved.reference])
        for user in (self.people["E02"].user, self.people["E01"].manager.user):
            self.client.force_login(user)
            with self.subTest(user=user.username):
                self.assertEqual(self.client.post(url).status_code, 403)
        saved.refresh_from_db()
        self.assertEqual(saved.status, WAITING_FOR_DETAIL)

    def test_it_needs_post_and_the_csrf_token(self):
        saved = self.pending()
        url = reverse("portal:leave_check_again", args=[saved.reference])
        self.assertEqual(self.client.get(url).status_code, 405)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.people["E03"].user)
        self.assertEqual(strict.post(url).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(url), reverse("portal:sign_in"))


class RuleTests(SampleCase):
    def test_C05_exactly_the_limit_is_allowed(self):
        saved = self.ask("E01", date(2027, 2, 22), date(2027, 2, 26))
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("5"), []))

    def test_C06_one_day_over_the_limit_is_refused(self):
        saved = self.ask("E01", date(2027, 2, 22), date(2027, 3, 1))
        self.assertEqual(self.days_and_reasons(saved), (REFUSED, Decimal("6"), [
            "This request uses 6 days. Your job type (Permanent) allows at most 5 days per request.",
        ]))

    def test_C07_several_days_with_no_working_day(self):
        saved = self.ask("E01", date(2027, 2, 27), date(2027, 2, 28))
        self.assertEqual(self.days_and_reasons(saved), (REFUSED, Decimal("0"), [
            "These dates have no working days for you, so you do not need leave.",
        ]))

    def test_exactly_the_available_days_is_allowed(self):
        self.set_detail("E02", balance_days=Decimal("2"))
        saved = self.ask("E02", date(2027, 1, 18), date(2027, 1, 19))
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("2"), []))

    def test_no_working_day_is_the_only_reason(self):  # BR-08
        self.set_detail("E02", balance_days=Decimal("0"))
        saved = self.ask("E02", date(2027, 1, 15))
        self.assertEqual(len(self.days_and_reasons(saved)[2]), 1)

    def test_one_waiting_day_is_written_in_the_singular(self):
        self.set_detail("E01", balance_days=Decimal("1.5"))
        self.ask("E01", date(2027, 1, 8))
        saved = self.ask("E01", date(2027, 1, 11))
        self.assertEqual(self.days_and_reasons(saved)[2], [
            "This request uses 1 day, but you have 0.5 days available. "
            "Your balance is 1.5 days, and 1 day is in requests waiting for approval.",
        ])

    def test_a_lowered_balance_never_gives_less_than_0_available(self):
        self.ask("E01", date(2027, 1, 8))
        self.set_detail("E01", balance_days=Decimal("0.5"))
        self.assertEqual(self.summary("E01"), (Decimal("0.5"), Decimal("1"), Decimal("0")))

    def test_C08_the_balance_does_not_change(self):  # BR-10
        self.ask("E01", date(2027, 1, 8))
        self.assertEqual(self.summary("E01"), (Decimal("8"), Decimal("1"), Decimal("7")))

    def test_C09_a_refused_request_does_not_block_its_dates(self):  # BR-11
        self.ask("E01", date(2027, 1, 18), date(2027, 1, 25))
        saved = self.ask("E01", date(2027, 1, 18))
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))

    def test_C15_a_half_day_on_a_short_Friday(self):  # BR-04
        saved = self.ask("E02", date(2027, 1, 29), length="morning")
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("0.5"), []))

    def test_C16_C17_both_halves_then_the_full_day(self):  # BR-13
        for half in ("morning", "afternoon"):
            saved = self.ask("E01", date(2027, 1, 8), length=half)
            self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("0.5"), []))
        self.assertEqual(self.summary("E01")[1], Decimal("1"))
        response = self.request_leave(date(2027, 1, 8))
        self.assertContains(response, "This overlaps existing pending or approved leave.")
        self.assertEqual((LeaveRequest.objects.count(), LeaveCheck.objects.count()), (2, 2))

    def test_C14_the_same_request_sent_again(self):  # BR-14
        self.sign_in("E01")
        reviewed = self.review(date(2027, 1, 8))
        self.send(reviewed)
        self.set_detail("E01", balance_days=Decimal("0"))  # a second check would now refuse it
        response = self.send(reviewed)
        self.assertIn("It was not saved again.", self.messages_of(response))
        saved = LeaveRequest.objects.get()
        self.assertEqual(self.days_and_reasons(saved), (ALLOWED, Decimal("1"), []))
        self.assertEqual((LeaveCheck.objects.count(), self.summary("E01")[1]), (1, Decimal("1")))

    def test_a_saved_result_stays_when_the_balance_changes(self):
        saved = self.ask("E01", date(2027, 1, 8))
        self.set_detail("E01", balance_days=Decimal("1"))
        check = LeaveCheck.objects.get(leave_request=saved)
        self.assertEqual(
            (check.job_type, check.days, check.limit_days, check.balance_days, check.waiting_days),
            ("permanent", Decimal("1"), Decimal("5"), Decimal("8"), Decimal("0")),
        )
        self.assertEqual(check.checked_at, NOW)


class AccessTests(SampleCase):
    """C10 to C12. The list of requests on the Leave page itself comes with the Stage 4 pages."""

    def test_C10_C11_each_employee_opens_only_their_own_requests(self):
        saved = self.send_examples()
        self.sign_in("E02")
        own = []
        for request in saved:
            response = self.client.get(reverse("portal:leave_result", args=[request.reference]))
            if response.status_code == 200:
                request.refresh_from_db()
                self.assertContains(response, request.get_status_display())
                own.append(request.reference)
            else:
                self.assertEqual(response.status_code, 403)
        self.assertEqual(own, ["LR06", "LR10", "LR12", "LR13", "LR14"])

    def test_C12_a_manager_cannot_open_the_leave_page(self):
        self.client.force_login(self.people["E01"].manager.user)
        self.assertEqual(self.client.get(reverse("portal:leave")).status_code, 403)


class FailedCheckTests(SampleCase):
    def fail_the_status_change(self):
        """The database refuses the last write, after the check result is already inserted."""
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE TRIGGER fail_pb07_test BEFORE UPDATE ON portal_leaverequest "
                "BEGIN SELECT RAISE(ABORT, 'simulated failure'); END"
            )

    def test_a_failed_check_saves_no_request_and_no_result(self):  # BR-13
        self.sign_in("E01")
        reviewed = self.review(date(2027, 1, 8))
        self.fail_the_status_change()
        response = self.send(reviewed)
        self.assertContains(response, "The request could not be saved.")
        self.assertEqual((LeaveRequest.objects.count(), LeaveCheck.objects.count()), (0, 0))

    def test_a_failed_check_again_changes_nothing(self):
        self.set_detail("E03", balance_days=None)
        saved = self.ask("E03", FEB_26)
        self.set_detail("E03", balance_days=Decimal("5"))
        self.fail_the_status_change()
        response = self.check_again("E03", saved)
        self.assertIn("could not be checked", self.messages_of(response))
        saved.refresh_from_db()
        self.assertEqual((saved.status, LeaveCheck.objects.count()), (WAITING_FOR_DETAIL, 0))


class CountingTests(SampleCase):
    def test_the_count_matches_counting_day_by_day(self):  # BR-04
        hours = {0: 0, 1: 8, 2: 8, 3: 0, 4: 4, 5: 6, 6: 0}  # a mixed week
        monday = date(2027, 1, 11)  # the sample holiday of 15 January falls inside
        holidays = set(PublicHoliday.objects.values_list("date", flat=True))
        for first in range(7):
            for length in range(1, 24):
                start = monday + timedelta(days=first)
                days = [start + timedelta(days=number) for number in range(length)]
                expected = sum(1 for day in days if day not in holidays and hours[day.weekday()] > 0)
                leave = LeaveRequest(
                    start_date=start, end_date=days[-1], duration=LeaveDuration.FULL,
                )
                with self.subTest(start=start, length=length):
                    self.assertEqual(leave_check.count_days(leave, hours)[0], expected)

    def test_a_very_long_request_is_refused_with_the_normal_reasons(self):
        self.sign_in("E01")
        reviewed = self.review(date(2027, 3, 1), date(9999, 12, 31))
        began = perf_counter()
        self.send(reviewed)
        seconds = perf_counter() - began
        saved = LeaveRequest.objects.get()
        # 2080015 is the Monday to Friday count of those dates, made day by day.
        self.assertEqual(self.days_and_reasons(saved), (REFUSED, Decimal("2080015"), [
            "This request uses 2080015 days. Your job type (Permanent) allows at most 5 days per request.",
            "This request uses 2080015 days, but you have 8 days available.",
        ]))
        self.assertLess(seconds, 2, "the write lock is held while the days are counted")

    def test_the_longest_possible_count_can_be_saved(self):
        EmployeeWorkingHours.objects.filter(employee=self.people["E01"]).update(working_hours=8)
        saved = self.ask("E01", date(2027, 3, 1), date(9999, 12, 31))
        expected = (date(9999, 12, 31) - date(2027, 3, 1)).days + 1
        self.assertEqual(self.days_and_reasons(saved)[:2], (REFUSED, Decimal(expected)))


class WordingTests(SampleCase):
    def test_days_are_written_as_1_day_0_5_days_and_2_days(self):
        written = [leave_check.days_text(Decimal(value)) for value in ("1.0", "0.5", "2.0", "0", "10.0")]
        self.assertEqual(written, ["1 day", "0.5 days", "2 days", "0 days", "10 days"])
