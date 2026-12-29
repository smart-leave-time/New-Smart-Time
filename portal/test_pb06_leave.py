"""PB-06 · Pages, sending and storage. F and D numbers are rows of PB06-Sample-Data.xlsx (v0.3)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, connections, transaction
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from .leave import NOT_CONFIRMED, REVIEW_AGAIN, review_token
from .models import (
    LEAVE_OVERLAP, SRI_LANKA, EmployeeProfile, LeaveRequest, LeaveStatus, ManagerProfile, Timesheet,
)

LEAVE, SEND = reverse("portal:leave"), reverse("portal:leave_send")


def people(case):
    users = get_user_model().objects
    case.manager = ManagerProfile.objects.create(manager_id="M01", user=users.create_user("M01"))
    case.e01, case.e02 = (EmployeeProfile.objects.create(
        employee_id=code, user=users.create_user(code), manager=case.manager) for code in ("E01", "E02"))


class LeaveCase(TestCase):
    def setUp(self):
        people(self)
        self.set_clock(datetime(2026, 12, 30, 10, tzinfo=SRI_LANKA))
        self.client.force_login(self.e01.user)

    def set_clock(self, now):
        clock = patch("django.utils.timezone.now", return_value=now)
        clock.start()
        self.addCleanup(clock.stop)

    def step(self, name, **data):
        return self.client.post(LEAVE, {"step": name, **data})

    def review(self, words):
        response = self.step("words", words=words)
        self.assertTemplateUsed(response, "portal/leave_check.html")
        return response.context["token"]

    def send(self, token, duration="full", half="", client=None):
        return (client or self.client).post(SEND, {"review": token, "duration": duration, "half": half})

    def saved(self):
        return list(LeaveRequest.objects.order_by("pk").values_list(
            "request_id", "employee__employee_id", "start_date", "end_date", "portion", "status"))


class RequestPageTests(LeaveCase):
    def test_words_open_the_review_and_save_nothing(self):
        response = self.step("words", words="next Friday off")
        self.assertContains(response, "Friday 8 January 2027")
        self.assertContains(response, "“next Friday off”")
        self.assertNotContains(response, " checked")
        self.assertEqual(self.saved(), [])

    def test_words_prefill_only_what_they_say(self):
        response = self.step("words", words="tomorrow morning off")
        self.assertContains(response, 'value="half" checked')
        self.assertContains(response, 'value="morning" checked')
        response = self.step("words", words="half day on 20 January")
        self.assertContains(response, 'value="half" checked')
        self.assertNotContains(response, 'value="morning" checked')

    def test_several_days_offer_full_days_only(self):
        response = self.step("words", words="11 to 13 January")
        self.assertContains(response, "Monday 11 January 2027")
        self.assertContains(response, "Wednesday 13 January 2027")
        self.assertNotContains(response, 'value="half"')

    def test_one_question_then_the_date_picker(self):
        response = self.step("words", words="early January")
        self.assertContains(response, "Which dates in January?")
        response = self.step("answer", words="early January", answer="the first part")  # F07
        self.assertContains(response, "We could not work out the dates")
        self.assertContains(response, 'name="start_date"')
        self.assertNotContains(response, 'name="words"')
        self.assertEqual(self.saved(), [])

    def test_answer_by_option_and_by_words(self):
        for answer in ({"option": "2027-01-07"}, {"answer": "Thursday"}):
            response = self.step("answer", words="a day off next week", **answer)
            self.assertContains(response, "Thursday 7 January 2027")
        self.assertContains(self.step("answer", words="a day off next week"), "Answer the question")

    def test_empty_long_and_unsafe_words(self):
        self.assertContains(self.step("words", words=" "), "Type when you want leave, or choose the dates.")
        self.assertContains(self.step("words", words="x" * 201), "at most 200 characters")
        response = self.step("words", words="<script>x</script>")
        self.assertNotContains(response, "<script>x")

    def test_date_picker_d01_to_d09(self):
        for start, end, text in (
            ("2027-01-08", "2027-01-08", "Friday 8 January 2027"),
            ("2027-01-08", "2027-01-11", "Monday 11 January 2027"),
            ("2026-12-30", "2026-12-30", "Wednesday 30 December 2026"),
            ("2027-01-13", "2027-01-11", "The end date is before the start date"),
            ("2026-12-29", "2026-12-29", "29 December 2026 has passed"),
            ("", "2027-01-11", "Choose a start date"),
            ("2027-02-30", "2027-03-01", "Enter a valid date"),
        ):
            with self.subTest(start=start, end=end):
                self.assertContains(self.step("dates", start_date=start, end_date=end), text)
        self.assertEqual(self.saved(), [])

    def test_change_dates_needs_a_fresh_review(self):  # F04
        token = self.review("8 January")
        response = self.step("change", review=token)
        self.assertContains(response, 'value="2027-01-08"', count=2)
        response = self.step("dates", start_date="2027-01-07", end_date="2027-01-07")
        self.send(response.context["token"])
        self.assertEqual([row[2] for row in self.saved()], [date(2027, 1, 7)])

    def test_access(self):  # F08, F09, F10
        saved = self.send(self.review("8 January")).url
        other = Client()
        other.force_login(self.e02.user)
        self.assertEqual(other.get(saved).status_code, 403)
        self.assertEqual(other.get(saved).content.replace(b"LR04", b""),
                         other.get(saved.replace("LR04", "LR99")).content.replace(b"LR99", b""))
        self.assertNotContains(other.get(LEAVE), "LR04")
        other.force_login(self.manager.user)
        for url in (LEAVE, saved):
            self.assertEqual(other.get(url).status_code, 403)
        self.assertEqual(other.post(SEND).status_code, 403)
        self.assertNotContains(other.get(reverse("portal:manager")), "Leave</a>")
        self.assertRedirects(Client().get(LEAVE), reverse("portal:sign_in"))
        self.assertEqual(self.client.get(SEND).status_code, 405)


class SendTests(LeaveCase):
    def test_saved_once_as_pending_validation(self):  # F02, F03, F17
        token = self.review("next Friday off")
        first, second = self.send(token), self.send(token)
        self.assertEqual(first.url, second.url)
        self.assertEqual(self.saved(), [
            ("LR04", "E01", date(2027, 1, 8), date(2027, 1, 8), "full", "pending_validation")])
        page = self.client.get(first.url)
        self.assertContains(page, "Pending validation")
        self.assertContains(page, "30 Dec 2026 at 10:00")
        self.assertContains(self.client.get(LEAVE), "LR04")
        self.assertEqual(Timesheet.objects.count(), 0)

    def test_duration_is_required(self):  # D06, D07, F15
        token = self.review("8 January")
        for duration, half in (("", ""), ("half", ""), ("half", "evening"), ("week", "")):
            self.assertContains(self.send(token, duration, half), "Choose full day or half day.")
        several = self.review("11 to 13 January")
        self.assertContains(self.send(several, "half", "morning"), "A half day is for one date.")
        self.assertEqual(self.saved(), [])

    def test_morning_and_afternoon_can_share_a_date(self):  # F06, F12
        self.send(self.review("tomorrow"), "half", "morning")
        self.assertContains(self.send(self.review("tomorrow")), LEAVE_OVERLAP)
        self.send(self.review("tomorrow"), "half", "afternoon")
        self.assertEqual([row[4] for row in self.saved()], ["morning", "afternoon"])

    def test_overlaps_are_refused_whole(self):  # F05, F11, F13, F14
        self.send(self.review("11 to 13 January"))
        for words, duration, half in (("12 January", "full", ""), ("13 January", "half", "morning"),
                                      ("13 to 15 January", "full", "")):
            self.assertContains(self.send(self.review(words), duration, half), LEAVE_OVERLAP)
        other = Client()
        other.force_login(self.e02.user)
        self.send(review_token(self.e02, date(2027, 1, 12), date(2027, 1, 12)), client=other)
        self.assertEqual([row[1] for row in self.saved()], ["E01", "E02"])
        for status, count in ((LeaveStatus.APPROVED, 2), (LeaveStatus.REJECTED, 3)):
            LeaveRequest.objects.filter(request_id="LR04").update(status=status)
            self.send(self.review("12 January"))
            self.assertEqual(LeaveRequest.objects.count(), count)

    def test_changed_details_are_refused(self):  # F16, F20
        token = self.review("8 January")
        other = review_token(self.e02, date(2027, 1, 8), date(2027, 1, 8))
        for bad in ("", token[:-1], "x" + token, other):
            self.assertContains(self.send(bad), REVIEW_AGAIN)
        self.assertEqual(self.saved(), [])
        submission = uuid4()
        self.send(review_token(self.e01, date(2027, 1, 8), date(2027, 1, 8), submission))
        changed = review_token(self.e01, date(2027, 1, 7), date(2027, 1, 7), submission)
        self.assertContains(self.send(changed), REVIEW_AGAIN)
        same = review_token(self.e01, date(2027, 1, 8), date(2027, 1, 8), submission)
        self.assertContains(self.send(same, "half", "morning"), REVIEW_AGAIN)
        self.assertEqual(len(self.saved()), 1)

    def test_replay_works_after_the_date_but_a_new_request_does_not(self):  # F19, F21
        token, late = self.review("8 January"), self.review("8 January")
        first = self.send(token)
        LeaveRequest.objects.update(status=LeaveStatus.REFUSED)  # So only the date can stop `late`.
        self.set_clock(datetime(2027, 1, 9, 9, tzinfo=SRI_LANKA))
        self.assertEqual(self.send(token).url, first.url)
        self.assertContains(self.send(late), "8 January 2027 has passed")
        self.assertEqual(len(self.saved()), 1)

    def test_inactive_employee_cannot_send(self):
        token = self.review("8 January")
        get_user_model().objects.filter(pk=self.e01.user_id).update(is_active=False)
        self.assertRedirects(self.send(token), reverse("portal:sign_in"))
        self.assertEqual(self.saved(), [])

    def test_busy_database_keeps_the_review(self):
        token = self.review("8 January")
        with patch("portal.views.save_request", side_effect=OperationalError("database is locked")), \
                patch("portal.views.sleep"), self.assertLogs("portal.views", "WARNING"):
            response = self.send(token)
        self.assertContains(response, NOT_CONFIRMED)
        self.send(response.context["token"])
        self.assertEqual(len(self.saved()), 1)


class StorageTests(LeaveCase):
    def request(self, **values):
        return LeaveRequest(**{
            "request_id": f"T{uuid4().hex[:8]}", "employee": self.e01, "submission_id": uuid4(),
            "start_date": date(2027, 1, 11), "end_date": date(2027, 1, 13), "portion": "full", **values,
        })

    def test_model_rules(self):
        self.request().save()
        for values in (
            {}, {"start_date": date(2027, 1, 13), "end_date": date(2027, 1, 11)},
            {"start_date": date(2027, 2, 1), "end_date": date(2027, 2, 2), "portion": "morning"},
            {"start_date": date(2027, 2, 1), "end_date": date(2027, 2, 1), "status": "approved"},
        ):
            with self.subTest(values), self.assertRaises(ValidationError):
                self.request(**values).save()
        saved = LeaveRequest.objects.get()
        saved.end_date = date(2027, 1, 12)
        with self.assertRaises(ValidationError):
            saved.save()

    def test_database_rules_hold_without_the_model(self):
        self.request().save()
        rejected = self.request(status="rejected")
        LeaveRequest.objects.bulk_create([rejected])
        rows = LeaveRequest.objects
        for write in (
            lambda: rows.bulk_create([self.request()]),
            lambda: rows.bulk_create([self.request(
                start_date=date(2027, 2, 1), end_date=date(2027, 2, 2), portion="morning")]),
            lambda: rows.filter(status="rejected").update(status="approved"),
            lambda: rows.filter(status="rejected").update(end_date=date(2027, 1, 20)),
            lambda: rows.filter(status="rejected").update(employee=self.e02),
        ):
            with self.assertRaises(IntegrityError), transaction.atomic():
                write()
        rows.filter(status="pending_validation").update(status="pending_approval")


class ConcurrentLeaveTests(TransactionTestCase):
    def test_overlapping_requests_sent_together_save_one(self):  # F18
        people(self)
        barrier = Barrier(2, timeout=15)

        def post(token):
            client = Client()
            client.force_login(self.e01.user)
            try:
                barrier.wait()
                return client.post(SEND, {"review": token, "duration": "full"}).status_code
            finally:
                connections.close_all()

        day = date(2099, 1, 8)
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(post, [review_token(self.e01, day, day) for _ in range(2)]))
        self.assertCountEqual(codes, [302, 200])
        self.assertEqual(LeaveRequest.objects.count(), 1)
