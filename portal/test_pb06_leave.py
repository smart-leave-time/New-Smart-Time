"""PB-06 · Request leave. F and D numbers are the rows of PB06-Sample-Data.xlsx v0.3.

The clock is fixed at the workbook's Wednesday 30 December 2026, 10:00 in Sri Lanka.
"""

from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connection, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    EmployeeProfile, LeaveDuration, LeaveHalf, LeaveRequest, LeaveStatus, ManagerProfile, Timesheet,
)

NOW = datetime(2026, 12, 30, 4, 30, tzinfo=dt_timezone.utc)
JAN_8 = date(2027, 1, 8)


class LeaveCase(TestCase):
    def setUp(self):
        self.clock = patch("django.utils.timezone.now", return_value=NOW)
        self.now = self.clock.start()
        self.addCleanup(self.clock.stop)
        users = get_user_model().objects
        self.manager = ManagerProfile.objects.create(manager_id="M01", user=users.create_user("M01"))
        self.ravi = EmployeeProfile.objects.create(
            employee_id="E01", user=users.create_user("E01"), manager=self.manager,
        )
        self.maya = EmployeeProfile.objects.create(
            employee_id="E02", user=users.create_user("E02"), manager=self.manager,
        )
        self.client.force_login(self.ravi.user)

    # The employee's steps.
    def words(self, text, client=None):
        return (client or self.client).post(reverse("portal:leave"), {"action": "words", "text": text})

    def dates(self, start, end=None, client=None):
        return (client or self.client).post(reverse("portal:leave"), {
            "action": "dates", "start": str(start), "end": str(end or start),
        })

    def review(self, start, end=None, client=None):
        response = self.dates(start, end, client)
        self.assertTemplateUsed(response, "portal/leave_review.html")
        return {name: str(response.context[name]) for name in ("token", "start_value", "end_value")}

    def send(self, reviewed, duration="full", half="", client=None, action="send", **changed):
        data = {
            "action": action, "token": reviewed["token"], "start": reviewed["start_value"],
            "end": reviewed["end_value"], "duration": duration, "half": half, **changed,
        }
        return (client or self.client).post(reverse("portal:leave_send"), data, follow=True)

    def request_leave(self, start, end=None, duration="full", half="", client=None):
        return self.send(self.review(start, end, client), duration, half, client)

    def saved(self, **filters):
        return LeaveRequest.objects.filter(**filters)

    def messages_of(self, response):
        return " ".join(str(message) for message in response.context["messages"])


