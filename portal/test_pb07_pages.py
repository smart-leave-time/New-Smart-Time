"""PB-07 · What the pages show, following wireframe version 1.1."""

import re
from datetime import date
from decimal import Decimal

from django.urls import reverse

from .test_pb07_check import FEB_26, SampleCase
from .views import date_range

APPROVED_MESSAGE = (
    "This request follows the leave rules and waits for approval. "
    "Your balance changes only when it is approved."
)
NOT_RECORDED_BALANCE = "Your leave balance is not recorded yet."


def card(label, value):
    return f'<dt>{label}</dt><dd>{value}</dd>'


class PageCase(SampleCase):
    def html(self, response):
        """The page without the spaces between its tags."""
        return re.sub(r">\s+<", "><", response.content.decode())

    def leave_page(self, code):
        self.sign_in(code)
        return self.client.get(reverse("portal:leave"))

    def result_page(self, code, saved):
        self.sign_in(code)
        return self.client.get(reverse("portal:leave_result", args=[saved.reference]))

    def listed(self, response):
        return re.findall(r'<th scope="row">(LR\d+)</th>', self.html(response))

    def assert_totals(self, response, balance, waiting, available):
        page = self.html(response)
        for label, value in (
            ("Leave balance", balance), ("Waiting for approval", waiting), ("Available", available),
        ):
            self.assertIn(card(label, value), page)


class LeavePageTests(PageCase):
    def test_the_totals_and_an_empty_list(self):
        response = self.leave_page("E01")
        self.assert_totals(response, "8 days", "0 days", "8 days")
        self.assertContains(response, "<h2 id=\"requests-title\">My leave requests</h2>", html=True)
        self.assertContains(response, "You have no leave requests yet.")
        self.assertNotContains(response, "<table")

    def test_the_wireframe_example(self):  # LR04, LR05 and LR08, newest first
        self.ask("E01", date(2027, 1, 8))
        self.ask("E01", date(2026, 12, 31), length="morning")
        self.ask("E01", date(2027, 1, 18), date(2027, 1, 25))
        response = self.leave_page("E01")
        self.assert_totals(response, "8 days", "1.5 days", "6.5 days")
        self.assertEqual(self.listed(response), ["LR06", "LR05", "LR04"])
        page = self.html(response)
        for text in (
            "18 Jan 2027 – 25 Jan 2027", ">31 Dec 2026<", ">Full days<", ">Half day, morning<",
            '<span class="badge refused">Refused</span>',
            '<span class="badge pending_approval">Pending approval</span>',
        ):
            self.assertIn(text, page)
        for heading in ("Request", "Dates", "Length", "Status"):
            self.assertIn(f'<th scope="col">{heading}</th>', page)

    def test_each_row_links_to_its_details_by_name(self):
        saved = self.ask("E01", date(2027, 1, 8))
        link = reverse("portal:leave_result", args=[saved.reference])
        self.assertContains(
            self.leave_page("E01"),
            f'<a href="{link}">View details<span class="visually-hidden"> of LR04</span> '
            '<span aria-hidden="true">&rsaquo;</span></a>', html=True,
        )

    def test_C01_no_balance_is_said_in_words_and_never_shown_as_0(self):
        self.set_detail("E03", balance_days=None)
        response = self.leave_page("E03")
        self.assertContains(response, NOT_RECORDED_BALANCE)
        self.assertNotContains(response, "<dt>Leave balance</dt>")
        self.assertNotContains(response, "<dt>Available</dt>")
        self.assertIn(card("Waiting for approval", "0 days"), self.html(response))

    def test_C08_after_LR04(self):
        self.ask("E01", date(2027, 1, 8))
        self.assert_totals(self.leave_page("E01"), "8 days", "1 day", "7 days")

    def test_C10_E02_sees_only_their_own_requests_with_their_status(self):
        self.send_examples()
        response = self.leave_page("E02")
        self.assertEqual(self.listed(response), ["LR14", "LR13", "LR12", "LR10", "LR06"])
        statuses = re.findall(r'<span class="badge \w+">([^<]+)</span>', self.html(response))
        self.assertEqual(
            statuses, ["Refused", "Refused", "Pending approval", "Refused", "Refused"],
        )
        self.assert_totals(response, "3 days", "2 days", "1 day")

    def test_the_totals_stay_when_the_page_shows_a_date_error(self):
        self.sign_in("E01")
        response = self.dates(date(2026, 12, 1))
        self.assertContains(response, "has passed")
        self.assert_totals(response, "8 days", "0 days", "8 days")

    def test_C11_another_employee_gets_no_details(self):
        saved = self.ask("E01", date(2027, 1, 8))
        response = self.result_page("E02", saved)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("January", response.content.decode())

    def test_C12_a_manager_gets_no_balance_or_requests(self):
        self.ask("E01", date(2027, 1, 8))
        self.client.force_login(self.people["E01"].manager.user)
        response = self.client.get(reverse("portal:leave"))
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("LR04", response.content.decode())


