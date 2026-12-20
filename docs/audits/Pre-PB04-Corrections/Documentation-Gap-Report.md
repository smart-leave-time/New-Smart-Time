# Requirement and documentation gap report

**Smart Time and Leave Assistance** · Pre-PB04 corrections · 17 December 2026 · `main` at `1fe2e22` with uncommitted corrections

[Corrections](Defect-Correction-Report.md) · [Regression tests](Regression-Test-Report.md) · [Defect register](Updated-Defect-Register.xlsx) · [Manual retest](Manual-Retest-Checklist.xlsx) · [PB04 readiness](PB04-Readiness-Reassessment.md) · [Study guide](Correction-Study-Guide.md) · [Audit gaps G01–G09](../Pre-PB04-Audit/Defect-Register.xlsx)

> **Purpose.** This report sorts every open finding into the seven requested categories. It compares the audit's gaps G01–G09 and the updated backlog workbook `Smart-Time-and-Leave-Backlog-PB11-PB12.xlsx` with what the corrected code does today.
>
> **What was not done.** No new business rule was implemented. Nothing from PB04, PB05, PB12 or leave was built, and no existing document was changed. Jira was not opened in this task. The brief identifies PB-11 as MPMT-56 and PB-12 as MPMT-57, both in Sprint 1.

## 1. Summary by category

| # | Category | Items | Blocks PB04? |
| --- | --- | --- | --- |
| 1 | Existing confirmed defects | D01–D05, N01 and N03 corrected. N02 open (cosmetic). | No longer. D01 was the blocker. |
| 2 | Missing approved requirements | G01 leave data in PB-01. PB-11 client, estimated hours, project type and environment reference. | No: not part of the time-submission path |
| 3 | Business analyst decisions | 13 decisions (BA-01 to BA-13) | BA-09 and BA-11 should be settled before PB04 acceptance |
| 4 | Future PB04 (MPMT-10) | Submission rules (G05), check the total at submission (G09), submitter and time, atomic lock | It is PB04 |
| 5 | Future PB05 (MPMT-11) | Approve or return with a reason, Needs correction, resend, approved totals, legacy "rejected" state | No |
| 6 | Future PB12 (MPMT-57) | Activity collection and project progress | No |
| 7 | Production deployment | G04 settings, SQLite triggers, Unicode name index, static files, monitoring | Before any real use, not before PB04 development |
| — | Optional improvements | G06 real devices, other browsers and assistive technology. N02. Admin list query count. | No |

## 2. Category 1 · Existing confirmed defects

| ID | Finding | Status | Evidence |
| --- | --- | --- | --- |
| D01 | Admin could edit calculated totals, owner, week and status | Corrected: timesheet admin is view-only, the breakdown is shown and `check_records` added | I48, I49, I27–I29, D01-UI |
| D02 | A reused generated reference caused HTTP 500 | Corrected: limited retry and a clear message | I30, I31, T226 |
| D03 | Accented case variants were accepted as different project names | Corrected in the application (form, model, Jira import) | B10, B10-UI |
| D04 | A completed project invited writes | Corrected wording | B09, B09-UI |
| D05 | The capacity warning was outside the visible screen | Corrected: feedback shown inside its section, with the amount over capacity | B07-1366, B07-375 |
| N01 | Employee name and ID ran together in the Team table | Corrected (CSS) | B07 screenshots |
| N02 | "33.00 h of 28.00 h" wraps over four lines on 375 px team cards | **Open**, cosmetic, LOW | `Evidence/d05-after-375.png` |
| N03 | Admin owner or week change on a draft with manual work caused HTTP 500 | Corrected by D01 (now 403) | Baseline test run |

## 3. Category 2 · Missing approved requirements

These appear in the approved Sprint 1 backlog but do not exist in the code. They were **not** implemented here because the brief forbids new business rules and leave features.

