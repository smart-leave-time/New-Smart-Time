# PB-03 Stage 01 · Implementation plan

**Smart Time and Leave Assistance · Sprint 1 · 15 December 2026 · For review**

The goal is to let employees decide what counts on their own draft while keeping saved PB-01 hours and PB-02 source information. This plan follows the [seven stages](../../../PB03/README.md) and [sprint tracker](../../../PB03/01-Requirements/Scrum-Master/01-Sprint-Tracker.md). **Only the technical preparation in Stage 01 has been performed.** The proposed work below is unimplemented.

## Stage 01 · Review scope and evidence

**BA lead Warun · Reviewers Sanjay and Nusaiba**

| Item | Position at this review |
| --- | --- |
| Starting point | Verified `feature/pb03-timesheet-confirmation` at PB-02 merge `7cb4a2d`. All ten PB-03 input documents are available locally and untracked. |
| Current behaviour | [Technical analysis](Stage-01-Technical-Analysis.md) maps the seven portal models, four portal migrations, 13 triggers, week loader, templates and tests. |
| Existing checks | System check clean, no missing model migrations, no pending migrations, 124 tests passed in 14.881 seconds. No PB-03 acceptance tests were run. |
| Scope | [Requirements](../../../PB03/01-Requirements/Requirements.md) maps R01–R10 to proposed AC1–AC8 and Q01–Q18. [Preparation guide](../../../PB03/05-Study-Materials/Markdown/Stage-01-Preparation-Guide.md) explains the example and limitations. |
| Missing material | PB-02 Stage 07 guide and developer and QA handover folders are absent from this checkout. They are present in the untouched stash. The linked editable PB-02 UML file is missing. Its PDF is available. |
| Team decisions | Open. Keep the original BA, developer, QA and tracker files unchanged until their owners record the relevant evidence. |

### Decision agenda

Record each answer, reviewer, date and affected tests alongside the [BA questions](../../../PB03/01-Requirements/BA/01-Requirements-and-Rules.md). Update the [expected example](../../../PB03/01-Requirements/BA/02-Sample-Data.md), [wireframe](../../../PB03/02-Design/BA/03-Wireframe.md), [diagrams](../../../PB03/02-Design/BA/04-Diagrams.md) and [QA cases](QA/01-Test-Cases.md) together when an answer changes the flow.

| Question | Why the answer matters | Work affected |
| --- | --- | --- |
| D1 · Does saving also confirm? | A separately saved edit needs a lasting uncounted state that survives Load Week. | 02, 03, 05 · Q03, Q06, Q16 |
| D2 · What are the entry and daily limits? | Choose numeric checks, warning versus rejection, precision and treatment of a missing schedule. Confirm how weekly opening hours affect daily checks. | 02–05 · Q07, Q08, Q18 |
| D3 · Which decisions may be reopened? | Define allowed transitions, what is retained and when a contribution is removed. Clarify any history requirement. | 02–05 · Q14, Q17 |
| D4 · What counts as a repeated save? | Choose how to recognise manual retries and intentional entries on the same day. | 02–04 · Q03, Q10, Q14 |
| D5 · Who owns submission? | Define the boundary with PB-04. Saving a decision must not silently send a draft for review. | 03, 05–07 · Q12, Q13 and possible new cases |
| Other open details | Supply an employee project list and a second allowed project for E01. Resolve future dates, manual corrections and possible overlap with older work. | 02–06 · Q05, Q06, Q09, Q15 and additional cases |

**Stage 01 outcome.** The technical evidence is ready for team review. The sprint tracker calls for agreed criteria and a decision log. Those business decisions are still open. No acceptance or release decision is recorded here.

## Stage 02 · Prepare storage and prove compatibility

**Proposed lead Sanjay · Future work · R01–R10**

1. Map the agreed states, hours, projects, manual save identifier and preserved opening hours to the fields in [the proposed design](Stage-01-Technical-Analysis.md). Check whether history or project assignment tables are needed. Keep the source key and PB-01 sheet statuses intact.
2. In an isolated copy, inventory rows, owner/week keys, IDs, statuses, timestamps, recorded totals, source links, constraints and trigger definitions. Keep a recoverable snapshot. Include a private test copy with decisions for later rollback rehearsal.
3. Design a new migration after `0004_pb02_integrity`. Cover both the Django choices and the database’s `suggestion_unconfirmed` rule. Plan to restore affected triggers across SQLite table rebuilds. Add guards for new work and leave existing migration files intact.
4. Carry existing recorded amounts forward once. Test both upgrading populated data and setting up a fresh database where the PB-01 loader runs later. Old weekly amounts alone do not prove any day’s hours. Use the BA’s answer for daily limits.
5. Rehearse the upgrade on a disposable database. Verify old rows, foreign keys, invalid writes and previously enforced triggers. Test recovery without losing later decisions. If the old schema cannot represent a decision, preserve that data before attempting a reversal.

**Evidence for review.** Supply the chosen fields and migration ID, before/after comparisons, trigger checks and recovery results. On a copy of the current snapshot, expect the original 10 sheets, 14 suggestions and 19.00 recorded hours to survive. TS04 must still be a 2.00-hour draft. Counts can differ in another checkout, so compare each database with its own starting snapshot.

## Stage 03 · Process suggestion decisions

**Proposed lead Sanjay · Future work · R01–R04, R06–R10**

