"""PB-06 · Turn everyday words into leave dates. Standard library only, no database.

The reader is deliberately strict. It answers only when every word is one it knows, so a word
such as "not" or "every" can never be skipped. Anything else gets one question, and after that
the date picker (BR-05). The date conventions are the proposed answers to Q1 and Q2, which the
BA has not approved yet.
"""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

FULL, HALF = "full", "half"
MORNING, AFTERNOON = "morning", "afternoon"

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]

WEEKDAY = "|".join(WEEKDAYS)
MONTH = "|".join(MONTHS)
ORDINAL = r"(\d{1,2})(?:st|nd|rd|th)?"

# "I need", "can I take" and similar. They say nothing about the dates.
OPENING = re.compile(r"^(?:please )?(?:i need|i want|i would like|i'd like|can i|could i|may i)"
                     r"(?: to)?(?: take| have| get)? ")
FILLER = {"please", "off", "leave", "a", "an", "the", "on", "in"}

ASK_WHICH = "Which day or days would you like off?"
TYPE_SOMETHING = "Type when you want leave, or choose the dates."
END_BEFORE_START = "The end date is before the start date. Choose the dates again."


def long_day(day):
    return f"{day.day} {day:%B %Y}"


def passed_message(day):
    return f"{long_day(day)} has passed. Choose today or a later date."


@dataclass
class Reading:
    """What the words mean: clear dates, one question, or a message with the date picker."""

    kind: str  # "dates", "question" or "invalid"
    start: date = None
    end: date = None
    duration: str = ""
    half: str = ""
    message: str = ""
    choices: list = field(default_factory=list)  # (value, label) buttons for a question
    context: dict = field(default_factory=dict)  # what an answer is read against


class Invalid(Exception):
    """The words name a date that cannot be requested."""


class Unclear(Exception):
    """The words do not name dates for certain."""


def normalise(text):
    text = text.lower().replace("’", "'").replace("–", " to ").replace("—", " to ")
    # Letters of every script stay, so a word the reader does not know is never dropped.
    text = re.sub(r"[^\w/' ]|_", " ", text)
    return " ".join(text.split())


def take_duration(text):
    """Separate "half day", "morning" and so on from the words that name dates."""
    found = {}
    for name, pattern in (("half_day", r"\bhalf(?: a)? day\b"), ("full_day", r"\bfull days?\b"),
                          (MORNING, r"\bmorning\b"), (AFTERNOON, r"\bafternoon\b")):
        text, count = re.subn(pattern, " ", text)
        found[name] = count > 0
    half = MORNING if found[MORNING] else AFTERNOON if found[AFTERNOON] else ""
    contradicts = (found[MORNING] and found[AFTERNOON]) or (found["full_day"] and (half or found["half_day"]))
    if contradicts:
        raise Unclear
    if found["half_day"] or half:
        return text, HALF, half
    return text, FULL if found["full_day"] else "", ""


def words_left(text):
    text = OPENING.sub("", text)
    return " ".join(word for word in text.split() if word not in FILLER)


def monday_of(day):
    return day - timedelta(days=day.weekday())


def real_date(day, month, year):
    try:
        return date(year, month, day)
    except ValueError:
        return None


def next_occurrence(day, month, on_or_after):
    """A date without a year is its next occurrence. 29 February waits for a leap year."""
    for year in range(on_or_after.year, on_or_after.year + 9):
        found = real_date(day, month, year)
        if found and found >= on_or_after:
            return found
    raise Invalid(f"{day} {MONTHS[month - 1].title()} does not exist.")


def parse_day(text):
    """One date expression as (kind, values), or None when it is not understood."""
    if text in ("today", "tomorrow", "yesterday"):
        return "offset", {"today": 0, "tomorrow": 1, "yesterday": -1}[text]
    match = re.fullmatch(rf"(?:(this|next) )?({WEEKDAY})", text)
    if match:
        return "weekday", (match[1], WEEKDAYS.index(match[2]))
    match = re.fullmatch(rf"{ORDINAL}(?: of)? ({MONTH})(?: (\d{{4}}))?", text)
    if match:
        return "date", (int(match[1]), MONTHS.index(match[2]) + 1, int(match[3]) if match[3] else None)
    match = re.fullmatch(rf"({MONTH}) {ORDINAL}(?: (\d{{4}}))?", text)
    if match:
        return "date", (int(match[2]), MONTHS.index(match[1]) + 1, int(match[3]) if match[3] else None)
    return None


