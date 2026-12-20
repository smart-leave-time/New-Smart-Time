# PB-03 · Developer completion report

**15 December 2026 · Smart Time and Leave Assistance**

The working tree now supports employee decisions, manual work and recorded-hour updates. **All 178 automated tests passed.** Independent testing, QA sign-off, BA acceptance and GitHub review remain pending. This report covers changes on top of `30a95b3`, including Stage 02 that was already in the working tree.

## Stage results and study guides

| Stage | Developer result | Guide | PDF |
| --- | --- | --- | --- |
| 01 | Verified requirements, plan, analysis and original baseline. Added MVP clarifications. | [Preparation](../../05-Study-Materials/Markdown/Stage-01-Preparation-Guide.md) | [16 pages](../../05-Study-Materials/Stage-01-Preparation-Guide.pdf) |
| 02 | Verified existing storage, upgrade coverage and trigger compatibility. | [Database](../../05-Study-Materials/Markdown/Stage-02-Database-Guide.md) | [76 pages](../../05-Study-Materials/Stage-02-Database-Guide.pdf) |
| 03 | Added owned-draft POST actions, explicit confirmation of corrections, rejection, source version and rollback. | [Decisions](../../05-Study-Materials/Markdown/Stage-03-Suggestion-Decisions-Guide.md) | [17 pages](../../05-Study-Materials/Stage-03-Suggestion-Decisions-Guide.pdf) |
| 04 | Added date, project and hours entry, replay detection, daily grouping and weekly reconciliation. | [Manual work](../../05-Study-Materials/Markdown/Stage-04-Manual-Entries-Guide.md) | [15 pages](../../05-Study-Materials/Stage-04-Manual-Entries-Guide.pdf) |
| 05 | Connected the page, forms, accessible errors, messages, keyboard controls and responsive actions. | [Interface](../../05-Study-Materials/Markdown/Stage-05-Frontend-Integration-Guide.md) | [22 pages](../../05-Study-Materials/Stage-05-Frontend-Integration-Guide.pdf) |
| 06 | Fixed a simultaneous-save defect and passed the developer suite and Chrome automation. | [Testing](../../05-Study-Materials/Markdown/Stage-06-Testing-Guide.md) | [33 pages](../../05-Study-Materials/Stage-06-Testing-Guide.pdf) |
| 07 | Prepared and checked both packages. No independent approval or release action. | [Final study guide](../../05-Study-Materials/Markdown/Stage-07-Final-Study-Guide.md) | [15 pages](../../05-Study-Materials/Stage-07-Final-Study-Guide.pdf) |

The Stage 01 and 02 guides retain their historical lessons, with an integration update at the end. Across the set, 131 excerpt occurrences were compared with project source. Line notes cover the nonblank additions to the implementation and tests. A total of 120 viva questions include 30 in the database guide. The PDFs contain 194 pages. Generated links, text extraction, selected rendered pages and ZIP file contents were verified.

## Verification evidence

| Check | Before remaining development | Final local verification |
| --- | --- | --- |
| `python manage.py check` | No issues | No issues |
| `python manage.py makemigrations --check --dry-run` | No changes | No changes |
| `python manage.py migrate --check` | Exit 0, silent | Exit 0, silent |
| `python manage.py test` | 141 passed in 14.364 s | 178 passed in 19.840 s |

Zero failures, errors or skips in both full runs. The Stage 06 full run also passed 178 in 20.104 s. We added 37 tests after Stage 02, retaining all earlier tests. A separate initial six-case workflow run had one failure when distinct concurrent saves collided. The handler now retries a complete, rolled-back transaction on SQLite locks. Repeated and distinct identifiers both passed retests. Persistent locks return 503 after six attempts.

Detailed evidence is in [development progress](Development-Progress.md) and the [developer report](Stage-06-Developer-Test-Report.md). Headless Chrome 159.0.8154.59 ran on isolated in-memory SQLite. Initial, invalid and saved screens passed the measured layout checks at 375, 768, 1024, 1366 and 1440 px. The run covered keyboard cancellation, confirmation, an edited project and duration, rejection, validation, manual work, two reloads, logout, re-login without JavaScript, saved details, dashboard, historical hours and manager denial. See the [initial draft](Evidence/before1366.png), [validation on a phone](Evidence/invalid375.png) and [saved week](Evidence/after1366.png). No physical-device, screen-reader or additional-browser result is claimed.

