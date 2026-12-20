# PB-03 Stage 06 · Testing

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Read the 37 new tests and understand the SQLite retry fix. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-06-Testing-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Read a test like a small experiment](#supplement-1)
2. [Prepare a controlled week](#supplement-2)
3. [Learn the shared helper functions](#supplement-3)
4. [Confirm once and edit deliberately](#supplement-4)
5. [Missing hours and closed decisions](#supplement-5)
6. [Return to a changed week](#supplement-6)
7. [Reject invalid edits and wrong roles](#supplement-7)
8. [Wrong parent and historical adjustments](#supplement-8)
9. [Failed writes must leave no partial result](#supplement-9)
10. [Manual test data and a complete calculation](#supplement-10)
11. [Check all three displays](#supplement-11)
12. [Compare one UUID with two](#supplement-12)
13. [Challenge every input](#supplement-13)
14. [Week edges and limits](#supplement-14)
15. [PB-01 compatibility and manual permissions](#supplement-15)
16. [Locked or failed manual changes](#supplement-16)
17. [Test the editor without a browser](#supplement-17)
18. [Identify an intended save](#supplement-18)
19. [Read outcomes and empty states](#supplement-19)
20. [Warnings and CSRF](#supplement-20)
21. [A persistent SQLite lock](#supplement-21)
22. [Test a changed user](#supplement-22)
23. [Recheck access and source warnings](#supplement-23)
24. [Navigation and setup for two sessions](#supplement-24)
25. [Reproduce simultaneous requests](#supplement-25)
26. [The defect that the tests found](#supplement-26)
27. [What the browser verified](#supplement-27)
28. [Commands, results and completion checklist](#supplement-28)
29. [Viva practice · 1 to 5](#supplement-29)
30. [Viva practice · 6 to 10](#supplement-30)
31. [Viva practice · 11 to 15](#supplement-31)

<a id="supplement-1"></a>

## 01 · Read a test like a small experiment

**Objective** · Prove R01–R10 without changing an employee’s real week. You will see how to arrange a situation, act through a real Django route and assert the saved result. Stage 06 created Stage-06-Developer-Test-Report.md, Stage-06-Manual-Testing.xlsx, three evidence images and test_pb03_workflow.py. It also refined the retry handling in views.py, the navigation in workspace.html and the busy test.

```text
TestCase -> test client -> URL -> view -> transaction
    |                         |             |
    |                    rendered HTML      v
    +---- compare expected state <---- isolated SQLite
```

Stage 02 added 17 database tests documented individually in its guide. Stages 03–06 added 37 tests across test_pb03_decisions.py, test_pb03_manual.py, test_pb03_ui.py and test_pb03_workflow.py. Their source and line explanations follow. Use the module name with python manage.py test to run a smaller group.

### How to read the assertions

assertEqual compares two values. assertContains searches a rendered response and normally expects HTTP 200. assertRedirects checks navigation. refresh_from_db reloads a stored row. Use a fresh query to verify the child entries and the weekly parent, even after a success message.

> The browser automates the real HTML controls. Django’s client sends HTTP requests without drawing the screen. A passing result for one cannot prove everything about the other.

<a id="supplement-2"></a>

## 02 · Prepare a controlled week

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L1-L26) · Lines 1–26**

```python
"""Employee actions against the same sample week as PB-02."""

from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from .entries import source_version
from .models import EmployeeProfile, JiraTaskActivity, Timesheet
from .test_pb02_suggestions import CUTOFF


class WeekCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        cls.employee = EmployeeProfile.objects.get(employee_id="E01")
        cls.other = EmployeeProfile.objects.get(employee_id="E02")
        cls.week = reverse("portal:my_timesheet")
        cls.monday = date(2026, 12, 7)
```

| Lines | How to read the code |
| --- | --- |
| 1–7 | Import dates, exact numbers, an in-memory text buffer and patch for a temporary clock. |
| 8–10 | call_command runs the project’s sample loaders. An IntegrityError can be simulated. Client sends requests. TestCase isolates database changes. |
| 11–15 | reverse builds named URLs. Load the signing helper, models and PB-02 clock. |
| 18–21 | WeekCase holds shared setup. The classmethod decorator lets Django prepare the fixture once for a test class. |
| 22–26 | Load demo identities before source data. Keep E01, E02, the week URL and Monday 7 December 2026. |

> If a test depended on the current time, Saturday and Sunday activities could change its expected counts. The fixed clock is confined to test code.

<a id="supplement-3"></a>

## 03 · Learn the shared helper functions

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L28-L47) · Lines 28–47**

```python
    def setUp(self):
        self.enterContext(patch("django.utils.timezone.now", return_value=CUTOFF))
        self.client.force_login(self.employee.user)
        self.client.post(self.week, {"date": self.monday})
        self.sheet = self.employee.timesheets.get(week_start=self.monday)
        self.task = self.row("JT01")

    def row(self, reference):
        return self.sheet.suggestions.get(source_reference_id=reference, activity_date=self.monday)

    def url(self, row):
        return reverse("portal:decision", args=[self.sheet.timesheet_id, row.pk])

    def act(self, row, action="confirm", **values):
        data = {"action": action, "version": source_version(row), **values}
        return self.client.post(self.url(row), data, follow=True)

    def total(self, hours):
        self.sheet.refresh_from_db()
        self.assertEqual(self.sheet.total_hours, Decimal(hours))
```

| Lines | How to read the code |
| --- | --- |
| 28–30 | setUp runs before each experiment. Replace the clock until cleanup and authenticate E01 without exercising the login form. |
| 31–33 | Load the week by POST. Retrieve the owned draft and Monday JT01. |
| 35–36 | Look up one source on Monday. Specifying a date keeps Friday’s JT01 separate. |
| 38–39 | reverse combines the public sheet reference and internal row key. |
| 41–43 | act prepares a version, action and optional inputs. follow=True follows redirects to inspect the final page. |
| 45–47 | Re-read the weekly amount and compare exact decimal values. |

> Using the same in-memory object for every comparison could miss a failed save. These helpers go back to the database.

<a id="supplement-4"></a>

## 04 · Confirm once and edit deliberately

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L50-L68) · Lines 50–68**

```python
class DecisionTests(WeekCase):
    def test_direct_confirmation_uses_the_stored_values_once(self):
        for _ in range(2):
            self.act(self.task, hours="22", project_name="Mobile")
        self.task.refresh_from_db()
        self.assertEqual(self.task.confirmation_status, "confirmed")
        self.assertEqual((self.task.final_hours, self.task.final_project_name), (3, "Portal"))
        self.assertEqual(self.sheet.suggestions.count(), 9)
        self.total("3")

    def test_explicit_confirmation_preserves_source_and_friday(self):
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Internal")
        self.task.refresh_from_db()
        self.assertEqual((self.task.final_project_name, self.task.final_hours),
                         ("Internal", Decimal("2.50")))
        self.assertEqual((self.task.project_name, self.task.suggested_hours), ("Portal", 3))
        friday = self.sheet.suggestions.get(source_reference_id="JT01", activity_date="2026-12-11")
        self.assertEqual(friday.confirmation_status, "unconfirmed")
        self.total("2.50")
```

| Lines | How to read the code |
| --- | --- |
| 50–53 | DecisionTests inherits the week helpers. Send the same simple confirmation twice with misleading replacement fields. |
| 54–58 | Read the row. Require Confirmed, 3.00, Portal, nine total sources and a 3.00 week. Only explicit edits accept replacements. |
| 60–63 | The second experiment confirms 2.50 on Internal. Reload and start the comparison. |
| 64–65 | Check the new values beside the original Portal and 3.00. |
| 66–68 | Find the Friday task by date. It stays unconfirmed and only 2.50 counts. |

> The same external ID can describe two different days. A unique constraint on the task ID alone would break this test.

<a id="supplement-5"></a>

## 05 · Missing hours and closed decisions

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L70-L83) · Lines 70–83**

```python
    def test_unknown_duration_requires_input(self):
        row = self.row("JT02")
        self.act(row)
        self.total("0")
        self.act(row, "edit_confirm", hours="0.25", project_name="Portal")
        self.total("0.25")

    def test_no_pending_edit_or_reopening(self):
        self.assertEqual(self.act(self.task, "edit").status_code, 403)
        self.act(self.task)
        self.act(self.task, "reject")
        self.act(self.task, "edit_confirm", hours="2", project_name="Portal")
        self.total("3")
        self.assertEqual(self.row("JT01").confirmation_status, "confirmed")
```

| Lines | How to read the code |
| --- | --- |
| 70–73 | Use JT02 without hours. Attempt direct confirmation and require zero recorded time. |
| 74–75 | Supply 0.25 through explicit editing. The entered value now counts. |
| 77–79 | A plain edit action cannot write. Confirm JT01 correctly. |
| 80–83 | Try rejection and a replacement after confirmation. Neither may undo the saved three hours. |

> The first test protects unknown time from an accidental zero. The second protects a decision against a second tab using an older page.

<a id="supplement-6"></a>

## 06 · Return to a changed week

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L85-L104) · Lines 85–104**

```python
    def test_reject_and_refresh_survive_new_session(self):
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        self.client.post(reverse("portal:sign_out"))
        self.client.force_login(self.employee.user)
        JiraTaskActivity.objects.filter(task_id="JT02").update(has_activity=False)
        for _ in range(2):
            self.client.post(self.week, {"date": self.monday})
        self.act(self.row("JT02"), "confirm")
        self.assertEqual(self.row("JT02").confirmation_status, "rejected")
        self.assertEqual(self.row("JT01").final_hours, Decimal("2.50"))
        self.total("3")

    def test_stale_tab_after_refresh_cannot_confirm_changed_hours(self):
        JiraTaskActivity.objects.filter(task_id="JT01", activity_date=self.monday).update(logged_hours=4)
        self.client.post(self.week, {"date": self.monday})
        self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 85–89 | Confirm MT01, edit JT01, reject JT02 and sign out. |
| 90–93 | Start a new session, make JT02 ineligible and reload twice. The PB-02 cleanup should skip reviewed rows. |
| 94–97 | Attempt another decision and verify Rejected, the final 2.50 and a 3.00 week. |
| 99–101 | Change Monday’s source duration in the test and load again to refresh it. |
| 102–104 | Use the older displayed row. Its signature is stale, so the updated suggestion remains unconfirmed with zero recorded. |

> One test protects a completed review. The next protects an unreviewed row whose content changed.

<a id="supplement-7"></a>

## 07 · Reject invalid edits and wrong roles

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L106-L126) · Lines 106–126**

```python
    def test_invalid_edit_leaves_draft_alone(self):
        for value in ("", "0", "-1", "1.001", "NaN", "abc", "1000"):
            with self.subTest(hours=value):
                page = self.act(self.task, "edit_confirm", hours=value, project_name="Portal")
                self.assertIn("hours", page.context["entry_form"].errors)
        for name in ("", "Mobile", "unknown"):
            page = self.act(self.task, "edit_confirm", hours="2", project_name=name)
            self.assertIn("project_name", page.context["entry_form"].errors)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")

    def test_user_role_owner_and_method(self):
        url = self.url(self.task)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post(url).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(url), reverse("portal:sign_in"))
        for user in (self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            self.assertEqual(self.act(self.task).status_code, 403)
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 106–110 | Loop over invalid examples. subTest identifies the failing value. Check that the form reports the hours field. |
| 111–115 | Try missing, foreign and unknown projects. The decision stays unconfirmed and the week stays at zero. |
| 117–120 | A GET cannot write. A client that enforces CSRF refuses an unprotected POST. |
| 121–122 | Without a session the ordinary test client reaches sign-in. |
| 123–126 | Force two different users in turn. Neither a colleague nor the direct manager can modify E01’s week. |

> An authenticated CSRF test later checks both missing and valid tokens. Django’s ordinary test client otherwise skips CSRF enforcement.

<a id="supplement-8"></a>

## 08 · Wrong parent and historical adjustments

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L128-L141) · Lines 128–141**

```python
    def test_wrong_sheet_and_locked_sheets(self):
        for ref in ("TS04", "missing"):
            url = reverse("portal:decision", args=[ref, self.task.pk])
            self.assertEqual(self.client.post(url, {"action": "reject"}).status_code, 403)
        for status in ("pending_review", "approved", "rejected"):
            Timesheet.objects.filter(pk=self.sheet.pk).update(status=status)
            self.assertEqual(self.act(self.task).status_code, 403)
        self.total("0")

    def test_existing_total_discrepancy_blocks_write(self):
        Timesheet.objects.filter(pk=self.sheet.pk).update(total_hours=7)
        self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("7")
```

| Lines | How to read the code |
| --- | --- |
| 128–131 | Combine the task key with a different owned sheet, then a missing sheet. Both requests must be denied. |
| 132–135 | Change the stored sheet to each locked state while holding the same earlier Python object. A fresh access check prevents every write. |
| 137–139 | Simulate a staff change to 7.00 outside the entry system. Attempt to confirm. |
| 140–141 | The row must still be pending and 7.00 must remain stored. |

> A weekly total can contain valuable information missing from detailed entries. Refusing an unexplained difference is safer than overwriting it.

<a id="supplement-9"></a>

## 09 · Failed writes must leave no partial result

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L143-L152) · Lines 143–152**

```python
    def test_weekly_overflow_rolls_back_confirmation(self):
        self.act(self.task, "edit_confirm", hours="168.01", project_name="Portal")
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")

    def test_failed_parent_write_undoes_decision(self):
        with patch.object(Timesheet, "save", side_effect=IntegrityError):
            self.act(self.task)
        self.assertEqual(self.row("JT01").confirmation_status, "unconfirmed")
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 143–146 | Propose 168.01. The form rejects it before the update. Require an unchanged row and total. |
| 148–150 | Replace the parent save method with a failing stand-in for this test. The decision write is attempted first. |
| 151–152 | Read the child and parent again. Both must match the starting point. |

> The overflow test checks prevention. The failed parent test checks rollback. Removing transaction.atomic could let a decision survive a failed parent save.

<a id="supplement-10"></a>

## 10 · Manual test data and a complete calculation

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L1-L23) · Lines 1–23**

```python
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.db import IntegrityError
from django.test import Client
from django.urls import reverse

from .models import Timesheet
from .test_pb03_decisions import WeekCase


class ManualTests(WeekCase):
    def setUp(self):
        super().setUp()
        self.manual_url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        self.data = {
            "activity_date": "2026-12-08", "hours": "1.25",
            "project_name": "Portal", "save_id": str(uuid4()),
        }

    def add(self, **changes):
        return self.client.post(self.manual_url, {**self.data, **changes}, follow=True)
```

| Lines | How to read the code |
| --- | --- |
| 1–7 | Import Decimal, a temporary patch, a UUID generator and the Django client and error helpers. |
| 9–13 | ManualTests inherits the shared setup and uses Timesheet to inspect the parent. |
| 14–16 | First prepare the PB-02 draft, then build the manual route for that sheet. |
| 17–20 | A default dictionary describes Tuesday 8 December, 1.25, Portal and a new save identifier. |
| 22–23 | Merge replacements with the defaults. Post to the real view and follow redirects. |

> See the worked example on the next page. The same form identifier deliberately survives repeated calls in one test unless the test passes another one.

<a id="supplement-11"></a>

## 11 · Check all three displays

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L25-L39) · Lines 25–39**

```python
    def test_worked_example_and_dashboard(self):
        self.act(self.row("MT01"))
        self.act(self.task, "edit_confirm", hours="2.50", project_name="Portal")
        self.act(self.row("JT02"), "reject")
        page = self.add()
        self.total("4.25")
        days = page.context["days"]
        self.assertEqual([d["recorded"] for d in days], [3, Decimal("1.25"), 0, 0, 0, 0, 0])
        self.assertEqual(page.context["calculated_total"], Decimal("4.25"))
        self.assertEqual(page.context["suggested_total"], Decimal("12.50"))
        self.assertEqual(page.context["unconfirmed_count"], 6)
        dashboard = self.client.get(reverse("portal:employee"))
        self.assertEqual(dashboard.context["total_hours"], Decimal("12.25"))
        detail = self.client.get(reverse("portal:timesheet_detail", args=[self.sheet.timesheet_id]))
        self.assertContains(detail, "4.25")
```

| Lines | How to read the code |
| --- | --- |
| 25–29 | Follow the original BA sequence on a fresh draft. |
| 30–32 | Verify total 4.25 and the complete seven-day list. Monday is 3.00 and Tuesday is 1.25. |
| 33–35 | Check the separate computed balance, 12.50 still suggested and six outstanding items. |
| 36–37 | Read the dashboard. The parent week and the old 8.00 should give 12.25. |
| 38–39 | Read the saved detail route and find 4.25 in the HTML. |

> If the day totals or parent save used the original JT01 duration, the amount would be 0.50 too high.

<a id="supplement-12"></a>

## 12 · Compare one UUID with two

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L41-L55) · Lines 41–55**

```python
    def test_retry_and_changed_payload(self):
        self.add()
        self.add()
        conflict = self.add(hours="6")
        self.assertTrue(conflict.context["entry_form"].non_field_errors())
        self.assertEqual(self.sheet.manual_entries.get().hours, Decimal("1.25"))
        self.total("1.25")

    def test_two_intended_entries_and_multiple_suggestions(self):
        self.act(self.row("MT01"))
        self.act(self.task)
        for _ in range(2):
            self.add(hours="0.01", save_id=uuid4())
        self.assertEqual(self.sheet.manual_entries.count(), 2)
        self.total("3.52")
```

| Lines | How to read the code |
| --- | --- |
| 41–44 | Post the same form twice. Try the same identifier a third time with different hours. |
| 45–47 | The conflict is a whole-form error. get requires a single row and verifies the original amount. |
| 49–51 | Begin a separate test with two confirmed sources worth 3.50. |
| 52–55 | Submit two new IDs with 0.01 each. There must be two manual rows and exactly 3.52 recorded. |

> The second experiment also catches calculations that join and duplicate child records.

<a id="supplement-13"></a>

## 13 · Challenge every input

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L57-L77) · Lines 57–77**

```python
    def test_every_field_required(self):
        for key in self.data:
            with self.subTest(key=key):
                page = self.add(**{key: ""})
                self.assertIn(key, page.context["entry_form"].errors)
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_invalid_dates_project_identifier_and_hours(self):
        bad = {
            "activity_date": ("not-a-day", "2026-02-29", "2026-12-06", "2026-12-14"),
            "project_name": ("Mobile", "Unknown", " "),
            "save_id": ("broken",),
            "hours": ("0", "-2", "0.001", "Infinity", "NaN", "abc", "168.01", "1000"),
        }
        for field, values in bad.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    page = self.add(**{field: value})
                    self.assertIn(field, page.context["entry_form"].errors)
        self.total("0")
        self.assertFalse(self.sheet.manual_entries.exists())
```

| Lines | How to read the code |
| --- | --- |
| 57–62 | Make one field at a time blank. Each should have a named error. The manual collection must be empty. |
| 64–70 | Group invalid values by their field, including a non-existent leap day, outside dates, foreign projects, bad keys and invalid decimals. |
| 71–75 | Try each example using a labelled subtest. Check the matching field on the returned bound form. |
| 76–77 | Verify the stored total and the number of manual entries. |

> A useful error is connected to the exact input that needs correction. An HTTP 200 alone could describe a form with no useful explanation.

<a id="supplement-14"></a>

## 14 · Week edges and limits

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L79-L93) · Lines 79–93**

```python
    def test_week_edges_capacity_and_no_unapproved_daily_limit(self):
        self.add(activity_date="2026-12-07", hours="25")
        page = self.add(activity_date="2026-12-13", hours="0.50", save_id=uuid4())
        self.total("25.50")
        self.assertEqual(page.context["days"][0]["recorded_excess"], 17)
        self.assertEqual(page.context["days"][6]["recorded_excess"], Decimal("0.50"))

    def test_weekly_limit_includes_prior_work_and_allows_exact_retry(self):
        self.act(self.task)
        self.add(hours="165")
        self.add(hours="165")
        page = self.add(hours="0.01", save_id=uuid4())
        self.assertIn("hours", page.context["entry_form"].errors)
        self.total("168")
        self.assertEqual(self.sheet.manual_entries.count(), 1)
```

| Lines | How to read the code |
| --- | --- |
| 79–82 | Save a Monday amount above schedule and a Sunday amount on a known day off. Both dates are inside the week. The weekly total is 25.50. |
| 83–84 | Check the two recorded warnings. The proposal for a daily cap has not been approved. |
| 86–89 | Count the original three hours and exactly 165 more. Replaying the same save must still succeed without adding hours. |
| 90–93 | A fresh 0.01 exceeds the weekly maximum. Keep one manual row and 168 hours. |

> A weekly constraint, decimal precision and a schedule warning are three different checks.

<a id="supplement-15"></a>

## 15 · PB-01 compatibility and manual permissions

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L95-L115) · Lines 95–115**

```python
    def test_old_draft_with_no_suggestions(self):
        url = reverse("portal:manual_entry", args=["TS04"])
        for _ in range(2):
            page = self.client.post(url, {**self.data, "activity_date": "2026-11-24"}, follow=True)
        sheet = page.context["sheet"]
        self.assertEqual(sheet.opening_hours, 2)
        self.assertEqual(sheet.total_hours, Decimal("3.25"))
        self.assertEqual(page.context["calculated_total"], sheet.total_hours)
        self.assertFalse(sheet.suggestions.exists())

    def test_no_access_without_correct_role_owner_or_csrf(self):
        self.assertEqual(self.client.get(self.manual_url).status_code, 405)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        self.assertEqual(client.post(self.manual_url, self.data).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(self.manual_url, self.data), reverse("portal:sign_in"))
        for user in (self.other.user, self.employee.manager.user):
            self.client.force_login(user)
            self.assertEqual(self.add().status_code, 403)
        self.assertFalse(self.sheet.manual_entries.exists())
```

| Lines | How to read the code |
| --- | --- |
| 95–98 | Post the same Tuesday work twice to TS04, which has no detailed suggestions. |
| 99–103 | Confirm that 2.00 remains the opening amount and the saved and calculated totals are 3.25. |
| 105–109 | Check method restrictions and sign in a CSRF-enforcing client without a submitted token. The write is denied. |
| 110–111 | A signed-out client must return to the login route. |
| 112–115 | Try a different employee and then the manager. Neither may insert a row. |

> The parent relationship supplies the employee. A manual request cannot choose a different owner through its form fields.

<a id="supplement-16"></a>

## 16 · Locked or failed manual changes

**[portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py#L117-L127) · Lines 117–127**

```python
    def test_locked_status_rechecked(self):
        for status in ("pending_review", "approved", "rejected"):
            Timesheet.objects.filter(pk=self.sheet.pk).update(status=status)
            self.assertEqual(self.add().status_code, 403)
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_manual_rollback_if_week_cannot_save(self):
        with patch.object(Timesheet, "save", side_effect=IntegrityError):
            self.add()
        self.assertFalse(self.sheet.manual_entries.exists())
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 117–121 | Put the week into each non-draft status and try to add work. Require a denial and no manual records. |
| 123–125 | Make Timesheet.save raise IntegrityError inside a temporary patch. The child insert happens in the same transaction. |
| 126–127 | Confirm that the child does not survive on its own and the parent remains at zero. |

> These cases are distinct from form validation. They ask what happens after the form was opened or a valid child was ready to save.

<a id="supplement-17"></a>

## 17 · Test the editor without a browser

**[portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py#L1-L24) · Lines 1–24**

```python
from unittest.mock import patch
from uuid import uuid4

from django.db import OperationalError
from django.test import Client
from django.urls import reverse

from .entries import source_version
from .models import EmployeeWorkingHours
from .test_pb03_decisions import WeekCase


class EntryPageTests(WeekCase):
    def page(self, **params):
        return self.client.get(self.week, {"date": self.monday, **params})

    def test_editor_is_read_only_until_explicit_confirmation(self):
        page = self.page(edit=self.task.pk)
        for text in ("Edit suggestion", "Save and confirm", "Cancel", 'value="3.00"',
                     'value="Portal" selected', 'value="Internal"', 'for="id_project_name"'):
            self.assertContains(page, text)
        self.assertNotContains(page, "Mobile")
        self.assertNotContains(self.page(), "Save and confirm")
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 1–10 | Import the controlled failure tools, IDs, queries and shared fixture. |
| 13–15 | EntryPageTests wraps a GET with optional query parameters. It always selects the test week. |
| 17–21 | Open the editor. Assert the save and cancel wording, original value, permitted projects and associated label. |
| 22–24 | Exclude Mobile and make a normal GET to close the editor. Check that no hours were recorded. |

> These assertions can inspect HTML. They cannot show whether a keyboard user can move through the controls. That needs a browser check.

<a id="supplement-18"></a>

## 18 · Identify an intended save

**[portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py#L26-L41) · Lines 26–41**

```python
    def test_manual_form_issues_distinct_ids_and_bounds(self):
        first = self.page(add=1)
        second = self.page(add=1)
        for text in ('min="2026-12-07"', 'max="2026-12-13"', 'for="id_activity_date"',
                     'for="id_hours"', 'name="save_id"', "Save entry", "Cancel"):
            self.assertContains(first, text)
        self.assertNotEqual(first.context["entry_form"]["save_id"].value(),
                            second.context["entry_form"]["save_id"].value())
        self.assertFalse(self.sheet.manual_entries.exists())

    def test_validation_retains_values_and_correct_week_links(self):
        page = self.act(self.task, "edit_confirm", project_name="Internal", hours="-2")
        for text in ('role="alert"', 'id="id_hours_error"', 'aria-invalid="true"',
                     'value="Internal" selected', 'value="-2"', self.week + "?date=2026-12-14"):
            self.assertContains(page, text)
        self.total("0")
```

| Lines | How to read the code |
| --- | --- |
| 26–30 | Request two new forms and look for Monday, Sunday, date and hours labels, a hidden ID and controls. |
| 31–34 | Compare the generated keys and check for no automatic writes. |
| 36–39 | Submit an invalid edit. Require an alert, an error connected to the hours input and retained project and value. |
| 40–41 | Verify the week navigation and unchanged total. The next link must escape the POST address. |

> Field errors need to keep their form values and the context of the right week.

<a id="supplement-19"></a>

## 19 · Read outcomes and empty states

**[portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py#L43-L60) · Lines 43–60**

```python
    def test_unknown_confirmation_feedback_and_final_states(self):
        row = self.row("JT02")
        self.assertContains(self.act(row), "Use Edit to enter")
        self.assertContains(self.act(row, "reject"), "Suggestion rejected.")
        page = self.act(self.task, "edit_confirm", hours="2.50", project_name="Internal")
        for text in ("Suggestion confirmed.", "Edited", "Internal", "Original Portal",
                     "Confirmed", "Rejected", "Excluded", "2.50 h"):
            self.assertContains(page, text)
        self.assertNotContains(self.page(edit=row.pk), "Save and confirm")

    def test_all_reviewed_keeps_manual_action_and_history(self):
        for row in self.sheet.suggestions.all():
            self.act(row, "reject")
        page = self.page()
        self.assertContains(page, "No suggestions left to review")
        self.assertContains(page, "Add work")
        self.assertContains(page, 'class="saved-line"', count=9)
        self.assertNotContains(page, 'value="reject"')
```

| Lines | How to read the code |
| --- | --- |
| 43–46 | Confirming unknown time needs guidance. Reject the row and expect clear feedback. |
| 47–51 | Save a correction, check original and chosen values, read both states and verify a reviewed row has no edit form. |
| 53–55 | Reject every suggestion in the isolated draft. |
| 56–60 | Read the final page. Nine decisions remain visible, Add work stays available and no rejection buttons remain. |

> An empty review queue can be a fully reviewed week. It does not imply an empty timesheet.

<a id="supplement-20"></a>

## 20 · Warnings and CSRF

**[portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py#L62-L81) · Lines 62–81**

```python
    def test_recorded_warning_and_missing_schedule(self):
        url = reverse("portal:manual_entry", args=[self.sheet.timesheet_id])
        page = self.client.post(url, {"hours": "9", "project_name": "Portal",
                                      "activity_date": "2026-12-10", "save_id": uuid4()}, follow=True)
        self.assertContains(page, "exceeds the schedule by 1.00 h")
        self.assertContains(page, "Over capacity by 1.00 h")
        EmployeeWorkingHours.objects.filter(employee=self.employee, weekday=3).delete()
        self.assertContains(self.page(), "Schedule unavailable")
        self.total("9")

    def test_decision_csrf_checks_signed_in_and_valid_post(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.employee.user)
        client.get(self.week, {"date": self.monday})
        data = {"action": "confirm", "version": source_version(self.task)}
        self.assertEqual(client.post(self.url(self.task), data).status_code, 403)
        self.total("0")
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.url(self.task), data).status_code, 302)
        self.total("3")
```

| Lines | How to read the code |
| --- | --- |
| 62–65 | Save nine hours on Thursday in a test with an eight-hour schedule. |
| 66–70 | Check recorded and suggested warnings independently. Remove only the test schedule, then verify the missing-schedule notice and saved time. |
| 72–76 | Use a signed-in client that enforces CSRF. Request the page and prepare the action. |
| 77–78 | Omitting the token must give a refusal with zero recorded. |
| 79–81 | Submit the token issued by Django. Expect a redirect and a three-hour total. |

> An active session supplies identity, while the CSRF token protects the form submission. Test both conditions independently.

<a id="supplement-21"></a>

## 21 · A persistent SQLite lock

**[portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py#L83-L91) · Lines 83–91**

```python
    def test_busy_save_can_be_retried(self):
        with patch("portal.views.sleep"), patch(
            "portal.views.save_entry", side_effect=OperationalError("database is locked"),
        ) as save:
            self.assertContains(self.act(self.task), "Could not save", status_code=503)
            self.assertEqual(save.call_count, 6)
        self.total("0")
        self.act(self.task)
        self.total("3")
```

| Lines | How to read the code |
| --- | --- |
| 83–86 | Replace the wait and save routine in this test. Force an OperationalError with SQLite’s locked message. |
| 87–89 | Require a 503 error with retry instructions and exactly six attempts. No time was recorded. |
| 90–91 | Restore the real functions automatically when the with block ends. Save successfully and check 3.00. |

> A real service could otherwise retry forever. A bounded failure lets the employee try again. The next tests cover simultaneous connections.

<a id="supplement-22"></a>

## 22 · Test a changed user

**[portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py#L1-L27) · Lines 1–27**

```python
"""Integration boundaries, including two SQLite connections."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import StringIO
from threading import Barrier
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import Client, TransactionTestCase
from django.urls import reverse

from .models import Timesheet
from .test_pb03_decisions import WeekCase


class WorkflowTests(WeekCase):
    def test_second_employee_never_sees_first_employees_choices(self):
        self.client.force_login(self.other.user)
        self.client.post(self.week, {"date": self.monday})
        page = self.client.get(self.week, {"date": self.monday, "add": 1})
        self.assertContains(page, 'value="Mobile"')
        self.assertNotContains(page, 'value="Internal"')
        self.assertNotContains(page, 'value="Portal"')
        self.assertEqual(self.act(self.task, "reject").status_code, 403)
```

| Lines | How to read the code |
| --- | --- |
| 1–7 | Import a thread pool, barrier, exact arithmetic and helper values. A barrier lets two workers start together. |
| 9–16 | Import account lookup, fixture command, test classes, database connections and shared helpers. |
| 19–23 | Sign in as E02 using the same client and load another employee’s own form. |
| 24–27 | Only Mobile is available from these feeds. A direct attempt to reject E01’s row must return 403. |

> A manager can see certain pending sheets through PB-01. The employee write route must still deny that role.

<a id="supplement-23"></a>

## 23 · Recheck access and source warnings

**[portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py#L29-L45) · Lines 29–45**

```python
    def test_no_role_and_lost_access(self):
        self.client.force_login(get_user_model().objects.create_user(username="no-role"))
        self.assertEqual(self.act(self.task).status_code, 403)
        self.client.force_login(self.employee.user)
        self.employee.user.is_active = False
        self.employee.user.save()
        self.assertRedirects(self.client.post(self.url(self.task)), reverse("portal:sign_in"))
        self.total("0")

    def test_overlap_and_no_worklog_have_separate_choices(self):
        overlap = self.sheet.suggestions.get(source_reference_id="MT02")
        self.act(overlap, "edit_confirm", project_name="Internal", hours="0.50")
        self.act(self.row("JT02"), "reject")
        overlap.refresh_from_db()
        self.assertEqual(overlap.warning_message, "Overlap")
        self.assertIsNone(overlap.suggested_hours)
        self.total("0.50")
```

| Lines | How to read the code |
| --- | --- |
| 29–31 | A newly created account without a role cannot use the route. |
| 32–36 | Sign E01 in, deactivate that account in isolation and submit. Sign-in is required again and nothing changes. |
| 38–41 | Give an overlapping meeting a valid final value and reject a no-worklog Jira item. |
| 42–45 | Verify that the original warning and missing duration survive and only the chosen 0.50 counts. |

> The stored row can truthfully retain an unknown source duration and have a known final duration.

<a id="supplement-24"></a>

## 24 · Navigation and setup for two sessions

**[portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py#L47-L64) · Lines 47–64**

```python
    def test_edited_entry_does_not_change_other_weeks_or_manager(self):
        self.act(self.task, "edit_confirm", project_name="Internal", hours="2.50")
        self.client.post(self.week, {"date": "2026-11-23"})
        page = self.client.post(self.week, {"date": self.monday}, follow=True)
        self.assertContains(page, "Edited")
        self.assertEqual(page.context["sheet"].total_hours, Decimal("2.50"))
        self.client.force_login(self.employee.manager.user)
        dashboard = self.client.get(reverse("portal:manager"))
        self.assertEqual(dashboard.context["total_hours"], 10)
        self.assertNotContains(dashboard, self.sheet.timesheet_id)


class ConcurrentManualTests(TransactionTestCase):
    def setUp(self):
        for command in ("load_demo_data", "load_pb02_data"):
            call_command(command, stdout=StringIO())
        self.sheet = Timesheet.objects.get(timesheet_id="TS04")
        self.url = reverse("portal:manual_entry", args=["TS04"])
```

| Lines | How to read the code |
| --- | --- |
| 47–50 | Confirm an edit, visit another week, then return by Load Week. |
| 51–56 | Check the choice and amount, switch to M01, verify 10.00 pending and the absence of the draft reference. |
| 59–62 | TransactionTestCase permits independent transactions. Load the original PB-01 and PB-02 sample data for each test. |
| 63–64 | Select the two-hour TS04 draft and build its manual route. |

> A normal TestCase wraps its test in a transaction. Two database connections need to see the committed starting rows, which is why this last class uses TransactionTestCase.

<a id="supplement-25"></a>

## 25 · Reproduce simultaneous requests

**[portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py#L66-L84) · Lines 66–84**

```python
    def submit_pair(self, keys):
        start = Barrier(2, timeout=10)
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(self.sheet.employee.user)

        def submit(client, key):
            try:
                start.wait()
                return client.post(self.url, {
                    "save_id": key, "activity_date": "2026-11-24",
                    "project_name": "Portal", "hours": "1.25",
                }).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(submit, clients, keys)), [302, 302])
        self.sheet.refresh_from_db()
```

| Lines | How to read the code |
| --- | --- |
| 66–70 | A barrier waits for two workers. Create separate clients with the same employee identity. |
| 72–74 | Define the worker inside the helper. Wait for both workers before submitting. |
| 75–78 | Each request uses the supplied UUID on Tuesday 24 November for 1.25 Portal hours. |
| 79–80 | finally closes the worker’s database connections even if an assertion fails. |
| 82–84 | The pool runs two requests. Compare both response statuses and reload the original sheet. |

> The browser can retry a save or submit two real pieces of work. The test must distinguish them by their intended identifiers.

<a id="supplement-26"></a>

## 26 · The defect that the tests found

**[portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py#L86-L94) · Lines 86–94**

```python
    def test_one_save_from_two_tabs(self):
        self.submit_pair([uuid4()] * 2)
        self.assertEqual(self.sheet.manual_entries.count(), 1)
        self.assertEqual(self.sheet.total_hours, Decimal("3.25"))

    def test_two_different_saves(self):
        self.submit_pair([uuid4(), uuid4()])
        self.assertEqual(self.sheet.manual_entries.count(), 2)
        self.assertEqual(self.sheet.total_hours, Decimal("4.50"))
```

| Lines | How to read the code |
| --- | --- |
| 86–89 | Repeat a single UUID twice. Expect one manual record and the old 2.00 plus 1.25, giving 3.25. |
| 91–94 | Generate two separate UUIDs. Expect two entries and 4.50. |

The original run of the six workflow tests had one failure. The second experiment observed only one manual entry. SQLite had refused a competing write. A redirect concealed the loss unless the test counted the rows.

The fix retries the entire transaction after a temporary lock. The focused retest passed fourteen workflow and UI tests. Both concurrent cases passed again by themselves. The final full suite included these tests.

> In a viva, describe the original failure first. Explain why the row count and the parent amount mattered more than the response code.

<a id="supplement-27"></a>

## 27 · What the browser verified

Chrome 159.0.8154.59 ran through an isolated Django live server. The harness checked that its database was in memory and used temporary credentials. The original project file kept its fingerprint.

| Exercise | Observed result |
| --- | --- |
| Responsive pages | No measured page overflow or sibling overlap at 375, 768, 1024, 1366 or 1440 px in the tested initial, error and saved states. |
| Keyboard at 375 px | Tab from Hours to Save and then Cancel. Enter cancelled without a write. |
| E01 worked sequence | Confirmed MT01. Saved Monday JT01 at 2.50 on Internal. Rejected JT02. Invalid zero kept Tuesday selected. Saving 1.25 reached 4.25. |
| Refresh and identity | Four saved rows persisted after reload and two Load Week requests. Detail showed 4.25 and dashboard 12.25. Sign-out blocked access. |
| No JavaScript | Fresh login retained the decisions. TS01 had no employee forms. Manual work on TS04 gave 3.25. |
| Manager | M01 retained a 10.00 dashboard and received a 403 on My Timesheet. |

Use the [manual testing workbook](../../04-Testing/Reports/Stage-06-Manual-Testing.xlsx) for 56 separate manual scenarios. The dropdown feeds the summary. Enter actual observations, evidence and any defect ID. Keep unused rows Pending. Mark unavailable fixtures Blocked when you attempt them.

> The browser checks were automated. No independent tester has completed or approved this workbook.

<a id="supplement-28"></a>

## 28 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_workflow
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The initial six workflow cases had one failure. The corrected workflow plus UI run passed all 14 in 1.957 seconds. The two concurrency cases passed again in 0.497 seconds.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

If simultaneous writes fail, check the final row count, as well as the response code. For a persistent lock, let the competing writer finish before retrying the same form.

### Stage checklist

- [x] Record the original concurrency failure, correction and passing retests.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-29"></a>

## 29 · Viva practice · 1 to 5

**01. What is TestCase?**

Django’s isolated test class for database-backed checks.

**02. What is TransactionTestCase for?**

Testing real transaction boundaries with independent connections.

**03. What does force_login bypass?**

Typing credentials and running the sign-in form for that setup.

**04. What does follow=True do?**

It follows redirects to the final response.

**05. Why freeze the clock?**

It gives repeatable source eligibility.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-30"></a>

## 30 · Viva practice · 6 to 10

**06. What does assertContains check?**

The response includes expected text and has the expected status.

**07. Why refresh_from_db?**

To see what was stored after a request.

**08. Why patch the save method?**

A controlled failure tests rollback between child and parent saves.

**09. What was the concurrent defect?**

Two distinct submissions could leave only one saved entry.

**10. How was it fixed?**

Retry the whole transaction after a temporary SQLite lock.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-31"></a>

## 31 · Viva practice · 11 to 15

**11. How many tests were added after storage?**

Thirty-seven, bringing the full suite from 141 to 178.

**12. What is a barrier?**

A point where workers wait for one another before beginning together.

**13. Does a browser script count as manual QA?**

No. Its results are developer automation evidence.

**14. What is a blocked test?**

A planned check that cannot run because a prerequisite is missing.

**15. What should a defect include?**

The build, steps, expected and actual results, evidence and retest status.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
