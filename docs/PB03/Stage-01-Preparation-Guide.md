# PB-03 · Timesheet preparation guide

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

In `docs/PB03/`, read [Requirements.md](Requirements.md) for the employee rules, [Stage-01-Technical-Analysis.md](Stage-01-Technical-Analysis.md) for the database and code, and [Stage-01-Implementation-Plan.md](Stage-01-Implementation-Plan.md) for the proposed stages. The [BA example](BA/02-Sample-Data.md) and [QA cases](QA/01-Test-Cases.md) let you check the arithmetic yourself.
