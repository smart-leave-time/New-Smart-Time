"""PB-06 reading everyday words (AC-1, AC-2). Phrases come from PB06-Sample-Data.xlsx v0.3."""

from datetime import date

from django.test import SimpleTestCase

from .leave_dates import answer, interpret

TODAY = date(2026, 12, 30)  # the workbook's Wednesday


def d(month, day, year=2027):
    return date(year, month, day)


class ClearPhraseTests(SimpleTestCase):
    cases = [
        ("P01", "next Friday off", d(1, 8), d(1, 8), "", ""),
        ("P02", "this Friday off", d(1, 1), d(1, 1), "", ""),
        ("P03", "Friday off", d(1, 1), d(1, 1), "", ""),
        ("P04", "I need tomorrow off", d(12, 31, 2026), d(12, 31, 2026), "", ""),
        ("P05", "can I take today off", TODAY, TODAY, "", ""),
        ("P06", "tomorrow morning off", d(12, 31, 2026), d(12, 31, 2026), "half", "morning"),
        ("P07", "half day next Monday afternoon", d(1, 4), d(1, 4), "half", "afternoon"),
        ("P08", "8 January off", d(1, 8), d(1, 8), "", ""),
        ("P09", "11 to 13 January", d(1, 11), d(1, 13), "full", ""),
        ("P10", "next Monday to Wednesday", d(1, 4), d(1, 6), "full", ""),
        ("P11", "all of next week off", d(1, 4), d(1, 8), "full", ""),
        ("P12", "full day on 20 January 2027", d(1, 20), d(1, 20), "full", ""),
        ("P13", "half day on 20 January", d(1, 20), d(1, 20), "half", ""),
        ("P14", "31 December to 2 January", d(12, 31, 2026), d(1, 2), "full", ""),
    ]

    def test_workbook_clear_phrases(self):
        for case, text, start, end, duration, half in self.cases:
            with self.subTest(case=case, text=text):
                reading = interpret(text, TODAY)
                self.assertEqual(reading.kind, "dates")
                self.assertEqual((reading.start, reading.end), (start, end))
                self.assertEqual((reading.duration, reading.half), (duration, half))

    def test_punctuation_and_capitals_do_not_matter(self):
        self.assertEqual(interpret("  NEXT friday off, please.  ", TODAY).start, d(1, 8))

    def test_weekday_today_means_today(self):
        self.assertEqual(interpret("Wednesday off", TODAY).start, TODAY)

    def test_today_is_not_built_into_the_rules(self):
        self.assertEqual(interpret("next Friday off", date(2027, 6, 1)).start, date(2027, 6, 11))
        self.assertEqual(interpret("8 January", date(2027, 1, 9)).start, date(2028, 1, 8))

    def test_29_february_uses_the_next_leap_year(self):
        self.assertEqual(interpret("29 February", TODAY).start, date(2028, 2, 29))


class UnclearPhraseTests(SimpleTestCase):
    questions = [
        ("U01", "I need some time off", "Which day or days would you like off?"),
        ("U02", "a day off next week", "Which day next week, 4 to 8 January 2027?"),
        ("U03", "off on 5/1", "Do you mean 5 January 2027 or 1 May 2027?"),
        ("U04", "a few days off from Monday", "What is the last day of your leave?"),
        ("U05", "Monday and Thursday off", "Which date first? Each date needs its own request."),
        ("U06", "half day from Monday to Wednesday", "Which one day do you want as a half day?"),
        ("U07", "early January", "Which dates in January?"),
        ("U08", "nxt fridy", "Which day or days would you like off?"),
    ]
    invalid = [
        ("U09", "30 February off", "30 February does not exist."),
        ("U10", "13 to 11 January", "The end date is before the start date."),
        ("U11", "yesterday off", "29 December 2026 has passed."),
        ("U13", "29 December 2026 off", "29 December 2026 has passed."),
        ("Q1", "this Monday off", "28 December 2026 has passed."),
    ]

    def test_unclear_words_ask_one_question(self):
        for case, text, question in self.questions:
            with self.subTest(case=case, text=text):
                reading = interpret(text, TODAY)
                self.assertEqual(reading.kind, "question")
                self.assertEqual(reading.message, question)
                self.assertIsNone(reading.start)

    def test_invalid_dates_give_a_message_and_no_date(self):
        for case, text, message in self.invalid:
            with self.subTest(case=case, text=text):
                reading = interpret(text, TODAY)
                self.assertEqual(reading.kind, "invalid")
                self.assertIn(message, reading.message)
                self.assertIsNone(reading.start)

    def test_empty_text(self):  # U12
        reading = interpret("   ", TODAY)
        self.assertEqual(reading.kind, "invalid")
        self.assertEqual(reading.message, "Type when you want leave, or choose the dates.")

    def test_words_that_change_the_meaning_are_never_ignored(self):
        for text in (
            "not next Friday", "every Friday off", "Friday after next", "I can't work Friday",
            "full day tomorrow morning", "tomorrow morning and afternoon", "next month",
        ):
            with self.subTest(text=text):
                self.assertEqual(interpret(text, TODAY).kind, "question")

    def test_range_that_has_partly_passed_is_not_moved_a_year_silently(self):
        self.assertEqual(interpret("11 to 13 January", date(2027, 1, 12)).kind, "question")