class InputTests(LeaveCase):
    def test_start_page_offers_words_and_the_date_picker(self):
        response = self.client.get(reverse("portal:leave"))
        self.assertContains(response, "When do you want leave?")
        self.assertContains(response, 'type="date"', count=2)

    def test_leave_is_an_employee_menu_item(self):
        link = f'href="{reverse("portal:leave")}"'
        self.assertContains(self.client.get(reverse("portal:employee")), link)
        self.client.force_login(self.manager.user)
        self.assertNotContains(self.client.get(reverse("portal:manager")), link)

    def test_clear_words_reach_the_review_with_full_dates_and_save_nothing(self):  # AC-1, AC-3
        response = self.words("next Friday off")
        self.assertTemplateUsed(response, "portal/leave_review.html")
        self.assertContains(response, "Friday 8 January 2027")
        self.assertContains(response, "next Friday off")
        self.assertNotContains(response, "checked")  # no duration was said, so none is chosen
        self.assertFalse(self.saved().exists())

    def test_said_duration_is_filled_in_but_still_needs_sending(self):
        response = self.words("tomorrow morning off")
        self.assertContains(response, 'value="half" checked')
        self.assertContains(response, 'value="morning" checked')
        self.assertFalse(self.saved().exists())

    def test_unclear_words_ask_one_question_then_accept_the_answer(self):  # AC-2
        asked = self.words("a day off next week")
        self.assertContains(asked, "Which day next week, 4 to 8 January 2027?")
        self.assertContains(asked, "a day off next week")
        response = self.client.post(reverse("portal:leave"), {
            "action": "answer", "answer": "Thursday", "context": asked.context["context"],
        })
        self.assertContains(response, "Thursday 7 January 2027")

    def test_F07_still_unclear_opens_the_date_picker(self):
        asked = self.words("early January")
        response = self.client.post(reverse("portal:leave"), {
            "action": "answer", "answer": "the first part", "context": asked.context["context"],
        })
        self.assertTemplateUsed(response, "portal/leave.html")
        self.assertContains(response, "We could not work out the dates")
        self.assertContains(response, 'type="date"')
        self.assertFalse(self.saved().exists())

    def test_altered_question_context_is_not_used(self):
        response = self.client.post(reverse("portal:leave"), {
            "action": "answer", "answer": "Thursday", "context": "made-up",
        })
        self.assertContains(response, "Please start again")

    def test_date_picker_checks(self):
        cases = [
            ("D05", date(2027, 1, 13), date(2027, 1, 11), "The end date is before the start date"),
            ("D08", date(2026, 12, 29), date(2026, 12, 29), "29 December 2026 has passed"),
            ("impossible", "2027-02-30", "2027-02-30", "Choose a real start date and end date"),
            ("empty", "", "", "Choose a real start date and end date"),
        ]
        for case, start, end, message in cases:
            with self.subTest(case=case):
                response = self.dates(start, end)
                self.assertTemplateUsed(response, "portal/leave.html")
                self.assertContains(response, message)

    def test_D09_today_is_allowed(self):
        self.assertContains(self.dates(date(2026, 12, 30)), "Wednesday 30 December 2026")

    def test_D04_weekends_inside_a_range_are_kept(self):
        response = self.request_leave(JAN_8, date(2027, 1, 11))
        leave = self.saved().get()
        self.assertEqual((leave.start_date, leave.end_date), (JAN_8, date(2027, 1, 11)))
        self.assertContains(response, "Monday 11 January 2027")

    def test_D07_several_days_offer_no_half_day(self):
        response = self.dates(date(2027, 1, 11), date(2027, 1, 13))
        self.assertContains(response, "Full days")
        self.assertNotContains(response, 'value="half"')

    def test_sri_lanka_date_is_used_just_after_midnight(self):
        self.now.return_value = datetime(2026, 12, 30, 19, 0, tzinfo=dt_timezone.utc)  # 31 Dec, 00:30
        self.assertContains(self.dates(date(2026, 12, 30)), "30 December 2026 has passed")


