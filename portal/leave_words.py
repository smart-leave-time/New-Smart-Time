"""PB-06 · Turn everyday words into leave dates.

The words must be understood completely. One word this file does not know, such as "not" in
"not Friday", leads to a question, because a guess could request the wrong day (BR-05).

Rules used here (BR-03, BR-04, Q1):
- The week starts on Monday. "Friday" is the next Friday, today included. "This Friday" is in
  the current week and "next Friday" in the following week. "Next week" is Monday to Friday.
- A date without a year is the next such date. Only a December to January range moves into the
  next year. A range that already started has passed.
- One request is one date or one range without gaps.
"""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTH_WORDS = {name[:length]: number for number, name in enumerate(MONTHS, 1) for length in (3, len(name))}
MONTH_WORDS["sept"] = 9
WEEKDAY_WORDS = {name[:length]: number for number, name in enumerate(WEEKDAYS) for length in (3, len(name))}
WEEKDAY_WORDS.update({"tues": 1, "weds": 2, "thur": 3, "thurs": 3})

# Words that do not change which dates are meant.
FILLER = set("""a all an at be can could for have hello hi i i'd i'll i'm in is like leave me my need
    of off on please request some take taking thank thanks the time to-day want we will would you
    book get""".split())
QUANTITIES = {"one", "two", "three", "four", "five", "six", "seven", "few", "couple", "several"}
RANGE_WORDS = {"to", "until", "till", "through", "-"}

WHICH_DAYS = "Which day or days would you like off?"
END_BEFORE_START = "The end date is before the start date. Choose the dates again."
HALF_NEEDS_ONE_DATE = "A half day is for one date. Choose one date."


@dataclass(frozen=True)
class Dates:
    start: date
    end: date
    duration: str = ""  # "full", "half" or not said
    half: str = ""      # "morning", "afternoon" or not said


@dataclass(frozen=True)
class Question:
    text: str
    kind: str = "days"
    options: tuple = ()         # Dates the employee can pick
    base: date | None = None    # "Thursday" in the answer means the first one from here
    month: str = ""             # "11 to 13" in the answer means these days of the month
    duration: str = ""
    half: str = ""


@dataclass(frozen=True)
class Refusal:
    text: str


class Unclear(Exception):
    def __init__(self, text=WHICH_DAYS, **details):
        self.question = Question(text, **details)


class Refused(Exception):
    pass


@dataclass
class Point:
    """One date as it was written, before it becomes a calendar date."""
    kind: str  # "offset" from today, "weekday", "date", "number" (day only) or "either" (5/1)
    day: int = 0
    month: int = 0
    year: int | None = None
    prefix: str = ""
    weekday: int | None = None


@dataclass
class Words:
    shape: str = ""  # P point, T to, A and, F from
    points: list = field(default_factory=list)
    weeks: list = field(default_factory=list)
    months: list = field(default_factory=list)
    flags: set = field(default_factory=set)

    def add(self, point):
        self.shape += "P"
        self.points.append(point)


def date_text(day):
    return f"{day.day} {day:%B} {day.year}"


def long_date(day):
    return f"{day:%A} {date_text(day)}"


def range_text(start, end):
    if start == end:
        return date_text(start)
    if (start.year, start.month) == (end.year, end.month):
        return f"{start.day} to {date_text(end)}"
    return f"{date_text(start)} to {date_text(end)}"


def passed_text(day):
    return f"{date_text(day)} has passed. Choose today or a later date."


def date_problem(start, end, today):
    """BR-11. The same check for words, the date picker and Send."""
    if end < start:
        return END_BEFORE_START
    return passed_text(start) if start < today else ""


# Reading the words

TOKEN = re.compile(r"""
    \d{4}-\d{1,2}-\d{1,2} | \d{1,2}([/.-])\d{1,2}\1\d{2,4} | \d{1,2}/\d{1,2}
    | \d+(?:st|nd|rd|th)?(?![a-z]) | [a-z]+(?:['-][a-z]+)* | - | \S
""", re.VERBOSE)
NUMBER = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?")
YEAR = re.compile(r"\d{4}")
NUMERIC = re.compile(r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2}|\d{4}))?")
ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")