- Keep week loading and decision requests separate. Use Django forms, POST with CSRF protection, employee role checks, an existing owned draft and a suggestion belonging to that draft. Validate again against current data at save time.
- Implement confirm, hours correction, permitted project change and rejection under the agreed transitions. Require valid final values for confirmation and allow rejection of a row with missing hours. Preserve source details.
- Build the shared calculation for confirmed work immediately so a decision cannot be saved with an outdated total. Use one transaction, include opening hours and test a rollback. Stage 04 extends this calculation to manual work.
- Prevent a replay or stale browser tab from adding a second contribution or reversing a later decision. Exercise Load Week after a source update and after a source becomes ineligible. Keep reviewed work out of refresh cleanup.

**Evidence for review.** Show Q01–Q04 ending at 3.00 under the D1 proposal, Friday JT01 still at 1.50 unconfirmed and the permitted project change in Q06. Show invalid or unauthorised writes being refused in Q07 and Q11–Q13. For Q14, reload twice and show that the saved decisions remain. Include Q17 if reopening is accepted.

## Stage 04 · Add manual work and complete totals

**Proposed lead Sanjay · Future work · R05–R10**

- Validate a date from Monday through Sunday, an allowed project and the agreed hours rules. Apply the same hour validation to edited and manual work. Use exact decimal values. Check the proposed day and week after replacing any old contribution.
- Save a dated manual row even when no Calendar or Jira suggestions exist. Reuse the same identifier on retries and apply the agreed D4 rule to deliberate new entries.
- Sum opening hours, confirmed final hours and manual entries separately. Save the weekly total in the same transaction. Keep the scheduled hours warning distinct from a hard limit.

**Evidence for review.** Under the draft defaults, Q05 ends at 4.25 after sign-out and return. Q08–Q10 and Q18 cover input, dates, retries and capacity. On an isolated copy, TS04 plus 1.25 of new work gives 3.25 even after a retry. Test a manual-only week and a week with several entries of each kind.

## Stage 05 · Connect My Timesheet

**Proposed lead Sanjay · Future work · R01–R10**

Extend the current Django templates and CSS. Keep the week picker and visible source, show original and final values clearly, and put each action next to its row. Display decisions and manual work even when no suggestions remain. Keep the Add work form separate from Load Week. Show text feedback for invalid fields, preserve attempted values and support Cancel. Keep saved details and non-draft weeks read-only.

**Evidence for review.** Compare the screen with the wireframe using a keyboard, a narrow phone layout and a desktop. Check Q16, visible focus, no JavaScript, long project names, zero remaining suggestions and locked weeks. Compare the recorded value with the saved details and employee dashboard. Confirm the manager view is unchanged.

## Stage 06 · Verify behaviour and hand over

**Proposed leads Sanjay and Nusaiba · Future work**

Sanjay should rerun the four [baseline commands](../../../PB03/05-Study-Materials/Markdown/Stage-01-Preparation-Guide.md) and record the build, environment, counts and any failures in the [developer report](Developer/02-Test-Report.md). Report changed test expectations with a reason. Keep the original protection behind each PB-01 and PB-02 test.

Nusaiba should run Q01–Q05 in order on an isolated draft and start other cases from independent known data. Exercise Q06–Q18 against agreed expectations. Record build, browser, evidence, defects and retests in the [QA log](QA/02-Run-Log-and-Sign-Off.md). Leave unrun cases pending or record the specific reason they are blocked. A developer test pass cannot supply an independent QA decision.

### Extra regression checks to add

| Scenario | Expected evidence |
| --- | --- |
| Decimal boundaries and malformed values | Under D2 test blank, nonnumeric, negative, zero, 0.01, 24.00, 24.01, 25 and excess precision. Test a day reaching 24 and then exceeding it, and weeks at 168 and over 168. No partial save on an error. |
| Wrong sheet or lost access | Deny cross-employee and cross-week row IDs, a changed role or status after opening a form, non-drafts, missing CSRF token and an attempted GET write. Confirm all previous data survives. |
| One action arrives twice | Try a double-click, repeated POST and two sessions. A reused manual identifier with a different payload must not overwrite the first entry. Check the agreed outcome for an intentional second entry. |
| Two different actions arrive together | Compare the final sum with saved entries. An old form must not undo a newer decision. Simulate SQLite contention and a failure between the row and total writes. |
| Source refresh and identity | Test the same ID on two dates, the same ID in both source types and two employees. Change source hours, cancel a meeting and load twice. Only untouched eligible suggestions should refresh. |
| Existing hours and access | Verify TS01–TS04, original permission matrix, pending-only manager summaries, no writes on GET, and unchanged totals on a pure Load Week. Cover both fresh imports and upgraded records. |
| Controlled and later clocks | Use the PB-02 test cutoff for 9 rows and 16.00 known hours. Check the later 11 rows and 17.00 known hours separately. Neither operation records work. |

The PB-02 Stage 06 report also describes a forced collision between two generated sheet references. Track that existing issue separately from duplicate employee submissions.

## Stage 07 · Review and demonstrate

**Proposed lead Miyashi and team · Future work**

Demonstrate 0.00 → 0.50 → 3.00 → 3.00 → 4.25 under the agreed example. Reopen the week, show Friday JT01, compare the two recorded totals on the week and detail screens, and verify manager restrictions. Review unresolved decisions and defects with the QA outcome. The tracker calls for a pull request, an accepted merge, verification on main and a Jira update at release time.

No Stage 02 work, migration, sample edit, stash restoration, commit, push or release action is part of this preparation.