class SendTests(LeaveCase):
    def test_F02_send_saves_one_pending_validation_request(self):
        response = self.request_leave(JAN_8)
        leave = self.saved().get()
        self.assertEqual(
            (leave.employee, leave.start_date, leave.end_date, leave.duration, leave.half, leave.status),
            (self.ravi, JAN_8, JAN_8, LeaveDuration.FULL, "", LeaveStatus.PENDING_VALIDATION),
        )
        self.assertContains(response, "Pending validation")
        self.assertContains(response, leave.reference)
        self.assertContains(response, "30 December 2026, 10:00")

    def test_references_follow_the_sample_convention(self):
        self.request_leave(JAN_8)
        self.request_leave(date(2027, 1, 12))
        self.assertEqual(
            list(self.saved().order_by("pk").values_list("reference", flat=True)), ["LR04", "LR05"],
        )

    def test_F01_cancel_saves_nothing(self):
        reviewed = self.review(JAN_8)
        response = self.send(reviewed, action="cancel")
        self.assertIn("Nothing was saved", self.messages_of(response))
        self.assertFalse(self.saved().exists())
        # The cancelled review cannot be sent afterwards, for example with the Back button.
        self.assertIn("no longer current", self.messages_of(self.send(reviewed)))
        self.assertFalse(self.saved().exists())

    def test_F04_changing_dates_needs_a_fresh_review(self):
        old = self.review(JAN_8)
        picker = self.send(old, action="change")
        self.assertTemplateUsed(picker, "portal/leave.html")
        self.assertContains(picker, 'value="2027-01-08"')
        self.assertIn("no longer current", self.messages_of(self.send(old)))
        self.request_leave(date(2027, 1, 7))
        self.assertEqual(self.saved().get().start_date, date(2027, 1, 7))

    def test_F03_sending_twice_saves_once(self):
        reviewed = self.review(JAN_8)
        first = self.send(reviewed)
        second = self.send(reviewed)
        self.assertEqual(self.saved().count(), 1)
        self.assertEqual(first.redirect_chain, second.redirect_chain)
        self.assertIn("already saved", self.messages_of(second))

    def test_F19_the_same_submission_still_answers_after_the_date_has_passed(self):
        reviewed = self.review(JAN_8)
        first = self.send(reviewed)
        self.now.return_value = datetime(2027, 1, 9, 4, 30, tzinfo=dt_timezone.utc)
        self.client.force_login(self.ravi.user)
        again = self.send(reviewed)
        self.assertEqual(again.redirect_chain, first.redirect_chain)
        self.assertEqual(self.saved().count(), 1)

    def test_F21_a_new_submission_for_a_past_date_is_refused(self):
        reviewed = self.review(JAN_8)
        self.now.return_value = datetime(2027, 1, 9, 4, 30, tzinfo=dt_timezone.utc)
        self.client.force_login(self.ravi.user)
        response = self.send(reviewed)
        self.assertContains(response, "8 January 2027 has passed")
        self.assertFalse(self.saved().exists())

    def test_F20_same_submission_with_another_duration_is_rejected(self):
        reviewed = self.review(JAN_8)
        self.send(reviewed)
        response = self.send(reviewed, duration="half", half="morning")
        self.assertIn("already used", self.messages_of(response))
        self.assertEqual(self.saved().get().duration, LeaveDuration.FULL)

    def test_F16_altered_values_are_rejected(self):
        reviewed = self.review(JAN_8)
        for changed in ({"start": "2027-01-07"}, {"end": "2027-01-12"}, {"token": reviewed["token"] + "x"}):
            with self.subTest(changed=list(changed)):
                response = self.send(reviewed, **changed)
                self.assertIn("Nothing was saved", self.messages_of(response))
                self.assertFalse(self.saved().exists())

    def test_F16_a_review_cannot_be_sent_as_another_employee(self):
        reviewed = self.review(JAN_8)
        other = Client()
        other.force_login(self.maya.user)
        response = self.send(reviewed, client=other, employee=self.ravi.pk)
        self.assertIn("Nothing was saved", self.messages_of(response))
        self.assertFalse(self.saved().exists())

    def test_employee_fields_from_the_browser_are_ignored(self):
        self.send(self.review(JAN_8), employee=self.maya.pk, employee_id="E02", status="approved")
        leave = self.saved().get()
        self.assertEqual((leave.employee, leave.status), (self.ravi, LeaveStatus.PENDING_VALIDATION))

    def test_F15_D06_duration_and_half_are_required(self):
        reviewed = self.review(JAN_8)
        for duration, half in (("", ""), ("half", ""), ("half", "night"), ("weeks", "")):
            with self.subTest(duration=duration, half=half):
                response = self.send(reviewed, duration=duration, half=half)
                self.assertContains(response, "Choose full day or half day")
                self.assertTemplateUsed(response, "portal/leave_review.html")
                self.assertFalse(self.saved().exists())
        self.send(reviewed, duration="half", half="afternoon")  # the same review can then be sent
        self.assertEqual(self.saved().get().half, LeaveHalf.AFTERNOON)

    def test_a_half_left_ticked_on_the_page_is_dropped_for_a_full_day(self):
        self.send(self.review(JAN_8), duration="full", half="morning")
        leave = self.saved().get()
        self.assertEqual((leave.duration, leave.half), (LeaveDuration.FULL, ""))

    def test_half_day_for_several_days_cannot_be_sent(self):
        reviewed = self.review(date(2027, 1, 11), date(2027, 1, 13))
        response = self.send(reviewed, duration="half", half="morning")
        self.assertContains(response, "Half day is only for one date")
        self.assertFalse(self.saved().exists())

    def test_busy_database_saves_nothing_and_can_be_sent_again(self):
        reviewed = self.review(JAN_8)
        with patch("portal.leave.write_lock", side_effect=OperationalError("database is locked")), \
                patch("portal.views.wait_to_retry"):
            response = self.send(reviewed)
        self.assertContains(response, "database is busy")
        self.assertFalse(self.saved().exists())
        self.send(reviewed)
        self.assertEqual(self.saved().count(), 1)

    def test_F17_nothing_else_changes_and_the_manager_has_nothing_to_decide(self):
        sheet = Timesheet.objects.create(
            timesheet_id="TS90", employee=self.ravi, week_start=date(2027, 1, 4), total_hours=6,
        )
        before = Timesheet.objects.values().get(pk=sheet.pk)
        self.request_leave(JAN_8)
        self.assertEqual(Timesheet.objects.values().get(pk=sheet.pk), before)
        self.assertEqual(Timesheet.objects.count(), 1)
        self.client.force_login(self.manager.user)
        # Not checked by PB-07 yet, so PB-09 does not offer it for a decision.
        self.assertNotContains(self.client.get(reverse("portal:manager")), "waiting for your decision", status_code=200)