def tokens_of(text):
    text = text.lower().replace("’", "'")
    text = re.sub("[‐‑‒–—]", "-", text)
    text = re.sub(r"[,;!?\"“”()]|\.(?!\d)", " ", text)
    text = re.sub(r"\b(half|full|whole|all)[ -]+days?\b", lambda m: "half-day" if m[1] == "half" else "full-day", text)
    text = re.sub(r"\b(?:the )?day after tomorrow\b", "overmorrow", text)
    text = re.sub(r"\bmay (?=i\b|we\b)", "", text)  # "May I" is not the month.
    return [match[0] for match in TOKEN.finditer(text)]


def numeric_point(token):
    if match := ISO.fullmatch(token):
        year, month, day = map(int, match.groups())
        return Point("date", day, month, year)
    match = NUMERIC.fullmatch(token)
    if not match:
        return None
    day, month = int(match[1]), int(match[2])
    year = int(match[3]) if match[3] else None
    if year is not None and year < 100:
        year += 2000
    if day <= 12 and month <= 12 and day != month:
        return Point("either", day, month, year)
    if month > 12:
        day, month = month, day
    return Point("date", day, month, year) if 1 <= month <= 12 else None


def read(text):
    tokens = tokens_of(text)
    words = Words()
    i = 0

    def at(position):
        return tokens[position] if position < len(tokens) else ""

    def number(position):
        match = NUMBER.fullmatch(at(position))
        return int(match[1]) if match else None

    def year(position):
        return int(at(position)) if YEAR.fullmatch(at(position)) else None

    def written_date(position):
        """8 January, 8th of January 2027 or January 8. Returns the point and the next position."""
        day, after = number(position), position + 1
        if day is not None:
            after += at(after) == "of"
            month = MONTH_WORDS.get(at(after))
            after += 1
        else:
            month, day = MONTH_WORDS.get(at(position)), number(after)
            after += 1
            if month and at(after) in ("day", "days"):
                return None
        if month is None or day is None:
            return None
        written_year = year(after)
        return Point("date", day, month, written_year), after + (written_year is not None)

    while i < len(tokens):
        token, following = tokens[i], at(i + 1)
        if found := written_date(i):
            point, i = found
            words.add(point)
            continue
        i += 1
        if point := numeric_point(token):
            words.add(point)
        elif token in ("today", "tomorrow", "overmorrow", "yesterday"):
            words.add(Point("offset", {"yesterday": -1, "today": 0, "tomorrow": 1, "overmorrow": 2}[token]))
        elif token in ("this", "next") and following == "week":
            words.weeks.append(token)
            i += 1
        elif token in ("this", "next") and following in WEEKDAY_WORDS:
            words.add(Point("weekday", weekday=WEEKDAY_WORDS[following], prefix=token))
            i += 1
        elif token in WEEKDAY_WORDS:
            position = i + (following == "the")
            if found := written_date(position):  # Friday 8 January
                point, i = found
                point.weekday = WEEKDAY_WORDS[token]
                words.add(point)
            else:
                words.add(Point("weekday", weekday=WEEKDAY_WORDS[token]))
        elif token in MONTH_WORDS:
            words.months.append((MONTH_WORDS[token], year(i)))
            i += year(i) is not None
        elif NUMBER.fullmatch(token):
            if following in ("day", "days"):
                words.flags.add("quantity")
            else:
                words.add(Point("number", number(i - 1)))
        elif token in RANGE_WORDS:
            # "I want to take Friday off" is not a range.
            if token != "to" or words.points or words.weeks or words.months:
                words.shape += "T"
        elif token in ("from", "between", "starting"):
            words.shape += "B" if token == "between" else "F"
        elif token in ("and", "&"):
            words.shape += "A"
        elif token in ("half-day", "full-day", "morning", "afternoon", "day", "days"):
            words.flags.add(token)
        elif token in QUANTITIES:
            words.flags.add("quantity")
        elif token not in FILLER:
            words.flags.add("unknown")
    if "quantity" in words.flags and not words.flags & {"day", "days"}:
        words.flags.add("unknown")
    return words


# From words to dates

def monday_of(day):
    return day - timedelta(days=day.weekday())