| ID | Backlog source | Missing | Note |
| --- | --- | --- | --- |
| G01 | PB-01 (MPMT-6, MPMT-7), Sprint 1, High | Employee type, leave balance, leave rules per type, public holidays; employees seeing their own leave balance and requests; managers seeing team requests | The sample values exist only in `docs/PB02/01-Requirements/PB02-Sample-Data.xlsx`: balances 8, 3 and 5, rules R01–R04 and two holidays. No HR admin screen is required. The BA must confirm the values and the phase. |
| PB11-F1 | PB-11, project setup | **Client** field | Not in the local `docs/PB11/01-Requirements/Requirements.md` (AC1) |
| PB11-F2 | PB-11, project setup | **Estimated hours** field | Not in local AC1 |
| PB11-F3 | PB-11, project setup | Project **type** field | The allowed values are not defined anywhere |
| PB11-F4 | PB-11, work environments | Environment **reference** (for example `ABC/Ecommerce-Web` or `ECOM`) | The code has *type*, *name* and *link*. The BA can decide whether *name* serves as the reference (BA-12). |

Items PB11-F1 to F4 depend on BA-13 (which document governs PB-11). If the updated workbook governs, they are missing requirements. If `docs/PB11/01-Requirements/Requirements.md` governs, they are backlog changes that still need approval.

## 4. Category 3 · Business analyst decisions

| ID | Decision needed | What the code does now (verified) | Source |
| --- | --- | --- | --- |
| BA-01 | Which project names can an employee choose for manual work if their Calendar or Jira feed has none? | Choices come only from the employee's own feed project names. An assigned employee with no feed data has no choice. | G02, I47, `portal/forms.py` |
| BA-02 | Can inactive team members be assigned tasks? Should completed projects show links to active members? Who may delete project records? | The assignee list includes inactive members, whose tasks are then invisible to them. Inactive membership hides the project (checked in Chrome). Deletion happens outside the manager portal. | G03, I37, I45 |
| BA-03 | Confirm the PB02 rules for blank logs, overlapping meetings and daily capacity | Implemented as described in the PB02 proposals and tested. Green tests are not approval. | G08, I09–I14 |
| BA-04 | Project ID: entered by the manager (backlog) or generated (current)? | Generated `PR001`, `PR002`, … unique | PB-11 vs local AC1 |
| BA-05 | Duplicate assignment: refuse it (backlog) or update role and hours (local AC3, current)? | Saving the same employee again updates role and hours | PB-11 vs local AC3 |
| BA-06 | End date: required (backlog says "start and end date") or optional (local AC1, current)? | Optional. It cannot be before the start date. | PB-11 vs local AC1 |
| BA-07 | Capacity basis: the hours on this project only, or the total across projects? | The total of active assignments on every project that is not Completed (Planned, Active, On hold). The warning text says "across active projects". | PB-11 vs local AC8 |
| BA-08 | Should `Cafe` and `Café` count as the same name? | No: accents count, and case is ignored for all letters (D03) | D03 |
| BA-09 | Who may correct a weekly total that does not match its entries, and how is the correction recorded? | No correction route. Admin is view-only, and `check_records` and the employee page report a difference. | D01 limitation |
| BA-10 | When an employee's manager changes, should their *pending* sheets move to the new manager? | They move, because visibility follows the current manager | D01 limitation, PB05 |
| BA-11 | Correction policy for stored zero hours and the review record | Forms require positive hours, but storage accepts 0. A reviewed suggestion is not a full audit trail. | G09, I51, T119 |
| BA-12 | Is the environment *name* acceptable as the backlog's *reference*? | Fields: type (Jira, GitHub, Calendar, Test runner, Other), name, link | PB-11 |
| BA-13 | Which document governs PB-11 acceptance? | Several disagree: the updated workbook, `docs/PB11/01-Requirements/Requirements.md` (16 Dec), the untracked `docs/PB011` package (56 files) and `PB-11-Manual-Test-Cases-Sprint-1.xlsx` | G07 |

## 5. Category 4 · Future PB04 (MPMT-10)

PB04 work, listed so it is not mistaken for something this task missed:

- **Entry criteria (G05).** Decide how to treat unresolved suggestions, unknown hours, warnings, zero-hour weeks, prior opening hours and totals that do not match. Agree examples with the BA first.
- **Check the total at submission (G09).** Recalculate it with `hours_breakdown()` inside the submit transaction, and refuse when `matches` is false. This correction already gives one shared calculation and a read-only admin.
- **Change the status once, atomically.** Move draft to Pending review with a conditional update, safe against two tabs, duplicate submits and competing saves.
- **Record the submission.** Store the submitting user and the time. Decide the minimum history.
- **Keep the lock everywhere.** The locked week must hold through the UI, direct POST, reload, suggestion regeneration and admin. Admin is now view-only, which helps.

## 6. Category 5 · Future PB05 (MPMT-11)

- **Review and return.** The manager approves, or returns with a required reason. A returned sheet shows Needs correction and the reason. The employee corrects the same sheet and resends it. Approved hours count towards approved totals.
- **Legacy state.** Decide whether the existing *rejected* state maps to Needs correction or needs a separate state. Keep old records.
- **Related decisions.** BA-09 (exceptional corrections) and BA-10 (manager change) also affect review routing.

## 7. Category 6 · Future PB12 (MPMT-57)

**What PB12 asks for:**

- Read commits, Jira worklogs, meetings and test runs from each environment's sample data. Link each to the right employee and project, and never add the same activity twice.
- For each project, show the assigned employees, tasks by status, completion %, commits, test results and recent activity per employee.
- Show only project activity. Draft timesheets stay private until submitted.

**What already exists that PB12 can build on:**

- Work environments: Jira, GitHub, Calendar and Test runner.
- Task counts by status on the project page.
- The current privacy of drafts: Chrome check E01-MGR shows M01 cannot see E01's draft.

There is no commit or test-run sample data and no progress view. Nothing was built.

## 8. Category 7 · Production deployment

| Item | Detail |
| --- | --- |
| G04 settings | `check --deploy` gives 7 warnings: HSTS (W004), SSL redirect (W008), weak or development `SECRET_KEY` (W009), insecure session and CSRF cookies (W012, W016), `DEBUG = True` (W018) and empty `ALLOWED_HOSTS` (W020). Separate and rotate the secret, turn off debug, set the hosts and verify HTTPS before any external use. |
| Database integrity triggers | Migrations 0002, 0004, 0005 and 0006 use SQLite triggers. Another database engine would need equivalent triggers or constraints. |
| Project name uniqueness | The database constraint is ASCII-only (D03 limitation). A production database could enforce the Unicode rule itself, for example with a unique index on a normalised, case-folded key. |
| SQLite under load | Load Week and saves retry briefly when the database is busy. Choose a production database that suits multiple users. |
| Static files | With `DEBUG` off, collect static files and serve them from the web server. |
| Operations | Run `python manage.py check_records` before go-live and on a schedule. Limit admin access. Monitor server errors. |

## 9. Optional improvements

- **G06 browser coverage.** Repeat the browser checks on a real phone, in Firefox or Safari, and with a screen reader and keyboard only.
- **N02.** Tidy the "All active projects" cell on narrow cards.
- **Admin list speed.** It runs two small queries per row. Use an annotation if the number of sheets grows.

## 10. Stage 07 topic review

| Topic | Verified behaviour now | Gap or decision |
| --- | --- | --- |
| PB01 profile and leave data | Accounts, profiles, reporting lines and daily schedules work (57 tests) | G01 missing requirement. BA to confirm the values and phase. |
| PB02 overlap and capacity rules | Overlap, blank and capacity behaviour tested (67 tests) | BA-03: rules still proposals |
| PB03 manual project selection | Choices come from the employee's own feeds (I25 Internal, Portal) | BA-01 fallback for employees without feeds |
| PB11 assignment and task visibility | An employee sees only active assignments and their own tasks (Chrome PB11-EMP) | BA-02 inactive assignees, BA-05 duplicates, BA-07 capacity basis |
| Inactive membership | Marking E01 inactive removes Café from E01's list (Chrome PB11-INACTIVE) | BA-02: the task assignee list still offers inactive members |
| Recorded-hours validation | Every write recalculates the total. Admin is view-only. `check_records` reports differences. | G09 / BA-11. PB04 must check the total again at submission. |
| Documentation inconsistencies | See section 12 | BA-13 baseline |

