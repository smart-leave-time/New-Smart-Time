# Pre-PB04 audit report

**Smart Time and Leave Assistance** · Before PB04   /   PB01, PB02, PB03 and PB011

Technical audit / Independent verification · v1.0 · 17 December 2026 · Independent audit   /   No team sign-off

> **CORRECTIONS REQUIRED BEFORE PB04**
The employee workflow saved exactly 4.25 hours. An authorised admin could still change a pending 6.00-hour total to 7.00 without adding work. The manager saw 7.00. Correct this before relying on the amount a future submission will lock.

**Integrated assessment   /   81.75 out of 100.** All four feature branches are present on main. The score reflects the tested MVP and its documentation. The decision depends on the integrity of recorded hours, regardless of the average.

| Area | Result | Basis for the decision |
| --- | --- | --- |
| PB01 | Partial · 71/100 | Login, ownership and team filters held. The wider Jira scope includes absent leave data. |
| PB02 | Core verified · 89/100 | All 15 sample rows matched. A forced ID collision caused a server error. |
| PB03 | Partial · 88/100 | Saved decisions, manual work and retries were correct. A privileged edit broke reconciliation. |
| PB011 | Partial · 79/100 | Manager setup and employee views worked. Accented name duplicates and two feedback issues remain. |
| Database integrity | Qualified | All 11 current sheets reconciled. Parent totals can diverge from their supporting records. |
| Cross-feature integration | Verified in scope | Shared accounts, activities, schedules and draft flow work. Project data stays separate from time entries. |
| Automated testing | 229 / 229 passed | Independent checks additionally found one failed comparison and six diagnostic observations. |
| Manual testing | Pending | 28 human cases supplied. Scripted Chrome checks found three issues in 32 observations. |
| Regression testing | Passed in suite | All four test groups ran together. Important admin and collision cases were outside the existing tests. |
| Documentation | Conflicts | PB01 leave scope, PB011 authority and the future PB04 and PB05 responsibilities require alignment. |
| PB04 readiness | Blocked | Correct D01, handle D02 and agree when a draft may be submitted. No submission work was started. |

### Reading the evidence

Of 60 traceability rows, 45 passed, four failed, four were partial, two were absent, two remained unverified and three recorded document conflicts. T identifies repository tests, I isolated checks and B Chrome observations. D refers to defects and G to scope gaps or decisions. D04 and D05 share a feedback criterion. Manual cases M01–M28 await a human tester. The report covers work through the saved draft.

[PDF with screenshots](Master-Audit-Report.pdf) · [Traceability matrix](Requirements-Traceability-Matrix.xlsx) · [Test report](Automated-Test-Report.md) · [Manual checklist](Manual-Testing-Checklist.xlsx) · [Defect register](Defect-Register.xlsx) · [Document review](Documentation-Consistency-Report.md) · [Readiness decision](PB04-Readiness-Report.md)

## 02   /   Evidence-based scoring

Each column scores a backlog item on the same 100-point scale. Marks represent an independent technical judgement for a second-year MVP. The overall score weights the four items equally. Proposed behaviour earns credit only for observed functionality. Unverified approval, future scope and unexecuted manual checks earned no marks.

| Dimension | Max | PB01 | PB02 | PB03 | PB011 |
| --- | --- | --- | --- | --- | --- |
| Requirements compliance | 15 | 8 | 14 | 14 | 12 |
| Business logic | 15 | 10 | 14 | 14 | 12 |
| Frontend | 10 | 8 | 9 | 9 | 7 |
| Backend | 10 | 8 | 8 | 8 | 8 |
| Database | 10 | 7 | 9 | 8 | 8 |
| Security | 10 | 8 | 9 | 9 | 9 |
| Testing | 10 | 8 | 9 | 9 | 8 |
| Documentation | 10 | 6 | 8 | 8 | 7 |
| Code quality | 5 | 4 | 4 | 4 | 4 |
| Academic suitability | 5 | 4 | 5 | 5 | 4 |
| **Total** | **100** | **71** | **89** | **88** | **79** |