class OverlapTests(LeaveCase):
    def existing(self, start, end=None, duration="full", half="", status="pending_validation",
                 employee=None):
        return LeaveRequest.objects.create(
            reference=f"LR{LeaveRequest.objects.count() + 10}", employee=employee or self.ravi,
            submission_id=uuid4(), start_date=start, end_date=end or start,
            duration=duration, half=half, status=status,
        )

    def test_portions_of_one_day(self):  # F05, F06, F11, F12
        full, morning, afternoon = ("full", ""), ("half", "morning"), ("half", "afternoon")
        cases = [
            (full, full, False), (full, morning, False), (full, afternoon, False),
            (morning, full, False), (afternoon, full, False),
            (morning, morning, False), (afternoon, afternoon, False),
            (morning, afternoon, True), (afternoon, morning, True),
        ]
        for offset, (first, second, allowed) in enumerate(cases):
            day = date(2027, 3, 1 + offset)
            with self.subTest(first=first, second=second):
                self.request_leave(day, duration=first[0], half=first[1])
                response = self.request_leave(day, duration=second[0], half=second[1])
                self.assertEqual(self.saved(start_date=day).count(), 2 if allowed else 1)
                if not allowed:
                    self.assertContains(response, "This overlaps existing pending or approved leave")

    def test_F13_a_partly_overlapping_range_is_refused_whole(self):
        self.request_leave(date(2027, 1, 11), date(2027, 1, 13))
        for start, end in ((13, 15), (9, 11), (12, 12), (8, 20), (11, 13)):
            with self.subTest(start=start, end=end):
                response = self.request_leave(date(2027, 1, start), date(2027, 1, end))
                self.assertContains(response, "This overlaps")
                self.assertContains(response, 'type="date"')
        self.assertEqual(self.saved().count(), 1)
        self.request_leave(date(2027, 1, 14), date(2027, 1, 15))  # next to it is fine
        self.assertEqual(self.saved().count(), 2)

    def test_F14_pending_and_approved_leave_block(self):
        for offset, status in enumerate(("pending_validation", "pending_approval", "approved")):
            day = date(2027, 2, 1 + offset)
            with self.subTest(status=status):
                self.existing(day, status=status)
                self.assertContains(self.request_leave(day), "This overlaps")

    def test_refused_rejected_and_cancelled_leave_do_not_block(self):
        for offset, status in enumerate(("refused", "rejected", "cancelled")):
            day = date(2027, 2, 8 + offset)
            with self.subTest(status=status):
                self.existing(day, status=status)
                self.request_leave(day)
                self.assertEqual(self.saved(start_date=day).count(), 2)

    def test_another_employees_leave_is_not_an_overlap(self):
        self.existing(JAN_8, employee=self.maya)
        self.request_leave(JAN_8)
        self.assertEqual(self.saved(employee=self.ravi).count(), 1)