## 11. PB-11 backlog compared with the implementation

| Backlog criterion (updated workbook) | Implementation | Result |
| --- | --- | --- |
| Manager enters the project ID, and it is unique | Generated `PR###`, unique | Differs: BA-04 |
| Name | Required, unique ignoring case, including accented capitals (D03) | Met |
| Client | Not present | Missing: PB11-F1 |
| Start and end date, end not before start | Start required, end optional, order checked | Partly: BA-06 |
| Estimated hours | Not present | Missing: PB11-F2 |
| Type | Not present | Missing: PB11-F3 |
| Status Planned, Active, On hold, Completed | Present, and Completed is read-only | Met |
| Environment with platform, reference and link; project members can open the links | Type, name and link. Links open in a new tab for assigned employees. | Partly: PB11-F4 / BA-12 |
| Assign employees with a role and planned weekly hours | Present: direct reports only, 0.00–168.00 hours | Met |
| A duplicate assignment is refused | Updates the existing assignment | Differs: BA-05 |
| A warning when planned hours exceed weekly hours | Warning on the total across projects that are not Completed, shown inside Team (D05) | Met, but the basis needs confirming (BA-07) |
| Tasks linked from sample Jira data | Load Jira tasks: 7 tasks loaded, then none on reload | Met |
| The employee sees only their assigned projects and tasks | Active assignments and own tasks only | Met |

## 12. Documentation inconsistencies

No document outside this folder was changed. The audit package in `docs/Pre-PB04-Audit` is preserved unchanged. The updates below are recommended once the owners approve them.

| Document | Statement | Now | Recommended update |
| --- | --- | --- | --- |
| `Complete-Project-Analysis.md` line 388 | The timesheet admin "exposes existing editable fields such as owner, week, total and status" | View-only (D01) | Describe the view-only admin and `check_records` |
| `docs/PB01/03-Development/Implementation-Notes.md` line 12 | "Authorized administrators can edit existing sheets." | View-only | Same as above |
| `docs/audits/PB03/Archive/Stage-01-Technical-Analysis.md` line 138 and `docs/PB03/05-Study-Materials/Markdown/Stage-02-Database-Guide.md` line 1618 | Staff can change `total_hours`, and the team must decide how to keep it consistent | The technical risk is removed. The correction route is still open (BA-09). | Add a note pointing to D01 |
| `docs/PB11/01-Requirements/Requirements.md` AC1, line 19 | "Names are unique ignoring case." | Case is ignored for all letters, and accents count | State the accent rule after BA-08 |
| `docs/PB11/01-Requirements/Requirements.md` AC3, line 21 | "Saving the same employee again updates the role and hours." | As stated | Conflicts with the backlog: settle BA-05 |
| `docs/PB11/01-Requirements/Requirements.md` AC8, line 26 | Planned hours on active assignments of projects that are not completed | As stated. The warning text says "across active projects". | Align the wording after BA-07 |
| `docs/PB11/01-Requirements/Requirements.md` AC10, line 28 | Jira `project_name` matches the project name, ignoring case | Same rule as AC1, which also ignores surrounding spaces | Mention the shared rule |
| PB011 proposed AC15 (feedback visible, no unavailable actions suggested) | Failed in the audit | Now met (D04, D05) | The BA may adopt it as approved |
| `docs/README.md` | Centred on PB01–PB03 (audit finding) | Unchanged | Link PB11, the audit and this corrections folder. Mention `check_records`. |
| `docs/PB011` (untracked) vs `docs/PB11` (merged) | Two PB11 packages | Unchanged | Choose one baseline (BA-13) |
| `PB-11-Manual-Test-Cases-Sprint-1.xlsx` (external) | Typed IDs, required end date, client, budget, refusing duplicates, End action | Conflicts with the code | Mark which cases apply after BA-04 to BA-06 |