### Why the scores differ

**PB01.** I02–I06 and B01–B02 establish working sign-in, privacy and navigation. The profile model and sample loader cover only part of MPMT-6/7. Missing leave rules and screens reduce requirements, logic, data and documentation marks. The admin write path and local settings limit backend and security assurance. The 57 tests are strong for timesheet access but leave the broader criteria open.

**PB02.** I08–I15 verify selection, source details, arithmetic and boundaries. B14 and B29 cover full and empty screens. The unique week constraint protected data while I30 exposed a backend failure. Employee filtering and 67 tests support high marks. Clock-dependent examples and unapproved business rules limit confidence in completeness.

**PB03.** I19–I25 and B15–B26 prove the saved total and original references. I17 and I27–I29 support write restrictions. Atomic service logic and 54 tests cover difficult cases, including repeat intent. I47–I49 limit project coverage and database trust. The documentation preserves an outdated story split.

**PB011.** The AC1 name exception, inactive assignment ambiguity and B07/B09 reduce logic, storage and UI marks. Ownership checks and 51 tests support the manager and employee paths. The project baseline lacks a confirmed sprint mapping. Its local documents and external cases disagree.

> Code quality reflects the shared permission queries, forms and domain services, with deductions for repeated retry handling, a large shared views module and SQLite-specific guard maintenance. Reproducible seed examples and explainable calculations support the academic scores.

## 03   /   Repository and integration evidence

**Branch**   main at 1fe2e228db1a3da2a6a9524ad5a2f02cb4c26ab6. The local origin/main reference matched this commit. The last merge was PR #5 on 17 December 2026 at 09:20:48 Colombo time. The configured fetch and push URL was https://github.com/smart-leave-time/New-Smart-Time.git. No remote refresh was performed.

| Feature branch | Tip | Merge into main | Difference to HEAD¹ |
| --- | --- | --- | --- |
| feature/pb01-centralized-system | 5d120ca | #1 97d33cc and #2 1faff71 | 46 files, +5857 / −28 |
| feature/pb02-timesheet-suggestions | 2253beb | #3 7cb4a2d | 35 files, +3546 / −46 |
| feature/pb03-timesheet-confirmation | f3c6e0d | #4 789deac | 23 files, +1999 / −11 |
| feature/pb11-project-setup | 6f1b73b | #5 1fe2e22 | No differences |

¹ Compared config, portal and requirements.txt. All four git merge-base --is-ancestor calls returned 0. Corresponding stored origin branches matched their local tips. No deleted application path or missing feature branch change was identified. A stash reference at 9382f33 is separate from the running tree.

### What was actually compared

~~~text
git status -sb
git branch -avv
git log --oneline --decorate -20
git log --all --oneline --graph -40
git diff --stat
git diff --cached --stat
git remote -v
git merge-base --is-ancestor <feature-ref> HEAD
git diff --shortstat <feature-ref> HEAD -- config portal requirements.txt
~~~

The initial tracked and staged diffs were empty. The existing 56 files under docs/PB011 were untracked. The audit adds only the eight files under docs/Pre-PB04-Audit. PB11 implementation is already merged independently of that documentation package.

### Implementation locations under portal/

| Item | Main code and migrations |
| --- | --- |
| PB01 | forms.py, permissions.py, views.py 36–121, admin.py, models.py 10–102, dashboard and detail templates, migrations 0001–0002. |
| PB02 | views.py 124–215, suggestions.py, forms.py 22–34, my_timesheet and suggestions templates, load_pb02_data, migrations 0003–0004. |
| PB03 | views.py 218–254, entries.py, forms.py 37–78, recorded_work and entry_form templates, migration 0005. PB02 summaries now separate reviewed work. |
| PB011 | views.py 287–466, projects.py, permissions.py 21–40, project templates and models.py 357–543, migration 0006. The PB03 storage test cleanup changed at test_pb03_data.py 309–312. |