def calendar_date(point, year):
    try:
        return date(year, point.month, point.day)
    except ValueError:
        name = f"{point.day} {MONTHS[point.month - 1].capitalize()}" if 1 <= point.month <= 12 else "This date"
        try:
            date(2000, point.month, point.day)  # Only 29 February depends on the year.
        except ValueError:
            raise Refused(f"{name} does not exist. Choose the dates.") from None
        raise Refused(f"{name} {year} does not exist. Choose the dates.") from None


def next_date(point, today):
    if (point.month, point.day) == (2, 29):
        year = today.year
        while True:
            try:
                found = date(year, 2, 29)
            except ValueError:
                found = None
            if found and found >= today:
                return found
            year += 1
    found = calendar_date(point, today.year)
    return found if found >= today else calendar_date(point, today.year + 1)


def check_weekday(point, day):
    if point.kind == "date" and point.weekday is not None and point.weekday != day.weekday():
        raise Unclear(f"{date_text(day)} is a {day:%A}, not a "
                      f"{WEEKDAYS[point.weekday].capitalize()}. {WHICH_DAYS}")
    return day


def resolve(point, today, base):
    """The date of one point. A plain weekday is counted from `base`."""
    if point.kind == "offset":
        return today + timedelta(days=point.day)
    if point.kind == "weekday":
        if point.prefix:
            return monday_of(today) + timedelta(days=point.weekday + 7 * (point.prefix == "next"))
        return base + timedelta(days=(point.weekday - base.weekday()) % 7)
    if point.kind == "date":
        day = calendar_date(point, point.year) if point.year is not None else next_date(point, today)
        return check_weekday(point, day)
    raise Unclear


def resolve_end(point, start, today):
    if point.kind == "weekday" and not point.prefix and point.weekday == start.weekday():
        raise Unclear("What is the last day of your leave?", kind="last", base=start)
    if point.kind != "date" or point.year is not None:
        return resolve(point, today, start)
    end = calendar_date(point, start.year)
    if end < start and (start.month, end.month) == (12, 1):
        end = calendar_date(point, start.year + 1)
    return check_weekday(point, end)


def resolve_range(first, last, today, base):
    if first.kind == "number" and last.kind == "date":
        first = Point("date", first.day, last.month, last.year)
    elif last.kind == "number" and first.kind == "date":
        last = Point("date", last.day, first.month, first.year)
    if "either" in (first.kind, last.kind):
        raise Unclear("Which dates do you mean? Write the month as a word, for example 5 January.")
    if first.kind == "date" and first.year is None:
        if last.kind == "date" and last.year is not None:
            start = calendar_date(first, last.year)
            end = calendar_date(last, last.year)
            if end < start and (first.month, last.month) == (12, 1):
                start = calendar_date(first, last.year - 1)
            return check_weekday(first, start), check_weekday(last, end)
        start = next_date(first, today)
        if last.kind == "date" and (first.month, first.day) != (2, 29):
            # "11 to 13 January" on 12 January has started. It is not next year's.
            earlier = calendar_date(first, start.year - 1)
            if earlier < today <= resolve_end(last, earlier, today):
                raise Refused(passed_text(earlier))
        check_weekday(first, start)
    else:
        start = resolve(first, today, base)
    return start, resolve_end(last, start, today)


def day_question(monday, words, today):
    friday = monday + timedelta(days=4)
    week = "this week" if monday <= today else "next week"
    days = tuple(day for day in (monday + timedelta(days=n) for n in range(5)) if day >= today)
    several = "days" in words.flags
    return Unclear(f"Which day{'s' if several else ''} {week}, {range_text(monday, friday)}?",
                   base=max(monday, today), options=() if several else days)