class AllowedPageTests(PageCase):
    def test_days_counted_the_free_holiday_and_the_approved_message(self):  # LR09
        saved = self.ask("E01", date(2027, 1, 14), date(2027, 1, 18))
        response = self.result_page("E01", saved)
        page = self.html(response)
        self.assertIn(card("Working days counted", "2 days"), page)
        self.assertIn(card("From", "Thursday 14 January 2027"), page)
        self.assertIn(card("To", "Monday 18 January 2027"), page)
        self.assertContains(
            response, "Friday 15 January 2027 is a public holiday (Demo holiday C) and uses no leave.",
        )
        self.assertContains(response, APPROVED_MESSAGE)
        self.assertNotContains(response, "Check again")
        self.assertNotContains(response, "not allowed")


class RefusedPageTests(PageCase):
    def refused(self):  # LR14's two reasons
        self.ask("E02", date(2027, 1, 18), date(2027, 1, 19))
        return self.ask("E02", date(2027, 1, 25), date(2027, 1, 27))

    def test_every_reason_is_in_a_list(self):
        response = self.result_page("E02", self.refused())
        page = self.html(response)
        reasons = re.search(r'<ul class="leave-reason-list">(.*?)</ul>', page).group(1)
        self.assertEqual(re.findall(r"<li>([^<]+)</li>", reasons), [
            "This request uses 3 days. Your job type (Consultant) allows at most 2 days per request.",
            "This request uses 3 days, but you have 1 day available. Your balance is 3 days, and "
            "2 days are in requests waiting for approval.",
        ])
        self.assertIn(">This request is not allowed.</h2>", page)
        self.assertContains(response, "Your leave balance has not changed.")
        self.assertContains(response, "Monday 25 to Wednesday 27 January 2027 · Full days · 3 days")
        self.assertContains(response, '<span class="badge refused">Refused</span>', html=True)
        self.assertNotContains(response, APPROVED_MESSAGE)

    def test_sending_a_refused_request_shows_no_success_message(self):
        self.sign_in("E02")
        response = self.request_leave(date(2027, 1, 15))
        self.assertContains(response, "so you do not need leave.")
        self.assertNotContains(response, "feedback success")
        self.assertNotContains(response, "Your leave request was saved.")

    def test_sending_an_allowed_request_still_says_it_was_saved(self):
        self.sign_in("E01")
        self.assertContains(self.request_leave(date(2027, 1, 8)), "Your leave request was saved.")


class MissingDetailPageTests(PageCase):
    def pending(self):
        self.set_detail("E03", balance_days=None)
        return self.ask("E03", FEB_26)

    def assert_check_again_button(self, response, saved):
        page = self.html(response)
        action = reverse("portal:leave_check_again", args=[saved.reference])
        self.assertRegex(page, rf'<form method="post" action="{action}"><input type="hidden" '
                               r'name="csrfmiddlewaretoken"')
        self.assertIn('<button class="primary" type="submit">Check again</button>', page)

    def test_C01_the_message_and_a_working_button(self):
        saved = self.pending()
        response = self.result_page("E03", saved)
        self.assertContains(
            response, "This leave is not approved. It could not be checked, because your leave balance "
                      "is not recorded. Ask your manager to have it added, then check again.",
        )
        self.assert_check_again_button(response, saved)
        self.assertContains(response, '<span class="badge pending_validation">Pending validation</span>',
                            html=True)
        self.assertNotContains(response, "has not been checked against the leave rules")
        self.assertNotContains(response, "Working days counted")

    def test_C20_missing_working_hours_are_named(self):
        self.remove_hours("E03")
        saved = self.ask("E03", FEB_26)
        self.assertContains(
            self.result_page("E03", saved), "because your working hours are not recorded.",
        )

    def test_the_button_leads_to_the_result(self):
        saved = self.pending()
        self.set_detail("E03", balance_days=Decimal("5"))
        response = self.check_again("E03", saved)
        self.assertContains(response, APPROVED_MESSAGE)
        self.assertNotContains(response, "Check again")

    def test_a_detail_that_is_still_missing_is_said_after_checking_again(self):
        saved = self.pending()
        response = self.check_again("E03", saved)
        self.assertIn("a detail is still missing", self.messages_of(response))
        self.assert_check_again_button(response, saved)

    def test_when_the_detail_is_added_but_not_yet_checked(self):
        saved = self.pending()
        self.set_detail("E03", balance_days=Decimal("5"))
        response = self.result_page("E03", saved)
        self.assertContains(response, "This leave is not approved. It has not been checked yet.")
        self.assert_check_again_button(response, saved)


class DateRangeTests(PageCase):
    def test_the_month_and_year_are_written_once_when_they_match(self):
        cases = [
            ((date(2027, 1, 15), date(2027, 1, 15)), "Friday 15 January 2027"),
            ((date(2027, 1, 25), date(2027, 1, 27)), "Monday 25 to Wednesday 27 January 2027"),
            ((date(2027, 2, 22), date(2027, 3, 1)), "Monday 22 February to Monday 1 March 2027"),
            ((date(2026, 12, 31), date(2027, 1, 1)), "Thursday 31 December 2026 to Friday 1 January 2027"),
        ]
        for dates, written in cases:
            with self.subTest(written):
                self.assertEqual(date_range(*dates), written)