All six portal migrations were applied. The Django model drift check was clean and pip reported no broken requirements. No branch, history, code or original document was changed.

## 04   /   PB01 access, sessions and security

> **Centralized system   /   Partial.** Local time-access criteria worked in the tested roles. The broader backlog also requires employee types, leave balances, rules, holidays and permitted leave views. Those capabilities are absent or incomplete.

### Path from sign-in to a permitted record

The root sign-in template posts to sign_in. SignInForm uses Django authentication, then checks the active profile. The session redirects to /employee/ or /manager/. Dashboard, summary and /timesheets/{id}/ use visible_timesheets before rendering. Wrong-role and unknown records are denied on the server. The sign-out form posts to /sign-out/.

| Verification | Observed evidence |
| --- | --- |
| Login and provisioning | I04, B01 and T001. Wrong, blank and inactive credentials produced the same error and no authenticated session. Demo accounts begin with unusable passwords. Provisioned accounts were used on isolated data. |
| Employees | I02–I03, I17. E01 initially saw TS01 and TS04. E02 could neither open TS01 nor post a manual entry or review E01’s suggestion. A row from another sheet was refused. |
| Managers | M01 saw pending TS01 and TS02. M02 saw TS03. Managers could not view a draft or another team’s record. After E01 saved, M01 still saw two pending sheets totalling 10.00. B32. |
| Sessions and Back | I05–I06. GET sign-out returned 405. POST ended the session. Private pages had no-store and anonymous detail redirected. B11, B23 and B31 settled at sign-in with no private content. Transient frames remain unverified. |
| CSRF and methods | All six tokenless requests in I16 returned 403, covering sign-in, sign-out, load, manual work, a decision and a project write. I32 denied a GET attempting a team write. |
| Presentation | I40 stored a label with special characters and verified escaped HTML. Ordinary links accepted HTTP(S). Invalid FTP and duplicate environment inputs returned forms with no additional rows. |

### Security boundary

Session, authentication, CSRF and clickjacking middleware are configured. Passwords use Django’s authentication system with the configured validators. The runtime search found ORM access and normal template escaping. Direct cursor execution was confined to migration helpers and tests in the reviewed paths. No sampled page exposed another team’s records or a password.

The separate deployment check raised seven warnings in local settings, including DEBUG, the development secret, allowed hosts, HTTPS, HSTS and cookies. Keep this build local. The test report identifies the checks and links to Django’s deployment guidance. No public deployment was tested.

> D01 affects authorised administration. A staff account without permission received 403. Giving a staff account change_timesheet was sufficient to store inconsistent hours. Portal employees and managers did not gain this permission.

## 05   /   PB02 automatic suggestions

> **Verified on sample data.** At noon on 12 December the expected E01 week had nine suggestions, 16.00 known hours, three missing amounts and 0.00 recorded. At the later browser date the counts changed as expected. A forced reference collision is the remaining reliability defect.

### Selection and generation

My Timesheet opens /employee/my-timesheet/. WeekSelectionForm validates a date and resolves the Monday in Asia/Colombo. GET previews the week. POST Load Week uses the employee and Monday to find or create one draft, refreshes eligible rows and redirects to the canonical date. A non-draft stays read-only. Invalid dates and preview requests did not add records. A manager received 403.

Using an independent read of the Expected worksheet, I09–I11 matched nine fields on each of nine E01 rows, three E02 rows and three E03 rows. I08 reused the sheet from 13 and 9 December. T225–T226 cover parallel generation and draft creation.

