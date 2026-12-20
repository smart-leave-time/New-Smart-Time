# PB-03 · Timesheet preparation guide

> **Reading this guide after integration** · The original lessons describe the stage at the time it was developed. The [15 December implementation update](#supplement-1) at the end covers later behaviour, including the final tests.

**Smart Time and Leave Assistance · Stage 01 · 15 December 2026**

## Why can 16.00 suggested hours mean 0.00 recorded?

Ravi opens My Timesheet. His calendar shows a half-hour meeting and Jira shows work on several tasks. The system can suggest the activities. Only Ravi can decide which of them belong on his draft.

| Stage of the project | What happens to Ravi’s week |
| --- | --- |
| PB-01 · Existing | Ravi signs in as E01. He can see his saved weeks. His manager can see only direct reports’ weeks waiting for review. |
| PB-02 · Existing | Load Week finds Calendar meetings and Jira activities. It keeps suggested hours separate from the saved total. |
| PB-03 · Proposed | Ravi confirms work, corrects hours or projects, rejects mistakes and adds missing work. Django updates his recorded total. |

> **The key idea** · A suggestion is a question for the employee. A confirmed decision or a saved manual entry counts towards the total. Earlier recorded hours still count.

### How to use this guide

1. Follow the Django request and read the two important models.
2. Find out why the same sample week can show 9 or 11 suggestions.
3. Calculate the proposed total of 4.25 hours by hand.
4. Check how the design protects older records and prevents duplicate saves.
5. Review the open rules and read the actual test results.

The examples use draft business rules. This stage produced documents only. The portal at `7cb4a2d` still has its PB-01 and PB-02 behaviour. The PB-03 buttons and calculations described later are future work.

<!-- page -->

## Follow one request through Django

A **request** is a message from the browser to the server. Ravi signs in and visits `/employee/my-timesheet/`. Start with the files below in the project’s `portal` folder.

| File | Question it answers |
| --- | --- |
| `urls.py` | Which Python function should handle this address? The route selects `my_timesheet`. |
| `views.py` | What did the user ask for? The view checks the role and prepares a response. |
| `forms.py` | Is the chosen date valid? `WeekSelectionForm` reads the input and reports errors. |
| `permissions.py` | Which weeks may this user see? `visible_timesheets` narrows the query to permitted records. |
| `models.py` | How are users, sheets and activities stored in SQLite? A model describes a table and its rules. |
| `suggestions.py` | Which meetings and tasks qualify? Which rows still need hours? |
| `templates/portal/` | How will the browser display the answer? Django fills the HTML templates with the saved values. CSS controls the layout. |

### Read two models first

**Timesheet** holds one employee’s week. It has a Monday, a status and `total_hours`. E01’s TS04 starts on 23 November 2026 and already contains 2.00 hours.

**TimesheetSuggestion** holds one proposed activity. Its `timesheet` field is a foreign key, a link back to the correct week. One week can have many suggestions. The employee is found through the week.

> **Check your understanding** · Can a manager change Ravi’s draft because the manager knows its reference? No. The server checks the signed-in role, owner and sheet status. A reference only identifies a record.

<!-- page -->

## Read the suggestions for one week

A **GET** asks to see a page. In PB-02, choosing Previous Week or Next Week only previews saved data. **Load Week** sends a **POST**, a request that may write data. It reuses the employee’s sheet for that Monday or creates a zero-hour draft if the week is missing.

### What the generator does

- **Meetings.** Use an accepted meeting after it finishes. MT01 ran for 30 minutes, so it suggests 30 ÷ 60 = 0.50 hours. Tuesday’s MT02 and MT03 overlap, so both show a warning and need hours.
- **Jira.** Use positive logged hours. Monday JT01 has 3.00. JT02 has activity without a worklog, so it stays blank. A blank means the duration is unknown.
- **Schedule.** On Wednesday, E01 has 1.00 meeting hour and 8.00 Jira hours. The suggested total is 9.00 against 8.00 scheduled. The warning says 1.00 over capacity. The generator keeps the full amount.

### Why the workbook and saved week differ

Both rows describe E01 for 7–13 December 2026 in Asia/Colombo.

| Starting point | Rows | Known hours | Blanks | Recorded |
| --- | ---: | ---: | ---: | ---: |
| Workbook test at noon on 12 Dec | 9 | 16.00 | 3 | 0.00 |
| Saved local week checked on 15 Dec | 11 | 17.00 | 4 | 0.00 |

Saturday’s MT07 finished after the test cutoff and added 1.00 hour. Sunday’s JT10 later added one blank. Both are present in the saved draft. The automated tests can fix the clock to reproduce the workbook.

> **Study tip** · To compare these results, read `test_pb02_suggestions.py` and `test_pb02_regression.py`. Leave the portal clock and shared sample data alone.

<!-- page -->

## Work out Ravi’s recorded total

This is a paper exercise for the proposed PB-03 screen. Start with an isolated E01 draft for **7–13 December 2026** with 0.00 recorded hours. Assume for this exercise that saving an edit confirms it.

| Action | Change | Recorded |
| --- | ---: | ---: |
| Open the week with every suggestion Unconfirmed. | 0.00 | 0.00 |
| Confirm Monday MT01, the daily stand-up. | +0.50 | 0.50 |
| Change Monday JT01 from 3.00 to 2.50 and confirm. | +2.50 | 3.00 |
| Reject Monday JT02, which has no worklog. | 0.00 | 3.00 |
| Add 1.25 hours of manual Portal work on Tuesday 8 December. | +1.25 | **4.25** |
| Sign out, sign in and open the same week again. | 0.00 | **4.25** |

> **Check the sum** · 0.50 + 2.50 + 1.25 = 4.25 hours. Decimal hours are fractions of an hour. The 0.25 is 15 minutes, so Ravi has recorded 4 hours and 15 minutes.

### What else should stay visible?

- Friday JT01 still shows 1.50 Unconfirmed. The same task ID appears on two days. The date tells Django which row Ravi changed.
- For a project correction, keep the original project and show the employee’s final selection. Changing the project alone should not add a second copy of the hours.
- A rejected suggestion stays visible as Rejected and contributes zero. The weekly sheet stays Draft.

**Optional exercise under D3.** If reopening is allowed, remove Monday JT01’s 2.50 from 4.25 to get 1.75. Confirm it at 2.00 to get 3.75. The business analyst still needs to confirm this rule.

<!-- page -->

## Keep a save safe and predictable

A **constraint** is a database rule. Today `suggestion_unconfirmed` allows only the value `unconfirmed`. A **trigger** runs when a database change occurs. For example, SQLite checks that a suggestion has a real source belonging to the draft’s employee and date.

A future design must allow decisions while keeping those protections. The proposal stores final hours and project separately from the source and puts manual entries in their own table. A manual activity has no Calendar or Jira reference.

### Protect the hours already there

TS04 has 2.00 recorded hours and no detailed entries. Summing new entries alone would erase that earlier work. The proposed **opening hours** are a one-time copy of the previously recorded amount.

| Example | Calculation | Total |
| --- | --- | ---: |
| New draft in Ravi’s exercise | 0.00 opening + 3.00 confirmed + 1.25 manual | 4.25 |
| Older TS04 with new work in a test copy | 2.00 opening + 0.00 confirmed + 1.25 manual | 3.25 |
| The same TS04 save arrives again | Use the same saved manual entry once | 3.25 |

### How a future save should work

1. Check that the employee owns the draft. For a suggestion, check that it belongs to that draft. Use a POST form with Django’s CSRF token to help prevent another site submitting the form on the user’s behalf.
2. Check the action, project, hours and date on the server. Keep one decision per suggestion. Give a manual save an identifier so the server recognises a retry.
3. Save the change and total in one **transaction**. If either part fails, undo both. Recalculate from the opening amount and current entries on each successful change.

> **Common mistake** · Adding 1.25 to the last total every time the browser retries would turn 3.25 into 4.50. Reusing the saved entry keeps it at 3.25.

<!-- page -->

## Separate proposals from team decisions

The business analyst (BA) clarifies what the employee should be allowed to do. The developer translates that answer into code. Quality assurance (QA) checks what happens in a known example. The five decisions below are **open**.

| ID | Discussion for the team |
| --- | --- |
| D1 · Edit | Should the button say Save and confirm? If an edit can wait for confirmation, how should the system preserve it during Load Week? |
| D2 · Hours | The draft suggests a positive duration up to 24 per entry, at most two decimal places and at most 24 recorded hours daily. Should going over the work schedule show a warning? |
| D3 · Reopen | Can the employee reopen a confirmed or rejected row while the sheet is Draft? If so, when does the old contribution stop counting? |
| D4 · Duplicate | A retry should count once. May Ravi intentionally add two separate pieces of work on the same date and project? |
| D5 · Submission | Should PB-03 stop at saving the draft? Who decides when a week is ready for manager review? Approval belongs to PB-04. |

### Three details to bring to the review

- The application has project names but no list of assignments. Which other project can E01 select for the project-change test?
- The database has no daily split for TS04’s 2.00 hours. How should those hours affect a daily limit?
- What happens on future dates, weekends or days with no schedule? Decide how to explain an overlap or an unknown Jira duration.

> **Next stages** · After review, the plan covers storage, decisions, manual work and totals, the employee screen, testing and release. Stage 02 has not started. Keep agreed answers, names, dates and affected QA cases together.

<!-- page -->

## Check the starting point

On 15 December 2026, the checked-out branch was `feature/pb03-timesheet-confirmation`. Its latest commit was the PB-02 merge `7cb4a2d`. The project used Python 3.14.6, Django 6.0.11 and SQLite 3.50.4 on Windows.

### Four commands and the actual results

From the folder containing `manage.py`, use the project’s virtual environment. In PowerShell, `.\.venv\Scripts\python.exe` can replace `python` if the environment is inactive. Each command returned exit code 0, which means it succeeded.

| Command | What happened |
| --- | --- |
| `python manage.py check` | Django reported no issues and 0 silenced checks. |
| `python manage.py makemigrations --check --dry-run` | No changes detected. This checked models against the migration files without writing one. |
| `python manage.py migrate --check` | No output. No pending migrations. |
| `python manage.py test` | **124 tests passed in 14.881 seconds.** Django created and removed a separate test database. |

The existing tests cover PB-01 and PB-02. PB-03 acceptance tests and independent QA remain pending. The local database fingerprint was unchanged after these commands.

### Where to look next

All ten original PB-03 planning files were available locally and untracked. The PB-02 Stage 07 guide and handover folders were missing from the checkout. They were found in `stash@{0}`, which was left untouched. The editable PB-02 UML file was also missing. The UML PDF is available.

In `docs/PB03/`, read [Requirements.md](../../01-Requirements/Requirements.md) for the employee rules, [Stage-01-Technical-Analysis.md](../../../audits/PB03/Archive/Stage-01-Technical-Analysis.md) for the database and code, and [Stage-01-Implementation-Plan.md](../../../audits/PB03/Archive/Stage-01-Implementation-Plan.md) for the proposed stages. The [BA example](../../01-Requirements/BA/02-Sample-Data.md) and [QA cases](../../../audits/PB03/Archive/QA/01-Test-Cases.md) let you check the arithmetic yourself.

# Stage 01 · Implementation update

**Smart Time and Leave Assistance · 15 December 2026 · Django 6.0.11 · SQLite 3.50.4**

Read the original plan alongside today’s employee flow. Source ranges refer to the local implementation on top of `30a95b3`. These are excerpts to read in context. Blank lines separate statements. The line notes group parts of one expression, including closing brackets.

[Open the printable guide](../Stage-01-Preparation-Guide.pdf) · [Development progress](../../04-Testing/Reports/Development-Progress.md)

## Lesson map

1. [Reading the original plan today](#supplement-1)
2. [Follow an access rule line by line](#supplement-2)
3. [Turn a requirement into a test](#supplement-3)
4. [Commands, results and completion checklist](#supplement-4)
5. [Viva practice · 1 to 5](#supplement-5)
6. [Viva practice · 6 to 10](#supplement-6)
7. [Viva practice · 11 to 15](#supplement-7)

<a id="supplement-1"></a>

## 01 · Reading the original plan today

The first seven PDF pages and their Markdown lessons describe the PB-02 starting point. This supplement follows the implementation now in the working tree. Read earlier future-tense statements as plans made before the database work.

### Objectives and requirements

Use R01–R10 to separate the employee's request from a technical solution. Confirm a suggestion, explicitly confirm a correction, reject a mistake or add missing work. Preserve history and count each accepted duration once. A manager cannot perform those actions.

### Files and decisions

Stage 01 supplied Requirements.md, Stage-01-Technical-Analysis.md, Stage-01-Implementation-Plan.md and this guide. The requirements now distinguish the user’s demo instructions from BA questions. The plan and analysis remain historical. Read [development progress](../../04-Testing/Reports/Development-Progress.md) for later outcomes.

```text
Use case diagram
Employee -> My Timesheet -> Load Week
                         -> Confirm a known suggestion
                         -> Edit -> Save and confirm or Cancel
                         -> Reject an incorrect suggestion
                         -> Add work -> Save entry or Cancel
Manager  -> Dashboard    -> Pending direct reports only
```

> The team still needs a production project list and a policy for daily limits. For this demo the employee's own Calendar and Jira names provide choices. There is no reopening.

<a id="supplement-2"></a>

## 02 · Follow an access rule line by line

The most important preparation step is finding reusable code. A profile connects a signed-in account to the employee who owns the sheet. The existing function below supplies the starting query for PB-03.

**[portal/permissions.py](../../../../portal/permissions.py#L5-L18) · Lines 5–18**

```python
def visible_timesheets(user):
    """Start every portal timesheet query with the current user's access rules."""
    if not user.is_authenticated or not user.is_active:
        return Timesheet.objects.none()

    role = portal_role(user)
    if role == "employee":
        return Timesheet.objects.filter(employee=user.employeeprofile)
    if role == "manager":
        return Timesheet.objects.filter(
            employee__manager=user.managerprofile,
            status=TimesheetStatus.PENDING,
        )
    return Timesheet.objects.none()
```

| Lines | How to read the code |
| --- | --- |
| 5–6 | A Python function receives the user. The text in triple quotes explains the shared access rule. |
| 7–8 | If login or active status is missing, return an empty queryset. A queryset describes a database lookup. |
| 10–12 | Determine the role. For an employee, filter Timesheet objects to the linked EmployeeProfile only. |
| 13–17 | Follow the employee’s manager link and limit managers to Pending review. Double underscores follow a relationship. |
| 18 | An account with no valid role gets no sheets. |

> Removing the filter could expose a colleague’s week. The write code adds an employee check, Draft status and a matching suggestion before it will save.

<a id="supplement-3"></a>

## 03 · Turn a requirement into a test

A test is a repeatable experiment. An HTML form sends a date to the view. WeekSelectionForm converts text to a Python date. TestCase lets Django check the response against an isolated database.

**[portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py#L51-L58) · Lines 51–58**

```python
    def test_direct_confirmation_uses_the_stored_values_once(self):
        for _ in range(2):
            self.act(self.task, hours="22", project_name="Mobile")
        self.task.refresh_from_db()
        self.assertEqual(self.task.confirmation_status, "confirmed")
        self.assertEqual((self.task.final_hours, self.task.final_project_name), (3, "Portal"))
        self.assertEqual(self.sheet.suggestions.count(), 9)
        self.total("3")
```

| Lines | How to read the code |
| --- | --- |
| 51–53 | Submit the same confirmation twice. The extra project and hours try to replace the source in an ordinary confirmation. |
| 54–56 | Reload from storage. Confirmed must use the original three hours of Portal work. |
| 57–58 | There are still nine rows at the controlled cutoff and only 3.00 recorded. One duplicate would fail this test. |

> Without a count and a total, a success page could hide duplicate work. This later test is evidence for the earlier requirement. The preparation stage itself added no portal behaviour.

<a id="supplement-4"></a>

## 04 · Commands, results and completion checklist

Run from the folder containing manage.py with the project virtual environment active. The targeted command selects one relevant test module. The full-suite results below are separate from that example command.

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test portal.test_pb03_decisions
python manage.py test
git status --short --branch --untracked-files=all
git diff --check
git log -1 --oneline
```

The first command checks Django configuration. The dry run compares models with migrations without writing a file. The next checks for unapplied migrations. The test runner creates a separate database. Git shows changed and new files, checks tracked edits for whitespace problems and identifies the last commit.

The original preparation ran 124 tests in 14.881 seconds. The pre-feature verification with storage present later passed 141 tests in 14.364 seconds.

**Integrated verification** · Stage 06 returned zero system issues, no model changes and no pending migrations. All 178 tests passed in 20.104 seconds. The 141-test baseline already included the 17 Stage 02 cases.

### Troubleshooting

If the workbook and portal counts differ, check the sample clock. A missing PB-02 handover is a documentation gap. The stash was inspected and left untouched.

### Stage checklist

- [x] Map requirements to existing records and identify open rules.

- [x] Check the implementation against the sample and the existing PB-01 and PB-02 behaviour.

- [ ] Independent QA execution, formal acceptance and GitHub merge remain pending.

<a id="supplement-5"></a>

## 05 · Viva practice · 1 to 5

**01. What problem does PB-03 solve?**

An employee can choose which suggestions count and add missing work.

**02. Who can change a draft?**

Its active employee owner.

**03. What is a suggestion?**

A possible activity supplied by Calendar or Jira.

**04. Why keep PB-01 totals?**

Some earlier weeks have recorded hours with no detailed entries.

**05. What does PB-02 supply?**

It prepares one employee’s eligible sources for a local week.

> Practise without reading the answers first. Then give one example using E01’s own draft.

<a id="supplement-6"></a>

## 06 · Viva practice · 6 to 10

**06. Why Monday?**

The existing sheet key uses an employee and a Monday.

**07. Why show unknown hours?**

The employee still needs to decide the activity’s duration.

**08. Why can a test see nine rows?**

Its clock stops before two weekend activities qualify.

**09. What is a model?**

A Python class representing stored data and its rules.

**10. What is a foreign key?**

A link from one record to a record in another table.

> Point to a file or a field in this guide that supports each answer.

<a id="supplement-7"></a>

## 07 · Viva practice · 11 to 15

**11. Why separate GET and POST?**

A preview should leave data alone. A deliberate submission can write.

**12. Why use an acceptance criterion?**

It states an outcome that a reviewer can observe.

**13. What does E01 demonstrate?**

The sample has a saved draft, a pending sheet and multiple project names.

**14. What remains open?**

A formal assignment list, additional hour limits and submission policy.

**15. Who approves QA?**

An independent reviewer records a decision after running the checks.

> Try explaining the last five in one minute. Use your own words and separate developer evidence from a business decision.
