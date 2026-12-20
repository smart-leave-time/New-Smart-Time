> Historical draft from 17 December 2026. For current field definitions, project ID rules and links, see the [PB11 index](../../../../PB11/README.md). The release and Jira statements below describe the original review date.

# PB011 · Project setup, work environments and assignment

**Smart Time and Leave Assistance** · v1.0 · 17 December 2026 · AI draft pending role review

Review owners — Warun (Business Analyst), Sanjay (Developer), Nusaiba (QA Engineer) and Miyashi (Scrum Master). The package records responsibilities. All human approvals are pending.

## What this item delivers

Managers create projects, add tool links, assign direct reports, check weekly load and add manual or local Jira tasks. Employees see active assignments, their role, planned hours, links and personal tasks. Actual project effort, timesheet linkage, leave processing and live tool integration remain outside scope.

The repository uses PB-11. Its requirements, migration 0006, feature commit and Sprint 1 manual workbook agree on the feature. PB011 is the requested package label. The mapping is evidence-based and awaits team confirmation. The 7 December merged product backlog ends at PB-10. Jira MPMT-1 through MPMT-55 and the Sprint 1 query contain no PB-11 story. MPMT-11 is PB-05. Priority, committed effort and formal sprint inclusion remain unverified.

## Start here

1. Read the [consistency report](Documentation-Consistency-Report.pdf) and [requirements](01-Business-Analyst/Requirements.pdf) before adopting the older test workbook.
2. Follow the [acceptance scenarios](01-Business-Analyst/User-Stories-and-Acceptance-Criteria.pdf), [sample data](01-Business-Analyst/Sample-Data.xlsx) and [wireframes](01-Business-Analyst/UI-Wireframes.pdf).
3. Use the [study guide](02-Developer/Technical-Study-Guide.pdf) and [demo guide](02-Developer/Demo-and-Viva-Guide.pdf).
4. Read the [QA handover](02-Developer/QA-Handover.pdf), [test evidence](03-QA/Test-Evidence.pdf), [defect log](03-QA/Defect-Log.xlsx) and [test plan](03-QA/Test-Plan.pdf).
5. Review the [sprint contribution](04-Scrum-Master/Sprint-Review-Contribution.pdf) and [Definition of Done](04-Scrum-Master/Definition-of-Done.pdf) before deciding on closure.

## Current status

The implementation commit 6f1b73b5413f5252801e4ee223cb071e585f2da4 was merged via pull request #5 into main at 1fe2e228db1a3da2a6a9524ad5a2f02cb4c26ab6. This documentation is uncommitted. The original [PB-11 requirements](../../../../PB11/01-Requirements/Requirements.md) and older packages remain intact.

229 Django tests passed, including 51 PB-11 tests and 178 earlier tests. Zero failures, errors or skips. Chrome produced five passing observations and three findings. All 48 independent manual cases are Not Run. **Ready for QA handover. Release and sprint closure are pending.**

Use a fresh disposable database with load_demo_data followed by load_pb02_data. Reset between independent cases. The existing database already has E02 on PR001 as QA for 1.00 h and all seven Portal tasks.

## Open findings and work by role

| Finding | Observed result | Evidence |
| --- | --- | --- |
| PB011-D-01 | Case-insensitive uniqueness fails for Café and CAFÉ. Both saved as PR005 and PR006. | B06 |
| PB011-D-02 | Completed PR004 with no tasks invites the manager to add or load tasks although both actions are unavailable. | B07 |
| PB011-D-03 | The save redirects to #team. At 1366 × 850 the warning starts 385 px above the viewport. The Team badge remains visible. | B08 |

| Role and reviewer | Requested files | Generated | Verified | Pending review | Missing information and remaining work | Status |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Business Analyst · Warun | 16 | 16 | 16 | 16 | Resolve extra fields, identifier and date rules, duplicate assignments, task editing, inactive membership and import ties. | Draft |
| Developer · Sanjay | 22 | 22 | 22 | 22 | Review implementation and schema, correct D01–D03, add regression checks and supply review evidence. | Draft |
| QA Engineer · Nusaiba | 8 | 8 | 8 | 8 | Run the manual cases, collect evidence, retest and decide sign-off. | Draft |
| Scrum Master · Miyashi | 8 | 8 | 8 | 8 | Confirm story, sprint, priority and estimates. Record real meetings and review decisions only when held. | Draft |
| Shared | 2 | 2 | 2 | 2 | Confirm the PB011 mapping and review the package together. | Draft |
| **Total** | **56** | **56** | **56** | **56** | No missing format | Ready for role review |

Counts refer to physical files. Verification covers format, layout and cross-references. Open the five editable XML sources in diagrams.net for a final interaction check. The QA workbook lists automated methods separately from browser observations and manual results.

## File index

All links are relative to docs/PB11/Archive/2026-12-17/. This index is [docs/audits/PB11/Archive/2026-12-17/README.md](README.md). The shared report is [docs/audits/PB11/Archive/2026-12-17/Documentation-Consistency-Report.pdf](Documentation-Consistency-Report.pdf).

### 01-Business-Analyst · Warun