| Day | Independent calculation for E01 at the sample clock | Known h | Blank |
| --- | --- | --- | --- |
| Mon 7 | MT01 = 30 minutes / 60. JT01 = 3.00. Active JT02 lacks a log. | 3.50 | 1 |
| Tue 8 | MT02 and MT03 overlap. Both require hours. JT03 contributes 2.00. | 2.00 | 2 |
| Wed 9 | MT04 = 1.00. JT04 = 8.00. This is 1.00 over the 8.00 schedule. | 9.00 | 0 |
| Thu 10 | No qualifying work. No padding to the schedule. | 0.00 | 0 |
| Fri 11 | JT01 has a distinct daily record. Its 1.50 is still a suggestion. | 1.50 | 0 |
| Sat and Sun | MT07 had not finished and JT10 was in the future at the cutoff. | 0.00 | 0 |
| **Week** | **Suggested time remains outside the recorded total.** | **16.00** | **3** |

### Boundary results

Accepted, finished meetings use elapsed seconds divided by 3,600 and rounded half up to two decimals. Cancelled, declined, pending and future items were excluded. I15 rejected reversed times. Touching E03 meetings each yielded 1.00. E02’s Friday 5.00 exceeded 4.00 by 1.00.

Positive Jira logs qualify even without separate activity. An active day with no usable log asks for hours. Idle JT05 was excluded. No Jira estimate field or input was supplied. No remaining-estimate behaviour could be certified. The proposals for overlap, blank time and capacity need business confirmation.

The browser on 17 December included MT07 and JT10. B14 observed 11 rows, 17.00 known hours and four blanks. Refresh left employee decisions intact. I30 used the same generated candidate across different Mondays, which returned 500 on the second week. I31 recovered on a normal retry.

## 06   /   PB03 saved work and business workflow

> **E01   /   7–13 December 2026.** Both an isolated Django client and a real Chrome session independently reached the requested 4.25 hours. The retry check used the client. The browser also checked a new login and two more loads.

### End-to-end sequence

M01 signed in, created PR005, changed it to Active, added a Handbook link, assigned E01 as Tester for 2.00 h and created AU1. M01 imported Portal tasks from local Jira rows and signed out. E01 signed in, saw PR005, the link and AU1, opened My Timesheet and loaded the specified week. Calendar and Jira samples supplied the suggestions. Project planning alone contributed zero recorded time.

| Action on the fresh draft | Expected | Actual | Evidence |
| --- | --- | --- | --- |
| Load the selected week | 0.00 | 0.00 | I08, B15 |
| Confirm Monday MT01 at 0.50 | 0.50 | 0.50 | I19, B16 |
| Cancel editing, then change Monday JT01 from 3.00 to 2.50 and explicitly confirm | 3.00 | 3.00 | I19–I20, B17–B18 |
| Reject Monday JT02 with no known time | 3.00 | 3.00 | I19–I20, B19 |
| Add 1.25 Portal hours on Tuesday 8 December | 4.25 | 4.25 | I19, B21–B22 |
| Repeat the same save intent and reviewed decision | 4.25 | 4.25 | I19, one manual row |
| Sign out, sign in and reload | 4.25 | 4.25 | I19, B23–B26 |

Monday recorded 3.00 and Tuesday 1.25. Friday JT01 retained 1.50, unconfirmed with no final time. The Monday source stayed at 3.00 with final 2.50. Rejected JT02 contributed zero. The fresh dashboard’s 12.25 combines TS01 at 6.00, TS04 at 2.00 and this week at 4.25.

### Service checks and exceptions

Suggestion and manual forms post under the selected week reference. record_work authorises the employee. save_entry rechecks the owned draft and reconciles the stored amount. The signed source version, final project, positive hours, date and UUID are checked as applicable. The entry and recomputed total save atomically. The redirect rebuilds the weekly display. A stale or repeated decision cannot add hours.

I22 rejected 11 invalid inputs and replay variants. I23–I24 reached exactly 168.00 on another week, preserving its 2.00 opening amount and refusing 168.01. There is no approved new 24-hour daily cap. After the requested checkpoint, I25 supplied 0.25 for MT02 and changed Portal to Internal, preserving the original and reaching 4.50. That later draft was used for D01.

## 07   /   Browser evidence after signing in again