def find_dates(words, today, base):
    points, shape, flags = words.points, words.shape, words.flags
    if words.months and not points and len(words.months) == 1 and shape in ("", "F"):
        month, year = words.months[0]
        name = MONTHS[month - 1].capitalize() + (f" {year}" if year else "")
        raise Unclear(f"Which dates in {name}?", month=name)
    if "unknown" in flags or words.months or len(words.weeks) > 1:
        raise Unclear
    if words.weeks:
        monday = monday_of(today) + timedelta(days=7 * (words.weeks[0] == "next"))
        if not points and not shape:
            if words.weeks[0] == "next" and not flags - {"full-day"}:
                return monday, monday + timedelta(days=4)
            raise day_question(monday, words, today)
        if "A" in shape or any(point.kind != "weekday" or point.prefix for point in points):
            raise Unclear
        for point in points:
            point.prefix = words.weeks[0]  # "Monday next week"
    if shape in ("PTP", "FPTP", "BPAP"):
        return resolve_range(points[0], points[1], today, base)
    if len(points) > 1 and "T" not in shape and "B" not in shape and "F" not in shape:
        # "11 and 13 January": the month belongs to every number.
        dated = next((point for point in points if point.kind == "date"), None)
        for point in points:
            if point.kind == "number" and dated:
                point.kind, point.month, point.year = "date", dated.month, dated.year
        days = tuple(sorted({resolve(point, today, base) for point in points}))
        raise Unclear("Which date first? Each date needs its own request.", options=days, base=base)
    if len(points) != 1 or "T" in shape or "B" in shape:
        raise Unclear
    point = points[0]
    if point.kind == "either":
        options = []
        for day, month in ((point.day, point.month), (point.month, point.day)):
            options.append(resolve(Point("date", day, month, point.year), today, base))
        raise Unclear(f"Do you mean {date_text(options[0])} or {date_text(options[1])}?",
                      options=tuple(options))
    start = resolve(point, today, base)
    if start >= today and ("F" in shape or "days" in flags):
        raise Unclear("What is the last day of your leave?", kind="last", base=start)
    return start, start


def duration_of(flags):
    halves = flags & {"morning", "afternoon"}
    half = bool(halves or "half-day" in flags)
    if (half and "full-day" in flags) or len(halves) == 2:
        return "", ""  # The words disagree, so the employee chooses.
    if half:
        return "half", next(iter(halves), "")
    return ("full" if "full-day" in flags else ""), ""


def understand(text, today, base=None):
    """Return Dates, one Question or a Refusal. Never a date the words do not give."""
    words = read(text)
    duration, half = duration_of(words.flags)
    try:
        start, end = find_dates(words, today, base or today)
        if problem := date_problem(start, end, today):
            return Refusal(problem)
        if start != end and words.flags & {"half-day", "morning", "afternoon"}:
            days = (end - start).days + 1
            raise Unclear("Which one day do you want as a half day?", base=start, options=tuple(
                start + timedelta(days=n) for n in range(days)) if days <= 7 else ())
    except Unclear as unclear:
        question = unclear.question
        return Question(question.text, question.kind, question.options, question.base,
                        question.month, duration, half)
    except Refused as refused:
        return Refusal(str(refused))
    except OverflowError:  # Dates near the year 9999.
        return Question(WHICH_DAYS, duration=duration, half=half)
    return Dates(start, end, duration or ("full" if start != end else ""), half)


def understand_answer(question, answer, today):
    """Read the answer to the one question. A Question back means it is still unclear."""
    answer = answer.strip()
    picked = next((day for day in question.options if day.isoformat() == answer), None)
    if picked:
        found = Dates(picked, picked)
        if problem := date_problem(picked, picked, today):
            return Refusal(problem)
    elif question.kind == "last":
        words = read(answer)
        if words.shape != "P" or words.weeks or words.months or "unknown" in words.flags:
            return Question(WHICH_DAYS)
        try:
            end = resolve_end(words.points[0], question.base, today)
        except Unclear:
            return Question(WHICH_DAYS)
        except Refused as refused:
            return Refusal(str(refused))
        if problem := date_problem(question.base, end, today):
            return Refusal(problem)
        found = Dates(question.base, end, *duration_of(words.flags))
    else:
        found = understand(answer, today, question.base)
        if question.month and not isinstance(found, Dates):
            found = understand(f"{answer} {question.month}", today)
    if not isinstance(found, Dates):
        return found
    duration, half = found.duration, found.half
    if found.start != found.end:
        if "half" in (question.duration, duration):
            return Refusal(HALF_NEEDS_ONE_DATE)
        return Dates(found.start, found.end, "full")
    if not duration:
        duration, half = question.duration, question.half
    elif duration == question.duration and not half:
        half = question.half
    return Dates(found.start, found.end, duration, half)