def resolve(parsed, today, on_or_after):
    """Turn an expression into a date. An end date is looked for from the start date."""
    kind, value = parsed
    if kind == "offset":
        return today + timedelta(days=value)
    if kind == "weekday":
        qualifier, weekday = value
        if qualifier:  # "this" is the current week, "next" the following one
            weeks = 1 if qualifier == "next" else 0
            return monday_of(today) + timedelta(weeks=weeks, days=weekday)
        return on_or_after + timedelta(days=(weekday - on_or_after.weekday()) % 7)
    day, month, year = value
    if year is None:
        return next_occurrence(day, month, on_or_after)
    found = real_date(day, month, year)
    if not found:
        raise Invalid(f"{day} {MONTHS[month - 1].title()} {year} does not exist.")
    return found


def resolve_end(last, start, today):
    """An end date without a year is in the start's year. Only December to January crosses it."""
    kind, value = last
    if kind == "date" and value[2] is None:
        day, month, _ = value
        year = start.year + 1 if start.month == 12 and month == 1 else start.year
        last = kind, (day, month, year)
    return resolve(last, today, start)


def resolve_range(first, last, today):
    if first is None or last is None:
        raise Unclear
    if first[0] == "date" and last[0] == "date":
        return resolve_two_dates(first[1], last[1], today)
    start = resolve(first, today, today)
    return start, resolve_end(last, start, today)


def resolve_two_dates(first, last, today):
    """"31 December to 2 January" may cross the year end. Nothing else is rolled over."""
    (day1, month1, year1), (day2, month2, year2) = first, last
    new_year = month1 == 12 and month2 == 1
    if year1 is None and year2 is not None:
        year1 = year2 - 1 if new_year else year2
    start = resolve(("date", (day1, month1, year1)), today, today)
    if year1 is None:
        # "11 to 13 January" typed on 12 January could mean the rest of this one or all of
        # the next one. That is a guess, so ask. The same for a range over the year end.
        earlier_start = real_date(day1, month1, start.year - 1)
        earlier_end = real_date(day2, month2, start.year if new_year else start.year - 1)
        if earlier_start and earlier_end and earlier_start < today <= earlier_end:
            raise Unclear
    return start, resolve_end(("date", last), start, today)


def checked(start, end, today, duration, half):
    if end < start:
        raise Invalid(END_BEFORE_START)
    if start < today:
        raise Invalid(passed_message(start))
    if start != end:
        duration = FULL
    return Reading("dates", start=start, end=end, duration=duration, half=half)


def question(message, kind, text, duration, half, choices=(), **extra):
    context = {"text": text, "kind": kind, "duration": duration, "half": half}
    context.update({name: value.isoformat() for name, value in extra.items()})
    return Reading("question", message=message, choices=list(choices), context=context)