**B25–B26   /   Real test date of 17 December.** The screen shows 4.25 recorded, eight remaining suggestions, 13.50 known and three missing amounts. Friday JT01 appears below the saved work. The two overlap rows remain unresolved.

The sample-clock run separately left six suggestions, 12.50 known and two missing amounts. The later Saturday meeting and Sunday Jira activity explain the difference. Both runs retained the same recorded hours.

The [PDF report](Master-Audit-Report.pdf) includes the full saved-week capture. Detailed browser readings appear on the Chrome tab of the [evidence workbook](Requirements-Traceability-Matrix.xlsx).

## 08   /   PB011 project setup and assignments

> **PB011 = PB11.** The merged feature is Project setup, work environments and assignment. The working scope is AC1–AC13 in docs/PB11/01-Requirements/Requirements.md. The later PB011 package adds proposed quality criteria. Formal sprint acceptance was not available.

A manager opens /manager/projects/, then creates or selects an owned project. New, edit, team, environment, task and Jira load actions run through portal/urls.py and views.py 287–451. Forms validate input, projects.py computes capacity or imports tasks, and model and SQLite rules guard the writes. The employee route /employee/projects/ reads active memberships and personal tasks.

| Criteria | Observed workflow and exception evidence |
| --- | --- |
| AC1 and AC6 | PR005 was generated. Blank and 101-character names failed, 100 characters passed. Equal dates passed. Reversed dates, invalid status and replacement of owner or code failed. Café and CAFÉ both saved, violating AC1. I41–I43, I50, B04, B10. |
| AC2, AC3 and AC7 | The manager added a link and team member. Invalid URL, duplicate environment, outside direct report, negative, excessive and over-precision hours failed. A repeat employee save updated one assignment. I33–I35, I40, B05. |
| AC4 and AC10 | A clean import created seven distinct Portal keys then zero. JT05 was To do and six were In progress. I39 preserved an existing manual JT01, adding only six. A foreign assignee was refused. I37 showed an inactive assignee can receive a task they cannot see. |
| AC5, AC11 and AC12 | M01 saw PR001, PR002 and PR004 initially. E01 saw PR001, PR004 and new PR005 with personal tasks. Unknown and foreign project access returned 403. Anonymous users redirected. I32, B03, B12. |
| AC8 | E02 started at 24.00. A further 4.00 exactly met the 28.00 schedule. 8.00 instead gave 32.00 and saved with a warning. A missing schedule also warned. Inactive assignments were removed from load. I34–I36, B07. |
| AC9 | Completion removed controls. Five manager writes and tested bulk updates were refused. The empty message still invited additions. A direct model deletion of a child link succeeded outside the manager workflow. I44–I45, B09. |
| AC13 | The four demo projects, four initial assignments and eight links loaded. Repeating the sample commands made no duplicates. I01 and T180–T182. |

### Relationship with time entry

A Jira task can represent activity across multiple days on a project while its dated suggestions remain separate. No live connector or project foreign key is required. I46 found no changed draft after project activity. I47 found an assigned E90 with no selectable manual project because the choice list reads only Calendar and Jira names. Decide whether this employee is in scope.

## 09   /   Interface and navigation evidence

**B07   /   M01 after saving E02 on PR001.** The Team table showed 8.00 planned here and 32.00 across assignments against 28.00 capacity. The badge was visible. The longer warning began 384.8 CSS pixels above the viewport after the redirect to Team.

### Responsive behaviour and controls

**B27   /   Manual entry at 375 × 812.** The date, project, hours, Save entry and Cancel controls fit the viewport. Focusing Cancel and pressing Enter closed the editor. The attempted negative entry in B20 produced a field error and left the total unchanged.

B03, B08, B14 and B27 measured zero horizontal overflow at 375, 768, 1024 and 1366 px on the project list, team detail and the week before and after saving.

B28–B31 covered read-only pending data, an empty week with manual entry, loading without JavaScript and Back after sign-out. This does not establish accessibility compliance, absence of a transient frame on every browser or operation on a physical phone.