class FollowUpAnswerTests(SimpleTestCase):
    def reply(self, text, reply):
        return answer(reply, TODAY, interpret(text, TODAY).context)

    def check(self, reading, start, end, duration="", half=""):
        self.assertEqual(reading.kind, "dates", reading.message)
        self.assertEqual(
            (reading.start, reading.end, reading.duration, reading.half), (start, end, duration, half),
        )

    def test_answers_complete_the_request(self):
        self.check(self.reply("a day off next week", "Thursday"), d(1, 7), d(1, 7))
        self.check(self.reply("off on 5/1", "5 January"), d(1, 5), d(1, 5))
        self.check(self.reply("a few days off from Monday", "Wednesday"), d(1, 4), d(1, 6), "full")
        self.check(self.reply("Monday and Thursday off", "Monday"), d(1, 4), d(1, 4))
        self.check(self.reply("half day from Monday to Wednesday", "Tuesday"), d(1, 5), d(1, 5), "half")
        self.check(self.reply("I need some time off", "next Friday"), d(1, 8), d(1, 8))
        self.check(self.reply("early January", "11 to 13"), d(1, 11), d(1, 13), "full")

    def test_still_unclear_answer_goes_to_the_date_picker(self):  # U07, F07
        reading = self.reply("early January", "the first part")
        self.assertEqual(reading.kind, "invalid")
        self.assertEqual(
            reading.message,
            'We could not work out the dates from "early January". Please choose them here.',
        )

    def test_answer_with_a_past_date_is_refused(self):
        reading = self.reply("I need some time off", "yesterday")
        self.assertEqual(reading.kind, "invalid")
        self.assertIn("has passed", reading.message)

    def test_answer_cannot_end_before_the_start(self):
        reading = self.reply("a few days off from Monday", "1 January 2027")
        self.assertEqual(reading.kind, "invalid")
        self.assertIn("before the start date", reading.message)


class RangeEndTests(SimpleTestCase):
    """The end date never jumps a year unless the range runs from December to January."""

    def test_an_end_before_a_weekday_start_is_refused(self):
        for text in ("Monday to 2 January", "next Monday to 2 January", "from Monday to 1 January"):
            with self.subTest(text=text):
                reading = interpret(text, TODAY)
                self.assertEqual(reading.kind, "invalid")
                self.assertIn("before the start date", reading.message)

    def test_an_answer_before_the_start_is_refused(self):
        question = interpret("a few days off from Monday", TODAY)
        reading = answer("2 January", TODAY, question.context)
        self.assertEqual(reading.kind, "invalid")
        self.assertIn("before the start date", reading.message)

    def test_ends_that_are_clear_still_work(self):
        for text, start, end in (
            ("Monday to 8 January", d(1, 4), d(1, 8)),
            ("tomorrow to 2 January", d(12, 31, 2026), d(1, 2)),
            ("today to 1 January", TODAY, d(1, 1)),
            ("Monday to 5 February", d(1, 4), d(2, 5)),
        ):
            with self.subTest(text=text):
                reading = interpret(text, TODAY)
                self.assertEqual((reading.kind, reading.start, reading.end), ("dates", start, end))
        question = interpret("a few days off from tomorrow", TODAY)
        reading = answer("2 January", TODAY, question.context)
        self.assertEqual((reading.start, reading.end), (d(12, 31, 2026), d(1, 2)))

    def test_a_range_that_already_started_gets_a_question(self):
        for text, today in (
            ("31 December to 2 January", d(1, 1)),
            ("31 December to 2 January", d(1, 2)),
            ("29 December to 2 January", TODAY),
            ("11 to 13 January", d(1, 12)),
        ):
            with self.subTest(text=text, today=today):
                self.assertEqual(interpret(text, today).kind, "question")
        reading = interpret("31 December to 2 January", d(1, 3))  # It has ended, so the next one.
        self.assertEqual((reading.start, reading.end), (d(12, 31), d(1, 2, 2028)))


class OtherScriptTests(SimpleTestCase):
    def test_words_in_other_scripts_are_never_dropped(self):  # BR-05
        for text in ("නොවේ Friday", "Friday සඳුදා", "வேண்டாம் Friday", "Friday é", "не Friday"):
            with self.subTest(text=text):
                self.assertEqual(interpret(text, TODAY).kind, "question")

    def test_an_answer_with_an_unknown_word_opens_the_date_picker(self):
        question = interpret("I need some time off", TODAY)
        self.assertEqual(answer("නොවේ Friday", TODAY, question.context).kind, "invalid")