def read(text, words, today, duration, half):
    """Understand the words, or return the one question that fits them."""
    if words in ("next week", "all next week", "all of next week"):
        monday = monday_of(today) + timedelta(weeks=1)
        if duration == HALF:
            return ask_next_week(text, monday, duration, half)
        return checked(monday, monday + timedelta(days=4), today, duration, half)
    if words in ("day next week", "one day next week"):
        return ask_next_week(text, monday_of(today) + timedelta(weeks=1), duration, half)

    open_ended = re.fullmatch(r"(?:(?:few|some) days )?from (.+)", words)
    if open_ended and " to " not in words and parse_day(open_ended[1]):
        start = resolve(parse_day(open_ended[1]), today, today)
        checked(start, start, today, "", "")
        return question("What is the last day of your leave?", "last_day", text, duration, half, start=start)

    two = re.fullmatch(rf"({WEEKDAY}) and ({WEEKDAY})", words)
    if two:
        return question("Which date first? Each date needs its own request.", "open", text, duration, half)

    numbers = re.fullmatch(r"(\d{1,2})/(\d{1,2})", words)
    if numbers:
        a, b = int(numbers[1]), int(numbers[2])
        if a != b and 1 <= a <= 12 and 1 <= b <= 12:
            one, other = sorted([next_occurrence(a, b, today), next_occurrence(b, a, today)])
            return question(f"Do you mean {long_day(one)} or {long_day(other)}?", "open", text, duration, half)
        raise Unclear

    vague = re.fullmatch(rf"(?:(?:early|mid|late|end of|start of|beginning of) )?({MONTH})", words)
    if vague:
        month = MONTHS.index(vague[1])
        context = question(f"Which dates in {vague[1].title()}?", "month", text, duration, half)
        context.context["month"] = month + 1
        return context

    words = re.sub(r"^from ", "", words)
    parts = re.split(r" (?:to|until) ", words)
    if len(parts) == 1:
        parsed = parse_day(words)
        if not parsed:
            raise Unclear
        start = end = resolve(parsed, today, today)
    elif len(parts) == 2:
        first, last = parts
        if re.fullmatch(ORDINAL, first):  # "11 to 13 January": the month is said once
            month = parse_day(last)
            if month and month[0] == "date":
                first = f"{first} {MONTHS[month[1][1] - 1]}"
        start, end = resolve_range(parse_day(first), parse_day(last), today)
    else:
        raise Unclear

    reading = checked(start, end, today, duration, half)
    if duration == HALF and start != end:
        return question("Which one day do you want as a half day?", "half_day", text, duration, half,
                        start=start, end=end)
    return reading


def ask_next_week(text, monday, duration, half):
    friday = monday + timedelta(days=4)
    days = [monday + timedelta(days=offset) for offset in range(5)]
    return question(
        f"Which day next week, {monday.day} to {long_day(friday)}?", "next_week", text, duration, half,
        choices=[(f"{day:%A}", f"{day:%a} {day.day}") for day in days], start=monday,
    )


def interpret(text, today):
    """Read what the employee typed first."""
    cleaned = normalise(text)
    if not cleaned:
        return Reading("invalid", message=TYPE_SOMETHING)
    try:
        words, duration, half = take_duration(cleaned)
        return read(text, words_left(words), today, duration, half)
    except Invalid as error:
        return Reading("invalid", message=str(error))
    except (Unclear, OverflowError):
        return question(ASK_WHICH, "open", text, "", "")


def answer(reply, today, context):
    """Read the answer to the one question. There is never a second question."""
    original = context["text"]
    give_up = Reading(
        "invalid", message=f'We could not work out the dates from "{original}". Please choose them here.',
    )
    try:
        cleaned, duration, half = take_duration(normalise(reply))
        words = words_left(cleaned)
        duration, half = duration or context["duration"], half or context["half"]
        kind = context["kind"]

        if kind in ("next_week", "half_day"):
            # A weekday name means the day inside the week or range that was asked about.
            first = date.fromisoformat(context["start"])
            parsed = parse_day(words)
            if parsed and parsed[0] == "weekday":
                start = first + timedelta(days=(parsed[1][1] - first.weekday()) % 7)
                return checked(start, start, today, duration, half)
        if kind == "last_day":
            start = date.fromisoformat(context["start"])
            parsed = parse_day(words)
            if not parsed:
                return give_up
            end = resolve_end(parsed, start, today)
            reading = checked(start, end, today, duration, half)
            return give_up if duration == HALF and start != end else reading
        if kind == "month" and re.fullmatch(rf"{ORDINAL}(?: to {ORDINAL})?", words):
            words = f"{words} {MONTHS[context['month'] - 1]}"

        reading = read(original, words, today, duration, half) if words else give_up
        return reading if reading.kind == "dates" else give_up
    except Invalid as error:
        return Reading("invalid", message=str(error))
    except (Unclear, OverflowError):
        return give_up