See the [PDF report](Master-Audit-Report.pdf) for the captured manager viewport and mobile editor.

### Additional navigation check

Both TS01 links returned to the correct dashboard. Project cancellation worked. Previous Week and Next Week previewed dates without adding sheets. A separate 1.25-hour save at 375 px showed the success message and persisted.

## 10   /   Data integrity and record protection

> **Read-only inspection.** SQLite integrity_check returned ok and foreign_key_check returned no rows. All 11 existing weekly totals reconciled. No stored record required repair in this snapshot. Those checks cannot prevent the later privileged edit demonstrated on isolated data.

The audit used a read-only connection with query_only for the snapshot. The integrated database contained 12 portal tables, 86 columns and 33 triggers. Model column sets and foreign key targets agreed with the database. Each portal table has an internal BigAutoField primary key. The matrix Schema tab lists columns, counts, relationships and named constraints. The additional E02 membership on PR001 explains the fifth assignment in the existing snapshot.

| Models and lines in portal/models.py | Relationships, defaults and tested boundaries |
| --- | --- |
| Profiles 10–41 | Two managers and three employees. A user can have at most one portal role. The one-to-one profile follows account deletion, subject to protected references. Each employee requires a protected manager. Codes are unique. |
| Timesheet 44–102 | One employee to many weeks with protected owner, unique public reference and unique employee/Monday. Draft is default. Total is required, bounded 0–168. Opening defaults to zero and preserves initial hours. Creation and update timestamps are automatic. |
| Source records 121–190 | 12 meetings, 11 Jira days and 21 schedule rows. Protected employee, unique dated source or weekday. Valid responses and end after start. Daily log can be absent. Known source and scheduled hours are bounded 0–24. |
| Suggestions 220–319 | 14 rows. Many per sheet, cascade relationship subject to guards. Unique by sheet, source type, reference and day. Initial state unconfirmed. Confirmed decisions require final project and time. Other decisions have no final values. Source and date are guarded. |
| Manual work 322–352 | Three rows. The parent is protected from deletion. A required date, nonblank project, hours and UUID are stored. Sheet plus UUID is unique. Storage allows zero, while employee forms require a positive value. I51, T119. |
| Projects 357–543 | Four manager-owned projects, eight links, five memberships and seven tasks. Unique project code, lowercased name, planned default and optional end. Child relationships cascade on project deletion. Employee and optional assignee references are protected. |
| Project children | Unique per project by environment type and name, employee or task key. Active defaults true. Task starts To do and Manual. Project deletion is outside the portal. Completion guards inserts and updates. I45 demonstrates the limit for deleting a child link. |

### Record history and snapshot identity

Migrations 0002 and 0004 guard roles and sources. Migration 0005 preserves earlier totals, blocks reviewed-row deletion and guards non-draft child work. Migration 0006 adds project rules. There were zero local admin log entries. The admin log cannot reconstruct employee approval events. No submission history exists yet.

~~~text
Original db.sqlite3 SHA-256
108ef284ebd2188c88ac02e230b6c1675ced24d8ebddd02a161a07fcf7781446
~~~

## 11   /   Defects, actions and acceptance evidence

> **Five reproduced findings**   /   No critical findings, one high, two medium and two low. The separate nine-item decisions sheet records missing scope, unresolved rules, deployment work and optional checks. No correction was applied.

### D01   /   High   /   PB01 and PB03   /   Before PB04

In portal/admin.py lines 32–43, the total remains editable while the reference and timestamps are read-only. A draft supported by 4.50 hours accepted 5.00 without a supporting component. The next employee save was stopped by the discrepancy check in portal/entries.py lines 87–107. A second trial changed pending TS01 from 6.00 to 7.00. M01 saw the unsupported 7.00.

The follow-up used a non-superuser with just the change permission and normal CSRF checks. The save succeeded and Django recorded an admin log entry. A staff control without that permission was denied. All temporary changes were rolled back.