| Document | Files |
| --- | --- |
| Access Rules | [PDF](01-Business-Analyst/Access-Rules.pdf) |
| Activity Diagram | [DRAWIO](01-Business-Analyst/Activity-Diagram.drawio) · [PDF](01-Business-Analyst/Activity-Diagram.pdf) |
| Business Rules | [MD](01-Business-Analyst/Business-Rules.md) · [PDF](01-Business-Analyst/Business-Rules.pdf) |
| Requirements | [MD](01-Business-Analyst/Requirements.md) · [PDF](01-Business-Analyst/Requirements.pdf) |
| Sample Data | [XLSX](01-Business-Analyst/Sample-Data.xlsx) |
| Sequence Diagram | [DRAWIO](01-Business-Analyst/Sequence-Diagram.drawio) · [PDF](01-Business-Analyst/Sequence-Diagram.pdf) |
| UI Wireframes | [DRAWIO](01-Business-Analyst/UI-Wireframes.drawio) · [PDF](01-Business-Analyst/UI-Wireframes.pdf) |
| Use Case | [DRAWIO](01-Business-Analyst/Use-Case.drawio) · [PDF](01-Business-Analyst/Use-Case.pdf) |
| User Stories and Acceptance Criteria | [MD](01-Business-Analyst/User-Stories-and-Acceptance-Criteria.md) · [PDF](01-Business-Analyst/User-Stories-and-Acceptance-Criteria.pdf) |

### 02-Developer · Sanjay

| Document | Files |
| --- | --- |
| AI Use Log | [MD](02-Developer/AI-Use-Log.md) · [PDF](02-Developer/AI-Use-Log.pdf) |
| Architecture and Technology | [MD](02-Developer/Architecture-and-Technology.md) · [PDF](02-Developer/Architecture-and-Technology.pdf) |
| Data Dictionary | [MD](02-Developer/Data-Dictionary.md) · [PDF](02-Developer/Data-Dictionary.pdf) |
| Database Design | [MD](02-Developer/Database-Design.md) · [PDF](02-Developer/Database-Design.pdf) |
| Demo and Viva Guide | [MD](02-Developer/Demo-and-Viva-Guide.md) · [PDF](02-Developer/Demo-and-Viva-Guide.pdf) |
| Developer Test Report | [MD](02-Developer/Developer-Test-Report.md) · [PDF](02-Developer/Developer-Test-Report.pdf) |
| ER Diagram | [DRAWIO](02-Developer/ER-Diagram.drawio) · [PDF](02-Developer/ER-Diagram.pdf) |
| Git Version History | [MD](02-Developer/Git-Version-History.md) · [PDF](02-Developer/Git-Version-History.pdf) |
| Implementation Notes | [MD](02-Developer/Implementation-Notes.md) · [PDF](02-Developer/Implementation-Notes.pdf) |
| QA Handover | [MD](02-Developer/QA-Handover.md) · [PDF](02-Developer/QA-Handover.pdf) |
| Technical Study Guide | [MD](02-Developer/Technical-Study-Guide.md) · [PDF](02-Developer/Technical-Study-Guide.pdf) |

### 03-QA · Nusaiba

| Document | Files |
| --- | --- |
| Defect Log | [XLSX](03-QA/Defect-Log.xlsx) |
| QA Summary and Signoff | [PDF](03-QA/QA-Summary-and-Signoff.pdf) |
| Regression Testing Report | [PDF](03-QA/Regression-Testing-Report.pdf) |
| Requirements Traceability Matrix | [XLSX](03-QA/Requirements-Traceability-Matrix.xlsx) |
| Test Cases | [XLSX](03-QA/Test-Cases.xlsx) |
| Test Evidence | [PDF](03-QA/Test-Evidence.pdf) |
| Test Execution Report | [XLSX](03-QA/Test-Execution-Report.xlsx) |
| Test Plan | [PDF](03-QA/Test-Plan.pdf) |

### 04-Scrum-Master · Miyashi

| Document | Files |
| --- | --- |
| Daily Scrum Records | [DOCX](04-Scrum-Master/Daily-Scrum-Records.docx) |
| Definition of Done | [PDF](04-Scrum-Master/Definition-of-Done.pdf) |
| Definition of Ready | [PDF](04-Scrum-Master/Definition-of-Ready.pdf) |
| Retrospective Contribution | [PDF](04-Scrum-Master/Retrospective-Contribution.pdf) |
| Risk and Impediment Register | [XLSX](04-Scrum-Master/Risk-and-Impediment-Register.xlsx) |
| Sprint Backlog Extract | [XLSX](04-Scrum-Master/Sprint-Backlog-Extract.xlsx) |
| Sprint Review Contribution | [PDF](04-Scrum-Master/Sprint-Review-Contribution.pdf) |
| Task Breakdown | [XLSX](04-Scrum-Master/Task-Breakdown.xlsx) |

## Validation and source notes

The local implementation, original PB11 documents, prior reference packages, Scenario 03, merged product workbook, manual Sprint 1 workbook and Jira project MPMT were inspected. The external inputs and live Jira data are not copied into the repository. The consistency report records the source names, differences and open questions.

The Django checks used the repository virtual environment and an isolated test database. Chrome checks used another disposable database. The original db.sqlite3 SHA-256 remained 108ef284ebd2188c88ac02e230b6c1675ced24d8ebddd02a161a07fcf7781446. No application files, existing supporting documents or database records were changed. No commit, push or merge was made for this package.
