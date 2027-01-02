# PB-03 · Employee timesheet decisions

**Smart Time and Leave Assistance · Sprint 1 · Stage 01 · 15 December 2026**

> **Update of 2 January 2027.** Warun, the Business Analyst, decided D2: at most 24 recorded hours a day and 168 a week. Extra hours above the schedule give a warning. The portal now refuses hours over either limit. D3 and D4 are recorded in [Remaining BA decisions](../../Sprint-1-Review/Remaining-BA-Decisions.md).

> **Update of 20 December 2026.** The current *Product Backlog.xlsx* uses these numbers: submission is PB-04, approval and return are PB-05, and reports are not part of the MVP. The text below was written before that. Submission, decision D5, was built as PB-04 on 18 December 2026. On that day D2, D3 and D4 had no recorded decision of the BA. The portal follows the MVP instructions below.

**Stage 01 baseline for review.** The original proposal and questions below preserve the preparation record. Read the implementation instructions here first. The BA accepted the PB-03 requirements for the MVP on 2 January 2027. Independent QA is still pending.

### MVP instructions received on 15 December 2026

- D1 and D3 · Editing alone does nothing. Require explicit confirmation of changes. Leave reopening out, including Q17.
- R03 · Use the signed-in employee’s own Calendar and Jira project names for the demo. E01 can choose Portal or Internal in Q06. This is not a production assignment register.
- D2 · Require positive hours on the employee forms. Keep the existing two-place decimal storage and weekly limit. No new 24-hour entry or daily cap has been approved. Test Q08 against this distinction.
- D4 · Protect retries of one save and allow intentional new manual entries. D5 remains open. No submission, approval, deletion or reopening workflow is requested here.

These are user instructions for the MVP. The [BA draft](BA/01-Requirements-and-Rules.md) remains a proposal. See [development progress](../04-Testing/Reports/Development-Progress.md) for results.

## Employee goal

As an employee, I want to review suggested work, correct the project or hours, reject mistakes and add missing work so that my weekly record reflects what I did.

A **suggestion** is a possible activity from Calendar or Jira. **Recorded hours** are the hours already saved on the sheet, plus work the employee decides to count. A **draft** is the only sheet the employee can change. Rejecting one suggestion leaves the sheet in Draft.

PB-01 controls who can see each sheet. PB-02 finds suggestions for a Monday–Sunday week in Asia/Colombo. PB-03 covers employee decisions on that week. Submission is open under D5. Manager approval belongs to PB-04 and reporting to PB-05. Leave changes and live integrations are outside this task.

## What an employee should be able to do

Each row gives a result someone can check. AC numbers refer to the [eight proposed acceptance criteria](BA/01-Requirements-and-Rules.md). Q numbers point to the [independent QA cases](../../audits/PB03/Archive/QA/01-Test-Cases.md). All PB-03 cases remain pending.

| ID | Requirement | Observable result | BA and QA mapping |
| --- | --- | --- | --- |
| R01 | Confirm a suggestion | Confirm a valid row. It shows Confirmed and adds its final hours once. An unknown duration needs input first. | AC1, AC5 · Q02, Q07 |
| R02 | Edit suggested hours | Show the original hours. The employee can supply a correction or fill missing hours. Only a confirmed value counts. Cancel preserves the saved row. D1 determines when confirmation happens. | AC2, AC5 · Q03, Q07, Q16 |
| R03 | Change the project | Save a permitted project for this activity. Retain its original project, source, reference and date. Other rows stay unchanged. The permitted list needs BA input. | AC2 · Q06 |
| R04 | Reject an incorrect suggestion | Allow rejection even with missing hours. Keep the row marked Rejected after reload. It contributes zero. | AC3 · Q04, Q14 |
| R05 | Add manual work | Enter a date in the selected week, a permitted project and hours. Show one saved manual entry on that day, even in a week with no suggestions. | AC4 · Q05, Q09 |
| R06 | Validate input | Check hours, date and project on the server. Explain the error beside the relevant field, retain the attempted input and leave stored values and totals unchanged. D2 sets the numeric limits. | AC5 · Q07–Q09, Q16, Q18 |
| R07 | Recalculate recorded hours automatically | Save the change and its new weekly total together. Include earlier valid hours, confirmed final hours and manual hours once each. Exclude unconfirmed and rejected rows. Show the saved total on My Timesheet, details and the appropriate dashboard. | AC8 · Q01–Q05, Q14, Q15, Q17 |
| R08 | Preserve decisions | Refresh, use Load Week, switch weeks or sign out and return. Keep the decision, original source values and employee choices. D3 controls deliberate changes. | AC2, AC3, AC6 · Q03–Q05, Q14, Q17 |
| R09 | Prevent duplicates | A double-click or retried request has one effect. Distinguish different days and sources. Manual retries must be distinguishable from intentional new work under D4. | AC6 · Q03, Q10, Q14 |
| R10 | Restrict changes to an owned draft | Recheck the signed-in employee, owner, sheet status and selected row on every write. Deny a mismatch without exposing private data or making any change. | AC7 · Q11–Q13 |

### Access to employee actions

| Request | Required outcome |
| --- | --- |
| Active employee, own Draft, correct week and row | Allow the requested action after validation. |
| Own Pending review, Approved or Rejected sheet | Keep the saved view read-only. Deny all employee writes. |
| Another employee’s sheet, an unrelated row or a missing reference | Deny without identifying the owner or confirming that the record exists. |
| Manager, including the direct manager | No employee actions. Preserve PB-01 access to direct reports’ Pending review sheets only. |
| Signed out, inactive or no valid employee role | No writes. Follow the existing sign-in and access-denied behaviour. |

