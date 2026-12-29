"""PB-06 · Everyday words become dates. P and U numbers are rows of PB06-Sample-Data.xlsx (v0.3)."""

from datetime import date

from django.test import SimpleTestCase

from .leave_words import Dates, Question, Refusal, understand, understand_answer

TODAY = date(2026, 12, 30)  # Wednesday


def day(text):
    return date.fromisoformat(text)


class LeaveWordsTests(SimpleTestCase):
    def check_dates(self, rows, today=TODAY):
        for words, start, end, duration, half in rows:
            with self.subTest(words):
                self.assertEqual(understand(words, today), Dates(day(start), day(end), duration, half))

    def ask(self, words, text, today=TODAY):
        found = understand(words, today)
        self.assertIsInstance(found, Question, words)
        self.assertEqual(found.text, text)
        return found

    def test_clear_phrases_p01_to_p14(self):
        self.check_dates([
            ("next Friday off", "2027-01-08", "2027-01-08", "", ""),
            ("this Friday off", "2027-01-01", "2027-01-01", "", ""),
            ("Friday off", "2027-01-01", "2027-01-01", "", ""),
            ("I need tomorrow off", "2026-12-31", "2026-12-31", "", ""),
            ("can I take today off", "2026-12-30", "2026-12-30", "", ""),
            ("tomorrow morning off", "2026-12-31", "2026-12-31", "half", "morning"),
            ("half day next Monday afternoon", "2027-01-04", "2027-01-04", "half", "afternoon"),
            ("8 January off", "2027-01-08", "2027-01-08", "", ""),
            ("11 to 13 January", "2027-01-11", "2027-01-13", "full", ""),
            ("next Monday to Wednesday", "2027-01-04", "2027-01-06", "full", ""),
            ("all of next week off", "2027-01-04", "2027-01-08", "full", ""),
            ("full day on 20 January 2027", "2027-01-20", "2027-01-20", "full", ""),
            ("half day on 20 January", "2027-01-20", "2027-01-20", "half", ""),
            ("31 December to 2 January", "2026-12-31", "2027-01-02", "full", ""),
        ])

    def test_other_ways_to_write_the_same_dates(self):
        self.check_dates([
            ("11–13 Jan 2027", "2027-01-11", "2027-01-13", "full", ""),
            ("January 11 to 13", "2027-01-11", "2027-01-13", "full", ""),
            ("between 11 and 13 January", "2027-01-11", "2027-01-13", "full", ""),
            ("Monday to Wednesday next week", "2027-01-04", "2027-01-06", "full", ""),
            ("Friday the 8th of January, please", "2027-01-08", "2027-01-08", "", ""),
            ("May I take Friday off?", "2027-01-01", "2027-01-01", "", ""),
            ("the day after tomorrow", "2027-01-01", "2027-01-01", "", ""),
            ("13/1", "2027-01-13", "2027-01-13", "", ""),
            ("2027-01-08", "2027-01-08", "2027-01-08", "", ""),
            ("31 December to 2 January 2027", "2026-12-31", "2027-01-02", "full", ""),
            ("29 December", "2027-12-29", "2027-12-29", "", ""),  # Missing year: the next one.
        ])

    def test_plain_weekday_includes_today(self):
        self.check_dates([
            ("Friday", "2027-01-01", "2027-01-01", "", ""),
            ("next Friday", "2027-01-08", "2027-01-08", "", ""),
        ], today=date(2027, 1, 1))

    def test_unclear_phrases_get_one_question(self):
        days = "Which day or days would you like off?"
        for words, text in (
            ("I need some time off", days),
            ("a day off next week", "Which day next week, 4 to 8 January 2027?"),
            ("off on 5/1", "Do you mean 5 January 2027 or 1 May 2027?"),
            ("a few days off from Monday", "What is the last day of your leave?"),
            ("Monday and Thursday off", "Which date first? Each date needs its own request."),
            ("half day from Monday to Wednesday", "Which one day do you want as a half day?"),
            ("early January", "Which dates in January?"),
            ("nxt fridy", days),
        ):
            with self.subTest(words):
                self.ask(words, text)

    def test_unknown_words_are_never_ignored(self):
        for words in ("not Friday", "all of next week except Friday", "Monday or Tuesday", "cancel Friday",
                      "Friday at 3pm", "2 weeks from Monday", "last Friday", "Monday and next week", "the 8th",
                      "1.5 days", "ශුක්‍රවාදා", "<b>Friday</b>", "-", "99999999999"):
            with self.subTest(words):
                self.assertIsInstance(understand(words, TODAY), Question)

    def test_dates_that_cannot_be_used(self):
        passed = "has passed. Choose today or a later date."
        for words, text in (
            ("30 February off", "30 February does not exist."),
            ("29 February 2027", "29 February 2027 does not exist."),
            ("13 to 11 January", "The end date is before the start date."),
            ("yesterday off", f"29 December 2026 {passed}"),
            ("29 December 2026 off", f"29 December 2026 {passed}"),
            ("this Monday", f"28 December 2026 {passed}"),
            ("29 December to 2 January", f"29 December 2026 {passed}"),
        ):
            with self.subTest(words):
                found = understand(words, TODAY)
                self.assertIsInstance(found, Refusal)
                self.assertIn(text, found.text)

    def test_answers(self):
        for words, answer, start, end, duration, half in (
            ("a day off next week", "Thursday", "2027-01-07", "2027-01-07", "", ""),
            ("a day off next week", "2027-01-07", "2027-01-07", "2027-01-07", "", ""),
            ("morning off next week", "Tuesday", "2027-01-05", "2027-01-05", "half", "morning"),
            ("off on 5/1", "5 January", "2027-01-05", "2027-01-05", "", ""),
            ("a few days off from Monday", "Wednesday", "2027-01-04", "2027-01-06", "full", ""),
            ("half day from Monday to Wednesday", "Tuesday", "2027-01-05", "2027-01-05", "half", ""),
            ("early January", "11 to 13", "2027-01-11", "2027-01-13", "full", ""),
            ("nxt fridy", "next Friday", "2027-01-08", "2027-01-08", "", ""),
        ):
            with self.subTest(words=words, answer=answer):
                question = understand(words, TODAY)
                self.assertEqual(understand_answer(question, answer, TODAY),
                                 Dates(day(start), day(end), duration, half))

    def test_unclear_answers_do_not_become_dates(self):
        for words, answer, kind in (
            ("early January", "the first part", Question),
            ("nxt fridy", "fridy", Question),
            ("a few days off from Monday", "not sure", Question),
            ("a few days off from Monday", "2 January", Refusal),
            ("half day in January", "11 to 13", Refusal),
            ("I need some time off", "yesterday", Refusal),
        ):
            with self.subTest(words=words, answer=answer):
                question = understand(words, TODAY)
                self.assertIsInstance(understand_answer(question, answer, TODAY), kind)

    def test_wrong_weekday_is_questioned(self):
        self.ask("Thursday 8 January",
                 "8 January 2027 is a Friday, not a Thursday. Which day or days would you like off?")
