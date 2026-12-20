# Documentation consistency and scope decisions

**Smart Time and Leave Assistance** · Independent audit · 17 December 2026 · `main` at `1fe2e22`

[Master report](Master-Audit-Report.md) · [Evidence workbook](Requirements-Traceability-Matrix.xlsx) · [Defects and decisions](Defect-Register.xlsx) · [Manual checks](Manual-Testing-Checklist.xlsx)

**Result — material conflicts remain.** I used the current request to define the PB04 and PB05 boundary. I compared the merged product backlog and the accessible Jira stories with dated local instructions, then verified what the running application does. A development report, proposed diagram or passing test alone cannot establish approval.

## Evidence hierarchy and limits

- **Business context.** In the sibling `Surge Global Project/Backlog and Project plan` directory, `Surge Global Project Scenarios.pdf`, scenario 03 on page 2, and `finalized project plan.docx` describe the IT firm's reliance on recalled hours, team availability and planning. The wider scenario includes planned versus actual work. `Smart-Time-and-Leave-Merged-Backlog.xlsx`, Product backlog rows 2–6, sets PB01–05 in Sprint 1 at high priority. PB06–10 belong to Sprint 2. Do not turn wider reporting goals into current time-entry criteria.
- **Sprint evidence.** The connected Jira stories below supplied the operational sprint scope. MPMT-6 through 9 were in Review/ Testing. Developer completion updates on 16 December are evidence of handover. Formal acceptance remains unverified. MPMT-10 and 11 were To Do. The accessible sprint and merged product sheet did not supply a PB11 approval record. This finding is limited to those sources.
- **Local evidence.** The pre-audit docs inventory covered 184 files, including 81 Markdown, 56 PDF, 16 Excel, five draw.io and two Word files. Review included text and tables, diagram content, sample data, planning, QA and developer reports. Packaged duplicates and screenshot inventories were supporting material. Prior screenshots are historical examples. Current browser observations are B01–B32. The `docs/PB011` package already existed as 56 untracked files and remains separate from merged `docs/PB11`.
- **Traceability.** The Requirements tab links 60 individual checks to paths, source lines and evidence IDs. S01–S06 describe the inputs. The Django tests, Independent, Chrome and Schema tabs preserve comparisons. A PASS on a proposed rule means the stated behaviour was observed. It does not indicate stakeholder approval. Where older and newer statements conflict the matrix records both the decision and the measured behaviour separately.

## Sprint to implementation comparison

