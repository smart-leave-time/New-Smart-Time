# Smart Time and Leave Assistance

## PB-02 Stage 04 · Automatic timesheet suggestion generation

Developer study guide · Django and SQLite · 13 December 2026

## Reading map

- **[Getting started](#page-3)** · PDF pages 3–4
- **[Architecture](#page-5)** · PDF pages 5–7
- **[Calculations](#page-8)** · PDF pages 8–12
- **[Reading code](#page-13)** · PDF pages 13
- **[Data entry](#page-14)** · PDF pages 14
- **[Generation service](#page-15)** · PDF pages 15–26
- **[Request workflow](#page-27)** · PDF pages 27–30
- **[Template](#page-31)** · PDF pages 31–33
- **[Test foundations](#page-34)** · PDF pages 34–36
- **[Automated tests](#page-37)** · PDF pages 37–52
- **[Display reference](#page-53)** · PDF pages 53
- **[Verification](#page-54)** · PDF pages 54–55
- **[Reference](#page-56)** · PDF pages 56–57
- **[Viva practice](#page-58)** · PDF pages 58–60
- **[Completion](#page-61)** · PDF pages 61

<a id="page-3"></a>
## 03 · From a week to a draft

Ravi opens My Timesheet and chooses Thursday 10 December. Why does he see Monday’s stand-up, two blank Tuesday meetings and a Wednesday warning, while his recorded hours still say 0.00? Follow that request from HTML to SQLite and back.

### What you will learn

Read a Django query, turn a local interval into decimal hours, recognise a conflict, trace a database refresh and explain a failed test. Start with the diagrams. Then read one source card at a time and predict the result before looking at the example.

### How this stage fits

|Stage|What it contributes|
| --- | --- |
|PB-01|Accounts, employee and manager profiles, access rules, existing saved timesheets and recorded time.|
|PB-02 Stage 01|The feature branch and a baseline for checking regressions.|
|Stage 02|Local sample meetings, daily Jira activities, weekday schedules, suggestions, constraints, SQLite triggers and the sample loader.|
|Stage 03|My Timesheet, date validation, week navigation and one saved draft per employee and Monday.|
|Stage 04|Refresh eligible rows on Load Week, then display the daily and weekly results.|

### The stopping point

Confirmation, rejection, editing, manual work, submission, approvals, leave and external integrations are outside this implementation. The interface uses the current design. No Stage 05 work is included.

> Read this guide beside the project. Each source card shows the actual file and inclusive line range. Blank lines separate ideas. Each nonblank line has its own numbered note. The line numbers belong to this working copy.


<a id="page-4"></a>
## 04 · Requirements and change map

AC-01 shows the signed-in employee’s selected week. AC-02 identifies each source by type and reference. AC-03 uses local sample data. The business pack marks the proposed rules as awaiting BA review. This guide describes what the code actually does.

|Rule|Behaviour to demonstrate|
| --- | --- |
|BR-01 / 02|Employee only. Use Colombo dates from Monday through Sunday. Exclude future activity.|
|BR-03 / 04|Reuse a draft or open a saved sheet read-only. Count accepted, completed, valid same-day meetings. Flag bad intervals at data entry.|
|BR-05 / 06|Positive logs win. Unknown work and overlapping meetings stay visible with blank hours.|
|BR-07 / 08|Compare known hours with personal capacity. Refresh once per source identity and preserve recorded time.|
|BR-09 / 10|Group by day, show references and warnings and leave suggestions unconfirmed.|

### Files relative to the project root

|Working file|Change since ebf5910|
| --- | --- |
|portal/models.py|Changed. Add a time type check and a field-specific interval error.|
|portal/suggestions.py|New. Eight functions query sources, calculate, save and summarise.|
|portal/views.py|Changed. Integrate draft refresh, retries and GET summary.|
|portal/templates/portal/my_timesheet.html|Changed. Replace the placeholder with daily tables, counts and an empty message.|
|portal/test_pb02_suggestions.py|New. Workbook helpers and sixteen tests in two classes.|

> Source snapshot on feature/pb02-timesheet-suggestions, based on ebf5910 plus the working changes. That commit alone does not contain Stage 04. No migrations, CSS, JavaScript or URL definitions changed.


<a id="page-5"></a>
## 05 · Follow the database relationships

A model is a Python description of stored records. A primary key identifies one record. A foreign key stores the ID of a related record. In this diagram 1 means one and * means zero or more.

~~~text
User 1 ---- 1 EmployeeProfile
                     |
                     +--- * CalendarMeeting
                     +--- * JiraTaskActivity
                     +--- * EmployeeWorkingHours
                     |
                     +--- * Timesheet
                                |
                                +--- * TimesheetSuggestion
~~~

|Model in portal/models.py|How the feature uses it|
| --- | --- |
|EmployeeProfile L33|Connect the signed-in account to its employee code and owner key.|
|Timesheet L50|One employee plus week_start identifies one sheet. total_hours records saved work.|
|CalendarMeeting L107|One employee, meeting ID and date. Store start and end times on the same day.|
|JiraTaskActivity L139|One employee, task ID and activity date. logged_hours can be NULL. has_activity is a separate Boolean.|
|EmployeeWorkingHours L160|One employee and weekday. The model holds the scheduled hours.|
|TimesheetSuggestion L188|Foreign key to a sheet. The reverse name suggestions gives sheet.suggestions. The source type, reference and date locate the source for that sheet’s employee.|

### Why the source link is different

A source can be in either of two tables. The suggestion does not store two foreign keys. Its clean method at L223 checks the saved draft, week and matching owner. Migration 0004_pb02_integrity.py also guards inserts and updates in SQLite, prevents changing linked source identities or deleting linked sources, and protects sheet ownership and week.

> Example. JT01 on Monday and Friday is two valid source days. E02 can also have JT01 on Monday because Maya owns a different sheet. A changed title never changes the identity.


<a id="page-6"></a>
## 06 · Activity diagram

Read down the main path. Follow a side arrow when its condition applies. A rejected form is displayed again with errors and does not load a week.

~~~text
             [ Open My Timesheet ]
                        |
                 Employee role? ----- no ----> [ Deny access ]
                        | yes
                 Valid date? -------- no ----> [ Form errors ]
                        | yes
               [ Monday to Sunday ]
                        |
                 POST Load Week? ---- no ----> [ GET preview ] --+
                        | yes                                    |
               [ Find or create sheet ]                          |
                        |                                        |
                    Draft? ---- no ----> [ Redirect to GET ] ----+
                        | yes                                    |
               [ Filter meetings and Jira ]                      |
                        |                                        |
               [ Detect conflicts and logs ]                     |
                        |                                        |
               [ Refresh rows atomically ]                       |
                        |                                        |
               [ Redirect to GET ] ------------------------------+
                                                                 |
             +---------------------------------------------------+
             v
      [ Read the visible sheet ]
             +--- missing ----> [ Offer Load Week ]
             +--- non-draft --> [ Read-only saved sheet ]
             +--- draft ------> [ Sum known hours and compare ]
                                     |
                              [ Rows or empty message ]
~~~

### Try tracing two paths

On a new week, GET displays a prompt. POST creates the draft. If data exists, the redirected GET displays rows. For TS01, the saved Pending review state bypasses generation. TS04 remains a draft with its existing 2.00 recorded hours.

> Anonymous visitors are redirected to sign-in before these decisions. If lock retries are exhausted the view returns a busy message instead of the successful redirect.


<a id="page-7"></a>
## 07 · Sequence diagram

Time runs downward. Each horizontal arrow identifies a call or return. The browser makes a second request after the redirect. The database never renders the page.

~~~text
Browser         Django view          Service             SQLite
   |                 |                   |                  |
   |-- GET --------->|--- own week lookup ----------------->|
   |<-- preview -----|<-- sheet or none --------------------|
   |                 |                   |                  |
   |-- POST date --->|                   |                  |
   |                 |-- find or create draft ------------->|
   |                 |<-- sheet ----------------------------|
   |                 |-- refresh ------->|                  |
   |                 |                   |-- read draft --->|
   |                 |                   |-- read sources ->|
   |                 |                   |<-- inputs -------|
   |                 |                   |-- sync rows ---->|
   |                 |<-- refresh ends --|                  |
   |<-- 302 Monday --|                   |                  |
   |-- GET Monday -->|-- read visible sheet --------------->|
   |                 |<-- saved draft ----------------------|
   |                 |-- week_summary -->|-- rows, hours -->|
   |                 |                   |<-- data ---------|
   |                 |<-- context keys --|                  |
   |<-- HTML --------|                   |                  |
~~~

### Where to look in the code

The form in my_timesheet.html L7–11 sends the date with a CSRF token. The token helps Django verify the form submission. views.py L157–168 validates the date, chooses the method and merges results. suggestions.py L91–122 performs the write transaction. L125–159 builds the summary without changing rows.

> Pressing Reload after the redirect repeats the last GET. Pressing Load Week requests a fresh calculation. Calendar changes can therefore remain invisible on a simple Reload.


<a id="page-8"></a>
## 08 · Choose the week and calculate hours

### 1  Find the correct local date

In this example Colombo is 5 hours 30 minutes ahead of UTC. Saturday 12 Dec at 18:29 UTC + 05:30 gives Saturday 23:59 in Colombo. One minute later it is Sunday 00:00. A Sunday Jira event becomes eligible then. A Sunday meeting must still finish.

### 2  Find the inclusive date range

Let D be the selected date and w its weekday index. Monday M = D − w days. Sunday S = M + 6 days. For Thursday 10 Dec, w = 3, so M = 7 Dec and S = 13 Dec. Filtering date fields through S includes all of Sunday.

The last eligible Jira date is min(S, local today). At the workbook cutoff this is min(13 Dec, 12 Dec) = 12 Dec. Meetings use a separate finish test on today’s clock time.

### 3  Subtract endpoints before rounding

Let a be the start datetime and b the end datetime. Seconds s = (b − a) in seconds. Hours h = s / (60 × 60). Round h to two decimal places with ROUND_HALF_UP. Apply rounding to each eligible meeting before adding daily totals.

|Interval|Subtraction and division|Stored result|
| --- | --- | --- |
|MT01 09:00–09:30|30 × 60 = 1,800 seconds. 1,800 / 3,600 = 0.5|0.50 Estimated|
|MT04 10:00–11:00|60 × 60 = 3,600. 3,600 / 3,600 = 1|1.00 Estimated|
|MT03 09:30–11:00|90 × 60 = 5,400. 5,400 / 3,600 = 1.5|Blank while overlapping. 1.50 once resolved.|
|Test 10 11:40–12:01|21 × 60 = 1,260. 1,260 / 3,600 = 0.35|0.35 at the end instant|

> Decimal hours are fractions of 60 minutes. 1.50 hours means 90 minutes. 1.30 hours means 78 minutes. Decimal keeps the two-place values consistent with the model’s DecimalField.


<a id="page-9"></a>
## 09 · A visual test for overlaps

Two eligible meetings on the same day have starts a and c and ends b and d. They overlap when a < d AND c < b. Each interval includes its start and stops at its end. A shared endpoint has zero minutes of overlap.

### Ravi  /  Tuesday 8 December

~~~text
            09:00       09:30       10:00       10:30       11:00
              |-----------|-----------|-----------|-----------|
MT02          [===========############)
MT03                      [###########========================)
Shared                    <--- 30m --->
              = one meeting     # shared minutes     ) finish
~~~

Step 1. MT02 starts at 09:00 before MT03 ends at 11:00. True.

Step 2. MT03 starts at 09:30 before MT02 ends at 10:00. True.

Step 3. Shared time = earlier end − later start = 10:00 − 09:30 = 30 minutes. Keep both rows with Overlap, Hours required and NULL hours. The program does not subtract just the shared part.

### Dev  /  Monday 7 December

~~~text
            08:00       08:30       09:00       09:30       10:00
              |-----------|-----------|-----------|-----------|
MT10          [=======================)
MT11                                  [=======================)
                                      ^ one shared endpoint
~~~

08:00 < 10:00 is true. 09:00 < 09:00 is false. Both conditions must hold, so each meeting keeps 1.00 hour. Replacing < with <= would produce a false warning.

> For a chain A–B–C, mark A and B for the first collision, then B and C for the second. The set holds A, B and C once each. Only eligible meetings participate.


<a id="page-10"></a>
## 10 · Decide what a Jira day means

Let L be the daily worklog in hours and A be the separate activity flag. Start with the owner and date filter. If L > 0 use L. Otherwise, if A is true show a blank. Otherwise omit the task. A missing L cannot satisfy the positive check.

|Example|Input|Decision|
| --- | --- | --- |
|JT01 Monday|A true, L = 3.00|3.00 Logged. The same task on Friday gets its own 1.50.|
|JT04 Wednesday|A false, L = 8.00|8.00 Logged. Preserve it even if the day exceeds capacity.|
|JT02 Monday|A true, L missing|Blank, Hours required, No worklog.|
|JT09 Monday|A true, L = 0.00|Blank, Hours required, No worklog.|
|JT05 Thursday|A false, L = 0.00|No suggestion. Test 06 checks a missing log as well.|
|JT10 Sunday|Activity dated 13 Dec|Excluded at the Saturday cutoff, even with a positive log in test 11.|

### Three different warning decisions

Overlap and No worklog are saved as warning_message on an individual suggestion. Hours required is its label. An empty warning string clears an earlier issue on refresh. Over capacity is calculated for the day when the page is read. It never reduces a logged value.

Missing schedule is a fallback displayed when there is no weekday record. An invalid meeting end is a separate model validation error before generation.

### What the workbook excludes

The six excluded references are MT05 cancelled, MT06 declined, MT07 unfinished at cutoff, MT08 pending, JT05 inactive with zero time and JT10 future. MT12 and JT08 belong to 20 November. They are valid in the earlier week.

> Think of NULL as a question mark. A daily total can be 0.00 when every duration is unresolved. The entries themselves remain blank and the count tells you how many need attention.


<a id="page-11"></a>
## 11 · Ravi’s nine suggestions

Use 12 Dec 2026 at 12:00 Asia/Colombo for this workbook exercise. This is the test clock. The running application uses real local time.

|Day and reference|Known hours|What Ravi sees|
| --- | --- | --- |
|Mon 7 · MT01|0.50|Daily stand-up, Portal, Estimated|
|Mon 7 · JT01|3.00|Build sign-in form, Portal, Logged|
|Mon 7 · JT02|Blank|Style dashboard, No worklog|
|Tue 8 · MT02|Blank|Client review, Overlap|
|Tue 8 · MT03|Blank|Sprint planning, Overlap|
|Tue 8 · JT03|2.00|Test navigation, Logged|
|Wed 9 · MT04|1.00|Design review, Estimated|
|Wed 9 · JT04|8.00|Fix validation, Logged|
|Fri 11 · JT01|1.50|Build sign-in form, Logged|

### Work through the sums

For a date d let T(d) be the sum of its known durations. Let C(d) be that employee’s scheduled hours. Excess E(d) = max(0, T(d) − C(d)) for a configured schedule. If C is unknown, E is unknown too.

Monday gives 0.50 + 3.00 = 3.50 with one blank. Tuesday gives only 2.00 with two blanks. Wednesday gives 1.00 + 8.00 = 9.00. Ravi’s capacity is 8.00, so max(0, 9 − 8) = 1.00 over capacity. Friday gives 1.50.

The week adds 3.50 + 2.00 + 9.00 + 0 + 1.50 + 0 + 0 = 16.00. Count the rows to get 9 unconfirmed. Count the blanks to get 3 requiring hours. The new draft keeps 0.00 recorded hours.

> Exercise. If MT02 is cancelled, MT03 regains 1.50. With everything else unchanged the prediction is 8 rows, 17.50 known hours and 1 blank. This is a worked variation, not the baseline fixture.


<a id="page-12"></a>
## 12 · Maya and Dev have different limits

The same function produces different warnings because EmployeeWorkingHours is keyed by owner and weekday. The sample’s public holiday and leave records do not change Stage 04 capacity.

|Employee|Mon–Thu|Friday|Sat–Sun|
| --- | --- | --- | --- |
|Ravi · E01|8.00|8.00|0.00|
|Maya · E02|6.00|4.00|0.00|
|Dev · E03|7.00|7.00|0.00|

### Maya Fernando · E02

Monday JT09 is active with a zero log. The row is blank, so known hours = 0.00 and excess = max(0, 0 − 6) = 0. Friday MT09 runs 09:00–10:00, so 60 / 60 = 1.00. JT06 adds 4.00. T = 1 + 4 = 5.00. Friday’s C = 4.00. E = max(0, 5 − 4) = 1.00.

Maya’s week has three unconfirmed rows, one blank and 5.00 known hours. Using a universal eight-hour schedule would hide her Friday warning.

### Dev Costa · E03

MT10 and MT11 touch without overlapping. Each contributes 60 / 60 = 1.00. JT07 adds 5.00. T = 1 + 1 + 5 = 7.00. C = 7.00. E = max(0, 7 − 7) = 0.00. All three rows have hours and no capacity warning appears.

### Check the boundaries

Ravi’s earlier week has MT12 at 1.00 and JT08 at 1.00 on 20 Nov. Maya’s 23–29 Nov week is empty. At the fixed cutoff Ravi’s Saturday has no eligible meeting. Test 10 changes MT07 to exercise 0.35 hours against a configured zero.

> 17 expected suggestions = 2 earlier Ravi rows + 9 main Ravi rows + 3 Maya rows + 3 Dev rows. The workbook’s 11 daily checks include days with no rows.


<a id="page-13"></a>
## 13 · A beginner’s guide to Django syntax

### Read a query from left to right

A manager such as objects starts a query. filter narrows it. Arguments separated by commas mean AND. An additional filter also means AND. Q groups a condition and the vertical bar joins alternatives with OR. F names another column of the same database row.

|Term|Meaning in this project|
| --- | --- |
|QuerySet|A reusable description of rows. list, iteration, len and similar operations can execute it. exists asks only whether any row is present.|
|__range / __gt / __lt / __lte|Inclusive endpoints, greater than, less than and less than or equal to. Double underscores also follow relationships.|
|pk / employee_id|pk is a record’s database identity. On a sheet, employee_id stores a foreign key. On EmployeeProfile, employee_id is the public code such as E01.|
|get / first|Appropriate for exactly one match versus the first match or None. get raises when zero or multiple rows match.|
|get_or_create|Return the existing object and False, or insert with defaults and return the new object and True. Database uniqueness protects competing inserts.|
|None / NULL / blank|Python’s missing value, its database form and the empty display. An empty warning is instead an empty string.|
|self / cls / super|Current object, current class and access to inherited behaviour.|
|def / return / yield|Define a function, finish with a result, or provide one item and pause a generator.|
|try / except / finally|Attempt an operation, handle a named failure, and run cleanup even if the operation failed.|
|with / as / @|Manage setup and cleanup, bind a name, and apply a decorator to a function or method.|

> Indentation marks the body of a Python block. Parentheses allow a statement to continue on another line. A comma can separate arguments or pack a tuple. A single equals assigns or names an argument. Double equals compares values.


<a id="page-14"></a>
## 14 · Flag a bad end time

CalendarMeeting.clean receives the meeting as self. Django calls it during full_clean in ValidatedRecord.save. A valid meeting returns implicitly with None. An invalid interval raises a field error before SQL runs.

**portal/models.py** · L1

~~~python
from datetime import date, time
~~~

**portal/models.py** · L117-122

~~~python
    def clean(self):
        super().clean()
        # Report the problem at data entry, before the database rejects the interval.
        if isinstance(self.start_time, time) and isinstance(self.end_time, time):
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "Meeting end time must be later than start time."})
~~~

| Line | What it does and why |
| ---: | --- |
| 1 | Import date for existing date checks and time for checking clock values. |
| 117 | Define the model validation hook inside CalendarMeeting. The instance carries both endpoints. |
| 118 | Run inherited validation first so future base rules still apply. |
| 119 | Explain why this check belongs here. Python ignores the comment. |
| 120 | Compare only two time objects. A failed field conversion may leave a string or missing value for Django to report separately. |
| 121 | Reject equal or earlier ends. The model represents a single local date, so an overnight interval is invalid. |
| 122 | Stop saving. The dictionary associates a readable message with end_time so the caller knows what to correct. |

> **Follow the result.** MT01 starts at 09:00. Both 09:00 and 08:00 fail as end times. Without this hook the database constraint still protects the data, but the caller loses this specific message. No employee warning row is created.

<a id="page-15"></a>
## 15 · Read the service imports

portal/views.py calls two public operations in this file. One refreshes a draft, the other reads the saved rows. This module has no HTTP request or template dependency.

**portal/suggestions.py** · L1-16

~~~python
"""Generate draft suggestions and summarise saved rows without changing recorded time."""

from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from .models import (
    CalendarMeeting, EmployeeWorkingHours, JiraTaskActivity, MeetingResponse,
    SourceType, SuggestionLabel, Timesheet, TimesheetStatus,
)
~~~

| Line | What it does and why |
| ---: | --- |
| 1 | This module docstring records the boundary between suggested and recorded time. |
| 3 | defaultdict creates an empty list the first time a date is used. |
| 4 | datetime joins a date and time. timedelta represents elapsed days or seconds. |
| 5 | Decimal handles base-ten arithmetic. ROUND_HALF_UP decides exact rounding ties. |
| 6 | combinations gives each unordered meeting pair once. |
| 7 | ZoneInfo supplies the rules for a named local time zone. |
| 9 | transaction provides atomic, the all-or-nothing wrapper for a refresh. |
| 10 | F refers to a column in the same row. Q combines database conditions with OR. |
| 11 | Django timezone gets the current instant and converts it to local time. |
| 13 | The leading dot selects models.py in this portal package. Parentheses allow several lines. |
| 14 | Load the three input tables and the allowed meeting responses. |
| 15 | Load source and label choices, the weekly sheet and its allowed statuses. |
| 16 | End the grouped import. These names now refer to the existing model definitions. |

> **Follow the result.** For MT01, CalendarMeeting supplies the times, Decimal produces 0.50 and SuggestionLabel supplies Estimated. Missing imports cause a name or import error before the corresponding calculation can run.

<a id="page-16"></a>
## 16 · Choose completed meetings

Inputs are the saved sheet and a local datetime called now. The result is a QuerySet, a description of a database query. source_rows turns it into a list before checking overlaps.

**portal/suggestions.py** · L19-29

~~~python
def eligible_meetings(sheet, now):
    week_end = sheet.week_start + timedelta(days=6)
    return CalendarMeeting.objects.filter(
        employee_id=sheet.employee_id,
        meeting_date__range=(sheet.week_start, week_end),
        response_status=MeetingResponse.ACCEPTED,
        end_time__gt=F("start_time"),
    ).filter(
        Q(meeting_date__lt=now.date())
        | Q(meeting_date=now.date(), end_time__lte=now.time())
    )
~~~

| Line | What it does and why |
| ---: | --- |
| 19 | Define the reusable query. sheet identifies one owner and Monday. |
| 20 | Add six days because Monday itself counts as day one. |
| 21 | Return matching CalendarMeeting rows through the objects manager. |
| 22 | Match the underlying employee key. A different employee may use the same meeting ID. |
| 23 | The inclusive range keeps Monday and Sunday and rejects other weeks. |
| 24 | Use the accepted choice. Pending, cancelled and declined responses cannot pass. |
| 25 | Compare this row’s end with its own start. __gt means strictly greater than. |
| 26 | Chain another filter. Both sets of conditions must be true. |
| 27 | The first Q accepts an earlier local date. __lt means less than. |
| 28 | The vertical bar means OR. Today qualifies only when the end is at or before the current local time. |
| 29 | Close the time condition and return the lazy query. |

> **Follow the result.** At noon on 12 Dec, MT07 ends at 16:00 and fails. At 16:00 exactly it qualifies if still accepted. Without the end check an unfinished invitation could add hours or cause a false conflict.

<a id="page-17"></a>
## 17 · Detect every overlapping pair

Input is the eligible meeting list for one employee. Output is a set of internal database IDs. A set keeps each ID once even when a meeting conflicts with several others.

**portal/suggestions.py** · L32-43

~~~python
def overlapping_ids(meetings):
    by_date = defaultdict(list)
    for meeting in meetings:
        by_date[meeting.meeting_date].append(meeting)

    conflicts = set()
    for daily_meetings in by_date.values():
        for first, second in combinations(daily_meetings, 2):
            # Strict comparisons allow one meeting to start when another ends.
            if first.start_time < second.end_time and second.start_time < first.end_time:
                conflicts.update((first.pk, second.pk))
    return conflicts
~~~

| Line | What it does and why |
| ---: | --- |
| 32 | Define the conflict finder. Employee filtering already happened in eligible_meetings. |
| 33 | Create a dictionary whose missing keys get separate empty lists. |
| 34 | Read each eligible meeting in turn. |
| 35 | Use its local date as the key and append the full meeting object. |
| 37 | Start an empty set of conflicting primary keys. |
| 38 | Visit one date’s list at a time. Equal times on separate dates are harmless. |
| 39 | Unpack each unique pair into first and second. A meeting never compares with itself. |
| 40 | Explain why an endpoint alone does not count. |
| 41 | Both strict comparisons must hold. If either interval finishes first without sharing time, skip the pair. |
| 42 | Add both database primary keys. Neither meeting wins. |
| 43 | Return the complete set after all dates, including an empty set if no pair overlaps. |

> **Follow the result.** MT02 and MT03 both enter the set. For n meetings on a day, n × (n − 1) / 2 pairs are checked. Three meetings give 3 × 2 / 2 = 3 checks. Grouping prevents unnecessary checks across dates.

<a id="page-18"></a>
## 18 · Convert a duration to decimal hours

meeting_hours accepts a valid same-day CalendarMeeting. source_rows calls it only for a meeting outside the conflict set. The output is a Decimal with two fractional digits.

**portal/suggestions.py** · L46-50

~~~python
def meeting_hours(meeting):
    start = datetime.combine(meeting.meeting_date, meeting.start_time)
    end = datetime.combine(meeting.meeting_date, meeting.end_time)
    seconds = Decimal(str((end - start).total_seconds()))
    return (seconds / 3600).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
~~~

| Line | What it does and why |
| ---: | --- |
| 46 | Name the calculation and bind the input object to meeting. |
| 47 | Build the start datetime from the meeting date and start clock time. |
| 48 | Build the end datetime on the same date. Two time objects alone cannot be subtracted directly. |
| 49 | Subtract to get a timedelta. total_seconds returns a float. Converting its text to Decimal avoids importing the full binary float expansion. |
| 50 | Divide seconds by 3,600. quantize fixes the scale to hundredths. ROUND_HALF_UP rounds a positive halfway value upwards. |

> **Follow the result.** MT01 gives 1,800 / 3,600 = 0.50. A 20-minute example gives 1,200 / 3,600 = 0.333… → 0.33. Without conversion, a duration in seconds would be added to Jira hours in a different unit.

<a id="page-19"></a>
## 19 · Filter tasks and prepare field values

eligible_tasks returns a QuerySet for a sheet and local date. suggestion_details accepts five values and returns the dictionary used for both inserts and updates.

**portal/suggestions.py** · L53-68

~~~python
def eligible_tasks(sheet, today):
    last_day = min(today, sheet.week_start + timedelta(days=6))
    return JiraTaskActivity.objects.filter(
        employee_id=sheet.employee_id,
        activity_date__range=(sheet.week_start, last_day),
    ).filter(Q(logged_hours__gt=0) | Q(has_activity=True))


def suggestion_details(name, project, hours, label, warning=""):
    return {
        "activity_name": name,
        "project_name": project,
        "suggested_hours": hours,
        "suggestion_label": SuggestionLabel.HOURS_REQUIRED if hours is None else label,
        "warning_message": warning,
    }
~~~

| Line | What it does and why |
| ---: | --- |
| 53 | Accept the sheet and the current local date without a time component. |
| 54 | Choose the earlier of Sunday and today. A future week has an empty range. |
| 55 | Start the JiraTaskActivity query. |
| 56 | Limit activity to the sheet owner. |
| 57 | Select dates from Monday through the cutoff, inclusive. |
| 58 | Accept a positive daily log OR an activity event. A positive log works even when has_activity is False. |
| 61 | Accept the name, project, proposed hours, normal label and an optional warning defaulting to empty text. |
| 62 | Start a dictionary whose keys match TimesheetSuggestion fields. |
| 63 | Copy the readable activity title. |
| 64 | Carry the project across for the table. |
| 65 | Keep a Decimal or None for an unresolved value. |
| 66 | Use Hours required for None. Otherwise keep the supplied Logged or Estimated choice. |
| 67 | Copy the warning, including an empty string to clear a previous warning. |
| 68 | Return the completed field mapping. |

> **Follow the result.** JT04 passes with 8.00 despite no separate activity. JT05 fails both conditions. JT02 passes on activity and gets Hours required. Without a shared mapping a refresh could leave an old warning on a newly logged task.

<a id="page-20"></a>
## 20 · Turn meetings into suggestion candidates

source_rows is a generator. Every yield supplies four items to refresh_suggestions, then pauses until the loop asks for another. No database writes happen here.

**portal/suggestions.py** · L71-80

~~~python
def source_rows(sheet, now):
    meetings = list(eligible_meetings(sheet, now))
    conflicts = overlapping_ids(meetings)
    for meeting in meetings:
        conflict = meeting.pk in conflicts
        yield SourceType.CALENDAR, meeting.meeting_id, meeting.meeting_date, suggestion_details(
            meeting.activity_name, meeting.project_name,
            None if conflict else meeting_hours(meeting),
            SuggestionLabel.ESTIMATED, "Overlap" if conflict else "",
        )
~~~

| Line | What it does and why |
| ---: | --- |
| 71 | Accept a sheet and one local timestamp for the whole generation. |
| 72 | Evaluate the eligible query once. The list can be read for conflicts and again for output. |
| 73 | Store the conflict ID set returned by overlapping_ids. |
| 74 | Visit each meeting, including conflicting ones. |
| 75 | Membership gives a Boolean for this meeting’s internal key. |
| 76 | Yield the Calendar choice, external reference, local date and the following details dictionary. |
| 77 | Pass the meeting’s activity and project text. |
| 78 | Use None on conflict. The conditional expression calls meeting_hours only otherwise. |
| 79 | Supply the normal Estimated label and a conditional Overlap warning. The helper overrides the label when hours are missing. |
| 80 | Finish the details call and yield the four-part result. |

> **Follow the result.** For MT02 the candidate contains Calendar, MT02, 8 Dec and details holding blank hours, Hours required and Overlap. Omitting those candidates would hide the problem from Ravi.

<a id="page-21"></a>
## 21 · Turn Jira logs into candidates

This is the second loop of the same generator. Each Jira source already represents one task, one employee and one date.

**portal/suggestions.py** · L82-88

~~~python
    for task in eligible_tasks(sheet, now.date()):
        # A zero log on an active day means the duration is still unknown.
        hours = task.logged_hours or None
        yield SourceType.JIRA, task.task_id, task.activity_date, suggestion_details(
            task.task_title, task.project_name, hours,
            SuggestionLabel.LOGGED, "No worklog" if hours is None else "",
        )
~~~

| Line | What it does and why |
| ---: | --- |
| 82 | Use the date from the same local clock as the meeting filter. Iterate over eligible tasks. |
| 83 | Document why a zero worklog does not prove zero time worked. |
| 84 | Python or keeps a positive Decimal. Zero and None both fall through to None. Stage 02 forbids negative logs. |
| 85 | Yield the Jira source type, external task reference, activity date and details. |
| 86 | Map task_title to the common activity name and preserve the project. |
| 87 | Supply Logged as the normal label. Missing hours add No worklog and trigger Hours required in suggestion_details. |
| 88 | Close the helper call. When no tasks remain the generator ends. |

> **Follow the result.** JT01 yields 3.00 on Monday and 1.50 on Friday. Without the date, the two logs could be confused. No remaining estimate or spare capacity enters this calculation.

<a id="page-22"></a>
## 22 · Open a transaction and identify a row

refresh_suggestions accepts an existing sheet and changes its saved suggestions. Its return value is None. The view uses the saved sheet, then redirects the browser.

**portal/suggestions.py** · L91-106

~~~python
@transaction.atomic
def refresh_suggestions(sheet):
    # Recheck the saved status in case a caller holds an older draft.
    draft = Timesheet.objects.select_for_update().filter(
        pk=sheet.pk, employee_id=sheet.employee_id, status=TimesheetStatus.DRAFT,
    ).first()
    if not draft:
        return

    now = timezone.localtime(timezone=ZoneInfo("Asia/Colombo"))
    active_ids = []
    for source, reference, day, details in source_rows(draft, now):
        row, created = draft.suggestions.get_or_create(
            source_type=source, source_reference_id=reference, activity_date=day,
            defaults=details,
        )
~~~

| Line | What it does and why |
| ---: | --- |
| 91 | Wrap this function in a transaction. An escaping error rolls back changes made in this refresh. |
| 92 | Bind the candidate timesheet to sheet. |
| 93 | A caller may still hold a draft object after someone changed its status. |
| 94 | Ask for a locked read where supported. SQLite does not provide a row lock through select_for_update. |
| 95 | Require the original primary key, same owner and a currently saved Draft status. |
| 96 | first returns the matching sheet or None. The primary key is unique. |
| 97 | If no eligible draft was found, stop before reading sources. |
| 98 | Return None without touching suggestions. |
| 100 | Get the real current instant in Colombo once. Only tests replace the clock. |
| 101 | Create a list of suggestion primary keys that should survive the refresh. |
| 102 | Unpack each generator result into source type, external ID, date and field dictionary. |
| 103 | Use the draft’s reverse relation to find a suggestion or create it. row is the object and created is a Boolean. |
| 104 | Use the three remaining identity fields. The reverse manager already supplies the timesheet. |
| 105 | Use details only for insertion. Existing values are checked separately below. |
| 106 | Finish the database lookup and unpack its result. |

> **Follow the result.** If a cached draft has become Approved, line 98 exits. Without this recheck an old Python object could authorize an invalid refresh. Draft creation in views.py happens before this transaction, so a failed refresh can leave a draft available for retry.

<a id="page-23"></a>
## 23 · Update changed fields and remove stale rows

Continue inside refresh_suggestions. Keep all eligible primary keys, patch only changed unconfirmed fields, then remove obsolete unconfirmed rows on this one draft.

**portal/suggestions.py** · L107-122

~~~python
        active_ids.append(row.pk)
        if created or row.confirmation_status != "unconfirmed":
            continue
        changed = []
        for field, value in details.items():
            if getattr(row, field) != value:
                setattr(row, field, value)
                changed.append(field)
        if changed:
            row.save(update_fields=changed)

    # Remove only obsolete draft suggestions, never their source records.
    obsolete = draft.suggestions.filter(confirmation_status="unconfirmed").exclude(pk__in=active_ids)
    # Avoid taking a SQLite write lock on unchanged weeks.
    if obsolete.exists():
        obsolete.delete()
~~~

| Line | What it does and why |
| ---: | --- |
| 107 | Remember this suggestion before any continue. Otherwise cleanup could delete a valid row. |
| 108 | A newly inserted row already has its details. The second guard protects future reviewed statuses. |
| 109 | Skip to the next candidate in either case. |
| 110 | Start a fresh list of changed field names for this existing row. |
| 111 | items yields each expected field name and value. |
| 112 | getattr reads the current attribute by name. Compare it with the new value. |
| 113 | setattr changes that attribute on the in-memory model. |
| 114 | Remember its name for the database update. |
| 115 | An empty list is false. Avoid saving rows whose fields already match. |
| 116 | Persist only changed columns. The existing save method also runs model validation. |
| 118 | Describe which rows cleanup may remove. Calendar and Jira tables remain intact. |
| 119 | Find unconfirmed draft rows whose primary key is absent from the eligible list. |
| 120 | Explain why the next read can avoid a redundant SQLite write. |
| 121 | exists checks whether there is at least one obsolete row. |
| 122 | Delete that filtered set only. A failure here also rolls back earlier changes in this refresh. |

> **Follow the result.** Cancel MT02. Its key disappears, MT03 regains 1.50 and loses Overlap, then MT02’s suggestion is removed. If no source qualifies the active list is empty and all unconfirmed rows on this draft become obsolete.

<a id="page-24"></a>
## 24 · Build seven daily containers

week_summary reads a sheet and prepares template data. It never saves a model. The worksheet uses Monday = 0 through Sunday = 6.

**portal/suggestions.py** · L125-139

~~~python
def week_summary(sheet):
    schedule = dict(EmployeeWorkingHours.objects.filter(
        employee_id=sheet.employee_id,
    ).values_list("weekday", "working_hours"))
    days = {}
    for weekday in range(7):
        day = sheet.week_start + timedelta(days=weekday)
        days[day] = {
            "date": day, "rows": [], "total": Decimal("0.00"),
            "capacity": schedule.get(weekday), "excess": None,
        }

    rows = sheet.suggestions.filter(confirmation_status="unconfirmed").order_by(
        "activity_date", "source_type", "source_reference_id",
    )
~~~

| Line | What it does and why |
| ---: | --- |
| 125 | Accept the draft selected by the GET view. |
| 126 | Start a dictionary from filtered working-hour records. |
| 127 | Read only this employee’s schedule. |
| 128 | values_list gives weekday and hours pairs. dict turns them into a lookup such as Friday key 4 → 4.00 for Maya. |
| 129 | Create an empty dictionary keyed by real dates. |
| 130 | range(7) supplies the seven integers 0 through 6. |
| 131 | Add that many days to the Monday date. |
| 132 | Create a fresh record for that calendar date. |
| 133 | Keep the date, a separate empty suggestion list and a Decimal accumulator. |
| 134 | Look up capacity. Missing keys return None. Leave excess unknown until totals are ready. |
| 135 | Close the record and continue to the next date. |
| 137 | Select this sheet’s unconfirmed suggestions and specify ordering. |
| 138 | Sort by day, then source, then external reference for stable display. |
| 139 | Finish the query. Iteration below loads its results. |

> **Follow the result.** Without this schedule lookup Maya might incorrectly get eight hours on Friday. The seven records also let tests examine empty days even though the template displays tables only for populated dates.

<a id="page-25"></a>
## 25 · Count unknowns and calculate daily excess

This part of week_summary separates row count, unknown count and numeric hours. The day variable now refers to a daily dictionary.

**portal/suggestions.py** · L140-152

~~~python
    required = 0
    for row in rows:
        day = days[row.activity_date]
        day["rows"].append(row)
        if row.suggested_hours is None:
            required += 1
        else:
            day["total"] += row.suggested_hours

    for day in days.values():
        # A missing schedule is different from a scheduled day off.
        if day["capacity"] is not None:
            day["excess"] = max(Decimal("0.00"), day["total"] - day["capacity"])
~~~

| Line | What it does and why |
| ---: | --- |
| 140 | Start the weekly count of unresolved durations at zero. |
| 141 | Take one saved suggestion from the ordered QuerySet. |
| 142 | Look up its date in days. The Stage 02 week constraint keeps this key in range. |
| 143 | Append the object even if its duration is missing. |
| 144 | Use identity comparison with None to distinguish unknown from numeric zero. |
| 145 | Increment the unknown count once per missing duration. |
| 146 | For any known Decimal take the numeric branch. |
| 147 | Add the value to this date’s accumulator without changing recorded hours. |
| 149 | After all rows, visit every daily record. |
| 150 | Explain why absent capacity differs from a configured zero. |
| 151 | Calculate excess only when a schedule exists. Zero is a valid capacity. |
| 152 | Subtract capacity from total and keep the larger of that difference and zero. A negative gap cannot become overtime. |

> **Follow the result.** Ravi’s Tuesday has two blanks and 2.00 known hours. max(0, 2 − 8) = 0. Maya’s Friday gives max(0, 5 − 4) = 1. Without the None check a missing schedule could cause an arithmetic error.

<a id="page-26"></a>
## 26 · Return the weekly template context

The final dictionary connects the read-only calculation to context.update in views.py. It contains display values and model instances, so the template can use Django’s choice labels.

**portal/suggestions.py** · L154-159

~~~python
    return {
        "days": list(days.values()),
        "suggested_total": sum(day["total"] for day in days.values()),
        "unconfirmed_count": len(rows),
        "required_count": required,
    }
~~~

| Line | What it does and why |
| ---: | --- |
| 154 | Begin the return value. No timesheet total is assigned. |
| 155 | Convert the seven date-ordered daily records to a list for the template loop. |
| 156 | The generator expression passes each daily total to sum. Unknown durations were skipped earlier. |
| 157 | len counts the already evaluated rows, including entries without hours. |
| 158 | Pass back the separate missing-duration count. |
| 159 | Close the dictionary and return it to the calling view. |

> **Follow the result.** For Ravi the keys give seven daily records, 16.00 known hours, 9 unconfirmed and 3 requiring hours. If one of these names differs from the template variable, Django normally renders an empty value.

<a id="page-27"></a>
## 27 · Find or create one weekly draft

load_employee_week takes the signed-in user and Monday. It returns a Timesheet on success or None after repeated lock failures. The imports below are the two additions to the view module.

**portal/views.py** · L3

~~~python
from random import uniform
~~~

**portal/views.py** · L22

~~~python
from .suggestions import refresh_suggestions, week_summary
~~~

**portal/views.py** · L103-119

~~~python
def load_employee_week(user, monday):
    sheets = visible_timesheets(user)
    max_attempts = 6
    for attempt in range(max_attempts):
        try:
            try:
                # get_or_create wraps the insert in a transaction. The existing
                # employee/week constraint decides which concurrent insert wins.
                sheet, _ = sheets.get_or_create(
                    employee=user.employeeprofile,
                    week_start=monday,
                    defaults={
                        "timesheet_id": "TS" + uuid4().hex[:16].upper(),
                        "total_hours": Decimal("0.00"),
                        "status": TimesheetStatus.DRAFT,
                    },
                )
~~~

| Line | What it does and why |
| ---: | --- |
| 3 | Import uniform for a random pause between lock retries. |
| 22 | Import the write operation and the separate read operation from suggestions.py. |
| 103 | Define the weekly helper used by the POST branch. |
| 104 | Start with the permission-filtered QuerySet from permissions.py. |
| 105 | Allow at most six attempts for transient SQLite locks. |
| 106 | attempt takes values 0 through 5. A successful return ends the loop. |
| 107 | The outer try covers draft lookup and refresh for lock handling. |
| 108 | The inner try limits validation recovery to draft creation. |
| 109 | Explain that Django protects the insert within get_or_create. |
| 110 | The database’s employee and Monday constraint settles competing inserts. |
| 111 | Unpack the object and creation flag. The underscore shows this flag is unused here. |
| 112 | Use the authenticated profile, ignoring any employee ID in the request. |
| 113 | Use Monday so different dates from the same week select the same sheet. |
| 114 | These defaults are applied only for a newly created sheet. |
| 115 | Build a readable TS prefix followed by 16 uppercase hexadecimal characters from a random UUID. |
| 116 | Initialize recorded time as a two-place Decimal zero. |
| 117 | Give a new sheet the Draft choice. |
| 118 | Close the creation-only dictionary. |
| 119 | Finish the lookup. Existing sheets retain their original ID, total and status. |

> **Follow the result.** Selecting 10 Dec and then 13 Dec resolves to 7 Dec both times. Creating a new sheet unconditionally would violate the unique employee/week constraint.

<a id="page-28"></a>
## 28 · Recover from races and transient locks

The inner exception handler deals with a competing draft insert. The outer one retries transient database locks. A normal return carries the loaded sheet to my_timesheet.

**portal/views.py** · L120-135

~~~python
            except ValidationError:
                # PB-01's full_clean can see a concurrent insert before SQLite does.
                sheet = sheets.filter(week_start=monday).first()
                if sheet is None:
                    raise
            if sheet.status == TimesheetStatus.DRAFT:
                refresh_suggestions(sheet)
            return sheet
        except OperationalError as error:
            # SQLite can briefly lock the table when two requests read then write.
            if "locked" not in str(error).lower():
                raise
            if attempt == max_attempts - 1:
                return None
            # Stagger retries so concurrent requests do not repeatedly collide.
            sleep(uniform(0.025, 0.075) * (attempt + 1))
~~~

| Line | What it does and why |
| ---: | --- |
| 120 | Catch Django validation errors arising inside the inner try. |
| 121 | Explain that full_clean can notice the other request’s new draft. |
| 122 | Read the same Monday again through the scoped QuerySet. |
| 123 | If it is absent, the validation error cannot be explained by an existing sheet. |
| 124 | A bare raise preserves the original exception and traceback. |
| 125 | Check the saved status before calling the suggestion service. |
| 126 | Generate or refresh the draft. Errors here are outside the inner validation handler. |
| 127 | Return even a non-draft sheet for the read-only page. |
| 128 | Bind database operational errors to error for inspection. |
| 129 | Explain the short read/write contention possible on SQLite. |
| 130 | Convert the error to lowercase text. Retry only messages containing locked. |
| 131 | Propagate unrelated failures so genuine errors stay visible. |
| 132 | The final zero-based attempt is 6 − 1 = 5. |
| 133 | Signal exhaustion with None so the view can show a busy message. |
| 134 | Explain why waiting different amounts helps two requests separate. |
| 135 | Sleep for a random 0.025–0.075 seconds multiplied by attempt plus one, then retry. |

> **Follow the result.** The first pause is 25–75 ms. The fifth is 125–375 ms. There is no sleep after the sixth failure. Staggering reduces collisions but cannot guarantee success under every load.

<a id="page-29"></a>
## 29 · Check who is requesting the page

These existing Stage 03 lines explain how the Stage 04 calls are reached. A decorator beginning with @ wraps the view in extra behaviour.

**portal/views.py** · L138-156

~~~python
@never_cache
@login_required(login_url="portal:sign_in", redirect_field_name=None)
@require_http_methods(["GET", "POST"])
def my_timesheet(request):
    user = request.user
    if portal_role(user) != "employee":
        return HttpResponseForbidden("Access denied.", content_type="text/plain")

    today = timezone.localdate(timezone=ZoneInfo("Asia/Colombo"))
    data = request.POST if request.method == "POST" else request.GET
    if request.method == "GET" and "date" not in data:
        data = {"date": today.isoformat()}
    form = WeekSelectionForm(data)
    context = {
        "role": "employee",
        "code": user.employeeprofile.employee_id,
        "name": user.get_full_name() or user.get_username(),
        "form": form,
    }
~~~

| Line | What it does and why |
| ---: | --- |
| 138 | Add cache prevention headers to this private page. |
| 139 | Require authentication. Send anonymous users to the named sign-in route without a next parameter. |
| 140 | Allow GET and POST. Reject other methods. |
| 141 | Django supplies the HTTP request. This function returns an HTTP response. |
| 142 | Read the authenticated account from the request. |
| 143 | Use portal_role to require an employee profile without a conflicting manager role. |
| 144 | Return HTTP 403 with a plain message if the role fails. |
| 146 | Resolve today according to Colombo rather than a UTC calendar date. |
| 147 | Choose submitted form data for POST or the query string for GET. |
| 148 | A GET without a date needs a default. |
| 149 | Use ISO year-month-day text for the date input. |
| 150 | Bind the data to the existing form so its date validation runs. |
| 151 | Start the dictionary passed to the page. |
| 152 | Tell the shared workspace which role is active. |
| 153 | Display the profile’s employee code. |
| 154 | Prefer a full name and fall back to the username. |
| 155 | Provide the bound form with values and errors. |
| 156 | Finish the initial context. No sheet has been created. |

> **Follow the result.** Ravi opens My Timesheet through GET. A manager using the same route stops at 403. Without this role gate, the view could try to access an employee profile that the account does not have.

<a id="page-30"></a>
## 30 · Follow POST, redirect and GET

The only new GET lines are 167–168. The surrounding workflow is included so you can trace how saved data reaches the template.

**portal/views.py** · L157-175

~~~python
    if form.is_valid():
        selected = form.cleaned_data["date"]
        monday = selected - timedelta(days=selected.weekday())
        sunday = monday + timedelta(days=6)
        if request.method == "POST":
            if load_employee_week(user, monday) is not None:
                return redirect(reverse("portal:my_timesheet", query={"date": monday.isoformat()}))
            form.add_error(None, "The database is busy. Please try Load Week again.")
        else:
            context["sheet"] = visible_timesheets(user).filter(week_start=monday).first()
            if context["sheet"] and context["sheet"].status == TimesheetStatus.DRAFT:
                context.update(week_summary(context["sheet"]))

        context.update(week_start=monday, week_end=sunday)
        if (monday - date.min).days >= 7:
            context["previous_week"] = monday - timedelta(days=7)
        if (date.max - sunday).days >= 7:
            context["next_week"] = monday + timedelta(days=7)
    return render(request, "portal/my_timesheet.html", context)
~~~

| Line | What it does and why |
| ---: | --- |
| 157 | Proceed only after date and complete-week validation pass. |
| 158 | Read the converted Python date from cleaned_data. |
| 159 | weekday gives Monday 0 through Sunday 6. Subtract the offset to reach Monday. |
| 160 | Add six days for Sunday. |
| 161 | Only POST may load and refresh a draft. |
| 162 | Call the helper. None means repeated lock failures. |
| 163 | Resolve the named URL with Monday as the date query and return a redirect. The browser follows it with GET. |
| 164 | Attach a form-wide error if the helper could not return a sheet. |
| 165 | The other allowed method is GET. |
| 166 | Read the signed-in user’s visible sheet for this Monday or return None. |
| 167 | Require both an existing sheet and Draft status before summarising. |
| 168 | Merge the four week_summary keys into the template dictionary. This path does no generation. |
| 170 | Supply both endpoints for the week heading. |
| 171 | Guard against moving before Python’s minimum date. |
| 172 | Provide the previous Monday when safe. |
| 173 | Guard against exceeding the largest complete week. |
| 174 | Provide the next Monday when safe. |
| 175 | Render my_timesheet.html with the resulting context, including validation errors on invalid requests. |

> **Follow the result.** Thursday 10 Dec has weekday 3. Subtract three days to obtain Monday 7 Dec, then add six to get Sunday 13 Dec. A browser reload repeats GET. Without the redirect it could resubmit the form.

<a id="page-31"></a>
## 31 · Render the summary and daily warnings

The template receives sheet from views.py and the summary from suggestions.py. Double braces print a value. Tags inside {% and %} control branches and loops.

**portal/templates/portal/my_timesheet.html** · L35-54

~~~html
    {% if sheet.status == "draft" %}
        <section class="panel week-summary">
            <h2>Suggestions</h2>
            <p>Known suggested hours <strong>{{ suggested_total|floatformat:2 }}</strong>
                &middot; Unconfirmed {{ unconfirmed_count }} &middot; Hours required {{ required_count }}</p>
            {% if not unconfirmed_count %}
                <p>No suggestions for this week. Select Load Week to check for new activity.</p>
            {% endif %}
        </section>
        {% for day in days %}
            {% if day.rows %}
                <section class="panel week-summary">
                    <h2>{{ day.date|date:"l, j M Y" }}</h2>
                    <p>{{ day.total|floatformat:2 }} suggested hours
                        {% if day.capacity != None %} / {{ day.capacity|floatformat:2 }} scheduled
                        {% else %}&middot; Schedule unavailable{% endif %}
                    </p>
                    {% if day.excess %}
                        <p class="error">Over capacity by {{ day.excess|floatformat:2 }} h</p>
                    {% endif %}
~~~

| Line | What it does and why |
| ---: | --- |
| 35 | Keep the suggestions area inside the existing draft-only branch. |
| 36 | Use existing panel and week-summary classes for the summary card. |
| 37 | Give this section a level-two heading. |
| 38 | Emphasise the known total. The pipe applies floatformat with two decimal places. |
| 39 | Use HTML middle dots to separate the two counts and end the paragraph. |
| 40 | A zero unconfirmed count makes this branch true. |
| 41 | Tell the employee how to request a refresh when there are no rows. |
| 42 | Close the empty-state condition. |
| 43 | End the summary section. |
| 44 | Loop through the seven daily dictionaries in order. |
| 45 | Skip a day with an empty rows list. |
| 46 | Start another panel for a populated date. |
| 47 | Format the full weekday, day number, abbreviated month and four-digit year. |
| 48 | Print this date’s known total with two decimals. |
| 49 | Show scheduled hours if available, including a configured 0.00. |
| 50 | Otherwise show Schedule unavailable and close that condition. |
| 51 | End the daily total paragraph. |
| 52 | A positive excess is true. Decimal zero and None are false. |
| 53 | Reuse the error class for the day-level amount over capacity. |
| 54 | End the warning condition. |

> **Follow the result.** Dev sees 7.00 suggested and 7.00 scheduled without a warning. Maya sees 5.00 and 4.00 with a 1.00 h warning. Without the explicit capacity comparison a weekend zero could be mistaken for a missing schedule.

<a id="page-32"></a>
## 32 · Read one table row

Each day has a table. Django resolves day.rows as a dictionary key and row.activity_name as a model attribute. Choice display methods supply readable labels automatically.

**portal/templates/portal/my_timesheet.html** · L55-69

~~~html
                    <table>
                        <thead><tr>
                            <th>Activity / Project</th><th>Source / Reference</th>
                            <th>Suggested hours</th><th>Label / Warning</th><th>Status</th>
                        </tr></thead>
                        <tbody>
                        {% for row in day.rows %}
                            <tr>
                                <th scope="row"><div>{{ row.activity_name }}<br>{{ row.project_name }}</div></th>
                                <td data-label="Source">{{ row.get_source_type_display }} / {{ row.source_reference_id }}</td>
                                <td data-label="Suggested hours">{% if row.suggested_hours != None %}{{ row.suggested_hours|floatformat:2 }}{% endif %}</td>
                                <td data-label="Label"><div>{{ row.get_suggestion_label_display }}
                                    {% if row.warning_message %}<small>{{ row.warning_message }}</small>{% endif %}
                                </div></td>
                                <td data-label="Status">{{ row.get_confirmation_status_display }}</td>
~~~

| Line | What it does and why |
| ---: | --- |
| 55 | Begin the table for this date. |
| 56 | Open the header group and its row. |
| 57 | Name the activity/project and source/reference columns. |
| 58 | Name the hours, label/warning and status columns. |
| 59 | Close the heading row and header group. |
| 60 | Start the body for saved suggestion objects. |
| 61 | Loop through the rows belonging to this day. |
| 62 | Begin one suggestion row. |
| 63 | Use a row heading for the activity. A line break separates the project and scope identifies the heading for assistive tools. |
| 64 | Show the choice display name and external ID. data-label supplies a compact CSS label. |
| 65 | Only print known hours. The conditional leaves None blank but formats a numeric zero as 0.00. |
| 66 | Start a label cell and print the readable suggestion choice. |
| 67 | Only include small warning text when the string is nonempty. |
| 68 | Close the label wrapper and its table cell. |
| 69 | Display Unconfirmed using the model’s confirmation choice. |

> **Follow the result.** For MT02 the cells include Client review, Portal, Calendar / MT02, a blank duration, Hours required, Overlap and Unconfirmed. Printing the raw choice would show hours_required instead of its readable label.

<a id="page-33"></a>
## 33 · Close the nested display blocks

Read these lines from the inside out. They complete the row loop, table, per-day conditions and draft check in the order required by Django and HTML.

**portal/templates/portal/my_timesheet.html** · L70-77

~~~html
                            </tr>
                        {% endfor %}
                        </tbody>
                    </table>
                </section>
            {% endif %}
        {% endfor %}
    {% endif %}
~~~

| Line | What it does and why |
| ---: | --- |
| 70 | Close the current suggestion row before the next one begins. |
| 71 | End the inner loop over day.rows. |
| 72 | Close the group of body rows. |
| 73 | Finish this date’s table. |
| 74 | Close the surrounding daily panel. |
| 75 | Finish the day.rows condition that suppresses empty dates. |
| 76 | End the outer loop over days. |
| 77 | Close the draft-only condition started at line 35. |

> **Follow the result.** On Ravi’s Monday the inner loop makes three rows in one table. On Thursday there is no table. Missing an endfor or endif can raise TemplateSyntaxError. Wrong HTML nesting can put subsequent dates inside the wrong panel.

<a id="page-34"></a>
## 34 · Read the test dependencies

The test module uses Python’s standard library and Django. These imports support the independent fixtures, workbook reading and simultaneous POST requests.

**portal/test_pb02_suggestions.py** · L1-16

~~~python
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
~~~

| Line | What it does and why |
| ---: | --- |
| 1 | ThreadPoolExecutor runs worker functions concurrently. |
| 2 | Use date for days, datetime for instants, time for clock inputs, timedelta for offsets and timezone.utc for UTC. |
| 3 | Compare exact Decimal expectations with database amounts. |
| 4 | StringIO is a file-like buffer in memory for management command output. |
| 5 | Barrier lets two workers wait for each other before starting. |
| 6 | patch temporarily replaces an object such as the current time function. |
| 7 | ElementTree reads XML inside the Excel file. |
| 8 | ZipFile opens the XLSX archive. |
| 9 | ZoneInfo gives the test instant its Colombo offset. |
| 11 | settings exposes BASE_DIR so the workbook path is independent of the working directory. |
| 12 | ValidationError is the expected exception for invalid end times. |
| 13 | call_command runs the real demo and sample loaders in the test database. |
| 14 | connections lets each thread close its own Django connections. |
| 15 | Client simulates HTTP. TestCase isolates ordinary tests. TransactionTestCase lets workers see committed setup data. |
| 16 | reverse resolves the URL name used by the real application. |

> **Follow the result.** Using the Django client exercises permissions, forms, redirects and templates together. Calling only the hours function would miss a broken Load Week route.

<a id="page-35"></a>
## 35 · Read the sample workbook

workbook_rows accepts a worksheet number and yields a list of text values per data row. excel_date accepts a numeric day serial as text and returns a Python date.

**portal/test_pb02_suggestions.py** · L18-37

~~~python
from .models import (
    CalendarMeeting, EmployeeProfile, EmployeeWorkingHours, JiraTaskActivity,
    Timesheet, TimesheetStatus, TimesheetSuggestion,
)
from .suggestions import refresh_suggestions

CUTOFF = datetime(2026, 12, 12, 12, tzinfo=ZoneInfo("Asia/Colombo"))


def workbook_rows(number):
    """Read inline text and cached numeric results in the supplied XLSX file."""
    with ZipFile(settings.BASE_DIR / "docs/PB02/01-Requirements/PB02-Sample-Data.xlsx") as book:
        sheet = ElementTree.fromstring(book.read(f"xl/worksheets/sheet{number}.xml"))
    for row in sheet.findall(".//{*}row"):
        if int(row.get("r")) >= 5:
            yield [cell.findtext("{*}v") or cell.findtext("{*}is/{*}t") or "" for cell in row]


def excel_date(serial):
    return date(1899, 12, 30) + timedelta(days=int(serial))
~~~

| Line | What it does and why |
| ---: | --- |
| 18 | Begin a relative import from portal/models.py. |
| 19 | Use source, employee and schedule models to set up cases. |
| 20 | Use the saved sheet, its status choices and suggestion records to verify effects. |
| 21 | Close the grouped import. |
| 22 | Import refresh_suggestions for direct stale-object and rollback tests. |
| 24 | Create the timezone-aware noon cutoff on 12 December 2026. Production never imports this constant. |
| 27 | Define a generator for one numbered worksheet. |
| 28 | Document that formula results are cached values from the saved workbook. |
| 29 | Open the XLSX under the project root. with closes it when the generator finishes. |
| 30 | Use an f-string to select a worksheet XML path. Parse those bytes into the root element. |
| 31 | Search descendant row tags in any namespace. Each row is an XML element. |
| 32 | The r attribute gives the Excel row number. Skip title and header rows before 5. |
| 33 | Build one list per row. Prefer the saved value, then inline text, then an empty string for blanks. |
| 36 | Define the converter for the workbook’s date representation. |
| 37 | Turn the serial into an integer day offset from the workbook’s effective origin for modern dates. |

> **Follow the result.** Serial 46363 maps to 7 Dec 2026. Sheets 4, 5 and 6 mean Expected, Excluded and Daily checks. This reader assumes the supplied layout and stored formula values. It does not recalculate Excel formulas or handle arbitrary workbooks.

<a id="page-36"></a>
## 36 · Prepare Ravi’s test session

Django creates a separate test database. This class shares baseline fixtures, then gives each test its own client and controlled time.

**portal/test_pb02_suggestions.py** · L40-53

~~~python
class SuggestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.url = reverse("portal:my_timesheet")

    def setUp(self):
        self.client.force_login(self.employee.user)
        self.clock = self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))

    def load(self, day="2026-12-07"):
        return self.client.post(self.url, {"date": day, "employee_id": "E03"}, follow=True)
~~~

| Line | What it does and why |
| ---: | --- |
| 40 | Define ordinary tests by inheriting from Django TestCase. |
| 41 | Mark the next method as a class method so it receives cls. |
| 42 | Django calls setUpTestData to create shared starting data. |
| 43 | Run the profile loader before the activity loader because activities need employees. |
| 44 | Execute the named management command and capture its messages in memory. |
| 45 | Store Ravi’s unique E01 profile on the class. |
| 46 | Resolve the My Timesheet route once and keep it as url. |
| 48 | Django calls setUp before every test method. |
| 49 | Sign in the test client as Ravi without testing password entry here. |
| 50 | Replace Django’s clock with the cutoff, retain the mock for boundary tests and register automatic cleanup. |
| 52 | Define a helper accepting an optional selected date with a Monday default. |
| 53 | POST a date and a deliberately supplied E03 ID. follow=True returns the final page after redirect. |

> **Follow the result.** If the view trusted that extra ID, Ravi’s tests would read Dev’s data. The helper returns a response with context values and rendered content for assertions.

<a id="page-37"></a>
## 37 · 01  /  Load the workbook cases

This first test spans three sections. It compares the displayed weeks with workbook expectations across employee accounts.

**portal/test_pb02_suggestions.py** · L55-70

~~~python
    def test_workbook_expected_excluded_and_daily_checks(self):
        days = {}
        for code, selected in [
            ("E01", "2026-11-20"), ("E01", "2026-12-07"),
            ("E02", "2026-12-07"), ("E03", "2026-12-07"),
        ]:
            self.client.force_login(EmployeeProfile.objects.get(employee_id=code).user)
            page = self.load(selected)
            self.assertEqual(page.context["sheet"].employee.employee_id, code)
            for day in page.context["days"]:
                days[code, day["date"]] = day
            if code == "E03":
                self.assertNotContains(page, "Over capacity")
                self.assertNotContains(page, "JT04")
            elif selected == "2026-12-07":
                self.assertContains(page, "Over capacity by 1.00 h", count=1)
~~~

| Line | What it does and why |
| ---: | --- |
| 55 | Start the test covering Expected, Excluded and Daily checks. |
| 56 | Create a lookup for daily results across requests. |
| 57 | Loop through employee code and selected-date pairs. |
| 58 | Load Ravi’s earlier week and main week separately. |
| 59 | Load Maya’s and Dev’s main weeks too. |
| 60 | End the list and begin the loop body. |
| 61 | Change the signed-in account to the matching employee for this case. |
| 62 | POST the selected date through the shared helper. |
| 63 | Assert that the page’s sheet belongs to this employee, despite the submitted E03 ID. |
| 64 | Visit all seven daily records in the response context. |
| 65 | Store each using a tuple of employee and date so accounts cannot overwrite each other. |
| 66 | Use a special check for Dev’s exact-capacity week. |
| 67 | Fail if the rendered page shows an excess warning. |
| 68 | Fail if Ravi’s JT04 appears on Dev’s page. |
| 69 | For the main week of Ravi and Maya, check the warning instead. |
| 70 | Require one occurrence of the exact one-hour warning per page. |

> **Follow the result.** The employee key matters because three people have rows on 7 Dec. A dictionary keyed only by date would discard earlier employees’ results.

<a id="page-38"></a>
## 38 · 01  /  Compare all ten fields

The next part builds two lists of tuples. Tuple position matters because each position corresponds to one worksheet column.

**portal/test_pb02_suggestions.py** · L72-85

~~~python
        actual = [
            (row.timesheet.employee.employee_id, row.activity_date, row.get_source_type_display(),
             row.source_reference_id, row.activity_name, row.project_name, row.suggested_hours,
             row.get_suggestion_label_display(), row.warning_message,
             row.get_confirmation_status_display())
            for row in TimesheetSuggestion.objects.select_related("timesheet__employee")
        ]
        expected = [
            (code, excel_date(day), source, ref, name, project, Decimal(hours) if hours else None,
             label, warning, status)
            for code, day, source, ref, name, project, hours, label, warning, status in workbook_rows(4)
        ]
        self.assertEqual(len(expected), 17)
        self.assertCountEqual(actual, expected)
~~~

| Line | What it does and why |
| ---: | --- |
| 72 | Start a list comprehension for actual persisted rows. |
| 73 | Read the owner code, date and readable source name. |
| 74 | Collect reference, title, project and nullable suggested hours. |
| 75 | Collect the readable label and warning string. |
| 76 | Complete the ten-column tuple with the confirmation status. |
| 77 | Read all suggestion rows. select_related follows the sheet and employee in one joined query. |
| 78 | End the actual list. |
| 79 | Begin the corresponding expected list. |
| 80 | Convert serial dates and nonempty hours. Preserve a blank as None. |
| 81 | Finish with label, warning and status in the same order. |
| 82 | Unpack ten columns from each row of worksheet 4. |
| 83 | Finish building expected. |
| 84 | Require exactly 17 expected rows so a shortened worksheet cannot silently pass. |
| 85 | Compare lists including duplicate counts while ignoring order. |

> **Follow the result.** If JT02 were saved as numeric 0.00 instead of None, the weekly sum might still be 16.00. Comparing the whole tuple catches this mistake.

<a id="page-39"></a>
## 39 · 01  /  Check exclusions and daily totals

The same test also proves that excluded activities produce no matching record and that all saved daily summaries agree with the workbook.

**portal/test_pb02_suggestions.py** · L86-98

~~~python
        for ref, code, day, reason, result in workbook_rows(5):
            self.assertFalse(TimesheetSuggestion.objects.filter(
                timesheet__employee__employee_id=code, activity_date=excel_date(day),
                source_reference_id=ref,
            ).exists(), reason)
        for code, serial, count, blanks, total, capacity, excess, warning in workbook_rows(6):
            day = days[code, excel_date(serial)]
            self.assertEqual(len(day["rows"]), int(count))
            self.assertEqual(sum(r.suggested_hours is None for r in day["rows"]), int(blanks))
            self.assertEqual(day["total"], Decimal(total))
            self.assertEqual(day["capacity"], Decimal(capacity))
            self.assertEqual(day["excess"], Decimal(excess))
            self.assertEqual(bool(day["excess"]), warning == "Over capacity")
~~~

| Line | What it does and why |
| ---: | --- |
| 86 | Unpack worksheet 5. reason explains failures and result holds the unused expected text. |
| 87 | Begin an assertion that no matching suggestion exists. |
| 88 | Traverse sheet and employee with double underscores, then match the converted date. |
| 89 | Limit the check to the excluded external reference. |
| 90 | exists returns a Boolean. Use the workbook reason as the failure message. |
| 91 | Read worksheet 6 and unpack its eight columns. |
| 92 | Find the earlier response for that employee and date. |
| 93 | Compare the suggestion count with the integer workbook count. |
| 94 | Count True values for missing hours. Each True adds one. |
| 95 | Compare the numeric daily total with a Decimal. |
| 96 | Check the correct employee schedule. |
| 97 | Check the amount above capacity. |
| 98 | Compare the truth of excess with the workbook’s Over capacity wording. |

> **Follow the result.** For E02 Friday the expected row has two entries, zero blanks, 5.00 hours, 4.00 capacity and 1.00 excess. Checking only weekly totals would miss a warning on the wrong date.

<a id="page-40"></a>
## 40 · 02  /  Verify totals and repeat loading

The second test checks the visible information and whether a second POST preserves the same saved values and primary keys.

**portal/test_pb02_suggestions.py** · L100-112

~~~python
    def test_week_totals_display_and_repeat_load(self):
        page = self.load()
        self.assertEqual(page.context["unconfirmed_count"], 9)
        self.assertEqual(page.context["required_count"], 3)
        self.assertEqual(page.context["suggested_total"], Decimal("16.00"))
        self.assertEqual(page.context["sheet"].total_hours, 0)
        for text in ("Daily stand-up", "Portal", "Calendar / MT01", "0.50", "Estimated",
                     "Jira / JT04", "Logged", "Overlap", "No worklog", "Unconfirmed"):
            self.assertContains(page, text)
        self.assertNotContains(page, "MT09")
        before = list(TimesheetSuggestion.objects.order_by("pk").values())
        self.load("2026-12-13")
        self.assertEqual(before, list(TimesheetSuggestion.objects.order_by("pk").values()))
~~~

| Line | What it does and why |
| ---: | --- |
| 100 | Define the main week and repeat-load test. |
| 101 | Load Ravi’s Monday through the helper. |
| 102 | Expect nine unconfirmed entries. |
| 103 | Expect three missing durations. |
| 104 | Expect exactly 16.00 known hours. |
| 105 | Require zero recorded hours on the new draft. |
| 106 | Start a tuple of expected activity, project, meeting reference, hours and label snippets. |
| 107 | Include Jira, both warnings and the confirmation status. |
| 108 | Check every snippet in the rendered response. |
| 109 | Reject Maya’s MT09 on Ravi’s page. |
| 110 | Take a concrete list of all saved field dictionaries ordered by primary key. |
| 111 | Load Sunday in the same week, exercising date normalisation. |
| 112 | Compare the second snapshot to the first. Replacing rows with new IDs would fail. |

> **Follow the result.** Seeing nine entries twice would not prove that the original IDs survived. Comparing values including primary keys gives a stronger test.

<a id="page-41"></a>
## 41 · 03  /  Keep GET read-only

This test changes source eligibility between POST and GET. The browser should continue to see the last saved suggestion snapshot until a fresh POST.

**portal/test_pb02_suggestions.py** · L114-120

~~~python
    def test_get_never_refreshes_changed_sources(self):
        sheet = self.load().context["sheet"]
        CalendarMeeting.objects.update(response_status="cancelled")
        before = list(sheet.suggestions.order_by("pk").values())
        page = self.client.get(self.url, {"date": "2026-12-08"})
        self.assertContains(page, "MT01")
        self.assertEqual(before, list(sheet.suggestions.order_by("pk").values()))
~~~

| Line | What it does and why |
| ---: | --- |
| 114 | Define the GET regression test. |
| 115 | Create the snapshot through Load Week and keep its sheet. |
| 116 | Cancel meetings in the test database with a bulk update. This simulates source changes. |
| 117 | Materialise all suggestion fields before the read. |
| 118 | Issue GET for Tuesday, which belongs to the same Monday. |
| 119 | Check that previously saved MT01 still appears. |
| 120 | Require an identical database snapshot after the request. |

> **Follow the result.** If GET regenerated the week, MT01 would vanish because its source is now cancelled. This explains why browser refresh and the Load Week button have different effects.

<a id="page-42"></a>
## 42 · 04  /  Change the source records

This two-part test exercises inserts, changes, removals and preservation of recorded time during one refresh.

**portal/test_pb02_suggestions.py** · L122-132

~~~python
    def test_refresh_resolves_overlap_and_removes_inactive_sources(self):
        sheet = self.load().context["sheet"]
        sheet.total_hours = Decimal("4.25")
        sheet.save()
        task = sheet.suggestions.get(source_reference_id="JT02")
        JiraTaskActivity.objects.filter(task_id="JT02").update(
            logged_hours=Decimal("2.75"), task_title="Changed", project_name="New",
        )
        JiraTaskActivity.objects.filter(task_id="JT04").update(logged_hours=0)
        CalendarMeeting.objects.filter(meeting_id="MT02").update(response_status="cancelled")
        self.load()
~~~

| Line | What it does and why |
| ---: | --- |
| 122 | Define the update and conflict-resolution test. |
| 123 | Load a draft containing the original workbook suggestions. |
| 124 | Simulate 4.25 hours of already recorded work. |
| 125 | Save the new recorded value on the test sheet. |
| 126 | Keep the original JT02 suggestion object for an identity check. |
| 127 | Select the task that previously had no worklog. |
| 128 | Provide a 2.75 log, a changed title and a different project. |
| 129 | Finish the bulk update to Jira source data. |
| 130 | Remove JT04’s positive log. Its activity flag is already false. |
| 131 | Cancel one of the two conflicting Tuesday meetings. |
| 132 | Load the same week again so generation sees the modified sources. |

> **Follow the result.** JT02 should change in place, JT04 and MT02 should disappear, and MT03 should regain a duration. Without changing inputs this test would cover only identical repeat loads.

<a id="page-43"></a>
## 43 · 04  /  Prove that refresh worked

These assertions read persisted values again. Python model objects do not automatically update when another query changes their database row.

**portal/test_pb02_suggestions.py** · L133-141

~~~python
        sheet.refresh_from_db()
        self.assertEqual(sheet.total_hours, Decimal("4.25"))
        task.refresh_from_db()
        self.assertEqual((task.activity_name, task.project_name, task.suggested_hours,
                          task.suggestion_label, task.warning_message),
                         ("Changed", "New", Decimal("2.75"), "logged", ""))
        self.assertFalse(sheet.suggestions.filter(source_reference_id__in=["MT02", "JT04"]).exists())
        other = sheet.suggestions.get(source_reference_id="MT03")
        self.assertEqual((other.suggested_hours, other.warning_message), (Decimal("1.50"), ""))
~~~

| Line | What it does and why |
| ---: | --- |
| 133 | Reload the saved sheet by its original primary key. |
| 134 | Require recorded time to remain 4.25. |
| 135 | Reload the original suggestion, which also proves its ID survived. |
| 136 | Start a tuple containing the refreshed name, project and hours. |
| 137 | Include the label and warning so stale text cannot go unnoticed. |
| 138 | Compare against Changed, New, 2.75, logged and an empty warning. |
| 139 | __in checks a list of references. Neither cancelled MT02 nor inactive JT04 should exist. |
| 140 | Locate the remaining MT03 meeting on this sheet. |
| 141 | Require 1.50 hours and no overlap warning. |

> **Follow the result.** MT03 ran from 09:30 to 11:00. Once MT02 is cancelled, 90 / 60 = 1.50. Keeping the old blank would leave Ravi with a conflict that no longer exists.

<a id="page-44"></a>
## 44 · 05–06  /  Reject invalid input

Two tests cover different layers. The first checks model validation. The second checks the generated page for an inactive Jira item with no recorded log.

**portal/test_pb02_suggestions.py** · L143-155

~~~python
    def test_invalid_interval_identifies_end_time(self):
        meeting = CalendarMeeting.objects.get(meeting_id="MT01")
        for end in (time(9), time(8)):
            meeting.end_time = end
            with self.assertRaises(ValidationError) as error:
                meeting.save()
            self.assertIn("later than start time", error.exception.message_dict["end_time"][0])
        meeting.refresh_from_db()
        self.assertEqual(meeting.end_time, time(9, 30))

    def test_inactive_task_without_worklog(self):
        JiraTaskActivity.objects.filter(task_id="JT05").update(logged_hours=None)
        self.assertNotContains(self.load(), "JT05")
~~~

| Line | What it does and why |
| ---: | --- |
| 143 | Begin test 05 for end-time validation. |
| 144 | Fetch MT01, which starts at 09:00. |
| 145 | Try an equal end and an earlier end. |
| 146 | Assign each invalid time to the model in memory. |
| 147 | Expect ValidationError and capture it as error. No exception means failure. |
| 148 | Call save so model validation is exercised. |
| 149 | Check that the first message belongs to end_time and explains the ordering error. |
| 150 | Re-read the stored meeting after both failures. |
| 151 | The valid 09:30 end must still be stored. |
| 153 | Begin test 06 for a missing inactive worklog. |
| 154 | Replace inactive JT05’s numeric zero with SQL NULL using None. |
| 155 | Require JT05 to stay absent after loading. |

> **Follow the result.** Without test 05, a generic database error could replace the field-specific explanation. Test 06 prevents accidentally treating every missing log as an active task.

<a id="page-45"></a>
## 45 · 07  /  Separate matching task IDs

The same external task ID and date can exist for two employees. This test makes both names and hours different so an ownership mistake becomes visible.

**portal/test_pb02_suggestions.py** · L157-173

~~~python
    def test_same_reference_and_date_for_two_employees(self):
        other = EmployeeProfile.objects.get(employee_id="E02")
        JiraTaskActivity.objects.create(
            employee=other, task_id="JT01", activity_date=date(2026, 12, 7),
            task_title="Mobile test", project_name="Mobile", has_activity=False, logged_hours=2,
        )
        first = self.load()
        self.assertNotContains(first, "Mobile test")
        self.client.force_login(other.user)
        second = self.load()
        self.assertContains(second, "Mobile test")
        self.assertNotContains(second, "Build sign-in form")
        for page, hours in [(first, 3), (second, 2)]:
            row = page.context["sheet"].suggestions.get(
                source_reference_id="JT01", activity_date=date(2026, 12, 7),
            )
            self.assertEqual(row.suggested_hours, hours)
~~~

| Line | What it does and why |
| ---: | --- |
| 157 | Define a shared-reference test. |
| 158 | Find Maya’s profile as other. |
| 159 | Create an additional Jira source in the isolated database. |
| 160 | Give Maya JT01 on the same date as Ravi’s JT01. |
| 161 | Use a distinct title and project. A positive two-hour log qualifies despite False activity. |
| 162 | Finish the insert. |
| 163 | Load the week as Ravi and retain the response. |
| 164 | Maya’s new title must be absent. |
| 165 | Switch the client to Maya’s user. |
| 166 | Load the identical week through the same route. |
| 167 | Check that her own title appears. |
| 168 | Check that Ravi’s title is absent. |
| 169 | Pair each response with the correct expected hours. |
| 170 | Look up one suggestion through that response’s sheet. |
| 171 | Use Monday and JT01 to distinguish it from Friday’s entry. |
| 172 | Finish the single-row lookup. Missing or duplicate matches fail. |
| 173 | Compare the stored duration for each person. |

> **Follow the result.** Ravi gets 3.00 and Maya gets 2.00. Matching by task ID and date alone would allow one employee’s hours to replace the other’s.

<a id="page-46"></a>
## 46 · 08  /  Equal and nested meetings

Both patterns should flag MT01 and a second meeting. The same extra source is reused with different times.

**portal/test_pb02_suggestions.py** · L175-188

~~~python
    def test_identical_and_contained_meetings(self):
        extra = CalendarMeeting.objects.create(
            employee=self.employee, meeting_date=date(2026, 12, 7), meeting_id="Extra",
            start_time=time(9), end_time=time(9, 30), response_status="accepted",
            activity_name="Extra meeting", project_name="Portal",
        )
        for start, end in [(time(9), time(9, 30)), (time(9, 5), time(9, 20))]:
            extra.start_time, extra.end_time = start, end
            extra.save()
            rows = self.load().context["sheet"].suggestions.filter(
                activity_date=extra.meeting_date, source_type="calendar",
                suggested_hours=None, warning_message="Overlap", suggestion_label="hours_required",
            )
            self.assertCountEqual(rows.values_list("source_reference_id", flat=True), ["MT01", "Extra"])
~~~

| Line | What it does and why |
| ---: | --- |
| 175 | Define the equal-range and containment test. |
| 176 | Insert a new calendar record and keep its object. |
| 177 | Use Ravi’s Monday with a distinct external ID. |
| 178 | Start with the same accepted interval as MT01. |
| 179 | Supply required activity and project text. |
| 180 | Finish the insert. |
| 181 | Run one case for equality and one for a fully contained 15-minute meeting. |
| 182 | Unpack the pair into the two time fields. |
| 183 | Persist the current case before generation. |
| 184 | Load the week and filter the resulting suggestions. |
| 185 | Select calendar rows on that Monday only. |
| 186 | Require missing duration, Overlap and Hours required together. |
| 187 | Finish building the filtered QuerySet. |
| 188 | Extract reference strings using flat=True and compare both IDs regardless of ordering. |

> **Follow the result.** 09:05–09:20 lies inside 09:00–09:30. Comparing only whether the second end extends beyond the first would miss this conflict.

<a id="page-47"></a>
## 47 · 09  /  Find a chain of conflicts

A meeting can overlap a second one without touching a third. The middle meeting should be represented only once.

**portal/test_pb02_suggestions.py** · L190-198

~~~python
    def test_chain_of_overlaps(self):
        CalendarMeeting.objects.create(
            employee=self.employee, meeting_date=date(2026, 12, 8), meeting_id="Extra",
            start_time=time(10, 30), end_time=time(11, 30), response_status="accepted",
            activity_name="Third", project_name="Portal",
        )
        rows = self.load().context["sheet"].suggestions
        self.assertEqual(rows.filter(warning_message="Overlap", suggested_hours=None,
                                     suggestion_label="hours_required").count(), 3)
~~~

| Line | What it does and why |
| ---: | --- |
| 190 | Begin a three-meeting test. |
| 191 | Insert an extra source. |
| 192 | Place it on Tuesday beside MT02 and MT03. |
| 193 | Use 10:30–11:30 and Accepted. |
| 194 | Set a title and project. |
| 195 | Finish creating the meeting. |
| 196 | Load the week and retain the sheet’s related suggestion manager. |
| 197 | Filter for an overlap warning and NULL hours. |
| 198 | Also require Hours required. Count exactly three matching suggestions. |

> **Follow the result.** MT02 ends at 10:00. Extra starts at 10:30. They do not overlap each other, but each overlaps MT03. Stopping after the first pair would miss Extra.

<a id="page-48"></a>
## 48 · 10–11  /  Test two local time boundaries

Test 10 checks an exact meeting end on a day off. Test 11 checks when a Sunday task becomes eligible while UTC still says Saturday.

**portal/test_pb02_suggestions.py** · L200-216

~~~python
    def test_end_boundary_rounding_and_weekend(self):
        CalendarMeeting.objects.filter(meeting_id="MT07").update(
            start_time=time(11, 40), end_time=time(12, 1),
        )
        self.assertNotContains(self.load(), "MT07")
        self.clock.return_value = datetime(2026, 12, 12, 6, 31, tzinfo=timezone.utc)
        saturday = self.load().context["days"][5]
        self.assertEqual(saturday["total"], Decimal("0.35"))
        self.assertEqual(saturday["excess"], Decimal("0.35"))
        self.assertEqual(saturday["rows"][0].source_reference_id, "MT07")

    def test_sunday_starts_in_colombo_before_utc(self):
        JiraTaskActivity.objects.filter(task_id="JT10").update(logged_hours=2)
        self.clock.return_value = datetime(2026, 12, 12, 18, 29, tzinfo=timezone.utc)
        self.assertNotContains(self.load(), "JT10")
        self.clock.return_value += timedelta(minutes=1)
        self.assertContains(self.load(), "JT10")
~~~

| Line | What it does and why |
| ---: | --- |
| 200 | Begin the weekend meeting test. |
| 201 | Select MT07 for a controlled interval. |
| 202 | Change its interval to 11:40–12:01. |
| 203 | Finish the update. |
| 204 | At the initial noon cutoff one minute remains, so exclude it. |
| 205 | Move the mocked clock to 06:31 UTC, exactly 12:01 in Colombo. |
| 206 | Load again and select index 5, Saturday. |
| 207 | 21 minutes / 60 = 0.35 hours. |
| 208 | Capacity is zero, so all 0.35 counts as excess. |
| 209 | Confirm that the visible source really is MT07. |
| 211 | Begin the Sunday rollover test. |
| 212 | Give JT10 a positive two-hour log to isolate date filtering. |
| 213 | Set the clock to Saturday 18:29 UTC, local 23:59. |
| 214 | A positive log must still be excluded while its date is future. |
| 215 | Advance the clock one minute to local Sunday 00:00. |
| 216 | Require JT10 on the new local day. |

> **Follow the result.** Using UTC date directly would delay JT10 by five and a half hours. Using a strict end-before-now rule would also exclude MT07 at the exact finish.

<a id="page-49"></a>
## 49 · 12–13  /  Handle missing and stale data

The first case distinguishes a missing schedule from zero. The second checks an old Python instance against three current database statuses.

**portal/test_pb02_suggestions.py** · L218-233

~~~python
    def test_missing_schedule(self):
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=2).delete()
        page = self.load()
        self.assertContains(page, "Schedule unavailable")
        self.assertIsNone(page.context["days"][2]["excess"])
        self.assertEqual(page.context["days"][2]["total"], 9)

    def test_non_drafts_ignore_refresh_even_with_cached_draft(self):
        sheet = self.load().context["sheet"]
        before = list(sheet.suggestions.order_by("pk").values())
        JiraTaskActivity.objects.update(logged_hours=1)
        for status in (TimesheetStatus.PENDING, TimesheetStatus.APPROVED, TimesheetStatus.REJECTED):
            Timesheet.objects.filter(pk=sheet.pk).update(status=status)
            refresh_suggestions(sheet)
            self.assertNotContains(self.load(), "JT01")
            self.assertEqual(before, list(sheet.suggestions.order_by("pk").values()))
~~~

| Line | What it does and why |
| ---: | --- |
| 218 | Start the missing schedule case. |
| 219 | Delete only Ravi’s Wednesday schedule from the test fixture. |
| 220 | POST and read the resulting page. |
| 221 | Check the fallback message. |
| 222 | Require unknown excess at Wednesday index 2. |
| 223 | The nine known hours must remain available. |
| 225 | Start the non-draft protection test. |
| 226 | Keep a Python object representing an existing draft. |
| 227 | Snapshot all its suggestion fields in primary-key order. |
| 228 | Change the source logs so a mistaken refresh would be visible. |
| 229 | Try Pending review, Approved and Rejected successively. |
| 230 | Update the database directly while sheet in memory still says Draft. |
| 231 | Invoke the service with this outdated object. |
| 232 | Load through the browser workflow too. The draft-only JT01 row must be hidden. |
| 233 | Check that every saved suggestion field is unchanged. |

> **Follow the result.** Without a saved-status recheck the cached draft could rewrite a reviewed week. Without a missing-schedule branch Wednesday could display a false nine-hour excess.

<a id="page-50"></a>
## 50 · 14–15  /  Empty week and rollback

An empty result is normal. An interrupted refresh is an error. These tests ensure that each path leaves meaningful saved data.

**portal/test_pb02_suggestions.py** · L235-249

~~~python
    def test_empty_week(self):
        self.client.force_login(EmployeeProfile.objects.get(employee_id="E02").user)
        page = self.load("2026-11-23")
        self.assertContains(page, "No suggestions for this week")
        self.assertEqual(page.context["suggested_total"], 0)
        self.assertEqual(page.context["unconfirmed_count"], 0)

    def test_refresh_rolls_back_partial_writes(self):
        sheet = self.load().context["sheet"]
        CalendarMeeting.objects.update(project_name="Changed")
        JiraTaskActivity.objects.update(task_title="Updated")
        with patch.object(JiraTaskActivity.objects, "filter", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                refresh_suggestions(sheet)
        self.assertFalse(sheet.suggestions.filter(project_name="Changed").exists())
~~~

| Line | What it does and why |
| ---: | --- |
| 235 | Begin the empty-week test. |
| 236 | Switch to Maya. |
| 237 | Load the sample week starting 23 Nov. |
| 238 | Assert the friendly empty-state message. |
| 239 | Check zero known hours. |
| 240 | Check zero unconfirmed suggestions. |
| 242 | Begin the all-or-nothing test. |
| 243 | Start from a saved draft with valid suggestions. |
| 244 | Change meeting projects so calendar refresh must write changes. |
| 245 | Change Jira titles to simulate further source updates. |
| 246 | Temporarily make the Jira query raise RuntimeError after the calendar loop. The patch ends with the block. |
| 247 | Require that the simulated exception escapes. |
| 248 | Run the actual service transaction. |
| 249 | Verify that no earlier calendar project edit survived in the suggestions. |

> **Follow the result.** The source changes were made before the transaction. They remain available for another attempt. Without atomic, the saved suggestions could mix new calendar data with old Jira data.

<a id="page-51"></a>
## 51 · 16  /  Prepare simultaneous requests

TransactionTestCase lets separate worker connections see committed fixtures. The test creates its own accounts and data in the isolated database.

**portal/test_pb02_suggestions.py** · L252-267

~~~python
class ConcurrentSuggestionTests(TransactionTestCase):
    def tearDown(self):
        # Release source references before SQLite flushes the isolated test tables.
        TimesheetSuggestion.objects.all().delete()
        super().tearDown()

    def test_two_requests_generate_one_populated_week(self):
        self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        employee = EmployeeProfile.objects.get(employee_id="E01")
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(employee.user)
        start = Barrier(2, timeout=10)
        url = reverse("portal:my_timesheet")
~~~

| Line | What it does and why |
| ---: | --- |
| 252 | Define the concurrency test class using real transaction boundaries. |
| 253 | Override the per-test cleanup hook. |
| 254 | Explain the order needed because SQLite triggers protect referenced sources. |
| 255 | Delete test suggestions before the framework flushes source tables. Never run this cleanup against project data. |
| 256 | Continue inherited cleanup. |
| 258 | Begin the populated two-request test. |
| 259 | Freeze the clock before creating sessions and register cleanup. |
| 260 | Iterate over both setup commands in dependency order. |
| 261 | Create the sample data with output captured. |
| 262 | Resolve Ravi’s profile. |
| 263 | Make two independent simulated browsers. |
| 264 | Visit each client. |
| 265 | Authenticate both as Ravi before starting the workers. |
| 266 | Require both threads at the barrier, with a ten-second timeout. |
| 267 | Resolve the common POST route. |

> **Follow the result.** Ordinary TestCase wraps fixtures in a transaction that separate connections may not see. Here both clients need the same committed 12 meetings and 11 Jira activities.

<a id="page-52"></a>
## 52 · 16  /  Check the race outcome

The nested load function accepts one client and returns an HTTP status code. Separate connections try to load the same populated week.

**portal/test_pb02_suggestions.py** · L269-284

~~~python
        def load(client):
            try:
                start.wait()
                return client.post(url, {"date": "2026-12-07"}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(load, clients)), [302, 302])

        sheet = Timesheet.objects.get(employee=employee, week_start=date(2026, 12, 7))
        hours = list(sheet.suggestions.values_list("suggested_hours", flat=True))
        self.assertEqual(len(hours), 9)
        self.assertEqual(hours.count(None), 3)
        self.assertEqual(sum(h for h in hours if h is not None), Decimal("16.00"))
        self.assertEqual(sheet.total_hours, 0)
~~~

| Line | What it does and why |
| ---: | --- |
| 269 | Define a worker that can read start and url from the containing test. |
| 270 | Enter a protected block so resources are released even on failure. |
| 271 | Wait until both workers reach this point. |
| 272 | POST Monday without following the redirect. Return the HTTP status number. |
| 273 | Run the following cleanup even if POST raises an exception. |
| 274 | Close connections owned by this worker thread. |
| 276 | Start a pool with two workers. The context manager waits for cleanup. |
| 277 | Run load for each client and require two 302 redirects. A busy page would return 200. |
| 279 | Use get to require one matching employee/week sheet. |
| 280 | Extract a flat list of the saved nullable durations. |
| 281 | Require nine rows after both requests. |
| 282 | Count three None values. |
| 283 | Sum known values only and require 16.00. |
| 284 | Confirm that concurrent generation still left zero recorded hours. |

> **Follow the result.** One request might create the sheet before the other. Both must return normal redirects. The barrier encourages simultaneous entry but cannot force every possible database timing.

<a id="page-53"></a>
## 53 · Context, HTML and existing CSS

|Value|Origin and use|
| --- | --- |
|role, code, name, form|views.py L151–156 supplies the workspace identity and the date form. Field and non-field errors appear with the picker.|
|week_start, week_end|Monday and Sunday determine the displayed week. previous_week and next_week give safe GET navigation targets.|
|sheet|Result of the visible sheet lookup. A missing sheet prompts Load Week. sheet.timesheet_id, status and total_hours describe the saved record.|
|suggested_total|Decimal sum of the seven daily totals. The template shows two places.|
|unconfirmed_count, required_count|All unconfirmed entries and the subset with None hours respectively.|
|days|Seven dictionaries in Monday order. day.date heads the group. day.rows contains model instances. day.total, capacity and excess control the daily summary.|
|row|Loop variable with activity_name, project_name, source_reference_id, suggested_hours and warning_message. get_*_display resolves source, label and confirmation choices.|

### What changed on the page

portal/templates/portal/my_timesheet.html still extends portal/workspace.html. The original form, CSRF token, date input, navigation, saved total and read-only text remain. The placeholder was replaced with a summary, empty state and one table per populated date. No JavaScript is needed.

### Read the existing stylesheet

portal/static/portal/portal.css L99 styles .error. L160 and L175–178 set panel spacing, heading padding and compact spacing. L213 puts warning text on its own line. L263 uses the data-label attribute as a small-screen label through a CSS pseudo-element. No CSS file changed.

> If a number is missing, inspect the response context before editing HTML. If a header disappears on a narrow screen, check the mobile table rules and data-label values.


<a id="page-54"></a>
## 54 · What the test run proved

### Fresh verification for this guide

The project virtual environment ran the checks from the repository root. Django created and destroyed an isolated test database. The time below belongs to this run and will vary.

|Command|Observed result|
| --- | --- |
|python manage.py check|System check identified no issues (0 silenced).|
|python manage.py makemigrations --check --dry-run|No changes detected.|
|python manage.py migrate --check|Exit code 0. No unapplied migration reported.|
|python manage.py test|106 tests in 13.694s. OK.|

### Read the evidence

~~~text
Ran 106 tests in 13.694s

OK
~~~

There are 90 earlier tests and 16 in portal/test_pb02_suggestions.py. Test 01 examines the workbook data, including all 17 expected records, six excluded references and eleven daily checks. It checks all ten expected columns, including ownership, status, warnings and blank values. Test 02 checks the 9 / 16.00 / 3 / 0.00 headline result.

The final concurrency case passed in this suite. During the preceding fix, one request returned a busy page in one of 12 preliminary trials. After the retry changes, the separate repeat run passed 50 of 50. That stress run is separate from the 106 tests above.

### What still requires judgement

A passing suite cannot establish that every possible input or ordering is safe. SQLite does not grant row locks through select_for_update. The model currently accepts only unconfirmed suggestions, so preservation of future individual review statuses cannot be exercised yet. Saved non-draft sheets are covered.

> For a focused repeat run use python manage.py test portal.test_pb02_suggestions. Django’s simulated browser checks the response text. A person must still check the actual page layout.


<a id="page-55"></a>
## 55 · Manual browser checklist

Use a disposable development copy with existing authorised demo logins. Load Week writes drafts and suggestions. GET previews are read-only. These are steps to perform, not claims that someone has completed the browser checks.

### Start from the repository root in PowerShell

~~~text
.\\.venv\\Scripts\\Activate.ps1
python manage.py check
python manage.py runserver
~~~

Activation selects the project Python. check validates configuration. runserver starts the development site. Open the local address printed in the terminal. Stop the server with Ctrl+C when done.

### Before comparing numbers

The workbook uses 12 December 2026 at 12:00 in Colombo. For the exact snapshot run the focused test command on the previous page. Do not edit the production clock. With unchanged sources after Sunday begins, MT07 and JT10 can make Ravi’s result 11 rows, 17.00 known hours and 4 blanks. This is a prediction for the later date.

- [ ] Sign in as E01. Open My Timesheet and follow the previous and next week links. Check the dates without pressing Load Week.
- [ ] Choose 10 Dec 2026. Load Week and verify the 7–13 Dec heading and the separate recorded total. Check MT01, JT02, MT02, MT03, JT04 and both dates of JT01.
- [ ] Check the Wednesday 1.00 excess. Load the same week again and compare the sheet ID, counts and source references. Reload the browser.
- [ ] Load 20 Nov. Find MT12 and JT08 there. Verify TS01 on 30 Nov stays read-only with 6.00, and TS04 on 23 Nov keeps 2.00.
- [ ] Sign out and use Maya. Check JT09, Friday’s 5.00 against 4.00 and the empty week of 23 Nov.
- [ ] Switch to Dev. Check MT10 and MT11 each show 1.00. Verify 7.00 against 7.00 and no excess.
- [ ] Check a manager cannot open employee suggestions. Sign out and confirm a private page requires sign-in.
- [ ] Inspect narrow and wide screens. Read every reference and warning. Record browser, date, account, expected result, actual result and any discrepancy.


<a id="page-56"></a>
## 56 · Troubleshooting by symptom

|What you see|What to check first|
| --- | --- |
|Zero suggestions|Check account and Monday. Press Load Week. In a fresh disposable setup, the load_demo_data command precedes load_pb02_data. Both write records. Existing sample imports preserve edits.|
|More than nine rows|Check local time. MT07 ends on Saturday and JT10 belongs to Sunday. Compare with the fixed-clock test before reporting duplicates.|
|Missing meeting|Check its owner, date, accepted response and finish time. A time equal to the current time qualifies. Invalid ends are rejected during model validation.|
|Blank duration|Read the warning. Overlap leaves both durations unresolved. No worklog means there was activity without a positive daily log.|
|Same Jira ID twice|Compare activity dates and owner. JT01 on Monday and Friday is expected. Only identical sheet, source type, reference and date would violate uniqueness.|
|Wrong capacity|Check weekday numbering, the actual employee and whether a working-hours record exists. A missing schedule differs from zero.|
|Calendar changes missing|A GET reads the saved snapshot. Use POST through Load Week. A non-draft is deliberately read-only.|
|Database busy|Allow the other request to complete and try again. Review concurrent writers and the lock retry handling. Do not reset the database.|
|Workbook test cannot read a file|Check docs/PB02/01-Requirements/PB02-Sample-Data.xlsx, sheet order, cached formula values and row 5. A changed layout can break the small XML reader.|
|TemplateSyntaxError|Match each if with endif and each for with endfor. Check the source card for the closing order.|
|Recorded total still zero|This is correct on a new draft. No Stage 04 operation confirms time.|
|Access denied or CSRF failure|Check the signed-in employee role, active session and the original POST form with its CSRF token. Reload the form after signing in.|

> To isolate a failure, start with the smallest relevant test method. Read the final assertion message, compare its input with the fixture, then trace the corresponding service query.


<a id="page-57"></a>
## 57 · Inspect changes safely with Git

Run these read-only commands from the project root. The working copy can contain changes that are absent from the most recent commit.

|Command|Purpose|
| --- | --- |
|git branch --show-current|Confirm feature/pb02-timesheet-suggestions before comparing changes.|
|git status --short --branch|Show the branch, changed tracked files and new untracked files. Two question marks indicate an untracked file.|
|git log -1 --oneline|Identify the base commit. The inspected base is ebf5910.|
|git diff --stat|Summarise tracked, unstaged edits. New untracked files are excluded.|
|git diff HEAD -- portal/models.py portal/views.py|Compare these working files against HEAD, including staged and unstaged edits.|
|git diff HEAD -- portal/templates/portal/my_timesheet.html|Inspect how the Stage 03 placeholder became the Stage 04 daily tables.|
|git ls-files --others --exclude-standard|List untracked, nonignored files so the service, tests and guide are not overlooked.|
|git diff --cached|Show changes already staged for the next commit, if any.|
|git diff --check|Look for whitespace issues in tracked unstaged changes. This does not test Django behaviour.|

### Verify a source reference

~~~text
$n = 0
Get-Content portal/suggestions.py | ForEach-Object {
    $n += 1
    "{0,3}  {1}" -f $n, $_
}
~~~

This PowerShell example starts a counter, reads each line, increments the counter, formats its number and text, then closes the loop. Compare the output with the service cards. If code changes later, use the function names to locate moved lines.

> No staging, commit, push, reset or checkout is required to study this implementation.


<a id="page-58"></a>
## 58 · Questions 01–10  /  Foundations

|Question|Simple answer|
| --- | --- |
|01  What does Stage 04 produce?|Unconfirmed suggestions and a summary of known hours for an employee’s draft week.|
|02  What does a Django model represent?|A Python class describing database fields, relationships and validation rules.|
|03  Which model owns a suggestion?|Timesheet. Its employee identifies whose work the suggestion describes.|
|04  Why store Monday?|Every date in the same week maps to one employee/week key.|
|05  Where is the signed-in employee found?|The view reads request.user and its employeeprofile after checking the role.|
|06  Why use POST for Load Week?|It can create a sheet and insert, update or remove suggestion rows.|
|07  Why redirect after POST?|The browser ends on a GET address that can be reloaded without repeating generation.|
|08  What is a QuerySet?|A description of a database query. Django can wait until results are needed to execute it.|
|09  How do F and Q differ?|F refers to a database field. Q describes a condition that can be combined with other conditions.|
|10  Why separate the service from the view?|The same rules can be called directly in tests without constructing a browser request.|

> Practice aloud. Trace the employee’s identity through user, profile, sheet and suggestions. Explain why adding an employee ID to the form cannot change that path.


<a id="page-59"></a>
## 59 · Questions 11–20  /  Calculations

|Question|Simple answer|
| --- | --- |
|11  Why use Colombo time?|The local workday can already be Sunday when UTC still says Saturday.|
|12  Which meetings qualify?|The employee’s accepted, valid meetings in the week that have already finished.|
|13  How long is 09:00 to 09:30?|30 minutes / 60 = 0.50 hours.|
|14  Why use Decimal?|It represents decimal quantities and allows explicit rounding to hundredths before summing.|
|15  How is an overlap recognised?|Each meeting starts before the other ends, on the same date.|
|16  Why are MT10 and MT11 safe?|Their endpoints touch. They share no positive amount of time.|
|17  Why use a set for conflicts?|One meeting can collide with many others. Its primary key only needs to appear once.|
|18  Why does JT04 count?|Its positive eight-hour log wins even though its activity flag is false.|
|19  Why leave JT09 blank?|An event exists but the zero worklog supplies no reliable worked duration.|
|20  Why does Maya see an excess?|Her Friday capacity is four hours. A meeting plus a worklog totals five, one hour over.|

> Practice aloud. Explain why Tuesday can have three visible suggestions and only 2.00 known hours. Then explain why a day with only unresolved work can display 0.00 known hours.


<a id="page-60"></a>
## 60 · Questions 21–30  /  Integrity and testing

|Question|Simple answer|
| --- | --- |
|21  Which fields prevent duplicates?|Timesheet, source type, source reference and activity date form one unique key.|
|22  Why can JT01 occur twice?|The two activities are on different dates, so their keys differ.|
|23  What does get_or_create return?|A model object and a Boolean telling us whether it was inserted.|
|24  Why compare the details again?|Creation defaults do not update an existing row. Changed titles, warnings and hours need a separate save.|
|25  Why re-read the draft status?|An earlier Python object can still say Draft after the database status changes.|
|26  What does atomic protect?|The suggestion refresh is committed together or rolled back together if an error escapes.|
|27  Why retry a locked database?|SQLite writers can temporarily compete. Staggered pauses give one request time to finish.|
|28  What if no schedule exists?|Keep known totals, leave excess unknown and show Schedule unavailable for the populated day.|
|29  Why freeze time during tests?|The sample includes future activity. A fixed cutoff keeps eligibility reproducible across dates.|
|30  What evidence supports completion?|The suite passed 106 tests. The workbook test checks 17 expected rows, six exclusions and eleven daily results.|

> Practice aloud. Describe how cancelling MT02 changes two suggestion rows and why Ravi’s stored total is unchanged.


<a id="page-61"></a>
## 61 · Stage 04 completion checklist

### Verified in this snapshot

- [x] Stage 03 navigation, permissions and saved-sheet protections remain covered by the passing suite.
- [x] The service reads employee-owned, eligible calendar and Jira records and keeps source identity visible.
- [x] Overlaps, inactive tasks, positive logs, missing durations, repeats, source edits and cancellations are covered.
- [x] The summary separates recorded and suggested hours and uses actual weekday schedules.
- [x] Fixed-clock workbook results match the Expected, Excluded and Daily checks data.
- [x] The populated two-request test passes. No model migration is pending or generated.
- [x] All 16 Stage 04 tests and the 90 earlier tests pass together.

### Student sign-off

- [ ] Trace one meeting and one Jira record from the source tables to their HTML cells.
- [ ] Recalculate the three sample employees’ results without looking at the answer table.
- [ ] Run the manual checklist and record the observed browser results separately.
- [ ] Explain why production uses a live clock and why SQLite may still report a busy database.

### Project reading list

Read the [requirements](../../01-Requirements/Requirements.md), [business rules](../../01-Requirements/PB02-Business-Rules.pdf), [UML diagrams](../../02-Design/PB02-UML.pdf), [wireframe](../../02-Design/PB02-UI-Wireframe.pdf) and [sample workbook](../../01-Requirements/PB02-Sample-Data.xlsx). [Stage 02](Stage-02-Database-Guide.md) explains the constraints and [Stage 03](Stage-03-Week-Selection-Guide.md) explains the form and draft lookup.

> The learning goal is to explain every saved row and every blank. Stage 04 stops when the employee can read those suggestions. No submission or approval occurs.