The [manual workbook](Stage-06-Manual-Testing.xlsx) has 56 cases, dropdowns, automatic totals, a run log and defect tracking. All remain Pending. The independent [QA cases](../QA-Handover/Test-Scenarios.xlsx) and [regression subset](../QA-Handover/Regression-Testing.xlsx) reuse the same IDs. They are not additional unique tests. Workbooks were reopened and checked programmatically. Desktop Excel interaction was not tested.

## Database, ownership and limitations

- The project database already had portal migrations 0001–0005. **No new migration was created or applied in this pass.** Stage 02's [database report](../../../audits/PB03/Archive/Stage-02-Database-Report.md) records the earlier SQLite backup outside Git and the application of `0005_pb03_storage`. Test databases are separate.
- The same SHA-256 was observed before and after, `ef4512cb8ec20f2b0a474f3e4861fe313e3b98414ef17b33d750e28b788a981e`. All 10 sheets still total 19.00 hours. All 14 suggestions remain unconfirmed. No manual rows were added to the project database. SQLite has 22 triggers, a clean integrity check and no foreign key violations.
- The signed-in employee can write only their own draft. Changes require CSRF-protected POST. Project choices use the employee's Calendar and Jira names as directed. A direct confirmation uses the stored suggestion. Explicit Save and confirm uses validated replacements. Reviewed decisions stay closed. Reloading PB-02 cannot silently reset them.
- Employee-entered hours must be positive and have at most two decimal places. The existing maximum is 168 per week. The proposed 24-hour entry and daily limits have no approval. Recorded schedule excess gives a warning. No automatic time filling occurs. The original database storage checks remain intact.
- Earlier weekly hours remain undated. A mismatch with a staff adjustment stops the write. Production project assignment, additional hour policies, future dates, manual correction or deletion, treatment of overlapping historical work and submission still need business decisions. There is no description rule, reopening, manager approval, reporting or leave feature. See [known limitations](../../03-Development/Known-Limitations.md).

## Start the local server