| Source | Scope in that source | Finding and recommended disposition |
| --- | --- | --- |
| [MPMT-6](https://surge-global-team.atlassian.net/browse/MPMT-6) | PB01 Centralized system, sign in and view permitted records | Employee and direct-report time boundaries work. Personal leave balances and employee or team request visibility are absent. Agree the timing of visibility separately from the later request workflow. |
| [MPMT-7](https://surge-global-team.atlassian.net/browse/MPMT-7) | PB01 Employee profiles and leave rules | Accounts, reporting lines and daily schedules exist. Employee type, balance, type rules and public holidays do not. Track the missing seed and storage scope or record an explicit change. No HR administration screen is required. |
| [MPMT-8](https://surge-global-team.atlassian.net/browse/MPMT-8) | PB02 Suggest weekly entries from sample meetings and tasks | All three local backlog criteria have working examples. The split between positive logs, active days with no known time and inactive days matches the example. Resolve D02 and confirm provisional rules. |
| [MPMT-9](https://surge-global-team.atlassian.net/browse/MPMT-9) | PB03 Review suggestions and record manual hours | Decisions and additions worked for the supplied employee. The legacy opening amount is preserved. D01 permits divergence. Clarify manual project choices without feed history. |
| [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) | PB04 Submit and lock a weekly timesheet | Employee submission changes the week to Pending review, prevents edits and makes it visible to the correct manager. Decide unresolved time and warning treatment. |
| [MPMT-11](https://surge-global-team.atlassian.net/browse/MPMT-11) | PB05 Return, correct, resend and approve a timesheet | A reason is required on return. Needs correction permits same-sheet edits and resending. Approval controls approved hours. The existing rejected state does not establish this workflow. |
| [PB11 working requirements](../../PB11/01-Requirements/Requirements.md) | PB011 / PB11 Project setup, work environments and assignment | This is a distinct feature. The working scope supports project planning and access. No live connectors, mandatory assignment-based timesheets, project deletion or reopening. Confirm the story ID and baseline before claiming acceptance. |

## PB01

[Local AC-01 to AC-07](../../PB01/01-Requirements/Requirements.md), the access, use case, activity and sequence documents under `docs/PB01/Planning` and `Stage-07-Review/Traceability.md` describe the verified sign-in, view, denial, persistence and sign-out flow. The team dashboard specifically filters pending sheets. The stored user to profile links and manager relationship implement that route. I02–I06, I16–I17 and B11/B23/B31 confirm representative server and browser outcomes. The extended back-button check across engines remains unverified.

The local interpretation defers leave, in conflict with both Jira cards and the merged backlog. The [sample workbook](../../PB02/01-Requirements/PB02-Sample-Data.xlsx) has example employee types, balances of 8, 3 and 5 for E01–E03, rules R01–R04 and two demonstration holidays. Their approval and applicability require confirmation. `portal/management/commands/load_pb02_data.py` lines 16–56 reads the local time and schedule samples. There are no corresponding leave tables, dashboard values or request routes. These are missing requirements under the broader baseline, independent of the PB04 time calculation.

## PB02

[Requirements](../../PB02/01-Requirements/Requirements.md) AC-01 to AC-03, `Planning/PB02-UI-Wireframe.pdf` and `Planning/PB02-UML.pdf` establish an employee selecting a week, seeing grouped sample suggestions and their origins, and returning to the same sheet. The weekly preview is read-only. Load Week creates or refreshes a draft by POST. A foreign role is refused. No new recorded work was created by loading. PB03 now separates reviewed rows and remaining known suggestions in the same screen.

The [business rules](../../PB02/01-Requirements/PB02-Business-Rules.pdf) are proposals awaiting review. I09–I14 compare 15 expected rows at the sample cutoff. On the later date, MT07 and JT10 also qualify. This accounts for 9 versus 11 suggestions on E01. Logged time can qualify even without other activity. Unknown time stays blank. Calendar duration is labelled Estimated. There is no Jira remaining-estimate field or sample from which to test a separate estimate calculation. Confirm any future rule with an explicit example. The [developer test report](../../PB02/04-Testing/Reports/Stage-06-Developer-Test-Report.md) identified an identifier risk. I30 reproduces it on the merged build.

## PB03

The opening instructions in [Requirements](../../PB03/01-Requirements/Requirements.md) dated 15 December take priority over the preserved [BA draft](../../PB03/01-Requirements/BA/01-Requirements-and-Rules.md), its wireframe and diagrams. Compare [QA rules](../../PB03/04-Testing/QA-Handover/Business-Rules.md), the developer traceability, validation and access tables, stage reports and manual workbook. Old P01–P56 and 29 regression scenarios are historical coverage plans, separate from the 54 executable tests assigned to PB03 here.

| Decision | Current interpretation and verification |
| --- | --- |
| D1 and D3, including Q17 | Editing opens a form. Save and confirm is explicit. Cancel leaves values intact. Reviewed suggestions cannot be reopened by the employee. Rejection changes only that suggestion. T123, I19, B17–B19. |
| R03 and Q06 | The signed-in employee’s Calendar and Jira names supply choices. Portal and Internal appeared. MT02 changed to Internal with its Portal source intact. An assigned employee with no feeds had no selectable name. I25, I47, B17. |
| D2 and Q08 | Employee forms require positive amounts to two decimal places and the 168 h weekly maximum. No approved new daily or single-entry 24 h cap. Source-row limits are separate. Storage still accepts zero. I22–I24, I51, T119. |
| D4 | A retry of one save reuses its UUID. Separate deliberate entries can match in value. A reused key with altered values is refused. I19, I22, T139–T140, T228–T229. |
| D5 | Submission policy remains open. The older statement assigning approval to PB04 and reporting to PB05 conflicts with MPMT-10/11 and the current request. Use the current split. |

The phrase “only confirmed and manual hours” describes new work. Migration 0005 preserves pre-existing totals as an undated opening balance. Verify that exception explicitly for old sheets. The shared E01 week of 7 December held 5.00 confirmed plus 7.25 manual, or 12.25. The earlier Jira example of 10.25 is a different snapshot. The independent fresh week ended at 4.25. The fresh dashboard also displayed 12.25, but that figure combined three sheets. None of these snapshots was used to overwrite another.

## PB011 / PB11

The [original criteria](../../PB11/01-Requirements/Requirements.md) dated 16 December define AC1–AC13. The [PB011 requirements](../PB11/Archive/2026-12-17/01-Business-Analyst/Requirements.md), [stories](../PB11/Archive/2026-12-17/01-Business-Analyst/User-Stories-and-Acceptance-Criteria.md), [rules](../PB11/Archive/2026-12-17/01-Business-Analyst/Business-Rules.md), access tables, use-case, sequence, activity, wireframes, developer design and QA and Scrum workbooks expand this record. The number on FR, BR and AC corresponds for 01–13. US-01 covers the manager, US-02 the employee, US-03 the demo operator. AC14–16 correspond to NFR01–03 and BR14–16 and remain proposals.

| Criteria | Expected workflow or exception | Observed implementation | Checks | Result |
| --- | --- | --- | --- | --- |
| US-01 / AC1 | Generated code, unique case-insensitive name, valid lifecycle and dates. | PR005 generated. ASCII duplicate, malformed status, long name and reversed dates refused. Accented pair saved separately. | I41 I42 I50 B04 B10 D03 | PARTIALLY IMPLEMENTED |
| AC1 name | Reject two names differing only by case. | Café and CAFÉ stored under PR006 and PR007 in the browser run. | T176 B10 D03 | FAIL |
| AC2 | Named HTTP(S) links of permitted type. Unique type/name per project. | Link saved, duplicate and ftp rejected. Special characters escaped in the output. | T174 T199 I40 B05 | PASS |
| AC3 | Direct reports only. One row, role, active flag and 0.00–168.00 with two decimals. | E03 and invalid values rejected. E02 updates reused one row, including deactivation. | T172 T183 I33 I34 I35 | PASS |
| AC4 | Unique key per project, title, source, status and optional team member. | Manual JT01 stayed intact and outsiders failed. Inactive assignee accepted, eligibility decision outstanding. | T178 T199 I37 I38 I39 | PASS |
| AC5 | Only owned records with dates, active team and task count. | M01 saw PR001, PR002 and PR004. Aggregation tests verified distinct counts. | T165 T206 B03 | PASS |
| AC6 | Owner and code fixed. Retain invalid input. Correct edits persist. | PR005 edited. Model rejected changed owner and ID. Invalid edits preserved data. | T202 T203 T205 I41 I43 B04 B05 | PASS |
| AC7 | Show environment, team and task controls with separate errors. | All three submissions worked. Invalid item form reopened with no save. | T201 T204 B05 I33 | PASS |
| AC8 | Sum active assignments on non-completed projects. Warn without blocking when over or unknown. | 24 + 8 gave 32 against 28. At 28 no warning. Missing schedule saved with warning. Badge visible. See D05 for placement. | T167 T168 I34 I35 I36 B07 | PASS |
| AC9 | Keep history, hide forms, reject edit, add and load at UI and database. | All five tested writes refused and child updates blocked. Deletion is outside manager scope. See D04. | T170 T171 T188 I44 I45 B09 | PASS |
| AC10 | Case-insensitive name match, latest title, infer work, skip existing keys, only team assignees. | Seven distinct rows then none. Manual JT01 kept. JT05 To do, six others In progress on clean import. | T192 T194 T198 I39 B06 | PASS |
| US-02 / AC11 | Active membership, role, hours, environment links and own tasks only. | E01 saw assigned PR005 and AU1. Inactive PR001 disappeared for E02. Unassigned and colleagues’ tasks filtered. | T189 T190 T191 I35 B12 | PASS |
| AC12 | Role and owner checks on reads and writes. Unknown and foreign project indistinguishable. | Foreign, wrong-role and unknown 403. Anonymous redirect. GET write rejected. | T159 T161 T162 I16 I32 | PASS |
| US-03 / AC13 | Repeatable four projects, four assignments and eight environments. | First creation 16 feature records. Second creation zero. Existing manager edits preserved. | T180 T181 T182 I01 B03 | PASS |
| Proposed AC14 | Require POST and CSRF for section saves and imports. | Strict client rejected tokenless request. Wrong method 405. | T162 I16 I32 | PASS |
| Proposed AC15 | Feedback visible after save and no unavailable actions suggested. | Empty completed page invited writes. Capacity message was above the viewport. | B07 B09 D04 D05 | FAIL |
| Proposed AC16 | Project plans must not change recorded time or earlier permissions. | Project activity did not alter a 4.50 test sheet. Assigned AU1 never became an automatic entry. | I46 B12 B14 I09 I19 | PASS |

The case-insensitive name rule fails for the accented pair. Overload is advisory and still saves. AC8's warning exists but can land above the viewport, so proposed feedback quality fails. Completion prevents five manager operations. Archived members can still be selected for a task because the assignment row still exists. The employee view filters inactive assignments, so the task can be invisible. Active membership on a completed project can still display links. No policy establishes broader deletion prevention. Confirm eligibility and retention before changing behaviour.

The separate `PB-11-Manual-Test-Cases-Sprint-1.xlsx` has 26 earlier cases. It expects typed IDs, mandatory end dates, client, budget or billing fields, refusal of duplicate assignments, an End action and task reassignment. The working design uses generated IDs, optional end dates, assignment updates and an active flag. PR004 starts with E01. The older case uses E02. Retain both versions and identify which will govern acceptance. The original guide's 27-file description differs from the 28-file Git change. See the earlier [consistency review](../PB11/Archive/2026-12-17/Documentation-Consistency-Report.pdf).

## Data definitions and diagrams

| Baseline | Comparison with the integrated build |
| --- | --- |
| PB01 Stage-07 dictionary | Historical 3 portal tables and 15 columns. One account maps to at most one profile role. One manager can have many employees and one employee many weekly sheets. User and manager are different relationships. Later opening hours and entry records extend this baseline. |
| PB02 UML, workbook and migration 0003/0004 | Employee owns the calendar, daily Jira rows and weekday schedule. Suggestions reference the sheet and carry type, source ID and date. Trigger checks relate them to the actual employee source. A drawing of a source association must not be read as two ordinary foreign key columns. |
| PB03 developer data dictionary and planning diagrams | Historical 8 portal tables and 56 columns after 0005. The reference and date distinguish JT01 across days. Manual UUID is unique per sheet. No dated row is invented for opening work. The confirmed final project and time are separate fields from the suggestion. |
| PB11 developer dictionary and PB011 ER diagram | Migration 0006 adds four tables and 30 columns. A manager owns many projects. Project and employee are many-to-many through unique assignments. A project has many links and tasks. An assignee is optional. The project name is a text match for Jira. No project FK exists on timesheet work. |
| Read-only snapshot | All 12 portal tables, 86 columns and FK targets agree with the integrated models. The Schema tab inventories them. No employee type, leave data, submission actor, submission timestamp, return reason, review history or snapshot entity. The last group concerns future design. |

### Document maintenance priorities

1. Record the PB01 staging decision and PB011 scope source in the sprint backlog. Mark conflicting manual cases as superseded only after review.
2. Update the roadmap references in `Complete-Project-Analysis.md` and PB03 when authorised. `docs/README.md` still centres on PB01–03. Link the merged PB11 baseline with the separate draft package and note version-specific dictionary counts.
3. Retain separate fixture dates, example starting totals and test layers. Confirm PB02 proposals and PB03 D5 with example inputs. Keep the existing reports as historical evidence.

No previous documents, Jira items, project files or examples were changed by this audit.