**Correction and proof.** Protect derived totals from ordinary admin edits. Review direct identity and status changes, and define how genuine discrepancies are handled. Retry both cases, compare supporting entries and the manager view, then verify an ordinary employee save. T122 currently verifies refusal after a mismatch already exists.

| Finding | Observed impact | Correction and retest |
| --- | --- | --- |
| D02 · Medium / PB02 | I30. A forced generated ID collision between two distinct Mondays returned 500. The first sheet survived. A normal retry succeeded. | Handle this separately from same-week contention. Retry with a fresh candidate or give safe feedback. Verify one sheet per week and no server error. |
| D03 · Medium / PB011 | B10. Café and CAFÉ became PR006 and PR007. Case variants can split project identity. | Agree consistent name comparison for uniqueness and Jira matching. Retest accented and ordinary variants, including imports. |
| D04 · Low / PB011 | B09. Completed PR004 invited a task addition or import despite having no task controls. | Use neutral empty guidance when completed. Verify open and completed views and retain the five write denials. |
| D05 · Low / PB011 | B07. The overload explanation was above the viewport after a save. The badge remained visible. | Place feedback in Team or focus the message. Repeat overload and unknown-schedule saves on desktop and mobile. |

### What this means for the next backlog item

The saved draft, current manager filter and non-draft write checks are reusable. Decide how to handle unresolved suggestions, missing or excessive hours, old balances and assigned employees without feed data. Submission, an auditable state change and a consistent lock belong to PB04. Return with a reason, correction, resubmission and approval belong to PB05.

## 12   /   Final decision and answers

| Question | Independent conclusion |
| --- | --- |
| 1. Is PB01 working correctly? | Partly. Sign-in, dashboards, persistence and role boundaries worked. The wider leave-data requirements are missing. |
| 2. Is PB02 working correctly? | Yes for the three sample-data criteria. A forced reference collision fails. A Jira remaining-estimate rule was unverifiable. |
| 3. Is PB03 working correctly? | Yes for the specified employee workflow, including replay. The stored amount is vulnerable to an authorised admin edit. |
| 4. Is PB011 working correctly? | Partly. The project flow worked. Accented name duplicates and two usability issues remain. Formal scope approval is unverified. |
| 5. Are all four integrated? | Yes on main. All four tips are ancestors and their code runs together. Project planning does not write timesheet entries. |
| 6. Are existing records protected? | Partly. All 11 reconciled and employee access checks held. Admin could change an unsupported total in isolation. |
| 7. Are working hours correct? | Yes for the tested employee paths. E01 retained 4.25. The parent total can diverge outside that service. |
| 8. Are all rules enforced? | No. The derived-total and project-name issues remain. Several business choices are provisional. |
| 9. Are requirements missing? | Yes. PB01 employee types, balances, rules, holidays and leave visibility are absent or incomplete. Confirm staging. |
| 10. Are defects important? | Yes. D01 can misstate review hours and prevent later saves. D02 can interrupt a load. D03–D05 affect project setup and feedback. |
| 11. Are documents consistent? | No. Leave timing, historical PB04 and PB05 descriptions and the PB011 acceptance baseline conflict. |
| 12. What must be corrected? | Protect totals, correct the collision path and repeat targeted tests. Agree the submission criteria. Resolve the separate scope conflicts for sign-off. |
| 13. Is starting PB04 safe? | No. Withhold approval until the existing integrity blocker is corrected and retested. |

> **CORRECTIONS REQUIRED BEFORE PB04**
No PB04 or PB05 implementation was attempted. This decision is based on the existing data integrity defect. The future workflows were excluded from scoring.

### Audit package

Use Requirements-Traceability-Matrix.xlsx for test IDs, source lines and schema. Defect-Register.xlsx gives correction and retest steps. Automated-Test-Report.md records commands and observations. Manual-Testing-Checklist.xlsx is for human execution. Documentation-Consistency-Report.md and PB04-Readiness-Report.md identify the decisions that remain.