### Screen expectations

Start with [My Timesheet](../02-Design/BA/03-Wireframe.md). Keep the source, date, project, hours, warnings and decision readable. **Hours required** means the duration is unknown. Offer Edit or Reject for that row. Keep **Add work** available on an owned draft when no suggestions remain. Display confirmed, rejected and manual rows after a save. Distinguish remaining suggested hours from recorded hours.

Use visible labels, keyboard-accessible controls and text for status and errors. On a small screen keep each activity and its actions together. Cancel must leave saved data untouched. A failed write must leave both the decision and the total unchanged, as shown in the [activity and sequence diagrams](../Diagrams/).

## Worked example for review

Use an isolated E01 draft for **7–13 December 2026** with zero opening hours. The [PB-02 workbook](../../PB02/01-Requirements/PB02-Sample-Data.xlsx) uses a test clock of noon on 12 December in Colombo. At that point 9 suggestions have 16.00 known hours and 3 unknown durations. The following are expected outcomes from the [BA example](BA/02-Sample-Data.md) using the proposed defaults.

| Case | Employee action | Counted change | Recorded hours |
| --- | --- | ---: | ---: |
| Q01 | Open the fresh draft | 0.00 | 0.00 |
| Q02 | Confirm Monday’s MT01 stand-up | +0.50 | 0.50 |
| Q03 | Edit Monday’s JT01 from 3.00 to 2.50 and confirm under D1 | +2.50 | 3.00 |
| Q04 | Reject Monday’s JT02, which has no worklog | 0.00 | 3.00 |
| Q05 | Add 1.25 hours for Portal on Tuesday 8 December | +1.25 | **4.25** |
| Q05, Q14 | Sign out, sign in, reload the same week twice | 0.00 | **4.25** |

Friday’s JT01 stays Unconfirmed at 1.50. If D3 permits reopening, Q17 removes Monday’s 2.50 contribution to give 1.75. Confirming it again at 2.00 gives 3.75. Separately, Q06 needs a second permitted project before QA can know which choice to use. Do not reset the shared database to match these examples.

## Business decisions

Warun is the business analyst (BA) named in the pack. Sanjay and Nusaiba are the named reviewers. The table records the proposed defaults and the result for each. On 2 January 2027 Warun decided D2 and, for returned weeks, D3. Warun also accepted the Draft-week part of D3 and D4 as built, and the PB-03 requirements for the MVP.

| ID | Question and proposed default | What depends on it | Decision / reviewer / date |
| --- | --- | --- | --- |
| D1 | Does saving an edit confirm it? The draft proposes **Save and confirm**. Cancel does nothing. If saving and confirming are separate, define the saved but unconfirmed state and how it survives refresh. | R02–R03 · Q03, Q06, Q16 | The PB-03 requirements were accepted for the MVP on 2 January 2027, with no separate decision / Warun (BA) / 2 January 2027 |
| D2 | Which hours are valid? Proposed range is greater than 0 up to 24 per entry, at most two decimal places and at most 24 recorded hours per day. Warn above schedule. Never pad time. | R01, R05–R07 · Q07, Q08, Q18 | **Decided:** at most 24 recorded hours a day and 168 a week. Extra hours above the schedule give a warning / Warun (BA) / 2 January 2027 |
| D3 | Can an employee reopen a decision? Proposed only while Draft. Remove the previous contribution before counting a replacement. | R04, R07–R08 · Q14, Q17 | **Decided:** returned weeks can be corrected (decision 3). No reopening of Draft weeks is accepted for the MVP as built / Warun (BA) / 2 January 2027 |
| D4 | What is the same work? Proposed one effect per save, separate intentional manual entries may share date and project, and a repeated Jira ID on a different date is distinct. | R05, R09 · Q03, Q05, Q10, Q14 | **Accepted for the MVP as built** / Warun (BA) / 2 January 2027 |
| D5 | How will a draft reach manager review? The proposed PB-03 scope ends at saving a draft. Name the submission owner and define readiness and locking before PB-04. | R10 · Q12, Q13. Add submission cases if included. | The PB-03 requirements were accepted for the MVP on 2 January 2027, with no separate decision / Warun (BA) / 2 January 2027 |

### Other answers needed for testable rules

- **Projects.** Who supplies employee project assignments? Which second project may E01 choose for Q06? Can a project that is no longer assigned be kept? The existing source names alone do not establish permission.
- **Older hours.** TS04 already holds 2.00 hours without daily entries in the database. How should these hours affect daily limits or work that also appears as a suggestion? Preserve the total and avoid guessing a date.
- **Dates and capacity.** Are future days within the week, weekends and days without a schedule allowed for manual work? Which warnings refer to suggested time, recorded time or both? Confirm how to handle missing worklogs and overlaps in light of the outstanding [PB-02 proposals](../../PB02/01-Requirements/Requirements.md).
- **Corrections.** May employees change or remove a manual entry later? Must a history of every change, rejection reason or previous value be kept? D3 alone does not define these details.

Record the agreed answer, reviewer, date and affected cases for each decision. Revise the examples and QA expectations together. The [technical analysis](../../audits/PB03/Archive/Stage-01-Technical-Analysis.md) explains the storage gaps. The [implementation plan](../../audits/PB03/Archive/Stage-01-Implementation-Plan.md) separates future work by stage.