class AccessTests(LeaveCase):
    def pages(self):
        return [
            ("get", reverse("portal:leave")), ("post", reverse("portal:leave")),
            ("post", reverse("portal:leave_send")), ("get", reverse("portal:leave_result", args=["LR04"])),
        ]

    def test_F10_signed_out_visitor_gets_the_sign_in_page(self):
        self.client.logout()
        for method, url in self.pages():
            with self.subTest(url=url, method=method):
                self.assertRedirects(getattr(self.client, method)(url), reverse("portal:sign_in"))

    def test_F09_managers_and_accounts_without_a_role_are_refused(self):
        other = get_user_model().objects.create_user("no-role")
        for user in (self.manager.user, other):
            self.client.force_login(user)
            for method, url in self.pages():
                with self.subTest(user=user.username, url=url, method=method):
                    self.assertEqual(getattr(self.client, method)(url).status_code, 403)
        self.assertFalse(self.saved().exists())

    def test_inactive_employee_cannot_send_a_review_made_earlier(self):
        reviewed = self.review(JAN_8)
        self.ravi.user.is_active = False
        self.ravi.user.save()
        response = self.send(reviewed)
        self.assertEqual(response.redirect_chain[0][0], reverse("portal:sign_in"))
        self.assertFalse(self.saved().exists())

    def test_F08_another_employee_cannot_see_the_request(self):
        self.request_leave(JAN_8)
        url = reverse("portal:leave_result", args=[self.saved().get().reference])
        self.client.force_login(self.maya.user)
        forbidden = self.client.get(url)
        self.assertEqual(forbidden.status_code, 403)
        self.assertNotIn("January", forbidden.content.decode())
        missing = self.client.get(reverse("portal:leave_result", args=["LR99"]))
        self.assertEqual(missing.status_code, 403)

    def test_forms_need_the_csrf_token(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.ravi.user)
        for url in (reverse("portal:leave"), reverse("portal:leave_send")):
            with self.subTest(url=url):
                self.assertEqual(strict.post(url, {"action": "words"}).status_code, 403)

    def test_send_needs_post(self):
        self.assertEqual(self.client.get(reverse("portal:leave_send")).status_code, 405)


class DatabaseRuleTests(LeaveCase):
    """The same rules in the model and in SQLite, for writes that do not come from the page."""

    def row(self, **changes):
        values = {
            "reference": f"LR{uuid4().hex[:6]}", "employee": self.ravi, "submission_id": uuid4(),
            "start_date": JAN_8, "end_date": JAN_8, "duration": "full", "half": "",
        }
        return LeaveRequest(**{**values, **changes})

    def test_model_and_database_reject_impossible_records(self):
        bad = [
            {"end_date": date(2027, 1, 7)}, {"duration": "half", "half": ""},
            {"duration": "full", "half": "morning"}, {"status": "waiting"},
            {"duration": "half", "half": "morning", "end_date": date(2027, 1, 9)},
        ]
        for changes in bad:
            with self.subTest(changes=changes):
                with self.assertRaises(ValidationError):
                    self.row(**changes).save()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    LeaveRequest.objects.bulk_create([self.row(**changes)])

    def test_one_submission_id_per_employee(self):
        submission = uuid4()
        self.row(submission_id=submission).save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            LeaveRequest.objects.bulk_create([
                self.row(submission_id=submission, start_date=date(2027, 2, 1), end_date=date(2027, 2, 1)),
            ])

    def test_database_blocks_overlap_on_insert_and_update(self):
        self.row().save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            LeaveRequest.objects.bulk_create([self.row()])
        refused = self.row(status="refused")
        refused.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            LeaveRequest.objects.filter(pk=refused.pk).update(status="approved")
        # A later story moves the first request on. It must not clash with itself.
        LeaveRequest.objects.filter(status="pending_validation").update(status="pending_approval")

    def test_the_lock_is_taken_before_anything_is_read(self):
        reviewed = self.review(JAN_8)
        queries = []

        def record(execute, sql, params, many, context):
            queries.append(sql)
            return execute(sql, params, many, context)

        with connection.execute_wrapper(record):
            self.send(reviewed)
        leave_work = [sql for sql in queries if "portal_leaverequest" in sql or "WHERE 0" in sql]
        self.assertIn("WHERE 0", leave_work[0])