From the current project root in PowerShell, use the existing environment. The local server displays the actual database. **Use an isolated QA copy for any save demonstration.** Follow [the setup instructions](../QA-Handover/Test-Environment-Setup.md) to create the copy with private credentials. Do not reload or reset shared records.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver
```

Open [the local site](http://127.0.0.1:8000/). Stop with Ctrl+C.

## Exercise the isolated demo

1. Sign in as E01 and open My Timesheet. Load 7 December 2026. The noon 12 December test cutoff has nine rows and 16.00 known hours. A clock after the weekend has eleven and 17.00. The original fresh recorded total is zero.
2. Confirm MT01 for 0.50. Edit Monday JT01 to Internal and 2.50, then Save and confirm. Verify the original Portal and 3.00 and unchanged Friday JT01.
3. Reject JT02. The week stays at 3.00. Add work on 8 December for Portal. Try zero first, then save 1.25. Expect 4.25 recorded, Monday 3.00 and Tuesday 1.25.
4. Refresh, Load Week twice and sign out and back in. Verify four saved rows, the 4.25 detail and 12.25 across E01’s sample weeks. M01 still sees only 10.00 of pending reviews.
5. In a separate TS04 check, the draft begins at 2.00. Add 1.25 once to see 3.25. Its original 2.00 stays weekly only. Use [expected results](../QA-Handover/Expected-Results.xlsx), [sample data](../QA-Handover/Sample-Data.xlsx) and the [defect template](../QA-Handover/Defect-Report-Template.xlsx).

## Handover and version control

[Developer ZIP](Handovers/PB03-Developer-Documents.zip) contains 14 files. [QA ZIP](Handovers/PB03-QA-Handover.zip) contains 11. The packages contain documentation only. Share the corresponding code build separately after review. No credentials, backups or project databases are in either package.

Branch `feature/pb03-timesheet-confirmation` remains at `30a95b3` and includes PB-02 merge `7cb4a2d`. The checkout lacks the PB-02 Stage 07 guide, developer documents and QA handover. The missing Stage 07 material is in the untouched stash `stash@{0}`. The editable PB-02 UML is also missing. Its PDF is available. The project files remain unstaged and uncommitted.

### Suggested commands for a later reviewed commit

First inspect the inventory and make sure no unrelated files have appeared. These are recommendations. No staging, commit, push or merge was performed.

```powershell
git branch --show-current
git status --short --branch --untracked-files=all
git diff --check
git add -- portal/models.py portal/migrations/0005_pb03_storage.py portal/test_pb03_data.py
git add -- portal/entries.py portal/forms.py portal/suggestions.py portal/urls.py portal/views.py
git add -- portal/templates/portal/entry_form.html portal/templates/portal/recorded_work.html portal/templates/portal/my_timesheet.html portal/templates/portal/suggestions.html portal/templates/portal/workspace.html
git add -- portal/static/portal/portal.css portal/static/portal/portal.js
git add -- portal/test_pb03_decisions.py portal/test_pb03_manual.py portal/test_pb03_ui.py portal/test_pb03_workflow.py
git add -- docs/PB03
git diff --cached --stat
git diff --cached --check
git commit -m "PB-03: record employee decisions and manual work with verified totals and QA handover"
```

The tested local tree includes the pre-existing Stage 02 work. Never include the SQLite file, a private backup or credentials.

## Complete file inventory

The following lists use paths from the repository root. The Stage 02 guide pair was already untracked before this pass. It was extended in place. All other pre-existing Stage 02 changes were preserved.

### Modified during this pass (15)

- [docs/PB03/README.md](../../README.md)
- [docs/PB03/01-Requirements/Requirements.md](../../01-Requirements/Requirements.md)
- [docs/PB03/05-Study-Materials/Markdown/Stage-01-Preparation-Guide.md](../../05-Study-Materials/Markdown/Stage-01-Preparation-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-01-Preparation-Guide.pdf](../../05-Study-Materials/Stage-01-Preparation-Guide.pdf)
- [docs/PB03/05-Study-Materials/Markdown/Stage-02-Database-Guide.md](../../05-Study-Materials/Markdown/Stage-02-Database-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-02-Database-Guide.pdf](../../05-Study-Materials/Stage-02-Database-Guide.pdf)
- [portal/forms.py](../../../../portal/forms.py)
- [portal/static/portal/portal.css](../../../../portal/static/portal/portal.css)
- [portal/static/portal/portal.js](../../../../portal/static/portal/portal.js)
- [portal/suggestions.py](../../../../portal/suggestions.py)
- [portal/templates/portal/my_timesheet.html](../../../../portal/templates/portal/my_timesheet.html)
- [portal/templates/portal/suggestions.html](../../../../portal/templates/portal/suggestions.html)
- [portal/templates/portal/workspace.html](../../../../portal/templates/portal/workspace.html)
- [portal/urls.py](../../../../portal/urls.py)
- [portal/views.py](../../../../portal/views.py)

### Created during this pass (51)

- [docs/PB03/04-Testing/Reports/Completion-Report.md](Completion-Report.md)
- [docs/PB03/03-Development/AI-Use-Log.md](../../03-Development/AI-Use-Log.md)
- [docs/PB03/03-Development/Architecture-and-Technology.md](../../03-Development/Architecture-and-Technology.md)
- [docs/PB03/03-Development/Business-Logic.md](../../03-Development/Business-Logic.md)
- [docs/PB03/03-Development/Data-Dictionary.md](../../03-Development/Data-Dictionary.md)
- [docs/PB03/02-Design/Database-Design.md](../../02-Design/Database-Design.md)
- [docs/PB03/05-Study-Materials/Demo-and-Viva-Guide.md](../../05-Study-Materials/Demo-and-Viva-Guide.md)
- [docs/PB03/04-Testing/Developer-Test-Report.md](../Developer-Test-Report.md)
- [docs/PB03/03-Development/Git-Version-History.md](../../03-Development/Git-Version-History.md)
- [docs/PB03/03-Development/Implementation-Notes.md](../../03-Development/Implementation-Notes.md)
- [docs/PB03/03-Development/Known-Limitations.md](../../03-Development/Known-Limitations.md)
- [docs/PB03/03-Development/Recorded-Hours-Calculation.md](../../03-Development/Recorded-Hours-Calculation.md)
- [docs/PB03/01-Requirements/Requirements-Traceability.md](../../01-Requirements/Requirements-Traceability.md)
- [docs/PB03/03-Development/Technical-Overview.md](../../03-Development/Technical-Overview.md)
- [docs/PB03/03-Development/Validation-and-Access-Rules.md](../../03-Development/Validation-and-Access-Rules.md)
- [docs/PB03/04-Testing/Reports/Development-Progress.md](Development-Progress.md)
- [docs/PB03/04-Testing/Reports/Evidence/after1366.png](Evidence/after1366.png)
- [docs/PB03/04-Testing/Reports/Evidence/before1366.png](Evidence/before1366.png)
- [docs/PB03/04-Testing/Reports/Evidence/invalid375.png](Evidence/invalid375.png)
- [docs/PB03/04-Testing/Reports/Handovers/PB03-Developer-Documents.zip](Handovers/PB03-Developer-Documents.zip)
- [docs/PB03/04-Testing/Reports/Handovers/PB03-QA-Handover.zip](Handovers/PB03-QA-Handover.zip)
- [docs/PB03/04-Testing/QA-Handover/Acceptance-Criteria.md](../QA-Handover/Acceptance-Criteria.md)
- [docs/PB03/04-Testing/QA-Handover/Business-Rules.md](../QA-Handover/Business-Rules.md)
- [docs/PB03/04-Testing/QA-Handover/Defect-Report-Template.xlsx](../QA-Handover/Defect-Report-Template.xlsx)
- [docs/PB03/04-Testing/QA-Handover/Expected-Results.xlsx](../QA-Handover/Expected-Results.xlsx)
- [docs/PB03/04-Testing/QA-Handover/Functional-Requirements.md](../QA-Handover/Functional-Requirements.md)
- [docs/PB03/04-Testing/QA-Handover/QA-README.md](../QA-Handover/QA-README.md)
- [docs/PB03/04-Testing/QA-Handover/QA-Sign-Off-Template.md](../QA-Handover/QA-Sign-Off-Template.md)
- [docs/PB03/04-Testing/QA-Handover/Regression-Testing.xlsx](../QA-Handover/Regression-Testing.xlsx)
- [docs/PB03/04-Testing/QA-Handover/Sample-Data.xlsx](../QA-Handover/Sample-Data.xlsx)
- [docs/PB03/04-Testing/QA-Handover/Test-Environment-Setup.md](../QA-Handover/Test-Environment-Setup.md)
- [docs/PB03/04-Testing/QA-Handover/Test-Scenarios.xlsx](../QA-Handover/Test-Scenarios.xlsx)
- [docs/PB03/05-Study-Materials/Markdown/Stage-03-Suggestion-Decisions-Guide.md](../../05-Study-Materials/Markdown/Stage-03-Suggestion-Decisions-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-03-Suggestion-Decisions-Guide.pdf](../../05-Study-Materials/Stage-03-Suggestion-Decisions-Guide.pdf)
- [docs/PB03/05-Study-Materials/Markdown/Stage-04-Manual-Entries-Guide.md](../../05-Study-Materials/Markdown/Stage-04-Manual-Entries-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-04-Manual-Entries-Guide.pdf](../../05-Study-Materials/Stage-04-Manual-Entries-Guide.pdf)
- [docs/PB03/05-Study-Materials/Markdown/Stage-05-Frontend-Integration-Guide.md](../../05-Study-Materials/Markdown/Stage-05-Frontend-Integration-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-05-Frontend-Integration-Guide.pdf](../../05-Study-Materials/Stage-05-Frontend-Integration-Guide.pdf)
- [docs/PB03/04-Testing/Reports/Stage-06-Developer-Test-Report.md](Stage-06-Developer-Test-Report.md)
- [docs/PB03/04-Testing/Reports/Stage-06-Manual-Testing.xlsx](Stage-06-Manual-Testing.xlsx)
- [docs/PB03/05-Study-Materials/Markdown/Stage-06-Testing-Guide.md](../../05-Study-Materials/Markdown/Stage-06-Testing-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-06-Testing-Guide.pdf](../../05-Study-Materials/Stage-06-Testing-Guide.pdf)
- [docs/PB03/05-Study-Materials/Markdown/Stage-07-Final-Study-Guide.md](../../05-Study-Materials/Markdown/Stage-07-Final-Study-Guide.md)
- [docs/PB03/05-Study-Materials/Stage-07-Final-Study-Guide.pdf](../../05-Study-Materials/Stage-07-Final-Study-Guide.pdf)
- [portal/entries.py](../../../../portal/entries.py)
- [portal/templates/portal/entry_form.html](../../../../portal/templates/portal/entry_form.html)
- [portal/templates/portal/recorded_work.html](../../../../portal/templates/portal/recorded_work.html)
- [portal/test_pb03_decisions.py](../../../../portal/test_pb03_decisions.py)
- [portal/test_pb03_manual.py](../../../../portal/test_pb03_manual.py)
- [portal/test_pb03_ui.py](../../../../portal/test_pb03_ui.py)
- [portal/test_pb03_workflow.py](../../../../portal/test_pb03_workflow.py)

### Earlier Stage 02 work retained unchanged (4)

- [docs/audits/PB03/Archive/Stage-02-Database-Report.md](../../../audits/PB03/Archive/Stage-02-Database-Report.md)
- [portal/migrations/0005_pb03_storage.py](../../../../portal/migrations/0005_pb03_storage.py)
- [portal/models.py](../../../../portal/models.py)
- [portal/test_pb03_data.py](../../../../portal/test_pb03_data.py)
